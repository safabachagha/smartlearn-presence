# Tests — Stratégie et Référence

## Vue d'ensemble

Le projet dispose d'une suite de tests unitaires couvrant les trois modules les plus critiques : authentification, reconnaissance faciale et analyse d'engagement. Les tests RAG couvrent l'ingestion, le chunking, le retrieval et la validation du format du quiz.

Tous les tests sont écrits avec **pytest** et utilisent des mocks ou des bases en mémoire pour éviter toute dépendance à l'environnement (PostgreSQL, ChromaDB persistant, modèles IA lourds, API Gemini).

---

## Structure des tests

```
tests/
├── test_auth/
│   └── test_auth_api.py          # Tests d'intégration API Auth (FastAPI TestClient + SQLite)
├── test_vision/
│   └── test_pipeline.py          # Tests unitaires pipeline reconnaissance faciale (mocks YOLO + ArcFace)
├── test_engagement/
│   └── test_pipeline.py          # Tests unitaires pipeline engagement (gaussienne, One Euro Filter, Formule CDC)
└── test_rag/
    └── test_rag.py               # Tests RAG — extraction texte, chunking, retrieval, quiz, KB
```

---

## Lancer les tests

```bash
# Activer l'environnement virtuel
venv\Scripts\activate          # Windows
source venv/bin/activate       # Linux / macOS

# Lancer tous les tests
python -m pytest tests/ -v

# Lancer un module spécifique
python -m pytest tests/test_auth/ -v
python -m pytest tests/test_vision/ -v
python -m pytest tests/test_engagement/ -v
python -m pytest tests/test_rag.py -v

# Avec rapport de couverture
python -m pytest tests/ -v --tb=short
```

---

## Module Auth — `tests/test_auth/test_auth_api.py`

**Approche :** tests d'intégration via `FastAPI.TestClient`. La base de données PostgreSQL est remplacée par **SQLite en mémoire** avec émulation des fonctions PostgreSQL (`gen_random_uuid`, `now`). Chaque test démarre avec des tables fraîches (fixture `setup_db` avec `autouse=True`).

| Test | Description | Résultat attendu |
|---|---|---|
| `test_register_user_success` | Inscription d'un étudiant avec données valides | `201 Created` — profil retourné avec `is_active=true` |
| `test_register_user_duplicate_email` | Double inscription avec le même email | `400 Bad Request` — message "déjà enregistrée" |
| `test_login_success` | Connexion avec email + mot de passe corrects | `200 OK` — `access_token` présent dans la réponse |
| `test_login_wrong_credentials` | Connexion avec mauvais mot de passe | `401 Unauthorized` |
| `test_get_profile_me` | Accès à `/auth/me` avec un JWT valide | `200 OK` — email et nom complet corrects |
| `test_change_password_success` | Changement de mot de passe — ancien correct | `200 OK` — connexion avec le nouveau mot de passe réussit |
| `test_change_password_wrong_old` | Changement avec ancien mot de passe incorrect | `400 Bad Request` |

---

## Module Vision — `tests/test_vision/test_pipeline.py`

**Approche :** tests unitaires avec **mocks** sur `YOLOFaceDetector` et `ArcFaceEmbedder` via `unittest.mock.patch`. Aucun modèle IA n'est chargé — les tests s'exécutent en moins de 5 secondes sur n'importe quelle machine.

Les embeddings de test sont des vecteurs numpy de 512 dimensions normalisés L2, générés avec des seeds fixes pour la reproductibilité.

| Test | Description | Résultat attendu |
|---|---|---|
| `test_01_no_face_raises_value_error` | Image sans visage → mock retourne 0 détections | `ValueError` avec message "Aucun visage détecté" |
| `test_02_one_face_returns_512_dim_embedding` | Image avec 1 visage → mock retourne 1 détection | Embedding de shape `(512,)`, norme L2 ≈ 1.0 |
| `test_03_multiple_faces_raises_value_error` | Image avec 2 visages → mock retourne 2 détections | `ValueError` avec message "2 visages détectés" |
| `test_04_same_person_high_cosine_similarity` | Deux embeddings du même visage (bruit 0.01) | Score cosinus > 0.90, `is_match=True` |
| `test_05_different_persons_low_cosine_similarity` | Deux embeddings de personnes différentes | Score cosinus < 0.50, `is_match=False` |
| `test_06_pipeline_meets_latency_target` | Pipeline complet avec mocks | `total_time_ms < 2000`, `meets_latency_target=True` |

