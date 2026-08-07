"""
Modèle SQLAlchemy : ENGAGEMENT_RECORDS & ENGAGEMENT_ALERTS
Architecture Hybride IA + Mathématiques Standards (L2CS-Net + HSEmotion + OneEuroFilter)
"""

import uuid
from datetime import datetime
from sqlalchemy import Column, Float, DateTime, ForeignKey, Integer, Boolean, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from backend.config.database import Base


class EngagementRecord(Base):
    """
    Table ENGAGEMENT_RECORDS — Un enregistrement par frame analysée.
    """
    __tablename__ = "engagement_records"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(
        UUID(as_uuid=True),
        ForeignKey("sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    student_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    recorded_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    # ── Scores d'engagement ────────────────────────────────────────────────────
    presence_score   = Column(Float, nullable=False, default=0.0)
    gaze_score       = Column(Float, nullable=True,  default=None)
    expression_score = Column(Float, nullable=True,  default=None)
    engagement_score = Column(Float, nullable=False, default=0.0)

    # ── Métriques détaillées ──────────────────────────────────────────────────
    emotion_label  = Column(String(20), nullable=True, default="unknown")
    gaze_direction = Column(String(10), nullable=True, default="unknown")
    raw_yaw        = Column(Float, nullable=True, default=0.0)
    raw_pitch      = Column(Float, nullable=True, default=0.0)
    raw_valence    = Column(Float, nullable=True, default=0.0)

    # ── Métriques additionnelles (rétrocompatibilité) ─────────────────────────
    head_yaw   = Column(Float, nullable=True)
    head_pitch = Column(Float, nullable=True)
    head_roll  = Column(Float, nullable=True)
    gaze_yaw   = Column(Float, nullable=True)
    gaze_pitch = Column(Float, nullable=True)
    emotion_dominant = Column(String, nullable=True)
    emotion_valence  = Column(Float,  nullable=True)
    emotion_arousal  = Column(Float,  nullable=True)
    engagement_level = Column(Integer, nullable=True)
    temporal_ready   = Column(Boolean, nullable=True, default=False)

    # Relations ORM
    session = relationship("Session", backref="engagement_records")
    student = relationship("User",    backref="engagement_records")


class EngagementAlert(Base):
    """
    Table ENGAGEMENT_ALERTS — Alertes d'attention individualisées par étudiant et niveau.
    """
    __tablename__ = "engagement_alerts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(
        UUID(as_uuid=True),
        ForeignKey("sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    student_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=True,
        index=True
    )

    triggered_at     = Column(DateTime, default=datetime.utcnow, nullable=False)
    resolved_at      = Column(DateTime, nullable=True)

    engagement_score = Column(Float,   nullable=False)   # Score moyen au déclenchement
    engagement_level = Column(Integer, nullable=True)    # Niveau moyen (0-3)
    alert_level      = Column(String(20), nullable=True, default="WARNING") # WARNING ou CRITICAL

    # Relations ORM
    session = relationship("Session", backref="engagement_alerts")
    student = relationship("User",    backref="engagement_alerts", foreign_keys=[student_id])
