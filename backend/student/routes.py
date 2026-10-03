from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from uuid import UUID
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime

from backend.config.database import get_db
from backend.auth.dependencies import get_current_student
from backend.models.user import User
from backend.models.session import Session as SessionModel
from backend.models.course import Course
from backend.models.class_ import Class_
from backend.models.recommendations import Recommendation
from backend.models.engagement import EngagementRecord

router = APIRouter(prefix="/student", tags=["Espace Étudiant"])


# ── Schémas de réponse ─────────────────────────────────────────────────────────

from pydantic import BaseModel, ConfigDict

class StudentCourseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    description: Optional[str] = None
    class_name: Optional[str] = None
    class_level: Optional[str] = None
    teacher_name: Optional[str] = None
    session_count: int = 0
    active_session_id: Optional[UUID] = None


class StudentSessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    status: str
    course_id: Optional[UUID] = None
    course_title: Optional[str] = None
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    created_at: datetime
    has_summary: bool = False
    has_quiz: bool = False
    pdf_chunks_count: int = 0
    teams_url: Optional[str] = None


class StudentSessionDetailResponse(StudentSessionResponse):
    summary: Optional[str] = None
    quiz: Optional[str] = None      # JSON string du quiz
    pdf_filename: Optional[str] = None
    my_engagement: Optional[dict] = None
    is_presence_validated: bool = False
    has_rgpd_consent: bool = False
    has_face_registered: bool = False


# ── Routes ─────────────────────────────────────────────────────────────────────

@router.get("/courses", response_model=List[StudentCourseResponse])
def get_my_courses(
    db: Session = Depends(get_db),
    current_student: User = Depends(get_current_student)
):
    """
    [ÉTUDIANT] Récupère la liste des cours accessibles via la classe de l'étudiant.
    Filtre : users.class_id → classes → courses
    """
    if not current_student.class_id:
        return []  # Étudiant non assigné à une classe

    # Récupérer les cours de la classe de l'étudiant
    courses = (
        db.query(Course)
        .join(Class_, Course.class_id == Class_.id)
        .filter(Course.class_id == current_student.class_id)
        .order_by(Course.created_at.desc())
        .all()
    )

    result = []
    for course in courses:
        # Récupérer la classe
        db_class = db.query(Class_).filter(Class_.id == course.class_id).first()

        # Récupérer les séances du cours
        sessions = (
            db.query(SessionModel)
            .filter(SessionModel.course_id == course.id)
            .all()
        )

        # Chercher l'enseignant depuis les séances (source fiable = qui a créé les séances)
        # Filtré role='teacher' pour exclure les admins
        teacher = None
        session_teacher_id = next((s.teacher_id for s in sessions if s.teacher_id), None)
        if session_teacher_id:
            teacher = db.query(User).filter(
                User.id == session_teacher_id,
                User.role == "teacher"
            ).first()
        # Fallback : teacher_id de la classe, filtré role='teacher'
        if not teacher and db_class and db_class.teacher_id:
            teacher = db.query(User).filter(
                User.id == db_class.teacher_id,
                User.role == "teacher"
            ).first()

        # Chercher une séance active
        active_session = next((s for s in sessions if s.status == "active"), None)

        result.append(StudentCourseResponse(
            id=course.id,
            title=course.title,
            description=course.description,
            class_name=db_class.name if db_class else None,
            class_level=db_class.level if db_class else None,
            teacher_name=teacher.full_name if teacher else None,
            session_count=len(sessions),
            active_session_id=active_session.id if active_session else None,
        ))

    return result


