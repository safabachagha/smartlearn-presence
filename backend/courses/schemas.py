from pydantic import BaseModel, ConfigDict, Field
from datetime import datetime
from typing import Optional, List
from uuid import UUID


class CourseCreate(BaseModel):
    """Schéma pour créer un nouveau cours."""
    title: str = Field(..., min_length=2, description="Titre du cours")
    class_id: UUID = Field(..., description="Identifiant de la classe concernée")
    teacher_id: Optional[UUID] = Field(None, description="Identifiant de l'enseignant")
    description: Optional[str] = Field(None, description="Description facultative")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "title": "NLP",
                "class_id": "550e8400-e29b-41d4-a716-446655440000",
                "teacher_id": "123e4567-e89b-12d3-a456-426614174000",
            }
        }
    )


class CourseUpdate(BaseModel):
    """Schéma pour modifier un cours existant."""
    title: Optional[str] = Field(None, min_length=2)
    description: Optional[str] = None


class CourseResponse(BaseModel):
    """Schéma de réponse pour un cours."""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    description: Optional[str] = None
    class_id: UUID
    teacher_id: Optional[UUID] = None
    teacher_name: Optional[str] = None
    created_at: datetime
    session_count: Optional[int] = 0


class SessionBrief(BaseModel):
    """Résumé d'une séance pour la liste d'un cours."""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    status: str
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    created_at: datetime
    pdf_chunks_count: Optional[int] = 0


class CourseDetailResponse(CourseResponse):
    """Détail complet d'un cours avec ses séances."""
    model_config = ConfigDict(from_attributes=True)

    sessions: List[SessionBrief] = []
