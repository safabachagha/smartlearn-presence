from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from uuid import UUID
from typing import List

from backend.config.database import get_db
from backend.auth.dependencies import get_current_teacher, get_current_user
from backend.models.user import User
from backend.classes import crud, schemas

router = APIRouter(prefix="/classes", tags=["Classes"])


@router.get("/", response_model=List[schemas.ClassResponse])
def list_classes(
    db: Session = Depends(get_db),
    current_teacher: User = Depends(get_current_teacher)
):
    """
    [ENSEIGNANT] Récupère la liste des classes avec compteurs agrégés.
    Optimisé : student_count et course_count calculés via SQL (évite le chargement mémoire).
    """
    from sqlalchemy import func as sql_func
    from backend.models.user import User as UserModel
    from backend.models.course import Course as CourseModel

    teacher_filter = None if current_teacher.role == "admin" else current_teacher.id
    classes = crud.get_teacher_classes(db=db, teacher_id=teacher_filter)

    if not classes:
        return []

    class_ids = [c.id for c in classes]

    # Compteurs en 2 requêtes agrégées au lieu de charger toutes les relations
    student_counts = dict(
        db.query(UserModel.class_id, sql_func.count(UserModel.id))
        .filter(UserModel.class_id.in_(class_ids), UserModel.role == "student")
        .group_by(UserModel.class_id)
        .all()
    )
    course_counts = dict(
        db.query(CourseModel.class_id, sql_func.count(CourseModel.id))
        .filter(CourseModel.class_id.in_(class_ids))
        .group_by(CourseModel.class_id)
        .all()
    )

    return [
        schemas.ClassResponse(
            id=c.id,
            name=c.name,
            level=c.level,
            teacher_id=c.teacher_id,
            created_at=c.created_at,
            student_count=student_counts.get(c.id, 0),
            course_count=course_counts.get(c.id, 0),
        )
        for c in classes
    ]


@router.post("/", response_model=schemas.ClassResponse, status_code=status.HTTP_201_CREATED)
def create_class(
    class_in: schemas.ClassCreate,
    db: Session = Depends(get_db),
    current_teacher: User = Depends(get_current_teacher)
):
    """[ENSEIGNANT / ADMIN] Crée une nouvelle classe."""
    target_teacher_id = class_in.teacher_id if (class_in.teacher_id and current_teacher.role == "admin") else current_teacher.id
    db_class = crud.create_class(
        db=db,
        teacher_id=target_teacher_id,
        name=class_in.name,
        level=class_in.level
    )
    return schemas.ClassResponse(
        id=db_class.id,
        name=db_class.name,
        level=db_class.level,
        teacher_id=db_class.teacher_id,
        created_at=db_class.created_at,
        student_count=0,
        course_count=0,
    )


@router.patch("/{class_id}", response_model=schemas.ClassResponse)
def update_class(
    class_id: UUID,
    class_update: schemas.ClassUpdate,
    db: Session = Depends(get_db),
    current_teacher: User = Depends(get_current_teacher)
):
    """[ENSEIGNANT / ADMIN] Met à jour une classe (nom, niveau, enseignant responsable)."""
    teacher_filter = None if current_teacher.role == "admin" else current_teacher.id
    db_class = crud.get_class_by_id(db=db, class_id=class_id, teacher_id=teacher_filter)
    if not db_class:
        raise HTTPException(status_code=404, detail="Classe introuvable.")
    updated = crud.update_class(
        db=db,
        class_id=class_id,
        name=class_update.name,
        level=class_update.level,
        teacher_id=class_update.teacher_id
    )
    return schemas.ClassResponse(
        id=updated.id,
        name=updated.name,
        level=updated.level,
        teacher_id=updated.teacher_id,
        created_at=updated.created_at,
        student_count=len(updated.students) if updated.students else 0,
        course_count=len(updated.courses) if updated.courses else 0,
    )


