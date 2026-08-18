from pydantic import BaseModel, ConfigDict
from datetime import datetime
from uuid import UUID
from typing import Optional


class AttendanceResponse(BaseModel):
    """Schéma de réponse pour un enregistrement de présence."""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    session_id: UUID
    student_id: UUID
    detected_at: Optional[datetime] = None
    presence_rate: Optional[float] = None
    recognition_score: Optional[float] = None
