# Documentation — SmartLearn-Presence

Ce dossier regroupe la documentation officielle complète du projet **SmartLearn-Presence**, structurée pour deux publics distincts :

- **[`technique/`](./technique/)** — Pour les développeurs, ingénieurs IA et administrateurs système.
- **[`utilisateur/`](./utilisateur/)** — Pour les enseignants, étudiants et administrateurs utilisant la plateforme.

---

## 🛠️ Documentation Technique

### Architecture, Sécurité & Résilience

| Fichier | Contenu |
|---|---|
| [`architecture.md`](./technique/architecture.md) | Architecture 3-tiers, microservices, pipeline IA, choix technologiques, flux temps réel |
| [`scenarios_resilience_pannes.md`](./technique/scenarios_resilience_pannes.md) | **[NOUVEAU]** Détail des 5 scénarios de tolérance aux pannes et haute disponibilité |
| [`installation.md`](./technique/installation.md) | Prérequis, installation backend/frontend/IA, variables d'environnement, lancement |
| [`base_de_donnees.md`](./technique/base_de_donnees.md) | Schéma complet PostgreSQL (tables `users`, `sessions`, `attendances`, `notifications`, `claims`...) et ChromaDB |
| [`api.md`](./technique/api.md) | Référence exhaustive de tous les endpoints REST (Auth, Sessions, Vision, Engagement, RAG, Quiz, Notifications, Claims) |
| [`tests.md`](./technique/tests.md) | Stratégie de tests automatisés, suites pytest (Auth, Vision, Engagement, RAG) et tests d'isolation |
| [`glossaire.md`](./technique/glossaire.md) | Définitions de tous les termes techniques, modèles IA, acronymes et formules mathématiques |

### Modules Fonctionnels

| Fichier | Module | Contenu |
|---|---|---|
| [`auth_utilisateurs.md`](./technique/auth_utilisateurs.md) | Module 1 | Authentification JWT, Refresh Tokens, Expiration Password, RGPD, Rate Limiting, bcrypt, AES-256 |
| [`reconnaissance_faciale.md`](./technique/reconnaissance_faciale.md) | Module 2 | Pipeline YOLOv8n-face → ArcFace 512D, Snapshots de présence, Pointage Manuel, Reconnexion |
| [`analyse_engagement.md`](./technique/analyse_engagement.md) | Module 3 | L2CS-Net, HSEmotion, One Euro Filter par étudiant, Formule CDC, Alertes EWMA, Présence continue IA |
| [`rag_ingestion_knowledge_base.md`](./technique/rag_ingestion_knowledge_base.md) | Module 4 | Ingestion PDF/PPTX, chunking sémantique, all-MiniLM-L6-v2, stockage vectoriel ChromaDB |
| [`rag_pipeline.md`](./technique/rag_pipeline.md) | Module 5 | Retrieval sémantique, Dual-RAG, Quiz 10 questions, Résumé, Recommandations pédagogiques, Gemini |
| [`frontend.md`](./technique/frontend.md) | Module 6 | SPA React — Espaces Enseignant, Étudiant et Admin, Polling silencieux, Webcam stabilisée |
| [`notifications_reclamations.md`](./technique/notifications_reclamations.md) | Module 7 | **[NOUVEAU]** Architecture des flux de Notifications et de Réclamations bidirectionnelles |

---

## 👥 Documentation Utilisateur

| Fichier | Contenu |
|---|---|
| [`guide_demarrage_rapide.md`](./utilisateur/guide_demarrage_rapide.md) | Démarrage en 5 minutes — lancement des services et actions clés par rôle |
| [`prise_en_main.md`](./utilisateur/prise_en_main.md) | Première connexion, création des comptes et configuration initiale |
| [`guide_enseignant.md`](./utilisateur/guide_enseignant.md) | Tableau de bord en direct, séances, pointage manuel, Quiz 10 questions, résumé, réclamations |
| [`guide_etudiant.md`](./utilisateur/guide_etudiant.md) | Parcours guidé en 3 étapes, scan facial, webcam live, quiz interactif, téléchargement cours, réclamations |
| [`guide_admin.md`](./utilisateur/guide_admin.md) | Espace Administration — classes, cours, comptes, import CSV, gestion centralisée des réclamations |
| [`guide_pannes_et_recours.md`](./utilisateur/guide_pannes_et_recours.md) | **[NOUVEAU]** Guide de secours : caméra HS, coupure internet, démarches de réclamation |
| [`faq.md`](./utilisateur/faq.md) | Foire aux questions enrichie (28 questions et réponses pratiques) |
