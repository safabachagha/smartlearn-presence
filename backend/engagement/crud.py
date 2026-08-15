"""
CRUD — Analyse d'Engagement (IA + Mathématiques Standards).

Tables :
    - engagement_records : un enregistrement par frame (toutes les 5s)
    - engagement_alerts  : alertes individualisées par (session_id, student_id)
      déclenchées selon EWMA (half_life=30s) + pente de régression sur 5 min.
"""

from __future__ import annotations

from datetime import datetime, timedelta
import math
from typing import Any, Dict, List, Optional
from uuid import UUID

import numpy as np
from sqlalchemy.orm import Session

from backend.models.engagement import EngagementAlert, EngagementRecord
from backend.models.session import Session as SessionModel
from backend.models.user import User

# Configuration des seuils d'engagement
CRITICAL_THRESHOLD    = 60.0
ALERT_WINDOW_MINUTES  = 5
MIN_SAMPLES_FOR_ALERT = 2
EWMA_HALF_LIFE_SEC    = 30.0   # Décroissance exponentielle (demi-vie 30s)
CRITICAL_SLOPE_CUTOFF = -0.3   # Pente critique de chute d'attention


def record_engagement_sample(
    db: Session,
    session_id: UUID,
    student_id: UUID,
    data: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Enregistre un échantillon d'engagement et évalue les alertes (EWMA + Régression).

    Args:
        db: Session SQLAlchemy.
        session_id: UUID de la session.
        student_id: UUID de l'étudiant.
        data: Dict retourné par le microservice Vision.

    Returns:
        Dict avec log_id, engagement_score, is_attentive, alert_triggered, etc.
    """
    now = datetime.utcnow()

    # 0. Consentement RGPD
    student_user = db.query(User).filter(User.id == student_id).first()
    if student_user and not getattr(student_user, "consent_given", True):
        return {
            "record_id":        None,
            "log_id":           None,
            "engagement_score": 0.0,
            "is_attentive":     False,
            "alert_triggered":  False,
            "alert_message":    "Consentement RGPD refusé",
            "consent_refused":  True,
        }

    # 1. Enregistrement
    presence_score   = float(data.get("presence_score", 0.0))
    gaze_score       = _safe_float(data.get("gaze_score"))
    expression_score = _safe_float(data.get("expression_score"))
    engagement_score = float(data.get("engagement_score", 0.0))

    record = EngagementRecord(
        session_id=session_id,
        student_id=student_id,
        recorded_at=now,

        presence_score=presence_score,
        gaze_score=gaze_score,
        expression_score=expression_score,
        engagement_score=engagement_score,

        emotion_label=data.get("emotion_label", "unknown"),
        gaze_direction=data.get("gaze_direction", "unknown"),
        raw_yaw=_safe_float(data.get("raw_yaw")),
        raw_pitch=_safe_float(data.get("raw_pitch")),
        raw_valence=_safe_float(data.get("raw_valence")),
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    # 2. Fenêtre glissante 5 minutes & Calculs V3
    five_min_ago = now - timedelta(minutes=ALERT_WINDOW_MINUTES)
    recent_records = (
        db.query(EngagementRecord)
        .filter(
            EngagementRecord.session_id == session_id,
            EngagementRecord.student_id == student_id,
            EngagementRecord.recorded_at >= five_min_ago,
        )
        .order_by(EngagementRecord.recorded_at.asc())
        .all()
    )

    alert_triggered = False
    alert_level = None

    if len(recent_records) >= MIN_SAMPLES_FOR_ALERT:
        scores = [r.engagement_score for r in recent_records]
        timestamps = [(r.recorded_at - now).total_seconds() for r in recent_records]  # <= 0

        # EWMA : Poids exponentiels w_i = exp(t_i * ln(2) / half_life)
        decay_constant = math.log(2.0) / EWMA_HALF_LIFE_SEC
        weights = [math.exp(t * decay_constant) for t in timestamps]
        ewma_score = float(np.average(scores, weights=weights))

        # Pente de régression linéaire sur la fenêtre (points vs temps en min)
        time_mins = [(t - timestamps[0]) / 60.0 for t in timestamps]
        if len(set(time_mins)) > 1:
            slope, _ = np.polyfit(time_mins, scores, 1)
        else:
            slope = 0.0

        # Recherche alerte active pour cet étudiant
        active_alert = (
            db.query(EngagementAlert)
            .filter(
                EngagementAlert.session_id == session_id,
                EngagementAlert.student_id == student_id,
                EngagementAlert.resolved_at.is_(None),
            )
            .first()
        )

        if ewma_score < CRITICAL_THRESHOLD:
            # Niveau d'alerte V3
            alert_level = "CRITICAL" if slope < CRITICAL_SLOPE_CUTOFF else "WARNING"

            if not active_alert:
                new_alert = EngagementAlert(
                    session_id=session_id,
                    student_id=student_id,
                    triggered_at=now,
                    engagement_score=round(ewma_score, 1),
                    alert_level=alert_level,
                    resolved_at=None,
                )
                db.add(new_alert)
                db.commit()
                alert_triggered = True
            elif active_alert.alert_level != alert_level:
                # Mise à jour du niveau si escalade en CRITICAL
                active_alert.alert_level = alert_level
                db.commit()
        else:
            # Attentif -> Résoudre alerte si existante
            if active_alert:
                active_alert.resolved_at = now
                db.commit()

    # Score EWMA pour le message d'alerte (calculé uniquement si fenêtre dispo)
    ewma_score_for_msg = engagement_score  # fallback = score instantané

    return {
        "log_id":           str(record.id),
        "record_id":        str(record.id),
        "engagement_score": record.engagement_score,
        "is_attentive":     record.engagement_score >= CRITICAL_THRESHOLD,
        "alert_triggered":  alert_triggered,
        "alert_message": (
            f"Alerte d'attention {alert_level} — score moyen {ewma_score_for_msg:.1f}% sur 5 min"
        ) if alert_triggered else None,
        "consent_refused":  False,
    }


def _safe_float(value: Any) -> Optional[float]:
    if value is None:
        return None
    try:
        f = float(value)
        if math.isnan(f) or math.isinf(f):
            return None
        return round(f, 4)
    except (TypeError, ValueError):
        return None


def get_session_engagement_stats(db: Session, session_id: UUID) -> Dict[str, Any]:
    records = db.query(EngagementRecord).filter(EngagementRecord.session_id == session_id).all()
    if not records:
        return {
            "global_engagement_score": 0.0,
            "presence_rate":           0.0,
            "sample_count":            0,
            "active_alerts_count":     0,
            "status":                  "Aucune donnée",
            "student_scores":          [],
        }

    total = len(records)
    avg_score = sum(r.engagement_score for r in records) / total
    presence_rate = round((sum(1 for r in records if r.presence_score >= 0.5) / total) * 100.0, 1)
    active_alerts = db.query(EngagementAlert).filter(
        EngagementAlert.session_id == session_id,
        EngagementAlert.resolved_at.is_(None)
    ).count()

    # Scores par étudiant pour le classement frontend
    student_map: Dict[str, list] = {}
    for r in records:
        sid = str(r.student_id)
        student_map.setdefault(sid, []).append(r.engagement_score)

    student_scores = []
    for sid, scores in student_map.items():
        user_obj = db.query(User).filter(User.id == sid).first()
        name = user_obj.full_name if user_obj else f"Étudiant {sid[:4]}"
        avg = round(sum(scores) / len(scores), 1)
        student_scores.append({"student_id": sid, "name": name, "score": avg})
    student_scores.sort(key=lambda x: x["score"], reverse=True)

    return {
        "global_engagement_score": round(avg_score, 1),
        "presence_rate":           presence_rate,
        "gaze_focused_rate":       round((sum(1 for r in records if (r.gaze_score or 0) >= 0.5) / total) * 100.0, 1),
        "positive_expression_rate": round((sum(1 for r in records if (r.expression_score or 0) >= 0.5) / total) * 100.0, 1),
        "sample_count":            total,
        "active_alerts_count":     active_alerts,
        "status": "Bon" if avg_score >= CRITICAL_THRESHOLD else "Attention critique",
        "student_scores":          student_scores,
    }


def get_session_timeline(db: Session, session_id: UUID) -> List[Dict[str, Any]]:
    session_obj = db.query(SessionModel).filter(SessionModel.id == session_id).first()
    start_ref = session_obj.started_at if session_obj and session_obj.started_at else datetime.utcnow() - timedelta(minutes=30)

    records = db.query(EngagementRecord).filter(
        EngagementRecord.session_id == session_id
    ).order_by(EngagementRecord.recorded_at.asc()).all()

    timeline_map: Dict[int, List[float]] = {}
    for r in records:
        minute = max(0, int((r.recorded_at - start_ref).total_seconds() // 60))
        timeline_map.setdefault(minute, []).append(r.engagement_score)

    alerts = db.query(EngagementAlert).filter(EngagementAlert.session_id == session_id).all()
    alert_minutes = {max(0, int((a.triggered_at - start_ref).total_seconds() // 60)) for a in alerts}

    max_min = max(list(timeline_map.keys()) + [30]) if timeline_map else 30
    points = []
    for minute in range(0, max_min + 1):
        if minute in timeline_map:
            score_val = round(sum(timeline_map[minute]) / len(timeline_map[minute]), 1)
        else:
            score_val = None

        points.append({
            "minute":      minute,
            "score":       score_val,
            "threshold":   CRITICAL_THRESHOLD,
            "has_alert":   minute in alert_minutes,
            "is_critical": score_val is not None and score_val < CRITICAL_THRESHOLD,
        })
    return points


def get_session_alerts(db: Session, session_id: UUID) -> List[Dict[str, Any]]:
    alerts = db.query(EngagementAlert).filter(
        EngagementAlert.session_id == session_id
    ).order_by(EngagementAlert.triggered_at.desc()).all()

    results = []
    for a in alerts:
        student_name = "Groupe"
        if a.student_id:
            student_obj = db.query(User).filter(User.id == a.student_id).first()
            if student_obj:
                student_name = getattr(student_obj, "full_name", "Étudiant")

        level_str = getattr(a, "alert_level", "WARNING") or "WARNING"
        results.append({
            "id":               str(a.id),
            "session_id":       str(a.session_id),
            "student_id":       str(a.student_id) if a.student_id else None,
            "student_name":     student_name,
            "engagement_score": a.engagement_score,
            "alert_level":      level_str,
            "average_score":    a.engagement_score,
            "triggered_at":     a.triggered_at.isoformat(),
            "resolved_at":      a.resolved_at.isoformat() if a.resolved_at else None,
            "is_active":        a.resolved_at is None,
            "message": f"⚠️ Alerte {level_str} : score moyen EWMA {a.engagement_score:.1f}% sur {ALERT_WINDOW_MINUTES} min",
        })
    return results


def get_student_engagement_summary(db: Session, student_id: UUID) -> Dict[str, Any]:
    """
    Retourne la synthèse d'engagement V3 pour un étudiant connecté.
    Format compatible avec le frontend EngagementPage (StudentView).
    """
    records = (
        db.query(EngagementRecord)
        .filter(EngagementRecord.student_id == student_id)
        .order_by(EngagementRecord.recorded_at.desc())
        .limit(200)
        .all()
    )
    if not records:
        return {
            "average": 0.0,
            "trend": "+0",
            "rank": 1,
            "classSize": 1,
            "history": [],
        }

    total = len(records)
    avg_eng = round(sum(r.engagement_score for r in records) / total, 1)

    # Historique par séance (regroupement par session_id, 6 dernières)
    session_scores: Dict[str, list] = {}
    for r in reversed(records):  # ordre chronologique
        sid = f"S{str(r.session_id)[:4]}"
        session_scores.setdefault(sid, []).append(r.engagement_score)

    history = [
        {"session": k, "score": round(sum(v) / len(v), 1)}
        for k, v in list(session_scores.items())[-6:]
    ]

    # Tendance : différence entre la dernière séance et l'avant-dernière
    trend_val = 0.0
    if len(history) >= 2:
        trend_val = round(history[-1]["score"] - history[-2]["score"], 1)
    trend_str = f"+{trend_val}" if trend_val >= 0 else str(trend_val)

    # Classement parmi tous les étudiants ayant des enregistrements
    all_students = (
        db.query(EngagementRecord.student_id)
        .distinct()
        .all()
    )
    class_size = max(1, len(all_students))

    # Rang : nombre d'étudiants avec une moyenne supérieure + 1
    rank = 1
    for (sid,) in all_students:
        if sid == student_id:
            continue
        other_records = (
            db.query(EngagementRecord)
            .filter(EngagementRecord.student_id == sid)
            .all()
        )
        if other_records:
            other_avg = sum(r.engagement_score for r in other_records) / len(other_records)
            if other_avg > avg_eng:
                rank += 1

    return {
        "average": avg_eng,
        "trend": trend_str,
        "rank": rank,
        "classSize": class_size,
        "history": history,
    }


def get_class_engagement_summary(db: Session) -> Dict[str, Any]:
    """
    Retourne la synthèse globale d'engagement pour le tableau de bord enseignant.
    Format compatible avec le frontend EngagementPage (TeacherView).
    """
    records = (
        db.query(EngagementRecord)
        .order_by(EngagementRecord.recorded_at.desc())
        .limit(500)
        .all()
    )
    if not records:
        return {
            "average": 0.0,
            "high_engagement_rate": 0.0,
            "avg_engagement_level": 1,
            "sessions": [],
            "ranking": [],
        }

    total = len(records)
    avg_eng = round(sum(r.engagement_score for r in records) / total, 1)
    high_rate = round((sum(1 for r in records if r.engagement_score >= 50.0) / total) * 100.0, 1)

    # Moyenne par séance (6 dernières) — regroupé par session_id
    sessions_dict: Dict[str, list] = {}
    for r in reversed(records):
        sid = f"S{str(r.session_id)[:4]}"
        sessions_dict.setdefault(sid, []).append(r.engagement_score)

    sessions = [
        {"session": k, "moyenne": round(sum(v) / len(v), 1)}
        for k, v in list(sessions_dict.items())[-6:]
    ]

    # Classement des étudiants avec vrais noms depuis la BDD
    student_dict: Dict[UUID, list] = {}
    for r in records:
        student_dict.setdefault(r.student_id, []).append(r.engagement_score)

    ranking = []
    for sid, scores in student_dict.items():
        user_obj = db.query(User).filter(User.id == sid).first()
        name = user_obj.full_name if user_obj else f"Étudiant {str(sid)[:4]}"
        avg = round(sum(scores) / len(scores), 1)
        ranking.append({"name": name, "score": avg})

    ranking.sort(key=lambda x: x["score"], reverse=True)

    # Niveau moyen approximé (0-3)
    avg_level = 0
    if avg_eng >= 75:
        avg_level = 3
    elif avg_eng >= 50:
        avg_level = 2
    elif avg_eng >= 25:
        avg_level = 1

    return {
        "average": avg_eng,
        "high_engagement_rate": high_rate,
        "avg_engagement_level": avg_level,
        "sessions": sessions,
        "ranking": ranking[:5],
    }

