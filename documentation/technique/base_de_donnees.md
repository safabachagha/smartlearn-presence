# Base de données

Deux systèmes de stockage complémentaires :

- **PostgreSQL 14+** pour toutes les données relationnelles (utilisateurs, séances, présences, alertes, recommandations, quiz).
- **ChromaDB** pour le stockage vectoriel du pipeline RAG — deux collections : `session_contents` (chunks des supports de cours) et `knowledge_base` (50 stratégies pédagogiques).

---

## Tables PostgreSQL

### `users`

Centralise étudiants, enseignants et administrateurs via l'attribut `role`.

| Colonne | Type | Nullable | Description |
|---|---|:---:|---|
| `id` | UUID | Non | Clé primaire — `gen_random_uuid()` |
| `email` | VARCHAR(255) | Non | Adresse email unique, indexée |
| `hashed_password` | VARCHAR(255) | Non | Mot de passe haché avec bcrypt |
| `full_name` | VARCHAR(255) | Non | Nom complet |
| `role` | VARCHAR(20) | Non | `admin`, `teacher` ou `student` |
| `is_active` | BOOLEAN | Non | Compte actif — `true` par défaut |
| `consent_given` | BOOLEAN | Non | Consentement RGPD à la reconnaissance faciale — `false` par défaut |
| `consent_granted_at` | TIMESTAMP | Oui | Horodatage d'acceptation du consentement |
| `consent_revoked_at` | TIMESTAMP | Oui | Horodatage de révocation du consentement |
| `reset_token` | VARCHAR(255) | Oui | Jeton temporaire de réinitialisation du mot de passe |
| `photo_url` | VARCHAR(255) | Oui | Chemin vers la photo de profil `/data/avatars/{id}.jpg` |
| `class_id` | UUID (FK → classes) | Oui | Classe d'appartenance — étudiants uniquement, `SET NULL` à la suppression |
| `created_at` | TIMESTAMP | Non | Date de création — `now()` |

---

### `face_embeddings`

Isolée de `users` avec une cardinalité 1 → 0..1. Un utilisateur peut exister sans avoir enregistré son visage. Cette isolation permet d'appliquer un chiffrement et une politique de suppression spécifiques.

| Colonne | Type | Nullable | Description |
|---|---|:---:|---|
| `id` | UUID | Non | Clé primaire |
| `user_id` | UUID (FK → users) | Non | Référence unique vers l'étudiant — `CASCADE`, `UNIQUE` |
| `embedding_encrypted` | BYTEA | Oui | Embedding AES-256-GCM — format `[12B nonce] + [ciphertext]` |
| `created_at` | TIMESTAMP | Non | Date d'enrôlement |

---

### `classes`

Classe d'étudiants rattachée à un enseignant responsable.

| Colonne | Type | Nullable | Description |
|---|---|:---:|---|
| `id` | UUID | Non | Clé primaire |
| `name` | VARCHAR(255) | Non | Nom de la classe (ex: `4IA2`, `GL3-B`) |
| `level` | VARCHAR(100) | Oui | Niveau académique (ex: `4ème année`) |
| `teacher_id` | UUID (FK → users) | Oui | Enseignant responsable — `SET NULL` à la suppression |
| `created_at` | TIMESTAMP | Non | Date de création |

---

### `courses`

Cours rattaché à une classe et à un enseignant.

| Colonne | Type | Nullable | Description |
|---|---|:---:|---|
| `id` | UUID | Non | Clé primaire |
| `class_id` | UUID (FK → classes) | Oui | Classe associée — `SET NULL` à la suppression |
| `teacher_id` | UUID (FK → users) | Oui | Enseignant responsable |
| `title` | VARCHAR(255) | Non | Titre du cours |
| `description` | TEXT | Oui | Description optionnelle |
| `created_at` | TIMESTAMP | Non | Date de création |

---

### `sessions`

Une séance de cours créée et gérée par un enseignant dans le cadre d'un cours.

| Colonne | Type | Nullable | Description |
|---|---|:---:|---|
| `id` | UUID | Non | Clé primaire |
| `teacher_id` | UUID (FK → users) | Non | Enseignant responsable |
| `course_id` | UUID (FK → courses) | Oui | Cours auquel appartient la séance — `SET NULL` |
| `title` | VARCHAR(255) | Non | Titre de la séance |
| `status` | VARCHAR(20) | Non | `pending`, `active` ou `ended` |
| `started_at` | TIMESTAMP | Oui | Horodatage de démarrage |
| `ended_at` | TIMESTAMP | Oui | Horodatage de fin |
| `created_at` | TIMESTAMP | Non | Date de création |
| `chroma_session_tag` | VARCHAR(255) | Oui | Identifiant ChromaDB pour filtrer les chunks — `UNIQUE` |
| `pdf_filename` | VARCHAR(255) | Oui | Nom du fichier support de cours uploadé |
| `pdf_stored_path` | VARCHAR(500) | Oui | Chemin de stockage du fichier |
| `pdf_uploaded_at` | TIMESTAMP | Oui | Date d'upload |
| `pdf_chunks_count` | INTEGER | Non | Nombre de chunks indexés dans ChromaDB — défaut `0` |
| `pdf_published` | BOOLEAN | Non | Support de cours visible par les étudiants — défaut `false` |
| `summary_published` | BOOLEAN | Non | Résumé visible par les étudiants — défaut `false` |
| `quiz_published` | BOOLEAN | Non | Quiz visible par les étudiants — défaut `false` |
| `anonymization_enabled` | BOOLEAN | Non | Anonymisation des visages activée — défaut `false` |

