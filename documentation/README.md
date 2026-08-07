# Documentation — SmartLearn-Presence RAG

Ce dossier regroupe la documentation officielle du projet SmartLearn-Presence RAG, structurée pour deux publics distincts :

- **[`technique/`](./technique/)** — Pour les développeurs, ingénieurs MLOps et administrateurs système.
- **[`utilisateur/`](./utilisateur/)** — Pour les enseignants et étudiants utilisant la plateforme.

---

## 🛠️ Sommaire Technique

| Fichier | Contenu |
|---|---|
| [`architecture.md`](./technique/architecture.md) | Architecture 3-tiers, sécurité AES-256, microservices et pipelines IA |
| [`installation.md`](./technique/installation.md) | Prérequis, installation des dépendances, variables d'environnement et démarrage |
| [`api.md`](./technique/api.md) | Spécification des endpoints REST (Auth, Sessions, Vision, Engagement, RAG) |
| [`base_de_donnees.md`](./technique/base_de_donnees.md) | Schéma des tables PostgreSQL, clés étrangères et index |
| [`vision.md`](./technique/vision.md) | Microservice Vision (Reconnaissance faciale ArcFace + YOLOv8n-face) |
| [`engagement.md`](./technique/engagement.md) | Module d'analyse d'engagement SOTA (L2CS-Net + HSEmotion + OneEuroFilter) |
| [`glossaire.md`](./technique/glossaire.md) | Glossaire de tous les termes techniques et acronymes |

---

## 👨‍🏫 Sommaire Utilisateur

| Fichier | Contenu |
|---|---|
| [`prise_en_main.md`](./utilisateur/prise_en_main.md) | Inscription, connexion et premier lancement |
| [`guide_enseignant.md`](./utilisateur/guide_enseignant.md) | Tableau de bord enseignant, suivi de séance, alertes d'attention et conseils pédagogiques |
| [`faq.md`](./utilisateur/faq.md) | Foire aux questions et résolution de problèmes courants |
