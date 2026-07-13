# Documentation — SmartLearn-Presence RAG

Ce dossier regroupe la documentation du projet, séparée en deux publics distincts :

- **[`technique/`](./technique/)** — pour un développeur qui installe, maintient ou fait évoluer le code.
- **[`utilisateur/`](./utilisateur/)** — pour l'enseignant qui utilise la plateforme au quotidien.

## Sommaire technique
| Fichier | Contenu |
|---|---|
| [`architecture.md`](./technique/architecture.md) | Architecture 3-tiers, sécurité, déploiement, modélisation des données, pipeline IA |
| [`installation.md`](./technique/installation.md) | Prérequis, dépendances, configuration, lancement du projet |
| [`api.md`](./technique/api.md) | Endpoints des 4 services backend (Auth, Vision, Engagement, RAG) |
| [`base_de_donnees.md`](./technique/base_de_donnees.md) | Schéma des tables PostgreSQL, relations, contraintes |
| [`glossaire.md`](./technique/glossaire.md) | Définition de tous les acronymes et termes techniques du projet |

## Sommaire utilisateur
| Fichier | Contenu |
|---|---|
| [`prise_en_main.md`](./utilisateur/prise_en_main.md) | Connexion, démarrage d'une séance |
| [`guide_enseignant.md`](./utilisateur/guide_enseignant.md) | Lecture du tableau de bord, alertes, recommandations |
| [`faq.md`](./utilisateur/faq.md) | Questions fréquentes |

> 📌 Ce dossier est vivant : chaque module documenté ici doit être mis à jour dès qu'il est développé, pas seulement en fin de stage (semaine 10). Les sections marquées `🚧 TODO` sont à compléter au fur et à mesure de l'avancement du code.
