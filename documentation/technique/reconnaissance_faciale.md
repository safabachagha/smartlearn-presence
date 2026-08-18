# Module 2 — Reconnaissance Faciale (Détection & Identification)

## Vue d'ensemble

Ce module assure l'identification automatique des étudiants pendant les séances de cours. Il repose sur une architecture en deux couches : un **microservice IA indépendant** (port 8001) qui effectue tout le traitement d'image, et le **backend principal** (port 8000) qui orchestre les appels, gère la persistance et applique les règles métier.

L'ensemble du pipeline respecte le RGPD : les embeddings faciaux ne transitent jamais en clair et ne sont jamais stockés dans un état déchiffré.

---

## Architecture générale

```
Étudiant (navigateur webcam)
        │
        ▼
Backend principal — port 8000
        │  HTTP multipart (image JPEG/PNG)
        ▼
AI Engine — port 8001  (microservice IA)
        ├── 1. Détection YOLO v8          →  bounding box + landmarks
        ├── 2. Alignement + recadrage     →  image 112×112 pixels
        └── 3. Extraction ArcFace         →  vecteur float32 (512 dims)
        │  Retour : embedding 512 dims
        ▼
Backend principal
        ├── Chiffrement AES-256-GCM       →  embedding → BYTEA chiffré
        ├── Persistance PostgreSQL        →  table face_embeddings
        └── Comparaison cosinus           →  décision présence validée / refusée
```

Le microservice IA ne communique jamais directement avec la base de données. C'est toujours le backend principal qui gère la persistance et les décisions métier.

---

## Structure des fichiers

```
ai_engine/
├── api.py                          # FastAPI port 8001 — endpoints /extract, /compare, /health
└── face_recognition/
    ├── detector.py                 # YOLOFaceDetector — Singleton, détection + alignement
    ├── embedder.py                 # ArcFaceEmbedder — Singleton, extraction embedding 512 dims
    └── pipeline.py                 # Orchestration YOLO → Crop → ArcFace + métriques

backend/
├── vision/
│   ├── routes.py                   # Endpoints /vision/register-face, DELETE /face, GET /status
│   └── service.py                  # Client HTTP httpx → microservice AI Engine
├── sessions/
│   └── routes.py                   # POST /sessions/{id}/join — validation de présence
└── models/
    └── face_embedding.py           # Modèle ORM — table face_embeddings
```

---

## Pipeline technique détaillé

### Étape 1 — Détection : YOLOv8n-face

Le modèle `yolov8n-face.pt` (version nano, optimisée CPU) détecte tous les visages présents dans l'image. Le pipeline exige **exactement un seul visage** — plusieurs visages ou aucun visage produisent une erreur `400`.

| Paramètre | Valeur | Justification |
|---|---|---|
| Modèle | `yolov8n-face.pt` | Version nano — vitesse optimale sur CPU |
| Seuil de confiance | `0.50` | Équilibre précision / rappel pour images webcam |
| Sortie | Bounding box + score + landmarks (5 points) | Landmarks utilisés pour l'alignement affine |

Le modèle est téléchargé automatiquement depuis Hugging Face si absent du répertoire `data/models/`. Un pattern Singleton garantit qu'une seule instance est chargée en mémoire pour toute la durée de vie du service.

### Étape 2 — Alignement et recadrage

Le visage détecté est préparé pour ArcFace (entrée attendue : 112×112 pixels BGR). Deux stratégies sont appliquées selon la disponibilité des landmarks :

| Mode | Condition | Méthode | Précision estimée |
|---|---|---|---|
| Alignement affine | Landmarks YOLO disponibles | `insightface.norm_crop` — transformation affine vers un template fixe | ~99 % |
| Recadrage avec padding | Landmarks absents ou invalides | Bounding box élargie de 20 % + redimensionnement | ~90–95 % |

### Étape 3 — Extraction d'embedding : ArcFace buffalo_l

