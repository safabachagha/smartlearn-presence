from pydantic import BaseModel, ConfigDict, Field, EmailStr
from datetime import datetime
from typing import Optional
from uuid import UUID


class UserCreate(BaseModel):
    """Schéma de validation pour l'inscription d'un utilisateur."""
    email: EmailStr = Field(..., description="Adresse email unique de l'utilisateur")
    password: str = Field(..., min_length=8, description="Mot de passe (minimum 8 caractères)")
    full_name: str = Field(..., min_length=2, description="Nom complet de l'utilisateur")
    role: str = Field(..., description="Rôle : 'teacher' ou 'student'")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email": "prof.dupont@smartlearn.edu",
                "password": "MotDePasseSecret123",
                "full_name": "Jean Dupont",
                "role": "teacher",
            }
        }
    )


class UserResponse(BaseModel):
    """Schéma de réponse — masque le mot de passe."""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str
    full_name: str
    role: str
    is_active: bool
    consent_given: bool
    photo_url: Optional[str] = None
    has_face: bool = False
    created_at: datetime

    @classmethod
    def model_validate(cls, obj, *args, **kwargs):
        """Calcule automatiquement has_face depuis la relation ORM face_embedding."""
        instance = super().model_validate(obj, *args, **kwargs)
        if hasattr(obj, "face_embedding"):
            instance.has_face = obj.face_embedding is not None
        return instance


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str


class RefreshRequest(BaseModel):
    refresh_token: str = Field(..., description="Token de renouvellement (valide 7 jours)")


class TokenData(BaseModel):
    email: Optional[str] = None
    role: Optional[str] = None


class ConsentUpdate(BaseModel):
    consent: bool = Field(..., description="True = accepter, False = révoquer")


class UserUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2)
    email: Optional[EmailStr] = Field(None)


class ForgotPassword(BaseModel):
    email: EmailStr = Field(..., description="Adresse email du compte")


class ResetPassword(BaseModel):
    token: str = Field(..., description="Jeton de réinitialisation (valide 30 min)")
    new_password: str = Field(..., min_length=8, description="Nouveau mot de passe (minimum 8 caractères)")


class ChangePassword(BaseModel):
    old_password: str = Field(..., description="Ancien mot de passe")
    new_password: str = Field(..., min_length=8, description="Nouveau mot de passe (minimum 8 caractères)")
