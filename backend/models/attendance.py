import uuid
from sqlalchemy import Column, DateTime, ForeignKey, Float, String, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from backend.config.database import Base

class Attendance(Base):
    """
    Modèle SQLAlchemy représentant la table 'attendances'.
    Enregistre les détections de présence validées par reconnaissance faciale.
    """
    __tablename__ = "attendances"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))
    session_id = Column(UUID(as_uuid=True), ForeignKey("sessions.id", ondelete="CASCADE"), nullable=False)
    student_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    detected_at = Column(DateTime, server_default=text("now()"))
    presence_rate = Column(Float, nullable=True) # Pourcentage de présence sur la séance
    recognition_score = Column(Float, nullable=True) # Score de similarité cosinus calculé
    snapshot_url = Column(String(255), nullable=True) # Photo capturée au moment de la validation

    # Relations ORM
    session = relationship("Session", back_populates="attendances")
    student = relationship("User", backref="attendances")
