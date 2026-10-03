from ai_engine.benchmark_logger import log_benchmark
"""
Pipeline principal de traitement facial : YOLO v8 → Crop/Align → ArcFace.

Ce module est le cœur du microservice AI Engine. Il orchestre :
1. Décodage de l'image brute (bytes → numpy BGR)
2. Détection YOLO (validation : exactement 1 visage requis)
3. Recadrage + alignement (112×112, avec landmarks si disponibles)
4. Extraction ArcFace (vecteur 512 dims normalisé L2)
5. Mesure de performance (contrainte < 2 000 ms)

Comparaison d'embeddings (similarité cosinus) :
- Seuil configurable via FACE_MATCH_THRESHOLD (défaut : 0.60)
- Score > 0.70 → correspondance très fiable
- Score 0.60–0.70 → correspondance probable
- Score < 0.60 → personnes différentes
"""

import os
import time
import logging
import numpy as np
import cv2
from dataclasses import dataclass
from typing import Optional

from ai_engine.face_recognition.detector import YOLOFaceDetector, FaceDetection
from ai_engine.face_recognition.embedder import ArcFaceEmbedder

logger = logging.getLogger(__name__)

# ─── Configuration ────────────────────────────────────────────────────────────

LATENCY_TARGET_MS = 2000.0
FACE_MATCH_THRESHOLD = float(os.getenv("FACE_MATCH_THRESHOLD", "0.50"))


# ─── Data Class ───────────────────────────────────────────────────────────────

@dataclass
class PipelineResult:
    """
    Résultat complet du pipeline de traitement facial.

    Attributes:
        embedding           : Vecteur ArcFace 512 dims, normalisé L2.
        detection           : Objet FaceDetection (bbox, confidence, landmarks).
        total_time_ms       : Temps total pipeline (ms).
        yolo_time_ms        : Temps détection YOLO seul (ms).
        arcface_time_ms     : Temps extraction ArcFace seul (ms).
        meets_latency_target: True si total_time_ms < 2 000 ms.
        aligned_with_landmarks: True si l'alignement affine a pu être effectué.
    """
    embedding: np.ndarray
    detection: FaceDetection
    total_time_ms: float
    yolo_time_ms: float
    arcface_time_ms: float
    meets_latency_target: bool
    aligned_with_landmarks: bool


# ─── Fonctions publiques ──────────────────────────────────────────────────────

