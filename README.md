# SmartLearn-Presence

Plateforme intelligente d'e-learning combinant **reconnaissance faciale automatique**, **analyse d'engagement en temps réel**, **recommandations pédagogiques générées par IA (RAG)** et **haute résilience aux pannes**.

Développée pour l'école **ESPRIT**, la plateforme permet aux enseignants de valider automatiquement les présences, de mesurer l'attention continue des étudiants pendant les cours en direct, de générer des contenus pédagogiques (résumés, quiz de 10 questions) à partir des supports de cours, et de gérer les réclamations et notifications en temps réel.

---

## ✨ Fonctionnalités principales

| Fonctionnalité | Description |
|---|---|
| 👤 **Reconnaissance faciale** | Validation automatique des présences par YOLOv8n-face + ArcFace (99,77 % précision LFW) avec capture de snapshot |
| 📹 **Pointage Manuel & Secours** | Prise en charge sécurisée des pannes de caméra par pointage enseignant (`+ Pointer`) avec traçabilité |
| 🧠 **Analyse d'engagement IA** | Score temps réel combinant présence continue (YOLO), regard 3D (L2CS-Net), expression (HSEmotion) et lissage One Euro Filter |
| 🛡️ **Haute Résilience (5 Pannes)** | Dégradation gracieuse en cas de panne IA (8001), tolérance aux coupures Wi-Fi, saturation Gemini et arrêt serveur |
| 🤖 **Génération RAG & Quiz** | Résumé de cours structuré, Quiz QCM calibré à **10 questions** avec explications, et recommandations pédagogiques |
| 🧠 **Apprentissage Actif RAG** | Feedback 👍/👎 individuel par recommandation — les recommandations validées sont injectées dans ChromaDB comme meilleures pratiques réutilisables dans les séances futures |
| 📊 **Comparateur de Séances** | Analyse comparative multi-séances (2 à 4 séances) sur présence, engagement, regard, alertes et scores de quiz |
| 🔵 **Intégration Microsoft Teams** | Lien Teams associé à chaque séance — accès conditionnel via gating biométrique (déverrouillage après validation par reconnaissance faciale) |
| 🎭 **Anonymisation des Visages** | Flou temps réel du flux webcam (RGPD) tout en préservant l'analyse IA en arrière-plan |
| 📷 **Compression WebP Adaptative** | Détection automatique du support WebP navigateur — frames à ~4 Ko (WebP) ou ~10 Ko (JPEG fallback) — réduit le trafic de 60 % |
| 🔔 **Notifications & Réclamations** | Flux de notifications en direct (pastille animée) et système de réclamations bidirectionnel (Étudiant ↔ Prof ↔ Admin) |
| 👨‍🏫 **Espace Enseignant** | Tableau de bord temps réel (< 2.5s), alertes de décrochage après 5 min < 50%, suivi des quiz et publication granulaire |
| 🎓 **Espace Étudiant** | Parcours guidé en 3 étapes (RGPD → Scan facial → Cours & Webcam IA), quiz interactif, accès Teams conditionnel |
| ⚙️ **Espace Administration** | Gestion des classes, cours, utilisateurs, assignations, import CSV sécurisé et arbitrage des réclamations |
| 🔒 **Sécurité & RGPD** | Consentement explicite, chiffrement AES-256-GCM, Refresh Token JWT, Rate Limiting, expiration des tokens de réinitialisation |
| 📱 **Responsive Mobile** | Interface adaptée à tous les écrans — PC, tablette et mobile — testée sur Chrome/Safari iOS et Android |

---

## 🛠️ Stack technique

| Couche | Technologie |
|---|---|
| **Frontend** | React 18 + Vite + Tailwind CSS + Recharts + Lucide Icons |
| **Backend API** | FastAPI (Python 3.10+) — port 8000 |
| **Microservice IA** | FastAPI + PyTorch + ONNX Runtime (Python) — port 8001 |
| **Base de données** | PostgreSQL 14+ (SQLAlchemy ORM) |
| **Base vectorielle** | ChromaDB (Stockage persistant des embeddings + meilleures pratiques validées) |
| **Modèles Vision IA** | YOLOv8n-face, ArcFace buffalo_l, L2CS-Net, HSEmotion ONNX |
| **LLM & Génération** | Google Gemini 2.5 Flash Lite |
| **Embeddings RAG** | all-MiniLM-L6-v2 (sentence-transformers) |
| **Compression Webcam** | WebP adaptatif (navigateurs modernes) + JPEG fallback (anciens navigateurs) |

---

## 🚀 Lancement rapide

### Prérequis

- Python 3.10+
- Node.js 18+
- PostgreSQL 14+

### Démarrage des 3 services

```bash
# Terminal 1 — Microservice IA (port 8001)
.\venv\Scripts\Activate
pip install -r requirements.txt
python scripts/download_models.py        # une seule fois au premier lancement
python -m uvicorn ai_engine.api:app --host 0.0.0.0 --port 8001 --reload

# Terminal 2 — Backend principal (port 8000)
.\venv\Scripts\Activate
python -m uvicorn backend.app:app --host 0.0.0.0 --port 8000 --reload

# Terminal 3 — Frontend React (port 5173)
cd frontend
npm install                              # une seule fois au premier lancement
npm run dev
```

Ouvrir **http://localhost:5173** dans votre navigateur.

