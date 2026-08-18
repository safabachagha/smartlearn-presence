# Module 5 — Pipeline RAG (Retrieval & Génération)

## Distinction avec le Module 4

Le **Module 4** décrit comment le contenu *entre* dans le système : extraction de texte, découpage en chunks, encodage en vecteurs, stockage dans ChromaDB. C'est la phase de préparation, qui se produit une seule fois par fichier uploadé.

Le **Module 5** décrit comment le système *utilise* ce contenu pour produire des artefacts pédagogiques : recherche sémantique dans ChromaDB, construction des prompts, appel au LLM Gemini, persistance et publication des résultats. C'est la phase d'exploitation, déclenchée à la demande ou automatiquement en fin de séance.

---

## Vue d'ensemble

À partir du contenu indexé, le pipeline RAG génère trois artefacts pédagogiques distincts :

| Artefact | Déclenchement | Destinataires |
|---|---|---|
| Résumé du cours | Manuel (`POST /rag/summary`) ou automatique à la fin de séance | Enseignant + étudiant (si publié) |
| Quiz QCM | Manuel (`POST /rag/quiz`) ou automatique à la fin de séance | Enseignant + étudiant (si publié) |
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
        │               │  contexte complet
        │               ▼
        │       Prompt "professeur expert"  →  Gemini API  →  Résumé Markdown
        │
        ├── generate_quiz()
        │       └── retrieval.get_all_session_chunks()    →  15 chunks représentatifs
        │               │  contexte
        │               ▼
        │       Prompt "JSON strict"  →  Gemini API  →  JSON QCM  →  parsing + validation
        │
        └── generate_recommendations()
                └── retrieval.query_hybrid()
                        ├── query_session_content(top_k=3)   →  contexte du cours
                        └── query_knowledge_base(top_k=2)    →  stratégies pédagogiques KB
                                │  contexte dual
                                ▼
                        Prompt "expert pédagogie + données engagement"  →  Gemini API
                                │
                                ▼
                        3 recommandations actionnables (Markdown)
        │
        ▼
_save_rag_artifact()  →  table recommendations (PostgreSQL)
```

---

## Étape 1 — Retrieval sémantique

**Fichier :** `backend/rag/retrieval.py`

Le `RAGRetrievalService` encode la requête avec le même modèle `all-MiniLM-L6-v2` utilisé à l'ingestion, puis interroge ChromaDB par similarité cosinus.

### Stratégies de retrieval par artefact

**Résumé :**
La méthode `get_all_session_chunks()` récupère l'intégralité des chunks dans leur ordre d'origine (trié par `chunk_index`). L'objectif est de couvrir tout le document sans omission. Limite de sécurité : 60 chunks maximum.

**Quiz :**
Même approche que le résumé — tous les chunks pour garantir une couverture complète du cours. 15 chunks représentatifs sont utilisés en fallback si la récupération complète échoue.

**Recommandations — Dual-RAG :**
La méthode `query_hybrid()` combine deux sources indépendantes :

```
query_hybrid(session_id, requête contextuelle)
    ├── query_session_content(top_k=3)
    │       filtre  : where={"session_id": uuid}
    │       retour  : 3 chunks du cours de la séance
    │
    └── query_knowledge_base(top_k=2)
            filtre  : aucun (base partagée)
            retour  : 2 stratégies pédagogiques pertinentes
```

La requête transmise à ChromaDB pour les recommandations est construite dynamiquement à partir des données d'engagement :

```
"Score d'engagement 52% sur 100. Taux de présence 78%.
 Baisse d'attention détectée. Stratégies pédagogiques recommandées."
