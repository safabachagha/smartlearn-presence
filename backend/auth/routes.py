"""
Module des routes FastAPI d'Authentification & Gestion des Comptes.
Ce fichier expose les endpoints REST publics et sécurisés relatifs aux utilisateurs :
- Inscription et Connexion JWT
- Profil utilisateur (`/me`) et mise à jour granulaire (`PATCH /me`)
- Consentement RGPD (`/consent`)
- Demande de réinitialisation de mot de passe (`/forgot-password`)
- Validation du nouveau mot de passe (`/reset-password`)
"""

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from backend.config.database import get_db
from backend.config.security import verify_password, create_access_token
from backend.auth import crud, schemas
from backend.auth.dependencies import get_current_user
from backend.models.user import User
from backend.auth.email import send_reset_password_email
import secrets

router = APIRouter(prefix="/auth", tags=["Authentification"])

@router.post("/register", response_model=schemas.UserResponse, status_code=status.HTTP_201_CREATED)
def register(user_in: schemas.UserCreate, db: Session = Depends(get_db)):
    """
    Endpoint d'inscription d'un nouvel utilisateur (enseignant ou étudiant).

    Contrôles effectués :
    - Validation du rôle (doit être 'teacher' ou 'student').
    - Vérification de l'unicité de l'adresse email (recherche insensible à la casse).
    - Hachage sécurisé du mot de passe avec bcrypt.
    """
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
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """
    Endpoint de connexion sécurisé avec génération de jeton JWT.

    Le champ 'username' de OAuth2PasswordRequestForm correspond à l'email de l'utilisateur.
    Le mot de passe en clair est vérifié par rapport au hash bcrypt stocké en base.
    """
    user = crud.get_user_by_email(db, email=form_data.username)
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Adresse email ou mot de passe incorrect",
            headers={"WWW-Authenticate": "Bearer"},
        )
        
    access_token = create_access_token(
        data={"sub": user.email, "role": user.role}
    )
    return {"access_token": access_token, "token_type": "bearer"}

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
    forgot_data: schemas.ForgotPassword,
    db: Session = Depends(get_db)
):
    """
    Endpoint de demande de réinitialisation de mot de passe.
    Génère un jeton cryptographique aléatoire sécurisé, le stocke temporairement en base,
    et déclenche l'envoi d'un e-mail via le service SMTP (`send_reset_password_email`).
    En environnement local sans SMTP, bascule en simulation dev dans la console.
    """
    user = crud.get_user_by_email(db, email=forgot_data.email)
    if not user:
        return {"message": "Si cette adresse email existe, un lien de réinitialisation a été envoyé."}
    
    token = secrets.token_urlsafe(32)
    crud.set_password_reset_token(db=db, user=user, token=token)
    
    sent_real = send_reset_password_email(email_to=user.email, token=token)
    
    return {
        "message": "Un lien de réinitialisation a été généré.",
        "sent_real": sent_real,
        "dev_reset_link": f"/reset-password?token={token}"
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
    os.makedirs("data/avatars", exist_ok=True)
    
    contents = await file.read()
    if not contents:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Le fichier image est vide."
        )
        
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


@router.get("/users", response_model=list[schemas.UserResponse])
def list_users(
    role: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Endpoint accessible aux enseignants et administrateurs pour lister les utilisateurs.
    Paramètre optionnel `role` pour filtrer par 'student', 'teacher' ou 'admin'.
    Utilisé par l'interface Admin pour l'affectation des étudiants aux classes.
    """
    if current_user.role not in ["teacher", "admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Accès réservé aux enseignants et administrateurs."
        )
    query = db.query(User)
    if role:
        query = query.filter(User.role == role)
    return query.order_by(User.full_name).all()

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

