from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from backend.config.database import get_db
from backend.config.security import verify_password, create_access_token
from backend.auth import crud, schemas
from backend.auth.dependencies import get_current_user
from backend.models.user import User

router = APIRouter(prefix="/auth", tags=["Authentification"])

@router.post("/register", response_model=schemas.UserResponse, status_code=status.HTTP_201_CREATED)
def register(user_in: schemas.UserCreate, db: Session = Depends(get_db)):
    """
    Endpoint d'inscription d'un nouvel utilisateur (enseignant ou étudiant).
    """
    # Validation du rôle
    if user_in.role not in ["teacher", "student"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Le rôle doit être soit 'teacher', soit 'student'"
        )

    # Vérification de l'unicité de l'email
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
    Endpoint de connexion. Renvoie un token JWT d'accès en cas de succès.
    Le champ 'username' de OAuth2PasswordRequestForm correspond à l'email de l'utilisateur.
    """
    user = crud.get_user_by_email(db, email=form_data.username)
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Adresse email ou mot de passe incorrect",
            headers={"WWW-Authenticate": "Bearer"},
        )
        
    # Création du payload du token avec l'email et le rôle pour faciliter les contrôles d'accès
    access_token = create_access_token(
        data={"sub": user.email, "role": user.role}
    )
    return {"access_token": access_token, "token_type": "bearer"}

@router.get("/me", response_model=schemas.UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    """
    Endpoint sécurisé permettant de récupérer le profil de l'utilisateur connecté.
    """
    return current_user

@router.post("/consent", response_model=schemas.UserResponse)
def update_consent(
    consent_data: schemas.ConsentUpdate, 
    current_user: User = Depends(get_current_user), 
    db: Session = Depends(get_db)
):
    """
    Endpoint sécurisé permettant à un utilisateur (étudiant) d'accorder ou de révoquer son consentement RGPD.
    """
    if current_user.role != "student" and consent_data.consent:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Le consentement à la reconnaissance faciale ne s'applique qu'aux étudiants"
        )
        
    return crud.update_user_consent(db=db, user=current_user, consent=consent_data.consent)