def decode_image(image_bytes: bytes) -> np.ndarray:
    """
    Décode des octets d'image en matrice OpenCV BGR.

    Args:
        image_bytes : Octets d'une image JPEG, PNG, BMP ou WEBP.

    Returns:
        Image np.ndarray BGR, dtype uint8.

    Raises:
        ValueError : Si l'image est corrompue ou dans un format non supporté.
    """
    nparr = np.frombuffer(image_bytes, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError(
            "Impossible de décoder l'image. "
            "Formats acceptés : JPEG, PNG, BMP, WEBP."
        )
    return img


def process_face_image(image_bytes: bytes) -> PipelineResult:
    """
    Pipeline complet : octets d'image → embedding ArcFace 512 dims.

    Étapes internes :
    1. Décodage de l'image (OpenCV)
    2. Détection YOLO v8 → validation (exactement 1 visage)
    3. Recadrage + alignement (112×112)
       - Avec landmarks YOLO → alignement affine précis (norm_crop InsightFace)
       - Sans landmarks      → recadrage avec padding 20 %
    4. Extraction embedding ArcFace (vecteur 512 dims normalisé L2)
    5. Logging des métriques de performance

    Args:
        image_bytes : Octets d'image brute (JPEG, PNG, BMP...).

    Returns:
        PipelineResult avec embedding, informations de détection et métriques.

    Raises:
        ValueError  : Aucun visage détecté / plusieurs visages / image invalide.
        RuntimeError: Erreur interne d'un modèle.
    """
    pipeline_start = time.perf_counter()

    # ── Étape 1 : Décodage ───────────────────────────────────────────────────
    image = decode_image(image_bytes)
    h, w = image.shape[:2]
    logger.debug(f"[Pipeline] Image décodée : {w}×{h} px")

    # ── Étape 2 : Détection YOLO ─────────────────────────────────────────────
    detector = YOLOFaceDetector.get_instance()
    yolo_start = time.perf_counter()
    detections = detector.detect(image)
    yolo_time_ms = (time.perf_counter() - yolo_start) * 1000
    log_benchmark("yolo_face_detection", yolo_time_ms)

    logger.info(
        f"[YOLO] {len(detections)} visage(s) détecté(s) en {yolo_time_ms:.1f} ms"
    )

    # Validation métier : exactement 1 visage requis
    if len(detections) == 0:
        raise ValueError(
            "Aucun visage détecté. "
            "Conseils : assurez-vous d'être bien éclairé, face à la caméra, "
            "sans objet occultant le visage (masque, chapeau bas...)."
        )
    if len(detections) > 1:
        raise ValueError(
            f"{len(detections)} visages détectés dans l'image. "
            "L'image doit contenir un seul visage (le vôtre)."
        )

    face_detection = detections[0]
    has_landmarks = face_detection.landmarks is not None
    logger.info(
        f"[YOLO] Visage : bbox={face_detection.bbox}, "
        f"conf={face_detection.confidence:.3f}, "
        f"landmarks={'oui (alignement précis)' if has_landmarks else 'non (padding)'}"
    )

    # ── Étape 3 : Recadrage + alignement ─────────────────────────────────────
    face_crop_112 = detector.crop_face(image, face_detection, target_size=112)

    # ── Étape 4 : Extraction ArcFace ─────────────────────────────────────────
    embedder = ArcFaceEmbedder.get_instance()
    arcface_start = time.perf_counter()
    embedding = embedder.get_embedding(face_crop_112)
    arcface_time_ms = (time.perf_counter() - arcface_start) * 1000
    log_benchmark("arcface_face_embedding", arcface_time_ms)

    # ── Étape 5 : Métriques de performance ───────────────────────────────────
    total_time_ms = (time.perf_counter() - pipeline_start) * 1000
    log_benchmark("face_pipeline_ai_total", total_time_ms)
    meets_target = total_time_ms < LATENCY_TARGET_MS

    logger.info(
        f"[Pipeline] ✅ Terminé — "
        f"Total: {total_time_ms:.1f} ms | "
        f"YOLO: {yolo_time_ms:.1f} ms | "
        f"ArcFace: {arcface_time_ms:.1f} ms | "
        f"Contrainte < 2s : {'OK ✅' if meets_target else 'DÉPASSÉE ⚠️'}"
    )

    if not meets_target:
        logger.warning(
            f"[Pipeline] ⚠️ ALERTE PERFORMANCE : "
            f"Traitement en {total_time_ms:.0f} ms (objectif : < {LATENCY_TARGET_MS:.0f} ms). "
            "Vérifiez la charge CPU ou optimisez la résolution d'entrée."
        )

    return PipelineResult(
        embedding=embedding,
        detection=face_detection,
        total_time_ms=round(total_time_ms, 2),
        yolo_time_ms=round(yolo_time_ms, 2),
        arcface_time_ms=round(arcface_time_ms, 2),
        meets_latency_target=meets_target,
        aligned_with_landmarks=has_landmarks,
    )


def compare_embeddings(
    embedding1: np.ndarray,
    embedding2: np.ndarray,
    threshold: Optional[float] = None,
) -> tuple[float, bool]:
    """
    Compare deux embeddings normalisés par similarité cosinus.

    Pour des vecteurs de norme 1 : cos(θ) = embedding1 · embedding2.

    Args:
        embedding1 : Vecteur float32 (512,), normalisé L2.
        embedding2 : Vecteur float32 (512,), normalisé L2.
        threshold  : Seuil de correspondance. Utilise FACE_MATCH_THRESHOLD si None.

    Returns:
        Tuple (score ∈ [-1.0, 1.0], is_match: bool)
    """
    if threshold is None:
        threshold = FACE_MATCH_THRESHOLD

    score = float(np.dot(embedding1, embedding2))
    rounded_score = round(score, 2)
    return score, rounded_score >= threshold
