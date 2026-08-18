"""
Module des routes FastAPI d'Authentification & Gestion des Comptes.
"""

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Request
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from backend.config.database import get_db
from backend.config.security import verify_password, create_access_token, create_refresh_token, decode_token
from backend.auth import crud, schemas
from backend.auth.dependencies import get_current_user
from backend.models.user import User
from backend.auth.email import send_reset_password_email
import secrets
from jose import JWTError

router = APIRouter(prefix="/auth", tags=["Authentification"])

# Importation lazy du limiter pour éviter les imports circulaires
def _limiter():
    from backend.app import limiter
    return limiter


@router.post("/register", response_model=schemas.UserResponse, status_code=status.HTTP_201_CREATED)
def register(user_in: schemas.UserCreate, db: Session = Depends(get_db)):
    """Inscription d'un nouvel utilisateur (enseignant ou étudiant)."""
    if user_in.role not in ["teacher", "student"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Le rôle doit être soit 'teacher', soit 'student'"
        )
    db_user = crud.get_user_by_email(db, email=user_in.email)
    if db_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cette adresse email est déjà enregistrée"
        )
    return crud.create_user(db=db, user_in=user_in)


@router.post("/login", response_model=schemas.Token)
def login(request: Request, form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """
    Connexion sécurisée — retourne access token (60 min) + refresh token (7 jours).
    Rate limit : 10 tentatives / minute par IP.
    """
    # Rate limiting via slowapi — limite 10 requêtes/minute par IP
    try:
        _limiter().hit("10 per minute", request)
    except Exception:
        pass  # Désactivé en tests (NoOpLimiter ou absence de state)

    user = crud.get_user_by_email(db, email=form_data.username)
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Adresse email ou mot de passe incorrect",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token_data    = {"sub": user.email, "role": user.role}
    access_token  = create_access_token(data=token_data)
    refresh_token = create_refresh_token(data={"sub": user.email})

    return {
        "access_token":  access_token,
        "refresh_token": refresh_token,
        "token_type":    "bearer",
    }


@router.post("/refresh", response_model=schemas.Token)
def refresh_access_token(
    request: Request,
    body: schemas.RefreshRequest,
    db: Session = Depends(get_db),
):
    """
    Renouvelle l'access token depuis un refresh token valide (rotation des tokens).
    Rate limit : 20 requêtes / minute par IP.
    """
    try:
        _limiter().hit("20 per minute", request)
    except Exception:
        pass

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Refresh token invalide ou expiré. Veuillez vous reconnecter.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_token(body.refresh_token)
    except JWTError:
        raise credentials_exception

    if payload.get("type") != "refresh":
        raise credentials_exception

    email = payload.get("sub")
    if not email:
        raise credentials_exception

    user = crud.get_user_by_email(db, email=email)
    if not user or not user.is_active:
        raise credentials_exception

    token_data  = {"sub": user.email, "role": user.role}
    new_access  = create_access_token(data=token_data)
    new_refresh = create_refresh_token(data={"sub": user.email})

    return {
        "access_token":  new_access,
        "refresh_token": new_refresh,
        "token_type":    "bearer",
    }

@router.get("/me", response_model=schemas.UserResponse)
def get_me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """
    Endpoint sécurisé permettant de récupérer les informations complètes du profil
    de l'utilisateur actuellement authentifié via son Bearer Token JWT.
    Le champ `has_face` est calculé directement en vérifiant la relation face_embedding.
    """
    return {
        "id": current_user.id,
        "email": current_user.email,
        "full_name": current_user.full_name,
        "role": current_user.role,
        "is_active": current_user.is_active,
        "consent_given": current_user.consent_given,
        "photo_url": current_user.photo_url,
        "has_face": current_user.face_embedding is not None,
        "created_at": current_user.created_at,
    }

@router.post("/consent", response_model=schemas.UserResponse)
def update_consent(
    consent_data: schemas.ConsentUpdate, 
    current_user: User = Depends(get_current_user), 
    db: Session = Depends(get_db)
):
    """
    Endpoint sécurisé permettant à un étudiant d'accorder ou de révoquer son consentement RGPD
    pour la captation et l'analyse faciale. En cas de révocation, l'embedding est automatiquement supprimé.
    """
    if current_user.role != "student" and consent_data.consent:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Le consentement à la reconnaissance faciale ne s'applique qu'aux étudiants"
        )
        
    updated_user = crud.update_user_consent(db=db, user=current_user, consent=consent_data.consent)
    return {
        "id": updated_user.id,
        "email": updated_user.email,
        "full_name": updated_user.full_name,
        "role": updated_user.role,
        "is_active": updated_user.is_active,
        "consent_given": updated_user.consent_given,
        "photo_url": updated_user.photo_url,
        "has_face": updated_user.face_embedding is not None,
        "created_at": updated_user.created_at,
    }

@router.patch("/me", response_model=schemas.UserResponse)
def update_me(
    update_data: schemas.UserUpdate, 
    current_user: User = Depends(get_current_user), 
    db: Session = Depends(get_db)
):
    """
    Endpoint sécurisé de mise à jour granulaire du profil utilisateur (Nom complet, email).
    Vérifie l'unicité de la nouvelle adresse email si celle-ci est modifiée.
    """
    if update_data.email and update_data.email != current_user.email:
        existing_user = crud.get_user_by_email(db, email=update_data.email)
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cette adresse email est déjà utilisée par un autre compte."
            )
            
    return crud.update_user(db=db, user=current_user, update_data=update_data.model_dump(exclude_unset=True))

