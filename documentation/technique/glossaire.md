# Glossaire technique — SmartLearn-Presence RAG

Ce glossaire regroupe les acronymes et termes techniques utilisés dans la documentation du projet. Il est basé sur l'Annexe F du cahier des charges et enrichi au fur et à mesure du développement.

## Termes et Acronymes

| Acronyme / Terme | Signification | Explication dans le contexte du projet |
|---|---|---|
| **RAG** | Retrieval-Augmented Generation | Technique IA qui consiste à récupérer des documents pertinents dans une base de connaissances (ChromaDB) avant de les fournir au LLM pour générer une réponse contextualisée. C'est le cœur du système de recommandations pédagogiques. |
| **LLM** | Large Language Model | Modèle de langage de grande taille. Dans ce projet : Google Gemini API (ou Llama 3.1 en secours). Utilisé pour générer les recommandations pédagogiques à partir du contexte récupéré par le RAG. |
| **MTCNN** | Multi-task Cascaded Convolutional Networks | Réseau de neurones convolutif utilisé pour détecter les visages dans un flux vidéo. Première étape du pipeline de reconnaissance faciale. |
| **YOLO** | You Only Look Once | Algorithme de détection d'objets en temps réel (ici utilisé pour la détection de visages). Alternative à MTCNN, plus rapide pour des flux vidéo à haute cadence. |
| **LMS** | Learning Management System | Système de gestion de l'apprentissage (ex. Blackboard, Moodle). Une intégration LMS est listée en extension possible dans le cahier des charges. |
| **API** | Application Programming Interface | Interface de programmation qui permet à deux logiciels de communiquer. Dans ce projet, FastAPI expose une API REST que le frontend Streamlit appelle. |
| **Vector DB** | Base de données vectorielle | Base de données optimisée pour stocker et interroger des vecteurs numériques (embeddings). Dans ce projet : ChromaDB. |
| **TSE** | Threshold-based Shannon Entropy | Mesure d'entropie à seuil, utilisée dans certains travaux de recherche pour évaluer la distribution de l'engagement. Mentionné dans la bibliographie. |
| **JWT** | JSON Web Token | Jeton d'authentification signé numériquement. Utilisé pour sécuriser les routes de l'API FastAPI sans stocker d'état côté serveur. |
| **ORM** | Object-Relational Mapper | Couche logicielle qui traduit des objets Python en requêtes SQL. Dans ce projet : SQLAlchemy. Permet d'interagir avec PostgreSQL sans écrire de SQL brut. |
| **Embedding** | Représentation vectorielle | Transformation d'une donnée (visage, texte) en un vecteur numérique de haute dimension. Permet des comparaisons mathématiques (similarité cosinus). |
| **Similarité cosinus** | — | Mesure de la proximité entre deux vecteurs (entre 0 et 1). Utilisée pour comparer l'embedding facial d'un étudiant inconnu avec ceux enregistrés en base. Seuil de validation : **> 0.6**. |
| **EmotionLLM** | — | Modèle HuggingFace utilisé pour analyser l'expression faciale et la direction du regard d'un étudiant, afin de calculer son score d'engagement. |
| **InsightFace** | — | Bibliothèque Python open-source pour l'extraction d'embeddings faciaux (modèle `buffalo_l`). Utilisée dans le module Vision du backend. |
| **Chunking** | — | Découpage d'un document en petits fragments (ici 500 caractères, chevauchement 50) avant de les indexer dans ChromaDB. |
| **RGPD** | Règlement Général sur la Protection des Données | Réglementation européenne sur la protection des données personnelles. Les données biométriques (visages) sont des données sensibles (Article 9) : elles nécessitent un consentement explicite et un chiffrement (AES-256). |
| **AES-256** | Advanced Encryption Standard (256 bits) | Algorithme de chiffrement symétrique utilisé pour chiffrer les embeddings faciaux stockés en base de données (`FACE_EMBEDDINGS`). |

---
🚧 **TODO** — à enrichir au fur et à mesure :
- [ ] Ajouter les termes spécifiques au frontend Streamlit une fois développé
- [ ] Ajouter une définition du format JSON retourné par l'API (voir [`api.md`](./api.md))
