# Architecture Technique — SmartLearn-Presence

## État de l'art

Ce projet s'inspire de travaux existants dans le domaine de l'e-learning intelligent :

- **Insight-Ed** : Utilise MTCNN et EmotionLLM pour l'analyse de sentiment.
- **Parrot** : Intègre une reconnaissance faciale avec anonymisation via DeepPrivacy2 et un pipeline RAG basé sur les supports de cours.
- **ACE** : Utilise YOLO et InsightFace pour la vérification d'identité.

---

## Vue d'ensemble

SmartLearn-Presence est une application **client-serveur en architecture 3-tiers** :

| Couche | Technologie | Rôle |
|---|---|---|
| Présentation | React 18 + Vite (SPA responsive mobile/PC/tablette) | Espaces Enseignant, Étudiant et Admin |
| Métier | FastAPI (backend :8000) + AI Engine (microservice :8001) | Auth · Vision · Engagement · RAG · Sessions · Admin |
| Accès aux données | PostgreSQL 14+ + ChromaDB | Données relationnelles + stockage vectoriel |

---

## Décomposition des services backend

| Service | Responsabilité | Endpoints clés |
|---|---|---|
| **Auth** | JWT, comptes, consentement RGPD, reset MDP | `/auth/login`, `/auth/me`, `/auth/register` |
| **Vision & Présence** | Enrôlement facial & pointage biométrique (délègue à AI Engine) | `/vision/register-face`, `/sessions/{id}/join` |
| **Engagement** | Réception frames WebP/JPEG, persistance, alertes EWMA 5 min | `/engagement/frame`, `/engagement/session/{id}/alerts` |
| **RAG** | Ingestion, retrieval dual, génération, feedback 👍/👎 | `/rag/recommendations`, `/rag/recommendations/feedback` |
| **Sessions** | Cycle de vie, Teams, anonymisation, comparateur, publication | `/sessions/`, `/sessions/{id}/toggle-anonymization`, `/sessions/compare` |
| **Classes / Cours** | Hiérarchie Classes → Cours → Séances | `/classes/`, `/courses/` |
| **Student** | Endpoints espace étudiant | `/student/sessions`, `/student/courses` |
| **Admin** | KPIs globaux, import CSV, comptes | `/admin/` |
| **Quiz** | Soumission et résultats QCM | `/quiz/submit`, `/quiz/{id}/submissions` |
| **Notifications** | Flux de notifications en direct | `/notifications/` |
| **Claims** | Réclamations bidirectionnelles | `/claims/` |

### Microservice AI Engine (port 8001)

Indépendant du backend principal — regroupe tout le traitement IA lourd.

| Modèle | Rôle | Précision |
|---|---|---|
| YOLOv8n-face | Détection faciale (présence + crop) | ~100 ms CPU |
| ArcFace buffalo_l | Embedding 512 dims (reconnaissance) | 99,77% LFW |
| L2CS-Net (ResNet-50) | Estimation regard yaw/pitch | Entraîné sur 2,4M images |
| HSEmotion ONNX | Émotions + valence | 1er prix ABAW-10 |
| One Euro Filter | Lissage temporel adaptatif par étudiant | CHI 2012 |

---

## Nouveaux endpoints v3.0

### POST /sessions/compare

Compare analytiquement 2 à 4 séances sur 5 métriques clés.

**Requête :**
```json
{ "session_ids": ["uuid-1", "uuid-2", "uuid-3"] }
```

**Réponse :**
```json
[
  {
    "session_id": "uuid-1",
    "title": "Chapitre 3 — TCP/IP",
    "date": "2026-08-15",
    "global_engagement_score": 72.4,
    "presence_rate": 88.0,
    "gaze_focused_rate": 74.1,
    "alert_count": 1,
    "quiz_avg_score": 68.5
  }
]
```

### PATCH /sessions/{id}/toggle-anonymization

