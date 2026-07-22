"""
Module d'extraction d'embeddings faciaux basé sur ArcFace (InsightFace buffalo_l).

Architecture :
- Modèle    : ArcFace buffalo_l (ResNet-100, entraîné sur MS1MV3 — 5.8M identités)
- Entrée    : Image BGR 112×112, pré-alignée (sortie de YOLOFaceDetector.crop_face)
- Sortie    : Vecteur float32 de 512 dimensions, normalisé L2 (norme = 1)
- Pattern   : Singleton — un seul modèle chargé en mémoire pour tout le service

Précision de référence :
- LFW benchmark : 99.77 % (standard académique mondial de reconnaissance faciale)
- IJB-C TAR@FAR=1e-4 : 96.23 %

La normalisation L2 garantit que la similarité cosinus = produit scalaire,
ce qui simplifie et accélère la comparaison entre embeddings.
"""

import time
import logging
import numpy as np
import cv2
from typing import Optional

logger = logging.getLogger(__name__)


class ArcFaceEmbedder:
    """
    Extracteur d'embeddings faciaux ArcFace — implémentation Singleton.

    Usage :
        embedder = ArcFaceEmbedder.get_instance()
        embedding = embedder.get_embedding(face_crop_112)  # np.ndarray (512,)
    """

    _instance: Optional["ArcFaceEmbedder"] = None

    @classmethod
    def get_instance(cls) -> "ArcFaceEmbedder":
        """Retourne l'instance unique, en la créant si nécessaire."""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def __init__(self) -> None:
        from insightface.app import FaceAnalysis
        logger.info("[ArcFace] Chargement du modèle buffalo_l (ArcFace ResNet-100)...")
        #logger.info("[ArcFace] Chargement du modèle buffalo_s (Modèle léger MobileNet)...")
        t0 = time.perf_counter()

        # Charger le pack buffalo_l complet pour accéder aux modèles internes
        _app = FaceAnalysis(name="buffalo_l")
        #_app = FaceAnalysis(name="buffalo_s")

        _app.prepare(ctx_id=-1)   # ctx_id=-1 = CPU (pas de GPU requis)

        # Extraire uniquement le modèle de reconnaissance (ArcFaceONNX)
        # Le modèle de détection (RetinaFace) n'est PAS utilisé ici :
        # la détection est assurée par YOLO dans le pipeline.
        if "recognition" not in _app.models:
            raise RuntimeError(
                "Le modèle de reconnaissance ArcFace est absent de buffalo_l. "
                "Supprimez le cache ~/.insightface et relancez."
            )
        self._rec_model = _app.models["recognition"]

        elapsed_ms = (time.perf_counter() - t0) * 1000
        logger.info(f"[ArcFace] Modèle prêt en {elapsed_ms:.0f} ms")

    # ── Méthode publique ─────────────────────────────────────────────────────

    def get_embedding(self, face_112: np.ndarray) -> np.ndarray:
        """
        Extrait l'embedding ArcFace d'un visage pré-aligné 112×112.

        Args:
            face_112 : Image BGR np.ndarray de taille exacte (112, 112, 3).
                       DOIT être produite par YOLOFaceDetector.crop_face().

        Returns:
            Vecteur np.ndarray float32 de 512 dimensions, normalisé (‖v‖₂ = 1).

        Raises:
            ValueError : Si les dimensions sont incorrectes ou si l'embedding est nul.
        """
        # Validation des dimensions
        if face_112.ndim != 3 or face_112.shape != (112, 112, 3):
            raise ValueError(
                f"L'image doit être (112, 112, 3). Taille reçue : {face_112.shape}. "
                "Utilisez YOLOFaceDetector.crop_face() pour préparer l'image."
            )

        # S'assurer que l'image est en uint8 (format attendu par InsightFace)
        if face_112.dtype != np.uint8:
            face_112 = np.clip(face_112, 0, 255).astype(np.uint8)

        # get_feat() prend une liste d'images BGR 112×112 et retourne un batch d'embeddings
        # C'est l'API interne d'ArcFaceONNX (méthode non documentée mais stable)
        feat_batch = self._rec_model.get_feat([face_112])   # shape : (1, 512)
        embedding = feat_batch[0].astype(np.float32)        # shape : (512,)

        # Vérification : l'embedding ne doit pas être nul (image trop floue / masquée)
        norm = float(np.linalg.norm(embedding))
        if norm < 1e-10:
            raise ValueError(
                "L'embedding extrait est un vecteur nul. "
                "L'image est probablement trop floue, trop sombre ou le visage est masqué."
            )

        # Normalisation L2 : garantit ‖embedding‖ = 1
        # → similarité cosinus = produit scalaire (plus rapide)
        return embedding / norm

    # ── Méthode utilitaire (statique) ────────────────────────────────────────

    @staticmethod
    def cosine_similarity(emb1: np.ndarray, emb2: np.ndarray) -> float:
        """
        Calcule la similarité cosinus entre deux embeddings normalisés.

        Pour deux vecteurs de norme 1 : cos(θ) = emb1 · emb2 (produit scalaire).

        Args:
            emb1, emb2 : Vecteurs float32 (512,), normalisés L2.

        Returns:
            Score ∈ [-1.0, 1.0]. Plus il est proche de 1.0, plus les visages sont similaires.
        """
        return float(np.dot(emb1, emb2))
