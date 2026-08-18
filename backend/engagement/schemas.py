"""
Schémas Pydantic — Module d'Analyse d'Engagement.
"""

from pydantic import BaseModel, Field
from typing import Any, Dict, List, Optional
from uuid import UUID


# ─── Schémas entrants ─────────────────────────────────────────────────────────

class EngagementRecordRequest(BaseModel):
    session_id: UUID
    presence_score: float = 1.0
    gaze_score: Optional[float] = None
    expression_score: Optional[float] = None
    engagement_score: float = 50.0

    emotion_label: Optional[str] = "unknown"
    gaze_direction: Optional[str] = "unknown"
    raw_yaw: Optional[float] = 0.0
    raw_pitch: Optional[float] = 0.0
    raw_valence: Optional[float] = 0.0


# ─── Schémas sortants ─────────────────────────────────────────────────────────

class EmotionDetail(BaseModel):
    dominant: str
    probabilities: Optional[Dict[str, float]] = None
    valence: Optional[float] = None
    arousal: Optional[float] = None


class HeadPoseDetail(BaseModel):
    yaw:   Optional[float] = None
    pitch: Optional[float] = None
    roll:  Optional[float] = None


class GazeDetail(BaseModel):
    yaw:       Optional[float] = None
    pitch:     Optional[float] = None
    on_screen: Optional[bool]  = None
    direction: Optional[str]   = None


class EngagementRecordResponse(BaseModel):
    """Réponse après analyse et enregistrement d'une frame d'engagement."""
    success: bool = True
    log_id: str
    engagement_score: Optional[float] = None
    is_attentive: bool                = True
    alert_triggered: bool             = False
    alert_message: Optional[str]      = None
    consent_refused: bool             = False
    service_down: bool                = False

    presence_score: Optional[float]   = None
    gaze_score: Optional[float]       = None
    expression_score: Optional[float] = None

    emotion_label: Optional[str]      = "unknown"
    gaze_direction: Optional[str]     = "unknown"
    raw_yaw: Optional[float]          = 0.0
    raw_pitch: Optional[float]        = 0.0
    raw_valence: Optional[float]      = 0.0

    # Attributs complémentaires
    engagement_level: Optional[int]   = None
    engagement_level_label: Optional[str] = None
    temporal_ready: bool              = True
    emotion: Optional[EmotionDetail]  = None
    head_pose: Optional[HeadPoseDetail] = None
    gaze: Optional[GazeDetail]        = None


# ─── Statistiques de séance ───────────────────────────────────────────────────

class EngagementStatsResponse(BaseModel):
    global_engagement_score: float    = Field(..., description="Score global sur 100")
    presence_rate: float              = Field(..., description="Taux de présence (%)")
    gaze_focused_rate: float          = Field(default=0.0, description="Taux de regard vers l'écran (%)")
    positive_expression_rate: float   = Field(default=0.0, description="Taux d'expressions positives (%)")
    sample_count: int
    active_alerts_count: int
    status: str
    student_scores: Optional[List[Dict[str, Any]]] = None


# ─── Courbe temporelle ────────────────────────────────────────────────────────

class TimelinePoint(BaseModel):
    minute: int
    score: Optional[float]   = None
    threshold: float         = 60.0
    has_alert: bool          = False
    is_critical: bool        = False


# ─── Alertes ─────────────────────────────────────────────────────────────────

class AlertItem(BaseModel):
    id: str
    session_id: str
    student_id: Optional[str]  = None
    student_name: Optional[str] = "Groupe"
    engagement_score: float
    alert_level: Optional[str]  = "WARNING"
    average_score: float
    message: str
    triggered_at: str
    resolved_at: Optional[str] = None
    is_active: bool
