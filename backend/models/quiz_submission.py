import uuid
from sqlalchemy import Column, String, DateTime, Integer, Float, ForeignKey, JSON, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from backend.config.database import Base


class QuizSubmission(Base):
    """
    Enregistre les réponses d'un étudiant à un quiz RAG.
    Lié à une séance et à un étudiant.
    """
    __tablename__ = "quiz_submissions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))
    session_id = Column(UUID(as_uuid=True), ForeignKey("sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    # Réponses soumises : {question_index: selected_option_index}
    answers = Column(JSON, nullable=False, default={})

    # Score calculé
    score = Column(Integer, nullable=False, default=0)          # nb bonnes réponses
    total = Column(Integer, nullable=False, default=0)          # nb total questions
    score_pct = Column(Float, nullable=False, default=0.0)      # pourcentage

    # Horodatage
    submitted_at = Column(DateTime, server_default=text("now()"))

    # Relations
    student = relationship("User", foreign_keys=[student_id])
    session = relationship("Session", foreign_keys=[session_id])