@router.get("/sessions", response_model=List[StudentSessionResponse])
def get_my_sessions(
    db: Session = Depends(get_db),
    current_student: User = Depends(get_current_student)
):
    """
    [ÉTUDIANT] Récupère la liste de toutes les séances des cours de sa classe.
    Optimisé : une seule requête SQL pour les artéfacts RAG (vs N+1 précédent).
    """
    if not current_student.class_id:
        return []

    course_ids = [
        c.id for c in db.query(Course).filter(Course.class_id == current_student.class_id).all()
    ]
    if not course_ids:
        return []

    sessions = (
        db.query(SessionModel)
        .filter(SessionModel.course_id.in_(course_ids))
        .order_by(SessionModel.created_at.desc())
        .all()
    )
    if not sessions:
        return []

    session_ids = [s.id for s in sessions]

    # ── Chargement en batch des artéfacts RAG ─────────────────────────────────
    # Une seule requête pour tous les types (summary + quiz) — plus de N×2 requêtes
    from sqlalchemy import tuple_
    rag_recs = (
        db.query(Recommendation.session_id, Recommendation.type)
        .filter(
            Recommendation.session_id.in_(session_ids),
            Recommendation.type.in_(["summary", "quiz"]),
        )
        .all()
    )
    has_summary_set = {str(r.session_id) for r in rag_recs if r.type == "summary"}
    has_quiz_set    = {str(r.session_id) for r in rag_recs if r.type == "quiz"}

    # ── Chargement en batch des cours ────────────────────────────────────────
    courses_map = {c.id: c for c in db.query(Course).filter(Course.id.in_(course_ids)).all()}

    result = []
    for s in sessions:
        course = courses_map.get(s.course_id) if s.course_id else None
        sid_str = str(s.id)
        result.append(StudentSessionResponse(
            id=s.id,
            title=s.title,
            status=s.status,
            course_id=s.course_id,
            course_title=course.title if course else None,
            started_at=s.started_at,
            ended_at=s.ended_at,
            created_at=s.created_at,
            has_summary=sid_str in has_summary_set,
            has_quiz=sid_str in has_quiz_set,
            pdf_chunks_count=s.pdf_chunks_count or 0,
        ))
    return result


