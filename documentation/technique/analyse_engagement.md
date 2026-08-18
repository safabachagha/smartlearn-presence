# Module 3 — Analyse d'Engagement Étudiant

## Vue d'ensemble

Ce module mesure en temps réel l'attention des étudiants pendant les séances actives. Pour chaque frame webcam reçue, il calcule trois indicateurs indépendants — présence, regard et expression — qu'il combine en un score d'engagement global sur 100. Quand ce score chute sous le seuil critique pendant 5 minutes consécutives, une alerte est déclenchée et affichée à l'enseignant.

Le pipeline IA s'exécute dans le microservice AI Engine (port 8001). Le backend principal (port 8000) reçoit les métriques, les persiste et gère la logique d'alerte.

---

## Architecture générale

```
Étudiant (navigateur webcam — 1 frame toutes les 5 secondes)
        │
        ▼
Backend principal — port 8000
POST /api/v1/engagement/frame
        │  HTTP multipart (image JPEG/PNG)
        ▼
AI Engine — port 8001
POST /analyze-engagement
        │
        ├── 1. YOLOv8n-face        →  présence (confidence CNN)
        ├── 2. Recadrage 112×112   →  crop visage + padding 20%
        ├── 3. L2CS-Net            →  yaw, pitch en degrés
        ├── 4. HSEmotion ONNX      →  émotion + valence
        └── 5. One Euro Filter     →  lissage temporel adaptatif
                │
                └── Formule CDC   →  score global [0.0, 100.0]
        │  Retour : métriques JSON
        ▼
Backend principal
        ├── Persistance PostgreSQL  →  table engagement_records
        └── Logique d'alerte        →  EWMA + régression linéaire
                                       →  table engagement_alerts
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
│   └── crud.py                   # Enregistrement + calcul EWMA + alertes
└── models/
    └── engagement.py             # Tables engagement_records et engagement_alerts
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

Le filtre doit être réinitialisé entre deux étudiants ou deux sessions pour éviter de lisser entre personnes différentes.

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

Une alerte est créée quand le score EWMA d'un étudiant chute sous 60 % pendant 5 minutes.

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

## Logique d'alerte (EWMA + Régression)

La logique d'alerte s'exécute dans `backend/engagement/crud.py` après chaque enregistrement. Elle analyse une fenêtre glissante de 5 minutes par étudiant.

**Étape 1 — EWMA (Moyenne Mobile Pondérée Exponentiellement)**

Les scores récents reçoivent un poids plus élevé via une décroissance exponentielle (demi-vie = 30 secondes) :

$$w_i = \exp\!\left(\frac{t_i \cdot \ln 2}{half\_life}\right) \quad ewma = \frac{\sum w_i \cdot score_i}{\sum w_i}$$

**Étape 2 — Régression linéaire**

Une régression linéaire sur la fenêtre de 5 minutes produit une pente qui indique si l'attention est stable, en hausse ou en chute libre.

**Décision d'alerte :**

| Condition | Niveau |
|---|---|
| EWMA < 60 % ET pente ≥ −0.3 | `WARNING` |
| EWMA < 60 % ET pente < −0.3 | `CRITICAL` (chute rapide) |
| EWMA ≥ 60 % | Résolution de l'alerte active |

Une alerte existante est mise à niveau en `CRITICAL` si la situation se dégrade. Elle est automatiquement résolue dès que l'étudiant retrouve un score supérieur au seuil.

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
| `POST` | `/frame` | Oui | `student` | Soumettre une frame webcam — pipeline complet |
| `POST` | `/record` | Oui | `student` | Enregistrement direct sans traitement IA (tests) |
| `GET` | `/session/{id}/stats` | Oui | Tous | KPI globaux de la séance |
| `GET` | `/session/{id}/timeline` | Oui | Tous | Courbe temporelle minute par minute |
| `GET` | `/session/{id}/alerts` | Oui | Tous | Liste des alertes de la séance |
| `GET` | `/me` | Oui | `student` | Synthèse d'engagement personnelle |
| `GET` | `/class` | Oui | `teacher` | Synthèse globale de la classe |

### POST /frame

Soumet une frame webcam pour analyse complète. Avant d'appeler le microservice IA, l'endpoint vérifie que la séance est active. Si le microservice est indisponible, un fallback à zéro est utilisé pour ne pas bloquer l'enregistrement.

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
  "presence_score": 0.94,
  "gaze_score": 0.81,
  "expression_score": 0.63,
  "emotion_label": "neutral",
  "gaze_direction": "center",
  "raw_yaw": 3.2,
  "raw_pitch": -1.8,
  "raw_valence": 0.26
}
```

