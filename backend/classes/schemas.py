from pydantic import BaseModel, ConfigDict, Field
from datetime import datetime
from typing import Optional, List
from uuid import UUID


class ClassCreate(BaseModel):
    """Schéma pour créer une nouvelle classe."""
    name: str = Field(..., min_length=2, description="Nom de la classe (ex: '4IA2')")
    level: Optional[str] = Field(None, description="Niveau pédagogique (ex: '4ème année')")
    teacher_id: Optional[UUID] = Field(None, description="ID de l'enseignant responsable")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "4IA2",
                "level": "4ème année",
                "teacher_id": "123e4567-e89b-12d3-a456-426614174000",
            }
        }
    )


class ClassUpdate(BaseModel):
    """Schéma pour mettre à jour une classe."""
    name: Optional[str] = None
    level: Optional[str] = None
    teacher_id: Optional[UUID] = None


class ClassResponse(BaseModel):
    """Schéma de réponse pour une classe."""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    level: Optional[str] = None
    teacher_id: UUID
    created_at: datetime
    student_count: Optional[int] = 0
    course_count: Optional[int] = 0


class StudentBrief(BaseModel):
    """Résumé d'un étudiant pour la liste de la classe."""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    full_name: str
    email: str
    photo_url: Optional[str] = None
    consent_given: bool = False
    class_id: Optional[UUID] = None


class CourseBrief(BaseModel):
    """Résumé d'un cours pour le détail de la classe."""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    description: Optional[str] = None
    teacher_id: Optional[UUID] = None
    teacher_name: Optional[str] = None


class ClassDetailResponse(ClassResponse):
    """Détail complet d'une classe avec ses étudiants et ses cours."""
    model_config = ConfigDict(from_attributes=True)

    students: List[StudentBrief] = []
    courses: List[CourseBrief] = []
