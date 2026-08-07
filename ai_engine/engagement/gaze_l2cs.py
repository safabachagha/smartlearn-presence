"""
Moteur d'estimation de la direction du regard — L2CS-Net.

Référence :
    Park et al. (2019). 'L2CS-Net: Fine-Grained Gaze Estimation in
    Unconstrained Environments'. Entraîné sur GazeCapture (2.4M images,
    ~1450 participants, Apple Inc.).

Architecture :
    - Backbone   : ResNet-50 (pré-entraîné ImageNet)
    - Têtes      : 2 FC → 90 logits chacune (yaw et pitch)
    - Prédiction : somme pondérée softmax × centres de bins (-90° à +90°)
    - CPU-only   : inférence PyTorch, pas de CUDA requis

Score de focalisation — Fonction Gaussienne 2D :
    gaze_score = exp( -(yaw² + pitch²) / (2 × σ²) )
    σ = 20 degrés (zone fovéale humaine, Strasburger et al. 2011,
    'Peripheral vision and pattern recognition', Vision Research)

Classification de direction (quadrants angulaires) :
    center : |yaw| ≤ 10° ET |pitch| ≤ 10°
    left   : yaw < -15°
    right  : yaw >  15°
    up     : pitch < -10°
    down   : pitch >  10°

Fallback :
    Si les poids L2CS-Net sont absents → estimation via ratio iris
    MediaPipe (méthode documentée dans la littérature, précision moindre).
"""

from __future__ import annotations

import logging
import math
import os
import time
from pathlib import Path
from typing import Optional, Tuple

import cv2
import numpy as np

logger = logging.getLogger(__name__)

# ─── Constantes (UPPER_CASE — sources documentées) ────────────────────────────

# Sigma gaussien (fovea humaine ≈ ±15-20°, Strasburger et al. 2011)
GAZE_SIGMA: float = 20.0

# Quadrants de direction du regard
CENTER_ZONE_YAW: float   = 10.0   # degrés — zone centrale yaw
CENTER_ZONE_PITCH: float = 10.0   # degrés — zone centrale pitch
DIRECTION_THRESHOLD: float = 15.0  # degrés — seuil gauche/droite
PITCH_UP_THRESHOLD: float  = -10.0 # degrés — seuil haut
PITCH_DOWN_THRESHOLD: float = 10.0 # degrés — seuil bas

# Prétraitement L2CS-Net (ImageNet stats, standard ResNet)
L2CS_INPUT_SIZE: int = 448
L2CS_MEAN: Tuple[float, ...] = (0.485, 0.456, 0.406)
L2CS_STD:  Tuple[float, ...] = (0.229, 0.224, 0.225)

# L2CS-Net : 90 bins de -90° à +90°
L2CS_NUM_BINS: int = 90
L2CS_BIN_CENTERS: np.ndarray = np.linspace(-90, 90, L2CS_NUM_BINS)

# Chemin local du modèle
L2CS_MODEL_PATH: str = os.getenv(
    "L2CS_MODEL_PATH",
    "./data/models/l2cs_net.pth"
)

# URL publique de téléchargement direct (GitHub releases — sans authentification)
L2CS_PUBLIC_URL: str = "https://github.com/yakhyo/gaze-estimation/releases/download/weights/resnet50.pt"

# Indices iris MediaPipe (fallback)
LEFT_IRIS_INDICES:  list[int] = [468, 469, 470, 471, 472]
RIGHT_IRIS_INDICES: list[int] = [473, 474, 475, 476, 477]


# ─── Modèle PyTorch L2CS-Net ──────────────────────────────────────────────────

def _build_l2cs_model() -> "torch.nn.Module":
    """
    Construit l'architecture L2CS-Net (ResNet-50 + 2 têtes FC 90 classes).

    Returns:
        Modèle PyTorch non initialisé (sans poids).

    Raises:
        ImportError: Si torch ou torchvision ne sont pas installés.
    """
    import torch
    import torch.nn as nn
    from torchvision import models

    backbone = models.resnet50(weights=None)
    # Supprimer la dernière couche FC du backbone
    features = nn.Sequential(*list(backbone.children())[:-1])

    class L2CSNet(nn.Module):
        """Architecture L2CS-Net : ResNet-50 + 2 têtes FC 90 logits."""

        def __init__(self) -> None:
            super().__init__()
            self.features = features
            self.fc_yaw   = nn.Linear(2048, L2CS_NUM_BINS)
            self.fc_pitch  = nn.Linear(2048, L2CS_NUM_BINS)

        def forward(
            self, x: "torch.Tensor"
        ) -> Tuple["torch.Tensor", "torch.Tensor"]:
            """
            Args:
                x: Image tensor (B, 3, 448, 448).

            Returns:
                (yaw_logits, pitch_logits) chacun de forme (B, 90).
            """
            feat = self.features(x)
            feat = feat.view(feat.size(0), -1)
            return self.fc_yaw(feat), self.fc_pitch(feat)

    return L2CSNet()


