# SmartLearn-Presence RAG 🎓

Plateforme intelligente de E-Learning combinant **reconnaissance faciale automatique**, **analyse d'engagement en temps réel** et **recommandations pédagogiques générées par IA (RAG)**.

## 📈 État du projet (Semaine 2 complétée)

| Phase / Semaine | Intitulé | Statut | Livrables |
|---|---|---|---|
| **Semaine 1** | Conception & Architecture | ✅ Terminée | Architecture technique, initialisation du dépôt, configuration PostgreSQL |
| **Semaine 2** | Gestion des Utilisateurs & Séances | ✅ Terminée | Base de données PostgreSQL, Authentification JWT, CRUD utilisateurs, Gestion des Séances |
| **Semaine 3** | Vision & Reconnaissance Faciale | ⏳ Prochaine étape | Embeddings faciaux, comparaison cosinus, enregistrement présence |


## Documentation

| Type | Lien |
|---|---|
| 📐 Architecture technique | [`documentation/technique/architecture.md`](./documentation/technique/architecture.md) |
| ⚙️ Installation & configuration | [`documentation/technique/installation.md`](./documentation/technique/installation.md) |
| 🗄️ Base de données | [`documentation/technique/base_de_donnees.md`](./documentation/technique/base_de_donnees.md) |
| 🔌 API Endpoints | [`documentation/technique/api.md`](./documentation/technique/api.md) |
| 📚 Glossaire | [`documentation/technique/glossaire.md`](./documentation/technique/glossaire.md) |
| 👩‍🏫 Guide enseignant | [`documentation/utilisateur/guide_enseignant.md`](./documentation/utilisateur/guide_enseignant.md) |

## Structure du Projet

```text
smartlearn-presence/
├── backend/            # Microservice Métier FastAPI (Auth, Sessions, Présence, RAG)
├── ai_engine/          # Microservice IA (Face Recognition + Engagement)
├── frontend/           # Interface Utilisateur (React / Vite)
├── data/               # Base RAG, Modèles IA, Visages et Avatars
├── documentation/      # Documentation technique et utilisateur
├── documents/          # Cahier des charges et annexes
├── tests/              # Tests unitaires automatisés
├── requirements.txt
└── README.md
```

## Lancement rapide des services

```bash
# 1. Microservice IA (Port 8001)
uvicorn ai_engine.api:app --port 8001 --reload

# 2. Microservice Backend Métier (Port 8000)
uvicorn backend.app:app --port 8000 --reload

# 3. Application Frontend (Port 5173 / 3000)
cd frontend && npm run dev
```

> 📖 Pour le détail complet de l'installation, voir [`documentation/technique/installation.md`](./documentation/technique/installation.md).
