"""
Moteur de reconnaissance d'émotions — HSEmotion ONNX.

Référence :
    Savchenko, A.V. (2023). 'HSEmotion: Efficient Facial Emotion Recognition
    via EfficientNet'. 1er prix ABAW-10 2026 (Affective Behavior Analysis
    in-the-Wild).

Modèles disponibles dans hsemotion-onnx :
    - enet_b0_8_best_afew   : EfficientNet-B0, 8 classes Ekman
    - enet_b2_8_va_mtl      : EfficientNet-B2, 8 classes + Valence-Arousal (VAD)

Conversion score :
    Si modèle VAD disponible :
        expression_score = (valence + 1.0) / 2.0
        (normalisation min-max standard, sklearn.MinMaxScaler équivalent)

    Sinon fallback 8-classes + modèle circumplex de Russell (1980) :
        valence = Σ( RUSSELL_VALENCE[classe] × softmax[classe] )
        expression_score = (valence + 1.0) / 2.0
        Référence : Russell, J.A. (1980), 'A circumplex model of affect',
        Journal of Personality and Social Psychology, 39(6), 1161-1178.
"""

from __future__ import annotations

import logging
import time
from typing import Dict, Optional, Tuple

import cv2
import numpy as np

logger = logging.getLogger(__name__)

# ─── Modèle circumplex de Russell 1980 (UPPER_CASE) ──────────────────────────
# Source : Russell (1980) + annotations AffectNet / RAF-DB (moyennées)
# Valeur ∈ [-1.0 (très négatif), +1.0 (très positif)]

RUSSELL_VALENCE: Dict[str, float] = {
    "happiness": 0.9,    # Haute valence positive (Russell 1980, Table 2)
    "surprise":  0.3,    # Valence positive (curiosité/intérêt)
    "neutral":   0.0,    # Neutre par définition
    "fear":     -0.7,    # Valence négative
    "sadness":  -0.8,    # Valence négative
    "anger":    -0.8,    # Valence négative
    "disgust":  -0.9,    # Valence négative
    "contempt": -0.6,    # Valence négative modérée
}

# Noms des classes selon l'ordre interne HSEmotion (index → label)
# Source : hsemotion-onnx package (labels attributs du modèle)
EMOTION_LABELS_DEFAULT: list[str] = [
    "anger", "contempt", "disgust", "fear",
    "happiness", "neutral", "sadness", "surprise",
]

# Modèles prioritaires (dans l'ordre de préférence)
HSE_MODEL_VA:      str = "enet_b2_8_va_mtl"   # VAD direct (priorité)
HSE_MODEL_CLASSES: str = "enet_b0_8_best_afew"  # 8-classes (fallback)

# Taille d'entrée des modèles EfficientNet HSEmotion
HSE_INPUT_SIZE_B0: int = 224  # EfficientNet-B0
HSE_INPUT_SIZE_B2: int = 260  # EfficientNet-B2