### GET /session/{id}/stats

Retourne les indicateurs clés de la séance :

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
    { "student_id": "uuid-...", "name": "Ali Ben Ali", "score": 81.2 }
  ]
}
```

### GET /session/{id}/timeline

Retourne un point par minute depuis le début de la séance. Chaque point indique si une alerte a été déclenchée et si le score est en zone critique.

### GET /me

Retourne la synthèse individuelle de l'étudiant connecté : score moyen, tendance par rapport à la dernière séance, rang dans la classe, et historique des 6 dernières séances.

### GET /class

Retourne le classement des 5 étudiants les plus engagés, le score moyen de la classe, le taux de forte attention et l'évolution par séance.

---

## Conformité RGPD

Le consentement RGPD est vérifié à chaque appel. Si `consent_given = False`, l'enregistrement est refusé et la réponse retourne `consent_refused: true` sans lever d'erreur — le flux de la séance n'est pas interrompu.

---

## Variables d'environnement

| Variable | Obligatoire | Description |
|---|:---:|---|
| `ENGAGEMENT_ALPHA` | Non | Poids de la présence dans la formule (défaut : `0.4`) |
| `ENGAGEMENT_BETA` | Non | Poids du regard dans la formule (défaut : `0.3`) |
| `ENGAGEMENT_GAMMA` | Non | Poids de l'expression dans la formule (défaut : `0.3`) |
| `ENGAGEMENT_THRESHOLD` | Non | Seuil de déclenchement des alertes (défaut : `60.0`) |
| `L2CS_MODEL_PATH` | Non | Chemin vers les poids L2CS-Net (défaut : `./data/models/l2cs_net.pth`) |
| `MAX_ENGAGEMENT_QUEUE_SIZE` | Non | Taille maximale de la file asynchrone (défaut : `100`) |
| `MAX_ENGAGEMENT_WORKERS` | Non | Nombre de workers ThreadPoolExecutor (défaut : `4`) |
| `VISION_SERVICE_URL` | Non | URL du microservice AI Engine (défaut : `http://localhost:8001`) |


---

### 7. Optimisations Multi-Étudiants & Résilience

1. **Isolation des Filtres One Euro (Multi-Étudiants) :**
   - Correction du bug critique de smoother partagé : chaque étudiant dispose désormais de son propre filtre indépendant dans un dictionnaire `self._student_smoothers: Dict[str, EngagementSmoother]`.
   - L'accès concurrentiel multi-threads est sécurisé par `threading.Lock()`.
   - `student_id` est propagé de bout en bout du frontend jusqu'au moteur d'inférence.
   - Les filtres sont automatiquement réinitialisés à la clôture de la séance (`PATCH /sessions/{id}/end`).
2. **Optimisation des Requêtes SQL (Élimination des requêtes N+1) :**
   - Les agrégations statistiques et classements utilisent des requêtes SQL groupées (`GROUP BY student_id` et `User.id.in_(student_ids)`), divisant par 10 la charge sur la base de données.
3. **Distinction Formelle : Présence Continue IA vs Simple Connexion :**
   - Le modèle de vision IA évalue `presence_score` sur chaque frame. Seules les frames où le visage est activement détecté (`presence_score >= 0.5`) sont comptabilisées.
   - Si l'étudiant quitte sa chaise ou cache sa caméra, le score passe à `0.0`.
4. **Calcul Dynamique du Taux de Présence Réel :**
   - Calcul sans durée fixe prédéfinie : délimité entre `started_at` et `ended_at` réels de l'enseignant.
   - $\text{Taux de présence effectif} = \min(100.0, \text{round}(100 \times \frac{N_{\text{frames présent}} \times 3.0}{\text{Durée totale en secondes}}, 1))$.
5. **Détection des Coupures de Flux en Temps Réel :**
   - Si un étudiant n'envoie aucune frame pendant plus de 90 secondes pendant une séance active, une alerte critique est levée côté enseignant (`🔴 Caméra coupée`).