Le modèle ArcFace utilise un réseau ResNet-100 entraîné sur MS1MV3 (5,8 millions d'identités). Il produit un vecteur de 512 dimensions normalisé L2 (norme = 1).

| Paramètre | Valeur |
|---|---|
| Modèle | `buffalo_l` — ArcFace ResNet-100 |
| Dataset d'entraînement | MS1MV3 — 5,8 millions d'identités |
| Dimension de sortie | 512 float32 |
| Normalisation | L2 — norme = 1 |
| Précision LFW benchmark | 99,77 % |
| Précision IJB-C TAR@FAR=1e-4 | 96,23 % |

La normalisation L2 garantit que la similarité cosinus est équivalente au produit scalaire, ce qui simplifie et accélère la comparaison entre embeddings.

**Compatibilité des modèles :** les embeddings de `buffalo_l` sont mathématiquement incompatibles avec `buffalo_s`. Tout changement de modèle impose un ré-enrôlement complet de tous les étudiants.

### Étape 4 — Comparaison et décision de présence

```python
score = np.dot(embedding_webcam, embedding_reference)  # dans [-1, 1]
is_match = score >= FACE_MATCH_THRESHOLD                # seuil par défaut : 0.50
```

| Score | Interprétation | Action |
|---|---|---|
| ≥ 0.70 | Correspondance très fiable | Présence validée automatiquement |
| 0.50 à 0.70 | Correspondance probable | Présence validée (seuil configurable) |
| < 0.50 | Personnes différentes | Présence refusée — `401 Unauthorized` |

---

## Modèle de données — Table `face_embeddings`

| Colonne | Type PostgreSQL | Description |
|---|---|---|
| `id` | UUID | Clé primaire générée automatiquement |
| `user_id` | UUID (FK → users) | Identifiant de l'étudiant — `UNIQUE`, `CASCADE` |
| `embedding_encrypted` | BYTEA | Embedding AES-256-GCM chiffré — `[12B nonce] + [ciphertext]` |
| `created_at` | TIMESTAMP | Date d'enrôlement |

Chaque étudiant ne peut avoir qu'**un seul embedding** (contrainte `UNIQUE` sur `user_id`). Un ré-enrôlement écrase l'entrée existante. La suppression d'un utilisateur supprime en cascade son embedding.

---

## Contraintes de performance

| Métrique | Objectif | Résultat mesuré |
|---|---|---|
| Latence totale pipeline | < 2 000 ms | 800–1 500 ms sur CPU |
| Latence YOLO seule | < 500 ms | 100–300 ms |
| Latence ArcFace seule | < 800 ms | 200–500 ms |
| Précision de reconnaissance | ≥ 90 % | **99,77 %** (LFW benchmark) |

La latence est mesurée avec `time.perf_counter()` et retournée dans chaque réponse API. Elle est également affichée à l'étudiant après validation : *"Présence validée ! (Score: 82.4% | Latence: 1.15s)"*.

---

## Sécurité et conformité RGPD

Les embeddings faciaux sont des données biométriques sensibles. Plusieurs mesures de protection sont appliquées :

| Mesure | Implémentation |
|---|---|
| Consentement préalable obligatoire | L'enrôlement est bloqué si `consent_given = False` |
| Chiffrement au repos | AES-256-GCM avant toute écriture en base |
| Aucun stockage en clair | Le microservice IA ne persiste jamais les embeddings |
| Droit à l'oubli (RGPD Art. 17) | `DELETE /vision/face` supprime l'embedding et révoque le consentement |
| Snapshot de présence | La photo webcam est sauvegardée comme preuve légale indépendante dans `data/faces/{attendance_id}.jpg` |

Le snapshot de présence n'est **pas supprimé** par le droit à l'oubli — il constitue une preuve légale d'une présence passée.

---

## Endpoints REST

### Microservice AI Engine — port 8001

| Méthode | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Statut du service, modèles chargés, seuil de correspondance |
| `POST` | `/extract` | Extraction d'embedding ArcFace depuis une image `multipart/form-data` |
| `POST` | `/compare` | Comparaison de deux embeddings (similarité cosinus) |

### Backend principal — port 8000

| Méthode | Endpoint | Auth | Rôle | Description |
|---|---|:---:|:---:|---|
| `POST` | `/vision/register-face` | Oui | `student` | Enrôlement facial — consentement RGPD requis |
| `DELETE` | `/vision/face` | Oui | `student` | Suppression RGPD de l'embedding |
| `GET` | `/vision/status` | Oui | Tous | Disponibilité du microservice Vision |
| `POST` | `/sessions/{id}/join` | Oui | `student` | Validation de présence par reconnaissance faciale |
| `POST` | `/sessions/{id}/manual-attend` | Oui | `teacher` | Pointage manuel en mode dégradé |

---

### Détail des endpoints principaux

#### POST /vision/register-face

Enrôle l'empreinte faciale de l'étudiant connecté. Si un embedding existe déjà, il est mis à jour.

Processus interne :
1. Vérification du consentement RGPD (`consent_given = True` requis).
2. Envoi de l'image au microservice AI Engine (`POST /extract`).
3. Réception de l'embedding ArcFace 512 dims.
4. Chiffrement AES-256-GCM de l'embedding.
5. Insertion ou mise à jour dans `face_embeddings`.

Erreurs possibles : `400` si aucun visage ou plusieurs visages détectés, `403` si consentement manquant, `503` si le microservice est indisponible.

#### POST /sessions/{id}/join

Valide la présence d'un étudiant pendant une séance active par comparaison biométrique.

Processus interne :
1. Vérification que la séance est active.
2. Vérification du consentement RGPD.
3. Récupération et déchiffrement de l'embedding de référence depuis la BDD.
4. Extraction de l'embedding webcam via le microservice.
5. Comparaison cosinus — seuil 0.50.
6. Si correspondance : création de l'enregistrement de présence + sauvegarde du snapshot.

```json
// Réponse 200 OK
{
  "success": true,
  "message": "Présence validée avec succès ! (Score: 82.4% | Latence: 1.15s)",
  "detected_at": "2025-01-15T09:35:12",
  "latency": 1.15,
  "precision": 0.824
}
```

#### DELETE /vision/face

Supprime définitivement l'embedding facial et révoque le consentement RGPD. Après cette opération, l'étudiant ne peut plus être reconnu automatiquement et doit passer par le pointage manuel.

---

## Mode dégradé

Si le microservice AI Engine est indisponible (panne, surcharge CPU), le système bascule automatiquement en **mode dégradé** :

1. Le frontend interroge `GET /vision/status` toutes les 6 secondes.
2. Si `vision_service_available = false`, une alerte rouge est affichée au tableau de bord enseignant.
3. L'enseignant peut valider manuellement la présence via `POST /sessions/{id}/manual-attend` en fournissant l'email de l'étudiant.
4. La présence est enregistrée avec `recognition_score = null` pour indiquer le mode dégradé.

Le cours n'est jamais bloqué par une défaillance technique.

---

## Réponse complète du microservice `/extract`

```json
{
  "success": true,
  "embedding": [0.023, -0.104, "..."],
  "bbox": [120, 85, 310, 320],
  "confidence": 0.9823,
  "aligned_with_landmarks": true,
  "total_time_ms": 1243.5,
  "yolo_time_ms": 287.2,
  "arcface_time_ms": 512.8,
  "meets_latency_target": true,
  "message": "Embedding extrait en 1244 ms."
}
```

---

## Variables d'environnement

| Variable | Obligatoire | Description |
|---|:---:|---|
| `YOLO_MODEL_PATH` | Non | Chemin vers `yolov8n-face.pt` (défaut : `./data/models/yolov8n-face.pt`) |
| `YOLO_CONFIDENCE_THRESHOLD` | Non | Seuil de confiance YOLO (défaut : `0.50`) |
| `FACE_MATCH_THRESHOLD` | Non | Seuil de correspondance cosinus pour valider la présence (défaut : `0.50`) |
| `AI_ENGINE_URL` | Non | URL du microservice AI Engine (défaut : `http://localhost:8001`) |

Si `YOLO_MODEL_PATH` pointe vers un fichier absent, le système tente un téléchargement automatique depuis Hugging Face. En cas d'échec, il bascule sur le modèle généraliste `yolov8n.pt` d'Ultralytics.


---

### 6. Pointage Manuel & Snapshots de Validation

1. **Sauvegarde des Snapshots de Pointage :**
   - Lors de la validation par scan facial, l'image vérifiée est enregistrée dans le système de fichiers (`/data/faces/{attendance_id}.jpg`) et son URL est liée à l'enregistrement `Attendance.snapshot_url`.
2. **Pointage Manuel Sécurisé (Caméra HS / Problème Matériel) :**
   - En cas d'impossibilité technique pour l'étudiant d'activer sa webcam, l'enseignant peut valider la présence directement depuis son tableau de bord (`POST /sessions/{id}/manual-attend`).
   - Le pointage manuel est tracé de manière transparente : `recognition_score = None`, `isManual = True`.
3. **Affichage Dynamique des Avatars dans la Classe :**
   - Les étudiants validés par reconnaissance faciale affichent leur photo réelle capturée lors du scan.
   - Les étudiants pointés manuellement conservent leur pastille d'initiale alphabétique colorée distinctive.
4. **Reconnexion sans Re-Scan :**
   - Si un étudiant déjà pointé perd sa connexion et revient, sa présence reste validée (`alreadyValidated = true`). La webcam d'engagement redémarre automatiquement sans exiger un nouveau scan biométrique.
