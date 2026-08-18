"""
Module de gestion des opérations CRUD (Create, Read, Update, Delete) pour l'authentification.
Ce fichier rassemble toutes les interactions avec la base de données PostgreSQL relatives aux utilisateurs.
"""

from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func
from uuid import UUID
from backend.models.user import User
from backend.auth.schemas import UserCreate
from backend.config.security import hash_password

def get_user_by_email(db: Session, email: str) -> User:
    """
    Récupère un utilisateur en base de données via son adresse email.
    La recherche est rendue insensible à la casse grâce à `func.lower`.

    Args:
        db (Session): Session de base de données SQLAlchemy.
        email (str): Adresse e-mail de l'utilisateur à rechercher.

    Returns:
        User: Objet modèle User s'il existe, sinon None.
    """
    return (
        db.query(User)
        .options(joinedload(User.face_embedding))  # Chargement eager pour éviter le lazy loading
        .filter(func.lower(User.email) == func.lower(email))
        .first()
    )

def get_user_by_id(db: Session, user_id: UUID) -> User:
    """
    Récupère un utilisateur en base via son identifiant unique (UUID).

    Args:
        db (Session): Session de base de données SQLAlchemy.
        user_id (UUID): Clé primaire UUID de l'utilisateur.

    Returns:
        User: Objet modèle User s'il existe, sinon None.
    """
    return db.query(User).filter(User.id == user_id).first()

def create_user(db: Session, user_in: UserCreate) -> User:
    """
    Crée un nouvel utilisateur en base de données avec hachage sécurisé du mot de passe.

    Args:
        db (Session): Session de base de données SQLAlchemy.
        user_in (UserCreate): Schéma Pydantic contenant les informations de création.

    Returns:
        User: Nouvel utilisateur créé et rafraîchi depuis la base de données.
    """
    hashed_pwd = hash_password(user_in.password)
    db_user = User(
        email=user_in.email,
        hashed_password=hashed_pwd,
        full_name=user_in.full_name,
        role=user_in.role,
        consent_given=False # Le consentement est à FALSE par défaut à l'inscription (RGPD)
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

def update_user_consent(db: Session, user: User, consent: bool) -> User:
    """
    Met à jour le consentement de l'étudiant à la reconnaissance faciale (Conformité RGPD).
    Si l'étudiant révoque son consentement, son empreinte faciale (embedding) est automatiquement supprimée.

    Args:
        db (Session): Session de base de données SQLAlchemy.
        user (User): L'utilisateur concerné.
        consent (bool): Statut du consentement (True pour accorder, False pour révoquer).

    Returns:
        User: Utilisateur mis à jour.
    """
    user.consent_given = consent
    
    if not consent and user.face_embedding:
        db.delete(user.face_embedding)
        
    db.commit()
    db.refresh(user)
    return user

def update_user(db: Session, user: User, update_data: dict) -> User:
    """
    Met à jour dynamiquement les informations du profil utilisateur (ex: nom complet, email).

    Args:
        db (Session): Session de base de données SQLAlchemy.
        user (User): Instance de l'utilisateur à modifier.
        update_data (dict): Dictionnaire des champs à mettre à jour.

    Returns:
        User: Instance utilisateur mise à jour et persistée.
    """
    for field, value in update_data.items():
        if value is not None:
            setattr(user, field, value)
    
    db.commit()
    db.refresh(user)
    return user

def set_password_reset_token(db: Session, user: User, token: str) -> User:
    """
    Assigne un jeton temporaire de réinitialisation de mot de passe à l'utilisateur.
    Le jeton expire automatiquement après 30 minutes.

    Args:
        db (Session): Session de base de données SQLAlchemy.
        user (User): Utilisateur faisant la demande.
        token (str): Jeton cryptographique généré de manière sécurisée.

    Returns:
        User: Utilisateur mis à jour avec son jeton de réinitialisation.
    """
    from datetime import datetime, timedelta
    user.reset_token = token
    user.reset_token_expires_at = datetime.utcnow() + timedelta(minutes=30)
    db.commit()
    db.refresh(user)
    return user

def get_user_by_reset_token(db: Session, token: str) -> User:
    """
    Récupère un utilisateur en base de données via son jeton temporaire de réinitialisation.
    Vérifie également que le jeton n'est pas expiré (validité 30 minutes).

    Args:
        db (Session): Session de base de données SQLAlchemy.
        token (str): Jeton temporaire de réinitialisation.

    Returns:
        User: Utilisateur correspondant si le jeton existe et est valide, sinon None.
    """
    from datetime import datetime
    user = db.query(User).filter(User.reset_token == token).first()
    if user is None:
        return None
    # Vérifier l'expiration si le champ existe (compatibilité avec les anciens enregistrements)
    if user.reset_token_expires_at is not None:
        if datetime.utcnow() > user.reset_token_expires_at:
            # Token expiré : le nettoyer automatiquement
            user.reset_token = None
            user.reset_token_expires_at = None
            db.commit()
            return None
    return user

def reset_password(db: Session, user: User, new_password: str) -> User:
    """
    Réinitialise le mot de passe de l'utilisateur avec un nouveau mot de passe haché par bcrypt
    et invalide le jeton temporaire de réinitialisation (`reset_token = None`).

    Args:
        db (Session): Session de base de données SQLAlchemy.
        user (User): Utilisateur réinitialisant son mot de passe.
        new_password (str): Nouveau mot de passe en clair à hacher.

    Returns:
        User: Utilisateur mis à jour.
    """
    user.hashed_password = hash_password(new_password)
    user.reset_token = None
    user.reset_token_expires_at = None
    db.commit()
    db.refresh(user)
    return user

def change_user_password(db: Session, user: User, old_password: str, new_password: str) -> bool:
    """
    Vérifie l'ancien mot de passe de l'utilisateur connecté et applique le nouveau mot de passe haché.

    Args:
        db (Session): Session de base de données.
        user (User): L'utilisateur connecté.
        old_password (str): L'ancien mot de passe fourni en clair.
        new_password (str): Le nouveau mot de passe à hacher.

    Returns:
        bool: True si la modification a réussi, False si l'ancien mot de passe est incorrect.
    """
    from backend.config.security import verify_password
    if not verify_password(old_password, user.hashed_password):
        return False
    user.hashed_password = hash_password(new_password)
    db.commit()
    db.refresh(user)
    return True