```

---

## Étape 2 — Construction des prompts

Chaque artefact dispose d'un prompt dédié, conçu pour forcer le LLM à respecter un format précis.

### Prompt — Résumé

Le prompt impose une structure en trois sections obligatoires :

```
📖 1. VUE D'ENSEMBLE ET OBJECTIFS DU COURS
💡 2. NOTIONS FONDAMENTALES ET DÉFINITIONS CLÉS
🎯 3. SYNTHÈSE ET POINTS ESSENTIELS À RETENIR
```

L'intégralité des chunks du cours est concaténée avec des séparateurs `---` et injectée dans le prompt. La consigne impose de couvrir tous les chapitres sans omission et de terminer toutes les phrases correctement.

### Prompt — Quiz QCM

Le prompt exige une réponse **exclusivement en JSON valide**, sans texte avant ni après. La structure imposée pour chaque question :

```json
{
  "question": "texte de la question",
  "options": ["Option A", "Option B", "Option C", "Option D"],
  "correct_index": 0,
  "explanation": "explication de la bonne réponse"
}
```

Après génération, le service applique un parsing robuste :
1. Suppression des blocs Markdown ` ```json ``` ` éventuels.
2. Extraction du tableau JSON entre le premier `[` et le dernier `]`.
3. Validation de chaque question (4 options, `correct_index` entre 0 et 3).
4. En cas d'échec : retour du texte brut encapsulé dans `{"raw_response": "..."}`.

### Prompt — Recommandations

Le prompt injecte les données d'engagement réelles (présence, score, périodes de baisse) et le contexte dual (cours + base pédagogique). Des consignes strictes encadrent le ton :

- S'adresser directement à l'enseignant, ton sobre et professionnel.
- Ne jamais mentionner SmartLearn, ChromaDB, les sources ou les algorithmes internes.
- Produire exactement 3 recommandations avec titre, **Action** et **Objectif**.

---

## Étape 3 — Appel au LLM

**Fichier :** `backend/rag/generation.py`  
**Modèle :** `gemini-2.5-flash-lite` (Google Gemini API)

| Paramètre | Valeur |
|---|---|
| Modèle | `gemini-2.5-flash-lite` |
| Température | `0.3` — réponses précises et reproductibles |
| Tokens max en sortie | `4096` |
| Protocole | HTTPS REST — `POST generativelanguage.googleapis.com/v1/models/...` |
| Fallback | Aucun — si la clé est absente ou invalide, erreur `503` explicite |

L'appel échoue proprement si `GEMINI_API_KEY` est absente ou contient une valeur de placeholder. Le message d'erreur indique précisément la variable à configurer.

### Contrainte RGPD sur le LLM

Aucun nom d'étudiant ni donnée personnelle n'est transmis à l'API Gemini externe. Seuls les textes anonymisés des chunks et les métriques d'engagement agrégées sont inclus dans les prompts.

---

## Étape 4 — Persistance des artefacts

**Table :** `recommendations` (PostgreSQL)  
**Fichier :** `backend/models/recommendations.py`

| Colonne | Type | Description |
|---|---|---|
| `id` | UUID | Clé primaire |
| `session_id` | UUID (FK) | Séance concernée — `CASCADE` |
| `type` | VARCHAR(50) | `summary`, `quiz` ou `recommendation` |
| `content` | TEXT | Texte de l'artefact (Markdown ou JSON sérialisé) |
| `source_chunks` | JSONB | Références des chunks KB utilisés (pour les recommandations) |
| `generated_at` | TIMESTAMP | Date de génération |

La fonction `_save_rag_artifact()` applique une logique **upsert** : si un artefact du même type existe déjà pour cette séance, il est mis à jour ; sinon une nouvelle entrée est créée. Cela permet de régénérer un artefact sans duplication.

---

## Déclenchement automatique en fin de séance

Quand l'enseignant clique sur "Terminer la séance" (`PATCH /sessions/{id}/end`), le pipeline RAG est déclenché automatiquement en arrière-plan :

```
PATCH /sessions/{id}/end
        │
        ├── 1. Fin de la séance (statut → "ended", ended_at enregistré)
        │
        ├── 2. RAG Cours (si un PDF est indexé pour cette séance)
        │       ├── generate_summary()    →  persisté comme type="summary"
        │       └── generate_quiz(n=5)   →  persisté comme type="quiz"
        │
        └── 3. RAG Recommandations (toujours)
                ├── Récupération des stats d'engagement de la séance
                ├── generate_recommendations()  →  persisté comme type="recommendation"
                └── Drapeaux de publication restent à false
