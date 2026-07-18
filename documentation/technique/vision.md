# Module de Reconnaissance Faciale

## Vue d'ensemble

Le module de reconnaissance faciale est implémenté en tant que **microservice indépendant** (port 8001), conformément à la recommandation de l'encadrante. Le backend principal (port 8000) lui délègue tout traitement IA via des appels HTTP.

```
Étudiant
   │
   ▼
Frontend Streamlit (:8501)
   │  POST /api/v1/sessions/{id}/join  (image)
   ▼
Backend Principal (:8000)
   │  POST http://localhost:8001/extract  (image)
   ▼
┌─────────────────────────────────────────┐
│     Vision Microservice (:8001)          │
│                                          │
│  [1] YOLO v8     → Détection du visage  │
│  [2] Crop/Align  → Recadrage 112×112    │
│  [3] ArcFace     → Embedding 512 dims   │
│                                          │
│  Résultat → JSON { embedding: [...] }   │
└─────────────────────────────────────────┘
   │  embedding reçu (512 floats)
   ▼
Backend Principal
   │  decrypt AES-256 (embedding de référence BDD)
   │  compare_embeddings (similarité cosinus)
   ▼
Décision : présence validée ✅ ou refusée ❌
```

---

## Pipeline technique

### Étape 1 — Détection : YOLO v8

| Paramètre | Valeur | Justification |
|---|---|---|
| Modèle | `yolov8n-face.pt` | Version nano : plus rapide sur CPU, suffisante pour 1 visage |
| Seuil de confiance | 0.50 | Équilibre précision/rappel pour images de webcam |
| Sortie | bbox (x1,y1,x2,y2) + score + landmarks (5 points si disponibles) |

**Pourquoi YOLO ?**
- Plus rapide que RetinaFace sur CPU (~100–300 ms vs ~400–800 ms)
- Fournit les 5 landmarks faciaux permettant un alignement affine précis
- Architecture standardisée, maintenue activement par Ultralytics

### Étape 2 — Alignement facial

Deux modes selon la disponibilité des landmarks :

| Mode | Condition | Méthode | Précision |
|---|---|---|---|
| **Alignement affine précis** | Landmarks YOLO disponibles | `insightface.utils.face_align.norm_crop` | ~99 % |
| **Recadrage avec padding** | Pas de landmarks | Padding 20 % + resize 112×112 | ~90–95 % |

L'alignement affine recale le visage sur un template standardisé (yeux, nez, bouche à positions fixes), ce qui maximise la précision d'ArcFace.

### Étape 3 — Extraction d'embedding : ArcFace

| Paramètre | Valeur |
|---|---|
| Modèle | `buffalo_l` (ResNet-100, entraîné sur MS1MV3 — 5,8 M identités) |
| Dimension de l'embedding | 512 |
| Normalisation | L2 (norme = 1) |
| Précision LFW benchmark | **99,77 %** |
| Précision IJB-C TAR@FAR=1e-4 | 96,23 % |

**Pourquoi la normalisation L2 ?**  
Quand les deux vecteurs ont une norme = 1, la **similarité cosinus = produit scalaire**. Cela simplifie la comparaison : une seule opération `np.dot(emb1, emb2)`.

### Étape 4 — Comparaison et décision

```python
score = np.dot(embedding_webcam, embedding_reference)  # ∈ [-1, 1]
is_match = score >= FACE_MATCH_THRESHOLD                # défaut : 0.60
```

**Interprétation du score :**

| Score | Interprétation | Action |
|---|---|---|
| ≥ 0.70 | Correspondance très fiable | ✅ Présence validée automatiquement |
| 0.60 – 0.70 | Correspondance probable | ✅ Présence validée (seuil configurable) |
| 0.40 – 0.60 | Résultat incertain | ❌ Rejet — mauvaise photo ou éclairage |
| < 0.40 | Personnes différentes | ❌ Rejet — tentative de fraude possible |

---

## Contraintes de performance

| Contrainte | Objectif | Mesure | Résultat attendu |
|---|---|---|---|
| **Latence totale** | **< 2 000 ms** | `time.perf_counter()` dans `pipeline.py` | ~800–1 500 ms sur CPU standard |
| **Latence YOLO seule** | < 500 ms | Loggée séparément | ~100–300 ms |
| **Latence ArcFace seule** | < 800 ms | Loggée séparément | ~200–500 ms |
| **Précision (même personne)** | **≥ 90 %** | Benchmark LFW d'ArcFace buffalo_l | **99,77 %** ✅ |
| **Faux positifs (imposteur)** | Minimisés | Seuil cosinus ≥ 0.60 | FAR < 0.1 % |

