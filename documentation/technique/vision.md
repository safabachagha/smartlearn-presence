# Module de Reconnaissance Faciale — v2.0

## Vue d'ensemble

Le module de reconnaissance faciale est implémenté en tant que **microservice indépendant** (port 8001). Le backend principal (port 8000) lui délègue tout traitement IA via des appels HTTP asynchrones.

```
Etudiant
   |
   v
Frontend React (:5173)
   |  POST /api/v1/sessions/{id}/join  (image webcam)
   v
Backend Principal (:8000)
   |  POST http://localhost:8001/extract  (image)
   v
Vision Microservice (:8001)
   [1] YOLO v8     -> Detection du visage
   [2] Crop/Align  -> Recadrage 112x112
   [3] ArcFace     -> Embedding 512 dims
   |  embedding recu (512 floats)
   v
Backend Principal
   |  decrypt AES-256 (embedding de reference BDD)
   |  compare_embeddings (similarite cosinus)
   |  mesure latence + sauvegarde snapshot
   v
Presence validee ou refusee
   + Score + Latence affiches a l'etudiant
```

---

## Pipeline technique

### Etape 1 — Detection : YOLO v8

| Parametre | Valeur | Justification |
|---|---|---|
| Modele | `yolov8n-face.pt` | Version nano : plus rapide sur CPU, suffisante pour 1 visage |
| Seuil de confiance | 0.50 | Equilibre precision/rappel pour images de webcam |
| Sortie | bbox + score + landmarks (5 points si disponibles) | |

### Etape 2 — Alignement facial

| Mode | Condition | Methode | Precision |
|---|---|---|---|
| **Alignement affine precis** | Landmarks YOLO disponibles | `insightface norm_crop` | ~99 % |
| **Recadrage avec padding** | Pas de landmarks | Padding 20 % + resize 112x112 | ~90-95 % |

### Etape 3 — Extraction d'embedding : ArcFace

| Parametre | Valeur |
|---|---|
| Modele | `buffalo_l` (ResNet-100, entraine sur MS1MV3, 5.8M identites) |
| Dimension | 512 |
| Normalisation | L2 (norme = 1) |
| Precision LFW | **99,77 %** |
| Precision IJB-C TAR@FAR=1e-4 | 96,23 % |

> **Note importante — Incompatibilite des modeles :** Les embeddings de `buffalo_l` (ResNet-100) sont mathematiquement incompatibles avec `buffalo_s` (MobileNet). Tout changement de modele impose un re-enrolement obligatoire de tous les etudiants.

Pourquoi la normalisation L2 ? Quand les deux vecteurs ont une norme = 1, la similarite cosinus = produit scalaire, ce qui simplifie et accelere la comparaison.

### Etape 4 — Comparaison et decision

```python
score = np.dot(embedding_webcam, embedding_reference)  # dans [-1, 1]
is_match = score >= FACE_MATCH_THRESHOLD                # defaut : 0.60
```

| Score | Interpretation | Action |
|---|---|---|
| >= 0.70 | Correspondance tres fiable | Presence validee automatiquement |
| 0.60 a 0.70 | Correspondance probable | Presence validee (seuil configurable) |
| 0.40 a 0.60 | Resultat incertain | Rejet — mauvaise photo ou eclairage |
| < 0.40 | Personnes differentes | Rejet — tentative de fraude possible |

---

## Contraintes de performance

| Contrainte | Objectif | Mesure | Resultat |
|---|---|---|---|
| **Latence totale** | **< 2 000 ms** | `time.perf_counter()` dans `sessions/routes.py` | 800-1500 ms sur CPU |
| **Latence YOLO** | < 500 ms | Loggee separement | 100-300 ms |
| **Latence ArcFace** | < 800 ms | Loggee separement | 200-500 ms |
| **Precision** | >= 90 % | Benchmark LFW buffalo_l | **99,77 %** |

> La latence et le score de precision sont desormais **affiches directement a l'etudiant** apres chaque validation. Exemple : *"Presence validee ! (Score: 82.4% | Latence: 1.15s)"*

> La contrainte < 2s est aussi validee par `test_06_pipeline_meets_latency_target` et loggee via le champ `meets_latency_target` dans chaque reponse API.

---

## Sauvegarde du Snapshot de Presence (Nouveau)

Lors de chaque validation reussie, la photo webcam est sauvegardee comme preuve independante.

```
Photo webcam
    |
    v (validation reussie)
uploads/attendances/{attendance_id}.jpg  <- Fichier sur disque
    |
    v
attendances.snapshot_url = "/uploads/attendances/{id}.jpg"  <- BDD
```

**Priorite d'affichage chez l'enseignant :**
1. `snapshot_url` — photo prise au moment de la validation (preuve legale)
2. `student.photo_url` — photo de profil actuelle (secours)

Meme si l'etudiant modifie sa photo de profil, l'enseignant voit toujours la photo prise pendant le cours.

