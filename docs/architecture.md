# 🏗️ Architecture du Projet : SmartLearn-Presence RAG

Ce document fige l'architecture technique choisie pour le projet à l'issue de la phase de conception (Semaine 1).

## 1. Vue d'ensemble du Système (5 Couches)

L'application est conçue de manière modulaire, respectant les recommandations du cahier des charges, avec une séparation claire entre l'interface, la logique métier et les données.

```mermaid
graph TD
    %% Couche 1: Interface
    subgraph Frontend [1. Frontend Interface]
        UI[Interface Streamlit]
    end

    %% Couche 2: API
    subgraph Backend [2. Backend API]
        API[FastAPI]
    end

    %% Couche 3: Services Métiers
    subgraph Services [3. Services Métiers]
        Auth[Auth Service<br>JWT]
        Vision[Vision Service<br>InsightFace/YOLO]
        Engagement[Engagement Service<br>EmotionLLM]
        RAG[RAG Service<br>LlamaIndex]
    end

    %% Couche 4: Modèles de Données
    subgraph Models [4. Modèles de données]
        ORM[SQLAlchemy ORM]
    end

    %% Couche 5: Stockage
    subgraph DB [5. Bases de données]
        SQL[(SQLite / PostgreSQL)]
        Chroma[(ChromaDB<br>Base Vectorielle)]
    end

    %% Connexions
    UI -->|Requêtes REST| API
    API --> Auth
    API --> Vision
    API --> Engagement
    API --> RAG
    
    Auth --> ORM
    Vision --> ORM
    Engagement --> ORM
    
    ORM --> SQL
    RAG --> Chroma
    RAG --> ORM
```

## 2. Choix Technologiques Détaillés

| Composant | Technologie Choisie | Justification |
|-----------|---------------------|---------------|
| **Backend API** | **FastAPI** | Recommandé. Offre des performances très élevées (proches de NodeJS/Go), parfaites pour traiter des flux de données IA. Génère automatiquement la documentation Swagger (`/docs`). |
| **Frontend UI** | **Streamlit** | Proposé en alternative à React. Idéal pour développer rapidement un tableau de bord IA sans perdre de temps sur le CSS/HTML, permettant de se concentrer sur les modules IA. |
| **Base de Données** | **SQLite** (Dev) -> **PostgreSQL** (Prod) | SQLite permet de démarrer immédiatement sans configurer de serveur lourd. SQLAlchemy (ORM) permettra de passer à PostgreSQL très facilement plus tard. |
| **Système RAG** | **LlamaIndex** + **ChromaDB** | LlamaIndex est spécialisé dans le RAG pour gérer les documents et les indexer. ChromaDB est la base de données vectorielle open-source la plus standard. |
| **Modèle LLM** | **Gemini API** | Extrêmement rapide, très performant pour la génération de texte et très facile à intégrer via l'API. (Llama 3.1 reste une option locale de secours). |
| **Vision / Visages**| **InsightFace** + **OpenCV** | InsightFace est l'état de l'art pour extraire les *embeddings* de visages avec une haute précision. |

## 3. Structure des Dossiers

La structure modulaire garantit que chaque service métier est indépendant :

- `/backend/app.py` : Point d'entrée de l'API.
- `/backend/vision/` : Scripts de détection (MTCNN/YOLO) et reconnaissance.
- `/backend/engagement/` : Scripts de calcul de score d'attention et EmotionLLM.
- `/backend/rag/` : Scripts d'ingestion des documents et de génération de recommandations.
- `/frontend/` : Les pages Streamlit du tableau de bord.
- `/data/` : Stockage de ChromaDB et des photos de référence.
