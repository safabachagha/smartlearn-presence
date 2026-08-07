"""
Tests unitaires du pipeline de reconnaissance faciale.

Ces tests utilisent des mocks (simulation) pour les modèles YOLO et ArcFace.
Ainsi, les tests s'exécutent sans GPU, sans téléchargement de modèles et en < 5s.

Pour lancer :
    (venv) python -m pytest tests/test_vision/ -v

Couverture :
    ✅ test_01 — Image sans visage → ValueError
    ✅ test_02 — Image avec 1 visage → embedding 512 dims
    ✅ test_03 — Image avec 2 visages → ValueError
    ✅ test_04 — Même visage × 2 → score cosinus > 0.90
    ✅ test_05 — Visages différents → score cosinus < 0.50
    ✅ test_06 — Pipeline complet → latence < 2 000 ms
"""

import pytest
import numpy as np
import cv2
import time
from unittest.mock import patch, MagicMock


# ─── Helpers : création d'images de test en mémoire ──────────────────────────

def _encode_image(img: np.ndarray) -> bytes:
    """Encode une image numpy en bytes JPEG."""
    success, buf = cv2.imencode(".jpg", img)
    assert success, "Échec de l'encodage JPEG"
    return buf.tobytes()


def make_blank_image() -> bytes:
    """Image 480×640 noire — aucun visage."""
    img = np.zeros((480, 640, 3), dtype=np.uint8)
    return _encode_image(img)


def make_single_face_image() -> bytes:
    """Image 480×640 avec un cercle représentant un visage."""
    img = np.zeros((480, 640, 3), dtype=np.uint8)
    cv2.circle(img, (320, 240), 90, (220, 200, 180), -1)   # tête
    cv2.circle(img, (288, 210), 16, (60, 40, 30), -1)      # œil gauche
    cv2.circle(img, (352, 210), 16, (60, 40, 30), -1)      # œil droit
    cv2.ellipse(img, (320, 280), (30, 12), 0, 0, 180, (60, 40, 30), 3)  # bouche
    return _encode_image(img)


def make_two_faces_image() -> bytes:
    """Image 480×640 avec deux cercles représentant deux visages."""
    img = np.zeros((480, 640, 3), dtype=np.uint8)
    cv2.circle(img, (160, 240), 80, (220, 200, 180), -1)
    cv2.circle(img, (480, 240), 80, (200, 180, 160), -1)
    return _encode_image(img)


# ─── Fixtures : embeddings mock ───────────────────────────────────────────────

def normalized(v: np.ndarray) -> np.ndarray:
    """Normalise un vecteur (norme L2 = 1)."""
    n = np.linalg.norm(v)
    return v / n if n > 1e-10 else v


# Embedding A : simule la personne A
EMBEDDING_A = normalized(np.random.default_rng(42).standard_normal(512).astype(np.float32))

# Embedding A légèrement bruité (même personne, légère variation de pose/éclairage)
# Bruit faible (0.01) pour rester proche du vecteur d'origine — score attendu > 0.90
noise = np.random.default_rng(43).standard_normal(512).astype(np.float32) * 0.01
EMBEDDING_A_NOISY = normalized(EMBEDDING_A + noise)


# Embedding B : simule une personne B (complètement différent)
EMBEDDING_B = normalized(np.random.default_rng(99).standard_normal(512).astype(np.float32))


# ─── Mocks réutilisables ─────────────────────────────────────────────────────

def _make_detector_mock(num_faces: int, embedding: np.ndarray = EMBEDDING_A):
    """
    Construit un mock du YOLOFaceDetector.
    num_faces contrôle le nombre de FaceDetection retournées.
    """
    from ai_engine.face_recognition.detector import FaceDetection

    mock = MagicMock()
    detections = [
        FaceDetection(bbox=(100, 100, 300, 300), confidence=0.95 - i * 0.05)
        for i in range(num_faces)
    ]
    mock.detect.return_value = detections
    # crop_face retourne une image 112×112 aléatoire (le contenu n'importe pas, c'est le pipeline qui est testé)
    mock.crop_face.return_value = np.zeros((112, 112, 3), dtype=np.uint8)
    return mock


def _make_embedder_mock(embedding: np.ndarray):
    """Construit un mock de l'ArcFaceEmbedder retournant l'embedding donné."""
    mock = MagicMock()
    mock.get_embedding.return_value = embedding
    return mock


# ─── Tests ───────────────────────────────────────────────────────────────────

