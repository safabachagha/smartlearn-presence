# Module 4 — Ingestion de la Base de Connaissances (Chunking & Embedding)

## Vue d'ensemble

Ce module constitue la couche d'indexation sémantique de SmartLearn-Presence. Il prend en charge deux sources de contenu distinctes :

- **Les supports de cours** uploadés par l'enseignant (PDF, PPTX, DOCX, TXT) — indexés par séance pour une récupération contextuelle précise.
- **La base de connaissances pédagogiques** — 50 entrées de stratégies d'enseignement validées, chargée une seule fois au démarrage et partagée entre toutes les séances.

Les deux sources sont vectorisées avec le même modèle d'embedding et stockées dans ChromaDB, dans deux collections séparées.

---

## Architecture générale

```
Enseignant uploade un PDF/PPTX/DOCX
        │
        ▼
POST /api/v1/rag/ingest
        │
        ▼
CourseIngestionService
        ├── 1. Extraction du texte brut        (pdfplumber / python-pptx / python-docx)
        ├── 2. Découpage en chunks              (RecursiveCharacterTextSplitter)
        ├── 3. Encodage                         (all-MiniLM-L6-v2, sentence-transformers)
        └── 4. Stockage ChromaDB                → collection "session_contents"
                                                   metadata : session_id, chunk_index, source

Au démarrage de l'application (une seule fois)
        │
        ▼
_ensure_knowledge_base_ingested()
        ├── Lecture knowledge_base_50_entries.json
        ├── Encodage de chaque entrée
        └── Stockage ChromaDB                  → collection "knowledge_base"
```

Au moment de la génération, `RAGRetrievalService` interroge ces deux collections en parallèle pour construire le contexte transmis au LLM.

---

## Structure des fichiers

```
backend/
└── rag/
    ├── ingestion.py        # CourseIngestionService — extraction, chunking, embedding, stockage
    ├── retrieval.py        # RAGRetrievalService — recherche sémantique sur ChromaDB
    ├── generation.py       # RAGGenerationService — appels Gemini + construction des prompts
    ├── routes.py           # Endpoints REST /rag/...
    └── models.py           # Schémas Pydantic (entrée/sortie de toutes les routes)

data/
└── knowledge_base/
    └── knowledge_base_50_entries.json    # 50 stratégies pédagogiques validées
```

---

## Étape 1 — Extraction du texte brut

Le service détecte automatiquement le format du fichier par son extension et applique la bibliothèque appropriée.

| Format | Bibliothèque | Méthode d'extraction |
|---|---|---|
| `.pdf` | `pdfplumber` | Extraction page par page avec gestion de la mise en page |
| `.pptx` | `python-pptx` | Extraction par diapositive — titre + corps de chaque shape |
| `.docx` / `.doc` | `python-docx` | Extraction par paragraphe |
| `.txt` | Built-in Python | Lecture directe UTF-8 |

Si le fichier est vide ou si son texte ne peut pas être extrait, une erreur `400` est levée immédiatement. La taille maximale acceptée est de 50 Mo.

---

## Étape 2 — Découpage en chunks (RecursiveCharacterTextSplitter)

Le texte brut est découpé par `RecursiveCharacterTextSplitter` de LangChain avec la configuration suivante :

| Paramètre | Valeur | Justification |
|---|---|---|
| `chunk_size` | 500 caractères | Taille optimale pour des chunks sémantiquement cohérents |
| `chunk_overlap` | 50 caractères | Continuité sémantique entre deux chunks adjacents |
| Séparateurs | `\n\n`, `\n`, `.`, `!`, `?`, ` `, `` | Priorité aux coupures naturelles du texte |

Le découpage respecte l'ordre naturel du document — les chunks sont numérotés via `chunk_index` et peuvent être récupérés dans leur ordre d'origine pour la génération du résumé.

---

## Étape 3 — Encodage vectoriel (all-MiniLM-L6-v2)

**Modèle :** `sentence-transformers/all-MiniLM-L6-v2` (local, aucun appel externe)

Chaque chunk est converti en un vecteur dense de 384 dimensions capturant le sens sémantique du texte. Le modèle est chargé une seule fois via un pattern Singleton et partagé entre le service d'ingestion et le service de retrieval.

| Caractéristique | Valeur |
|---|---|
| Dimension des embeddings | 384 |
| Langue principale | Multilingue (dont français) |
| Exécution | CPU local — aucun appel API externe |
| Librairie | `sentence-transformers` |

---

## Étape 4 — Stockage dans ChromaDB

ChromaDB est une base de données vectorielle open source hébergée localement. Les données persistent sur disque dans `data/chroma_db/`.

### Collections

| Collection | Contenu | Filtre de recherche |
|---|---|---|
| `session_contents` | Chunks des supports de cours — un par séance | `where={"session_id": "uuid-..."}` |
| `knowledge_base` | 50 entrées pédagogiques — partagées | Sans filtre |

### Structure des métadonnées (session_contents)

Chaque chunk stocké dans `session_contents` contient les métadonnées suivantes :

| Champ | Type | Description |
|---|---|---|
| `session_id` | string | UUID de la séance — permet l'isolation RGPD |
| `source` | string | Nom du fichier uploadé |
| `chunk_index` | int | Position du chunk dans le document original |
| `type` | string | Toujours `"course_content"` |

### Structure des métadonnées (knowledge_base)

| Champ | Type | Description |
|---|---|---|
| `tags` | string | Tags de la stratégie (ex: `"attention, pause, concentration"`) |
| `source` | string | Référence bibliographique (ex: `"Cognitive Load Theory — Sweller (2024)"`) |
| `type` | string | Toujours `"knowledge_base"` |

