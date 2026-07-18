import uuid
from sqlalchemy import Column, DateTime, ForeignKey, LargeBinary, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from backend.config.database import Base

class FaceEmbedding(Base):
    """
    Modèle SQLAlchemy représentant la table 'face_embeddings'.
    Stocke de manière isolée et chiffrée les représentations vectorielles (embeddings) des visages.
    """
    __tablename__ = "face_embeddings"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    embedding_encrypted = Column(LargeBinary, nullable=True) # Contiendra l'embedding chiffré en AES-256
    created_at = Column(DateTime, server_default=text("now()"))

    # Relations ORM
    user = relationship("User", back_populates="face_embedding")