Bascule l'anonymisation des visages pour toute la séance (côté enseignant). Stocké en colonne `anonymization_enabled` dans la table `sessions`.

**Réponse :**
```json
{ "session_id": "uuid-...", "anonymization_enabled": true }
```

### POST /rag/recommendations/feedback

Reçoit le feedback enseignant 👍/👎 sur une recommandation individuelle. En cas de feedback positif, injecte le texte dans ChromaDB `knowledge_base` avec les métadonnées `best_practice`.

**Requête :**
```json
{
  "session_id": "uuid-...",
  "recommendation_text": "Texte complet de la recommandation",
  "is_positive": true
}
```

**Réponse (feedback positif) :**
```json
{
  "success": true,
  "message": "Bonne pratique enregistrée.",
  "is_best_practice": true
}
```

---

## Pipeline de traitement IA complet

```
Frame webcam (WebP ou JPEG selon navigateur)
        │
        ▼
Backend :8000 — POST /engagement/frame
        │
        ▼
AI Engine :8001 — POST /analyze-engagement
        │
        ├── YOLOv8n-face  →  présence_score (confiance CNN)
        ├── L2CS-Net       →  yaw, pitch → gaze_score (gaussienne 2D σ=20°)
        ├── HSEmotion ONNX →  valence → expression_score
        └── One Euro Filter (isolé par student_id)
                │
                └── Formule CDC : 0.4×présence + 0.3×regard + 0.3×expression
                              → score [0.0, 100.0]
        │
        ▼
Backend :8000
        ├── Persistance → table engagement_records (PostgreSQL)
        └── Logique alerte :
                ├── Fenêtre glissante 5 minutes
                ├── window_duration_sec >= 290 ?
                ├── all_below_threshold (score < 50%) ?
                │       → OUI : EWMA + pente → WARNING ou CRITICAL
                │       → NON : résolution alerte si active
                └── table engagement_alerts (PostgreSQL)
                        │
                        ▼
        Dashboard enseignant (polling 2.5s)
        Banner étudiant persistant (jusqu'à fermeture manuelle)

        ▼ Fin de séance
Dual RAG automatique :
        ├── RAG Cours   → Résumé + Quiz 10 questions (Gemini 2.5 Flash Lite)
        └── RAG KB      → Recommandations (Cours + KB pédagogique + meilleures pratiques)
                → Affichage en cartes colorées avec feedback 👍/👎 individuel
                        │
                  👍 Feedback positif
                        │
                        ▼
                ChromaDB knowledge_base
                (injection → réutilisé dans les prochaines séances)
```

---

## Architecture du gating biométrique Teams

```
Enseignant crée séance avec teams_url
        │
        ▼
Colonne teams_url stockée dans sessions
        │
        ▼
Étudiant ouvre la séance
        │
        ├── is_presence_validated = false
        │       → Bouton [🔒 Teams verrouillé]
        │       → ScanCapture actif
        │
        └── is_presence_validated = true
                → Bouton [📹 Rejoindre la réunion Teams]
                → Webcam IA continue en tâche de fond
```

---

## Architecture responsive mobile

```
Navigateur mobile (Chrome Android / Safari iOS)
        │
        ▼
React SPA (Vite, host: true)
        │
        ├── Sidebar : Drawer fixed z-40 (fermé par défaut)
        │              Ouverture via bouton ☰ (Topbar)
        │
        ├── Layout : px-4 sm:px-5 lg:px-8 (padding adaptatif)
        │
        ├── Webcam : getUserMedia() sur mobile → HTTPS requis en production
        │
        └── Compression : WebP (~4Ko) sur Chrome/Firefox Android
                          JPEG (~10Ko) sur Safari iOS < 14 (fallback)
```

---

## Choix technologiques

