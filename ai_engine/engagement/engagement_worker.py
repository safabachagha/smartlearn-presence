"""
Module d'exécution asynchrone pour l'analyse d'engagement.

Architecture :
- Queue asynchrone : asyncio.Queue(maxsize=100)
- Stratégie de débordement : Drop-Oldest (supprime la plus ancienne frame si la file est pleine)
- Worker Pool : ThreadPoolExecutor isolé avec 4 workers dédiés (MAX_ENGAGEMENT_WORKERS)
"""

import os
import asyncio
import logging
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

# Configuration
MAX_QUEUE_SIZE = int(os.getenv("MAX_ENGAGEMENT_QUEUE_SIZE", "100"))
MAX_WORKERS = int(os.getenv("MAX_ENGAGEMENT_WORKERS", "4"))

# Pool de threads dédié à l'engagement (totalement isolé de la reconnaissance faciale)
engagement_executor = ThreadPoolExecutor(max_workers=MAX_WORKERS, thread_name_prefix="EngagementWorker")


class EngagementQueueManager:
    """Gestionnaire de la file d'attente d'engagement et des workers arrières-plan."""

    _instance: Optional["EngagementQueueManager"] = None

    @classmethod
    def get_instance(cls) -> "EngagementQueueManager":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def __init__(self) -> None:
        self.maxsize = MAX_QUEUE_SIZE
        self.queue: asyncio.Queue = asyncio.Queue(maxsize=self.maxsize)
        self.is_running = False
        self._worker_tasks = []
        logger.info(f"[EngagementWorker] Queue initialisée (maxsize={self.maxsize}, workers={MAX_WORKERS}).")

    async def start(self) -> None:
        """Démarre les workers d'arrière-plan."""
        if self.is_running:
            return
        self.is_running = True
        loop = asyncio.get_event_loop()
        for i in range(MAX_WORKERS):
            task = loop.create_task(self._worker_loop(i))
            self._worker_tasks.append(task)
        logger.info(f"[EngagementWorker] {MAX_WORKERS} workers démarrés.")

    async def stop(self) -> None:
        """Arrête proprement les workers."""
        self.is_running = False
        for task in self._worker_tasks:
            task.cancel()
        self._worker_tasks.clear()
        logger.info("[EngagementWorker] Workers arrêtés.")

    async def enqueue_frame(self, item: Dict[str, Any]) -> bool:
        """
        Dépose une frame dans la file.
        Applique la stratégie Drop-Oldest si la file est pleine.
        """
        if self.queue.full():
            try:
                # Stratégie Drop-Oldest : retirer le plus ancien élément
                dropped_item = self.queue.get_nowait()
                self.queue.task_done()
                logger.warning(
                    f"[EngagementQueue] File pleine ({self.maxsize}) — "
                    f"ancienne frame de l'étudiant {dropped_item.get('student_id', 'inconnu')} abandonnée."
                )
            except asyncio.QueueEmpty:
                pass

        try:
            self.queue.put_nowait(item)
            return True
        except asyncio.QueueFull:
            logger.error("[EngagementQueue] Échec de l'insertion dans la file.")
            return False

    async def _worker_loop(self, worker_id: int) -> None:
        """Boucle d'exécution d'un worker."""
        while self.is_running:
            try:
                item = await self.queue.get()
                loop = asyncio.get_event_loop()

                image_bytes = item.get("image_bytes")
                student_id  = item.get("student_id")
                timestamp   = item.get("timestamp")

                if image_bytes:
                    # Appel direct au pipeline via la méthode analyze()
                    # (process_engagement_frame n'existe pas — bug corrigé)
                    import cv2
                    import numpy as np
                    from ai_engine.engagement.engagement_pipeline import get_engagement_pipeline

                    def _run_pipeline():
                        nparr = np.frombuffer(image_bytes, np.uint8)
                        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                        if frame is not None:
                            pipeline = get_engagement_pipeline()
                            return pipeline.analyze(
                                frame,
                                timestamp=timestamp,
                                student_id=student_id,
                            )
                        return None

                    await loop.run_in_executor(engagement_executor, _run_pipeline)

                self.queue.task_done()
            except asyncio.CancelledError:
                break
            except Exception as exc:
                logger.error(f"[EngagementWorker-{worker_id}] Erreur traitement frame: {exc}")
                try:
                    self.queue.task_done()
                except Exception:
                    pass
