from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy.orm import Session
from backend.config.database import get_db
from backend.config.security import SECRET_KEY, ALGORITHM
from backend.auth.crud import get_user_by_email
from backend.auth.schemas import TokenData
from backend.models.user import User

# Définit la route par laquelle le client récupère son token de sécurité
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/v1/auth/login")

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    """
    Dépendance FastAPI pour valider le token JWT de la requête HTTP.
    Extrait l'utilisateur correspondant et lève une exception 401 si le token est invalide ou expiré.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Jeton de sécurité invalide ou expiré",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        # Décoder le token avec la clé secrète
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        role: str = payload.get("role")
        if email is None:
            raise credentials_exception
        token_data = TokenData(email=email, role=role)
    except JWTError:
        raise credentials_exception
        
    # Vérifier si l'utilisateur existe toujours en base de données
    user = get_user_by_email(db, email=token_data.email)
    if user is None:
        raise credentials_exception
        
    # Vérifier si le compte est actif
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ce compte a été désactivé"
        )
        
    return user

def get_current_teacher(current_user: User = Depends(get_current_user)) -> User:
    """
    Dépendance restreignant l'accès aux enseignants et administrateurs (role='teacher' ou 'admin').
    """
    if current_user.role not in ["teacher", "admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Seuls les enseignants et administrateurs peuvent accéder à cette fonctionnalité"
        )
    return current_user

def get_current_student(current_user: User = Depends(get_current_user)) -> User:
    """
    Dépendance restreignant l'accès uniquement aux étudiants (role='student').
    """
    if current_user.role != "student":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Accès réservé uniquement aux profils étudiants"
        )
    return current_user

def get_current_admin(current_user: User = Depends(get_current_user)) -> User:
    """
    Dépendance restreignant l'accès uniquement aux administrateurs (role='admin').
    """
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Accès réservé uniquement aux administrateurs de la scolarité"
        )
    return current_user
