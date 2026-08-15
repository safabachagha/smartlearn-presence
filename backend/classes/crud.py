from sqlalchemy.orm import Session
from uuid import UUID
from typing import List, Optional
from backend.models.class_ import Class_
from backend.models.user import User


def create_class(db: Session, teacher_id: UUID, name: str, level: Optional[str] = None) -> Class_:
    """Crée une nouvelle classe pour un enseignant."""
    db_class = Class_(
        name=name,
        level=level,
        teacher_id=teacher_id
    )
    db.add(db_class)
    db.commit()
    db.refresh(db_class)
    return db_class


def get_teacher_classes(db: Session, teacher_id: Optional[UUID] = None) -> List[Class_]:
    """Récupère toutes les classes d'un enseignant (responsable de classe OU dispensant un cours). Si admin/None, toutes."""
    if not teacher_id:
        return db.query(Class_).order_by(Class_.created_at.desc()).all()

    from backend.models.course import Course
    from sqlalchemy import or_

    return (
        db.query(Class_)
        .outerjoin(Course, Course.class_id == Class_.id)
        .filter(or_(Class_.teacher_id == teacher_id, Course.teacher_id == teacher_id))
        .distinct()
        .order_by(Class_.created_at.desc())
        .all()
    )


def get_class_by_id(db: Session, class_id: UUID, teacher_id: Optional[UUID] = None) -> Optional[Class_]:
    """Récupère une classe par son ID (en vérifiant l'appartenance si teacher_id est fourni)."""
    query = db.query(Class_).filter(Class_.id == class_id)
    if teacher_id:
        from backend.models.course import Course
        from sqlalchemy import or_
        query = query.outerjoin(Course, Course.class_id == Class_.id).filter(
            or_(Class_.teacher_id == teacher_id, Course.teacher_id == teacher_id)
        )
    return query.first()


def update_class(
    db: Session,
    class_id: UUID,
    name: Optional[str] = None,
    level: Optional[str] = None,
    teacher_id: Optional[UUID] = None
) -> Optional[Class_]:
    """Met à jour le nom, le niveau ou l'enseignant responsable d'une classe."""
    db_class = db.query(Class_).filter(Class_.id == class_id).first()
    if not db_class:
        return None
    if name is not None:
        db_class.name = name
    if level is not None:
        db_class.level = level
    if teacher_id is not None:
        db_class.teacher_id = teacher_id
    db.commit()
    db.refresh(db_class)
    return db_class


def get_class_students(db: Session, class_id: UUID) -> List[User]:
    """Récupère la liste des étudiants d'une classe."""
    return (
        db.query(User)
        .filter(User.class_id == class_id, User.role == "student")
        .order_by(User.full_name)
        .all()
    )


def assign_student_to_class(db: Session, student_id: UUID, class_id: UUID) -> Optional[User]:
    """Assigne un étudiant à une classe."""
    student = db.query(User).filter(User.id == student_id, User.role == "student").first()
    if not student:
        return None
    student.class_id = class_id
    db.commit()
    db.refresh(student)
    return student


def remove_student_from_class(db: Session, student_id: UUID) -> Optional[User]:
    """Retire un étudiant de sa classe."""
    student = db.query(User).filter(User.id == student_id, User.role == "student").first()
    if not student:
        return None
    student.class_id = None
    db.commit()
    db.refresh(student)
    return student


def delete_class(db: Session, class_id: UUID) -> bool:
    """Supprime une classe."""
    db_class = db.query(Class_).filter(Class_.id == class_id).first()
    if not db_class:
        return False
    db.delete(db_class)
    db.commit()
    return True
