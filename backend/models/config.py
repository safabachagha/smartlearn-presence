"""
Modèle SQLAlchemy : CONFIG
Correspond exactement au schéma officiel — paramètres système configurables.

Colonnes du schéma officiel :
  - similarity_threshold : float — seuil de similarité cosinus pour la reconnaissance faciale
  - engagement_weights   : json  — poids α, β, γ de la formule d'engagement
  - alert_threshold      : float — seuil critique d'engagement (défaut 60.0)
  - rag_top_k            : int   — nombre de chunks RAG à récupérer
  - jwt_expire_minutes   : int   — durée de validité du token JWT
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
    # Seuil cosinus au-dessus duquel on considère qu'un visage est reconnu (défaut : 0.5)

    # Module 4 — Engagement
    engagement_weights = Column(
        JSON().with_variant(JSONB, "postgresql"), nullable=False,
        # Poids par défaut : α=0.4, β=0.3, γ=0.3 (cahier des charges)
        default=lambda: {"alpha": 0.4, "beta": 0.3, "gamma": 0.3}
    )
    alert_threshold = Column(Float, nullable=False, default=60.0)
    # Seuil critique d'engagement (en %) — alerte déclenchée si < ce seuil pendant 5 min

    # Module 5 — RAG
    rag_top_k = Column(Integer, nullable=False, default=5)
    # Nombre de chunks de documents récupérés pour chaque requête RAG

    # Sécurité JWT
    jwt_expire_minutes = Column(Integer, nullable=False, default=60)
    # Durée de validité du token JWT en minutes