---

### `attendances`

Une validation de présence par reconnaissance faciale pour un étudiant sur une séance.

| Colonne | Type | Nullable | Description |
|---|---|:---:|---|
| `id` | UUID | Non | Clé primaire |
| `session_id` | UUID (FK → sessions) | Non | Séance concernée — `CASCADE` |
| `student_id` | UUID (FK → users) | Non | Étudiant concerné — `CASCADE` |
| `detected_at` | TIMESTAMP | Non | Horodatage de validation |
| `presence_rate` | FLOAT | Oui | Taux de présence — `1.0` par défaut |
| `recognition_score` | FLOAT | Oui | Score de similarité cosinus — `null` en mode dégradé |
| `snapshot_url` | VARCHAR(500) | Oui | Chemin vers la photo de présence `/data/faces/{id}.jpg` |

---

### `engagement_records`

Un enregistrement par frame analysée — environ toutes les 5 secondes par étudiant.

| Colonne | Type | Nullable | Description |
|---|---|:---:|---|
| `id` | UUID | Non | Clé primaire |
| `session_id` | UUID (FK → sessions) | Non | Séance concernée — `CASCADE`, indexé |
| `student_id` | UUID (FK → users) | Non | Étudiant concerné — `CASCADE`, indexé |
| `recorded_at` | TIMESTAMP | Non | Horodatage de l'analyse — indexé |
| `presence_score` | FLOAT | Non | Score de présence [0.0, 1.0] — confidence YOLO |
| `gaze_score` | FLOAT | Oui | Score de regard gaussien L2CS [0.0, 1.0] |
| `expression_score` | FLOAT | Oui | Score de valence normalisée HSEmotion [0.0, 1.0] |
| `engagement_score` | FLOAT | Non | Score global CDC [0.0, 100.0] |
| `emotion_label` | VARCHAR(20) | Oui | Classe d'émotion dominante (ex: `neutral`, `happiness`) |
| `gaze_direction` | VARCHAR(10) | Oui | Quadrant du regard : `center`, `left`, `right`, `up`, `down` |
| `raw_yaw` | FLOAT | Oui | Angle yaw brut L2CS en degrés |
| `raw_pitch` | FLOAT | Oui | Angle pitch brut L2CS en degrés |
| `raw_valence` | FLOAT | Oui | Valence brute HSEmotion ∈ [−1, +1] |

---

### `engagement_alerts`

Alerte d'attention déclenchée via EWMA (demi-vie 30s) + régression linéaire sur 5 minutes.

| Colonne | Type | Nullable | Description |
|---|---|:---:|---|
| `id` | UUID | Non | Clé primaire |
| `session_id` | UUID (FK → sessions) | Non | Séance concernée — `CASCADE`, indexé |
| `student_id` | UUID (FK → users) | Oui | Étudiant concerné — `CASCADE`, indexé |
| `triggered_at` | TIMESTAMP | Non | Horodatage de déclenchement |
| `resolved_at` | TIMESTAMP | Oui | Horodatage de résolution — `null` si alerte active |
| `engagement_score` | FLOAT | Non | Score EWMA moyen au déclenchement |
| `alert_level` | VARCHAR(20) | Oui | `WARNING` ou `CRITICAL` (pente < −0.3) |

---

### `recommendations`

Artefacts pédagogiques générés par le pipeline RAG en fin de séance ou à la demande.

| Colonne | Type | Nullable | Description |
|---|---|:---:|---|
| `id` | UUID | Non | Clé primaire |
| `session_id` | UUID (FK → sessions) | Non | Séance concernée — `CASCADE`, indexé |
| `type` | VARCHAR(50) | Non | `summary`, `quiz` ou `recommendation` — indexé |
| `content` | TEXT | Non | Texte Markdown ou JSON sérialisé |
| `source_chunks` | JSONB | Oui | Références des entrées KB utilisées pour les recommandations |
| `generated_at` | TIMESTAMP | Non | Horodatage de génération |

