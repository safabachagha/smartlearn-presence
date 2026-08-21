# Module 5 — Pipeline RAG (Retrieval, Génération & Apprentissage Actif)

## Distinction avec le Module 4

Le **Module 4** décrit comment le contenu *entre* dans le système : extraction de texte, découpage en chunks, encodage en vecteurs, stockage dans ChromaDB. C'est la phase de préparation, qui se produit une seule fois par fichier uploadé.

Le **Module 5** décrit comment le système *utilise* ce contenu pour produire des artefacts pédagogiques : recherche sémantique dans ChromaDB, construction des prompts, appel au LLM Gemini, persistance et publication des résultats. C'est la phase d'exploitation, déclenchée à la demande ou automatiquement en fin de séance. Ce module couvre également la **boucle d'apprentissage actif** (Feedback Loop) par laquelle les recommandations validées par les enseignants enrichissent automatiquement la base de connaissances ChromaDB.

---

## Vue d'ensemble

À partir du contenu indexé, le pipeline RAG génère trois artefacts pédagogiques distincts :

| Artefact | Déclenchement | Destinataires |
|---|---|---|
| Résumé du cours | Manuel (`POST /rag/summary`) ou automatique à la fin de séance | Enseignant + étudiant (si publié) |
| Quiz QCM (10 questions) | Manuel (`POST /rag/quiz`) ou automatique à la fin de séance | Enseignant + étudiant (si publié) |
| Recommandations pédagogiques | Manuel (`POST /rag/recommendations`) ou automatique à la fin de séance | Enseignant uniquement |

Les artefacts sont générés mais **non visibles par les étudiants par défaut**. L'enseignant contrôle la publication de chacun indépendamment.

---

## Architecture du pipeline

```
Fin de séance (PATCH /sessions/{id}/end)  OU  Déclenchement manuel
        │
        ▼
RAGGenerationService
        │
        ├── generate_summary()
        │       └── retrieval.get_all_session_chunks()    →  tous les chunks dans l'ordre
        │               │  contexte complet du cours
        │               ▼
        │       Prompt "professeur expert"  →  Gemini API  →  Résumé Markdown structuré
        │
        ├── generate_quiz()
        │       └── retrieval.get_all_session_chunks()    →  chunks représentatifs
        │               │  contexte complet
        │               ▼
        │       Prompt "JSON strict 10 questions"  →  Gemini API  →  JSON QCM validé
        │
        └── generate_recommendations()
                └── retrieval.query_hybrid()
                        ├── query_session_content(top_k=3)   →  contexte du cours actuel
                        └── query_knowledge_base(top_k=2)    →  stratégies KB pédagogiques
                                │                                (dont meilleures pratiques
                                │                                 validées par les enseignants)
                                ▼
                        Prompt "expert pédagogie + données engagement"  →  Gemini API
                                │
                                ▼
                        3 recommandations actionnables (Markdown)
                                │
                                ▼
                    Affichage frontend avec feedback 👍/👎 individuel par recommandation
                                │
                    ┌───────────┴──────────────────┐
                    │ 👍 Positif                   │ 👎 Négatif
                    ▼                               ▼
            POST /rag/recommendations/feedback    Enregistré (sans action ChromaDB)
                    │
                    ▼
            Injection dans ChromaDB (collection knowledge_base)
            → métadonnées : type=best_practice, teacher_id, session_id, validated_at
            → Disponible pour les prochaines séances (query_knowledge_base)
        │
        ▼
_save_rag_artifact()  →  table recommendations (PostgreSQL)
```

---

## Étape 1 — Retrieval sémantique

**Fichier :** `backend/rag/retrieval.py`

Le `RAGRetrievalService` encode la requête avec le même modèle `all-MiniLM-L6-v2` utilisé à l'ingestion, puis interroge ChromaDB par similarité cosinus.

### Collections ChromaDB

| Collection | Contenu | Scope |
|---|---|---|
| `session_contents` | Chunks du support de cours uploadé | Filtré par `session_id` |
| `knowledge_base` | 50 stratégies pédagogiques initiales + **meilleures pratiques validées par les enseignants** | Global (toutes séances) |

### Stratégies de retrieval par artefact

**Résumé :**
La méthode `get_all_session_chunks()` récupère l'intégralité des chunks dans leur ordre d'origine (trié par `chunk_index`). L'objectif est de couvrir tout le document sans omission. Limite de sécurité : 60 chunks maximum.

**Quiz :**
Même approche que le résumé — tous les chunks pour garantir une couverture complète du cours.

