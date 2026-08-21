# Module 3 — Analyse d'Engagement Étudiant

## Vue d'ensemble

Ce module mesure en temps réel l'attention des étudiants pendant les séances actives. Pour chaque frame webcam reçue, il calcule trois indicateurs indépendants — présence, regard et expression — qu'il combine en un score d'engagement global sur 100. Quand ce score chute sous le seuil critique de **50 %** pendant **5 minutes consécutives complètes**, une alerte est déclenchée et transmise à l'enseignant.

Le pipeline IA s'exécute dans le microservice AI Engine (port 8001). Le backend principal (port 8000) reçoit les métriques, les persiste et gère la logique d'alerte. Le frontend capture les frames et les compresse automatiquement en **WebP adaptatif** (fallback JPEG) avant envoi.

---

## Architecture générale

```
Étudiant (navigateur webcam — 1 frame toutes les 5 secondes)
        │
        │  Compression adaptative côté frontend :
        │  • WebP (~4 Ko/frame)  si navigateur moderne
        │  • JPEG (~10 Ko/frame) si navigateur ancien (fallback)
        ▼
Backend principal — port 8000
POST /api/v1/engagement/frame   (multipart/form-data)
        │
        ▼
AI Engine — port 8001
POST /analyze-engagement
        │
        ├── 1. YOLOv8n-face        →  présence (confidence CNN)
        ├── 2. Recadrage 112×112   →  crop visage + padding 20%
        ├── 3. L2CS-Net            →  yaw, pitch en degrés
        ├── 4. HSEmotion ONNX      →  émotion + valence
        └── 5. One Euro Filter     →  lissage temporel adaptatif (par étudiant)
                │
                └── Formule CDC   →  score global [0.0, 100.0]
        │  Retour : métriques JSON
        ▼
Backend principal
        ├── Persistance PostgreSQL  →  table engagement_records
        └── Logique d'alerte        →  fenêtre glissante 5 min réelle
                                       + EWMA + régression linéaire
                                       →  table engagement_alerts
```

---

## Compression WebP Adaptative (Frontend)

### Problème résolu

Sans compression, chaque frame JPEG envoyée depuis la webcam pèse environ 80–150 Ko. Avec 40 étudiants simultanés envoyant une frame toutes les 5 secondes, cela représente un trafic réseau de **960 Ko/s à 1,2 Mo/s**. Sur des réseaux Wi-Fi partagés (université, amphi), ce trafic provoque des latences et des pertes de frames.

### Solution implémentée

Le composant `EngagementWebcamTracker.jsx` détecte automatiquement le support WebP du navigateur à l'exécution et choisit le meilleur format disponible :

```javascript
// Détection des capacités du navigateur (runtime, sans librairie externe)
const isWebPSupported = (() => {
  try {
    return canvas.toDataURL("image/webp").startsWith("data:image/webp");
  } catch {
    return false;
  }
})();

const mimeType = isWebPSupported ? "image/webp" : "image/jpeg";
const fileExt  = isWebPSupported ? "webp"       : "jpg";
const quality  = isWebPSupported ? 0.75         : 0.85;  // qualité optimisée par format
```

### Résultats de compression

| Format | Taille moyenne/frame | Qualité IA | Navigateurs |
|---|---|---|---|
| **WebP** (qualité 0.75) | ~4 Ko | Identique | Chrome 17+, Firefox 65+, Edge 18+, Safari 14+ |
| **JPEG** (qualité 0.85) | ~10–15 Ko | Identique | Tous navigateurs |

La réduction du trafic réseau atteint **60–73 %** sur les navigateurs modernes sans aucune dégradation de la précision IA.

### Compatibilité côté serveur (AI Engine)

Le endpoint `/analyze-engagement` du microservice AI Engine accepte les deux formats sans distinction. OpenCV et Pillow décodent nativement WebP et JPEG :

```python
# ai_engine/api.py — décodage agnostique au format
image_bytes = await file.read()
nparr = np.frombuffer(image_bytes, np.uint8)
img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)  # WebP et JPEG décodés identiquement
```

---

## Structure des fichiers

