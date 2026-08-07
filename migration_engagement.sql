-- ================================================================================
-- SCRIPT DE MIGRATION SQL — MODULE ENGAGEMENT (VERSION COMPLÈTE)
-- SmartLearn-Presence RAG
-- EXÉCUTER : psql -U postgres -d smartlearn -f migration_engagement.sql
-- ================================================================================

-- 1. Colonnes de métriques détaillées (emotion, gaze, raw angles)
ALTER TABLE engagement_records
ADD COLUMN IF NOT EXISTS emotion_label   VARCHAR(20)  DEFAULT 'unknown',
ADD COLUMN IF NOT EXISTS gaze_direction  VARCHAR(10)  DEFAULT 'unknown',
ADD COLUMN IF NOT EXISTS raw_yaw         FLOAT        DEFAULT 0.0,
ADD COLUMN IF NOT EXISTS raw_pitch       FLOAT        DEFAULT 0.0,
ADD COLUMN IF NOT EXISTS raw_valence     FLOAT        DEFAULT 0.0;

-- 2. Colonnes additionnelles v2 (head pose, gaze angles, emotion dimensions, engagement level)
ALTER TABLE engagement_records
ADD COLUMN IF NOT EXISTS head_yaw           FLOAT        DEFAULT NULL,
ADD COLUMN IF NOT EXISTS head_pitch         FLOAT        DEFAULT NULL,
ADD COLUMN IF NOT EXISTS head_roll          FLOAT        DEFAULT NULL,
ADD COLUMN IF NOT EXISTS gaze_yaw           FLOAT        DEFAULT NULL,
ADD COLUMN IF NOT EXISTS gaze_pitch         FLOAT        DEFAULT NULL,
ADD COLUMN IF NOT EXISTS emotion_dominant   VARCHAR(30)  DEFAULT NULL,
ADD COLUMN IF NOT EXISTS emotion_valence    FLOAT        DEFAULT NULL,
ADD COLUMN IF NOT EXISTS emotion_arousal    FLOAT        DEFAULT NULL,
ADD COLUMN IF NOT EXISTS engagement_level   INTEGER      DEFAULT NULL,
ADD COLUMN IF NOT EXISTS temporal_ready     BOOLEAN      DEFAULT FALSE;

-- 3. Colonnes alertes individualisées v2
ALTER TABLE engagement_alerts
ADD COLUMN IF NOT EXISTS student_id       UUID         REFERENCES users(id) ON DELETE CASCADE,
ADD COLUMN IF NOT EXISTS alert_level      VARCHAR(20)  DEFAULT 'WARNING',
ADD COLUMN IF NOT EXISTS engagement_level INTEGER      DEFAULT NULL;

-- 4. Index de performance
CREATE INDEX IF NOT EXISTS idx_engagement_records_student_session
ON engagement_records(session_id, student_id, recorded_at DESC);

CREATE INDEX IF NOT EXISTS idx_engagement_alerts_active
ON engagement_alerts(session_id, student_id)
WHERE resolved_at IS NULL;

-- 5. Vérification
SELECT column_name, data_type FROM information_schema.columns
WHERE table_name = 'engagement_records' ORDER BY ordinal_position;
