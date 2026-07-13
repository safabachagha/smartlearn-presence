from sqlalchemy.orm import Session
from uuid import UUID
from backend.models.user import User
from backend.auth.schemas import UserCreate
from backend.config.security import hash_password

def get_user_by_email(db: Session, email: str) -> User:
    """
    Récupère un utilisateur en base via son adresse email.
    """
    return db.query(User).filter(User.email == email).first()

def get_user_by_id(db: Session, user_id: UUID) -> User:
    """
    Récupère un utilisateur en base via son ID unique.
    """
    return db.query(User).filter(User.id == user_id).first()

def create_user(db: Session, user_in: UserCreate) -> User:
    """
    Crée un nouvel utilisateur en base de données avec hachage sécurisé du mot de passe.
    """
    hashed_pwd = hash_password(user_in.password)
    db_user = User(
        email=user_in.email,
        hashed_password=hashed_pwd,
        full_name=user_in.full_name,
        role=user_in.role,
        consent_given=False # Le consentement est à FALSE par défaut à l'inscription
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

def update_user_consent(db: Session, user: User, consent: bool) -> User:
    """
    Met à jour le consentement de l'étudiant à la reconnaissance faciale (RGPD).
    """
    user.consent_given = consent
    
    # Si l'étudiant révoque son consentement, on supprime son embedding facial par sécurité
    if not consent and user.face_embedding:
        db.delete(user.face_embedding)
        
    db.commit()
    db.refresh(user)
    return user
