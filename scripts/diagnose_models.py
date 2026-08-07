"""
Script de diagnostic complet des modèles IA de SmartLearn-Presence.
Teste chaque modèle avec une inférence réelle et affiche un rapport détaillé.
"""
import os
import sys
import time
import numpy as np
import cv2

# Pour que les imports du projet fonctionnent
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

SEP = "=" * 60

def ok(msg):  print(f"  ✅  {msg}")
def warn(msg): print(f"  ⚠️  {msg}")
def fail(msg): print(f"  ❌  {msg}")
def info(msg): print(f"  ℹ️  {msg}")

def make_dummy_frame(h=320, w=320):
    """Crée une image BGR noire avec un carré blanc (simulant un visage)."""
    frame = np.zeros((h, w, 3), dtype=np.uint8)
    # Dessiner un visage fictif (rectangle clair + cercles yeux)
    cv2.rectangle(frame, (80, 60), (240, 260), (180, 160, 140), -1)
    cv2.circle(frame, (120, 130), 18, (50, 50, 50), -1)
    cv2.circle(frame, (200, 130), 18, (50, 50, 50), -1)
    cv2.ellipse(frame, (160, 210), (35, 18), 0, 0, 180, (80, 60, 50), -1)
    return frame

# ─────────────────────────────────────────────────────────────
print(SEP)
print("  SmartLearn-Presence — Diagnostic Modèles IA")
print(SEP)
print()

results = {}

# ─── 1. YOLOv8n-face ─────────────────────────────────────────
print("[1/4]  YOLOv8n-face (Détection faciale)")
try:
    from ultralytics import YOLO
    path = "./data/models/yolov8n-face.pt"
    if not os.path.exists(path):
        fail(f"Fichier absent : {path}")
        results["YOLO"] = "MANQUANT"
    else:
        t0 = time.perf_counter()
        model = YOLO(path)
        frame = make_dummy_frame()
        res = model(frame, verbose=False)
        elapsed = (time.perf_counter() - t0) * 1000
        ok(f"Chargement + inférence : {elapsed:.0f} ms")
        info(f"Nombre de détections sur frame synthétique : {len(res[0].boxes)}")
        results["YOLO"] = "OK"
except Exception as e:
    fail(f"Erreur : {e}")
    results["YOLO"] = "ECHEC"
print()

# ─── 2. L2CS-Net (Regard) ────────────────────────────────────
print("[2/4]  L2CS-Net ResNet-50 (Estimation du regard)")
try:
    from ai_engine.engagement.gaze_l2cs import GazeEstimatorL2CS
    GazeEstimatorL2CS.reset_instance()
    t0 = time.perf_counter()
    estimator = GazeEstimatorL2CS.get_instance()
    elapsed_load = (time.perf_counter() - t0) * 1000

    if estimator._use_fallback:
        warn(f"Modèle chargé en mode FALLBACK MediaPipe (L2CS non disponible)")
        info("Cause probable : poids incompatibles ou PyTorch absent")
        results["L2CS"] = "FALLBACK"
    else:
        ok(f"Modèle L2CS-Net chargé en {elapsed_load:.0f} ms")

    # Test inférence sur crop de visage
    face_crop = make_dummy_frame(112, 112)
    t1 = time.perf_counter()
    score, yaw, pitch, direction = estimator.estimate(face_crop)
    elapsed_inf = (time.perf_counter() - t1) * 1000
    ok(f"Inférence : {elapsed_inf:.0f} ms")
    info(f"Score gaze={score:.3f}  Yaw={yaw:.1f}°  Pitch={pitch:.1f}°  Direction={direction}")

    if results.get("L2CS") != "FALLBACK":
        if yaw == 0.0 and pitch == 0.0:
            warn("Yaw=0 et Pitch=0 — possible que les poids ne soient pas bien chargés")
        else:
            ok("Angles non nuls — modèle actif et calibré")
        results["L2CS"] = "OK"

except Exception as e:
    fail(f"Erreur : {e}")
    results["L2CS"] = "ECHEC"
print()

# ─── 3. HSEmotion ONNX (Émotions) ────────────────────────────
print("[3/4]  HSEmotion ONNX (Analyse des émotions & valence)")
try:
    from ai_engine.engagement.emotion_hsemotion import EmotionRecognizerHSE
    t0 = time.perf_counter()
    analyzer = EmotionRecognizerHSE.get_instance()
    elapsed_load = (time.perf_counter() - t0) * 1000
    ok(f"Modèle HSEmotion chargé en {elapsed_load:.0f} ms")
    info(f"VAD disponible : {analyzer._has_va}")
    info(f"Labels : {analyzer._labels}")

    face_crop = make_dummy_frame(64, 64)
    t1 = time.perf_counter()
    label, expr_score, valence_raw, probs = analyzer.predict(face_crop)
    elapsed_inf = (time.perf_counter() - t1) * 1000
    ok(f"Inférence : {elapsed_inf:.0f} ms")
    info(f"Émotion={label}  expr_score={expr_score:.3f}  valence_raw={valence_raw:.3f}")
    info(f"Softmax probs (top 3) : {sorted(zip(analyzer._labels, probs), key=lambda x: -x[1])[:3]}")
    results["HSEmotion"] = "OK"

except Exception as e:
    fail(f"Erreur : {e}")
    results["HSEmotion"] = "ECHEC"
print()

# ─── 4. InsightFace ArcFace (Reconnaissance faciale) ─────────
print("[4/4]  InsightFace ArcFace buffalo_l (Reconnaissance faciale)")
try:
    import insightface
    from insightface.app import FaceAnalysis
    t0 = time.perf_counter()
    # InsightFace ajoute automatiquement 'models/' au root — il faut pointer le parent
    app = FaceAnalysis(
        name="buffalo_l",
        root="./data",
        providers=["CPUExecutionProvider"]
    )
    app.prepare(ctx_id=0, det_size=(320, 320))
    elapsed_load = (time.perf_counter() - t0) * 1000
    ok(f"FaceAnalysis buffalo_l chargé en {elapsed_load:.0f} ms")

    frame = make_dummy_frame(320, 320)
    t1 = time.perf_counter()
    faces = app.get(frame)
    elapsed_inf = (time.perf_counter() - t1) * 1000
    ok(f"Inférence : {elapsed_inf:.0f} ms")
    info(f"Visages détectés sur frame synthétique : {len(faces)}")
    if faces:
        info(f"Taille embedding : {faces[0].embedding.shape}")
    results["InsightFace"] = "OK"

except Exception as e:
    fail(f"Erreur : {e}")
    results["InsightFace"] = "ECHEC"
print()

# ─── Rapport final ────────────────────────────────────────────
print(SEP)
print("  RAPPORT FINAL")
print(SEP)
for name, status in results.items():
    icon = "✅" if status == "OK" else ("⚠️" if status == "FALLBACK" else "❌")
    print(f"  {icon}  {name:<20} {status}")
print()
all_ok = all(s in ("OK", "FALLBACK") for s in results.values())
if all_ok:
    print("  ✅ Tous les modèles sont opérationnels.")
else:
    failed = [n for n, s in results.items() if s == "ECHEC"]
    print(f"  ❌ Modèles en échec : {', '.join(failed)}")
print(SEP)
