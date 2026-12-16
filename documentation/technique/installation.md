# Installation & Configuration

## Prérequis

| Outil | Version minimale | Rôle |
|---|---|---|
| Python | 3.10+ | Backend + AI Engine |
| Node.js | 18+ | Frontend React |
| PostgreSQL | 14+ | Base de données relationnelle |
| Git | — | Gestion du code source |

---

## Structure du projet

```
smartlearn-presence/
├── backend/                    # API principale FastAPI (port 8000)
│   ├── app.py                  # Point d'entrée — création tables + compte admin
│   ├── config/                 # Database, security, crypto
│   ├── models/                 # Modèles ORM SQLAlchemy
│   ├── auth/                   # Authentification JWT
│   ├── sessions/               # Gestion des séances
│   ├── vision/                 # Orchestration reconnaissance faciale
│   ├── engagement/             # Analyse d'attention
│   ├── rag/                    # Pipeline RAG (ingestion + génération)
│   ├── classes/                # Hiérarchie Classes → Cours
│   ├── courses/                # Gestion des cours
│   ├── student/                # Espace étudiant
│   ├── admin/                  # Administration scolarité
│   └── quiz/                   # Soumissions quiz
├── ai_engine/                  # Microservice IA (port 8001)
│   ├── api.py                  # FastAPI AI Engine
│   ├── face_recognition/       # YOLO + ArcFace
│   └── engagement/             # L2CS-Net + HSEmotion + One Euro Filter
├── frontend/                   # SPA React + Vite (port 5173)
│   ├── src/
│   │   ├── pages/              # Pages par rôle
│   │   ├── components/         # Composants réutilisables
│   │   ├── context/            # AuthContext, ThemeContext, ToastContext
│   │   └── lib/api.js          # Client HTTP centralisé
│   └── package.json
├── data/
│   ├── models/                 # Poids des modèles IA (YOLO, L2CS-Net)
│   ├── knowledge_base/         # knowledge_base_50_entries.json
│   ├── chroma_db/              # Base vectorielle ChromaDB
│   ├── avatars/                # Photos de profil
│   └── faces/                  # Snapshots de présence
├── requirements.txt            # Dépendances Python
└── .env                        # Variables d'environnement (non versionné)
```

---

## Installation Backend (Python)

```bash
# 1. Cloner le dépôt
git clone <url-du-repo>
cd smartlearn-presence

# 2. Créer et activer l'environnement virtuel
python -m venv venv
venv\Scripts\activate          # Windows
source venv/bin/activate       # Linux / macOS

# 3. Installer les dépendances Python
pip install -r requirements.txt

# 4. Télécharger les modèles IA
python scripts/download_models.py
```

---

## Installation Frontend (Node.js)

```bash
cd frontend
npm install
```

---

## Configuration — Variables d'environnement

Créer un fichier `.env` à la racine du projet en s'appuyant sur `.env.example` :

```env
# ── Base de données ─────────────────────────────────────────────────
DATABASE_URL=postgresql://postgres:MOT_DE_PASSE@localhost:5432/smartlearn

# ── Sécurité JWT ────────────────────────────────────────────────────
SECRET_KEY=votre_cle_secrete_jwt_longue_et_aleatoire
ALGORITHM=HS256
JWT_EXPIRE_MINUTES=30

# ── Chiffrement biométrique ─────────────────────────────────────────
# Clé AES-256 encodée en Base64 (exactement 32 octets décodés)
# Générer avec : python -c "import os,base64; print(base64.b64encode(os.urandom(32)).decode())"
ENCRYPTION_KEY=votre_cle_aes_256_base64_ici

# ── Module RAG ──────────────────────────────────────────────────────
GEMINI_API_KEY=votre_cle_api_google_gemini
CHROMA_DB_DIR=./data/chroma_db

# ── Modèles IA ──────────────────────────────────────────────────────
YOLO_MODEL_PATH=./data/models/yolov8n-face.pt
YOLO_CONFIDENCE_THRESHOLD=0.50
FACE_MATCH_THRESHOLD=0.50
L2CS_MODEL_PATH=./data/models/l2cs_net.pth

# ── Seuils d'engagement ─────────────────────────────────────────────
ENGAGEMENT_ALPHA=0.4
ENGAGEMENT_BETA=0.3
ENGAGEMENT_GAMMA=0.3
ENGAGEMENT_THRESHOLD=50.0

# ── SMTP (optionnel — mode simulation console si absent) ────────────
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=votre_email@gmail.com
SMTP_PASSWORD=votre_mot_de_passe_app
```

Créer également `frontend/.env` :

```env
VITE_API_BASE_URL=http://localhost:8000/api/v1
VITE_VISION_SERVICE_URL=http://localhost:8001
```

---

## Initialisation de la base de données PostgreSQL

```bash
# Créer la base de données
psql -U postgres -c "CREATE DATABASE smartlearn;"

# Les tables sont créées automatiquement au démarrage du backend
# via Base.metadata.create_all(bind=engine)
```

---

## Lancement

Trois terminaux sont nécessaires pour un environnement de développement complet :

```bash
# Terminal 1 — Backend principal (FastAPI port 8000)
uvicorn backend.app:app --reload --port 8000

# Terminal 2 — Microservice AI Engine (port 8001)
uvicorn ai_engine.api:app --reload --port 8001

# Terminal 3 — Frontend React (port 5173)
cd frontend
npm run dev
```

L'application est accessible sur `http://localhost:5173`.

La documentation Swagger de l'API est disponible sur `http://localhost:8000/docs`.

---

## Compte administrateur par défaut

Au premier démarrage, si aucun compte `admin` n'existe en base, le backend crée automatiquement :

| Champ | Valeur |
|---|---|
| Email | `admin@esprit.tn` (ou `DEFAULT_ADMIN_EMAIL` dans `.env`) |
| Mot de passe | Défini via `DEFAULT_ADMIN_PASSWORD` dans `.env` (par défaut en dev uniquement) |
| Rôle | `admin` |

**Changer ce mot de passe immédiatement après le premier démarrage en production.**

---

## Sécurité des données

| Mesure | Implémentation |
|---|---|
| Mots de passe | Hachage bcrypt avec sel aléatoire — jamais stockés en clair |
| Embeddings faciaux | Chiffrement AES-256-GCM avant écriture en BDD |
| Tokens JWT | Durée de vie 30 minutes, signés HS256 |
| SMTP | Connexion TLS/SSL selon le port configuré |
| CORS | À restreindre aux domaines autorisés en production (`allow_origins`) |

---

## Dépendances Python principales

```
# Vision & IA
opencv-python
insightface
ultralytics
torch
torchvision
hsemotion-onnx
mediapipe

# RAG
chromadb
sentence-transformers
langchain-text-splitters
pdfplumber
python-pptx
python-docx
requests

# Backend
fastapi
uvicorn[standard]
sqlalchemy
psycopg2-binary
python-jose[cryptography]
bcrypt
pydantic[email]
python-dotenv
httpx
cryptography

# Frontend (Node.js)
react@18
react-router-dom@6
tailwindcss@3
recharts
lucide-react
vite@5
```

---

## Build de production (Frontend)

```bash
cd frontend
npm run build
# Les fichiers statiques sont générés dans frontend/dist/
# À servir via Nginx ou un CDN
```
