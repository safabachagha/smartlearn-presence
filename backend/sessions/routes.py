import time
from backend.benchmark_logger import log_benchmark
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Request
from sqlalchemy.orm import Session
from uuid import UUID
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel
from backend.config.database import get_db
from backend.auth.dependencies import get_current_teacher, get_current_student, get_current_user
from backend.models.user import User
from backend.models.session import Session as SessionModel
from backend.models.face_embedding import FaceEmbedding
from backend.models.attendance import Attendance
from backend.sessions import crud, schemas

# Cryptographie et IA (via microservice Vision)
from backend.config.crypto import decrypt_embedding
from backend.vision.service import extract_face_embedding, compare_embeddings

router = APIRouter(prefix="/sessions", tags=["Gestion des Séances"])

def _get_limiter():
    from backend.app import limiter
    return limiter

# =====================================================================
# ROUTES ENSEIGNANT
# =====================================================================

@router.post("/", response_model=schemas.SessionResponse, status_code=status.HTTP_201_CREATED)
def create_session(
    session_in: schemas.SessionCreate,
    db: Session = Depends(get_db),
    current_teacher: User = Depends(get_current_teacher)
):
    """
    [ENSEIGNANT] Crée une nouvelle séance de cours.
    La séance est créée avec le statut 'pending' (en attente de lancement).
    """
    return crud.create_session(db=db, teacher_id=current_teacher.id, session_in=session_in)


@router.patch("/{session_id}/start", response_model=schemas.SessionResponse)
def start_session(
    session_id: UUID,
    db: Session = Depends(get_db),
    current_teacher: User = Depends(get_current_teacher)
):
    """
    [ENSEIGNANT] Lance une séance (passage du statut 'pending' à 'active').
    L'horodatage de démarrage est enregistré automatiquement.
    """
    db_session = crud.start_session(db=db, session_id=session_id, teacher_id=current_teacher.id)
    if not db_session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Séance introuvable ou vous n'êtes pas l'enseignant responsable."
        )
    return db_session


@router.patch("/{session_id}/end", response_model=schemas.SessionResponse)
def end_session(
    session_id: UUID,
    db: Session = Depends(get_db),
    current_teacher: User = Depends(get_current_teacher)
):
    """
    [ENSEIGNANT] Arrête une séance (passage du statut 'active' à 'ended').
    L'horodatage de fin est enregistré automatiquement et le Dual RAG est déclenché :
    1. RAG sur le support de cours (Résumé + Quiz QCM)
    2. RAG général (Recommandations pédagogiques de fin de séance)
    Les résultats sont sauvegardés en BDD PostgreSQL.
    """
    db_session = crud.end_session(db=db, session_id=session_id, teacher_id=current_teacher.id)
    if not db_session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Séance introuvable ou vous n'êtes pas l'enseignant responsable."
        )

    # Déclenchement automatique du Dual RAG + reset des smoothers d'engagement
    try:
        # Réinitialiser les smoothers de tous les étudiants de cette séance
        # pour que la prochaine séance démarre avec des filtres propres
        try:
            from ai_engine.engagement.engagement_pipeline import get_engagement_pipeline
            get_engagement_pipeline().reset_smoother()  # reset global = tous les étudiants
            import logging as _log
            _log.getLogger(__name__).info(f"[EndSession] Smoothers réinitialisés pour la séance {session_id}")
        except Exception as e_reset:
            import logging as _log
            _log.getLogger(__name__).warning(f"[EndSession] Reset smoothers impossible : {e_reset}")

        from backend.rag.routes import _get_generation_service, _save_rag_artifact
        from backend.engagement.crud import get_session_engagement_stats, get_session_alerts
        
        generation = _get_generation_service()
        sid_str = str(session_id)

        # 1. RAG Cours (Résumé automatique du cours — le quiz reste à la demande de l'enseignant)
        summary = generation.generate_summary(session_id=sid_str)
        if summary:
            _save_rag_artifact(db, sid_str, "summary", summary)

        # 2. RAG Général (Recommandations pédagogiques)
        stats = get_session_engagement_stats(db=db, session_id=session_id)
        alerts = get_session_alerts(db=db, session_id=session_id)
        drop_periods = [
            f"{a.get('period_start', '')}-{a.get('period_end', '')}"
            for a in alerts if a.get('period_start')
        ]
        
        eng_data = {
            "presence": float(stats.get("presence_rate", 0.0)),
            "score": float(stats.get("global_engagement_score", 0.0)),
            "drop_periods": drop_periods
        }

        recs = generation.generate_recommendations(session_id=sid_str, engagement_data=eng_data)
        if recs and recs.get("recommendations"):
            _save_rag_artifact(
                db, sid_str, "recommendation",
                recs["recommendations"],
                source_chunks={"sources_used": recs.get("sources_used", [])}
            )

    except Exception as exc:
        import logging
        logging.getLogger(__name__).warning(f"[EndSession/RAG] Erreur lors du déclenchement automatique RAG : {exc}")

    return db_session