```

Si le pipeline RAG échoue (clé Gemini invalide, ChromaDB vide, etc.), l'exception est capturée et loggée — la séance est quand même terminée correctement. Le pipeline RAG ne bloque jamais la fermeture d'une séance.

---

## Système de publication

Les artefacts générés ne sont visibles par les étudiants que si l'enseignant les publie explicitement via `PATCH /sessions/{id}/publish`.

```
PATCH /sessions/{id}/publish
Body : { "summary_published": true, "quiz_published": true, "pdf_published": false }
```

Chaque artefact est contrôlé par un drapeau indépendant dans la table `sessions` :

| Drapeau | Défaut | Description |
|---|---|---|
| `pdf_published` | `false` | Support de cours visible par les étudiants |
| `summary_published` | `false` | Résumé visible par les étudiants |
| `quiz_published` | `false` | Quiz visible et soumissible par les étudiants |

---

## Récupération des artefacts sauvegardés

`GET /rag/session/{id}/saved` interroge PostgreSQL et retourne tous les artefacts déjà générés pour une séance. Cela permet au frontend de les afficher immédiatement lors d'un rechargement de page, sans relancer la génération.

```json
{
  "session_id": "uuid-...",
  "summary": "📖 1. VUE D'ENSEMBLE...",
  "quiz": [{ "question": "...", "options": [...], "correct_index": 0 }],
  "recommendations": "🎯 Recommandation 1 : ...",
  "sources_used": ["Cognitive Load Theory — Sweller (2024)"],
  "has_data": true
}
```

---

## Assistant pédagogique interactif

`POST /rag/ask` expose un mode question-réponse libre sur la base de connaissances pédagogiques. L'utilisateur pose une question, le service récupère les 3 entrées KB les plus pertinentes et demande à Gemini de formuler une réponse contextuelle. Accessible à tous les utilisateurs authentifiés.

---

## Endpoints REST

Tous les endpoints sont sous `/api/v1/rag`.

| Méthode | Endpoint | Auth | Rôle | Description |
|---|---|:---:|:---:|---|
| `POST` | `/ingest` | Oui | `teacher` | Upload et indexation d'un support de cours |
| `POST` | `/summary` | Oui | `teacher` | Génération et persistance du résumé |
| `POST` | `/quiz` | Oui | `teacher` | Génération et persistance du quiz QCM |
| `POST` | `/recommendations` | Oui | `teacher` | Génération et persistance des recommandations |
| `POST` | `/ask` | Oui | Tous | Assistant pédagogique interactif |
| `GET` | `/session/{id}/saved` | Oui | Tous | Récupération des artefacts déjà générés |
| `DELETE` | `/session/{id}` | Oui | `teacher` | Suppression RGPD des chunks (ChromaDB + PostgreSQL) |
| `GET` | `/status` | Oui | Tous | Statut ChromaDB et LLM |

---

## Gestion des erreurs

| Situation | Comportement |
|---|---|
| `GEMINI_API_KEY` absente ou invalide | Erreur `503` avec message explicite — aucun fallback |
| Réponse JSON malformée (quiz) | Fallback : `{"raw_response": "..."}` — le quiz brut est affiché côté frontend |
| Aucun chunk indexé pour la séance | Message informatif retourné sans appel LLM |
| ChromaDB indisponible | Erreur `503` |
| Pipeline RAG en fin de séance échoue | Exception capturée et loggée — la séance est quand même clôturée |

---

## Variables d'environnement

| Variable | Obligatoire | Description |
|---|:---:|---|
| `GEMINI_API_KEY` | Oui | Clé API Google Gemini — toutes les routes de génération en dépendent |
| `CHROMA_DB_DIR` | Non | Répertoire ChromaDB (défaut : `./data/chroma_db`) |


---

## Cycle de vie d'une séance et publication des artefacts

### Statuts d'une séance

Une séance passe par trois statuts successifs :

| Statut | Description | Transition |
|---|---|---|
| `pending` | Créée mais pas encore lancée | `PATCH /sessions/{id}/start` |
| `active` | En cours — les étudiants peuvent rejoindre | `PATCH /sessions/{id}/end` |
| `ended` | Terminée — artefacts RAG générés | — |

### Déclenchement automatique du Dual RAG en fin de séance

Quand l'enseignant appelle `PATCH /sessions/{id}/end`, le backend exécute automatiquement :

1. Passage du statut `active` → `ended`, enregistrement de `ended_at`.
2. **RAG Cours** (si un PDF est indexé dans ChromaDB pour cette séance) :
   - `generate_summary()` → persisté comme `type="summary"` dans la table `recommendations`.
   - `generate_quiz(n=5)` → persisté comme `type="quiz"`.
3. **RAG Recommandations** (toujours) :
   - Récupération des stats d'engagement de la séance (`global_engagement_score`, `presence_rate`, alertes).
   - `generate_recommendations()` → persisté comme `type="recommendation"`.

Si le pipeline RAG échoue (clé Gemini invalide, ChromaDB vide, etc.), l'exception est capturée et loggée — la séance est quand même terminée correctement.

### Système de publication

Les artefacts générés ne sont jamais visibles par les étudiants par défaut. L'enseignant contrôle la publication via `PATCH /sessions/{id}/publish` :

| Drapeau en BDD | Défaut | Contrôle |
|---|---|---|
| `pdf_published` | `false` | Support de cours visible par les étudiants |
| `summary_published` | `false` | Résumé visible par les étudiants |
| `quiz_published` | `false` | Quiz disponible et soumissible par les étudiants |

L'endpoint étudiant `GET /student/sessions/{id}` applique ces drapeaux — un artefact non publié retourne `null`. Les recommandations pédagogiques ne sont jamais transmises aux étudiants.

---

## Module Quiz — Soumissions et scoring

Le quiz est généré par le RAG et publié par l'enseignant. Les étudiants le soumettent depuis leur espace séance.

### Flux complet

```
Enseignant génère le quiz (RAG) → quiz stocké dans table recommendations (type="quiz")
        │
        ▼
