# Architecture technique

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
| Présentation | React 18 + Vite | SPA — espaces Enseignant, Étudiant et Admin |
| Métier | FastAPI (backend :8000) + AI Engine (microservice :8001) | Auth · Vision · Engagement · RAG · Classes · Admin |
| Accès aux données | PostgreSQL 14+ + ChromaDB | Données relationnelles + stockage vectoriel |

---

## Décomposition des services backend

Le backend FastAPI est découpé par domaine métier. Chaque service est responsable d'un périmètre fonctionnel complet :

| Service | Responsabilité | Bibliothèques clés |
|---|---|---|
| **Auth** | Authentification JWT, gestion des comptes, consentement RGPD, reset MDP | `python-jose`, `bcrypt` |
| **Vision** | Orchestration de la reconnaissance faciale (délègue au microservice AI Engine) | `httpx` |
| **Engagement** | Réception des frames, persistance et alertes EWMA | `sqlalchemy`, `numpy` |
| **RAG** | Ingestion, retrieval, génération d'artefacts pédagogiques | `chromadb`, `sentence-transformers`, `requests` |
| **Sessions** | Cycle de vie des séances, publication des artefacts | `sqlalchemy` |
| **Classes / Cours** | Hiérarchie pédagogique Classes → Cours → Séances | `sqlalchemy` |
| **Student** | Endpoints dédiés à l'espace étudiant | `sqlalchemy` |
| **Admin** | KPIs globaux, import CSV, gestion des comptes | `sqlalchemy` |
| **Quiz** | Soumission et résultats du quiz QCM | `sqlalchemy` |

### Microservice AI Engine (port 8001)

Le microservice AI Engine est **indépendant du backend principal**. Il regroupe tout le traitement IA lourd :

- Détection faciale : **YOLOv8n-face** (Ultralytics)
- Extraction d'embedding : **ArcFace buffalo_l** (InsightFace ResNet-100, 512 dims)
- Estimation du regard : **L2CS-Net** (ResNet-50, GazeCapture)
- Reconnaissance d'émotions : **HSEmotion ONNX** (EfficientNet)
- Lissage temporel : **One Euro Filter** (Casiez et al. 2012)

Il ne communique jamais directement avec la base de données. C'est toujours le backend principal qui orchestre et persiste.

---

## Choix technologiques

| Composant | Technologie retenue | Alternatives | Justification |
|---|---|---|---|
| **Backend API** | FastAPI | Flask, Django REST | Natif asynchrone, génération Swagger automatique, validation Pydantic stricte |
| **Frontend** | React 18 + Vite | Streamlit, Vue.js | SPA modulaire, réactif pour webcam et temps réel, composants riches |
| **Base vectorielle** | ChromaDB | FAISS, Pinecone, PGVector | Open source, hébergement local, intégration native sentence-transformers |
| **SGBD relationnel** | PostgreSQL 14+ | MySQL, SQLite | UUID natif, contraintes relationnelles fortes, standard production |
| **Reconnaissance faciale** | InsightFace ArcFace buffalo_l | dlib, OpenCV EigenFaces | 99,77 % LFW benchmark, robuste aux visages partiellement masqués |
| **Détection faciale** | YOLOv8n-face | MTCNN, RetinaFace | Nano — vitesse CPU optimale, landmarks 5 points pour alignement précis |
| **Estimation du regard** | L2CS-Net ResNet-50 | OpenFace, iTracker | Entraîné sur GazeCapture (2,4M images), prédiction yaw/pitch en degrés |
| **Émotions** | HSEmotion ONNX | DeepFace, FER+ | 1er prix ABAW-10, modèle VAD avec valence directe |
| **LLM génération** | Google Gemini 2.5 Flash Lite | Llama 3.1, GPT-4 | API cloud rapide, température 0.3, 4096 tokens sortie |

---

## Besoins non fonctionnels

### Performance

