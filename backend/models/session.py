import uuid
from sqlalchemy import Column, String, DateTime, Boolean, Integer, ForeignKey, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from backend.config.database import Base

class Session(Base):
    """
    Modèle SQLAlchemy représentant la table 'sessions'.
    Représente un cours (une session) créé, démarré et arrêté par un enseignant.
    Lié à un cours (course_id) dans la hiérarchie Classe > Cours > Séance.
    """
    __tablename__ = "sessions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))
    teacher_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    title = Column(String(255), nullable=False)
    status = Column(String(20), default="pending") # 'pending', 'active', 'ended'
    started_at = Column(DateTime, nullable=True)
    ended_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, server_default=text("now()"))

    # Hiérarchie pédagogique : cours auquel cette séance appartient
    course_id = Column(UUID(as_uuid=True), ForeignKey("courses.id", ondelete="SET NULL"), nullable=True, index=True)

    # RAG / ChromaDB — identifiant unique pour filtrer les chunks
    chroma_session_tag = Column(String(255), unique=True, nullable=True, index=True)

    # Support de cours (PDF/PPTX/DOCX)
    pdf_filename = Column(String(255), nullable=True)       # Nom du fichier uploadé
    pdf_stored_path = Column(String(500), nullable=True)    # Chemin de stockage
    pdf_uploaded_at = Column(DateTime, nullable=True)       # Date d'upload
    pdf_chunks_count = Column(Integer, default=0)           # Nombre de chunks indexés dans ChromaDB

    # Publications aux étudiants
    pdf_published = Column(Boolean, default=False)
    summary_published = Column(Boolean, default=False)
    quiz_published = Column(Boolean, default=False)

    # Paramètres de la séance
    anonymization_enabled = Column(Boolean, default=False)  # Anonymisation des visages activée
    teams_url = Column(String(500), nullable=True)          # Lien de visioconférence Teams / Meet

    # Relations ORM
    teacher = relationship("User", back_populates="sessions", foreign_keys=[teacher_id])
    course = relationship("Course", back_populates="sessions")
    attendances = relationship("Attendance", back_populates="session", cascade="all, delete-orphan")