**Note sur les seuils :** les tests 04 et 05 valident mathématiquement le mécanisme de comparaison cosinus, indépendamment des modèles IA. En 512 dimensions, deux vecteurs aléatoires sont quasi-orthogonaux (score ≈ 0).

---

## Module Engagement — `tests/test_engagement/test_pipeline.py`

**Approche :** tests unitaires purs, aucun mock — les calculs mathématiques sont testés directement sur les classes `GazeEstimatorL2CS`, `EngagementSmoother` et `EngagementPipeline`.

| Test | Description | Résultat attendu |
|---|---|---|
| `test_gaze_gaussian_score` | Score gaussien pour 3 angles (0°, 20°, 45°) | 0° → 1.0 ; 20° → exp(−0.5) ≈ 0.607 ; 45° < 0.1 |
| `test_gaze_direction_quadrants` | Classification de direction pour 5 quadrants | center, right, left, up, down corrects |
| `test_russell_circumplex_mapping` | Mapping des émotions vers la valence Russell 1980 | happiness=0.9 ; neutral=0.0 ; sadness=−0.8 ; disgust=−0.9 |
| `test_one_euro_filter_smoothing` | Variance après lissage One Euro Filter | `var(lissé) < var(brut)` |
| `test_pipeline_absent_frame` | Frame noire (aucun visage) → pipeline retourne zéro | Tous les scores = 0.0, `emotion_label="absent"` |
| `test_pipeline_cdc_formula` | Vérification numérique de la formule CDC | `(0.4×1.0 + 0.3×0.8 + 0.3×0.6) × 100 = 82.0` |
| `test_gaze_three_cases` | Regard centré, gauche, droite | Scores et directions corrects pour chaque cas |
| `test_emotion_three_cases` | Happiness, neutral, sadness → scores normalisés | >0.8, =0.5, <0.2 |
| `test_pipeline_20_frame_smoothing_sequence` | Séquence de 20 frames avec bruit alternatif | Variance globale réduite après lissage |

---

## Module RAG — `tests/test_rag.py`

**Approche :** tests unitaires avec **ChromaDB en mémoire** (`EphemeralClient`) et fichiers temporaires pour l'extraction de texte. Aucun appel à l'API Gemini — seuls le chunking, le retrieval et la validation du format sont testés.

### Extraction de texte

| Test | Description | Résultat attendu |
|---|---|---|
| `test_extract_txt_file` | Extraction d'un fichier `.txt` | Texte non vide contenant le contenu écrit |
| `test_extract_unsupported_extension_raises` | Extension `.xlsx` non supportée | `ValueError` avec "non support" |
| `test_extract_empty_file_raises` | Fichier `.txt` vide | `ValueError` avec "vide" |
| `test_extract_docx_file` | Extraction d'un fichier `.docx` minimal | Paragraphes extraits correctement |

### Chunking

| Test | Description | Résultat attendu |
|---|---|---|
| `test_chunks_are_generated` | Texte de ~1200 caractères → chunks de 500 | Chunks générés, aucun > 600 caractères |
| `test_chunks_have_overlap` | Texte répétitif → chevauchement entre chunks | Plusieurs chunks produits |

### Retrieval

| Test | Description | Résultat attendu |
|---|---|---|
| `test_retrieval_returns_results` | Requête sémantique sur 3 documents | 2 résultats retournés, contenu pertinent |
| `test_retrieval_filters_by_session_id` | Isolation des données par `session_id` | Aucun résultat d'une autre session ne filtre |

### Format du quiz

| Test | Description | Résultat attendu |
|---|---|---|
| `test_parse_valid_quiz_json` | JSON valide avec 1 question | Question parsée avec 4 options et `correct_index` ∈ [0,3] |
| `test_parse_quiz_json_with_markdown_fences` | JSON encadré par ` ```json ``` ` | Parsing réussi, clôtures Markdown ignorées |
| `test_parse_invalid_json_returns_raw` | Texte non-JSON | Retourne `{"raw_response": "..."}` |
| `test_quiz_structure_validation` | Mélange question valide + question incomplète | Seule la question valide est retournée |

