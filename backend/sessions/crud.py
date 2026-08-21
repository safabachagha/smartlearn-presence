from sqlalchemy.orm import Session
from uuid import UUID
from datetime import datetime
from typing import Optional
from backend.models.session import Session as SessionModel
from backend.sessions.schemas import SessionCreate

def create_session(db: Session, teacher_id: UUID, session_in: SessionCreate) -> SessionModel:
    """
    Crée une nouvelle séance de cours avec le statut initial 'pending'.
    Seul un enseignant peut créer une séance.
    La séance est liée à un cours (course_id) dans la hiérarchie Classe > Cours > Séance.
    """
    db_session = SessionModel(
        teacher_id=teacher_id,
        title=session_in.title,
        status="pending",
        course_id=session_in.course_id if session_in.course_id else None,
        teams_url=session_in.teams_url if getattr(session_in, 'teams_url', None) else None
    )
    db.add(db_session)
    db.commit()
    db.refresh(db_session)
    return db_session

def start_session(db: Session, session_id: UUID, teacher_id: UUID) -> SessionModel | None:
    """
    Lance une séance (status : pending -> active).
    Vérifie que l'enseignant est bien le propriétaire de la séance.
    """
    db_session = db.query(SessionModel).filter(
        SessionModel.id == session_id,
        SessionModel.teacher_id == teacher_id
    ).first()

    if not db_session:
        return None

    db_session.status = "active"
    db_session.started_at = datetime.utcnow()
    db.commit()
    db.refresh(db_session)
    return db_session

def end_session(db: Session, session_id: UUID, teacher_id: UUID) -> SessionModel | None:
    """
    Arrête une séance (status : active -> ended).
    Vérifie que l'enseignant est bien le propriétaire de la séance.
    """
    db_session = db.query(SessionModel).filter(
        SessionModel.id == session_id,
        SessionModel.teacher_id == teacher_id
    ).first()

    if not db_session:
        return None

    db_session.status = "ended"
    db_session.ended_at = datetime.utcnow()
    db.commit()
    db.refresh(db_session)
    return db_session

def get_teacher_sessions(db: Session, teacher_id: UUID, skip: int = 0, limit: int = 50) -> list[SessionModel]:
    """
    Récupère les séances d'un enseignant avec pagination.
    skip  : offset (nombre d'éléments à sauter)
    limit : taille de la page (max 200)
    """
    return (
        db.query(SessionModel)
        .filter(SessionModel.teacher_id == teacher_id)
        .order_by(SessionModel.created_at.desc())
        .offset(skip)
        .limit(min(limit, 200))
        .all()
    )


def count_teacher_sessions(db: Session, teacher_id: UUID) -> int:
    """Retourne le nombre total de séances d'un enseignant (pour la pagination frontend)."""
    return db.query(SessionModel).filter(SessionModel.teacher_id == teacher_id).count()

def get_session_by_id(db: Session, session_id: UUID) -> SessionModel | None:
    """
    Récupère les détails d'une séance spécifique par son identifiant unique.
    """
    return db.query(SessionModel).filter(SessionModel.id == session_id).first()

def get_active_sessions(db: Session, class_id: Optional[UUID] = None) -> list[SessionModel]:
    """
    Récupère les séances actives accessibles à la classe de l'étudiant.
    Si class_id est fourni, filtre strictement par les cours assignés à cette classe.
    """
    query = db.query(SessionModel).filter(SessionModel.status == "active")
    if class_id is not None:
        from backend.models.course import Course
        query = query.join(Course, SessionModel.course_id == Course.id).filter(Course.class_id == class_id)
    return query.all()

def update_session_pdf(
    db: Session,
    session_id: UUID,
    pdf_filename: str,
    pdf_stored_path: str,
    pdf_chunks_count: int,
    chroma_session_tag: Optional[str] = None
) -> SessionModel | None:
    """
    Met à jour les métadonnées PDF d'une séance après upload et ingestion RAG.
    """
    db_session = db.query(SessionModel).filter(SessionModel.id == session_id).first()
    if not db_session:
        return None

    db_session.pdf_filename = pdf_filename
    db_session.pdf_stored_path = pdf_stored_path
    db_session.pdf_chunks_count = pdf_chunks_count
    db_session.pdf_uploaded_at = datetime.utcnow()
    if chroma_session_tag:
        db_session.chroma_session_tag = chroma_session_tag
    db.commit()
    db.refresh(db_session)
    return db_session


def close_stale_sessions(db: Session, max_inactive_minutes: int = 120) -> int:
    """
    Ferme automatiquement les séances actives orphelines (ex: coupure électrique serveur).
    Si started_at est antérieur à max_inactive_minutes et status='active'.
    """
    from datetime import timedelta
    cutoff = datetime.utcnow() - timedelta(minutes=max_inactive_minutes)
    stale = db.query(SessionModel).filter(
        SessionModel.status == "active",
        SessionModel.started_at < cutoff
    ).all()
    count = len(stale)
    for s in stale:
        s.status = "ended"
        s.ended_at = datetime.utcnow()
    if count > 0:
        db.commit()
    return count