| Composant | Technologie retenue | Justification |
|---|---|---|
| Backend API | FastAPI | Natif asynchrone, Swagger auto, Pydantic |
| Frontend | React 18 + Vite | SPA modulaire, webcam temps réel, responsive |
| Base vectorielle | ChromaDB | Open source, local, intégration sentence-transformers + meilleures pratiques enseignants |
| SGBD | PostgreSQL 14+ | UUID natif, contraintes fortes, standard production |
| Reconnaissance faciale | InsightFace ArcFace buffalo_l | 99,77% LFW, robuste aux masques partiels |
| Détection faciale | YOLOv8n-face | Nano — vitesse CPU optimale |
| Regard | L2CS-Net ResNet-50 | 2,4M images, yaw/pitch en degrés |
| Émotions | HSEmotion ONNX | VAD valence directe, léger |
| LLM | Google Gemini 2.5 Flash Lite | API cloud, température 0.3, 4096 tokens |
| Compression webcam | WebP adaptatif + JPEG fallback | Réduction 60–73% trafic réseau |
| Intégration visio | Microsoft Teams (URL) | Standard entreprise / université |

---

## Besoins non fonctionnels

### Performance

| Métrique | Objectif | Résultat mesuré |
|---|---|---|
| Latence reconnaissance faciale | < 2 000 ms | 800–1 500 ms sur CPU |
| Latence YOLO | < 500 ms | 100–300 ms |
| Latence ArcFace | < 800 ms | 200–500 ms |
| Polling dashboard enseignant | < 2.5 s | 2.5 s |
| Trafic webcam par étudiant | < 5 Ko/frame | ~4 Ko (WebP) |
| Séances simultanées | 40+ étudiants | Validé |

### Sécurité & RGPD

| Aspect | Mesure |
|---|---|
| Consentement | `consent_given = false` par défaut |
| Chiffrement au repos | AES-256-GCM sur embeddings faciaux |
| Authentification | JWT HS256, durée 30 minutes |
| Droit à l'oubli | `DELETE /vision/face` + révocation consentement |
| LLM externe | Aucune donnée personnelle transmise à Gemini |
| Anonymisation | Flou CSS sur flux vidéo (affichage uniquement) |

---

## Déploiement

| Nœud | Composants | Port |
|---|---|---|
| Poste client (PC/mobile/tablette) | Navigateur React, webcam | — |
| Serveur d'application | FastAPI :8000 + AI Engine :8001 + ChromaDB | 8000, 8001 |
| Serveur de données | PostgreSQL | 5432 |

---

## Communication entre couches

- Frontend ↔ Backend principal : HTTP REST/JSON (`http://localhost:8000/api/v1`)
- Backend principal ↔ AI Engine : HTTP REST (`http://localhost:8001`)
- Backend principal ↔ PostgreSQL : SQLAlchemy (port 5432)
- Backend principal ↔ ChromaDB : Client Python local (`./data/chroma_db`)

---

## Documentation des modules

| Module | Fichier |
|---|---|
| Authentification & Utilisateurs | [`auth_utilisateurs.md`](./auth_utilisateurs.md) |
| Reconnaissance faciale | [`reconnaissance_faciale.md`](./reconnaissance_faciale.md) |
| Analyse d'engagement & WebP adaptatif | [`analyse_engagement.md`](./analyse_engagement.md) |
| Ingestion base de connaissances | [`rag_ingestion_knowledge_base.md`](./rag_ingestion_knowledge_base.md) |
| Pipeline RAG & Apprentissage Actif | [`rag_pipeline.md`](./rag_pipeline.md) |
| Frontend — responsive, Teams, comparateur | [`frontend.md`](./frontend.md) |
| Base de données | [`base_de_donnees.md`](./base_de_donnees.md) |
| API REST complète | [`api.md`](./api.md) |
| Scénarios de résilience | [`scenarios_resilience_pannes.md`](./scenarios_resilience_pannes.md) |
| Notifications & Réclamations | [`notifications_reclamations.md`](./notifications_reclamations.md) |
| Glossaire | [`glossaire.md`](./glossaire.md) |
