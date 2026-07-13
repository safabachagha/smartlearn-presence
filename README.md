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

```
smartlearn-presence/
├── backend/            # API FastAPI (Auth, Vision, Engagement, RAG)
├── frontend/           # Interface Streamlit (tableau de bord enseignant)
├── data/               # Base vectorielle ChromaDB + photos de référence
├── documentation/      # Documentation technique et utilisateur
├── documents/          # Cahier des charges et annexes
├── tests/              # Tests unitaires
├── requirements.txt
└── README.md
```

## Installation rapide

```bash
# 1. Créer et activer l'environnement virtuel
python -m venv venv
venv\Scripts\activate        # Windows

# 2. Installer les dépendances
pip install -r requirements.txt

# 3. Configurer les variables d'environnement
copy .env.example .env
# Renseigner les clés dans .env

# 4. Lancer le backend
uvicorn backend.app:app --reload --port 8000

# 5. Lancer le frontend (second terminal)
streamlit run frontend/app.py
```

> 📖 Pour le détail complet de l'installation, voir [`documentation/technique/installation.md`](./documentation/technique/installation.md).