---

### `quiz_submissions`

Soumissions des étudiants aux quiz générés par le RAG.

| Colonne | Type | Nullable | Description |
|---|---|:---:|---|
| `id` | UUID | Non | Clé primaire |
| `session_id` | UUID (FK → sessions) | Non | Séance concernée |
| `student_id` | UUID (FK → users) | Non | Étudiant ayant soumis |
| `answers` | JSONB | Non | Réponses soumises `{"0": 2, "1": 0, ...}` |
| `score` | INTEGER | Non | Nombre de bonnes réponses |
| `total` | INTEGER | Non | Nombre total de questions |
| `score_pct` | FLOAT | Non | Pourcentage de réussite |
| `submitted_at` | TIMESTAMP | Non | Horodatage de soumission |

---

### `configs`

Paramètres métier globaux de l'application (seuils, poids d'engagement).

| Colonne | Type | Description |
|---|---|---|
| `id` | UUID | Clé primaire |
| `key` | VARCHAR | Clé unique (ex: `FACE_MATCH_THRESHOLD`) |
| `value` | VARCHAR | Valeur associée |
| `description` | TEXT | Description du paramètre |

---

## Relations principales

| Relation | Cardinalité |
|---|---|
| `users` possède `face_embeddings` | 1 → 0..1 |
| `users` (teacher) est responsable de `classes` | 1 → 0..N |
| `users` (teacher) enseigne `courses` | 1 → 0..N |
| `classes` contient `courses` | 1 → 0..N |
| `courses` contient `sessions` | 1 → 0..N |
| `users` (teacher) crée `sessions` | 1 → 0..N |
| `sessions` enregistre `attendances` | 1 → 0..N |
| `sessions` agrège `engagement_records` | 1 → 0..N |
| `sessions` déclenche `engagement_alerts` | 1 → 0..N |
| `sessions` génère `recommendations` | 1 → 0..N |
| `sessions` reçoit `quiz_submissions` | 1 → 0..N |

---

## Collections ChromaDB

| Collection | Contenu | Filtre de recherche | Dimension embedding |
|---|---|---|---|
| `session_contents` | Chunks des supports de cours (PDF/PPTX/DOCX) | `where={"session_id": "uuid-..."}` | 384 (all-MiniLM-L6-v2) |
| `knowledge_base` | 50 stratégies pédagogiques validées | Sans filtre (base partagée) | 384 (all-MiniLM-L6-v2) |

Chemin de persistance : `./data/chroma_db` (configurable via `CHROMA_DB_DIR`).


---

## 7. Table `notifications` (Module Notifications)

Enregistre les notifications adressées aux utilisateurs (alertes, convocations, réclamations, informations générales).

```sql
CREATE TABLE notifications (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    message TEXT NOT NULL,
    type VARCHAR(50) NOT NULL DEFAULT 'info', -- 'info', 'warning', 'success', 'alert', 'claim'
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE INDEX ix_notifications_user_id ON notifications(user_id);
CREATE INDEX ix_notifications_is_read ON notifications(is_read);
```

---

## 8. Table `claims` (Module Réclamations)

Gère les réclamations bidirectionnelles et l'arbitrage administratif (problèmes de caméra, contestation de présence, questions pédagogiques).

```sql
CREATE TABLE claims (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    sender_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    recipient_id UUID REFERENCES users(id) ON DELETE SET NULL,
    recipient_role VARCHAR(50) NOT NULL, -- 'teacher', 'student', 'admin'
    claim_type VARCHAR(100) NOT NULL,    -- 'camera_issue', 'attendance_dispute', 'pedagogical', 'technical', 'other'
    title VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'pending', -- 'pending', 'resolved', 'rejected'
    resolution_note TEXT,
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE INDEX ix_claims_sender_id ON claims(sender_id);
CREATE INDEX ix_claims_recipient_id ON claims(recipient_id);
CREATE INDEX ix_claims_status ON claims(status);
```

---

## 9. Colonnes récentes ajoutées aux tables existantes

- **`users.reset_token_expires_at`** : Horodatage d'expiration du token de réinitialisation de mot de passe (durée de validité : 30 minutes).
- **`attendances.snapshot_url`** : URL du cliché instantané capturé lors de la validation de présence par scan facial.
- **`sessions.summary_published`** (BOOLEAN) : Indique si le résumé de cours a été publié par l'enseignant pour les étudiants.
- **`sessions.quiz_published`** (BOOLEAN) : Indique si le Quiz QCM a été publié par l'enseignant.
- **`sessions.pdf_published`** (BOOLEAN) : Indique si le support de cours (PDF/PPTX) est accessible en téléchargement direct pour les étudiants.
- **`sessions.pdf_filename`** (VARCHAR) : Nom d'origine du fichier de support de cours indexé.