**Recommandations — Dual-RAG :**
La méthode `query_hybrid()` combine deux sources indépendantes :

```python
def query_hybrid(self, session_id, query, top_k_session=3, top_k_kb=2):
    course_chunks  = self.query_session_content(session_id, query, top_k=top_k_session)
    kb_chunks      = self.query_knowledge_base(query, top_k=top_k_kb)
    return {
        "course_context":       "\n\n".join(c["text"] for c in course_chunks),
        "pedagogical_context":  "\n\n".join(
            f"• {c['text']} (Source : {c['metadata'].get('source', '')})"
            for c in kb_chunks
        ),
        "course_chunks":  course_chunks,
        "kb_chunks":      kb_chunks,
    }
```

La base `knowledge_base` contient à la fois les 50 entrées initiales JSON **et** toutes les recommandations validées par les enseignants via le feedback 👍 — ces dernières ont une distance cosinus plus faible sur les requêtes similaires et remontent naturellement dans les résultats.

La requête contextuelle pour les recommandations est construite dynamiquement :

```python
retrieval_query = (
    f"Score d'engagement {score:.0f}% sur 100. "
    f"Taux de présence {presence:.0f}%. "
    f"Baisse d'attention détectée. Stratégies pédagogiques recommandées."
)
```

---

## Étape 2 — Construction des prompts

### Prompt — Résumé

Structure en trois sections obligatoires :

```
📖 1. VUE D'ENSEMBLE ET OBJECTIFS DU COURS
💡 2. NOTIONS FONDAMENTALES ET DÉFINITIONS CLÉS
🎯 3. SYNTHÈSE ET POINTS ESSENTIELS À RETENIR
```

### Prompt — Quiz QCM (10 questions)

Le prompt exige une réponse **exclusivement en JSON valide**, sans texte avant ni après :

```json
[
  {
    "question": "texte de la question",
    "options": ["Option A", "Option B", "Option C", "Option D"],
    "correct_index": 2,
    "explanation": "explication pédagogique de la bonne réponse"
  }
]
```

Après génération, le service applique un parsing robuste :
1. Suppression des blocs Markdown ` ```json ``` ` éventuels.
2. Extraction du tableau JSON entre le premier `[` et le dernier `]`.
3. Validation de chaque question (4 options, `correct_index` ∈ {0, 1, 2, 3}).
4. Mélange aléatoire des options pour que la bonne réponse ne soit pas toujours en première position.
5. En cas d'échec parsing : retour du texte brut dans `{"raw_response": "..."}`.

### Prompt — Recommandations pédagogiques

Injecte les données d'engagement réelles et le contexte dual. Consignes strictes :

- S'adresser directement à l'enseignant, ton sobre et professionnel.
- Ne jamais mentionner SmartLearn, ChromaDB, les sources ou les algorithmes internes.
- Produire exactement **3 recommandations** avec titre en gras `**Titre**`, **Action :** et **Objectif :**.
- Format Markdown compatible avec le parser frontend (`FormattedContent`).

---

## Étape 3 — Appel au LLM (Google Gemini)

**Fichier :** `backend/rag/generation.py`

| Paramètre | Valeur |
|---|---|
| Modèle | `gemini-2.5-flash-lite` |
| Température | `0.3` — réponses précises et reproductibles |
| Tokens max en sortie | `4096` |
| Retry | 3 tentatives avec délai progressif (1s, 2s, 4s) |
| Timeout HTTP | 35 secondes par tentative |

**Contrainte RGPD :** aucun nom d'étudiant ni donnée personnelle n'est transmis à l'API Gemini. Seuls les métriques agrégées anonymisées et les textes de cours sont inclus.

---

## Étape 4 — Persistance des artefacts (PostgreSQL)

**Fichier :** `backend/models/recommendations.py`

| Colonne | Type | Description |
|---|---|---|
| `id` | UUID | Clé primaire |
| `session_id` | UUID (FK) | Séance concernée — `CASCADE` |
| `type` | VARCHAR(50) | `summary`, `quiz` ou `recommendation` |
| `content` | TEXT | Texte de l'artefact (Markdown ou JSON sérialisé) |
| `source_chunks` | JSONB | Références des chunks KB utilisés |
| `generated_at` | TIMESTAMP | Date de génération |

La fonction `_save_rag_artifact()` applique un **upsert** : si un artefact du même type existe déjà pour cette séance, il est mis à jour ; sinon une nouvelle entrée est créée.

---

## Apprentissage Actif — Boucle de Feedback 👍/👎

### Principe

