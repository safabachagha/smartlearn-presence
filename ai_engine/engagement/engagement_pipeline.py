"""
Orchestrateur principal du pipeline d'analyse d'engagement étudiant.

Pipeline complet :
    1. YOLOv8n-face → présence (confidence native CNN)
    2. MediaPipe FaceMesh / Bounding box → crop visage 112×112 avec padding 20%
    3. L2CS-Net → regard (yaw, pitch) → score gaussien 2D (σ=20°)
    4. HSEmotion ONNX → expression → valence normalisée
    5. One Euro Filter → lissage temporel adaptatif des 3 métriques
    6. Formule CDC → score d'engagement global [0.0, 100.0]

Formule d'engagement (Cahier des charges section 4.3) :
    engagement = (0.4 × présence + 0.3 × regard + 0.3 × expression) × 100
"""

from __future__ import annotations

import logging
import os
import time
from dataclasses import dataclass
from typing import Optional

import cv2
import numpy as np

from ai_engine.face_recognition.detector import YOLOFaceDetector
from ai_engine.engagement.gaze_l2cs import GazeEstimatorL2CS
from ai_engine.engagement.emotion_hsemotion import EmotionRecognizerHSE
from ai_engine.engagement.smoothing import EngagementSmoother

logger = logging.getLogger(__name__)

# ─── Constantes CDC (UPPER_CASE) ─────────────────────────────────────────────

ALPHA_PRESENCE:   float = float(os.getenv("ENGAGEMENT_ALPHA", "0.4"))
BETA_GAZE:        float = float(os.getenv("ENGAGEMENT_BETA",  "0.3"))
GAMMA_EXPRESSION: float = float(os.getenv("ENGAGEMENT_GAMMA", "0.3"))

ALERT_THRESHOLD:  float = float(os.getenv("ENGAGEMENT_THRESHOLD", "60.0"))
FACE_CROP_SIZE:   int   = 112


@dataclass
class EngagementMetrics:
    """
    Résultat complet de l'analyse d'une frame par le pipeline d'engagement.

    Attributes:
        presence      : Score de présence [0.0, 1.0] — confidence YOLO native.
        gaze          : Score de regard [0.0, 1.0] — gaussienne L2CS (σ=20°).
        expression    : Score d'expression [0.0, 1.0] — valence HSEmotion normalisée.
        engagement    : Score global [0.0, 100.0] — formule CDC section 4.3.
        emotion_label : Classe dominante HSEmotion (ex: 'happiness', 'neutral').
        gaze_direction: Quadrant du regard ('center','left','right','up','down').
        raw_yaw       : Yaw brut L2CS-Net en degrés.
        raw_pitch     : Pitch brut L2CS-Net en degrés.
        raw_valence   : Valence brute HSEmotion ∈ [-1.0, +1.0].
        is_attentive  : True si engagement >= ALERT_THRESHOLD.
        total_time_ms : Latence totale du pipeline en ms.
    """
    presence:       float = 0.0
    gaze:           float = 0.0
    expression:     float = 0.0
    engagement:     float = 0.0
    emotion_label:  str   = "unknown"
    gaze_direction: str   = "unknown"
    raw_yaw:        float = 0.0
    raw_pitch:      float = 0.0
    raw_valence:    float = 0.0
    is_attentive:   bool  = False
    total_time_ms:  float = 0.0

    @classmethod
    def absent(cls, elapsed_ms: float = 0.0) -> "EngagementMetrics":
        """Retourne un résultat zéro pour le cas sans visage détecté."""
        return cls(
            presence=0.0,
            gaze=0.0,
            expression=0.0,
            engagement=0.0,
            emotion_label="absent",
            gaze_direction="unknown",
            raw_yaw=0.0,
            raw_pitch=0.0,
            raw_valence=0.0,
            is_attentive=False,
            total_time_ms=round(elapsed_ms, 2),
        )


