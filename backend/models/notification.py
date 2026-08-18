import uuid
from sqlalchemy import Column, DateTime, ForeignKey, String, Text, Boolean, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from backend.config.database import Base

class Notification(Base):
    """
    Modèle SQLAlchemy représentant la table 'notifications'.
    Stocke les notifications et alertes système pour les étudiants, enseignants et administrateurs.
    """
    __tablename__ = "notifications"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    type = Column(String(50), default="info", nullable=False)  # "info", "warning", "success", "error"
    link = Column(String(255), nullable=True)  # URL de redirection interne (ex: "/reclamations")
    is_read = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, server_default=text("now()"), nullable=False)

    # Relations ORM
    user = relationship("User", backref="notifications")