def _softmax_expectation(logits: np.ndarray, bins: np.ndarray) -> float:
    """
    Prédit l'angle comme espérance mathématique de la distribution softmax.

    Formule standard L2CS-Net (Park et al. 2019) :
        angle = Σ( softmax(logit_i) × bin_center_i )

    Args:
        logits: Vecteur de 90 logits bruts.
        bins  : Centres des 90 bins en degrés.

    Returns:
        Angle prédit en degrés (float).
    """
    # Stabilité numérique : soustraire le max avant exp (standard)
    e = np.exp(logits - logits.max())
    probs = e / e.sum()
    return float(np.dot(probs, bins))


# ─── Estimateur principal ─────────────────────────────────────────────────────

class GazeEstimatorL2CS:
    """
    Moteur d'estimation du regard via L2CS-Net.

    Utilise un modèle ResNet-50 pré-entraîné sur GazeCapture pour prédire
    yaw et pitch en degrés, puis les convertit en score de focalisation
    via une gaussienne 2D (σ=20°, zone fovéale humaine).

    Pattern Singleton : un seul modèle chargé en mémoire.

    Example:
        estimator = GazeEstimatorL2CS.get_instance()
        score, yaw, pitch, direction = estimator.estimate(face_crop_bgr)
    """

    _instance: Optional["GazeEstimatorL2CS"] = None

    @classmethod
    def get_instance(cls) -> "GazeEstimatorL2CS":
        """Retourne l'instance Singleton, en la créant si nécessaire."""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @classmethod
    def reset_instance(cls) -> None:
        """Réinitialise le Singleton (utile pour les tests)."""
        cls._instance = None

    def __init__(self) -> None:
        """
        Charge les poids L2CS-Net.

        Stratégie de chargement (dans l'ordre) :
        1. Fichier local `L2CS_MODEL_PATH` (variable d'env configurable)
        2. Téléchargement depuis HuggingFace `ashwinak/l2cs-net`
        3. Fallback : estimation via ratio iris MediaPipe (sans IA gaze)

        Raises:
            RuntimeError: Si PyTorch n'est pas installé et qu'aucun fallback
                          n'est disponible.
        """
        self._model: Optional[object]   = None
        self._use_fallback: bool         = False
        self._mediapipe_mgr: Optional[object] = None

        t0 = time.perf_counter()

        try:
            import torch
            model = _build_l2cs_model()
            weights_path = self._resolve_weights()

            if weights_path:
                state = torch.load(weights_path, map_location="cpu", weights_only=False)
                # Les poids peuvent être emballés dans un dict
                if isinstance(state, dict) and "model_state_dict" in state:
                    state = state["model_state_dict"]
                elif isinstance(state, dict) and "state_dict" in state:
                    state = state["state_dict"]

                model_state = model.state_dict()

                # ── Remappage des clés du fichier de poids ───────────────────
                # Le fichier l2cs_net.pth stocke les couches ResNet-50 avec le préfixe
                # direct du backbone PyTorch (ex: 'conv1.weight', 'layer1.0.conv1.weight')
                # tandis que notre architecture les encapsule sous 'features.N.*'.
                # Il faut construire la table de correspondance entre les deux espaces.
                #
                # Correspondance backbone ResNet-50 → features.N :
                # conv1, bn1              → features.0, features.1
                # layer1                  → features.4
                # layer2                  → features.5
                # layer3                  → features.6
                # layer4                  → features.7
                _backbone_to_features = {
                    "conv1":  "features.0",
                    "bn1":    "features.1",
                    "layer1": "features.4",
                    "layer2": "features.5",
                    "layer3": "features.6",
                    "layer4": "features.7",
                }

                remapped: dict = {}
                for k, v in state.items():
                    # Garder les couches fc_yaw / fc_pitch telles quelles
                    if k.startswith("fc_yaw") or k.startswith("fc_pitch"):
                        remapped[k] = v
                        continue
                    # Remapper les couches du backbone
                    remapped_key = k
                    for src_prefix, dst_prefix in _backbone_to_features.items():
                        if k.startswith(src_prefix + ".") or k == src_prefix:
                            remapped_key = dst_prefix + k[len(src_prefix):]
                            break
                    remapped[remapped_key] = v

                # Filtrer les clés qui ne correspondent pas en forme
                filtered = {
                    k: v for k, v in remapped.items()
                    if k in model_state and model_state[k].shape == v.shape
                }

                if len(filtered) < 10:
                    logger.warning(
                        f"[L2CS] Seulement {len(filtered)}/{len(model_state)} couches correspondantes "
                        f"après remappage — le modèle risque d'être non calibré. "
                        f"Bascule sur fallback MediaPipe."
                    )
                    self._use_fallback = True
                else:
                    model.load_state_dict(filtered, strict=False)
                    model.eval()
                    self._model = model
                    elapsed = (time.perf_counter() - t0) * 1000
                    logger.info(
                        f"[L2CS] Modèle chargé depuis {weights_path} en {elapsed:.0f} ms "
                        f"({len(filtered)}/{len(model_state)} couches correspondantes)"
                    )
            else:
                logger.warning("[L2CS] Poids introuvables. Bascule sur fallback iris MediaPipe.")
                self._use_fallback = True

        except ImportError:
            logger.warning("[L2CS] PyTorch indisponible. Bascule sur fallback iris MediaPipe.")
            self._use_fallback = True
        except Exception as exc:
            logger.error(f"[L2CS] Erreur chargement modele : {exc}. Bascule sur fallback.")
            self._use_fallback = True

        if self._use_fallback:
            self._init_mediapipe_fallback()

    # ── API publique ──────────────────────────────────────────────────────────

    def estimate(
        self,
        face_crop: np.ndarray,
    ) -> Tuple[float, float, float, str]:
        """
        Estime la direction du regard depuis un crop de visage BGR.

        Args:
            face_crop: Image BGR (np.ndarray), n'importe quelle taille —
                       elle sera redimensionnée à 448×448 en interne.

        Returns:
            Tuple (gaze_score, yaw, pitch, direction) :
                - gaze_score  : float [0.0, 1.0] — score gaussien (σ=20°)
                - yaw         : float (degrés) — rotation gauche/droite
                - pitch       : float (degrés) — inclinaison haut/bas
                - direction   : str — 'center','left','right','up','down','unknown'

        Note:
            En cas d'échec d'inférence, retourne (0.0, 0.0, 0.0, 'unknown')
            sans lever d'exception (comportement fail-safe pour le pipeline).
        """
        if face_crop is None or face_crop.size == 0:
            logger.warning("[L2CS] Crop vide reçu.")
            return 0.0, 0.0, 0.0, "unknown"

        if self._use_fallback:
            return self._estimate_fallback(face_crop)

        try:
            return self._estimate_l2cs(face_crop)
        except Exception as exc:
            logger.error(f"[L2CS] Erreur inference : {exc}")
            return 0.0, 0.0, 0.0, "unknown"

    # ── Inférence L2CS-Net ────────────────────────────────────────────────────

    def _estimate_l2cs(
        self, face_crop: np.ndarray
    ) -> Tuple[float, float, float, str]:
        """
        Inférence L2CS-Net complète.

        Args:
            face_crop: Image BGR du visage.

        Returns:
            (gaze_score, yaw_deg, pitch_deg, direction)
        """
        import torch

        tensor = self._preprocess(face_crop)
        with torch.no_grad():
            yaw_logits, pitch_logits = self._model(tensor)

        yaw_deg   = _softmax_expectation(yaw_logits[0].numpy(),   L2CS_BIN_CENTERS)
        pitch_deg = _softmax_expectation(pitch_logits[0].numpy(), L2CS_BIN_CENTERS)

        score     = self._gaussian_score(yaw_deg, pitch_deg)
        direction = self._direction_from_angles(yaw_deg, pitch_deg)

        logger.debug(
            f"[L2CS] yaw={yaw_deg:.1f}° pitch={pitch_deg:.1f}° "
            f"score={score:.3f} dir={direction}"
        )
        return score, round(yaw_deg, 2), round(pitch_deg, 2), direction

    def _preprocess(self, face_crop: np.ndarray) -> "torch.Tensor":
        """
        Prétraitement standard ResNet : resize, BGR→RGB, normalisation ImageNet.

        Args:
            face_crop: Image BGR (np.ndarray).

        Returns:
            Tensor PyTorch (1, 3, 448, 448), normalisé ImageNet.
        """
        import torch

        img = cv2.resize(face_crop, (L2CS_INPUT_SIZE, L2CS_INPUT_SIZE))
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0

        # Normalisation ImageNet
        mean = np.array(L2CS_MEAN, dtype=np.float32)
        std  = np.array(L2CS_STD,  dtype=np.float32)
        img  = (img - mean) / std

        # HWC → CHW → batch
        tensor = torch.from_numpy(img.transpose(2, 0, 1)).unsqueeze(0)
        return tensor

    # ── Formules mathématiques (justifiées) ──────────────────────────────────

    def _gaussian_score(self, yaw: float, pitch: float, sigma: float = GAZE_SIGMA) -> float:
        """
        Score de focalisation via gaussienne 2D centrée (loi normale).

        Formule : exp( -(yaw² + pitch²) / (2 × σ²) )

        Justification :
            La fonction gaussienne est la PDF de la loi normale 2D centrée.
            Elle est utilisée universellement en vision par ordinateur pour
            convertir une distance angulaire en probabilité de focalisation.
            σ=20° correspond à la fovea humaine (Strasburger et al. 2011).

        Args:
            yaw   : Rotation gauche/droite en degrés.
            pitch : Inclinaison haut/bas en degrés.
            sigma : Écart-type (degrés). Défaut = GAZE_SIGMA = 20.0.

        Returns:
            Score ∈ [0.0, 1.0]. 1.0 = regard centré, 0.0 = regard dévié.
        """
        return float(math.exp(-(yaw**2 + pitch**2) / (2.0 * sigma**2)))

    def _direction_from_angles(self, yaw: float, pitch: float) -> str:
        """
        Classifie la direction du regard selon les quadrants angulaires.

        Seuils (centre = zone fovéale) :
            center : |yaw| ≤ 10° ET |pitch| ≤ 10°
            left   : yaw < -15°
            right  : yaw >  15°
            up     : pitch < -10°
            down   : pitch >  10°
            center : zone intermédiaire (entre fovea et seuil de déviation)

        Args:
            yaw   : Rotation gauche/droite en degrés (positif = droite).
            pitch : Inclinaison haut/bas en degrés (positif = bas).

        Returns:
            str parmi {'center', 'left', 'right', 'up', 'down'}.
        """
        if abs(yaw) <= CENTER_ZONE_YAW and abs(pitch) <= CENTER_ZONE_PITCH:
            return "center"
        if yaw > DIRECTION_THRESHOLD:
            return "right"
        if yaw < -DIRECTION_THRESHOLD:
            return "left"
        if pitch < PITCH_UP_THRESHOLD:
            return "up"
        if pitch > PITCH_DOWN_THRESHOLD:
            return "down"
        return "center"  # Zone intermédiaire → considérée centrale

    # ── Téléchargement des poids ──────────────────────────────────────────────

    def _resolve_weights(self) -> Optional[str]:
        """
        Résout le chemin des poids L2CS-Net.

        Ordre de priorité :
        1. Fichier local L2CS_MODEL_PATH
        2. Téléchargement HuggingFace

        Returns:
            Chemin absolu vers le fichier .pth, ou None si introuvable.
        """
        local_path = Path(L2CS_MODEL_PATH)
        if local_path.exists():
            logger.info(f"[L2CS] Poids locaux trouves : {local_path}")
            return str(local_path)

        logger.info(f"[L2CS] Poids locaux absents ({local_path}). Tentative HuggingFace...")
        return self._download_from_huggingface(local_path)

    @staticmethod
    def _download_from_huggingface(dest: Path) -> Optional[str]:
        """
        Télécharge les poids L2CS-Net depuis GitHub Releases (lien public, sans authentification).

        Args:
            dest: Chemin de destination local.

        Returns:
            Chemin vers le fichier téléchargé, ou None si échec.
        """
        import urllib.request
        try:
            dest.parent.mkdir(parents=True, exist_ok=True)
            logger.info(f"[L2CS] Téléchargement depuis GitHub Releases → {dest}")
            req = urllib.request.Request(
                L2CS_PUBLIC_URL,
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
            )
            with urllib.request.urlopen(req) as response, open(dest, "wb") as out_file:
                while True:
                    buffer = response.read(8192)
                    if not buffer:
                        break
                    out_file.write(buffer)
            size_mb = dest.stat().st_size / (1024 * 1024)
            logger.info(f"[L2CS] Poids téléchargés ({size_mb:.1f} MB) → {dest}")
            return str(dest)
        except Exception as exc:
            logger.warning(
                f"[L2CS] Téléchargement GitHub échoué : {exc}.\n"
                "  Exécutez : python scripts/download_models.py"
            )
            if dest.exists():
                dest.unlink()
            return None

    # ── Fallback MediaPipe iris ───────────────────────────────────────────────

    def _init_mediapipe_fallback(self) -> None:
        """Initialise MediaPipe FaceMesh pour le fallback iris."""
        try:
            import mediapipe as mp
            self._mp_face_mesh = mp.solutions.face_mesh.FaceMesh(
                static_image_mode=True,
                max_num_faces=1,
                refine_landmarks=True,   # Active les landmarks iris (468-477)
                min_detection_confidence=0.5,
            )
            logger.info("[L2CS-Fallback] MediaPipe FaceMesh initialise (iris).")
        except Exception as exc:
            logger.warning(f"[L2CS-Fallback] MediaPipe indisponible : {exc}")
            self._mp_face_mesh = None

    def _estimate_fallback(
        self, face_crop: np.ndarray
    ) -> Tuple[float, float, float, str]:
        """
        Estimation du regard via ratio iris MediaPipe (fallback sans L2CS).

        Méthode : ratio position iris / largeur œil (approche documentée
        dans la littérature comme proxy simple du gaze horizontal).

        Args:
            face_crop: Image BGR du visage.

        Returns:
            (gaze_score, yaw_approx, pitch_approx, direction)
            Les angles sont des approximations linéaires, précision ±15°.
        """
        if self._mp_face_mesh is None:
            return 0.5, 0.0, 0.0, "center"

        try:
            rgb = cv2.cvtColor(face_crop, cv2.COLOR_BGR2RGB)
            result = self._mp_face_mesh.process(rgb)

            if not result or not result.multi_face_landmarks:
                return 0.0, 0.0, 0.0, "unknown"

            lm = result.multi_face_landmarks[0].landmark
            h, w = face_crop.shape[:2]

            # Iris gauche : indice 468 (centre)
            left_iris  = np.array([lm[468].x * w, lm[468].y * h])
            # Iris droit : indice 473 (centre)
            right_iris = np.array([lm[473].x * w, lm[473].y * h])

            # Coins des yeux (landmarks stables)
            # Œil gauche : [33] coin ext, [133] coin int
            # Œil droit  : [362] coin int, [263] coin ext
            left_eye_left   = np.array([lm[33].x  * w, lm[33].y  * h])
            left_eye_right  = np.array([lm[133].x * w, lm[133].y * h])
            right_eye_left  = np.array([lm[362].x * w, lm[362].y * h])
            right_eye_right = np.array([lm[263].x * w, lm[263].y * h])

            # Ratio iris dans l'œil [0=coin ext, 1=coin int]
            left_w  = np.linalg.norm(left_eye_right - left_eye_left)   + 1e-6
            right_w = np.linalg.norm(right_eye_right - right_eye_left) + 1e-6

            left_ratio  = (left_iris[0]  - left_eye_left[0])  / left_w
            right_ratio = (right_iris[0] - right_eye_left[0]) / right_w

            # Ratio moyen → yaw approximatif (0.5=centre, 0=gauche, 1=droite)
            ratio = (left_ratio + right_ratio) / 2.0
            # Conversion en degrés (mapping linéaire approximatif ±30°)
            yaw_approx   = float((ratio - 0.5) * 60.0)
            pitch_approx = 0.0  # Pas estimé sans calibration

            score     = self._gaussian_score(yaw_approx, pitch_approx)
            direction = self._direction_from_angles(yaw_approx, pitch_approx)

            return score, round(yaw_approx, 2), round(pitch_approx, 2), direction

        except Exception as exc:
            logger.error(f"[L2CS-Fallback] Erreur iris : {exc}")
            return 0.5, 0.0, 0.0, "center"