```
ai_engine/
└── engagement/
    ├── engagement_pipeline.py    # Orchestrateur principal — Singleton EngagementPipeline
    ├── engagement_worker.py      # File asynchrone — asyncio.Queue + ThreadPoolExecutor
    ├── gaze_l2cs.py              # Estimateur de regard L2CS-Net (ResNet-50)
    ├── emotion_hsemotion.py      # Reconnaissance d'émotions HSEmotion ONNX
    └── smoothing.py              # Lissage One Euro Filter (Casiez et al. 2012)

backend/
├── engagement/
│   ├── routes.py                 # Endpoints REST /engagement/...
│   └── crud.py                   # Enregistrement + fenêtre 5 min + EWMA + alertes
└── models/
    └── engagement.py             # Tables engagement_records et engagement_alerts

frontend/src/components/
└── EngagementWebcamTracker.jsx   # Capture webcam + compression WebP/JPEG + envoi
```

---

## Pipeline IA détaillé

### Étape 1 — Score de présence (YOLOv8n-face)

Le même détecteur YOLO utilisé pour la reconnaissance faciale fournit ici le score de **confiance native** de détection comme indicateur de présence. Si aucun visage n'est détecté, tous les scores sont mis à zéro et l'engagement vaut 0.

Le visage détecté est recadré à 112×112 pixels avec un padding de 20 % pour capturer le front et le menton — ce crop alimente les deux moteurs suivants.

### Étape 2 — Score de regard (L2CS-Net)

