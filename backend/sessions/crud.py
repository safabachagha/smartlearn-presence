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
        course_id=session_in.course_id if session_in.course_id else None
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

def get_teacher_sessions(db: Session, teacher_id: UUID) -> list[SessionModel]:
    """
    Récupère l'historique de toutes les séances d'un enseignant, 
    triées de la plus récente à la plus ancienne.
    """
    return db.query(SessionModel).filter(
        SessionModel.teacher_id == teacher_id
    ).order_by(SessionModel.created_at.desc()).all()

def get_session_by_id(db: Session, session_id: UUID) -> SessionModel | None:
    """
    Récupère les détails d'une séance spécifique par son identifiant unique.
    """
    return db.query(SessionModel).filter(SessionModel.id == session_id).first()

def get_active_sessions(db: Session) -> list[SessionModel]:
    """
    Récupère toutes les séances actuellement actives.
    Utilisé par les étudiants pour voir les séances disponibles à rejoindre.
    """
    return db.query(SessionModel).filter(
        SessionModel.status == "active"
    ).all()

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