- **Compte administrateur par défaut :** créé au premier démarrage (configurable via `DEFAULT_ADMIN_EMAIL` et `DEFAULT_ADMIN_PASSWORD` dans `.env`)
- **Comptes enseignant / étudiant :** à créer depuis l'espace Administrateur ou la page d'inscription

---

## ⚙️ Variables d'environnement

Créer un fichier `.env` à la racine à partir de `.env.example` :

```env
DATABASE_URL=postgresql://postgres:MOT_DE_PASSE@localhost:5432/smartlearn
SECRET_KEY=votre_cle_secrete_jwt
ENCRYPTION_KEY=votre_cle_aes_256_base64
GEMINI_API_KEY=votre_cle_api_google_gemini
CHROMA_DB_DIR=./data/chroma_db
VISION_SERVICE_URL=http://localhost:8001
CORS_ORIGINS=http://localhost:5173,http://localhost:3000
FRONTEND_URL=http://localhost:5173
```

---

## 📁 Structure du projet

```
smartlearn-presence/
├── backend/            # API principale FastAPI (Auth, Sessions, Engagement, RAG, Admin, Notifications, Claims...)
├── ai_engine/          # Microservice IA (YOLO, ArcFace, L2CS-Net, HSEmotion, One Euro Filter)
├── frontend/           # SPA React + Vite (Espaces Enseignant, Étudiant, Admin)
├── data/               # Modèles IA ONNX/PT, ChromaDB, avatars, supports de cours
├── documentation/      # Documentation technique et utilisateur officielle
│   ├── technique/      # Architecture, BDD, API REST, Sécurité, Résilience, Vision, Engagement, RAG, Frontend...
│   └── utilisateur/    # Guides Enseignant, Étudiant, Admin, Secours, Démarrage rapide, FAQ...
├── tests/              # Tests unitaires & intégration pytest (Auth, Vision, Engagement, RAG)
├── scripts/            # Téléchargement automatique des modèles IA et migrations
├── requirements.txt    # Dépendances Python
└── .env.example        # Modèle de configuration d'environnement
```

---

## 📚 Documentation Officielle

La documentation complète du projet est disponible dans le dossier [`documentation/`](./documentation/) :

### Guides Utilisateur
- 🚀 [Guide de démarrage rapide](./documentation/utilisateur/guide_demarrage_rapide.md)
- 👨‍🏫 [Guide Enseignant](./documentation/utilisateur/guide_enseignant.md)
- 🎓 [Guide Étudiant](./documentation/utilisateur/guide_etudiant.md)
- ⚙️ [Guide Administrateur](./documentation/utilisateur/guide_admin.md)
- 🛡️ [Guide Pannes & Recours](./documentation/utilisateur/guide_pannes_et_recours.md)
- ❓ [FAQ (30 questions/réponses)](./documentation/utilisateur/faq.md)

### Référence Technique & Architecture
- 🏗️ [Architecture Globale & Temps Réel](./documentation/technique/architecture.md)
- 🚨 [Scénarios de Résilience & Pannes](./documentation/technique/scenarios_resilience_pannes.md)
- 🔔 [Architecture Notifications & Réclamations](./documentation/technique/notifications_reclamations.md)
- 💾 [Schéma de Base de Données (PostgreSQL + ChromaDB)](./documentation/technique/base_de_donnees.md)
- 🌐 [Référence API REST (Endpoints)](./documentation/technique/api.md)
- 🔒 [Authentification, Sécurité & RGPD](./documentation/technique/auth_utilisateurs.md)
- 👤 [Pipeline de Reconnaissance Faciale](./documentation/technique/reconnaissance_faciale.md)
- 📈 [Analyse d'Engagement & Algorithmes IA](./documentation/technique/analyse_engagement.md)
- 🤖 [Pipeline RAG & Apprentissage Actif](./documentation/technique/rag_pipeline.md)
- 💻 [Architecture Frontend React SPA](./documentation/technique/frontend.md)
- 🧪 [Stratégie de Tests Automatisés](./documentation/technique/tests.md)
- 📖 [Glossaire Technique](./documentation/technique/glossaire.md)

---

## 🧪 Exécution des Tests

```bash
# Lancer toute la suite de tests
python -m pytest tests/ -v

# Par module spécifique
python -m pytest tests/test_auth/ -v
python -m pytest tests/test_engagement/ -v
python -m pytest tests/test_rag/ -v
```

---

## 📋 Extensions du Cahier des Charges — Implémentées

| Extension | Description | Statut |
|---|---|---|
| 🔵 **Intégration Microsoft Teams** | Lien Teams par séance + gating biométrique (Teams verrouillé tant que présence non validée) | ✅ |
| 📷 **Compression WebP Adaptative** | Détection automatique WebP/JPEG — réduction 60% du trafic webcam | ✅ |
| 📊 **Comparateur Analytique** | Comparaison multi-séances sur 5 métriques clés avec graphiques Recharts | ✅ |
| 🧠 **Apprentissage Actif RAG** | Feedback 👍/👎 individuel par recommandation — injection ChromaDB des meilleures pratiques | ✅ |
| 🎭 **Anonymisation des Visages** | Flou webcam temps réel (RGPD) avec préservation de l'analyse IA | ✅ |
| 📱 **Responsive Mobile** | Interface web adaptée mobile/tablette — accessible depuis n'importe quel navigateur | ✅ |
