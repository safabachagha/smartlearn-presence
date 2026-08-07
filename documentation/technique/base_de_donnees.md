# Base de données

Deux systèmes de stockage complémentaires :
- **PostgreSQL 14+** pour les données relationnelles (utilisateurs, séances, présences, alertes, recommandations). PostgreSQL est le SGBD retenu pour l'ensemble du projet (développement et production).
- **ChromaDB** pour le stockage vectoriel du pipeline RAG (voir [`architecture.md`](./architecture.md)).

![Diagramme de classes](./assets/diagramme_classes.png)

## Tables PostgreSQL

### `USERS`
Centralise étudiants et enseignants via l'attribut `role` (authentification et consentement identiques pour les deux profils).

| Champ | Type | Description | Données de test |
|---|---|---|---|
| `id` | uuid | Identifiant unique | 5 |
| `role` | string | `student` ou `teacher` | 5 |
| `full_name` | string | Nom complet | 5 |
| `email` | string | Adresse email | 5 |
| `consent_given` | boolean | Consentement RGPD à la reconnaissance faciale | 5 |
| `created_at` | timestamp | Date de création du compte | 5 |

**Méthodes** : `Inscrire()`, `Connecter()`, `ModifierProfil()`, `DonnerConsentement()`

### `FACE_EMBEDDINGS`
Isolée de `USERS` avec une cardinalité **0..1** : un utilisateur peut exister sans avoir consenti à la reconnaissance faciale. Cette isolation permet d'appliquer un chiffrement et une politique de suppression spécifiques à cette seule table.

| Champ | Type | Description | Données de test |
|---|---|---|---|
| `id` | uuid | Identifiant unique | 1 |
| `user_id` | uuid | Référence vers `USERS` | 1 |
| `embedding_encrypted` | bytea | Embedding facial chiffré (AES-256) | 1 |
| `created_at` | timestamp | Date d'enregistrement | 1 |

**Méthodes** : `GenererEmbedding()`, `ComparerEmbedding()`, `SupprimerEmbedding()`

### `SESSIONS`
Une séance de cours, enseignée par un `teacher_id`.

| Champ | Type | Description | Données de test |
|---|---|---|---|
| `id` | uuid | Identifiant unique | 2 |
| `teacher_id` | uuid | Référence vers `USERS` (role=teacher) | 2 |
| `title` | string | Titre de la séance | 2 |
| `started_at` | timestamp | Début de séance | 2 |
| `ended_at` | timestamp | Fin de séance | 2 |
| `status` | string | Statut (en cours / terminée) | 2 |

**Méthodes** : `DemarrerSeance()`, `TerminerSeance()`, `ConsulterStatut()`

### `ATTENDANCES`
Une détection de présence pour un étudiant sur une séance donnée (0..* par séance et par étudiant).

| Champ | Type | Description | Données de test |
|---|---|---|---|
| `id` | uuid | Identifiant unique | 2 |
| `session_id` | uuid | Référence vers `SESSIONS` | 2 |
| `student_id` | uuid | Référence vers `USERS` | 2 |
| `detected_at` | timestamp | Horodatage de détection | 2 |
| `presence_rate` | float | Taux de présence | 2 |
| `recognition_score` | float | Score de similarité (reconnaissance faciale) | 2 |

**Méthodes** : `EnregistrerPresence()`, `ConsulterTauxPresence()`

### `ENGAGEMENT_RECORDS`
Suivi temporel du score d'engagement d'un étudiant pendant une séance.

| Champ | Type | Description |
|---|---|---|
| `id` | uuid | Identifiant unique |
| `session_id` | uuid | Référence vers `SESSIONS` |
| `student_id` | uuid | Référence vers `USERS` |
| `recorded_at` | timestamp | Horodatage de mesure |
| `presence_score` | float | Sous-score de présence du visage (YOLOv8n-face) |
| `gaze_score` | float | Sous-score de direction du regard (L2CS-Net) |
| `expression_score` | float | Sous-score d'expression faciale (HSEmotion) |
| `engagement_score` | float | Score global pondéré (Formule CDC) |
| `emotion_label` | string | Libellé de l'émotion détectée |
| `gaze_direction` | string | Quadrant du regard (center, left, right, up, down) |
| `raw_yaw` | float | Angle yaw en degrés |
| `raw_pitch` | float | Angle pitch en degrés |
| `raw_valence` | float | Score de valence émotionnelle |