@router.get("/{class_id}", response_model=schemas.ClassDetailResponse)
def get_class_detail(
    class_id: UUID,
    db: Session = Depends(get_db),
    current_teacher: User = Depends(get_current_teacher)
):
    """[ENSEIGNANT / ADMIN] Récupère le détail d'une classe (étudiants inclus)."""
    teacher_filter = None if current_teacher.role == "admin" else current_teacher.id
    db_class = crud.get_class_by_id(db=db, class_id=class_id, teacher_id=teacher_filter)
    if not db_class:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Classe introuvable ou vous n'en êtes pas l'enseignant responsable."
        )
    students = crud.get_class_students(db=db, class_id=class_id)
    courses_list = [
        schemas.CourseBrief(
            id=c.id,
            title=c.title,
            description=c.description,
            teacher_id=c.teacher_id,
            teacher_name=c.teacher.full_name if c.teacher else None
        ) for c in (db_class.courses or [])
    ]
    return schemas.ClassDetailResponse(
        id=db_class.id,
        name=db_class.name,
        level=db_class.level,
        teacher_id=db_class.teacher_id,
        created_at=db_class.created_at,
        student_count=len(students),
        course_count=len(courses_list),
        students=[
            schemas.StudentBrief(
                id=s.id,
                full_name=s.full_name,
                email=s.email,
                photo_url=s.photo_url,
                consent_given=s.consent_given,
                class_id=s.class_id,
            ) for s in students
        ],
        courses=courses_list
    )


@router.get("/{class_id}/students", response_model=List[schemas.StudentBrief])
def list_class_students(
    class_id: UUID,
    db: Session = Depends(get_db),
    current_teacher: User = Depends(get_current_teacher)
):
    """[ENSEIGNANT] Récupère la liste des étudiants d'une classe."""
    teacher_filter = None if current_teacher.role == "admin" else current_teacher.id
    db_class = crud.get_class_by_id(db=db, class_id=class_id, teacher_id=teacher_filter)
    if not db_class:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Classe introuvable."
        )
    students = crud.get_class_students(db=db, class_id=class_id)
    return [
        schemas.StudentBrief(
            id=s.id,
            full_name=s.full_name,
            email=s.email,
            photo_url=s.photo_url,
            consent_given=s.consent_given,
            class_id=s.class_id,
        ) for s in students
    ]


@router.post("/{class_id}/students/{student_id}", status_code=status.HTTP_200_OK)
def assign_student(
    class_id: UUID,
    student_id: UUID,
    db: Session = Depends(get_db),
    current_teacher: User = Depends(get_current_teacher)
):
    """[ENSEIGNANT] Assigne un étudiant à une classe."""
    teacher_filter = None if current_teacher.role == "admin" else current_teacher.id
    db_class = crud.get_class_by_id(db=db, class_id=class_id, teacher_id=teacher_filter)
    if not db_class:
        raise HTTPException(status_code=404, detail="Classe introuvable.")
    student = crud.assign_student_to_class(db=db, student_id=student_id, class_id=class_id)
    if not student:
        raise HTTPException(status_code=404, detail="Étudiant introuvable.")
    return {"success": True, "message": f"{student.full_name} assigné(e) à la classe {db_class.name}."}


@router.delete("/{class_id}/students/{student_id}", status_code=status.HTTP_200_OK)
def remove_student(
    class_id: UUID,
    student_id: UUID,
    db: Session = Depends(get_db),
    current_teacher: User = Depends(get_current_teacher)
):
    """[ENSEIGNANT] Retire un étudiant d'une classe."""
    teacher_filter = None if current_teacher.role == "admin" else current_teacher.id
    db_class = crud.get_class_by_id(db=db, class_id=class_id, teacher_id=teacher_filter)
    if not db_class:
        raise HTTPException(status_code=404, detail="Classe introuvable.")
    student = crud.remove_student_from_class(db=db, student_id=student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Étudiant introuvable.")
    return {"success": True, "message": f"{student.full_name} retiré(e) de la classe {db_class.name}."}


@router.delete("/{class_id}", status_code=status.HTTP_200_OK)
def delete_class(
    class_id: UUID,
    db: Session = Depends(get_db),
    current_teacher: User = Depends(get_current_teacher)
):
    """[ENSEIGNANT/ADMIN] Supprime une classe."""
    teacher_filter = None if current_teacher.role == "admin" else current_teacher.id
    db_class = crud.get_class_by_id(db=db, class_id=class_id, teacher_id=teacher_filter)
    if not db_class:
        raise HTTPException(status_code=404, detail="Classe introuvable.")
    success = crud.delete_class(db=db, class_id=class_id)
    if not success:
        raise HTTPException(status_code=400, detail="Impossible de supprimer la classe.")
    return {"success": True, "message": f"Classe supprimée avec succès."}
