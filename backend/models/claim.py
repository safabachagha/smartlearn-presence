"""
Modèle SQLAlchemy : ATTENDANCE_CLAIMS
Module de gestion des réclamations et requêtes académiques/techniques.
Permet des échanges sécurisés et cloisonnés entre Étudiants, Enseignants et Administration.
"""

import uuid
from sqlalchemy import Column, DateTime, ForeignKey, String, Text, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from backend.config.database import Base


class AttendanceClaim(Base):
    """
    Modèle SQLAlchemy représentant la table 'attendance_claims'.
    Permet à un étudiant, enseignant ou administrateur d'émettre une réclamation/requête
    en ciblant un rôle destinataire précis (enseignant, administration ou étudiant).
    """
    __tablename__ = "attendance_claims"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))
    
    # Émetteur (obligatoire)
    sender_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    student_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True) # Rétro-compatibilité
    
    # Destinataire ciblé
    recipient_role = Column(String(50), default="teacher", nullable=False, index=True) # "teacher", "admin", "student"
    recipient_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True) # Utilisateur précis (optionnel)
    
    # Séances / Cours associés (optionnel pour les réclamations administratives)
    session_id = Column(UUID(as_uuid=True), ForeignKey("sessions.id", ondelete="CASCADE"), nullable=True, index=True)
    
    # Détails de la réclamation
    title = Column(String(255), nullable=True) # Objet / Titre du ticket
    claim_type = Column(String(100), nullable=False) # "camera_failure", "network_issue", "unjustified_absence", "administrative", "technical", "other"
    description = Column(Text, nullable=False)
    
    # État du traitement
    status = Column(String(50), default="pending", nullable=False) # "pending", "approved", "rejected"
    teacher_note = Column(Text, nullable=True) # Remarque de réponse
    created_at = Column(DateTime, server_default=text("now()"), nullable=False)
    resolved_at = Column(DateTime, nullable=True)

    # Relations ORM
    sender = relationship("User", foreign_keys=[sender_id], backref="claims_sent")
    student = relationship("User", foreign_keys=[student_id], backref="claims")
    recipient = relationship("User", foreign_keys=[recipient_id], backref="claims_received")
    session = relationship("Session", backref="claims")
