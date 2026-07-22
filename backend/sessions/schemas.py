from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional
from uuid import UUID

class SessionCreate(BaseModel):
    """
    Schéma de validation pour la création d'une nouvelle séance de cours.
    Utilisé par l'enseignant uniquement.
    """
    title: str = Field(..., min_length=3, description="Titre de la séance de cours")

    model_config = {
        "json_schema_extra": {
            "example": {
                "title": "Cours de Machine Learning — Semaine 3"
            }
        }
    }

class SessionResponse(BaseModel):
    """
    Schéma de réponse renvoyé à l'enseignant après création ou consultation d'une séance.
    """
    id: UUID
    teacher_id: UUID
    title: str
    status: str
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True

class AttendanceStudent(BaseModel):
    id: UUID
    full_name: str
    email: str
    photo_url: Optional[str] = None

    class Config:
        from_attributes = True

class AttendanceResponse(BaseModel):
    id: UUID
    detected_at: datetime
    presence_rate: Optional[float] = None
    recognition_score: Optional[float] = None
    student: AttendanceStudent

    class Config:
        from_attributes = True

class SessionDetailResponse(SessionResponse):
    attendances: list[AttendanceResponse] = []

    class Config:
        from_attributes = True