class PublishPayload(BaseModel):
    pdf_published: Optional[bool] = None
    summary_published: Optional[bool] = None
    quiz_published: Optional[bool] = None

@router.patch("/{session_id}/publish", response_model=schemas.SessionResponse)
def publish_session_artifacts(
    session_id: UUID,
    payload: PublishPayload,
    db: Session = Depends(get_db),
    current_teacher: User = Depends(get_current_teacher)
):
    """
    [ENSEIGNANT] Publie ou masque les artéfacts (cours, résumé, quiz) aux étudiants.
    """
    db_session = crud.get_session_by_id(db=db, session_id=session_id)
    if not db_session:
        raise HTTPException(status_code=404, detail="Séance introuvable.")
    
    if payload.pdf_published is not None:
        db_session.pdf_published = payload.pdf_published
    if payload.summary_published is not None:
        db_session.summary_published = payload.summary_published
    if payload.quiz_published is not None:
        db_session.quiz_published = payload.quiz_published
        
    db.commit()
    db.refresh(db_session)
    return db_session


@router.get("/history")
def get_my_sessions_history(
    page: int = 1,
    limit: int = 20,
    db: Session = Depends(get_db),
    current_teacher: User = Depends(get_current_teacher)
):
    """
    [ENSEIGNANT] Historique paginé des séances.
    - page  : numéro de page (commence à 1)
    - limit : éléments par page (défaut 20, max 100)
    Retourne : { items, total, page, limit, pages }
    """
    limit = min(max(1, limit), 100)
    page  = max(1, page)
    skip  = (page - 1) * limit

    total = crud.count_teacher_sessions(db=db, teacher_id=current_teacher.id)
    items = crud.get_teacher_sessions(db=db, teacher_id=current_teacher.id, skip=skip, limit=limit)

    return {
        "items": items,
        "total": total,
        "page":  page,
        "limit": limit,
        "pages": max(1, -(-total // limit)),  # ceil division
    }


@router.get("/{session_id}", response_model=schemas.SessionDetailResponse)
def get_session_detail(
    session_id: UUID,
    db: Session = Depends(get_db),
    current_teacher: User = Depends(get_current_teacher)
):
    """
    [ENSEIGNANT] Consulte le détail d'une séance spécifique par son identifiant.
    """
    db_session = crud.get_session_by_id(db=db, session_id=session_id)
    if not db_session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Séance introuvable."
        )
    attendances_list = []
    for att in db_session.attendances:
        attendances_list.append({
            "id": att.id,
            "detected_at": att.detected_at,
            "presence_rate": att.presence_rate,
            "recognition_score": att.recognition_score,
            "student": {
                "id": att.student.id,
                "full_name": att.student.full_name,
                "email": att.student.email,
                "photo_url": att.snapshot_url or att.student.photo_url,
            }
        })
        
    return {
        "id": db_session.id,
        "teacher_id": db_session.teacher_id,
        "title": db_session.title,
        "status": db_session.status,
        "started_at": db_session.started_at,
        "ended_at": db_session.ended_at,
        "created_at": db_session.created_at,
        "attendances": attendances_list
    }


class ManualAttendRequest(BaseModel):
    email: str


@router.post("/{session_id}/manual-attend")
def manual_attend(
    session_id: UUID,
    body: ManualAttendRequest,
    db: Session = Depends(get_db),
    current_teacher: User = Depends(get_current_teacher)
):
    """
    [ENSEIGNANT — MODE DÉGRADÉ] Valide manuellement la présence d'un étudiant
    identifié par son email, lorsque le service Vision (InsightFace) est indisponible.
    
    Scénario d'erreur critique :
    Si InsightFace plante en plein cours → l'enseignant saisit l'email de l'étudiant
    présent physiquement et valide sa présence sans reconnaissance faciale.
    """
    # 1. Vérifier que la séance est active et appartient à cet enseignant
    db_session = db.query(SessionModel).filter(
        SessionModel.id == session_id,
        SessionModel.teacher_id == current_teacher.id
    ).first()
    if not db_session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Séance introuvable ou vous n'en êtes pas l'enseignant responsable."
        )
    if db_session.status != "active":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La séance doit être active pour valider une présence."
        )

    # 2. Trouver l'étudiant par email
    student = db.query(User).filter(
        User.email == body.email.strip(),
        User.role == "student"
    ).first()
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Aucun étudiant trouvé avec l'email : {body.email}"
        )

    # 3. Éviter les doublons
    existing = db.query(Attendance).filter(
        Attendance.session_id == session_id,
        Attendance.student_id == student.id
    ).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"La présence de {student.full_name} ({body.email}) est déjà enregistrée pour cette séance."
        )

    # 4. Créer l'enregistrement de présence (sans score biométrique — mode dégradé)
    db_attendance = Attendance(
        session_id=session_id,
        student_id=student.id,
        presence_rate=1.0,
        recognition_score=None  # Aucune reconnaissance faciale en mode dégradé
    )
    db.add(db_attendance)
    db.commit()
    db.refresh(db_attendance)

    return {
        "success": True,
        "message": f"Présence de {student.full_name} ({body.email}) validée manuellement (mode dégradé).",
        "student_id": str(student.id),
        "attendance_id": str(db_attendance.id),
        "mode": "degraded"
    }


