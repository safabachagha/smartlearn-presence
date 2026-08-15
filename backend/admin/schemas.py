from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List
from uuid import UUID


class AdminStatsResponse(BaseModel):
    """Statistiques globales pour le tableau de bord Administrateur / Scolarité."""
    total_students: int
    total_teachers: int
    total_classes: int
    total_courses: int
    total_sessions: int
    active_sessions: int


class UserAdminCreate(BaseModel):
    """Création directe d'un compte par l'administrateur."""
    email: str = Field(..., description="Adresse email unique")
    password: str = Field(..., min_length=6, description="Mot de passe")
    full_name: str = Field(..., min_length=2, description="Nom complet")
    role: str = Field(..., description="'student', 'teacher', ou 'admin'")
    class_id: Optional[UUID] = Field(None, description="ID de la classe si étudiant")


class CSVImportResult(BaseModel):
    """Résultat de l'importation massive CSV."""
    success_count: int
    skipped_count: int
    error_count: int
    imported_students: List[str]
    errors: List[str]
