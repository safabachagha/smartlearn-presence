"""
Routes FastAPI — Configuration système dynamique.

Endpoints :
  GET   /configs  — Lire la configuration active (enseignant/admin)
  PATCH /configs  — Mettre à jour la configuration (admin uniquement)

La table `configs` contient une seule ligne (singleton).
Si elle est vide, les valeurs par défaut sont retournées.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Optional
from pydantic import BaseModel, Field

from backend.config.database import get_db
from backend.auth.dependencies import get_current_teacher, get_current_admin
from backend.models.user import User
from backend.models.config import Config

router = APIRouter(prefix="/configs", tags=["Configuration Système"])


# ─── Schémas ──────────────────────────────────────────────────────────────────

class ConfigResponse(BaseModel):
    similarity_threshold:   float = Field(0.5,  description="Seuil cosinus reconnaissance faciale")
    engagement_weights:     dict  = Field(default_factory=lambda: {"alpha": 0.4, "beta": 0.3, "gamma": 0.3})
    alert_threshold:        float = Field(50.0, description="Seuil d'alerte d'engagement temps réel (%)")
    target_presence_rate:   float = Field(80.0, description="Seuil cible CDC présence (%)")
    target_gaze_rate:       float = Field(70.0, description="Seuil cible CDC regard (%)")
    target_expression_rate: float = Field(60.0, description="Seuil cible CDC expression positive (%)")
    target_good_engagement: float = Field(70.0, description="Seuil cible CDC bon engagement (score)")
    rag_top_k:              int   = Field(5,    description="Nombre de chunks RAG")
    jwt_expire_minutes:     int   = Field(60,   description="Durée du JWT en minutes")

    class Config:
        from_attributes = True


class ConfigUpdate(BaseModel):
    similarity_threshold:   Optional[float] = Field(None, ge=0.1, le=1.0)
    engagement_weights:     Optional[dict]  = None
    alert_threshold:        Optional[float] = Field(None, ge=0.0, le=100.0)
    target_presence_rate:   Optional[float] = Field(None, ge=0.0, le=100.0)
    target_gaze_rate:       Optional[float] = Field(None, ge=0.0, le=100.0)
    target_expression_rate: Optional[float] = Field(None, ge=0.0, le=100.0)
    target_good_engagement: Optional[float] = Field(None, ge=0.0, le=100.0)
    rag_top_k:              Optional[int]   = Field(None, ge=1, le=20)
    jwt_expire_minutes:     Optional[int]   = Field(None, ge=5, le=1440)


def _get_or_create_config(db: Session) -> Config:
    """Retourne la config singleton, la crée avec les valeurs par défaut si absente."""
    cfg = db.query(Config).first()
    if not cfg:
        cfg = Config()
        db.add(cfg)
        db.commit()
        db.refresh(cfg)
    return cfg


# ─── GET /configs ─────────────────────────────────────────────────────────────

@router.get("/", response_model=ConfigResponse)
def get_config(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_teacher),
):
    """
    [ENSEIGNANT / ADMIN] Lit la configuration système active.
    Retourne les valeurs par défaut si aucune configuration n'a été définie.
    """
    cfg = _get_or_create_config(db)
    return ConfigResponse(
        similarity_threshold=cfg.similarity_threshold or 0.5,
        engagement_weights=cfg.engagement_weights or {"alpha": 0.4, "beta": 0.3, "gamma": 0.3},
        alert_threshold=cfg.alert_threshold or 50.0,
        target_presence_rate=getattr(cfg, "target_presence_rate", 80.0) or 80.0,
        target_gaze_rate=getattr(cfg, "target_gaze_rate", 70.0) or 70.0,
        target_expression_rate=getattr(cfg, "target_expression_rate", 60.0) or 60.0,
        target_good_engagement=getattr(cfg, "target_good_engagement", 70.0) or 70.0,
        rag_top_k=cfg.rag_top_k or 5,
        jwt_expire_minutes=cfg.jwt_expire_minutes or 60,
    )


# ─── PATCH /configs ───────────────────────────────────────────────────────────

@router.patch("/", response_model=ConfigResponse)
def update_config(
    update: ConfigUpdate,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    """
    [ADMIN] Met à jour la configuration système.
    Seuls les champs fournis dans le body sont modifiés (PATCH partiel).
    """
    cfg = _get_or_create_config(db)

    if update.similarity_threshold is not None:
        cfg.similarity_threshold = update.similarity_threshold
    if update.engagement_weights is not None:
        w = update.engagement_weights
        if not all(k in w for k in ("alpha", "beta", "gamma")):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="engagement_weights doit contenir les clés 'alpha', 'beta' et 'gamma'",
            )
        total_w = sum(float(v) for v in w.values())
        if not (0.95 <= total_w <= 1.05):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"La somme des poids doit être égale à 1.0 (somme reçue : {total_w:.2f})",
            )
        cfg.engagement_weights = {k: round(float(v), 3) for k, v in w.items()}

    if update.alert_threshold is not None:
        cfg.alert_threshold = update.alert_threshold
    if update.target_presence_rate is not None:
        cfg.target_presence_rate = update.target_presence_rate
    if update.target_gaze_rate is not None:
        cfg.target_gaze_rate = update.target_gaze_rate
    if update.target_expression_rate is not None:
        cfg.target_expression_rate = update.target_expression_rate
    if update.target_good_engagement is not None:
        cfg.target_good_engagement = update.target_good_engagement
    if update.rag_top_k is not None:
        cfg.rag_top_k = update.rag_top_k
    if update.jwt_expire_minutes is not None:
        cfg.jwt_expire_minutes = update.jwt_expire_minutes

    db.commit()
    db.refresh(cfg)

    return ConfigResponse(
        similarity_threshold=cfg.similarity_threshold,
        engagement_weights=cfg.engagement_weights,
        alert_threshold=cfg.alert_threshold,
        target_presence_rate=getattr(cfg, "target_presence_rate", 80.0) or 80.0,
        target_gaze_rate=getattr(cfg, "target_gaze_rate", 70.0) or 70.0,
        target_expression_rate=getattr(cfg, "target_expression_rate", 60.0) or 60.0,
        target_good_engagement=getattr(cfg, "target_good_engagement", 70.0) or 70.0,
        rag_top_k=cfg.rag_top_k,
        jwt_expire_minutes=cfg.jwt_expire_minutes,
    )