L'apprentissage actif (Active Learning) est une technique d'enrichissement incrémental de la base de connaissances par annotation humaine. Dans SmartLearn-Presence, les enseignants jouent le rôle d'annotateurs experts : leur validation 👍 d'une recommandation signale que cette stratégie pédagogique est efficace et doit être réutilisée.

### Affichage Frontend

Les recommandations pédagogiques sont affichées en **cartes individuelles colorées** (rouge, jaune, vert selon l'index). Chaque carte dispose de ses propres boutons de feedback indépendants :

```
┌─────────────────────────────────────────────────────┐
│ 🔴 Segmenter le Contenu pour Maintenir l'Attention  │
│                                                       │
│  • Action : Divisez les segments en unités...         │
│  • Objectif : Renforcer la concentration...           │
│                                                       │
│  [ 👍 Utile ]  [ 👎 Pas utile ]                      │
└─────────────────────────────────────────────────────┘
```

L'état du feedback est stocké dans un objet React `recoFeedback: { [idx]: "positive" | "negative" }`. Une fois le feedback soumis pour une recommandation, ses boutons sont remplacés par un message de confirmation.

### Endpoint Backend

```
POST /api/v1/rag/recommendations/feedback
```

**Corps de la requête :**

```json
{
  "session_id": "uuid-de-la-séance",
  "recommendation_text": "Texte complet de la recommandation évaluée",
  "is_positive": true
}
```

**Logique backend (`backend/rag/routes.py`) :**

```python
@router.post("/recommendations/feedback")
def submit_recommendation_feedback(body: RecommendationFeedbackRequest, ...):

    if body.is_positive and body.recommendation_text.strip():
        # Injection dans ChromaDB collection "knowledge_base"
        timestamp = datetime.utcnow()
        doc_id = f"feedback_{str(body.session_id)[:8]}_{int(timestamp.timestamp())}"

        retrieval._kb_col.add(
            documents=[body.recommendation_text],
            metadatas=[{
                "source":          "teacher_feedback",
                "type":            "best_practice",
                "teacher_id":      str(current_teacher.id),
                "teacher_name":    current_teacher.full_name,
                "session_id":      str(body.session_id),
                "is_best_practice": True,
                "validated_at":    timestamp.isoformat(),
            }],
            ids=[doc_id],
        )
        return {"success": True, "message": "Bonne pratique enregistrée.", "is_best_practice": True}

    # Feedback négatif — enregistrement silencieux (future extension possible)
    return {"success": True, "message": "Feedback enregistré.", "is_best_practice": False}
```

### Mécanisme d'enrichissement

L'injection dans `knowledge_base` utilise le même modèle d'embedding `all-MiniLM-L6-v2` que les entrées initiales. Les recommandations validées deviennent des documents vectoriels dans la collection et participent aux requêtes sémantiques futures via `query_knowledge_base()`.

**Boucle d'apprentissage complète :**

```
Séance N   → Génération recommandation R1 (basée sur KB initiale)
           → Enseignant valide R1 (👍)
           → R1 injectée dans KB avec métadonnées "best_practice"

Séance N+1 → Requête sémantique similaire
           → R1 retrouvée par similarité cosinus (distance faible)
           → R1 incluse dans le contexte dual-RAG
           → Nouvelle recommandation influencée par R1
```

### Effet "Meilleures Pratiques" multi-enseignants

Si plusieurs enseignants valident une même stratégie pédagogique (même formulation sémantique), plusieurs copies de ce document existent dans `knowledge_base`. ChromaDB retourne les documents par ordre de distance cosinus — les stratégies validées plusieurs fois ont statistiquement plus de chances d'être retrouvées lors des requêtes futures, créant un effet de **pondération implicite par popularité**.

---

## Déclenchement automatique en fin de séance

```
PATCH /sessions/{id}/end
        │
        ├── 1. Statut → "ended", ended_at enregistré
        │
        ├── 2. RAG Cours (si PDF indexé pour cette séance)
        │       ├── generate_summary()    → type="summary"
        │       └── generate_quiz(n=10)  → type="quiz"  [10 questions]
        │
        └── 3. RAG Recommandations (toujours)
                ├── Récupération stats engagement (score, présence, alertes)
                └── generate_recommendations()  → type="recommendation"
```

Si le pipeline RAG échoue, l'exception est capturée et loggée — **la séance est terminée correctement** dans tous les cas.

---

## Système de publication

Les artefacts sont invisibles par les étudiants jusqu'à publication explicite :

| Drapeau BDD | Défaut | Description |
|---|---|---|
| `pdf_published` | `false` | Support de cours téléchargeable |
| `summary_published` | `false` | Résumé visible par les étudiants |
| `quiz_published` | `false` | Quiz soumissible par les étudiants |

```
PATCH /sessions/{id}/publish
Body: { "summary_published": true, "quiz_published": true, "pdf_published": false }
```

Les recommandations pédagogiques ne sont **jamais** publiables aux étudiants — elles sont strictement réservées à l'enseignant.

---

## Récupération des artefacts sauvegardés

`GET /rag/session/{id}/saved` interroge PostgreSQL et retourne tous les artefacts déjà générés. Cela permet au frontend de les afficher immédiatement lors d'un rechargement de page, sans relancer la génération.

```json
{
  "session_id": "uuid-...",
  "summary": "📖 1. VUE D'ENSEMBLE...",
  "quiz": [{ "question": "...", "options": ["A","B","C","D"], "correct_index": 2, "explanation": "..." }],
  "recommendations": "**Segmenter le Contenu**\n• Action : ...\n• Objectif : ...",
  "sources_used": ["Cognitive Load Theory — Sweller (2024)", "teacher_feedback"],
  "has_data": true
}
```

---

## Module Quiz — Soumissions et scoring

### Flux complet

```
Enseignant génère le quiz (RAG, 10 questions) → persisté type="quiz"
        ▼
Enseignant publie le quiz → quiz_published = true
        ▼
Étudiant soumet ses réponses → POST /quiz/submit
        ├── Récupération du quiz depuis table recommendations
        ├── Calcul du score : nb bonnes réponses / total
        ├── Calcul du rang : COUNT(étudiants avec score_pct > score) + 1
        └── Upsert dans table quiz_submissions
```

### Réponse après soumission

```json
{
  "success": true,
  "score": 7,
  "total": 10,
  "score_pct": 70.0,
  "submitted_at": "2026-08-20T10:15:00",
  "rank": 3,
  "message": "Quiz soumis ! 7/10 (70.0%) — Rang #3"
}
```

### Endpoints quiz

| Méthode | Route | Rôle | Description |
|---|---|:---:|---|
| `POST` | `/quiz/submit` | `student` | Soumettre ses réponses — calcul score + rang |
| `GET` | `/quiz/{id}/submissions` | `teacher` | Résultats de tous les étudiants, triés par score |
| `GET` | `/quiz/{id}/my-submission` | `student` | Vérifier si déjà soumis + résultat personnel |

---

## Endpoints REST RAG

| Méthode | Endpoint | Auth | Rôle | Description |
|---|---|:---:|:---:|---|
| `POST` | `/ingest` | Oui | `teacher` | Upload et indexation d'un support de cours |
| `POST` | `/summary` | Oui | `teacher` | Génération et persistance du résumé |
| `POST` | `/quiz` | Oui | `teacher` | Génération et persistance du quiz (10 questions) |
| `POST` | `/recommendations` | Oui | `teacher` | Génération et persistance des recommandations |
| `POST` | `/recommendations/feedback` | Oui | `teacher` | **Feedback 👍/👎 individuel — injection ChromaDB si positif** |
| `POST` | `/ask` | Oui | Tous | Assistant pédagogique interactif (Q&R sur la KB) |
| `GET` | `/session/{id}/saved` | Oui | Tous | Récupération des artefacts déjà générés |
| `DELETE` | `/session/{id}` | Oui | `teacher` | Suppression RGPD (ChromaDB + PostgreSQL) |
| `GET` | `/status` | Oui | Tous | Statut ChromaDB et LLM |

---

## Gestion des erreurs

| Situation | Comportement |
|---|---|
| `GEMINI_API_KEY` absente ou invalide | Erreur `503` avec message explicite — aucun fallback LLM |
| Réponse JSON malformée (quiz) | Fallback : `{"raw_response": "..."}` — brut affiché frontend |
| Aucun chunk indexé pour la séance | Message informatif retourné sans appel LLM |
| ChromaDB indisponible | Erreur `503` |
| Feedback positif — ChromaDB inaccessible | Exception capturée, feedback enregistré comme négatif silencieusement |
| Pipeline RAG en fin de séance échoue | Exception capturée et loggée — séance clôturée quand même |

---

## Variables d'environnement

| Variable | Obligatoire | Défaut | Description |
|---|:---:|---|---|
| `GEMINI_API_KEY` | **Oui** | — | Clé API Google Gemini — toutes les routes de génération |
| `CHROMA_DB_DIR` | Non | `./data/chroma_db` | Répertoire de stockage ChromaDB |