@router.get("/sessions/{session_id}", response_model=StudentSessionDetailResponse)
def get_my_session_detail(
    session_id: UUID,
    db: Session = Depends(get_db),
    current_student: User = Depends(get_current_student)
):
    """
    [ÉTUDIANT] Récupère le détail d'une séance terminée :
    - Résumé du cours (RAG)
    - Quiz QCM (RAG)
    - Mon engagement personnel (métriques individuelles)
    NE retourne PAS les recommandations pédagogiques (réservées à l'enseignant).
    """
    # Récupérer la séance
    db_session = db.query(SessionModel).filter(SessionModel.id == session_id).first()
    if not db_session:
        raise HTTPException(status_code=404, detail="Séance introuvable.")

    # Vérifier que l'étudiant a accès à cette séance (via sa classe)
    if db_session.course_id and current_student.class_id:
        course = db.query(Course).filter(Course.id == db_session.course_id).first()
        if course and course.class_id != current_student.class_id:
            raise HTTPException(status_code=403, detail="Accès refusé à cette séance.")

    # Artéfacts RAG (résumé + quiz uniquement — PAS les recommandations)
    summary_rec = db.query(Recommendation).filter(
        Recommendation.session_id == session_id,
        Recommendation.type == "summary"
    ).order_by(Recommendation.generated_at.desc()).first()

    quiz_rec = db.query(Recommendation).filter(
        Recommendation.session_id == session_id,
        Recommendation.type == "quiz"
    ).order_by(Recommendation.generated_at.desc()).first()

    # Mon engagement personnel
    my_records = (
        db.query(EngagementRecord)
        .filter(
            EngagementRecord.session_id == session_id,
            EngagementRecord.student_id == current_student.id
        )
        .order_by(EngagementRecord.recorded_at)
        .all()
    )

    my_engagement = None
    if my_records:
        from datetime import datetime
        avg_score = sum(r.engagement_score or 0 for r in my_records) / len(my_records)
        # gaze_score et expression_score sont entre 0-1, multiplier par 100 pour avoir des %
        avg_gaze = (sum(r.gaze_score or 0 for r in my_records) / len(my_records)) * 100
        avg_expr = (sum(r.expression_score or 0 for r in my_records) / len(my_records)) * 100
        presence_frames = sum(1 for r in my_records if (r.presence_score or 0) >= 0.5)

        # Calcul dynamique du taux de présence sur la durée réelle de la séance
        start_time = db_session.started_at or db_session.created_at
        end_time = db_session.ended_at or datetime.utcnow()
        total_session_seconds = max(60.0, (end_time - start_time).total_seconds())
        active_present_seconds = presence_frames * 3.0
        
        # Taux de présence effectif réel (borné entre 0% et 100%)
        presence_rate_dynamic = min(100.0, round(100.0 * (active_present_seconds / total_session_seconds), 1))
        present_minutes = max(1, round(active_present_seconds / 60.0))
        total_minutes = max(1, round(total_session_seconds / 60.0))

        timeline = [
            {
                "minute": idx,
                "score": round(r.engagement_score or 0, 1),
                "label": f"{idx} min",
                "has_alert": False,
                "is_critical": (r.engagement_score or 0) < 50,
            }
            for idx, r in enumerate(my_records[-100:])
        ]

        from backend.models.config import Config as ConfigModel
        cfg_obj = db.query(ConfigModel).first()
        my_engagement = {
            "avg_score": round(avg_score, 1),
            "avg_gaze": round(avg_gaze, 1),
            "avg_expression": round(avg_expr, 1),
            "presence_rate": presence_rate_dynamic,
            "present_minutes": present_minutes,
            "total_minutes": total_minutes,
            "total_records": len(my_records),
            "timeline": timeline,
            # Diagnostic CDC (lu dynamiquement depuis CONFIG)
            "presence_target_met": presence_rate_dynamic >= (cfg_obj.target_presence_rate if cfg_obj else 80.0),
            "gaze_target_met": round(avg_gaze, 1) >= (cfg_obj.target_gaze_rate if cfg_obj else 70.0),
            "expression_target_met": round(avg_expr, 1) >= (cfg_obj.target_expression_rate if cfg_obj else 60.0),
            "engagement_target_met": round(avg_score, 1) >= (cfg_obj.target_good_engagement if cfg_obj else 70.0),
            "presence_target": (cfg_obj.target_presence_rate if cfg_obj else 80.0),
            "gaze_target": (cfg_obj.target_gaze_rate if cfg_obj else 70.0),
            "expression_target": (cfg_obj.target_expression_rate if cfg_obj else 60.0),
            "engagement_target": (cfg_obj.target_good_engagement if cfg_obj else 70.0),
        }

    course = db.query(Course).filter(Course.id == db_session.course_id).first() if db_session.course_id else None

    # Vérification statut présence et RGPD de l'étudiant
    from backend.models.attendance import Attendance
    from backend.models.face_embedding import FaceEmbedding

    has_att = db.query(Attendance).filter(
        Attendance.session_id == session_id,
        Attendance.student_id == current_student.id
    ).first() is not None

    has_consent = bool(current_student.consent_given)
    has_face = db.query(FaceEmbedding).filter(FaceEmbedding.user_id == current_student.id).first() is not None

    # L'étudiant n'accède au résumé, quiz et cours QUE SI l'enseignant a cliqué sur le bouton Publier
    is_summary_pub = bool(db_session.summary_published)
    is_quiz_pub = bool(db_session.quiz_published)
    is_pdf_pub = bool(db_session.pdf_published)

    return StudentSessionDetailResponse(
        id=db_session.id,
        title=db_session.title,
        status=db_session.status,
        course_id=db_session.course_id,
        course_title=course.title if course else None,
        started_at=db_session.started_at,
        ended_at=db_session.ended_at,
        created_at=db_session.created_at,
        has_summary=summary_rec is not None and is_summary_pub,
        has_quiz=quiz_rec is not None and is_quiz_pub,
        pdf_chunks_count=db_session.pdf_chunks_count if is_pdf_pub else 0,
        pdf_filename=db_session.pdf_filename if is_pdf_pub else None,
        summary=summary_rec.content if (summary_rec and is_summary_pub) else None,
        quiz=quiz_rec.content if (quiz_rec and is_quiz_pub) else None,
        my_engagement=my_engagement,
        is_presence_validated=has_att,
        has_rgpd_consent=has_consent,
        has_face_registered=has_face,
        teams_url=db_session.teams_url,
    )
