# Documentation — SmartLearn-Presence

Ce dossier regroupe la documentation officielle du projet SmartLearn-Presence, structurée pour deux publics distincts :

- **[`technique/`](./technique/)** — Pour les développeurs, ingénieurs et administrateurs système.
- **[`utilisateur/`](./utilisateur/)** — Pour les enseignants, étudiants et administrateurs de scolarité utilisant la plateforme.

---

## Documentation Technique

### Architecture & Infrastructure

| Fichier | Contenu |
|---|---|
| [`architecture.md`](./technique/architecture.md) | Architecture 3-tiers, microservices, pipeline IA, choix technologiques, mode dégradé |
| [`installation.md`](./technique/installation.md) | Prérequis, installation backend/frontend, variables d'environnement, lancement |
| [`base_de_donnees.md`](./technique/base_de_donnees.md) | Schéma complet des tables PostgreSQL et collections ChromaDB |
| [`api.md`](./technique/api.md) | Référence complète de tous les endpoints REST (Auth, Vision, Sessions, Engagement, RAG, Admin, Quiz...) |
| [`glossaire.md`](./technique/glossaire.md) | Définitions de tous les termes techniques, acronymes et concepts du projet |
| [`tests.md`](./technique/tests.md) | Stratégie de tests, référence des suites pytest (Auth, Vision, Engagement, RAG) |

### Modules fonctionnels

| Fichier | Module | Contenu |
|---|---|---|
| [`auth_utilisateurs.md`](./technique/auth_utilisateurs.md) | Module 1 | Authentification JWT, gestion des comptes, RGPD, bcrypt, AES-256-GCM |
| [`reconnaissance_faciale.md`](./technique/reconnaissance_faciale.md) | Module 2 | Pipeline YOLOv8n-face → ArcFace, seuil cosinus, mode dégradé |
| [`analyse_engagement.md`](./technique/analyse_engagement.md) | Module 3 | L2CS-Net, HSEmotion, One Euro Filter, Formule CDC, alertes EWMA |
| [`rag_ingestion_knowledge_base.md`](./technique/rag_ingestion_knowledge_base.md) | Module 4 | Extraction texte, chunking, all-MiniLM-L6-v2, stockage ChromaDB |
| [`rag_pipeline.md`](./technique/rag_pipeline.md) | Module 5 | Retrieval sémantique, Dual-RAG, prompts, Gemini, persistance, publication |
| [`frontend.md`](./technique/frontend.md) | Module 6 | SPA React — espaces Enseignant, Étudiant et Admin, routage, contextes |

---

## Documentation Utilisateur

| Fichier | Contenu |
|---|---|
| [`guide_demarrage_rapide.md`](./utilisateur/guide_demarrage_rapide.md) | Démarrage en 5 minutes — lancement des 3 services et actions clés par rôle |
| [`prise_en_main.md`](./utilisateur/prise_en_main.md) | Lancement de l'application, première connexion, création des premiers comptes |
| [`guide_admin.md`](./utilisateur/guide_admin.md) | Espace scolarité — classes, cours, comptes, import CSV |
| [`guide_enseignant.md`](./utilisateur/guide_enseignant.md) | Tableau de bord, séances, engagement, RAG, publication des artefacts |
| [`guide_etudiant.md`](./utilisateur/guide_etudiant.md) | RGPD, enrôlement, présence, engagement live, séances, quiz |
| [`faq.md`](./utilisateur/faq.md) | 25 questions fréquentes et résolution de problèmes |
