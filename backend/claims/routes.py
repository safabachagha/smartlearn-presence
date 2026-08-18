from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from uuid import UUID
from typing import List

from backend.config.database import get_db
from backend.auth.dependencies import get_current_user
from backend.models.user import User
from backend.claims import crud, schemas

router = APIRouter(prefix="/claims", tags=["Gestion des Réclamations"])

def _to_claim_response(c) -> schemas.ClaimResponse:
    sender_user = c.sender or c.student
    return schemas.ClaimResponse(
        id=c.id,
        sender_id=c.sender_id or c.student_id,
        student_id=c.student_id,
        recipient_role=c.recipient_role or "teacher",
        recipient_id=c.recipient_id,
        session_id=c.session_id,
        title=c.title,
        claim_type=c.claim_type,
        description=c.description,
        status=c.status,
        teacher_note=c.teacher_note,
        created_at=c.created_at,
        resolved_at=c.resolved_at,
        sender_name=sender_user.full_name if sender_user else None,
        sender_email=sender_user.email if sender_user else None,
        sender_role=sender_user.role if sender_user else None,
        recipient_name=c.recipient.full_name if c.recipient else None,
        session_title=c.session.title if c.session else None,
        session_date=c.session.started_at if c.session else None,
    )

@router.post("/", response_model=schemas.ClaimResponse, status_code=status.HTTP_201_CREATED)
def submit_claim(
    claim_in: schemas.ClaimCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Dépose une réclamation ou requête ciblée.
    Accessible aux étudiants, enseignants et administrateurs.
    """
    claim = crud.create_claim(
        db=db,
        sender_id=current_user.id,
        recipient_role=claim_in.recipient_role,
        claim_type=claim_in.claim_type,
        description=claim_in.description,
        recipient_id=claim_in.recipient_id,
        session_id=claim_in.session_id,
        title=claim_in.title
    )
    return _to_claim_response(claim)

@router.get("/my", response_model=List[schemas.ClaimResponse])
def get_my_claims(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Liste les réclamations strictement isolées et sécurisées de l'utilisateur connecté.
    """
    claims = crud.get_user_claims(db=db, user=current_user)
    return [_to_claim_response(c) for c in claims]

@router.get("/teacher", response_model=List[schemas.ClaimResponse])
def get_teacher_claims_compat(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Route de compatibilité pour l'enseignant."""
    claims = crud.get_user_claims(db=db, user=current_user)
    return [_to_claim_response(c) for c in claims]

@router.get("/all", response_model=List[schemas.ClaimResponse])
def get_all_claims_compat(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Route de compatibilité pour l'administrateur (renvoie uniquement ses requêtes ciblées)."""
    claims = crud.get_user_claims(db=db, user=current_user)
    return [_to_claim_response(c) for c in claims]

@router.patch("/{claim_id}/resolve", response_model=schemas.ClaimResponse)
def resolve_claim_endpoint(
    claim_id: UUID,
    payload: schemas.ClaimResolve,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Traite (approuve ou rejette) une réclamation reçue.
    """
    claim = crud.resolve_claim(
        db=db,
        claim_id=claim_id,
        action=payload.action,
        teacher_note=payload.teacher_note
    )
    if not claim:
        raise HTTPException(status_code=404, detail="Réclamation introuvable.")
    return _to_claim_response(claim)