Enseignant publie le quiz → quiz_published = true
        │
        ▼
Étudiant soumet ses réponses → POST /quiz/submit
        ├── Récupération du quiz depuis recommendations
        ├── Calcul du score (nb bonnes réponses / total)
        ├── Calcul du rang (étudiants avec score_pct supérieur + 1)
        └── Persistance dans table quiz_submissions (upsert)
```

### Calcul du score

Le score est calculé en comparant `answers[str(i)]` avec `questions[i]["correct_index"]` pour chaque question. Un étudiant peut resoumettre — la soumission existante est mise à jour (upsert).

### Réponse après soumission

```json
{
  "success": true,
  "score": 7,
  "total": 10,
  "score_pct": 70.0,
  "submitted_at": "2025-01-15T10:15:00",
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

### 6. Calibrage des Quiz (10 Questions) & Publication Indépendante

1. **Génération Structurée de 10 Questions QCM :**
   - Le prompt Google Gemini a été calibré pour générer systématiquement **10 questions QCM** (4 choix, 1 seule bonne réponse, explication pédagogique en français).
   - Format de retour en JSON strict pour un parsing direct sans artefacts textuels.
2. **Publication Indépendante des Artéfacts :**
   - L'enseignant contrôle individuellement la visibilité de chaque ressource pour les étudiants via les indicateurs BDD :
     - `summary_published` (Résumé IA)
     - `quiz_published` (Quiz QCM)
     - `pdf_published` (Support de cours téléchargeable)
3. **Téléchargement Direct du Support :**
   - Endpoint de téléchargement blob (`/courses/download` ou `/sessions/{id}/course-blob`) permettant aux étudiants d'obtenir directement le support `.pptx` ou `.pdf`.
4. **Évaluation & Classement en Direct :**
   - Soumission interactive des réponses côté étudiant, calcul instantané de la note sur 10 (et en %) et attribution du rang dans la classe.
