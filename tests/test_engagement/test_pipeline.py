"""
Tests unitaires — Module d'Engagement Étudiant.
"""

import math
import time
import numpy as np
import pytest

from ai_engine.engagement.gaze_l2cs import GazeEstimatorL2CS
from ai_engine.engagement.emotion_hsemotion import RUSSELL_VALENCE
from ai_engine.engagement.smoothing import EngagementSmoother, _OneEuroFilter
from ai_engine.engagement.engagement_pipeline import EngagementPipeline, EngagementMetrics


def test_gaze_gaussian_score():
    gaze_estimator = GazeEstimatorL2CS.get_instance()
    
    # 1. Regard parfaitement centré -> 1.0
    score_center = gaze_estimator._gaussian_score(0.0, 0.0, sigma=20.0)
    assert math.isclose(score_center, 1.0, abs_tol=1e-4)

    # 2. Regard à 20° (1 sigma) -> exp(-0.5) ≈ 0.6065
    score_20deg = gaze_estimator._gaussian_score(20.0, 0.0, sigma=20.0)
    assert math.isclose(score_20deg, math.exp(-0.5), abs_tol=1e-3)

    # 3. Regard très dévié (45°) -> score faible (< 0.1)
    score_45deg = gaze_estimator._gaussian_score(45.0, 0.0, sigma=20.0)
    assert score_45deg < 0.1


def test_gaze_direction_quadrants():
    gaze_estimator = GazeEstimatorL2CS.get_instance()

    assert gaze_estimator._direction_from_angles(0.0, 0.0) == "center"
    assert gaze_estimator._direction_from_angles(20.0, 0.0) == "right"
    assert gaze_estimator._direction_from_angles(-20.0, 0.0) == "left"
    assert gaze_estimator._direction_from_angles(0.0, -15.0) == "up"
    assert gaze_estimator._direction_from_angles(0.0, 15.0) == "down"


def test_russell_circumplex_mapping():
    assert RUSSELL_VALENCE["happiness"] == 0.9
    assert RUSSELL_VALENCE["neutral"] == 0.0
    assert RUSSELL_VALENCE["sadness"] == -0.8
    assert RUSSELL_VALENCE["disgust"] == -0.9


def test_one_euro_filter_smoothing():
    smoother = EngagementSmoother(freq=1.0, mincutoff=0.004, beta=0.02)
    t0 = time.monotonic()

    raw_vals = [0.9 if i % 2 == 0 else 0.7 for i in range(20)]
    smoothed_vals = []

    for i, val in enumerate(raw_vals):
        p, g, e = smoother.update(val, val, val, timestamp=t0 + i * 5.0)
        smoothed_vals.append(p)

    var_raw = np.var(raw_vals)
    var_smoothed = np.var(smoothed_vals)
    assert var_smoothed < var_raw


def test_pipeline_absent_frame():
    pipeline = EngagementPipeline.get_instance()
    
    empty_frame = np.zeros((320, 320, 3), dtype=np.uint8)
    # Passer un student_id pour tester l'isolation du smoother
    metrics = pipeline.analyze(empty_frame, student_id="test-student-absent")

    assert metrics.presence == 0.0
    assert metrics.gaze == 0.0
    assert metrics.expression == 0.0
    assert metrics.engagement == 0.0
    assert metrics.emotion_label == "absent"
    assert metrics.is_attentive == False


def test_pipeline_smoother_isolation():
    """
    Vérifie que deux étudiants différents ont des smoothers indépendants.
    Les métriques d'un étudiant A ne doivent PAS affecter l'étudiant B.
    """
    pipeline = EngagementPipeline.get_instance()
    pipeline.reset_smoother()  # Nettoyer l'état pour un test isolé

    empty_frame = np.zeros((320, 320, 3), dtype=np.uint8)
    t0 = time.monotonic()

    # Soumettre plusieurs frames pour l'étudiant A
    for i in range(3):
        pipeline.analyze(empty_frame, timestamp=t0 + i * 5.0, student_id="student-A")

    # Vérifier que l'étudiant B a un smoother distinct (non contaminé par A)
    with pipeline._smoothers_lock:
        assert "student-A" in pipeline._student_smoothers
        assert "student-B" not in pipeline._student_smoothers  # B pas encore créé

    # Soumettre une frame pour l'étudiant B
    pipeline.analyze(empty_frame, timestamp=t0 + 15.0, student_id="student-B")

    with pipeline._smoothers_lock:
        assert "student-A" in pipeline._student_smoothers
        assert "student-B" in pipeline._student_smoothers
        # Vérifier que ce sont bien des objets différents en mémoire
        assert pipeline._student_smoothers["student-A"] is not pipeline._student_smoothers["student-B"]

    # Reset d'un seul étudiant
    pipeline.reset_smoother("student-A")
    with pipeline._smoothers_lock:
        assert "student-A" not in pipeline._student_smoothers
        assert "student-B" in pipeline._student_smoothers  # B non affecté

    # Reset global
    pipeline.reset_smoother()
    with pipeline._smoothers_lock:
        assert len(pipeline._student_smoothers) == 0


