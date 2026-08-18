from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from uuid import UUID
from typing import List, Optional

from backend.config.database import get_db
from backend.auth.dependencies import get_current_teacher
from backend.models.user import User
from backend.models.class_ import Class_
from backend.courses import crud, schemas

router = APIRouter(prefix="/courses", tags=["Cours"])


@router.get("/", response_model=List[schemas.CourseResponse])
def list_courses(
    class_id: Optional[UUID] = None,
    db: Session = Depends(get_db),
    current_teacher: User = Depends(get_current_teacher)
):
    """
    [ENSEIGNANT / ADMIN] Récupère la liste des cours.
    Optimisé : le compte de séances est calculé via SQL agrégé (évite N+1).
    """
    from sqlalchemy import func as sql_func
    from backend.models.session import Session as SessionModel

    if class_id:
        if current_teacher.role != "admin":
            db_class = db.query(Class_).filter(Class_.id == class_id).first()
            if not db_class:
                raise HTTPException(status_code=404, detail="Classe introuvable.")
        courses = crud.get_courses_by_class(db=db, class_id=class_id)
    else:
        if current_teacher.role == "admin":
            courses = db.query(crud.Course).order_by(crud.Course.created_at.desc()).all()
        else:
            courses = crud.get_teacher_all_courses(db=db, teacher_id=current_teacher.id)

    if not courses:
        return []

    # Compte des séances en UNE seule requête agrégée
    course_ids = [c.id for c in courses]
    session_counts = dict(
        db.query(SessionModel.course_id, sql_func.count(SessionModel.id))
        .filter(SessionModel.course_id.in_(course_ids))
        .group_by(SessionModel.course_id)
        .all()
    )

    return [
        schemas.CourseResponse(
            id=c.id,
            title=c.title,
            description=c.description,
            class_id=c.class_id,
            teacher_id=c.teacher_id,
            teacher_name=c.teacher.full_name if c.teacher else None,
            created_at=c.created_at,
            session_count=session_counts.get(c.id, 0),
        )
        for c in courses
    ]


@router.post("/", response_model=schemas.CourseResponse, status_code=status.HTTP_201_CREATED)
def create_course(
    course_in: schemas.CourseCreate,
    db: Session = Depends(get_db),
    current_teacher: User = Depends(get_current_teacher)
):
    """[ENSEIGNANT / ADMIN] Crée un nouveau cours pour une classe avec un enseignant attribué."""
    db_class = db.query(Class_).filter(Class_.id == course_in.class_id).first()
    if not db_class:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Classe introuvable."
        )

    assigned_teacher_id = course_in.teacher_id or current_teacher.id

    db_course = crud.create_course(
        db=db,
        title=course_in.title,
        description=course_in.description,
        class_id=course_in.class_id,
        teacher_id=assigned_teacher_id
    )
    return schemas.CourseResponse(
        id=db_course.id,
        title=db_course.title,
        description=db_course.description,
        class_id=db_course.class_id,
        teacher_id=db_course.teacher_id,
        teacher_name=db_course.teacher.full_name if db_course.teacher else None,
        created_at=db_course.created_at,
        session_count=0
    )


@router.get("/{course_id}", response_model=schemas.CourseDetailResponse)
def get_course_detail(
    course_id: UUID,
    db: Session = Depends(get_db),
    current_teacher: User = Depends(get_current_teacher)
):
    """[ENSEIGNANT / ADMIN] Récupère le détail d'un cours avec ses séances."""
    db_course = crud.get_course_by_id(db=db, course_id=course_id)
    if not db_course:
        raise HTTPException(status_code=404, detail="Cours introuvable.")

    sessions = crud.get_course_sessions(db=db, course_id=course_id)
    return schemas.CourseDetailResponse(
        id=db_course.id,
        title=db_course.title,
        description=db_course.description,
        class_id=db_course.class_id,
        teacher_id=db_course.teacher_id,
        teacher_name=db_course.teacher.full_name if db_course.teacher else None,
        created_at=db_course.created_at,
        session_count=len(sessions),
        sessions=[
            schemas.SessionBrief(
                id=s.id,
                title=s.title,
                status=s.status,
                started_at=s.started_at,
                ended_at=s.ended_at,
                created_at=s.created_at,
                pdf_chunks_count=s.pdf_chunks_count or 0,
            ) for s in sessions
        ]
    )


@router.get("/{course_id}/sessions", response_model=List[schemas.SessionBrief])
def list_course_sessions(
    course_id: UUID,
    db: Session = Depends(get_db),
    current_teacher: User = Depends(get_current_teacher)
):
    """[ENSEIGNANT] Récupère la liste des séances d'un cours."""
    db_course = crud.get_course_by_id(db=db, course_id=course_id)
    if not db_course:
        raise HTTPException(status_code=404, detail="Cours introuvable.")

    sessions = crud.get_course_sessions(db=db, course_id=course_id)
    return [
        schemas.SessionBrief(
            id=s.id,
            title=s.title,
            status=s.status,
            started_at=s.started_at,
            ended_at=s.ended_at,
            created_at=s.created_at,
            pdf_chunks_count=s.pdf_chunks_count or 0,
        ) for s in sessions
    ]


@router.delete("/{course_id}", status_code=status.HTTP_200_OK)
def delete_course(
    course_id: UUID,
    db: Session = Depends(get_db),
    current_teacher: User = Depends(get_current_teacher)
):
    """[ENSEIGNANT/ADMIN] Supprime un cours."""
    db_course = crud.get_course_by_id(db=db, course_id=course_id)
    if not db_course:
        raise HTTPException(status_code=404, detail="Cours introuvable.")
    success = crud.delete_course(db=db, course_id=course_id)
    if not success:
        raise HTTPException(status_code=400, detail="Impossible de supprimer le cours.")
    return {"success": True, "message": f"Cours supprimé avec succès."}


@router.patch("/{course_id}", response_model=schemas.CourseResponse)
def update_course(
    course_id: UUID,
    course_in: schemas.CourseUpdate,
    db: Session = Depends(get_db),
    current_teacher: User = Depends(get_current_teacher)
):
    """[ENSEIGNANT/ADMIN] Modifie le titre et/ou la description d'un cours."""
    db_course = crud.get_course_by_id(db=db, course_id=course_id)
    if not db_course:
        raise HTTPException(status_code=404, detail="Cours introuvable.")

    if course_in.title is not None:
        db_course.title = course_in.title
    if course_in.description is not None:
        db_course.description = course_in.description

    db.commit()
    db.refresh(db_course)

    return schemas.CourseResponse(
        id=db_course.id,
        title=db_course.title,
        description=db_course.description,
        class_id=db_course.class_id,
        teacher_id=db_course.teacher_id,
        teacher_name=db_course.teacher.full_name if db_course.teacher else None,
        created_at=db_course.created_at,
        session_count=0
    )
