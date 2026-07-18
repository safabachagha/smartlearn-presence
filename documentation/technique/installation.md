# Installation & configuration

## Prérequis

| Outil | Version minimale |
|---|---|
| Python | 3.9+ |
| PostgreSQL | 14+ (SGBD relationnel retenu pour le projet) |
| Git | — |

## Dépendances Python (`requirements.txt`)

```txt
# Vision
opencv-python>=4.8.0
insightface>=0.7.0
ultralytics>=8.0.0
mtcnn>=0.1.1

# RAG
chromadb>=0.4.0
sentence-transformers>=2.2.0
llama-index>=0.10.0
langchain>=0.1.0

# Backend
fastapi>=0.104.0
uvicorn>=0.24.0
sqlalchemy>=2.0.0
psycopg2-binary>=2.9.9
python-jose[cryptography]>=3.3.0
passlib[bcrypt]>=1.7.4

# Frontend
streamlit>=1.29.0

# Utilitaires
python-dotenv>=1.0.0
pytest>=7.2.0
pydantic>=2.0.0
email-validator>=2.0.0
```

## Étapes d'installation

```bash
# 1. Cloner le dépôt
git clone <url-du-repo>
cd smartlearn-presence

# 2. Créer et activer un environnement virtuel
python -m venv venv
venv\Scripts\activate      # Sur Windows (PowerShell/CMD)

# 3. Installer les dépendances
pip install -r requirements.txt

# 4. Configurer les variables d'environnement
# Créer un fichier .env à la racine et le remplir (voir section suivante)

# 5. Initialiser la base de données PostgreSQL
# - Créer une base de données 'smartlearn' sur votre serveur PostgreSQL
# - Ouvrir DBeaver ou pgAdmin
# - Ouvrir l'éditeur SQL sur la base 'smartlearn' et exécuter le script SQL complet
#   (le script de création des tables se trouve dans documentation/technique/base_de_donnees.md)

# 6. Lancer le backend (FastAPI)
uvicorn backend.app:app --reload --port 8000
```

## Variables d'environnement (`.env`)

```env
DATABASE_URL=postgresql://postgres:VOTRE_MOT_DE_PASSE@localhost:5432/smartlearn
SECRET_KEY=votre_cle_secrete_pour_jwt_tres_longue_et_aleatoire
ALGORITHM=HS256
JWT_EXPIRE_MINUTES=30
GEMINI_API_KEY=votre_cle_api_gemini
CHROMA_DB_DIR=./data/chromadb
ENCRYPTION_KEY_AES=votre_cle_aes_256_base64
```

## Sécurité des données et Stockage

Pour répondre aux exigences RGPD et aux bonnes pratiques de sécurité, l'application met en place les mécanismes suivants :

* **Chiffrement au repos (AES-256)** : Les vecteurs biométriques (embeddings faciaux) ne sont jamais stockés en clair. Ils sont chiffrés en base de données à l'aide de l'algorithme AES-256 (`ENCRYPTION_KEY_AES`). En cas de fuite de la base de données, les visages ne peuvent pas être reconstitués sans la clé serveur.
* **Hachage des mots de passe** : Les mots de passe sont hachés via `bcrypt` (bibliothèque `passlib`).
* **Politique de session (JWT)** : L'authentification utilise des JSON Web Tokens avec une durée de vie strictement limitée à **30 minutes** (`JWT_EXPIRE_MINUTES=30`), adaptée à la durée typique d'un cours pour éviter les sessions fantômes.

## Structure du projet actuel

```
smartlearn-presence/
├── backend/
│   ├── app.py                # Point d'entrée principal FastAPI
│   ├── config/               # Paramètres (connexion DB, sécurité)
│   │   ├── database.py
│   │   └── security.py
│   ├── models/               # Modèles ORM SQLAlchemy
│   │   ├── __init__.py
│   │   ├── user.py
│   │   ├── face_embedding.py
│   │   └── session.py
│   ├── auth/                 # Service d'authentification (register, login, me, consent)
│   └── sessions/             # Service de gestion des cours et séances
├── documentation/            # Documentation technique et utilisateur
├── requirements.txt          # Fichier des paquets requis
└── .env                      # Variables locales d'environnement
```

---
🚧 **TODO** — à compléter au fur et à mesure du développement :
- [ ] Dockerfile / docker-compose pour la mise en conteneur en production
- [ ] Automatisation des migrations de base de données avec Alembic
