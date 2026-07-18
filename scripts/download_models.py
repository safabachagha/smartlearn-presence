"""
Script de téléchargement des modèles IA nécessaires au microservice Vision.

Usage :
    (venv) python scripts/download_models.py

Modèles téléchargés :
  - yolov8n-face.pt : Modèle YOLO v8 nano entraîné pour la détection de visages
    Source : https://github.com/akanametov/yolov8-face
    Taille : ~6 MB (très léger)

  - InsightFace buffalo_l : Téléchargé automatiquement par InsightFace au premier
    lancement. Ce script force le pré-téléchargement pour éviter les délais
    lors du premier appel API.
    Taille : ~280 MB
"""

import os
import sys
import urllib.request
import time


# ─── Configuration ────────────────────────────────────────────────────────────

MODELS_DIR = "./data/models"

YOLO_FACE_MODEL = {
    "filename": "yolov8n-face.pt",
    "url": "https://github.com/akanametov/yolov8-face/releases/download/v0.0.0/yolov8n-face.pt",
    "description": "YOLOv8 nano — détection de visages (6 MB)",
}


# ─── Utilitaires ──────────────────────────────────────────────────────────────

def print_progress(count, block_size, total_size):
    """Affiche la progression du téléchargement."""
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
    """
    Télécharge un modèle depuis une URL vers le dossier de sortie.
    Retourne True si succès, False sinon.
    """
    output_path = os.path.join(output_dir, model_info["filename"])

    if os.path.exists(output_path):
        size_mb = os.path.getsize(output_path) / (1024 * 1024)
        print(f"  ✅ Déjà présent : {output_path} ({size_mb:.1f} MB)")
        return True

    print(f"\n📥 Téléchargement : {model_info['description']}")
    print(f"   Source : {model_info['url']}")

    try:
        t0 = time.perf_counter()
        urllib.request.urlretrieve(model_info["url"], output_path, reporthook=print_progress)
        elapsed = time.perf_counter() - t0
        size_mb = os.path.getsize(output_path) / (1024 * 1024)
        print(f"\n  ✅ Téléchargé en {elapsed:.1f}s → {output_path} ({size_mb:.1f} MB)")
        return True
    except Exception as exc:
        print(f"\n  ❌ Échec du téléchargement : {exc}")
        if os.path.exists(output_path):
            os.remove(output_path)  # Supprimer le fichier partiel
        return False


def preload_insightface_models():
    """Force le téléchargement des modèles InsightFace buffalo_l."""
    print("\n📥 Pré-chargement des modèles InsightFace buffalo_l (~280 MB)...")
    print("   (téléchargement automatique par InsightFace)")
    try:
        from insightface.app import FaceAnalysis
        app = FaceAnalysis(name="buffalo_l")
        app.prepare(ctx_id=-1)
        print("  ✅ Modèles InsightFace buffalo_l prêts.")
        return True
    except Exception as exc:
        print(f"  ❌ Échec InsightFace : {exc}")
        return False


# ─── Main ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 60)
    print("SmartLearn — Téléchargement des modèles IA")
    print("=" * 60)

    # Créer le dossier des modèles
    os.makedirs(MODELS_DIR, exist_ok=True)
    print(f"\n📁 Dossier des modèles : {os.path.abspath(MODELS_DIR)}")

    success_count = 0
    total = 2  # YOLO + InsightFace

    # 1. Modèle YOLO face
    if download_model(YOLO_FACE_MODEL, MODELS_DIR):
        success_count += 1

    # 2. Modèles InsightFace buffalo_l
    if preload_insightface_models():
        success_count += 1

    # Résumé
    print("\n" + "=" * 60)
    if success_count == total:
        print(f"✅ Tous les modèles sont prêts ({success_count}/{total}).")
        print("\nVous pouvez maintenant lancer le microservice Vision :")
        print("  uvicorn vision_service.api:app --port 8001 --reload")
    else:
        print(f"⚠️  {total - success_count} modèle(s) n'ont pas pu être téléchargés.")
        print("Vérifiez votre connexion Internet et relancez ce script.")
        sys.exit(1)
    print("=" * 60)