**Modèle :** L2CS-Net (ResNet-50), entraîné sur GazeCapture (2,4 millions d'images, ~1 450 participants).

Le modèle prédit deux angles en degrés :

- **Yaw** — rotation gauche/droite
- **Pitch** — inclinaison haut/bas

Ces angles sont convertis en score de focalisation via une **gaussienne 2D** (zone fovéale humaine, Strasburger et al. 2011) :

$$gaze\_score = \exp\!\left(-\frac{yaw^2 + pitch^2}{2\,\sigma^2}\right) \quad \sigma = 20°$$

La direction du regard est ensuite classifiée en cinq quadrants :

| Quadrant | Condition |
|---|---|
| `center` | \|yaw\| ≤ 10° ET \|pitch\| ≤ 10° |
| `left` | yaw < −15° |
| `right` | yaw > +15° |
| `up` | pitch < −10° |
| `down` | pitch > +10° |

**Règle critique :** si `presence_score ≤ 0.05` (aucun visage détecté), le regard est forcé à `is_on_screen = false` quelle que soit la valeur yaw/pitch. Les angles par défaut à 0.0° (absence de visage) produiraient sinon un faux positif `center`.

**Fallback :** si les poids L2CS-Net sont absents, le système bascule automatiquement sur une estimation via le ratio iris MediaPipe FaceMesh (précision ±15°).

### Étape 3 — Score d'expression (HSEmotion ONNX)

**Modèle :** HSEmotion EfficientNet (Savchenko, 2023 — 1er prix ABAW-10).

Deux modes de fonctionnement selon le modèle disponible :

| Mode | Modèle | Méthode de calcul |
|---|---|---|
| VAD (priorité) | `enet_b2_8_va_mtl` | Valence directe prédite ∈ [−1, +1] |
| 8-classes (fallback) | `enet_b0_8_best_afew` | Valence pondérée via modèle circumplex de Russell (1980) |

Dans les deux cas, la conversion en score normalisé est :

$$expression\_score = \frac{valence + 1.0}{2.0} \in [0.0,\, 1.0]$$

Les émotions `neutral`, `happiness` et `surprise` reçoivent un bonus pour ne pas pénaliser un étudiant attentif qui présente une expression calme.

### Étape 4 — Lissage temporel (One Euro Filter)

**Référence :** Casiez, Roussel & Vogel, CHI 2012.

Trois filtres indépendants lissent les trois métriques brutes. Le One Euro Filter est un filtre adaptatif qui ajuste son coefficient de lissage à la vitesse du signal : il atténue le bruit haute fréquence (jitter webcam) sans introduire de délai perceptible sur les vrais changements d'attention.

| Paramètre | Valeur | Justification |
|---|---|---|
| `freq` | 1.0 Hz | 1 frame analysée toutes les ~5 secondes |
| `mincutoff` | 0.004 Hz | Lissage fort pour signaux lents |
| `beta` | 0.02 | Réactivité aux changements rapides |

**Isolation multi-étudiants :** chaque étudiant dispose de son propre filtre indépendant dans un dictionnaire `self._student_smoothers: Dict[str, EngagementSmoother]`. L'accès concurrent multi-threads est sécurisé par `threading.Lock()`. Les filtres sont réinitialisés à la clôture de la séance (`PATCH /sessions/{id}/end`).

### Étape 5 — Score d'engagement global (Formule CDC)

$$engagement = (0.4 \times presence + 0.3 \times gaze + 0.3 \times expression) \times 100$$

Les coefficients sont configurables via les variables d'environnement `ENGAGEMENT_ALPHA`, `ENGAGEMENT_BETA` et `ENGAGEMENT_GAMMA`. Le score est borné dans `[0.0, 100.0]`.

| Niveau | Plage de score | Label |
|---|---|---|
| 3 | ≥ 75 | Very High |
| 2 | 50 – 74 | High |
| 1 | 25 – 49 | Low |
| 0 | < 25 | Very Low |

---

## Modèle de données

### Table `engagement_records`

Un enregistrement est créé pour chaque frame analysée (environ toutes les 5 secondes par étudiant).

| Colonne | Type | Description |
|---|---|---|
| `id` | UUID | Clé primaire |
| `session_id` | UUID (FK) | Séance concernée — `CASCADE` |
| `student_id` | UUID (FK) | Étudiant concerné — `CASCADE` |
| `recorded_at` | TIMESTAMP | Horodatage de l'analyse, indexé |
| `presence_score` | FLOAT | Score de présence [0.0, 1.0] |
| `gaze_score` | FLOAT | Score de regard gaussien [0.0, 1.0] |
| `expression_score` | FLOAT | Score de valence normalisée [0.0, 1.0] |
| `engagement_score` | FLOAT | Score global CDC [0.0, 100.0] |
| `emotion_label` | VARCHAR(20) | Classe dominante HSEmotion |
| `gaze_direction` | VARCHAR(10) | Quadrant du regard |
| `raw_yaw` | FLOAT | Yaw brut L2CS en degrés |
| `raw_pitch` | FLOAT | Pitch brut L2CS en degrés |
| `raw_valence` | FLOAT | Valence brute HSEmotion ∈ [−1, +1] |

### Table `engagement_alerts`

Une alerte est créée quand le score EWMA d'un étudiant chute sous **50 %** pendant **5 minutes consécutives complètes** — seuil conforme au cahier des charges.

| Colonne | Type | Description |
|---|---|---|
| `id` | UUID | Clé primaire |
| `session_id` | UUID (FK) | Séance concernée |
| `student_id` | UUID (FK) | Étudiant concerné |
| `triggered_at` | TIMESTAMP | Moment du déclenchement |
| `resolved_at` | TIMESTAMP | Moment de la résolution (NULL si active) |
| `engagement_score` | FLOAT | Score moyen EWMA au déclenchement |
| `alert_level` | VARCHAR(20) | `WARNING` ou `CRITICAL` |

---

## Logique d'alerte — Fenêtre Glissante 5 Minutes Réelle

La logique d'alerte s'exécute dans `backend/engagement/crud.py` après chaque enregistrement.

### Paramètres de configuration

```python
CRITICAL_THRESHOLD    = 50.0   # Seuil cahier des charges : score < 50 pendant 5 min
ALERT_WINDOW_MINUTES  = 5      # Fenêtre glissante en minutes
MIN_SAMPLES_FOR_ALERT = 10     # Minimum de mesures dans la fenêtre (évite le bruit)
EWMA_HALF_LIFE_SEC    = 30.0   # Demi-vie EWMA en secondes
CRITICAL_SLOPE_CUTOFF = -0.3   # Pente de chute critique
```

### Algorithme complet (3 étapes)

**Étape 1 — Récupération de la fenêtre glissante**

```python
five_min_ago = now - timedelta(minutes=ALERT_WINDOW_MINUTES)
recent_records = db.query(EngagementRecord).filter(
    EngagementRecord.session_id == session_id,
    EngagementRecord.student_id == student_id,
    EngagementRecord.recorded_at >= five_min_ago,
).order_by(EngagementRecord.recorded_at.asc()).all()
```

**Étape 2 — Vérification de la durée réelle (condition clé)**

La condition la plus importante : la fenêtre doit couvrir au moins **290 secondes** (5 minutes moins 10 secondes de tolérance) ET tous les scores doivent être sous le seuil :

```python
oldest = recent_records[0].recorded_at
window_duration_sec = (now - oldest).total_seconds()

# Vérification que TOUS les scores de la fenêtre sont < 50
all_below_threshold = all(s < CRITICAL_THRESHOLD for s in scores)

# Déclenchement uniquement si fenêtre >= 5 min ET tous les scores < 50
if window_duration_sec >= 290 and all_below_threshold:
    # → Déclencher l'alerte
```

Cette double condition garantit que l'alerte ne se déclenche pas sur une baisse ponctuelle — le score doit rester **sous 50 % de façon continue pendant 5 minutes réelles**.

**Étape 3 — EWMA + Régression pour la classification**

Une fois les conditions temporelles vérifiées, le niveau de l'alerte (`WARNING` ou `CRITICAL`) est déterminé par la pente de régression :

$$w_i = \exp\!\left(\frac{t_i \cdot \ln 2}{half\_life}\right) \quad ewma = \frac{\sum w_i \cdot score_i}{\sum w_i}$$

| Condition | Niveau |
|---|---|
| `window >= 290s` ET `all_below_threshold` ET `pente ≥ −0.3` | `WARNING` |
| `window >= 290s` ET `all_below_threshold` ET `pente < −0.3` | `CRITICAL` (chute rapide) |
| Score remonte au-dessus de 50 % | Résolution automatique de l'alerte |

### Comportement de l'alerte côté frontend

- L'alerte est affichée à l'étudiant dans un **banner rouge persistant** qui reste visible jusqu'à ce qu'il le ferme manuellement (bouton ✕).
- L'alerte `alert_triggered = true` n'est retournée par le backend qu'une seule fois, à la création de l'alerte, pas à chaque frame suivante.
- Une alerte existante non résolue ne génère pas de doublon en base.

### Log de débogage

Le backend imprime les métriques de calcul à chaque évaluation :

```
[ENGAGEMENT] Student <uuid> | Samples: 59 | Fenêtre: 295s | EWMA: 47.2 | Tous<50: True
[ALERTE CRÉÉE] WARNING | EWMA=47.2% | Fenêtre=295s
```

---

## Exécution asynchrone

Les frames arrivent en continu depuis plusieurs étudiants simultanément. Pour éviter de bloquer l'API principale, un système de file d'attente asynchrone est utilisé :

- **Queue :** `asyncio.Queue(maxsize=100)` — une file unique par session
- **Workers :** `ThreadPoolExecutor` avec 4 workers dédiés (configurable)
- **Stratégie de débordement :** Drop-Oldest — si la file est pleine, la frame la plus ancienne est abandonnée pour laisser place à la nouvelle

---

## Endpoints REST

Tous les endpoints sont sous `/api/v1/engagement`.

| Méthode | Endpoint | Auth | Rôle | Description |
|---|---|:---:|:---:|---|
| `POST` | `/frame` | Oui | `student` | Soumettre une frame webcam (WebP ou JPEG) — pipeline complet |
| `GET` | `/session/{id}/stats` | Oui | Tous | KPI globaux de la séance |
| `GET` | `/session/{id}/timeline` | Oui | Tous | Courbe temporelle minute par minute |
| `GET` | `/session/{id}/alerts` | Oui | Tous | Liste des alertes de la séance (score < 50% sur 5 min) |
| `GET` | `/me` | Oui | `student` | Synthèse d'engagement personnelle |
| `GET` | `/class` | Oui | `teacher` | Synthèse globale de la classe |

### POST /frame

Soumet une frame webcam pour analyse complète. Accepte `image/webp` et `image/jpeg`. Si le microservice IA est indisponible, un mode résilience est activé : présence comptabilisée, score non calculé, `service_down: true` retourné.

```json
// Réponse 200 OK
{
  "success": true,
  "log_id": "uuid-...",
  "engagement_score": 72.4,
  "engagement_level": 2,
  "engagement_level_label": "High",
  "is_attentive": true,
  "alert_triggered": false,
  "alert_level": null,
  "service_down": false,
  "presence_score": 0.94,
  "gaze_score": 0.81,
  "expression_score": 0.63,
  "emotion_label": "neutral",
  "gaze_direction": "center",
  "gaze": {
    "yaw": 3.2,
    "pitch": -1.8,
    "direction": "center",
    "on_screen": true
  },
  "emotion": {
    "dominant": "neutral",
    "valence": 0.26,
    "probabilities": {}
  },
  "raw_yaw": 3.2,
  "raw_pitch": -1.8,
  "raw_valence": 0.26,
  "temporal_ready": true
}
```

### GET /session/{id}/stats

```json
{
  "global_engagement_score": 68.5,
  "presence_rate": 87.2,
  "gaze_focused_rate": 74.1,
  "positive_expression_rate": 61.3,
  "sample_count": 142,
  "active_alerts_count": 2,
  "status": "Bon",
  "student_scores": [
    {
      "student_id": "uuid-...",
      "name": "Ali Ben Ali",
      "score": 81.2,
      "is_streaming": true,
      "last_seen_seconds": 4
    }
  ]
}
```

### GET /session/{id}/alerts

Retourne les alertes actives et résolues de la séance avec le nom de l'étudiant :

```json
[
  {
    "id": "uuid-...",
    "student_id": "uuid-...",
    "student_name": "Safa Bachagha",
    "engagement_score": 42.3,
    "alert_level": "WARNING",
    "triggered_at": "2026-08-20T09:15:00",
    "resolved_at": null,
    "is_active": true,
    "message": "⚠️ Alerte WARNING : baisse d'attention détectée (EWMA 42.3%)"
  }
]
```

---

## Optimisations Multi-Étudiants & Résilience

### 1. Isolation des Filtres One Euro (Multi-Étudiants)

Chaque étudiant dispose de son propre filtre One Euro dans un dictionnaire global du pipeline :

```python
self._student_smoothers: Dict[str, EngagementSmoother] = {}

def _get_smoother(self, student_id: str) -> EngagementSmoother:
    with self._lock:
        if student_id not in self._student_smoothers:
            self._student_smoothers[student_id] = EngagementSmoother()
        return self._student_smoothers[student_id]
```

### 2. Optimisation SQL (Élimination N+1)

Les agrégations statistiques utilisent des requêtes `GROUP BY` :

```python
avg_per_student = db.query(
    EngagementRecord.student_id,
    sql_func.avg(EngagementRecord.engagement_score).label("avg_score"),
).filter(EngagementRecord.session_id == session_id
).group_by(EngagementRecord.student_id).all()
```

### 3. Distinction Présence Continue IA vs Simple Connexion

Seules les frames avec `presence_score >= 0.5` comptent comme "présence active". Un étudiant connecté mais absent de sa caméra obtient un score 0.

### 4. Calcul Dynamique du Taux de Présence

$$\text{Taux effectif} = \min\!\left(100.0,\; \text{round}\!\left(100 \times \frac{N_{\text{frames présent}} \times 3.0}{\text{Durée totale en secondes}}, 1\right)\right)$$

### 5. Détection des Coupures de Flux

Si un étudiant n'envoie aucune frame pendant plus de **90 secondes** pendant une séance active, une alerte `🔴 Caméra coupée` est visible côté enseignant.

---

## Conformité RGPD

Le consentement RGPD est vérifié à chaque appel `/frame`. Si `consent_given = False`, l'enregistrement est refusé et la réponse retourne `consent_refused: true` sans lever d'erreur HTTP — le flux de la séance n'est pas interrompu pour l'étudiant.

---

## Variables d'environnement

| Variable | Obligatoire | Défaut | Description |
|---|:---:|---|---|
| `ENGAGEMENT_ALPHA` | Non | `0.4` | Poids de la présence dans la formule CDC |
| `ENGAGEMENT_BETA` | Non | `0.3` | Poids du regard dans la formule CDC |
| `ENGAGEMENT_GAMMA` | Non | `0.3` | Poids de l'expression dans la formule CDC |
| `ENGAGEMENT_THRESHOLD` | Non | `50.0` | Seuil de déclenchement des alertes (cahier des charges) |
| `ALERT_WINDOW_MINUTES` | Non | `5` | Durée de la fenêtre glissante en minutes |
| `L2CS_MODEL_PATH` | Non | `./data/models/l2cs_net.pth` | Chemin vers les poids L2CS-Net |
| `MAX_ENGAGEMENT_QUEUE_SIZE` | Non | `100` | Taille maximale de la file asynchrone |
| `MAX_ENGAGEMENT_WORKERS` | Non | `4` | Nombre de workers ThreadPoolExecutor |
| `VISION_SERVICE_URL` | Non | `http://localhost:8001` | URL du microservice AI Engine |