---

## Base de connaissances pédagogiques

**Fichier :** `data/knowledge_base/knowledge_base_50_entries.json`

La base contient 50 stratégies pédagogiques validées extraites de la littérature scientifique. Elle est ingérée automatiquement au démarrage du serveur si la collection `knowledge_base` est vide — ce qui se produit uniquement à la première exécution.

### Format d'une entrée

```json
{
  "id": "kb_001",
  "contenu": "Utiliser des pauses actives toutes les 20 minutes permet de maintenir l'attention des étudiants...",
  "tags": ["attention", "pause", "concentration", "stratégie active"],
  "source": "Cognitive Load Theory — Sweller (2024)",
  "embedding": null
}
```

Le champ `embedding` est toujours `null` dans le fichier JSON — l'encodage est calculé à l'ingestion par `all-MiniLM-L6-v2`.

Les thématiques couvertes incluent : gestion de l'attention, techniques collaboratives, interventions sur baisse d'engagement, gamification, évaluation formative, et ajustements pédagogiques contextuels.

---

## Service de retrieval

**Fichier :** `backend/rag/retrieval.py`

Le `RAGRetrievalService` propose trois modes de recherche selon le besoin de génération :

| Méthode | Source interrogée | Utilisation |
|---|---|---|
| `query_session_content` | `session_contents` | Retrieval filtré par `session_id` — résumé, quiz |
| `get_all_session_chunks` | `session_contents` | Récupération complète dans l'ordre original — résumé exhaustif |
| `query_knowledge_base` | `knowledge_base` | Stratégies pédagogiques contextuelles |
| `query_hybrid` | Les deux sources | Recommandations (Dual-RAG) |

### Fonctionnement du retrieval sémantique

La requête est encodée avec le même modèle `all-MiniLM-L6-v2`, puis ChromaDB calcule la **similarité cosinus** entre le vecteur de la requête et tous les vecteurs de la collection. Les `top_k` résultats les plus proches sont retournés.

| Paramètre | Valeur par défaut |
|---|---|
| Stratégie Résumé / Quiz | Hybride : Récupération exhaustive ordonnée (`get_all_session_chunks`, max 60) avec fallback sémantique Top-K=20 (résumé) / Top-K=15 (quiz) |
| Top-K pour le quiz | 15 chunks |
| Top-K hybride (cours) | 3 chunks |
| Top-K hybride (KB) | 2 chunks |

### Dual-RAG pour les recommandations

Le mode hybride combine les deux collections en un seul contexte structuré :

```
query_hybrid()
    ├── query_session_content(top_k=3)   →  contexte du cours de la séance
    └── query_knowledge_base(top_k=2)    →  stratégies pédagogiques pertinentes
            │
            ▼
    course_context + pedagogical_context  →  transmis au LLM Gemini
```

---

## Service de génération

**Fichier :** `backend/rag/generation.py`  
**LLM :** Google Gemini 2.5 Flash Lite (API externe — exclusif, aucun fallback)

Le `RAGGenerationService` prend le contexte retourné par le retrieval et le combine avec un prompt structuré pour générer l'un des trois artefacts pédagogiques.

| Artefact | Chunks utilisés | Température | Format de sortie |
|---|---|---|---|
| Résumé | Tous les chunks de la séance (exhaustif) | 0.3 | Texte Markdown structuré |
| Quiz QCM | 15 chunks représentatifs | 0.3 | JSON strict (4 options, index correct, explication) |
| Recommandations | 3 chunks cours + 2 chunks KB | 0.3 | Texte Markdown — 3 recommandations actionnables |

La température `0.3` est choisie pour des réponses précises et reproductibles. Si `GEMINI_API_KEY` est absente ou invalide, toutes les routes RAG retournent une erreur `503` explicite.

### Contraintes RGPD sur le LLM

Aucun nom d'étudiant ni aucune donnée personnelle n'est transmis à l'API Gemini externe. Seuls les textes anonymisés des chunks et les métriques d'engagement agrégées sont inclus dans les prompts.

---

## Suppression RGPD

La méthode `delete_session()` supprime tous les chunks d'une séance de ChromaDB en filtrant sur `session_id`. Elle est appelée depuis `DELETE /rag/session/{session_id}`.

Les chunks de la base de connaissances (`knowledge_base`) ne sont jamais supprimés — ils ne contiennent aucune donnée personnelle.

---

## Schémas Pydantic

| Schéma | Sens | Description |
|---|---|---|
| `IngestionResponse` | Sortie | `session_id`, `chunks_count`, `filename` |
| `SummaryRequest` | Entrée | `session_id` |
| `SummaryResponse` | Sortie | `session_id`, `summary` (texte Markdown) |
| `QuizRequest` | Entrée | `session_id`, `num_questions` (1–15, défaut 5) |
| `QuizResponse` | Sortie | `session_id`, `questions` (liste), `raw_response` (fallback) |
| `RecommendationRequest` | Entrée | `session_id`, `engagement_data` (présence, score, périodes) |
| `RecommendationResponse` | Sortie | `session_id`, `recommendations`, `sources_used` |

---

## Variables d'environnement

| Variable | Obligatoire | Description |
|---|:---:|---|
| `CHROMA_DB_DIR` | Non | Répertoire de persistance ChromaDB (défaut : `./data/chroma_db`) |
| `GEMINI_API_KEY` | Oui | Clé API Google Gemini — sans elle, toutes les routes de génération échouent |