class EngagementPipeline:
    """
    Orchestrateur du pipeline d'analyse d'engagement.

    Injecte et orchestre les 4 moteurs IA :
        1. YOLOFaceDetector     → présence + crop
        2. GazeEstimatorL2CS    → regard
        3. EmotionRecognizerHSE → expression
        4. EngagementSmoother   → lissage One Euro Filter

    Pattern Singleton : un seul pipeline par processus.
    """

    _instance: Optional["EngagementPipeline"] = None

    @classmethod
    def get_instance(cls) -> "EngagementPipeline":
        """Retourne l'instance Singleton, en la créant si nécessaire."""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @classmethod
    def reset_instance(cls) -> None:
        """Réinitialise le Singleton (utile pour les tests)."""
        cls._instance = None

    def __init__(self) -> None:
        self._smoother: EngagementSmoother = EngagementSmoother()
        logger.info(
            f"[EngagementPipeline] Initialise — "
            f"alpha={ALPHA_PRESENCE} beta={BETA_GAZE} gamma={GAMMA_EXPRESSION} "
            f"seuil={ALERT_THRESHOLD}%"
        )

    def analyze(
        self,
        frame: np.ndarray,
        timestamp: Optional[float] = None,
    ) -> EngagementMetrics:
        """
        Analyse une frame BGR complète et retourne les métriques d'engagement.
        """
        t0 = time.perf_counter()
        ts = timestamp if timestamp is not None else time.monotonic()

        if frame is None or frame.size == 0:
            logger.warning("[EngagementPipeline] Frame vide recue.")
            return EngagementMetrics.absent()

        # 1. Détection faciale YOLO
        detector   = YOLOFaceDetector.get_instance()
        detections = detector.detect(frame)

        if not detections:
            elapsed = (time.perf_counter() - t0) * 1000
            logger.info(f"[EngagementPipeline] Aucun visage detecte ({elapsed:.0f} ms)")
            return EngagementMetrics.absent(elapsed)

        best     = detections[0]
        presence = float(best.confidence)

        # 2. Crop visage 112×112
        crop = self._crop_face(frame, best.bbox, size=FACE_CROP_SIZE)

        # 3. Gaze (L2CS-Net)
        gaze_engine = GazeEstimatorL2CS.get_instance()
        gaze_score, raw_yaw, raw_pitch, gaze_direction = gaze_engine.estimate(crop)

        # 4. Expression (HSEmotion)
        try:
            emotion_engine = EmotionRecognizerHSE.get_instance()
            emotion_label, expression_score, raw_valence, _ = emotion_engine.predict(crop)
        except RuntimeError:
            logger.warning("[EngagementPipeline] HSEmotion indisponible, expression=0.5")
            emotion_label     = "neutral"
            expression_score  = 0.5
            raw_valence       = 0.0

        # 5. Lissage One Euro Filter
        p_smooth, g_smooth, e_smooth = self._smoother.update(
            presence, gaze_score, expression_score, ts
        )

        # 6. Score global — Formule CDC section 4.3
        engagement = (
            ALPHA_PRESENCE   * p_smooth +
            BETA_GAZE        * g_smooth +
            GAMMA_EXPRESSION * e_smooth
        ) * 100.0

        engagement   = round(float(np.clip(engagement, 0.0, 100.0)), 1)
        is_attentive = engagement >= ALERT_THRESHOLD
        elapsed_ms   = (time.perf_counter() - t0) * 1000

        logger.info(
            f"[EngagementPipeline] P={p_smooth:.3f} G={g_smooth:.3f} E={e_smooth:.3f} "
            f"-> engagement={engagement}/100 | "
            f"dir={gaze_direction} emo={emotion_label} | {elapsed_ms:.0f} ms"
        )

        return EngagementMetrics(
            presence=round(p_smooth, 4),
            gaze=round(g_smooth, 4),
            expression=round(e_smooth, 4),
            engagement=engagement,
            emotion_label=emotion_label,
            gaze_direction=gaze_direction,
            raw_yaw=raw_yaw,
            raw_pitch=raw_pitch,
            raw_valence=round(raw_valence, 4),
            is_attentive=is_attentive,
            total_time_ms=round(elapsed_ms, 2),
        )

    def reset_smoother(self) -> None:
        """Réinitialise le filtre One Euro Filter."""
        self._smoother.reset()
        logger.info("[EngagementPipeline] Smoother reinitialise.")

    @staticmethod
    def _crop_face(
        frame: np.ndarray,
        bbox:  tuple,
        size:  int = FACE_CROP_SIZE,
    ) -> np.ndarray:
        x1, y1, x2, y2 = bbox
        h, w = frame.shape[:2]
        bw, bh = x2 - x1, y2 - y1

        pad_x = int(bw * 0.20)
        pad_y = int(bh * 0.20)

        x1 = max(0, x1 - pad_x)
        y1 = max(0, y1 - pad_y)
        x2 = min(w, x2 + pad_x)
        y2 = min(h, y2 + pad_y)

        if x2 <= x1 or y2 <= y1:
            return cv2.resize(frame, (size, size), interpolation=cv2.INTER_LINEAR)

        crop = frame[y1:y2, x1:x2]
        return cv2.resize(crop, (size, size), interpolation=cv2.INTER_LINEAR)


def get_engagement_pipeline() -> EngagementPipeline:
    """Retourne l'instance Singleton du pipeline d'engagement."""
    return EngagementPipeline.get_instance()