### Suppression RGPD et Base de connaissances

| Test | Description | Résultat attendu |
|---|---|---|
| `test_delete_session_removes_chunks` | Suppression de tous les chunks d'une session | `collection.count() == 0` après suppression |
| `test_kb_json_format_is_valid` | Validation du fichier `knowledge_base_50_entries.json` | Champs `id`, `contenu`, `tags`, `source` présents pour chaque entrée |
| `test_kb_has_minimum_entries` | Vérification du nombre d'entrées valides | Au moins 10 entrées avec `contenu` non vide |
| `test_kb_sample_entry_matches_user_format` | Format d'une entrée de démo | Structure conforme au format attendu par le service d'ingestion |

---

## Variables d'environnement pour les tests

Les tests d'authentification utilisent SQLite — aucune variable PostgreSQL n'est requise.

Les tests RAG utilisent ChromaDB en mémoire — `CHROMA_DB_DIR` n'est pas utilisé.

La variable `ENCRYPTION_KEY` doit être définie pour les tests qui instancient `backend.app` :

```env
ENCRYPTION_KEY=dGVzdGtleXRlc3RrZXl0ZXN0a2V5dGVzdGtleXRlc3Q=
```

---

## Couverture actuelle

| Module | Tests | Couverture principale |
|---|---|---|
| Auth | 7 tests | Inscription, connexion, JWT, changement MDP |
| Vision | 6 tests | Pipeline YOLO→ArcFace, similarité cosinus, latence |
| Engagement | 9 tests | Gaussienne regard, One Euro Filter, Formule CDC, alertes |
| RAG | 14 tests | Extraction texte, chunking, retrieval, quiz JSON, RGPD, KB |

Les modules **Sessions**, **Classes**, **Cours**, **Espace Étudiant**, **Admin** et **Quiz Submissions** ne disposent pas encore de tests automatisés — les tests d'intégration manuels via Swagger (`/docs`) sont recommandés pour ces modules.


---

## Nouveau Test d'Isolation (Multi-Étudiants) — `tests/test_engagement/test_pipeline.py`

### Correction du Bug Smoother Partagé

| Test | Description | Résultat attendu |
|---|---|---|
| `test_pipeline_smoother_isolation` | Vérifie que deux étudiants distincts utilisent des filtres One Euro indépendants | Les scores de `étudiant_A` et `étudiant_B` sont strictement indépendants — la modification d'un smoother n'affecte pas l'autre |
| `test_reset_smoother_targeted` | Reset ciblé d'un étudiant précis (`student_id`) | Seul le filtre de cet étudiant est réinitialisé ; les autres restent intacts |
| `test_reset_smoother_global` | Reset global de tous les smoothers en fin de séance | Tous les filtres retournent à leur état initial |

**Contexte :** Ce test fait suite à la correction du bug critique où un unique `self._smoother` global était partagé entre tous les étudiants, contaminant les calculs d'engagement d'un étudiant par les frames de précédence d'un autre.

---

## `tests/conftest.py`

Fichier de configuration pytest global ajouté pour :
- Définir les fixtures communes à tous les modules de tests (base de données SQLite en mémoire, client HTTP FastAPI, token JWT de test).
- Pré-configurer les variables d'environnement de test (`ENCRYPTION_KEY`, `SECRET_KEY`, `CHROMA_DB_DIR`).
- Éviter toute dépendance à un serveur PostgreSQL ou ChromaDB réel pendant l'exécution automatisée.

---

## Couverture mise à jour

| Module | Tests | Couverture principale |
|---|---|---|
| Auth | 7 tests | Inscription, connexion, JWT, changement MDP |
| Vision | 6 tests | Pipeline YOLO→ArcFace, similarité cosinus, latence |
| Engagement | **12 tests** | Gaussienne regard, One Euro Filter, Formule CDC, alertes, **isolation smoother multi-étudiants, reset ciblé/global** |
| RAG | 14 tests | Extraction texte, chunking, retrieval, quiz JSON, RGPD, KB |

Les modules **Sessions**, **Classes**, **Cours**, **Notifications**, **Claims**, **Espace Étudiant**, **Admin** et **Quiz Submissions** nécessitent des tests d'intégration manuels via Swagger (`/docs`).