class TestPipeline:
    """Tests du pipeline process_face_image."""

    @patch("ai_engine.face_recognition.pipeline.ArcFaceEmbedder.get_instance")
    @patch("ai_engine.face_recognition.pipeline.YOLOFaceDetector.get_instance")
    def test_01_no_face_raises_value_error(self, mock_detector_factory, mock_embedder_factory):
        """
        GIVEN : Une image sans visage détectable
        WHEN  : process_face_image() est appelé
        THEN  : ValueError est levée avec un message explicite
        """
        mock_detector_factory.return_value = _make_detector_mock(num_faces=0)
        mock_embedder_factory.return_value = _make_embedder_mock(EMBEDDING_A)

        from ai_engine.face_recognition.pipeline import process_face_image

        with pytest.raises(ValueError, match="Aucun visage détecté"):
            process_face_image(make_blank_image())

    @patch("ai_engine.face_recognition.pipeline.ArcFaceEmbedder.get_instance")
    @patch("ai_engine.face_recognition.pipeline.YOLOFaceDetector.get_instance")
    def test_02_one_face_returns_512_dim_embedding(self, mock_detector_factory, mock_embedder_factory):
        """
        GIVEN : Une image avec exactement 1 visage
        WHEN  : process_face_image() est appelé
        THEN  : Un PipelineResult avec embedding de 512 dimensions est retourné
        """
        mock_detector_factory.return_value = _make_detector_mock(num_faces=1)
        mock_embedder_factory.return_value = _make_embedder_mock(EMBEDDING_A)

        from ai_engine.face_recognition.pipeline import process_face_image

        result = process_face_image(make_single_face_image())

        assert result.embedding.shape == (512,), \
            f"L'embedding doit avoir 512 dims, obtenu : {result.embedding.shape}"
        assert abs(np.linalg.norm(result.embedding) - 1.0) < 1e-5, \
            "L'embedding doit être normalisé (norme L2 ≈ 1)"

    @patch("ai_engine.face_recognition.pipeline.ArcFaceEmbedder.get_instance")
    @patch("ai_engine.face_recognition.pipeline.YOLOFaceDetector.get_instance")
    def test_03_multiple_faces_raises_value_error(self, mock_detector_factory, mock_embedder_factory):
        """
        GIVEN : Une image avec 2 visages détectés
        WHEN  : process_face_image() est appelé
        THEN  : ValueError est levée (exactement 1 visage requis)
        """
        mock_detector_factory.return_value = _make_detector_mock(num_faces=2)
        mock_embedder_factory.return_value = _make_embedder_mock(EMBEDDING_A)

        from ai_engine.face_recognition.pipeline import process_face_image

        with pytest.raises(ValueError, match="2 visages détectés"):
            process_face_image(make_two_faces_image())

    def test_04_same_person_high_cosine_similarity(self):
        """
        GIVEN : Deux embeddings du même visage (avec légère variation de pose)
        WHEN  : compare_embeddings() est appelé
        THEN  : Score de similarité cosinus > 0.90 (même personne)

        Note : Ce test valide mathématiquement le mécanisme de comparaison,
               indépendamment des modèles IA.
        """
        from ai_engine.face_recognition.pipeline import compare_embeddings

        score, is_match = compare_embeddings(EMBEDDING_A, EMBEDDING_A_NOISY)

        assert score > 0.90, (
            f"Même personne : score attendu > 0.90, obtenu : {score:.4f}. "
            "Vérifiez la normalisation des embeddings."
        )
        assert is_match is True, "Le même visage (avec bruit mineur) doit être reconnu comme correspondant."

    def test_05_different_persons_low_cosine_similarity(self):
        """
        GIVEN : Deux embeddings de personnes différentes
        WHEN  : compare_embeddings() est appelé
        THEN  : Score de similarité cosinus < 0.50 (personnes différentes)
        """
        from ai_engine.face_recognition.pipeline import compare_embeddings

        score, is_match = compare_embeddings(EMBEDDING_A, EMBEDDING_B)

        assert score < 0.50, (
            f"Personnes différentes : score attendu < 0.50, obtenu : {score:.4f}. "
            "Les embeddings aléatoires doivent être quasi-orthogonaux en 512 dims."
        )
        assert is_match is False, "Deux personnes différentes ne doivent pas être reconnues comme correspondantes."

    @patch("ai_engine.face_recognition.pipeline.ArcFaceEmbedder.get_instance")
    @patch("ai_engine.face_recognition.pipeline.YOLOFaceDetector.get_instance")
    def test_06_pipeline_meets_latency_target(self, mock_detector_factory, mock_embedder_factory):
        """
        GIVEN : Modèles mockés (instantanés — 0 ms de traitement IA)
        WHEN  : process_face_image() est appelé
        THEN  : La latence totale est < 2 000 ms ET meets_latency_target = True

        Note : Avec des mocks, la latence réelle est < 50 ms.
               Ce test valide la logique de mesure de performance du pipeline.
        """
        mock_detector_factory.return_value = _make_detector_mock(num_faces=1)
        mock_embedder_factory.return_value = _make_embedder_mock(EMBEDDING_A)

        from ai_engine.face_recognition.pipeline import process_face_image

        start = time.perf_counter()
        result = process_face_image(make_single_face_image())
        wall_time_ms = (time.perf_counter() - start) * 1000

        assert result.total_time_ms < 2000.0, (
            f"Pipeline trop lent : {result.total_time_ms:.1f} ms > 2 000 ms (objectif cahier des charges)."
        )
        assert result.meets_latency_target is True, (
            "Le champ meets_latency_target doit être True quand total_time_ms < 2000."
        )
        assert wall_time_ms < 2000.0, (
            f"Temps réel trop élevé : {wall_time_ms:.1f} ms."
        )
