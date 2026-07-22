from pydantic import BaseModel, EmailStr, Field
from datetime import datetime
from typing import Optional
from uuid import UUID

class UserCreate(BaseModel):
    """
    Schéma Pydantic pour la validation lors de la création d'un utilisateur (inscription).
    """
    email: EmailStr = Field(..., description="Adresse email unique de l'utilisateur")
    password: str = Field(..., min_length=6, description="Mot de passe en clair (minimum 6 caractères)")
    full_name: str = Field(..., min_length=2, description="Nom complet de l'utilisateur")
    role: str = Field(..., description="Rôle de l'utilisateur : 'teacher' ou 'student'")

    # Exemple de payload documenté pour Swagger
    model_config = {
        "json_schema_extra": {
            "example": {
                "email": "prof.dupont@smartlearn.edu",
                "password": "MotDePasseSecret123",
                "full_name": "Jean Dupont",
                "role": "teacher"
            }
        }
    }

class UserResponse(BaseModel):
    """
    Schéma Pydantic pour le format de réponse après inscription ou consultation de profil.
    Masque le mot de passe pour la sécurité.
    """
    id: UUID
    email: EmailStr
    full_name: str
    role: str
    is_active: bool
    consent_given: bool
    photo_url: Optional[str] = None
    has_face: bool = False  # True si l'étudiant a déjà enregistré son empreinte faciale
    created_at: datetime

    @classmethod
    def model_validate(cls, obj, *args, **kwargs):
        """
        Surcharge de model_validate pour calculer automatiquement le champ
        `has_face` en vérifiant la relation face_embedding de l'objet ORM.
        """
        instance = super().model_validate(obj, *args, **kwargs)
        if hasattr(obj, 'face_embedding'):
            instance.has_face = obj.face_embedding is not None
        return instance

    class Config:
        from_attributes = True # Permet de lire des objets ORM SQLAlchemy directement

class UserLogin(BaseModel):
    """
    Schéma Pydantic pour la validation de la requête de connexion (login).
    """
    email: EmailStr
    password: str

class Token(BaseModel):
    """
    Schéma de retour d'un jeton d'authentification valide.
    """
    access_token: str
    token_type: str

class TokenData(BaseModel):
    """
    Structure des données encapsulées dans le payload du jeton JWT.
    """
    email: Optional[str] = None
    role: Optional[str] = None

class ConsentUpdate(BaseModel):
    """
    Schéma pour la mise à jour du consentement RGPD.
    """
    consent: bool = Field(..., description="True pour accepter la reconnaissance faciale, False pour la refuser")

class UserUpdate(BaseModel):
    """
    Schéma pour la mise à jour du profil utilisateur.
    """
    full_name: Optional[str] = Field(None, min_length=2, description="Nouveau nom complet de l'utilisateur")
    email: Optional[EmailStr] = Field(None, description="Nouvelle adresse e-mail")

class ForgotPassword(BaseModel):
    """
    Schéma pour la demande de réinitialisation de mot de passe.
    """
    email: EmailStr = Field(..., description="Adresse email de l'utilisateur")

class ResetPassword(BaseModel):
    """
    Schéma pour la définition du nouveau mot de passe.
    """
    token: str = Field(..., description="Jeton de réinitialisation")
    new_password: str = Field(..., min_length=6, description="Nouveau mot de passe")

class ChangePassword(BaseModel):
    """
    Schéma pour la modification du mot de passe par l'utilisateur connecté.
    """
    old_password: str = Field(..., description="Ancien mot de passe de l'utilisateur")
    new_password: str = Field(..., min_length=6, description="Nouveau mot de passe (minimum 6 caractères)")