| Métrique | Objectif | Résultat mesuré |
|---|---|---|
| Latence reconnaissance faciale totale | < 2 000 ms | 800–1 500 ms sur CPU |
| Latence détection YOLO | < 500 ms | 100–300 ms |
| Latence extraction ArcFace | < 800 ms | 200–500 ms |
| Requêtes simultanées | 50 étudiants en début de séance | — |
| Temps de réponse RAG | < 5 s | Dépend de l'API Gemini |

### Sécurité & RGPD

| Aspect | Mesure |
|---|---|
| Consentement explicite | `consent_given = false` par défaut, toggle RGPD obligatoire |
| Chiffrement au repos | AES-256-GCM sur les embeddings faciaux (colonne BYTEA) |
| Transit | HTTPS / TLS — configuration production |
| Authentification | JWT HS256, durée 30 minutes |
| Droit à l'oubli | `DELETE /vision/face` supprime l'embedding et révoque le consentement |
| LLM externe | Aucune donnée personnelle transmise à l'API Gemini |

---

## Déploiement

Répartition physique sur 3 nœuds :

| Nœud | Composants | Port |
|---|---|---|
| Poste client | Navigateur React, webcam | — |
| Serveur d'application | FastAPI (:8000) + AI Engine (:8001) + ChromaDB (local) | 8000, 8001 |
| Serveur de données | PostgreSQL | 5432 |

---

## Pipeline de traitement IA

Du flux webcam à la recommandation générée, le traitement se scinde en deux branches parallèles :

```
Frame webcam
     │
     ▼
AI Engine :8001
     │
     ├── Branche Reconnaissance (présence)
     │       YOLOv8n-face → Crop/Align → ArcFace 512 dims
     │       → Comparaison cosinus (seuil 0.50)
     │       → Enregistrement présence (table attendances)
     │
     └── Branche Engagement (attention)
             YOLOv8n-face → L2CS-Net (yaw, pitch) → HSEmotion (valence)
             → One Euro Filter (lissage) → Formule CDC
             → Score [0–100] → Alertes EWMA (seuil 60%)
                                          ↓
                            Fin de séance → Dual RAG
                            ├── RAG Cours  → Résumé + Quiz (Gemini)
                            └── RAG KB     → Recommandations pédagogiques
```

---

## Gestion du mode dégradé

Si le microservice AI Engine est indisponible pendant une séance :

1. Le frontend interroge `GET /vision/status` toutes les 6 secondes.
2. Détection de `vision_service_available = false` → alerte rouge tableau de bord enseignant.
3. L'enseignant valide manuellement la présence via `POST /sessions/{id}/manual-attend` (email de l'étudiant).
4. La présence est enregistrée avec `recognition_score = null` (mode dégradé tracé).
5. Quand le service revient, une notification verte s'affiche automatiquement.

Le cours n'est jamais bloqué par une défaillance technique.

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
| Analyse d'engagement | [`analyse_engagement.md`](./analyse_engagement.md) |
| Ingestion base de connaissances | [`rag_ingestion_knowledge_base.md`](./rag_ingestion_knowledge_base.md) |
| Pipeline RAG (retrieval + génération) | [`rag_pipeline.md`](./rag_pipeline.md) |
| Frontend (interfaces utilisateur) | [`frontend.md`](./frontend.md) |
| Base de données | [`base_de_donnees.md`](./base_de_donnees.md) |
| API REST complète | [`api.md`](./api.md) |
| Installation & configuration | [`installation.md`](./installation.md) |
| Glossaire | [`glossaire.md`](./glossaire.md) |


---

### 5. Matrice de Résilience & Flux Temps Réel

L'architecture 3-tiers intègre désormais :
- **Synchronisation Haute Fréquence (< 2.5s) :** Transmission instantanée des publications de cours, soumissions de quiz, et changements d'états de séances.
- **Résilience Multi-Niveaux :** Dégradation gracieuse en cas de panne de l'AI Engine (8001), tolérance aux coupures réseau, gestion d'erreurs d'API Cloud externes (Gemini), et persistance immédiate dans PostgreSQL.
- **Modules Complémentaires :** Intégration native des modules de Notifications et de Réclamations avec traçabilité complète.
