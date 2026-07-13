from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from uuid import UUID
from backend.config.database import get_db
from backend.auth.dependencies import get_current_teacher, get_current_student, get_current_user
from backend.models.user import User
from backend.sessions import crud, schemas

router = APIRouter(prefix="/sessions", tags=["Gestion des Séances"])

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
    L'horodatage de fin est enregistré automatiquement.
    """
    db_session = crud.end_session(db=db, session_id=session_id, teacher_id=current_teacher.id)
    if not db_session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Séance introuvable ou vous n'êtes pas l'enseignant responsable."
        )
    return db_session


@router.get("/history", response_model=list[schemas.SessionResponse])
def get_my_sessions_history(
    db: Session = Depends(get_db),
    current_teacher: User = Depends(get_current_teacher)
):
    """
    [ENSEIGNANT] Récupère l'historique complet de toutes ses séances de cours,
    de la plus récente à la plus ancienne.
    """
    return crud.get_teacher_sessions(db=db, teacher_id=current_teacher.id)


@router.get("/{session_id}", response_model=schemas.SessionResponse)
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
    return db_session


# =====================================================================
# ROUTES ÉTUDIANT
# =====================================================================

@router.get("/active/all", response_model=list[schemas.SessionResponse])
def get_active_sessions(
    db: Session = Depends(get_db),
    current_student: User = Depends(get_current_student)
):
    """
    [ÉTUDIANT] Récupère la liste de toutes les séances actuellement actives.
    Permet à l'étudiant de voir les cours en cours auxquels il peut se connecter.
    """
    return crud.get_active_sessions(db=db)
