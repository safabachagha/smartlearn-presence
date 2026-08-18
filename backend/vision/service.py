"""
Client HTTP du microservice Vision pour le backend principal (port 8000).

Ce module NE contient plus de logique IA.
Il délègue toute l'extraction et la comparaison d'embeddings
au microservice Vision (port 8001) via des appels HTTP asynchrones.

Architecture :
    Backend principal (8000) → [HTTP httpx] → Vision Microservice (8001)
                                                  ↓
                                         YOLO v8 + ArcFace buffalo_l
"""

import os
import logging
import numpy as np
import httpx
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

# ─── Configuration ────────────────────────────────────────────────────────────

VISION_SERVICE_URL = os.getenv("VISION_SERVICE_URL", "http://localhost:8001")
FACE_MATCH_THRESHOLD = float(os.getenv("FACE_MATCH_THRESHOLD", "0.50"))
VISION_TIMEOUT_SECONDS = float(os.getenv("VISION_TIMEOUT_SECONDS", "25.0"))


# ─── Client du microservice Vision ───────────────────────────────────────────

async def extract_face_embedding(image_bytes: bytes) -> np.ndarray:
    """
    Envoie une image au microservice Vision et récupère l'embedding ArcFace.

    Appelle : POST http://localhost:8001/extract

    Args:
        image_bytes : Octets d'image (JPEG, PNG...).

    Returns:
        Vecteur np.ndarray float32 (512,), normalisé L2.

    Raises:
        RuntimeError : Microservice inaccessible ou timeout.
        ValueError   : Erreur métier (aucun visage, plusieurs visages...).
    """
    url = f"{VISION_SERVICE_URL}/extract"

    async with httpx.AsyncClient(timeout=VISION_TIMEOUT_SECONDS) as client:
        try:
            response = await client.post(
                url,
                files={"file": ("face.jpg", image_bytes, "image/jpeg")},
            )
        except httpx.ConnectError:
            raise RuntimeError(
                "Le microservice AI Engine (port 8001) est inaccessible. "
                "Lancez-le avec : uvicorn ai_engine.api:app --port 8001"
            )
        except httpx.TimeoutException:
            raise RuntimeError(
                f"Le microservice Vision n'a pas répondu en {VISION_TIMEOUT_SECONDS}s. "
                "Charge CPU trop élevée ou modèle YOLO/ArcFace non chargé."
            )

    if response.status_code == 400:
        detail = response.json().get("detail", "Erreur de traitement de l'image.")
        raise ValueError(detail)
    if response.status_code != 200:
        raise RuntimeError(
            f"Erreur microservice Vision — HTTP {response.status_code} : "
            f"{response.json().get('detail', 'Erreur inconnue')}"
        )

    data = response.json()
    embedding = np.array(data["embedding"], dtype=np.float32)

    logger.info(
        f"[VisionClient] Embedding reçu — "
        f"total: {data.get('total_time_ms', '?')} ms, "
        f"conf: {data.get('confidence', '?'):.3f}, "
        f"latence OK: {data.get('meets_latency_target', '?')}"
    )

    return embedding


def compare_embeddings(
    embedding1: np.ndarray,
    embedding2: np.ndarray,
) -> tuple[float, bool]:
    """
    Compare deux embeddings normalisés par similarité cosinus.

    Calcul purement local (pas d'appel réseau) — O(512) opérations.

    Args:
        embedding1, embedding2 : Vecteurs float32 (512,), normalisés L2.

    Returns:
        Tuple (score ∈ [-1.0, 1.0], is_match: bool).
    """
    score = float(np.dot(embedding1, embedding2))
    rounded_score = round(score, 2)
    return score, rounded_score >= FACE_MATCH_THRESHOLD


async def check_vision_service_health() -> bool:
    """
    Vérifie si le microservice Vision est opérationnel.
    Utilisé dans le mode dégradé pour décider si on active le pointage manuel.

    Returns:
        True si le service répond correctement, False sinon.
    """
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            response = await client.get(f"{VISION_SERVICE_URL}/health")
            return response.status_code == 200
    except Exception:
        return False


