from pydantic import BaseModel
from datetime import datetime
from uuid import UUID
from typing import Optional

class AttendanceResponse(BaseModel):
    """
    Schéma de réponse pour un enregistrement de présence.
    Contient toutes les informations sur la présence d'un étudiant dans une séance.
    """
    id: UUID
    session_id: UUID
    student_id: UUID
    detected_at: Optional[datetime] = None
    presence_rate: Optional[float] = None
    recognition_score: Optional[float] = None

    class Config:
        from_attributes = True
