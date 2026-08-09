"""
Modèle SQLAlchemy : RECOMMENDATIONS
Table du Module 5 — Système RAG (Retrieval-Augmented Generation).

Colonnes :
  - id
  - session_id   : séance concernée
  - generated_at : timestamp de génération
  - content      : texte de la recommandation (généré par LLM)
  - source_chunks: JSON — les passages source utilisés pour la génération RAG
"""

import uuid
from datetime import datetime
from sqlalchemy import Column, String, Text, DateTime, ForeignKey, JSON
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship

from backend.config.database import Base


class Recommendation(Base):
    """
    Table RECOMMENDATIONS — Recommandations pédagogiques générées par le moteur RAG
    à partir des métriques d'engagement de la séance.
    """
    __tablename__ = "recommendations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(
        UUID(as_uuid=True),
        ForeignKey("sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    generated_at  = Column(DateTime, default=datetime.utcnow, nullable=False)
    type          = Column(String(50), default="recommendation", nullable=False, index=True) # 'recommendation', 'summary', 'quiz'
    content       = Column(Text, nullable=False)          # Texte de la recommandation / résumé / quiz JSON
    source_chunks = Column(JSON().with_variant(JSONB, "postgresql"), nullable=True)          # Chunks RAG source (JSON)

    # Relations ORM
    session = relationship("Session", backref="recommendations")
