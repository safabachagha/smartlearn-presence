from backend.benchmark_logger import log_benchmark
"""
Routes API REST — Module d'Analyse d'Engagement.

Endpoints :
    POST /engagement/frame           — Soumettre une frame webcam (pipeline d'engagement)
    POST /engagement/record          — Enregistrement direct (tests)
    GET  /engagement/session/{id}/stats    — KPI globaux de la séance
    GET  /engagement/session/{id}/timeline — Courbe temporelle minute/minute
    GET  /engagement/session/{id}/alerts   — Alertes de la séance
    GET  /engagement/me              — Synthèse étudiant connecté
    GET  /engagement/class           — Synthèse classe (enseignant)
"""

import os
import logging
import math
import httpx
from uuid import UUID
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session

from backend.config.database import get_db
from backend.auth.dependencies import get_current_student, get_current_teacher, get_current_user
from backend.models.user import User
from backend.models.session import Session as SessionModel
from backend.engagement import crud, schemas

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/engagement", tags=["Analyse d'Engagement"])

VISION_SERVICE_URL = os.getenv("VISION_SERVICE_URL", "http://localhost:8001")

# Labels d'évaluation d'engagement
LEVEL_LABELS = ["Very Low", "Low", "High", "Very High"]


# ─── Utilitaires ──────────────────────────────────────────────────────────────

def _build_fallback_eval_data() -> dict:
    """Données de fallback si le microservice Vision est indisponible."""
    return {
        "presence": 0.0,
        "presence_score": 0.0,
        "engagement_score": 0.0,
        "engagement_level": 0,
        "temporal_ready": False,
        "head_yaw": None, "head_pitch": None, "head_roll": None,
        "gaze_yaw": None, "gaze_pitch": None,
        "emotion_dominant": "service_down",
        "emotion_valence": 0.0,
        "emotion_arousal": 0.0,
        "features": [0.0] * 15,
        "bilstm_backend": "unavailable",
    }


def _parse_vision_response(vision_data: dict) -> dict:
    """
    Mappe la réponse du AI Engine vers le dict attendu par la couche CRUD.

    Le AI Engine (ai_engine/api.py) retourne :
        presence_score, gaze_score, expression_score, engagement_score,
        is_attentive, emotion_label, gaze_direction,
        raw_yaw, raw_pitch, raw_valence, total_time_ms, message
    """
    return {
        "presence_score":   float(vision_data.get("presence_score", 0.0)),
        "gaze_score":       _safe_float_local(vision_data.get("gaze_score")),
        "expression_score": _safe_float_local(vision_data.get("expression_score")),
        "engagement_score": float(vision_data.get("engagement_score", 0.0)),
        "emotion_label":    str(vision_data.get("emotion_label", "unknown")),
        "gaze_direction":   str(vision_data.get("gaze_direction", "unknown")),
        "raw_yaw":          _safe_float_local(vision_data.get("raw_yaw")),
        "raw_pitch":        _safe_float_local(vision_data.get("raw_pitch")),
        "raw_valence":      _safe_float_local(vision_data.get("raw_valence")),
    }


def _safe_float_local(value) -> Optional[float]:
    """Conversion float locale sans import du module crud."""
    import math
    if value is None:
        return None
    try:
        f = float(value)
        return None if (math.isnan(f) or math.isinf(f)) else round(f, 4)
    except (TypeError, ValueError):
        return None


# ─── POST /engagement/frame ───────────────────────────────────────────────────