**Méthodes** : `EnregistrerScore()`, `CalculerEngagement()`

### `ENGAGEMENT_ALERTS`
Alerte de décrochage individualisée par étudiant, déclenchée via l'analyse EWMA (half_life 30s) et pente de régression sur 5 minutes.

| Champ | Type | Description |
|---|---|---|
| `id` | uuid | Identifiant unique |
| `session_id` | uuid | Référence vers `SESSIONS` |
| `student_id` | uuid | Référence vers `USERS` (étudiant concerné) |
| `triggered_at` | timestamp | Horodatage de déclenchement |
| `engagement_score` | float | Score ayant déclenché l'alerte |
| `alert_level` | string | Niveau d'alerte (`WARNING` ou `CRITICAL`) |
| `resolved_at` | timestamp | Horodatage de résolution (nullable) |

**Méthodes** : `DeclencherAlerte()`, `ResoudreAlerte()`

### `RECOMMENDATIONS`
Recommandation pédagogique générée par le pipeline RAG en fin de séance, avec traçabilité des sources utilisées.

| Champ | Type | Description | Données de test |
|---|---|---|---|
| `id` | uuid | Identifiant unique | - |
| `session_id` | uuid | Référence vers `SESSIONS` | - |
| `generated_at` | timestamp | Horodatage de génération | - |
| `content` | text | Contenu de la recommandation | - |
| `source_chunks` | jsonb | Passages de la base de connaissances utilisés comme contexte | - |

**Méthodes** : `GenererRecommandation()`, `ConsulterRecommandations()`

### `CONFIGS`
Paramètres métier globaux de l'application (seuils, poids) stockés dynamiquement.

| Champ | Type | Description | Données de test |
|---|---|---|---|
| `id` | uuid | Identifiant unique | 0 |
| `key` | string | Clé de configuration unique (ex: 'rag_top_k') | 0 |
| `value` | string | Valeur associée | 0 |
| `description` | string | Description du paramètre | 0 |

**Méthodes** : `GetConfig()`, `UpdateConfig()`

## Relations principales

| Relation | Cardinalité |
|---|---|
| `USERS` possède `FACE_EMBEDDINGS` | 1 → 0..1 |
| `USERS` (teacher) enseigne `SESSIONS` | 1 → 0..* |
| `USERS` (student) est détecté dans `ATTENDANCES` | 1 → 0..* |
| `SESSIONS` concerne `ATTENDANCES` | 1 → 0..* |
| `SESSIONS` déclenche `ENGAGEMENT_ALERTS` | 1 → 0..* |
| `SESSIONS` produit `RECOMMENDATIONS` | 1 → 0..* |
| `USERS`/`SESSIONS` génère `ENGAGEMENT_RECORDS` | 1 → 0..* |

### Schéma Entité-Association (Simplifié)

```mermaid
erDiagram
    USERS ||--o| FACE_EMBEDDINGS : "a un"
    USERS ||--o{ SESSIONS : "enseigne"
    USERS ||--o{ ATTENDANCES : "est présent"
    USERS ||--o{ ENGAGEMENT_RECORDS : "mesuré par"
    
    SESSIONS ||--o{ ATTENDANCES : "contient"
    SESSIONS ||--o{ ENGAGEMENT_RECORDS : "agrège"
    SESSIONS ||--o{ ENGAGEMENT_ALERTS : "déclenche"
    SESSIONS ||--o{ RECOMMENDATIONS : "génère"
    
    CONFIGS
```

> Niveau de modélisation logique : toutes les relations sont des associations simples, privilégiant la cardinalité et le sens de dépendance plutôt que des contraintes d'intégrité détaillées.

---
🚧 **TODO** — à compléter au fur et à mesure du développement :
- [ ] Script de migration (Alembic ou équivalent)
- [ ] Contraintes d'intégrité exactes (clés étrangères, index) une fois le schéma implémenté
- [ ] Collection(s) ChromaDB : nom, dimension des vecteurs, métadonnées associées
