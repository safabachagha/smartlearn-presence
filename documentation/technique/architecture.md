# Architecture technique

## État de l'art

Ce projet s'inspire de travaux existants dans le domaine de l'e-learning intelligent :
* **Insight-Ed** : Utilise MTCNN et EmotionLLM pour l'analyse de sentiment.
* **Parrot** : Intègre une reconnaissance faciale avec **anonymisation via DeepPrivacy2** et un pipeline RAG basé sur les supports de cours.
* **ACE** : Utilise YOLO et InsightFace pour la vérification d'identité.

## Vue d'ensemble

SmartLearn-Presence RAG est une application **client-serveur en architecture 3-tiers** :

| Couche | Technologie | Rôle |
|---|---|---|
| Présentation | Streamlit | Interface web, tableau de bord enseignant |
| Métier | FastAPI (4 services) | Auth · Vision · Engagement · RAG |
| Accès aux données | PostgreSQL + ChromaDB | Données relationnelles + stockage vectoriel |

![Architecture n-tiers avec sécurité](./assets/architecture.png)

## Les 4 services métier

Le backend FastAPI est découpé par capacité métier (et non en MVC), chaque service étant responsable d'un domaine complet :

| Service | Responsabilité | Bibliothèque clé |
|---|---|---|
| **Auth** | Authentification, gestion des comptes, consentement RGPD | JWT |
| **Vision** | Détection et reconnaissance faciale | InsightFace |
| **Engagement** | Analyse de l'attention (regard, expression) | EmotionLLM |
| **RAG** | Génération des recommandations pédagogiques | LlamaIndex |

## Choix technologiques

Voici les justifications des technologies retenues pour les différentes couches de l'application :

| Composant | Technologie Choisie | Principales Alternatives | Justification du Choix |
|---|---|---|---|
| **Backend API** | **FastAPI** | Flask, Django REST | FastAPI est natif asynchrone (meilleures performances), génère la documentation Swagger automatiquement (essentiel pour le test) et utilise Pydantic pour une validation stricte des données. |
| **Interface (Frontend)** | **Streamlit** | React, Vue.js, Django Templates | Streamlit permet de développer rapidement des tableaux de bord interactifs pour la data science/IA directement en Python, ce qui accélère la livraison sans nécessiter de compétence avancée en JavaScript. |
| **Base Vectorielle** | **ChromaDB** | FAISS, Pinecone, PGVector | ChromaDB est optimisée pour s'intégrer nativement avec LlamaIndex et LangChain. Contrairement à Pinecone, elle peut être hébergée localement sans coût (open source). |
| **SGBD Relationnel** | **PostgreSQL** | MySQL, SQLite | PostgreSQL est le standard de l'industrie pour les applications de production, robuste pour les liaisons complexes et supporte nativement le type UUID et les contraintes relationnelles fortes. |
| **Reconnaissance** | **InsightFace** | dlib, OpenCV EigenFaces | InsightFace (ArcFace) offre la meilleure précision sur des visages partiellement masqués ou inclinés par rapport aux algorithmes traditionnels. |

## Besoins non fonctionnels

### Performance

Pour garantir une expérience fluide à l'enseignant et aux étudiants, les objectifs suivants de performance ont été fixés :
* **Latence reconnaissance faciale** : < 2s (pour que l'étudiant ne patiente pas lors de la validation d'identité).
* **Nombre de requêtes simultanées** : Jusqu'à 50 étudiants se connectant en début de séance de manière concurrente.
* **Temps de réponse RAG** : < 5s pour générer une recommandation pédagogique contextuelle.
* **Méthode de test** : Validation par des benchmarks avec un jeu de données simulé prévu lors de la Semaine 9.

### Sécurité & RGPD

| Aspect | Mesure |
|---|---|
| Consentement | Capturé explicitement au login (`consent_given`) |
| Transit | HTTPS / TLS 1.3 |
| Modules | Authentification JWT + anonymisation |
| Stockage au repos | Chiffrement AES-256 (embeddings faciaux) |

## Communication entre couches

- Frontend ↔ Backend : `HTTP / REST (JSON)`
- Backend ↔ PostgreSQL : utilisateurs, séances
- Backend ↔ ChromaDB : vecteurs RAG