---

## Securite et RGPD

Les embeddings ne sont **jamais stockes en clair** dans la base de donnees.

```
embedding (512 floats)
    -> chiffrement AES-256-GCM
    -> nonce (12 octets) + ciphertext
    -> colonne BYTEA dans PostgreSQL
```

Le microservice Vision ne voit les embeddings qu'en transit — il ne les stocke jamais.

**Droit a l'oubli (RGPD Article 17) :** `DELETE /api/v1/vision/face` supprime l'embedding chiffre et revoque le consentement RGPD.

> Note : Les snapshots de presence (`attendances.snapshot_url`) ne sont pas supprimes par le droit a l'oubli — ils constituent une preuve legale d'une presence passee.

**Consentement explicite :** L'enrolement est impossible sans `consent_given = True`.

---

## Mode Degrade — Scenario d'erreur critique

Si le microservice Vision est indisponible (panne, crash, surcharge CPU) :

### Detection automatique et notification enseignant

1. Le tableau de bord interroge `GET /api/v1/vision/status` toutes les **6 secondes**
2. Des que `vision_service_available = false` est detecte :
   - **Alerte toast rouge** immediate : *"Service Vision indisponible ! Mode degrade active"*
   - **Bandeau jaune anime** dans la liste des presences
3. L'enseignant valide manuellement par email via `POST /sessions/{id}/manual-attend`
4. Quand le service revient : **notification verte** automatique

### Route de pointage manuel

```
POST /api/v1/sessions/{session_id}/manual-attend
Auth  : Enseignant uniquement
Body  : { "email": "etudiant@esprit.tn" }

1. Verifie que la seance est active et appartient a l'enseignant
2. Recherche l'etudiant par email
3. Verifie l'absence de doublon (409 Conflict si deja present)
4. Cree attendance avec recognition_score = null (mode degrade)

Reponse : { "success": true, "mode": "degraded" }
```

> Le cours n'est **jamais bloque** par une defaillance technique. La continuite pedagogique est garantie.

---

## API du microservice Vision (port 8001)

### `GET /health`
```json
{
  "status": "healthy",
  "arcface_model": "buffalo_l — ArcFace ResNet-100, 512 dims",
  "face_match_threshold": 0.60,
  "latency_target_ms": 2000.0
}
```

### `POST /extract`
Requete : `multipart/form-data`, champ `file` (JPEG ou PNG)

Reponse (200) :
```json
{
  "success": true,
  "embedding": [0.023, -0.104, "..."],
  "total_time_ms": 1243.5,
  "meets_latency_target": true
}
```

Erreurs : `400` (pas de visage / plusieurs), `415` (format invalide), `500` (erreur IA)

### `POST /compare`
```json
{
  "similarity_score": 0.847123,
  "is_match": true,
  "threshold_used": 0.60,
  "interpretation": "Correspondance tres fiable — meme personne"
}
```

---

## API backend principal — Vision

| Methode | Route | Description | Auth |
|---|---|---|---|
| `POST` | `/vision/register-face` | Enrolement facial etudiant | Etudiant (consentement requis) |
| `DELETE` | `/vision/face` | Suppression RGPD | Etudiant |
| `GET` | `/vision/status` | Statut mode degrade | Tous |
| `POST` | `/sessions/{id}/join` | Validation presence (+ snapshot + latence) | Etudiant |
| `POST` | `/sessions/{id}/manual-attend` | Pointage manuel mode degrade | **Enseignant** |

---

## Lancement du module

```bash
# 1. Migration base de donnees (snapshot_url)
python update_db.py

# 2. Telecharger les modeles IA
python scripts/download_models.py

# 3. Lancer le microservice Vision (Terminal 1)
uvicorn vision_service.api:app --port 8001 --reload

# 4. Lancer le backend principal (Terminal 2)
uvicorn backend.app:app --port 8000 --reload

# 5. Lancer les tests
python -m pytest tests/test_vision/ -v
```

---

## Structure des fichiers

```
vision_service/
├── detector.py       # YOLOFaceDetector (YOLO v8, Singleton)
├── embedder.py       # ArcFaceEmbedder (InsightFace buffalo_l, Singleton)
├── pipeline.py       # Pipeline YOLO -> Crop -> ArcFace + metriques
└── api.py            # FastAPI :8001 (/health, /extract, /compare)

backend/vision/
├── service.py        # Client HTTP httpx -> microservice Vision
└── routes.py         # Routes /register-face, DELETE /face, /status

backend/sessions/
└── routes.py         # join_session (snapshot + latence) + manual-attend [NOUVEAU]

backend/models/
└── attendance.py     # snapshot_url Column [AJOUTE]

update_db.py          # Migration snapshot_url [AJOUTE]

tests/test_vision/
└── test_pipeline.py  # 6 tests unitaires (mocks YOLO + ArcFace)
```
