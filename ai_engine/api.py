"""
AI Engine — FastAPI (port 8001)

Endpoints :
  GET  /health              — Vérification de l'état du service
  POST /extract             — Extraction d'embedding ArcFace depuis une image
  POST /compare             — Comparaison de deux embeddings (similarité cosinus)
  POST /analyze-engagement  — Analyse d'engagement (YOLO + L2CS-Net + HSEmotion + OneEuroFilter + Formule CDC)

Ce microservice est appelé par le backend principal (port 8000) via HTTP.
Il ne communique PAS directement avec la base de données — c'est le backend
principal qui gère la persistance.
"""

from __future__ import annotations

import asyncio
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
import logging
import os
import time
from typing import Dict, List, Optional, Tuple

import cv2
from fastapi import FastAPI, File, HTTPException, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
import numpy as np
from pydantic import BaseModel, Field

from ai_engine.engagement.engagement_pipeline import get_engagement_pipeline
from ai_engine.face_recognition.pipeline import compare_embeddings, process_face_image

# ─── Logging ──────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(name)-30s | %(levelname)-8s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("ai_engine.api")

SUPPORTED_CONTENT_TYPES = {"image/jpeg", "image/png", "image/bmp", "image/webp"}


# ─── Lifespan : pré-chargement des modèles au démarrage ─────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Pré-charge YOLO, ArcFace, L2CS-Net et HSEmotion au démarrage.
    """
    logger.info("=" * 60)
    logger.info("SmartLearn AI Engine — démarrage")
    logger.info("=" * 60)

    t0 = time.perf_counter()

    # Pré-charger le détecteur YOLO
    logger.info("Pré-chargement du modèle YOLO v8...")
    from ai_engine.face_recognition.detector import YOLOFaceDetector
    YOLOFaceDetector.get_instance()

    # Pré-charger l'embedder ArcFace
    logger.info("Pré-chargement du modèle ArcFace...")
    from ai_engine.face_recognition.embedder import ArcFaceEmbedder
    ArcFaceEmbedder.get_instance()

    # Initialiser le pipeline d'engagement (L2CS-Net + HSEmotion + OneEuroFilter)
    logger.info("Initialisation du pipeline d'engagement...")
    pipeline = get_engagement_pipeline()

    # Préchauffage (warm-up) des moteurs IA pour garantir < 2 000 ms dès le 1er appel
    logger.info("Préchauffage (warm-up) des moteurs IA...")
    try:
        dummy_frame = np.zeros((320, 320, 3), dtype=np.uint8)
        dummy_crop = np.zeros((112, 112, 3), dtype=np.uint8)
        YOLOFaceDetector.get_instance().detect(dummy_frame)
        ArcFaceEmbedder.get_instance().get_embedding(dummy_crop)
        pipeline.analyze(dummy_frame)
        logger.info("Warm-up terminé avec succès — Réseaux préchauffés !")
    except Exception as e_warm:
        logger.warning(f"Note warm-up : {e_warm}")

    elapsed = (time.perf_counter() - t0) * 1000
    logger.info(f"Modèles prêts et préchauffés en {elapsed:.0f} ms — Service opérationnel ✅")
    logger.info("=" * 60)

    yield

    logger.info("Arrêt du AI Engine.")


# ─── Application FastAPI ─────────────────────────────────────────────────────

app = FastAPI(
    title="SmartLearn — AI Engine",
    description=(
        "Microservice dédié à la reconnaissance faciale et l'analyse d'engagement.\n\n"
        "**Pipeline Engagement :** YOLOv8n-face → L2CS-Net → HSEmotion → OneEuroFilter → Formule CDC"
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    #allow_origins=["http://localhost:8000", "http://localhost:8501"],
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─── Schémas Pydantic Reconnaissance Faciale ─────────────────────────────────

class EmbeddingResponse(BaseModel):
    success: bool = True
    embedding: List[float] = Field(..., description="Vecteur ArcFace normalisé L2, 512 dimensions")
    bbox: Tuple[int, int, int, int] = Field(..., description="Coordonnées du visage (x1, y1, x2, y2)")
    confidence: float = Field(..., description="Score de confiance YOLO ∈ [0, 1]")
    aligned_with_landmarks: bool = Field(..., description="True = alignement affine précis")
    total_time_ms: float = Field(..., description="Temps total du pipeline (ms)")
    yolo_time_ms: float = Field(..., description="Temps détection YOLO (ms)")
    arcface_time_ms: float = Field(..., description="Temps extraction ArcFace (ms)")
    meets_latency_target: bool = Field(..., description="True si traitement < 2 000 ms")
    message: str


class CompareRequest(BaseModel):
    embedding1: List[float] = Field(..., description="Premier embedding ArcFace (512 floats)")
    embedding2: List[float] = Field(..., description="Second embedding ArcFace (512 floats)")
    threshold: Optional[float] = Field(
        default=None,
        description="Seuil de correspondance (défaut : FACE_MATCH_THRESHOLD)"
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


# ─── Schémas Pydantic Engagement ─────────────────────────────────────────────

class EngagementResponse(BaseModel):
    presence_score: float = Field(..., description="Score de présence [0.0, 1.0]")
    gaze_score: float = Field(..., description="Score de regard gaussien [0.0, 1.0]")
    expression_score: float = Field(..., description="Score d'expression [0.0, 1.0]")
    engagement_score: float = Field(..., description="Score d'engagement CDC [0.0, 100.0]")
    is_attentive: bool = Field(..., description="True si engagement >= threshold")
    emotion_label: str = Field(..., description="Émotion dominante")
    gaze_direction: str = Field(..., description="Direction du regard (quadrants)")
    raw_yaw: float = Field(..., description="Yaw brut L2CS en degrés")
    raw_pitch: float = Field(..., description="Pitch brut L2CS en degrés")
    raw_valence: float = Field(..., description="Valence brute HSEmotion [-1, +1]")
    total_time_ms: float = Field(..., description="Temps de traitement en ms")
    message: str


# ─── Endpoints ────────────────────────────────────────────────────────────────

@app.get("/health", response_model=HealthResponse, tags=["Système"])
def health_check():
    return HealthResponse(
        status="healthy",
        service="SmartLearn AI Engine",
        version="1.0.0",
        yolo_model_path=os.getenv("YOLO_MODEL_PATH", "./data/models/yolov8n-face.pt"),
        arcface_model="buffalo_l — ArcFace ResNet-100, 512 dims",
        face_match_threshold=float(os.getenv("FACE_MATCH_THRESHOLD", "0.50")),
        latency_target_ms=200.0,
    )


@app.post("/extract", response_model=EmbeddingResponse, status_code=status.HTTP_200_OK, tags=["Reconnaissance Faciale"])
async def extract_embedding(file: UploadFile = File(...)):
    if file.content_type not in SUPPORTED_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Format non supporté : '{file.content_type}'.",
        )
    image_bytes = await file.read()
    if len(image_bytes) == 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Image vide.")

    try:
        result = process_face_image(image_bytes)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except Exception as exc:
        logger.exception("[API] Erreur extraction embedding")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc))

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
        message=f"Embedding extrait en {result.total_time_ms:.0f} ms.",
    )


@app.post("/compare", response_model=CompareResponse, tags=["Reconnaissance Faciale"])
def compare_two_embeddings(request: CompareRequest):
    if len(request.embedding1) != 512 or len(request.embedding2) != 512:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Embeddings doivent faire 512 dims.")

    emb1 = np.array(request.embedding1, dtype=np.float32)
    emb2 = np.array(request.embedding2, dtype=np.float32)
    threshold = request.threshold or float(os.getenv("FACE_MATCH_THRESHOLD", "0.50"))
    score, is_match = compare_embeddings(emb1, emb2, threshold=threshold)

    interpretation = "Correspondance très fiable" if score >= 0.70 else "Autre"

    return CompareResponse(
        similarity_score=round(score, 6),
        is_match=is_match,
        threshold_used=threshold,
        interpretation=interpretation,
        message=f"{'Match' if is_match else 'No match'} (score: {score:.4f})",
    )


@app.post("/analyze-engagement", response_model=EngagementResponse, tags=["Analyse d'Engagement"])
async def analyze_engagement(
    file: UploadFile = File(...),
    student_id: Optional[str] = None,
):
    """
    Analyse de frame par le Pipeline d'Engagement (YOLO + L2CS-Net + HSEmotion + OneEuroFilter + Formule CDC).

    Le paramètre student_id (query param optionnel) permet d'isoler le filtre
    One Euro Filter par étudiant, évitant toute contamination entre apprenants
    lors d'une séance avec plusieurs étudiants simultanés.
    """
    if file.content_type not in SUPPORTED_CONTENT_TYPES:
        raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail=f"Format non supporté '{file.content_type}'.")

    image_bytes = await file.read()
    if len(image_bytes) == 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Image vide.")

    nparr = np.frombuffer(image_bytes, np.uint8)
    image_bgr = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if image_bgr is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Image corrompue.")

    loop = asyncio.get_event_loop()
    try:
        pipeline = get_engagement_pipeline()
        ts = time.monotonic()
        with ThreadPoolExecutor(max_workers=1) as ex:
            res = await loop.run_in_executor(
                ex,
                lambda: pipeline.analyze(image_bgr, ts, student_id)
            )
    except Exception as exc:
        logger.exception("[API] Erreur lors de l'analyse d'engagement")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Erreur d'analyse : {exc}")

    return EngagementResponse(
        presence_score=res.presence,
        gaze_score=res.gaze,
        expression_score=res.expression,
        engagement_score=res.engagement,
        is_attentive=res.is_attentive,
        emotion_label=res.emotion_label,
        gaze_direction=res.gaze_direction,
        raw_yaw=res.raw_yaw,
        raw_pitch=res.raw_pitch,
        raw_valence=res.raw_valence,
        total_time_ms=res.total_time_ms,
        message=f"Engagement {res.engagement:.1f}/100 ({res.emotion_label}, gaze: {res.gaze_direction})",
    )