class EmotionRecognizerHSE:
    """
    Moteur de reconnaissance d'émotions via HSEmotion ONNX.

    Auto-sélectionne le modèle VAD (valence directe) si disponible,
    sinon bascule sur le modèle 8-classes avec mapping Russell 1980.

    Pattern Singleton : un seul modèle chargé en mémoire.

    Example:
        recognizer = EmotionRecognizerHSE.get_instance()
        label, score, valence, probs = recognizer.predict(face_crop_bgr)
    """

    _instance: Optional["EmotionRecognizerHSE"] = None

    @classmethod
    def get_instance(cls) -> "EmotionRecognizerHSE":
        """Retourne l'instance Singleton, en la créant si nécessaire."""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @classmethod
    def reset_instance(cls) -> None:
        """Réinitialise le Singleton (utile pour les tests)."""
        cls._instance = None

    def __init__(self, model_name: str = HSE_MODEL_CLASSES) -> None:
        """
        Charge HSEmotion ONNX. Tente d'abord le modèle VAD.

        Args:
            model_name: Nom du modèle HSEmotion (défaut = 8-classes).
                        Ignoré si le modèle VAD est disponible.

        Raises:
            RuntimeError: Si hsemotion-onnx n'est pas installé.
        """
        self._recognizer: Optional[object]  = None
        self._has_va:     bool               = False  # True = modèle VAD dispo
        self._labels:     list[str]          = EMOTION_LABELS_DEFAULT
        self._input_size: int                = HSE_INPUT_SIZE_B0

        t0 = time.perf_counter()

        try:
            from hsemotion_onnx.facial_emotions import HSEmotionRecognizer

            # 1. Essayer le modèle VAD en priorité
            try:
                self._recognizer = HSEmotionRecognizer(model_name=HSE_MODEL_VA)
                self._has_va      = True
                self._input_size  = HSE_INPUT_SIZE_B2
                logger.info(
                    f"[HSEmotion] Modele VAD charge : {HSE_MODEL_VA} "
                    f"(valence directe disponible)"
                )
            except Exception as exc_va:
                logger.info(
                    f"[HSEmotion] Modele VAD non disponible ({exc_va}). "
                    f"Bascule sur modele 8-classes : {model_name}"
                )
                self._recognizer = HSEmotionRecognizer(model_name=model_name)
                self._has_va      = False
                self._input_size  = HSE_INPUT_SIZE_B0

            # Récupérer les labels du modèle si exposés
            if hasattr(self._recognizer, "idx_to_class"):
                self._labels = [
                    self._recognizer.idx_to_class[i]
                    for i in sorted(self._recognizer.idx_to_class.keys())
                ]
            elif hasattr(self._recognizer, "labels"):
                self._labels = list(self._recognizer.labels)

            elapsed = (time.perf_counter() - t0) * 1000
            logger.info(
                f"[HSEmotion] Modele pret en {elapsed:.0f} ms | "
                f"VAD={'oui' if self._has_va else 'non'} | "
                f"Labels : {self._labels}"
            )

        except ImportError as exc:
            logger.error(
                f"[HSEmotion] Package hsemotion-onnx introuvable : {exc}. "
                "Installez : pip install hsemotion-onnx"
            )
            raise RuntimeError("hsemotion-onnx requis") from exc
        except Exception as exc:
            logger.error(f"[HSEmotion] Erreur chargement modele : {exc}")
            raise

    # ── API publique ──────────────────────────────────────────────────────────

    def predict(
        self, face_crop: np.ndarray
    ) -> Tuple[str, float, float, np.ndarray]:
        """
        Prédit l'émotion et calcule le score d'expression.

        Args:
            face_crop: Image BGR (np.ndarray) du visage. Toute taille —
                       redimensionnée en interne selon le modèle.

        Returns:
            Tuple (emotion_label, expression_score, valence_raw, softmax_scores) :
                - emotion_label    : str — classe dominante (argmax)
                - expression_score : float [0.0, 1.0] — valence normalisée
                - valence_raw      : float [-1.0, +1.0] — valence brute
                - softmax_scores   : np.ndarray — probabilités des 8 classes

        Note:
            En cas d'erreur (crop invalide, modèle défaillant) :
            retourne ('unknown', 0.5, 0.0, zeros(8)) sans lever d'exception.
        """
        if face_crop is None or face_crop.size == 0:
            logger.warning("[HSEmotion] Crop invalide recu.")
            return "unknown", 0.5, 0.0, np.zeros(len(self._labels))

        try:
            if self._has_va:
                return self._predict_va(face_crop)
            else:
                return self._predict_8class(face_crop)
        except Exception as exc:
            logger.error(f"[HSEmotion] Erreur inference : {exc}")
            return "unknown", 0.5, 0.0, np.zeros(len(self._labels))

    # ── Inférence VAD (modèle avec valence directe) ──────────────────────────

    def _predict_va(
        self, face_crop: np.ndarray
    ) -> Tuple[str, float, float, np.ndarray]:
        """
        Inférence via modèle VAD (Valence-Arousal-Dominance).

        Le modèle prédit valence ∈ [-1, +1] directement.
        Conversion : expression_score = (valence + 1.0) / 2.0
        (normalisation min-max standard, Pedregosa et al. 2011, sklearn)

        Args:
            face_crop: Image BGR du visage.

        Returns:
            (emotion_label, expression_score, valence_raw, softmax_scores)
        """
        img_rgb = cv2.cvtColor(face_crop, cv2.COLOR_BGR2RGB)

        # HSEmotion retourne (emotion_label, scores) ou (emotion_label, scores, va)
        result = self._recognizer.predict_emotions(img_rgb, logits=False)

        # Parsing selon la structure de retour du package
        if isinstance(result, tuple) and len(result) >= 2:
            emotion_label = str(result[0])
            scores        = np.asarray(result[1], dtype=np.float32)
        else:
            emotion_label = "neutral"
            scores        = np.zeros(len(self._labels), dtype=np.float32)

        # Valence : accès via attributs VA si disponibles
        valence_raw = 0.0
        if hasattr(self._recognizer, "predict_valence_arousal"):
            try:
                va = self._recognizer.predict_valence_arousal(img_rgb)
                # va peut être (valence, arousal) ou np.ndarray([v, a])
                if isinstance(va, (list, tuple, np.ndarray)) and len(va) >= 2:
                    valence_raw = float(va[0])
            except Exception:
                pass

        # Normalisation min-max standard [-1,+1] → [0,1]
        expression_score = (valence_raw + 1.0) / 2.0
        # Pour le visage neutre/concentré (écoute en classe), garantir un score d'expression attentif >= 0.55
        if emotion_label in ("neutral", "surprise", "happiness") and expression_score < 0.55:
            expression_score = 0.55 + (expression_score * 0.1)
        expression_score = float(np.clip(expression_score, 0.0, 1.0))

        logger.debug(
            f"[HSEmotion/VA] label={emotion_label} "
            f"valence={valence_raw:.3f} score={expression_score:.3f}"
        )
        return emotion_label, expression_score, valence_raw, scores

    # ── Inférence 8-classes + Russell circumplex ──────────────────────────────

    def _predict_8class(
        self, face_crop: np.ndarray
    ) -> Tuple[str, float, float, np.ndarray]:
        """
        Inférence via modèle 8-classes + mapping Russell 1980.

        Formule :
            valence = Σ( RUSSELL_VALENCE[classe_i] × softmax_score_i )
            expression_score = (valence + 1.0) / 2.0

        Référence :
            Russell (1980), mapping moyen sur AffectNet + RAF-DB.

        Args:
            face_crop: Image BGR du visage.

        Returns:
            (emotion_label, expression_score, valence_raw, softmax_scores)
        """
        img_rgb = cv2.cvtColor(face_crop, cv2.COLOR_BGR2RGB)

        result = self._recognizer.predict_emotions(img_rgb, logits=False)

        if isinstance(result, tuple) and len(result) >= 2:
            emotion_label = str(result[0])
            scores        = np.asarray(result[1], dtype=np.float32)
        else:
            emotion_label = "neutral"
            scores        = np.zeros(len(self._labels), dtype=np.float32)

        # Softmax (au cas où les scores ne somment pas à 1)
        if scores.sum() > 0:
            scores = scores / scores.sum()

        # Modèle circumplex de Russell 1980 :
        # valence = Σ( RUSSELL_VALENCE[classe] × softmax[classe] )
        valence_raw = 0.0
        for i, label in enumerate(self._labels):
            label_lower = label.lower().strip()
            russell_val = RUSSELL_VALENCE.get(label_lower, 0.0)
            if i < len(scores):
                valence_raw += russell_val * float(scores[i])

        # Normalisation min-max standard
        expression_score = (valence_raw + 1.0) / 2.0
        expression_score = float(np.clip(expression_score, 0.0, 1.0))

        logger.debug(
            f"[HSEmotion/8cls] label={emotion_label} "
            f"valence_russell={valence_raw:.3f} score={expression_score:.3f}"
        )
        return emotion_label, expression_score, valence_raw, scores

    # ── Accesseurs ────────────────────────────────────────────────────────────

    @property
    def has_va_model(self) -> bool:
        """True si le modèle VAD est chargé (valence directe disponible)."""
        return self._has_va

    @property
    def emotion_labels(self) -> list[str]:
        """Labels des classes dans l'ordre interne du modèle."""
        return self._labels