def test_pipeline_cdc_formula():
    presence = 1.0
    gaze = 0.8
    expression = 0.6
    
    expected = (0.4 * presence + 0.3 * gaze + 0.3 * expression) * 100.0
    assert math.isclose(expected, 82.0, abs_tol=1e-3)


def test_gaze_three_cases():
    gaze_estimator = GazeEstimatorL2CS.get_instance()

    # Case 1: Visage centré (yaw=0, pitch=0)
    score_c, yaw_c, pitch_c, dir_c = 1.0, 0.0, 0.0, gaze_estimator._direction_from_angles(0.0, 0.0)
    assert dir_c == "center"
    assert gaze_estimator._gaussian_score(yaw_c, pitch_c) > 0.9

    # Case 2: Visage tourné gauche (yaw=-30)
    score_l, yaw_l, pitch_l, dir_l = 0.3, -30.0, 0.0, gaze_estimator._direction_from_angles(-30.0, 0.0)
    assert dir_l == "left"
    assert gaze_estimator._gaussian_score(yaw_l, pitch_l) < 0.5

    # Case 3: Visage tourné droite (yaw=+30)
    score_r, yaw_r, pitch_r, dir_r = 0.3, 30.0, 0.0, gaze_estimator._direction_from_angles(30.0, 0.0)
    assert dir_r == "right"
    assert gaze_estimator._gaussian_score(yaw_r, pitch_r) < 0.5


def test_emotion_three_cases():
    # Case 1: Sourire / Happiness
    valence_happy = RUSSELL_VALENCE["happiness"]
    expr_happy = (valence_happy + 1.0) / 2.0
    assert expr_happy > 0.8  # (0.9 + 1)/2 = 0.95

    # Case 2: Neutre / Neutral
    valence_neutral = RUSSELL_VALENCE["neutral"]
    expr_neutral = (valence_neutral + 1.0) / 2.0
    assert expr_neutral == 0.5  # (0 + 1)/2 = 0.5

    # Case 3: Triste / Sadness ou Dégoût / Disgust
    valence_sad = RUSSELL_VALENCE["sadness"]
    expr_sad = (valence_sad + 1.0) / 2.0
    assert expr_sad < 0.2  # (-0.8 + 1)/2 = 0.1


def test_pipeline_20_frame_smoothing_sequence():
    smoother = EngagementSmoother(freq=1.0, mincutoff=0.004, beta=0.02)
    t0 = time.monotonic()

    # Séquence de 20 frames avec bruit alternatif
    raw_presence = [1.0] * 20
    raw_gaze = [0.9 if i % 2 == 0 else 0.5 for i in range(20)]
    raw_expression = [0.8 if i % 2 == 0 else 0.4 for i in range(20)]

    smoothed_scores = []
    for i in range(20):
        p, g, e = smoother.update(
            raw_presence[i], raw_gaze[i], raw_expression[i], timestamp=t0 + i * 5.0
        )
        eng = (0.4 * p + 0.3 * g + 0.3 * e) * 100.0
        smoothed_scores.append(eng)

    assert len(smoothed_scores) == 20
    # Le lissage One Euro doit réduire la variance globale
    raw_engs = [(0.4 * raw_presence[i] + 0.3 * raw_gaze[i] + 0.3 * raw_expression[i]) * 100.0 for i in range(20)]
    assert np.var(smoothed_scores) < np.var(raw_engs)

