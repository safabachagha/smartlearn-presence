from pydantic import BaseModel, ConfigDict, Field
from datetime import datetime
from typing import Optional, List
from uuid import UUID


class SessionCreate(BaseModel):
    """Schéma de validation pour la création d'une séance de cours."""
    title: str = Field(..., min_length=3, description="Titre de la séance de cours")
    course_id: Optional[UUID] = Field(None, description="Identifiant du cours parent")
    teams_url: Optional[str] = Field(None, description="Lien de visioconférence Teams / Meet")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "title": "Séance 3 — Réseaux de neurones convolutifs",
                "course_id": "550e8400-e29b-41d4-a716-446655440000",
            }
        }
    )


class SessionResponse(BaseModel):
    """Schéma de réponse après création ou consultation d'une séance."""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    teacher_id: UUID
    title: str
    status: str
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    created_at: datetime
    course_id: Optional[UUID] = None
    course_title: Optional[str] = None
    teacher_name: Optional[str] = None
    chroma_session_tag: Optional[str] = None
    pdf_filename: Optional[str] = None
    pdf_stored_path: Optional[str] = None
    pdf_uploaded_at: Optional[datetime] = None
    pdf_chunks_count: Optional[int] = 0
    pdf_published: Optional[bool] = False
    summary_published: Optional[bool] = False
    quiz_published: Optional[bool] = False
    anonymization_enabled: Optional[bool] = False
    teams_url: Optional[str] = None


class AttendanceStudent(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    full_name: str
    email: str
    photo_url: Optional[str] = None


class AttendanceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    detected_at: datetime
    presence_rate: Optional[float] = None
    recognition_score: Optional[float] = None
    student: AttendanceStudent


class SessionDetailResponse(SessionResponse):
    model_config = ConfigDict(from_attributes=True)

    attendances: List[AttendanceResponse] = []