@router.post(
    "/frame",
    response_model=schemas.EngagementRecordResponse,
    status_code=status.HTTP_200_OK,
    summary="Soumettre une frame webcam — pipeline d'analyse (YOLO + L2CS-Net + HSEmotion)",
)
async def analyze_and_record_frame(
    session_id: UUID,
    file: UploadFile = File(..., description="Image webcam JPEG/PNG"),
    db: Session = Depends(get_db),
    current_student: User = Depends(get_current_student),
):
    """
    1. Transmet l'image au microservice Vision (port 8001).
    2. Reçoit les métriques d'engagement (présence, regard gaussien, valence normalisée, score global).
    3. Enregistre en base et évalue les alertes EWMA par étudiant (fenêtre glissante 5 min).
    """
    # Vérification de la séance
    session_obj = db.query(SessionModel).filter(SessionModel.id == session_id).first()
    if not session_obj or session_obj.status != "active":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Séance introuvable ou non active.",
        )

    image_bytes = await file.read()
    if not image_bytes:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Fichier image vide.")

    # Logging taille de frame reçue (WebP ou JPEG) en Ko
    log_benchmark("backend_webcam_frame_size_ko", len(image_bytes) / 1024.0)

    # ── Appel microservice Vision avec student_id pour isoler le smoother ────
    vision_raw: dict = {}
    is_vision_down = False
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            files = {
                "file": (
                    file.filename or "frame.jpg",
                    image_bytes,
                    file.content_type or "image/jpeg",
                )
            }
            resp = await client.post(
                f"{VISION_SERVICE_URL}/analyze-engagement",
                files=files,
                params={"student_id": str(current_student.id)},
            )

        if resp.status_code == 200:
            vision_raw = resp.json()
        else:
            logger.warning(f"[Routes] Vision erreur {resp.status_code}: {resp.text[:200]}")
            is_vision_down = True

    except Exception as exc:
        logger.warning(f"[Routes] Vision inaccessible (mode résilience actif) : {exc}")
        is_vision_down = True

    # ── SCÉNARIO 1 : Mode Résilience si le serveur d'IA est arrêté ──
    if is_vision_down:
        return schemas.EngagementRecordResponse(
            success=True,
            log_id="ai_engine_offline",
            engagement_score=None,
            is_attentive=True,
            alert_triggered=False,
            service_down=True,
            alert_message="Service d'analyse IA temporairement indisponible — Votre présence reste validée.",
            emotion_label="Service en pause",
            gaze_direction="Centre",
            bilstm_backend="unavailable",
            presence_score=1.0,
            engagement_level=2,
            engagement_level_label="Normal",
            temporal_ready=False,
        )

    # ── Mapping vers le format CRUD ───────────────────────────────────────────
    eval_data = _parse_vision_response(vision_raw)

    # ── Enregistrement + alertes ──────────────────────────────────────────────
    result = crud.record_engagement_sample(
        db=db,
        session_id=session_id,
        student_id=current_student.id,
        data=eval_data,
    )

    if result.get("consent_refused"):
        return schemas.EngagementRecordResponse(
            success=False,
            log_id="refused",
            engagement_score=0.0,
            is_attentive=False,
            alert_triggered=False,
            consent_refused=True,
            alert_message="Consentement RGPD refusé.",
        )

    # ── Construction de la réponse enrichie ──────────────────────────────────
    head_pose_raw = vision_raw.get("head_pose") or {}
    gaze_raw      = vision_raw.get("gaze")      or {}
    emotion_raw   = vision_raw.get("emotion")   or {}

    # Calcul du niveau d'engagement (0-3) depuis le score
    eng_score = result["engagement_score"]
    if eng_score >= 75:
        level = 3
        level_label = "Very High"
    elif eng_score >= 50:
        level = 2
        level_label = "High"
    elif eng_score >= 25:
        level = 1
        level_label = "Low"
    else:
        level = 0
        level_label = "Very Low"

    # emotion detail — toujours non-None pour l'affichage frontend
    emotion_detail = schemas.EmotionDetail(
        dominant=eval_data.get("emotion_label") or "unknown",
        probabilities=emotion_raw.get("probabilities"),
        valence=eval_data.get("raw_valence"),
        arousal=emotion_raw.get("arousal"),
    )

    # head_pose detail
    head_pose_detail = schemas.HeadPoseDetail(
        yaw=eval_data.get("raw_yaw"),
        pitch=eval_data.get("raw_pitch"),
        roll=head_pose_raw.get("roll"),
    )

    gaze_direction = eval_data.get("gaze_direction") or "unknown"
    presence_score = eval_data.get("presence_score") or 0.0

    # RÈGLE CRITIQUE : si aucun visage n'est détecté, le regard ne peut PAS être "sur l'écran"
    # Les angles yaw/pitch valent 0.0 par défaut (absence de visage), ce qui donnerait
    # un faux positif "center" si on ne vérifie pas la présence d'abord.
    if presence_score <= 0.05:
        is_on_screen = False
    elif gaze_direction in ("center", "unknown"):
        is_on_screen = True
    else:
        is_on_screen = False

    # gaze detail
    gaze_detail = schemas.GazeDetail(
        yaw=eval_data.get("raw_yaw"),
        pitch=eval_data.get("raw_pitch"),
        direction=gaze_direction,
        on_screen=is_on_screen,
    )

    response = schemas.EngagementRecordResponse(
        success=True,
        log_id=result["log_id"],
        engagement_score=eng_score,
        engagement_level=level,
        engagement_level_label=level_label,
        temporal_ready=True,
        is_attentive=result["is_attentive"],
        alert_triggered=result["alert_triggered"],
        alert_message=result["alert_message"],
        presence_score=eval_data.get("presence_score", 0.0),
        gaze_score=eval_data.get("gaze_score", 0.0),
        expression_score=eval_data.get("expression_score", 0.0),
        emotion_label=eval_data.get("emotion_label", "unknown"),
        gaze_direction=eval_data.get("gaze_direction", "unknown"),
        raw_yaw=eval_data.get("raw_yaw", 0.0),
        raw_pitch=eval_data.get("raw_pitch", 0.0),
        raw_valence=eval_data.get("raw_valence", 0.0),
        emotion=emotion_detail,
        head_pose=head_pose_detail,
        gaze=gaze_detail,
    )

    logger.info(
        f"[Routes] Réponse engagement — score={eng_score} level={level_label} "
        f"emotion={emotion_detail.dominant} gaze={gaze_detail.direction}"
    )

    return response



