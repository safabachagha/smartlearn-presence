from pydantic import BaseModel, ConfigDict, Field
from uuid import UUID
from datetime import datetime
from typing import Optional

class ClaimCreate(BaseModel):
    recipient_role: str = Field(default="teacher", description="Destinataire : 'teacher', 'admin', 'student'")
    recipient_id: Optional[UUID] = Field(None, description="Identifiant spécifique du destinataire si applicable")
    session_id: Optional[UUID] = Field(None, description="Séance de cours concernée (optionnel)")
    title: Optional[str] = Field(None, description="Objet ou titre du ticket")
    claim_type: str = Field(default="other", description="camera_failure, network_issue, unjustified_absence, administrative, technical, other")
    description: str = Field(..., min_length=5, description="Explication détaillée de la réclamation")

class ClaimResolve(BaseModel):
    action: str  # "approve" ou "reject"
    teacher_note: Optional[str] = None

class ClaimResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    sender_id: Optional[UUID] = None
    student_id: Optional[UUID] = None
    recipient_role: Optional[str] = "teacher"
    recipient_id: Optional[UUID] = None
    session_id: Optional[UUID] = None
    title: Optional[str] = None
    claim_type: str
    description: str
    status: str
    teacher_note: Optional[str] = None
    created_at: datetime
    resolved_at: Optional[datetime] = None

    # Métadonnées enrichies
    sender_name: Optional[str] = None
    sender_email: Optional[str] = None
    sender_role: Optional[str] = None
    recipient_name: Optional[str] = None
    session_title: Optional[str] = None
    session_date: Optional[datetime] = None
