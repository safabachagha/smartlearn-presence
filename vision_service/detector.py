"""
Module de détection de visages basé sur YOLO v8.

Architecture :
- Modèle : yolov8n-face.pt (nano, optimisé vitesse sur CPU)
- Sortie  : bounding boxes + score de confiance + landmarks (si disponibles)
- Pattern : Singleton — un seul modèle chargé en mémoire pour tout le service

Contrainte de performance : détection seule < 500 ms (objectif global < 2s).
"""

import os
import time
import logging
import numpy as np
import cv2
from dataclasses import dataclass, field
from typing import Optional

from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

# ─── Configuration ────────────────────────────────────────────────────────────

YOLO_MODEL_PATH = os.getenv("YOLO_MODEL_PATH", "./data/models/yolov8n-face.pt")
YOLO_CONFIDENCE_THRESHOLD = float(os.getenv("YOLO_CONFIDENCE_THRESHOLD", "0.50"))

# URL de téléchargement du modèle yolov8n-face (ElenaRyumina/MASAI_models sur Hugging Face)
YOLO_FACE_MODEL_URL = (
    "https://huggingface.co/ElenaRyumina/MASAI_models/resolve/main/yolov8n-face.pt"
)


# ─── Data Class ───────────────────────────────────────────────────────────────

@dataclass
class FaceDetection:
    """
    Résultat d'une détection de visage par YOLO.

    Attributes:
        bbox        : (x1, y1, x2, y2) en pixels dans l'image source.
        confidence  : Score de confiance YOLO ∈ [0, 1].
        landmarks   : 5 points clés (œil gauche, œil droit, nez, bouche gauche,
                      bouche droite) en coordonnées pixel, ou None si le modèle
                      ne les fournit pas.
    """
    bbox: tuple[int, int, int, int]
    confidence: float
    landmarks: Optional[np.ndarray] = field(default=None)   # shape (5, 2) si présent


# ─── Détecteur ────────────────────────────────────────────────────────────────

