# Module 4 — Analyse d'Engagement Étudiant & Alertes

## 📌 Vue d'ensemble Architecture

Le module d'analyse d'engagement mesure l'attention des étudiants pendant les séances actives en étendant le **microservice Vision (FastAPI port 8001)** et le **backend principal (port 8000)**.

```
Frame webcam (JPEG / PNG)
       │
       ▼
[POST /analyze-engagement]  ← Microservice Vision (port 8001)
       │
       ├── 1. Détection faciale (YOLOv8n-face)
       │      Sortie : confidence_score → presence_score [0.0, 1.0]
       │
       ├── 2. Landmarks & Crop (MediaPipe FaceMesh / Bounding Box)
       │      Recadrage 112×112 centré avec padding 20%
       │
       ├── 3. Regard / Gaze (L2CS-Net ResNet-50)
       │      Sortie native : yaw, pitch (degrés)
       │      Gaussienne 2D (σ=20°) : gaze_score = exp( -(yaw² + pitch²) / (2*σ²) )
       │      Quadrants : center, left, right, up, down
       │
       ├── 4. Émotions / Valence (HSEmotion ONNX)
       │      VAD ou 8-classes (modèle circumplex de Russell 1980)
       │      Normalisation min-max : expression_score = (valence + 1) / 2
       │
       ├── 5. Lissage temporel (One Euro Filter - Casiez et al. 2012)
       │      3 filtres indépendants (presence, gaze, expression)
       │
       └── 6. Score Global (Formule CDC Section 4.3)
              Engagement = (0.4 * presence + 0.3 * gaze + 0.3 * expression) * 100
```

---

## 🔬 Formules & Justifications Scientifiques

1. **Gaze Score (Gaussienne 2D)** :
   $$gaze\_score = \exp\left(-\frac{yaw^2 + pitch^2}{2\sigma^2}\right)$$
   *Justification :* Modélise la fovea humaine ($\sigma=20^\circ$, Strasburger et al. 2011).

2. **Expression Score (Normalisation Affine / Min-Max)** :
   $$expression\_score = \frac{valence + 1.0}{2.0}$$
   *Justification :* Normalisation standard de $[-1, +1]$ vers $[0, 1]$. Fallback 8-classes basé sur le cercle des émotions de Russell (1980).

3. **Smoothing (One Euro Filter)** :
   *Justification :* Filtre basse-bas adaptatif à la vitesse du signal (Casiez et al. CHI 2012) pour éliminer le jitter sans retard de phase.

4. **Alertes Temporelles (EWMA + Régression)** :
   Décroissance exponentielle ($\text{half\_life} = 30\text{s}$) et régression linéaire sur 5 minutes. Si $\text{EWMA} < 60\%$ et $\text{slope} < -0.3$, l'alerte passe en `CRITICAL`.

---

## 💾 Persistance PostgreSQL

- **`ENGAGEMENT_RECORDS`** : `id`, `session_id`, `student_id`, `recorded_at`, `presence_score`, `gaze_score`, `expression_score`, `engagement_score`, `emotion_label`, `gaze_direction`, `raw_yaw`, `raw_pitch`, `raw_valence`.
- **`ENGAGEMENT_ALERTS`** : `id`, `session_id`, `student_id`, `triggered_at`, `engagement_score`, `alert_level` (`WARNING` ou `CRITICAL`), `resolved_at`.

---

## 🌐 Endpoints API

### Microservice Vision (Port 8001)
- `POST /analyze-engagement` : Analyse d'engagement complète d'une frame webcam.

### Backend Principal (Port 8000)
- `POST /api/v1/engagement/frame` : Réception de frame webcam, vérification du consentement RGPD, persistance et déclenchement des alertes.
- `GET /api/v1/engagement/session/{id}/stats` : Statut global et métriques de la séance.
- `GET /api/v1/engagement/session/{id}/timeline` : Courbe temporelle minute par minute.
- `GET /api/v1/engagement/session/{id}/alerts` : Liste des alertes de baisse d'attention.
- `GET /api/v1/engagement/me` : Synthèse individuelle étudiant.
- `GET /api/v1/engagement/class` : Synthèse globale classe (enseignant).
