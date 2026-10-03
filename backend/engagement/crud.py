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

# Configuration des seuils d'engagement (Cahier des Charges section A.2 / Tableau 1)
CRITICAL_THRESHOLD       = 50.0  # Seuil CDC d'alerte temps réel : score < 50 sur 5 min
ALERT_WINDOW_MINUTES     = 5
MIN_SAMPLES_FOR_ALERT    = 10    # Minimum 10 mesures dans la fenêtre (évite le bruit)
EWMA_HALF_LIFE_SEC       = 30.0  # Décroissance exponentielle (demi-vie 30s)
CRITICAL_SLOPE_CUTOFF    = -0.3  # Pente critique de chute d'attention

# Seuils cibles diagnostiques (Bilan cumulé de séance - Tableau 1)
TARGET_PRESENCE_RATE     = 80.0  # Présence visage > 80% du temps
TARGET_GAZE_RATE         = 70.0  # Regard écran > 70% du temps
TARGET_EXPRESSION_RATE   = 60.0  # Expression positive/réceptive > 60% du temps
TARGET_GOOD_ENGAGEMENT   = 70.0  # Score d'engagement global > 70 (qualifié de "Bon")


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
    ewma_score = None  # Pour le message

    # ── Fenêtre de 5 minutes : on cherche la première mesure il y a >= 5 min
    # La contrainte du cahier des charges est : score < 50 PENDANT 5 minutes.
    # Donc on regarde les mesures dont recorded_at est dans [now-5min, now],
    # et on vérifie que :
    #   1. La fenêtre couvre bien 5 minutes (première mesure >= 5 min avant now)
    #   2. TOUS les scores de cette fenêtre sont < 50
    if len(recent_records) >= MIN_SAMPLES_FOR_ALERT:
        # Vérifier que la fenêtre couvre bien 5 minutes complètes
        oldest = recent_records[0].recorded_at
        window_duration_sec = (now - oldest).total_seconds()

        scores = [r.engagement_score for r in recent_records]
        timestamps = [(r.recorded_at - now).total_seconds() for r in recent_records]

        # EWMA pour le score moyen pondéré
        decay_constant = math.log(2.0) / EWMA_HALF_LIFE_SEC
        weights = [math.exp(t * decay_constant) for t in timestamps]
        ewma_score = float(np.average(scores, weights=weights))

        # Pente de régression
        time_mins = [(t - timestamps[0]) / 60.0 for t in timestamps]
        if len(set(time_mins)) > 1:
            slope, _ = np.polyfit(time_mins, scores, 1)
        else:
            slope = 0.0

        # Vérification : TOUS les scores de la fenêtre < 50
        all_below_threshold = all(s < CRITICAL_THRESHOLD for s in scores)

        print(
            f"[ENGAGEMENT] Student {student_id} | "
            f"Samples: {len(recent_records)} | "
            f"Fenêtre: {window_duration_sec:.0f}s | "
            f"EWMA: {ewma_score:.1f} | "
            f"Tous<50: {all_below_threshold}"
        )

        # Recherche alerte active
        active_alert = (
            db.query(EngagementAlert)
            .filter(
                EngagementAlert.session_id == session_id,
                EngagementAlert.student_id == student_id,
                EngagementAlert.resolved_at.is_(None),
            )
            .first()
        )

        # Déclenchement UNIQUEMENT si :
        # - La fenêtre couvre 5 minutes (300 secondes)
        # - TOUS les scores pendant ces 5 minutes sont < 50
        if window_duration_sec >= 290 and all_below_threshold:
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
                print(f"[ALERTE CRÉÉE] {alert_level} | EWMA={ewma_score:.1f}% | Fenêtre={window_duration_sec:.0f}s")
            elif active_alert.alert_level != alert_level:
                active_alert.alert_level = alert_level
                db.commit()
        else:
            # Score remonté au-dessus de 50 → résoudre l'alerte active
            if active_alert and not all_below_threshold:
                active_alert.resolved_at = now
                db.commit()
                print(f"[ALERTE RÉSOLUE] Student {student_id} - Score remonté")

    # Score EWMA pour le message d'alerte (calculé uniquement si fenêtre dispo)
    ewma_score_for_msg = ewma_score if ewma_score is not None else engagement_score

    return {
        "log_id":           str(record.id),
        "record_id":        str(record.id),
        "engagement_score": record.engagement_score,
        "is_attentive":     record.engagement_score >= CRITICAL_THRESHOLD,
        "alert_triggered":  alert_triggered,
        "alert_level":      alert_level,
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

    # Scores par étudiant — agrégation en mémoire (évite N+1 queries)
    student_map: Dict[str, list] = {}
    for r in records:
        sid = str(r.student_id)
        student_map.setdefault(sid, []).append(r.engagement_score)

    # Charger tous les utilisateurs concernés en UNE SEULE requête
    student_ids = list(student_map.keys())
    users_in_session = db.query(User).filter(User.id.in_(student_ids)).all()
    user_name_map = {str(u.id): u.full_name for u in users_in_session}

    session_obj = db.query(SessionModel).filter(SessionModel.id == session_id).first()
    now = datetime.utcnow()

    # Dernière mesure par étudiant pour déterminer s'il est en direct
    latest_rec_map: Dict[str, datetime] = {}
    for r in records:
        sid = str(r.student_id)
        if sid not in latest_rec_map or r.recorded_at > latest_rec_map[sid]:
            latest_rec_map[sid] = r.recorded_at

    student_scores = []
    for sid, scores in student_map.items():
        name = user_name_map.get(sid, f"Étudiant {sid[:4]}")
        avg = round(sum(scores) / len(scores), 1)
        last_t = latest_rec_map.get(sid)
        diff_sec = (now - last_t).total_seconds() if last_t else 9999
        is_streaming = (diff_sec <= 45) if (session_obj and session_obj.status == "active") else False
        student_scores.append({
            "student_id": sid,
            "name": name,
            "score": avg,
            "is_streaming": is_streaming,
            "last_seen_seconds": int(diff_sec),
        })
    student_scores.sort(key=lambda x: x["score"], reverse=True)

    from backend.models.config import Config
    cfg = db.query(Config).first()
    t_presence = getattr(cfg, "target_presence_rate", None) or TARGET_PRESENCE_RATE
    t_gaze = getattr(cfg, "target_gaze_rate", None) or TARGET_GAZE_RATE
    t_expr = getattr(cfg, "target_expression_rate", None) or TARGET_EXPRESSION_RATE
    t_good = getattr(cfg, "target_good_engagement", None) or TARGET_GOOD_ENGAGEMENT

    gaze_rate = round((sum(1 for r in records if (r.gaze_score or 0) >= 0.5) / total) * 100.0, 1)
    expr_rate = round((sum(1 for r in records if (r.expression_score or 0) >= 0.5) / total) * 100.0, 1)
    return {
        "global_engagement_score": round(avg_score, 1),
        "presence_rate":           presence_rate,
        "gaze_focused_rate":       gaze_rate,
        "positive_expression_rate": expr_rate,
        "presence_target_met":     presence_rate >= t_presence,
        "gaze_target_met":         gaze_rate >= t_gaze,
        "expression_target_met":   expr_rate >= t_expr,
        "engagement_target_met":   avg_score >= t_good,
        "presence_target":         t_presence,
        "gaze_target":             t_gaze,
        "expression_target":       t_expr,
        "engagement_target":       t_good,
        "sample_count":            total,
        "active_alerts_count":     active_alerts,
        "status": "Bon" if avg_score >= t_good else "Moyen" if avg_score >= CRITICAL_THRESHOLD else "Attention critique",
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

    if not alerts:
        return []

    # Charger tous les utilisateurs concernés en UNE SEULE requête (évite N+1)
    student_ids = list({str(a.student_id) for a in alerts if a.student_id})
    users_map: Dict[str, str] = {}
    if student_ids:
        users_in_alerts = db.query(User).filter(User.id.in_(student_ids)).all()
        users_map = {str(u.id): u.full_name for u in users_in_alerts}

    results = []
    for a in alerts:
        student_name = "Groupe"
        if a.student_id:
            student_name = users_map.get(str(a.student_id), "Étudiant")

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
            "message": f"⚠️ Alerte {level_str} : baisse d'attention détectée (EWMA {a.engagement_score:.1f}%)",
        })

    # ── Détection dynamique des coupures de flux vidéo en direct (session active) ──
    # DÉSACTIVÉ : Cette logique créait des fausses alertes immédiatement
    # au lieu de respecter la fenêtre de 5 minutes avec EWMA < 50%
    """
    from backend.models.attendance import Attendance
    session_obj = db.query(SessionModel).filter(SessionModel.id == session_id).first()
    if session_obj and session_obj.status == "active":
        now = datetime.utcnow()
        attendances = db.query(Attendance).filter(Attendance.session_id == session_id).all()
        for att in attendances:
            if not att.student_id:
                continue
            last_rec = (
                db.query(EngagementRecord)
                .filter(
                    EngagementRecord.session_id == session_id,
                    EngagementRecord.student_id == att.student_id
                )
                .order_by(EngagementRecord.recorded_at.desc())
                .first()
            )
            if last_rec:
                inactive_sec = (now - last_rec.recorded_at).total_seconds()
                if inactive_sec > 90:
                    st_name = att.student.full_name if att.student else "Étudiant"
                    min_inactive = max(1, int(inactive_sec // 60))
                    results.insert(0, {
                        "id": f"stream_disc_{att.student_id}",
                        "session_id": str(session_id),
                        "student_id": str(att.student_id),
                        "student_name": st_name,
                        "engagement_score": last_rec.engagement_score or 0.0,
                        "alert_level": "CRITICAL",
                        "average_score": last_rec.engagement_score or 0.0,
                        "triggered_at": last_rec.recorded_at.isoformat(),
                        "resolved_at": None,
                        "is_active": True,
                        "message": f"🔴 {st_name} : Flux vidéo interrompu / Caméra inactive depuis {min_inactive} min",
                    })
    """

    return results