## Diagramme de déploiement

Répartition physique sur 3 nœuds :

![Diagramme de déploiement](./assets/diagramme_deploiement.png)

| Nœud | Composants | Port / Protocole |
|---|---|---|
| Poste client | Navigateur web, caméra (webcam) | — |
| Serveur d'application | Streamlit, FastAPI, ChromaDB | HTTPS/WebSocket (443) côté client, HTTP interne (8000) Streamlit → FastAPI |
| Serveur de données | PostgreSQL | TCP (5432) |

## Pipeline de traitement IA

Du flux vidéo à la recommandation générée, le traitement se scinde en deux branches parallèles après détection des visages :

![Pipeline de traitement IA](./assets/pipeline_ia.png)

1. **Détection des visages** — MTCNN ou YOLO sur chaque frame de la caméra.
2. **Branche reconnaissance (identité)** :
   - Extraction d'embeddings faciaux (InsightFace)
   - Comparaison par similarité cosinus (seuil de validation > 0.6)
   - Enregistrement de la présence en base
3. **Branche engagement (attention)** :
   - Analyse de l'expression faciale et de la direction du regard (EmotionLLM)
   - Calcul du score d'attention (seuil critique : 50)
4. **Fin de séance** : les deux flux (présence + engagement) convergent et sont agrégés.
5. **Pipeline RAG** :
   - Interrogation de ChromaDB (recherche top-k, k=3 à 5)
   - Envoi du contexte récupéré + de la requête au LLM (Gemini ou Llama 3.1)
   - Publication de la recommandation générée sur le tableau de bord

## Gestion des Erreurs Critiques

Une application en production doit être résiliente. Le système prévoit une gestion de secours (mode dégradé) pour les cas critiques.

### Scénario : Panne du service Vision
**Si le service Vision (InsightFace) plante pendant une séance** ou si la caméra de l'étudiant dysfonctionne :
1. L'application intercepte l'erreur technique (ex: timeout de l'API de vision).
2. Le système bascule automatiquement en **mode dégradé (pointage manuel)**.
3. L'étudiant reçoit un message l'invitant à s'adresser à l'enseignant.
4. L'enseignant reçoit une notification sur son tableau de bord : *"Service de reconnaissance momentanément indisponible"*.
5. L'enseignant a la possibilité, via son interface Streamlit, de pointer la présence de l'étudiant manuellement d'un simple clic pour ne pas bloquer le déroulement du cours.

## Modèle de données (diagramme de classes)

![Diagramme de classes](./assets/diagramme_classes.png)

Voir le détail des tables et des relations dans [`base_de_donnees.md`](./base_de_donnees.md).

## Scénarios d'interaction (diagrammes de séquence)

### Reconnaissance faciale
De la capture caméra à l'enregistrement de présence :

![Séquence — reconnaissance faciale](./assets/sequence_reconnaissance_faciale.png)

1. L'étudiant se positionne face à la caméra.
2. La caméra transmet la frame vidéo au module de détection (MTCNN/YOLO).
3. Le module de détection transmet chaque visage détecté au service de reconnaissance (InsightFace).
4. Extraction de l'embedding facial, comparaison par similarité cosinus avec la base de données.
5. Si score > 0.6 → enregistrement de la présence + confirmation affichée à l'étudiant.

### Pipeline RAG
De la fin de séance à la recommandation affichée :

![Séquence — pipeline RAG](./assets/sequence_pipeline_rag.png)

1. Le service Séance transmet les données d'engagement agrégées au service RAG.
2. Le service RAG identifie les patterns d'engagement, interroge ChromaDB (top-k).
3. ChromaDB retourne les chunks pertinents.
4. Le contexte + la requête sont envoyés au LLM (Gemini/Llama 3.1), qui génère la recommandation.
5. La recommandation est publiée sur le tableau de bord de l'enseignant.

---
🚧 **TODO** — à compléter au fur et à mesure du développement :
- [ ] Diagramme de cas d'utilisation (référence : Chapitre 2, Analyse des besoins)
- [ ] Choix définitif du LLM de génération (Gemini API vs Llama 3.1) une fois testé
- [ ] Schéma de configuration réseau final (environnement de déploiement — local vs cloud)
