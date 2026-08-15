# SmartLearn-Presence

Plateforme intelligente d'e-learning combinant **reconnaissance faciale automatique**, **analyse d'engagement en temps réel** et **recommandations pédagogiques générées par IA (RAG)**.

Développée pour l'école **ESPRIT**, la plateforme permet aux enseignants de valider automatiquement les présences, de mesurer l'attention des étudiants pendant les cours et de générer des contenus pédagogiques personnalisés à partir des supports de cours.

---

## Fonctionnalités principales

| Fonctionnalité | Description |
|---|---|
| Reconnaissance faciale | Validation automatique des présences par YOLOv8n-face + ArcFace (99,77 % précision LFW) |
| Analyse d'engagement | Score temps réel basé sur présence (YOLO), regard (L2CS-Net) et expression (HSEmotion) |
| Génération RAG | Résumé du cours, quiz QCM et recommandations pédagogiques via Google Gemini |
| Espace enseignant | Tableau de bord temps réel, alertes de décrochage, publication des artefacts |
| Espace étudiant | Validation de présence, suivi d'engagement live, accès au résumé et quiz |
| Espace admin | Gestion des classes, cours, comptes et import CSV en masse |
| Conformité RGPD | Consentement explicite, chiffrement AES-256-GCM, droit à l'oubli |

---

## Stack technique

| Couche | Technologie |
|---|---|
| Frontend | React 18 + Vite + Tailwind CSS |
| Backend API | FastAPI (Python) — port 8000 |
| Microservice IA | FastAPI (Python) — port 8001 |
| Base de données | PostgreSQL 14+ |
| Base vectorielle | ChromaDB |
| Modèles IA | YOLOv8n-face, ArcFace buffalo_l, L2CS-Net, HSEmotion ONNX |
| LLM | Google Gemini 2.5 Flash Lite |
| Embedding | all-MiniLM-L6-v2 (sentence-transformers) |

---

## Lancement rapide

### Prérequis

- Python 3.10+
- Node.js 18+
- PostgreSQL 14+

### Démarrage

```bash
# Terminal 1 — Microservice IA (port 8001)
.\venv\Scripts\Activate
pip install -r requirements.txt
python scripts/download_models.py        # une seule fois
python -m uvicorn ai_engine.api:app --host 0.0.0.0 --port 8001 --reload

# Terminal 2 — Backend principal (port 8000)
.\venv\Scripts\Activate
python -m uvicorn backend.app:app --host 0.0.0.0 --port 8000 --reload

# Terminal 3 — Frontend React (port 5173)
cd frontend
npm run dev
```

Ouvrir **http://localhost:5173** dans le navigateur.

Compte administrateur par défaut : `admin@esprit.tn` / `admin123`

---

## Variables d'environnement

Créer un fichier `.env` à la racine à partir de `.env.example` :

```env
DATABASE_URL=postgresql://postgres:MOT_DE_PASSE@localhost:5432/smartlearn
SECRET_KEY=votre_cle_secrete_jwt
ENCRYPTION_KEY=votre_cle_aes_256_base64
GEMINI_API_KEY=votre_cle_api_google_gemini
CHROMA_DB_DIR=./data/chroma_db
```

---

## Structure du projet

```
smartlearn-presence/
├── backend/            # API principale FastAPI (Auth, Sessions, Engagement, RAG, Admin...)
├── ai_engine/          # Microservice IA (YOLO, ArcFace, L2CS-Net, HSEmotion)
├── frontend/           # SPA React + Vite (espaces Enseignant, Étudiant, Admin)
├── data/               # Modèles IA, base de connaissances, ChromaDB, avatars
├── documentation/      # Documentation technique et utilisateur (17 fichiers)
├── tests/              # Tests unitaires pytest (Auth, Vision, Engagement, RAG)
├── scripts/            # Téléchargement des modèles IA
├── requirements.txt    # Dépendances Python
└── .env.example        # Modèle de configuration
```

---

## Documentation

### Démarrage utilisateur

| Guide | Description |
|---|---|
| [Démarrage rapide](./documentation/utilisateur/guide_demarrage_rapide.md) | Lancer l'application et premiers pas par rôle |
| [Guide Enseignant](./documentation/utilisateur/guide_enseignant.md) | Séances, engagement, RAG, publication |
| [Guide Étudiant](./documentation/utilisateur/guide_etudiant.md) | Présence, engagement live, quiz |
| [Guide Administrateur](./documentation/utilisateur/guide_admin.md) | Classes, cours, comptes, import CSV |
| [FAQ](./documentation/utilisateur/faq.md) | Questions fréquentes |

### Référence technique

| Document | Description |
|---|---|
| [Architecture](./documentation/technique/architecture.md) | Vue globale, microservices, pipeline IA |
| [Installation](./documentation/technique/installation.md) | Configuration complète, variables d'environnement |
| [API REST](./documentation/technique/api.md) | Référence de tous les endpoints |
| [Base de données](./documentation/technique/base_de_donnees.md) | Schéma PostgreSQL + ChromaDB |
| [Tests](./documentation/technique/tests.md) | Stratégie et référence des tests |
| [Glossaire](./documentation/technique/glossaire.md) | Définitions des termes techniques |

---

## Tests

```bash
# Lancer tous les tests
python -m pytest tests/ -v

# Par module
python -m pytest tests/test_auth/ -v
python -m pytest tests/test_vision/ -v
python -m pytest tests/test_engagement/ -v
python -m pytest tests/test_rag.py -v
```