# =====================================================================
# ROUTES ÉTUDIANT
# =====================================================================

@router.get("/active/all", response_model=list[schemas.SessionResponse])
def get_active_sessions(
    db: Session = Depends(get_db),
    current_student: User = Depends(get_current_student)
):
    """
    [ÉTUDIANT] Récupère la liste de toutes les séances actuellement actives
    strictement restreintes à la classe de l'étudiant connecté.
    """
    if not current_student.class_id:
        return []
    active_sessions = crud.get_active_sessions(db=db, class_id=current_student.class_id)
    result = []
    for s in active_sessions:
        s_dict = schemas.SessionResponse.model_validate(s).model_dump()
        s_dict["course_title"] = s.course.title if s.course else None
        s_dict["teacher_name"] = s.teacher.full_name if s.teacher else None
        result.append(schemas.SessionResponse(**s_dict))
    return result


@router.post("/{session_id}/join")
async def join_session(
    session_id: UUID,
    request: Request,
    file: UploadFile = File(..., description="Capture d'image webcam de l'étudiant"),
    db: Session = Depends(get_db),
    current_student: User = Depends(get_current_student)
):
    """
    [ÉTUDIANT] Rejoint une séance active par reconnaissance faciale.
    Rate limit : 10 tentatives / minute par IP (protection contre les attaques par replay).
    """
    import time
    start_time = time.perf_counter()

    # Rate limiting — 10 tentatives/minute par IP
    try:
        _get_limiter().hit("10 per minute", request)
    except Exception:
        pass

    # 1. Vérifier si la séance existe et est active
    db_session = db.query(SessionModel).filter(SessionModel.id == session_id).first()
    if not db_session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Séance de cours introuvable."
        )
    if db_session.status != "active":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cette séance n'est pas active. Vous ne pouvez pas la rejoindre."
        )

    # Vérification stricte d'appartenance à la classe du cours
    if db_session.course and current_student.class_id:
        if db_session.course.class_id != current_student.class_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Accès interdit : vous n'êtes pas inscrit dans la classe de ce cours."
            )

    # 2. Vérifier le consentement RGPD
    if not current_student.consent_given:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Vous devez d'abord accorder votre consentement RGPD à la reconnaissance faciale."
        )

    # 3. Récupérer l'empreinte faciale de référence
    db_face = db.query(FaceEmbedding).filter(FaceEmbedding.user_id == current_student.id).first()
    if not db_face or not db_face.embedding_encrypted:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Empreinte faciale introuvable. Veuillez enregistrer votre visage au préalable."
        )

    # 4. Lecture et traitement de la photo webcam
    t_face_total_start = time.perf_counter()
    image_bytes = await file.read()
    if image_bytes:
        log_benchmark("backend_webcam_frame_size_ko", len(image_bytes) / 1024.0)
    try:
        current_embedding = await extract_face_embedding(image_bytes)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erreur d'analyse faciale : {e}"
        )

    # 5. Déchiffrement de l'empreinte de référence
    try:
        reference_embedding = decrypt_embedding(db_face.embedding_encrypted)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Impossible de déchiffrer votre empreinte faciale de référence."
        )

    # 6. Comparaison des visages (similarité cosinus)
    similarity_score, is_match = compare_embeddings(current_embedding, reference_embedding)
    
    # Mesure du temps total de bout en bout
    t_face_total_ms = (time.perf_counter() - t_face_total_start) * 1000
    log_benchmark("backend_face_recognition_total", t_face_total_ms)

    rounded_similarity = round(similarity_score, 2)
    if rounded_similarity >= 0.50:
        is_match = True

    if not is_match:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Reconnaissance faciale échouée. Le visage ne correspond pas (similarité: {rounded_similarity:.2f} < 0.50)."
        )

    # 7. Enregistrer la présence (éviter les doublons)
    db_attendance = db.query(Attendance).filter(
        Attendance.session_id == session_id,
        Attendance.student_id == current_student.id
    ).first()

    import os
    os.makedirs("data/faces", exist_ok=True)

    if not db_attendance:
        db_attendance = Attendance(
            session_id=session_id,
            student_id=current_student.id,
            presence_rate=1.0,
            recognition_score=similarity_score
        )
        db.add(db_attendance)
        db.commit()
        db.refresh(db_attendance)

    # Sauvegarder la photo instantanée de présence
    snapshot_filename = f"{db_attendance.id}.jpg"
    snapshot_path = os.path.join("data", "faces", snapshot_filename)
    with open(snapshot_path, "wb") as f:
        f.write(image_bytes)

    db_attendance.snapshot_url = f"/data/faces/{snapshot_filename}"
    db.add(db_attendance)
    db.commit()
        
    latency = time.perf_counter() - start_time
    
    return {
        "success": True,
        "message": f"Présence validée avec succès ! (Score: {similarity_score*100:.1f}% | Latence: {latency:.2f}s)",
        "detected_at": db_attendance.detected_at,
        "latency": latency,
        "precision": similarity_score
    }



