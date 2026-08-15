from sqlalchemy.orm import Session
from uuid import UUID
from typing import List, Optional
from backend.models.course import Course
from backend.models.class_ import Class_
from backend.models.session import Session as SessionModel


def create_course(db: Session, title: str, class_id: UUID, teacher_id: Optional[UUID] = None, description: Optional[str] = None) -> Course:
    """Crée un nouveau cours rattaché à une classe et un enseignant."""
    db_course = Course(
        title=title,
        description=description,
        class_id=class_id,
        teacher_id=teacher_id
    )
    db.add(db_course)
    db.commit()
    db.refresh(db_course)
    return db_course


def get_courses_by_class(db: Session, class_id: UUID) -> List[Course]:
    """Récupère tous les cours d'une classe."""
    return (
        db.query(Course)
        .filter(Course.class_id == class_id)
        .order_by(Course.created_at.desc())
        .all()
    )


def get_course_by_id(db: Session, course_id: UUID) -> Optional[Course]:
    """Récupère un cours par son ID."""
    return db.query(Course).filter(Course.id == course_id).first()


def get_course_sessions(db: Session, course_id: UUID) -> List[SessionModel]:
    """Récupère toutes les séances d'un cours, triées de la plus récente à la plus ancienne."""
    return (
        db.query(SessionModel)
        .filter(SessionModel.course_id == course_id)
        .order_by(SessionModel.created_at.desc())
        .all()
    )


def get_teacher_all_courses(db: Session, teacher_id: UUID) -> List[Course]:
    """Récupère tous les cours attribués à l'enseignant ou rattachés à ses classes."""
    from sqlalchemy import or_
    return (
        db.query(Course)
        .join(Class_, Course.class_id == Class_.id)
        .filter(or_(Course.teacher_id == teacher_id, Class_.teacher_id == teacher_id))
        .order_by(Course.created_at.desc())
        .all()
    )


def delete_course(db: Session, course_id: UUID) -> bool:
    """Supprime un cours."""
    db_course = db.query(Course).filter(Course.id == course_id).first()
    if not db_course:
        return False
    db.delete(db_course)
    db.commit()
    return True
