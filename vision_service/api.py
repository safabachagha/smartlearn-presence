"""
Microservice Vision — FastAPI (port 8001)

Endpoints :
  GET  /health          — Vérification de l'état du service
  POST /extract         — Extraction d'embedding ArcFace depuis une image
  POST /compare         — Comparaison de deux embeddings (similarité cosinus)

Ce microservice est appelé par le backend principal (port 8000) via HTTP.
Il ne communique PAS directement avec la base de données — c'est le backend
principal qui gère la persistance (chiffrement AES-256 + PostgreSQL).
"""

import os
import logging
import time

import numpy as np
from contextlib import asynccontextmanager
from fastapi import FastAPI, UploadFile, File, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from vision_service.pipeline import process_face_image, compare_embeddings

# ─── Logging ──────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(name)-30s | %(levelname)-8s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("vision_service.api")

SUPPORTED_CONTENT_TYPES = {"image/jpeg", "image/png", "image/bmp", "image/webp"}


# ─── Lifespan : pré-chargement des modèles au démarrage ─────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Pré-charge YOLO et ArcFace au démarrage du service (avant la 1ʳᵉ requête).
    Cela garantit que la 1ʳᵉ requête ne paie pas le coût de chargement des modèles.
    """
    logger.info("=" * 60)
    logger.info("SmartLearn Vision Microservice — démarrage")
    logger.info("=" * 60)

    t0 = time.perf_counter()

    # Pré-charger le détecteur YOLO
    logger.info("Pré-chargement du modèle YOLO v8...")
    from vision_service.detector import YOLOFaceDetector
    YOLOFaceDetector.get_instance()

    # Pré-charger l'embedder ArcFace
    logger.info("Pré-chargement du modèle ArcFace buffalo_l...")
    from vision_service.embedder import ArcFaceEmbedder
    ArcFaceEmbedder.get_instance()

    elapsed = (time.perf_counter() - t0) * 1000
    logger.info(f"Modèles prêts en {elapsed:.0f} ms — Service opérationnel ✅")
    logger.info("=" * 60)

    yield  # Le service est actif ici

    logger.info("Arrêt du microservice Vision.")


# ─── Application FastAPI ─────────────────────────────────────────────────────

app = FastAPI(
    title="SmartLearn — Vision Microservice",
    description=(
        "Microservice dédié à la reconnaissance faciale.\n\n"
        "**Pipeline :** YOLO v8 (détection) → ArcFace buffalo_l (embedding 512 dims)\n\n"
        "**Précision ArcFace :** 99.77 % sur benchmark LFW (standard académique mondial)\n\n"
        "**Contrainte de latence :** < 2 000 ms par requête\n\n"
        "**Sécurité :** Ce service ne stocke aucune donnée. "
        "La persistance est assurée par le backend principal (AES-256 + PostgreSQL)."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8000", "http://localhost:8501"],  # Backend + Streamlit
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


# ─── Schémas Pydantic ─────────────────────────────────────────────────────────

class EmbeddingResponse(BaseModel):
    success: bool = True
    embedding: list[float] = Field(..., description="Vecteur ArcFace normalisé L2, 512 dimensions")
    bbox: tuple[int, int, int, int] = Field(..., description="Coordonnées du visage (x1, y1, x2, y2)")
    confidence: float = Field(..., description="Score de confiance YOLO ∈ [0, 1]")
    aligned_with_landmarks: bool = Field(..., description="True = alignement affine précis (meilleure précision)")
    total_time_ms: float = Field(..., description="Temps total du pipeline (ms)")
    yolo_time_ms: float = Field(..., description="Temps détection YOLO (ms)")
    arcface_time_ms: float = Field(..., description="Temps extraction ArcFace (ms)")
    meets_latency_target: bool = Field(..., description="True si traitement < 2 000 ms")
    message: str


class CompareRequest(BaseModel):
    embedding1: list[float] = Field(..., description="Premier embedding ArcFace (512 floats)")
    embedding2: list[float] = Field(..., description="Second embedding ArcFace (512 floats)")
    threshold: float | None = Field(
        default=None,
        description="Seuil de correspondance (défaut : FACE_MATCH_THRESHOLD du .env)"
    )


class CompareResponse(BaseModel):
    similarity_score: float = Field(..., description="Similarité cosinus ∈ [-1.0, 1.0]")
    is_match: bool = Field(..., description="True si score ≥ seuil")
    threshold_used: float = Field(..., description="Seuil appliqué pour la décision")
    interpretation: str = Field(..., description="Interprétation qualitative du score")
    message: str


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    yolo_model_path: str
    arcface_model: str
    face_match_threshold: float
    latency_target_ms: float


# ─── Endpoints ────────────────────────────────────────────────────────────────

@app.get(
    "/health",
    response_model=HealthResponse,
    tags=["Système"],
    summary="Vérification de l'état du service",
)
def health_check():
    """
    Retourne l'état du microservice Vision et sa configuration active.
    Utilisé par le backend principal pour vérifier la disponibilité avant d'appeler /extract.
    """
    return HealthResponse(
        status="healthy",
        service="SmartLearn Vision Microservice",
        version="1.0.0",
        yolo_model_path=os.getenv("YOLO_MODEL_PATH", "./data/models/yolov8n-face.pt"),
        arcface_model="buffalo_l — ArcFace ResNet-100, 512 dims",
        face_match_threshold=float(os.getenv("FACE_MATCH_THRESHOLD", "0.60")),
        latency_target_ms=2000.0,
    )


@app.post(
    "/extract",
    response_model=EmbeddingResponse,
    status_code=status.HTTP_200_OK,
    tags=["Reconnaissance Faciale"],
    summary="Extraire l'embedding ArcFace d'une image",
)
async def extract_embedding(
    file: UploadFile = File(
        ...,
        description="Image JPEG ou PNG contenant exactement un seul visage visible"
    ),
):
    """
    Extrait l'embedding facial ArcFace d'une image.

    **Pipeline :**
    1. Détection du visage via YOLO v8 (validation : exactement 1 visage)
    2. Recadrage 112×112 avec alignement affine (si landmarks disponibles)
    3. Extraction de l'embedding ArcFace (512 dimensions, normalisé L2)

    **Codes d'erreur :**
    - `400` : Aucun visage détecté / plusieurs visages / image invalide
    - `415` : Format d'image non supporté
    - `500` : Erreur interne du modèle IA
    """
    # Validation du type MIME
    if file.content_type not in SUPPORTED_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=(
                f"Format non supporté : '{file.content_type}'. "
                f"Formats acceptés : {', '.join(SUPPORTED_CONTENT_TYPES)}"
            ),
        )

    image_bytes = await file.read()

    if len(image_bytes) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Le fichier image est vide.",
        )

    try:
        result = process_face_image(image_bytes)
    except ValueError as exc:
        # Erreur métier (aucun visage, plusieurs visages, image corrompue...)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )
    except Exception as exc:
        logger.exception("[API] Erreur interne lors du traitement de l'image")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erreur interne du service Vision : {exc}",
        )

    return EmbeddingResponse(
        success=True,
        embedding=result.embedding.tolist(),
        bbox=result.detection.bbox,
        confidence=round(result.detection.confidence, 4),
        aligned_with_landmarks=result.aligned_with_landmarks,
        total_time_ms=result.total_time_ms,
        yolo_time_ms=result.yolo_time_ms,
        arcface_time_ms=result.arcface_time_ms,
        meets_latency_target=result.meets_latency_target,
        message=(
            f"Embedding extrait en {result.total_time_ms:.0f} ms "
            f"({'alignement précis' if result.aligned_with_landmarks else 'recadrage padding'})."
        ),
    )


@app.post(
    "/compare",
    response_model=CompareResponse,
    tags=["Reconnaissance Faciale"],
    summary="Comparer deux embeddings (similarité cosinus)",
)
def compare_two_embeddings(request: CompareRequest):
    """
    Compare deux embeddings ArcFace et retourne leur similarité cosinus.

    **Seuil de correspondance :** configurable via `FACE_MATCH_THRESHOLD` (défaut : 0.60)

    **Interprétation du score :**
    | Score         | Interprétation                    |
    |---------------|-----------------------------------|
    | ≥ 0.70        | Correspondance très fiable        |
    | 0.60 – 0.70   | Correspondance probable           |
    | 0.40 – 0.60   | Résultat incertain                |
    | < 0.40        | Personnes différentes (certain)   |

    Note : ce calcul est local (pas d'appel réseau), ultra-rapide (< 1 ms).
    """
    if len(request.embedding1) != 512 or len(request.embedding2) != 512:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Chaque embedding doit contenir 512 dimensions. "
                f"Reçu : {len(request.embedding1)} et {len(request.embedding2)}."
            ),
        )

    emb1 = np.array(request.embedding1, dtype=np.float32)
    emb2 = np.array(request.embedding2, dtype=np.float32)

    threshold = request.threshold or float(os.getenv("FACE_MATCH_THRESHOLD", "0.60"))
    score, is_match = compare_embeddings(emb1, emb2, threshold=threshold)

    # Interprétation qualitative du score
    if score >= 0.70:
        interpretation = "Correspondance très fiable — même personne"
    elif score >= 0.60:
        interpretation = "Correspondance probable — même personne"
    elif score >= 0.40:
        interpretation = "Résultat incertain — mauvaise photo ou éclairage"
    else:
        interpretation = "Personnes différentes"

    return CompareResponse(
        similarity_score=round(score, 6),
        is_match=is_match,
        threshold_used=threshold,
        interpretation=interpretation,
        message=(
            f"{'✅ Correspondance' if is_match else '❌ Non-correspondance'} "
            f"(score: {score:.4f}, seuil: {threshold})"
        ),
    )