def get_student_engagement_summary(db: Session, student_id: UUID, session_id: Optional[UUID] = None) -> Dict[str, Any]:
    """
    Retourne la synthèse d'engagement V3 pour un étudiant connecté.
    Format compatible avec le frontend EngagementPage (StudentView).
    Calcule la moyenne sur TOUS les records (pas de limit) pour une fidélité maximale.
    Les frames avec presence_score=0 (visage absent) sont exclues du calcul de score moyen.

    Optimisation N+1 : le ranking est calculé via une requête SQL agrégée,
    pas via une boucle Python avec une requête par étudiant.
    """
    from sqlalchemy import func as sql_func

    records = (
        db.query(EngagementRecord)
        .filter(EngagementRecord.student_id == student_id)
        .order_by(EngagementRecord.recorded_at.asc())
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

    # Moyenne sur les frames avec présence effective
    active_records = [r for r in records if (r.presence_score or 0.0) > 0.05 and (r.engagement_score or 0.0) > 0.0]
    if active_records:
        avg_eng = round(sum(r.engagement_score for r in active_records) / len(active_records), 1)
    else:
        avg_eng = round(sum(r.engagement_score or 0.0 for r in records) / len(records), 1)

    # Historique par séance (6 dernières)
    session_scores: Dict[str, list] = {}
    for r in records:
        if (r.presence_score or 0.0) > 0.05 and (r.engagement_score or 0.0) > 0.0:
            sid = f"S{str(r.session_id)[:4]}"
            session_scores.setdefault(sid, []).append(r.engagement_score)

    history = [
        {"session": k, "score": round(sum(v) / len(v), 1)}
        for k, v in list(session_scores.items())[-6:]
        if v
    ]

    trend_val = 0.0
    if len(history) >= 2:
        trend_val = round(history[-1]["score"] - history[-2]["score"], 1)
    trend_str = f"+{trend_val}" if trend_val >= 0 else str(trend_val)

    current_user = db.query(User).filter(User.id == student_id).first()

    if session_id:
        # ── Ranking par session : UNE requête SQL agrégée ──────────────────
        # Calcule la moyenne d'engagement de chaque étudiant ayant des records
        # dans cette session — sans boucle Python sur les étudiants.
        from backend.models.attendance import Attendance

        avg_per_student = (
            db.query(
                EngagementRecord.student_id,
                sql_func.avg(EngagementRecord.engagement_score).label("avg_score"),
            )
            .filter(EngagementRecord.session_id == session_id)
            .group_by(EngagementRecord.student_id)
            .all()
        )

        # Compléter avec les étudiants présents mais sans frames d'engagement
        attended_ids = {
            str(a.student_id)
            for a in db.query(Attendance.student_id)
            .filter(Attendance.session_id == session_id)
            .distinct()
            .all()
        }
        student_avgs = {str(row.student_id): float(row.avg_score or 0.0) for row in avg_per_student}
        for aid in attended_ids:
            if aid not in student_avgs:
                student_avgs[aid] = 0.0
        if str(student_id) not in student_avgs:
            student_avgs[str(student_id)] = avg_eng

        class_size = max(1, len(student_avgs))
        rank = 1 + sum(1 for score in student_avgs.values() if score > avg_eng and str(student_id) != list(student_avgs.keys())[list(student_avgs.values()).index(score)])

        # Calcul propre du rang : compte les étudiants avec un meilleur score
        rank = 1
        for sid_key, other_avg in student_avgs.items():
            if sid_key != str(student_id) and other_avg > avg_eng:
                rank += 1

    else:
        # ── Ranking global dans la classe : UNE requête SQL agrégée ────────
        class_id = current_user.class_id if current_user else None
        student_filter = (
            (User.role == "student") & (User.class_id == class_id)
            if class_id else (User.role == "student")
        )
        class_student_ids = [
            str(u.id) for u in db.query(User.id).filter(student_filter).all()
        ]
        class_size = max(1, len(class_student_ids))

        if class_student_ids:
            avg_per_student_global = (
                db.query(
                    EngagementRecord.student_id,
                    sql_func.avg(EngagementRecord.engagement_score).label("avg_score"),
                )
                .filter(EngagementRecord.student_id.in_(class_student_ids))
                .group_by(EngagementRecord.student_id)
                .all()
            )
            rank = 1
            for row in avg_per_student_global:
                if str(row.student_id) != str(student_id) and float(row.avg_score or 0.0) > avg_eng:
                    rank += 1
        else:
            rank = 1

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

    Optimisation : le classement des étudiants est calculé via une requête SQL
    agrégée unique (GROUP BY student_id) — pas de boucle N+1 sur les utilisateurs.
    """
    from sqlalchemy import func as sql_func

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

    # Moyenne par séance (6 dernières) — agrégation en mémoire
    sessions_dict: Dict[str, list] = {}
    for r in reversed(records):
        sid = f"S{str(r.session_id)[:4]}"
        sessions_dict.setdefault(sid, []).append(r.engagement_score)

    sessions = [
        {"session": k, "moyenne": round(sum(v) / len(v), 1)}
        for k, v in list(sessions_dict.items())[-6:]
    ]

    # ── Classement étudiants : UNE seule requête SQL agrégée ────────────────
    # Remplace la boucle N+1 (une requête User par étudiant)
    student_ids_in_records = list({r.student_id for r in records})

    avg_per_student = (
        db.query(
            EngagementRecord.student_id,
            sql_func.avg(EngagementRecord.engagement_score).label("avg_score"),
        )
        .filter(EngagementRecord.student_id.in_(student_ids_in_records))
        .group_by(EngagementRecord.student_id)
        .all()
    )

    # Charger les noms en UNE requête
    users_map = {
        str(u.id): u.full_name
        for u in db.query(User.id, User.full_name)
        .filter(User.id.in_(student_ids_in_records))
        .all()
    }

    ranking = [
        {
            "name": users_map.get(str(row.student_id), f"Étudiant {str(row.student_id)[:4]}"),
            "score": round(float(row.avg_score or 0.0), 1),
        }
        for row in avg_per_student
    ]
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

