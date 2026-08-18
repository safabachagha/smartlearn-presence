from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session
from uuid import UUID
from typing import List, Optional

from backend.config.database import get_db
from backend.auth.dependencies import get_current_admin
from backend.models.user import User
from backend.models.class_ import Class_
from backend.models.course import Course
from backend.config.security import hash_password
from backend.admin import crud, schemas
from backend.auth.schemas import UserResponse

router = APIRouter(prefix="/admin", tags=["Administration Scolarité"])


@router.get("/stats", response_model=schemas.AdminStatsResponse)
def get_stats(
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin)
):
    """[ADMIN] Récupère les métriques globales de l'établissement (statistiques d'utilisation)."""
    return crud.get_admin_stats(db=db)


@router.get("/users")
def list_users(
    role: Optional[str] = None,
    search: Optional[str] = None,
    page: int = 1,
    limit: int = 20,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin)
):
    """
    [ADMIN] Liste paginée des utilisateurs avec filtres rôle/recherche.
    Retourne : { items, total, page, limit, pages }
    """
    limit = min(max(1, limit), 100)
    page  = max(1, page)
    skip  = (page - 1) * limit

    query = db.query(User)
    if role:
        query = query.filter(User.role == role)
    if search:
        pattern = f"%{search}%"
        query = query.filter(
            (User.full_name.ilike(pattern)) | (User.email.ilike(pattern))
        )

    total = query.count()
    items = query.order_by(User.created_at.desc()).offset(skip).limit(limit).all()

    return {
        "items": items,
        "total": total,
        "page":  page,
        "limit": limit,
        "pages": max(1, -(-total // limit)),
    }


@router.post("/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user_by_admin(
    user_in: schemas.UserAdminCreate,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin)
):
    """[ADMIN] Crée un compte utilisateur (étudiant, enseignant ou admin)."""
    existing = db.query(User).filter(User.email.ilike(user_in.email)).first()
    if existing:
        raise HTTPException(status_code=400, detail="Cette adresse email est déjà enregistrée.")

    db_user = User(
        email=user_in.email,
        full_name=user_in.full_name,
        hashed_password=hash_password(user_in.password),
        role=user_in.role,
        class_id=user_in.class_id if user_in.role == "student" else None
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


@router.post("/import-csv", response_model=schemas.CSVImportResult)
async def import_students_csv(
    class_id: Optional[UUID] = None,
    file: UploadFile = File(..., description="Fichier CSV contenant la liste des étudiants (nom, email)"),
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin)
):
    """
    [ADMIN] Importation massive d'étudiants via un fichier CSV.
    Permet de charger une promotion entière (45+ étudiants) et de les assigner directement à une classe.
    """
    # Validation de l'extension
    if not (file.filename or "").lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Le fichier doit être au format .csv")

    # Validation de la taille (max 2 MB pour un CSV)
    MAX_CSV_SIZE = 2 * 1024 * 1024
    contents = await file.read()
    if len(contents) > MAX_CSV_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Fichier CSV trop volumineux. Taille maximale : 2 Mo."
        )
    if not contents:
        raise HTTPException(status_code=400, detail="Le fichier CSV est vide.")

    result = crud.bulk_import_students_csv(db=db, csv_bytes=contents, target_class_id=class_id)
    return result