# ─── POST /engagement/record ──────────────────────────────────────────────────

@router.post(
    "/record",
    response_model=schemas.EngagementRecordResponse,
    status_code=status.HTTP_200_OK,
    summary="Enregistrer directement un échantillon (tests / mode hors-ligne)",
)
def record_engagement_sample(
    body: schemas.EngagementRecordRequest,
    db: Session = Depends(get_db),
    current_student: User = Depends(get_current_student),
):
    result = crud.record_engagement_sample(
        db=db,
        session_id=body.session_id,
        student_id=current_student.id,
        data=body.dict(),
    )
    return schemas.EngagementRecordResponse(
        success=True,
        log_id=result["log_id"] or "refused",
        engagement_score=result["engagement_score"],
        engagement_level=result.get("engagement_level"),
        engagement_level_label=result.get("engagement_level_label"),
        temporal_ready=result.get("temporal_ready", False),
        is_attentive=result["is_attentive"],
        alert_triggered=result["alert_triggered"],
        alert_message=result["alert_message"],
        consent_refused=result.get("consent_refused", False),
    )


# ─── GET /engagement/session/{id}/stats ───────────────────────────────────────

@router.get(
    "/session/{session_id}/stats",
    response_model=schemas.EngagementStatsResponse,
    summary="KPI globaux d'engagement d'une séance",
)
def get_session_stats(
    session_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stats = crud.get_session_engagement_stats(db=db, session_id=session_id)
    return schemas.EngagementStatsResponse(**stats)


# ─── GET /engagement/session/{id}/timeline ────────────────────────────────────

@router.get(
    "/session/{session_id}/timeline",
    response_model=List[schemas.TimelinePoint],
    summary="Courbe temporelle d'engagement (minute par minute)",
)
def get_session_timeline(
    session_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    timeline = crud.get_session_timeline(db=db, session_id=session_id)
    return [schemas.TimelinePoint(**p) for p in timeline]


# ─── GET /engagement/session/{id}/alerts ──────────────────────────────────────

@router.get(
    "/session/{session_id}/alerts",
    response_model=List[schemas.AlertItem],
    summary="Alertes de baisse d'attention (5 min < 50%)",
)
def get_session_alerts(
    session_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    alerts = crud.get_session_alerts(db=db, session_id=session_id)
    return [schemas.AlertItem(**a) for a in alerts]


@router.delete(
    "/alerts/cleanup/invalid",
    summary="🧹 Nettoyer les alertes invalides (score >= 50%)",
)
def cleanup_invalid_alerts(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Supprime toutes les alertes avec un score >= 50%.
    Ces alertes ont été créées avec l'ancien seuil (60%) et ne sont plus valides.
    """
    from backend.models.engagement import EngagementAlert
    
    # Compter d'abord
    invalid_count = db.query(EngagementAlert).filter(
        EngagementAlert.engagement_score >= 50.0
    ).count()
    
    if invalid_count == 0:
        return {"message": "Aucune alerte invalide à supprimer", "deleted": 0}
    
    # Supprimer
    db.query(EngagementAlert).filter(
        EngagementAlert.engagement_score >= 50.0
    ).delete(synchronize_session=False)
    db.commit()
    
    return {
        "message": f"Nettoyage réussi : {invalid_count} alerte(s) invalide(s) supprimée(s)",
        "deleted": invalid_count
    }


# ─── GET /engagement/me ───────────────────────────────────────────────────────

@router.get(
    "/me",
    summary="Synthèse d'engagement de l'étudiant connecté",
)
def get_my_engagement(
    session_id: Optional[UUID] = None,
    db: Session = Depends(get_db),
    current_student: User = Depends(get_current_student),
):
    return crud.get_student_engagement_summary(db=db, student_id=current_student.id, session_id=session_id)


# ─── GET /engagement/class ────────────────────────────────────────────────────

@router.get(
    "/class",
    summary="Synthèse globale d'engagement de la classe (enseignant)",
)
def get_class_engagement(
    db: Session = Depends(get_db),
    current_teacher: User = Depends(get_current_teacher),
):
    return crud.get_class_engagement_summary(db=db)
