"""
Routes du module Vision — Backend principal (port 8000).

Routes implémentées :
  POST   /vision/register-face  — Enrôlement facial (appelle microservice Vision)
  DELETE /vision/face           — Suppression de l'embedding (droit à l'oubli RGPD)
  GET    /vision/status         — Statut du microservice Vision (mode dégradé)

Ce module NE fait pas de traitement IA : il orchestre les appels
entre le client HTTP (vision/service.py) et la base de données.
"""

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy.orm import Session
from pydantic import BaseModel

from backend.config.database import get_db
from backend.auth.dependencies import get_current_student, get_current_user
from backend.models.user import User
from backend.models.face_embedding import FaceEmbedding
from backend.config.crypto import encrypt_embedding, decrypt_embedding
from backend.vision.service import (
    extract_face_embedding,
    check_vision_service_health,
)

import numpy as np

router = APIRouter(prefix="/vision", tags=["Reconnaissance Faciale"])


# ─── Schémas de réponse ───────────────────────────────────────────────────────

class VisionStatusResponse(BaseModel):
    vision_service_available: bool
    message: str
    mode: str  # "normal" | "degraded"


# ─── Endpoints ────────────────────────────────────────────────────────────────

@router.post(
    "/register-face",
    status_code=status.HTTP_201_CREATED,
    summary="Enrôler l'empreinte faciale d'un étudiant",
)
async def register_student_face(
    file: UploadFile = File(
        ...,
        description="Image JPEG ou PNG : un seul visage bien éclairé, face à la caméra"
    ),
    db: Session = Depends(get_db),
    current_student: User = Depends(get_current_student),
):
    """
    [ÉTUDIANT] Enregistre l'empreinte faciale de l'étudiant connecté.

    **Prérequis :** L'étudiant doit avoir accordé son consentement RGPD (`POST /auth/consent`).

    **Processus :**
    1. Validation du consentement RGPD
    2. Envoi de l'image au microservice Vision (port 8001)
    3. Réception de l'embedding ArcFace 512 dims
    4. Chiffrement AES-256-GCM de l'embedding
    5. Sauvegarde en base de données PostgreSQL

    **Codes d'erreur :**
    - `400` : Aucun visage / plusieurs visages / image invalide
    - `403` : Consentement RGPD manquant
    - `503` : Microservice Vision indisponible
    """
    # 1. Vérification du consentement RGPD
    if not current_student.consent_given:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "Consentement RGPD requis. "
                "Accordez-le via POST /api/v1/auth/consent avant de continuer."
            ),
        )

    # 2. Lecture des octets de l'image
    image_bytes = await file.read()
    if not image_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Le fichier image est vide.",
        )

    # 3. Appel au microservice Vision (YOLO + ArcFace)
    try:
        embedding: np.ndarray = await extract_face_embedding(image_bytes)
    except ValueError as exc:
        # Erreur métier : aucun visage, image floue, etc.
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except RuntimeError as exc:
        # Microservice Vision indisponible
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))

    # 4. Chiffrement AES-256-GCM de l'embedding
    try:
        encrypted_embedding = encrypt_embedding(embedding)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erreur de chiffrement biométrique : {exc}",
        )

    # 5. Sauvegarde en base (mise à jour si déjà existant)
    db_embedding = (
        db.query(FaceEmbedding)
        .filter(FaceEmbedding.user_id == current_student.id)
        .first()
    )

    if db_embedding:
        db_embedding.embedding_encrypted = encrypted_embedding
        action = "mis à jour"
    else:
        db_embedding = FaceEmbedding(
            user_id=current_student.id,
            embedding_encrypted=encrypted_embedding,
        )
        db.add(db_embedding)
        action = "enregistré"

    db.commit()

    return {
        "success": True,
        "message": f"Empreinte faciale {action} avec succès. Chiffrement AES-256-GCM appliqué.",
        "student_id": str(current_student.id),
    }


@router.delete(
    "/face",
    status_code=status.HTTP_200_OK,
    summary="Supprimer l'empreinte faciale (droit à l'oubli RGPD)",
)
def delete_student_face(
    db: Session = Depends(get_db),
    current_student: User = Depends(get_current_student),
):
    """
    [ÉTUDIANT] Supprime l'empreinte faciale enregistrée.

    Implémente le **droit à l'oubli** du RGPD (Article 17).
    Après suppression, l'étudiant ne pourra plus être reconnu automatiquement
    et devra utiliser le pointage manuel auprès de l'enseignant.

    Le consentement RGPD est également révoqué automatiquement.
    """
    db_embedding = (
        db.query(FaceEmbedding)
        .filter(FaceEmbedding.user_id == current_student.id)
        .first()
    )

    if not db_embedding:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Aucune empreinte faciale enregistrée pour cet étudiant.",
        )

    # Supprimer l'embedding
    db.delete(db_embedding)

    # Révoquer le consentement RGPD
    current_student.consent_given = False

    db.commit()

    return {
        "success": True,
        "message": (
            "Empreinte faciale supprimée définitivement. "
            "Consentement RGPD révoqué. "
            "Droit à l'oubli RGPD (Article 17) appliqué."
        ),
    }


@router.get(
    "/status",
    response_model=VisionStatusResponse,
    summary="Vérifier la disponibilité du microservice Vision",
)
async def get_vision_status(
    current_user: User = Depends(get_current_user),
):
    """
    Vérifie si le microservice Vision (YOLO + ArcFace) est opérationnel.

    Utilisé par le frontend pour afficher un avertissement en mode dégradé
    (pointage manuel disponible si le service Vision est indisponible).
    """
    is_available = await check_vision_service_health()

    return VisionStatusResponse(
        vision_service_available=is_available,
        mode="normal" if is_available else "degraded",
        message=(
            "Service Vision opérationnel — reconnaissance faciale disponible."
            if is_available else
            "⚠️ Service Vision indisponible — mode dégradé actif. "
            "La présence peut être validée manuellement par l'enseignant."
        ),
    )