class YOLOFaceDetector:
    """
    Détecteur de visages YOLO v8 — implémentation Singleton.

    Usage :
        detector = YOLOFaceDetector.get_instance()
        detections = detector.detect(image_bgr)
        crop = detector.crop_face(image_bgr, detections[0])
    """

    _instance: Optional["YOLOFaceDetector"] = None

    @classmethod
    def get_instance(cls) -> "YOLOFaceDetector":
        """Retourne l'instance unique, en la créant si nécessaire."""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def __init__(self) -> None:
        from ultralytics import YOLO

        model_path = self._ensure_model_exists(YOLO_MODEL_PATH)

        logger.info(f"[YOLO] Chargement du modèle : {model_path}")
        t0 = time.perf_counter()
        self._model = YOLO(model_path)
        elapsed_ms = (time.perf_counter() - t0) * 1000
        logger.info(f"[YOLO] Modèle prêt en {elapsed_ms:.0f} ms")

    # ── Méthodes publiques ───────────────────────────────────────────────────

    def detect(self, image: np.ndarray) -> list[FaceDetection]:
        """
        Détecte tous les visages dans une image BGR.

        Args:
            image : Image OpenCV BGR (np.ndarray), shape (H, W, 3).

        Returns:
            Liste de FaceDetection triée par score de confiance décroissant.
            Retourne une liste vide si aucun visage n'est détecté.
        """
        results = self._model(
            image,
            verbose=False,
            conf=YOLO_CONFIDENCE_THRESHOLD,
        )

        detections: list[FaceDetection] = []

        for result in results:
            has_keypoints = (
                result.keypoints is not None
                and result.keypoints.xy is not None
                and len(result.keypoints.xy) > 0
            )

            for i, box in enumerate(result.boxes):
                x1, y1, x2, y2 = map(int, box.xyxy[0].cpu().numpy())
                conf = float(box.conf[0].cpu().numpy())

                # Landmarks : 5 points faciaux si le modèle les fournit
                landmarks: Optional[np.ndarray] = None
                if has_keypoints and i < len(result.keypoints.xy):
                    kp = result.keypoints.xy[i].cpu().numpy()  # (5, 2)
                    # Vérifier que les landmarks sont valides (non nuls)
                    if kp.shape == (5, 2) and not np.all(kp == 0):
                        landmarks = kp.astype(np.float32)

                detections.append(FaceDetection(
                    bbox=(x1, y1, x2, y2),
                    confidence=conf,
                    landmarks=landmarks,
                ))

        # Trier par confiance décroissante : le visage le plus sûr en premier
        return sorted(detections, key=lambda d: d.confidence, reverse=True)

    def crop_face(
        self,
        image: np.ndarray,
        detection: FaceDetection,
        target_size: int = 112,
    ) -> np.ndarray:
        """
        Recadre le visage et le prépare pour ArcFace (112×112 BGR).

        Stratégie :
        - Si landmarks disponibles → alignement affine précis (meilleure précision)
        - Sinon              → recadrage avec padding adaptatif (robuste)

        Args:
            image       : Image source BGR.
            detection   : FaceDetection retourné par detect().
            target_size : Taille de sortie (112 pour ArcFace standard).

        Returns:
            Image BGR de taille (target_size × target_size).
        """
        if detection.landmarks is not None:
            return self._align_with_landmarks(image, detection.landmarks, target_size)
        return self._crop_with_padding(image, detection.bbox, target_size)

    # ── Méthodes privées ─────────────────────────────────────────────────────

    @staticmethod
    def _align_with_landmarks(
        image: np.ndarray,
        landmarks: np.ndarray,
        target_size: int,
    ) -> np.ndarray:
        """
        Alignement affine standard ArcFace basé sur les 5 landmarks.
        Utilise norm_crop d'InsightFace (transformation affine vers un template fixe).
        """
        try:
            from insightface.utils.face_align import norm_crop
            return norm_crop(image, landmarks, target_size)
        except Exception as e:
            logger.warning(
                f"[YOLO] Alignement landmarks échoué ({e}), bascule sur recadrage padding."
            )
            # Calculer bbox à partir des landmarks en fallback
            x1 = int(landmarks[:, 0].min())
            y1 = int(landmarks[:, 1].min())
            x2 = int(landmarks[:, 0].max())
            y2 = int(landmarks[:, 1].max())
            return YOLOFaceDetector._crop_with_padding(
                image, (x1, y1, x2, y2), target_size
            )

    @staticmethod
    def _crop_with_padding(
        image: np.ndarray,
        bbox: tuple[int, int, int, int],
        target_size: int,
        padding_ratio: float = 0.20,
    ) -> np.ndarray:
        """
        Recadrage avec 20 % de padding pour inclure front et menton.
        Garantit que le crop reste dans les limites de l'image.
        """
        x1, y1, x2, y2 = bbox
        h, w = image.shape[:2]
        bw, bh = x2 - x1, y2 - y1

        pad_x = int(bw * padding_ratio)
        pad_y = int(bh * padding_ratio)

        x1 = max(0, x1 - pad_x)
        y1 = max(0, y1 - pad_y)
        x2 = min(w, x2 + pad_x)
        y2 = min(h, y2 + pad_y)

        crop = image[y1:y2, x1:x2]
        return cv2.resize(crop, (target_size, target_size), interpolation=cv2.INTER_LINEAR)

    @staticmethod
    def _ensure_model_exists(model_path: str) -> str:
        """
        Vérifie que le modèle YOLO est présent.
        Si absent, propose le téléchargement automatique.

        Returns:
            Chemin vers le modèle (local ou nom ultralytics pour auto-download).
        """
        if os.path.exists(model_path):
            return model_path

        logger.warning(
            f"[YOLO] Modèle introuvable : {model_path}\n"
            f"  → Tentative de téléchargement depuis : {YOLO_FACE_MODEL_URL}"
        )

        try:
            import urllib.request
            os.makedirs(os.path.dirname(model_path) if os.path.dirname(model_path) else ".", exist_ok=True)
            urllib.request.urlretrieve(YOLO_FACE_MODEL_URL, model_path)
            logger.info(f"[YOLO] Modèle téléchargé avec succès : {model_path}")
            return model_path
        except Exception as e:
            logger.error(
                f"[YOLO] Téléchargement échoué : {e}\n"
                "  → Exécutez manuellement : python scripts/download_models.py"
            )
            # Dernier recours : laisser ultralytics gérer (il a ses propres modèles)
            logger.warning("[YOLO] Bascule sur yolov8n.pt (modèle généraliste).")
            return "yolov8n.pt"
