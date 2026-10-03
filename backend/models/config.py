"""
Modèle SQLAlchemy : CONFIG
Correspond exactement au schéma officiel enrichi — paramètres système configurables.

Colonnes :
  - similarity_threshold   : float — seuil de similarité cosinus pour la reconnaissance faciale (défaut 0.5)
  - engagement_weights     : json  — poids α, β, γ de la formule d'engagement
  - alert_threshold        : float — seuil critique d'engagement en temps réel (défaut 50.0)
  - target_presence_rate   : float — seuil cible CDC pour la présence (défaut 80.0%)
  - target_gaze_rate       : float — seuil cible CDC pour le regard (défaut 70.0%)
  - target_expression_rate : float — seuil cible CDC pour l'expression positive (défaut 60.0%)
  - target_good_engagement : float — seuil cible CDC pour un bon score global (défaut 70.0)
  - rag_top_k              : int   — nombre de chunks RAG à récupérer
  - jwt_expire_minutes     : int   — durée de validité du token JWT
"""

import uuid
from sqlalchemy import Column, Float, Integer, JSON, text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from backend.config.database import Base


class Config(Base):
    """
    Table CONFIG — Paramètres métier dynamiques du système SmartLearn Presence.
    Toujours une seule ligne (singleton) — mise à jour via l'interface admin.
    """
    __tablename__ = "configs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))

    # Module 2 — Reconnaissance Faciale
    similarity_threshold = Column(Float, nullable=False, default=0.5)

    # Module 4 — Engagement (Temps Réel & Bilan CDC)
    engagement_weights = Column(
        JSON().with_variant(JSONB, "postgresql"), nullable=False,
        default=lambda: {"alpha": 0.4, "beta": 0.3, "gamma": 0.3}
    )
    alert_threshold = Column(Float, nullable=False, default=50.0)
    
    # Seuils cibles diagnostiques du Cahier des Charges (Tableau 1 CDC)
    target_presence_rate = Column(Float, nullable=False, default=80.0)
    target_gaze_rate = Column(Float, nullable=False, default=70.0)
    target_expression_rate = Column(Float, nullable=False, default=60.0)
    target_good_engagement = Column(Float, nullable=False, default=70.0)

    # Module 5 — RAG
    rag_top_k = Column(Integer, nullable=False, default=5)

    # Sécurité JWT
    jwt_expire_minutes = Column(Integer, nullable=False, default=60)