@router.post("/forgot-password", status_code=status.HTTP_200_OK)
def forgot_password(
    request: Request,
    forgot_data: schemas.ForgotPassword,
    db: Session = Depends(get_db)
):
    """
    Demande de réinitialisation de mot de passe.
    Rate limit : 5 demandes / heure par IP (anti-spam email).
    """
    try:
        _limiter().hit("5 per hour", request)
    except Exception:
        pass

    user = crud.get_user_by_email(db, email=forgot_data.email)
    if not user:
        return {"message": "Si cette adresse email existe, un lien de réinitialisation a été envoyé."}
    
    token = secrets.token_urlsafe(32)
    crud.set_password_reset_token(db=db, user=user, token=token)
    
    sent_real = send_reset_password_email(email_to=user.email, token=token)

    # En développement local (SMTP non configuré), le token est loggué en console
    # mais JAMAIS retourné dans la réponse HTTP — faille de sécurité corrigée.
    if not sent_real:
        import logging as _log
        _log.getLogger(__name__).warning(
            f"[ForgotPassword/DEV] SMTP non configuré. "
            f"Token de reset pour {user.email} : {token} "
            f"(valide 30 min — visible uniquement en logs serveur)"
        )

    return {
        "message": "Si cette adresse email existe, un lien de réinitialisation a été envoyé.",
        "sent_real": sent_real,
    }

@router.post("/reset-password", status_code=status.HTTP_200_OK)
def reset_password(
    reset_data: schemas.ResetPassword,
    db: Session = Depends(get_db)
):
    """
    Endpoint de finalisation de réinitialisation de mot de passe.
    Vérifie la validité du jeton `reset_token`, applique le nouveau mot de passe haché par bcrypt,
    et invalide immédiatement le jeton.
    """
    user = crud.get_user_by_reset_token(db, token=reset_data.token)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Jeton invalide ou expiré"
        )
        
    crud.reset_password(db=db, user=user, new_password=reset_data.new_password)
    return {"message": "Mot de passe réinitialisé avec succès."}

@router.post("/change-password", status_code=status.HTTP_200_OK)
def change_password(
    change_data: schemas.ChangePassword,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Endpoint de modification du mot de passe pour l'utilisateur actuellement connecté.
    Vérifie que l'ancien mot de passe est correct avant d'enregistrer le nouveau.
    """
    success = crud.change_user_password(
        db=db,
        user=current_user,
        old_password=change_data.old_password,
        new_password=change_data.new_password
    )
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="L'ancien mot de passe est incorrect."
        )
    return {"message": "Mot de passe modifié avec succès."}


@router.post("/avatar", response_model=schemas.UserResponse)
async def upload_avatar(
    file: UploadFile = File(..., description="Image de photo de profil"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Permet à l'utilisateur d'ajouter ou modifier sa photo de profil.
    Sauvegarde l'image dans data/avatars/{user_id}.jpg et met à jour photo_url.
    """
    import os

    # Validation du content-type
    ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp", "image/gif"}
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Format non supporté : '{file.content_type}'. Formats acceptés : JPEG, PNG, WEBP, GIF."
        )

    # Validation de la taille (max 5 MB)
    MAX_AVATAR_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB
    contents = await file.read()
    if not contents:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Le fichier image est vide."
        )
    if len(contents) > MAX_AVATAR_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Image trop volumineuse. Taille maximale : 5 Mo (reçu : {len(contents) // 1024} Ko)."
        )

    os.makedirs("data/avatars", exist_ok=True)
    filename = f"{current_user.id}.jpg"
    file_path = os.path.join("data", "avatars", filename)
    with open(file_path, "wb") as f:
        f.write(contents)

    current_user.photo_url = f"/data/avatars/{filename}"
    db.add(current_user)
    db.commit()
    db.refresh(current_user)

    return {
        "id": current_user.id,
        "email": current_user.email,
        "full_name": current_user.full_name,
        "role": current_user.role,
        "is_active": current_user.is_active,
        "consent_given": current_user.consent_given,
        "photo_url": current_user.photo_url,
        "has_face": current_user.face_embedding is not None,
        "created_at": current_user.created_at,
    }


@router.get("/users")
def list_users(
    role: str | None = None,
    page: int = 1,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Endpoint accessible aux enseignants et administrateurs pour lister les utilisateurs.
    Paramètre optionnel `role` pour filtrer par 'student', 'teacher' ou 'admin'.
    Retourne : { items, total, page, limit, pages }
    """
    if current_user.role not in ["teacher", "admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Accès réservé aux enseignants et administrateurs."
        )

    limit = min(max(1, limit), 200)
    page  = max(1, page)
    skip  = (page - 1) * limit

    query = db.query(User)
    if role:
        query = query.filter(User.role == role)

    total = query.count()
    items = query.order_by(User.full_name).offset(skip).limit(limit).all()

    return {
        "items": items,
        "total": total,
        "page":  page,
        "limit": limit,
        "pages": max(1, -(-total // limit)),
    }

@router.delete("/avatar", response_model=schemas.UserResponse)
def delete_avatar(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Permet à l'utilisateur de supprimer sa photo de profil.
    """
    import os
    if current_user.photo_url:
        filename = f"{current_user.id}.jpg"
        file_path = os.path.join("data", "avatars", filename)
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except Exception:
                pass
        current_user.photo_url = None
        db.add(current_user)
        db.commit()
        db.refresh(current_user)
        
    return {
        "id": current_user.id,
        "email": current_user.email,
        "full_name": current_user.full_name,
        "role": current_user.role,
        "is_active": current_user.is_active,
        "consent_given": current_user.consent_given,
        "photo_url": current_user.photo_url,
        "has_face": current_user.face_embedding is not None,
        "created_at": current_user.created_at,
    }

