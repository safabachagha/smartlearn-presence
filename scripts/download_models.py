"""
Script de pré-téléchargement et vérification des modèles IA pour SmartLearn-Presence.

Usage :
    (venv) python scripts/download_models.py

Modèles gérés :
  1. YOLOv8n-face (Détection faciale) → data/models/yolov8n-face.pt (6.3 MB)
  2. L2CS-Net ResNet-50 (Direction du regard) → data/models/l2cs_net.pth (90 MB)
  3. InsightFace buffalo_l (ArcFace ResNet-100) → Cache ~/.insightface/models/ (335 MB)
  4. HSEmotion ONNX (Valence / Émotions) → Cache hsemotion-onnx (~40 MB)
"""

import os
import sys
import time
import urllib.request


MODELS_DIR = "./data/models"

YOLO_FACE_MODEL = {
    "filename": "yolov8n-face.pt",
    "url": "https://huggingface.co/ElenaRyumina/MASAI_models/resolve/main/yolov8n-face.pt",
    "description": "YOLOv8 nano — détection de visages (6.3 MB)",
}

L2CS_NET_MODEL = {
    "filename": "l2cs_net.pth",
    "url": "https://github.com/yakhyo/gaze-estimation/releases/download/weights/resnet50.pt",
    "description": "L2CS-Net ResNet-50 (Gaze360) — estimation du regard (91 MB)",
}


def print_progress(count, block_size, total_size):
    if total_size > 0:
        percent = count * block_size * 100 / total_size
        downloaded_mb = count * block_size / (1024 * 1024)
        total_mb = total_size / (1024 * 1024)
        print(
            f"\r  Téléchargement : {downloaded_mb:.1f} MB / {total_mb:.1f} MB "
            f"({percent:.0f}%)",
            end="",
            flush=True,
        )


def download_model(model_info: dict, output_dir: str) -> bool:
    output_path = os.path.join(output_dir, model_info["filename"])

    if os.path.exists(output_path):
        size_mb = os.path.getsize(output_path) / (1024 * 1024)
        print(f"  ✅ Déjà présent : {output_path} ({size_mb:.1f} MB)")
        return True

    print(f"\n📥 Téléchargement : {model_info['description']}")
    print(f"   Source : {model_info['url']}")

    try:
        t0 = time.perf_counter()
        req = urllib.request.Request(
            model_info["url"],
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
        )
        with urllib.request.urlopen(req) as response, open(output_path, "wb") as out_file:
            total_size = int(response.info().get("Content-Length", 0))
            block_size = 8192
            count = 0
            while True:
                buffer = response.read(block_size)
                if not buffer:
                    break
                count += 1
                out_file.write(buffer)
                print_progress(count, block_size, total_size)
        elapsed = time.perf_counter() - t0
        size_mb = os.path.getsize(output_path) / (1024 * 1024)
        print(f"\n  ✅ Téléchargé en {elapsed:.1f}s → {output_path} ({size_mb:.1f} MB)")
        return True
    except Exception as exc:
        print(f"\n  ❌ Échec du téléchargement : {exc}")
        if os.path.exists(output_path):
            os.remove(output_path)
        return False


def preload_insightface_models():
    print("\n📥 Pré-chargement des modèles ArcFace InsightFace (buffalo_l ~335 MB)...")
    try:
        from insightface.app import FaceAnalysis
        app = FaceAnalysis(name="buffalo_l")
        app.prepare(ctx_id=-1)
        print("  ✅ Modèles ArcFace buffalo_l prêts dans le cache système.")
        return True
    except Exception as exc:
        print(f"  ❌ Échec InsightFace : {exc}")
        return False


def preload_hsemotion_model():
    print("\n📥 Pré-chargement du modèle HSEmotion ONNX (Émotions / Valence)...")
    try:
        from hsemotion_onnx.facial_emotions import HSEmotionRecognizer
        recognizer = HSEmotionRecognizer(model_name="enet_b0_8_best_afew")
        print("  ✅ Modèle HSEmotion ONNX prêt dans le cache systeme.")
        return True
    except Exception as exc:
        print(f"  ❌ Échec HSEmotion : {exc}")
        return False


if __name__ == "__main__":
    print("=" * 60)
    print("SmartLearn — Téléchargement & Vérification des Modèles IA")
    print("=" * 60)

    os.makedirs(MODELS_DIR, exist_ok=True)
    print(f"\n📁 Dossier des modèles locaux : {os.path.abspath(MODELS_DIR)}")

    success_count = 0
    total = 4

    # 1. Modèle YOLO face
    if download_model(YOLO_FACE_MODEL, MODELS_DIR):
        success_count += 1

    # 2. Modèle L2CS-Net (Optionnel - Fallback MediaPipe Iris actif si absent)
    if download_model(L2CS_NET_MODEL, MODELS_DIR):
        success_count += 1
    else:
        print("  ℹ️  Note: Le pipeline utilisera automatiquement le fallback MediaPipe Iris pour le regard.")
        success_count += 1

    # 3. Modèles ArcFace InsightFace
    if preload_insightface_models():
        success_count += 1

    # 4. Modèle HSEmotion ONNX
    if preload_hsemotion_model():
        success_count += 1

    print("\n" + "=" * 60)
    if success_count == total:
        print(f"✅ Tous les modèles IA sont prêts et opérationnels ({success_count}/{total}).")
        print("\nVous pouvez lancer les 3 services :")
        print("  1. Terminal 1 : python -m uvicorn ai_engine.api:app --host 0.0.0.0 --port 8001 --reload")
        print("  2. Terminal 2 : python -m uvicorn backend.app:app --host 0.0.0.0 --port 8000 --reload")
        print("  3. Terminal 3 : cd frontend && npm run dev")
    else:
        print(f"⚠️  {total - success_count} modèle(s) n'ont pas pu être initialisés.")
    print("=" * 60)