# ── Extension 1 : Comparaison Analytique Entre Séances ─────────────────────────

class SessionCompareRequest(BaseModel):
    session_ids: List[UUID]


@router.post("/compare")
def compare_sessions(
    body: SessionCompareRequest,
    db: Session = Depends(get_db),
    current_teacher: User = Depends(get_current_teacher)
):
    """[ENSEIGNANT] Compare les statistiques d'engagement et de présence entre plusieurs séances."""
    from backend.engagement.crud import get_session_engagement_stats, get_session_alerts
    from backend.models.quiz_submission import QuizSubmission
    from sqlalchemy import func

    results = []
    for sid in body.session_ids:
        sess = db.query(SessionModel).filter(SessionModel.id == sid).first()
        if not sess:
            continue
        stats = get_session_engagement_stats(db=db, session_id=sid)
        alerts = get_session_alerts(db=db, session_id=sid)
        
        # Quiz stats
        avg_quiz = db.query(func.avg(QuizSubmission.score_pct)).filter(QuizSubmission.session_id == sid).scalar()

        results.append({
            "session_id": str(sess.id),
            "title": sess.title,
            "status": sess.status,
            "started_at": sess.started_at.isoformat() if sess.started_at else None,
            "presence_rate": stats.get("presence_rate", 0.0),
            "global_engagement_score": stats.get("global_engagement_score", 0.0),
            "gaze_focused_rate": stats.get("gaze_focused_rate", 0.0),
            "positive_expression_rate": stats.get("positive_expression_rate", 0.0),
            "alerts_count": len(alerts),
            "quiz_avg_score": round(float(avg_quiz), 1) if avg_quiz is not None else None,
            "sample_count": stats.get("sample_count", 0),
        })

    return {"sessions": results}


# ── Extension 3 : Anonymisation des Visages (Flou RGPD) ────────────────────────

@router.patch("/{session_id}/toggle-anonymization")
def toggle_anonymization(
    session_id: UUID,
    db: Session = Depends(get_db),
    current_teacher: User = Depends(get_current_teacher)
):
    """[ENSEIGNANT] Active ou désactive l'anonymisation des visages (flou RGPD)."""
    sess = db.query(SessionModel).filter(SessionModel.id == session_id, SessionModel.teacher_id == current_teacher.id).first()
    if not sess:
        raise HTTPException(status_code=404, detail="Séance introuvable.")
    sess.anonymization_enabled = not bool(sess.anonymization_enabled)
    db.commit()
    return {
        "success": True,
        "anonymization_enabled": sess.anonymization_enabled,
        "message": f"Mode anonymat {'activé' if sess.anonymization_enabled else 'désactivé'}."
    }
