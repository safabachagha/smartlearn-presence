"""
Module d'instrumentation et de logging de latence et métriques pour le Backend FastAPI.
Enregistre les mesures réelles (temps total reconnaissance faciale, taille des frames) dans data/benchmark_latencies.csv.
"""

import os
import csv
import threading
from datetime import datetime

_CSV_LOCK = threading.Lock()


def _get_csv_path() -> str:
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_dir = os.path.join(base_dir, "data")
    if not os.path.exists(data_dir):
        os.makedirs(data_dir, exist_ok=True)
    return os.path.join(data_dir, "benchmark_latencies.csv")


def log_benchmark(etape: str, valeur: float) -> None:
    """
    Enregistre une mesure dans le fichier CSV.
    Format : timestamp, etape, latence_ms
    """
    try:
        csv_path = _get_csv_path()
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        val_rounded = round(float(valeur), 3)

        with _CSV_LOCK:
            file_exists = os.path.isfile(csv_path)
            with open(csv_path, mode="a", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                if not file_exists or os.path.getsize(csv_path) == 0:
                    writer.writerow(["timestamp", "etape", "latence_ms"])
                writer.writerow([now_str, etape, val_rounded])
    except Exception as exc:
        import logging
        logging.getLogger(__name__).debug(f"[BenchmarkLogger] Erreur écriture CSV : {exc}")