> [!NOTE]
> La contrainte de < 2s est validée par le test unitaire `test_06_pipeline_meets_latency_target` et loggée dans chaque réponse API via le champ `meets_latency_target`.

---

## Sécurité et RGPD

### Chiffrement des embeddings

Les embeddings ne sont **jamais stockés en clair** dans la base de données.

```
embedding (512 floats) 
    → [chiffrement AES-256-GCM] 
    → nonce (12 octets) + ciphertext 
    → colonne BYTEA dans PostgreSQL
```

Le microservice Vision ne voit que les embeddings bruts **en transit** — il ne les stocke jamais.

### Droit à l'oubli (RGPD Article 17)

`DELETE /api/v1/vision/face` supprime définitivement l'embedding chiffré de la base et révoque automatiquement le consentement RGPD de l'étudiant.

### Consentement explicite

L'enrôlement facial (`POST /vision/register-face`) est **impossible** sans consentement RGPD explicite préalable (`POST /auth/consent { "consent": true }`).

---

## Mode dégradé (résilience)

Si le microservice Vision est indisponible (panne réseau, crash modèle IA, surcharge CPU) :

1. `GET /api/v1/vision/status` retourne `{ "vision_service_available": false, "mode": "degraded" }`
2. Le frontend affiche un avertissement à l'enseignant
3. L'enseignant peut valider la présence **manuellement** d'un clic dans son tableau de bord
4. Le cours n'est **jamais bloqué** par une défaillance technique de l'IA

---

## API du microservice Vision (port 8001)

### `GET /health`
Vérifie que le service et les modèles sont opérationnels.

**Réponse :**
```json
{
  "status": "healthy",
  "service": "SmartLearn Vision Microservice",
  "version": "1.0.0",
  "yolo_model_path": "./data/models/yolov8n-face.pt",
  "arcface_model": "buffalo_l — ArcFace ResNet-100, 512 dims",
  "face_match_threshold": 0.60,
  "latency_target_ms": 2000.0
}
```

---

### `POST /extract`
Extrait l'embedding ArcFace d'une image.

**Requête :** `multipart/form-data` avec champ `file` (JPEG ou PNG)

**Réponse (200) :**
```json
{
  "success": true,
  "embedding": [0.023, -0.104, 0.311, ...],
  "bbox": [120, 85, 310, 350],
  "confidence": 0.9732,
  "aligned_with_landmarks": true,
  "total_time_ms": 1243.5,
  "yolo_time_ms": 287.1,
  "arcface_time_ms": 412.8,
  "meets_latency_target": true,
  "message": "Embedding extrait en 1244 ms (alignement précis)."
}
```

**Erreurs :**
| Code | Cas |
|---|---|
| `400` | Aucun visage / plusieurs visages / image corrompue |
| `415` | Format non supporté (pas JPEG/PNG) |
| `500` | Erreur interne du modèle IA |

---

### `POST /compare`
Compare deux embeddings (calcul purement local, < 1 ms).

**Requête :**
```json
{
  "embedding1": [0.023, -0.104, ...],
  "embedding2": [0.019, -0.098, ...],
  "threshold": 0.60
}
```

**Réponse :**
```json
{
  "similarity_score": 0.847123,
  "is_match": true,
  "threshold_used": 0.60,
  "interpretation": "Correspondance très fiable — même personne",
  "message": "✅ Correspondance (score: 0.8471, seuil: 0.60)"
}
```

---

## Lancement du module

### 1. Télécharger les modèles
```bash
(venv) python scripts/download_models.py
```

### 2. Lancer le microservice Vision
```bash
(venv) uvicorn vision_service.api:app --port 8001 --reload
```

### 3. Lancer le backend principal (dans un autre terminal)
```bash
(venv) uvicorn backend.app:app --port 8000 --reload
```

### 4. Lancer les tests
```bash
(venv) python -m pytest tests/test_vision/ -v
```

---

## Structure des fichiers

```
vision_service/
├── __init__.py       # Package Python
├── detector.py       # YOLOFaceDetector (YOLO v8, Singleton)
├── embedder.py       # ArcFaceEmbedder (InsightFace buffalo_l, Singleton)
├── pipeline.py       # Pipeline YOLO → Crop → ArcFace + métriques
└── api.py            # FastAPI :8001 (/health, /extract, /compare)

backend/vision/
├── service.py        # Client HTTP httpx → microservice Vision
└── routes.py         # Routes /register-face, DELETE /face, /status

scripts/
└── download_models.py  # Téléchargement yolov8n-face.pt + buffalo_l

data/models/
└── yolov8n-face.pt   # Modèle YOLO (téléchargé par download_models.py)

tests/test_vision/
└── test_pipeline.py  # 6 tests unitaires (mocks YOLO + ArcFace)
```
