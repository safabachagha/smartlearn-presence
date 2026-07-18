import uuid
from sqlalchemy import Column, String, text
from sqlalchemy.dialects.postgresql import UUID
from backend.config.database import Base

class Config(Base):
    """
    Modèle SQLAlchemy représentant la table 'configs'.
    Stocke les paramètres métier et de configuration dynamiques du système
    (ex: seuil de similarité cosinus, poids des indicateurs d'engagement, etc.).
    """
    __tablename__ = "configs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))
    key = Column(String(100), unique=True, nullable=False, index=True)
    value = Column(String(255), nullable=False)
    description = Column(String, nullable=True)
