"""
Service de retrieval — Module RAG SmartLearn-Presence.

Interroge ChromaDB pour retrouver les chunks les plus pertinents
depuis deux collections :
  - "session_contents" : contenu du support de cours (filtré par session_id)
  - "knowledge_base"   : base de connaissances pédagogiques générales
"""

import logging
from typing import Optional

from backend.rag.ingestion import (
    get_embedding_model,
    get_chroma_client,
    COLLECTION_SESSION,
    COLLECTION_KB,
)

logger = logging.getLogger(__name__)


class RAGRetrievalService:
    """
    Service de retrieval sémantique sur ChromaDB.

    Méthodes :
      - query_session_content   : recherche dans le cours de la séance (filtre session_id)
      - query_knowledge_base    : recherche dans la base pédagogique générale
      - query_hybrid            : combine les deux sources (dual-RAG)
    """

    def __init__(self):
        self.model  = get_embedding_model()
        self.client = get_chroma_client()
        self._session_col = self.client.get_or_create_collection(COLLECTION_SESSION)
        self._kb_col      = self.client.get_or_create_collection(COLLECTION_KB)

    # ── Retrieval sur le contenu du cours ─────────────────────────────────────

    def query_session_content(
        self,
        session_id: str,
        query: str,
        top_k: int = 5,
    ) -> list[dict]:
        """
        Recherche les chunks les plus pertinents du support de cours d'une séance.

        Args:
            session_id : UUID de la séance (filtre ChromaDB where={"session_id": ...})
            query      : Texte de la requête sémantique
            top_k      : Nombre de résultats à retourner

        Returns:
            Liste de dicts {"text": str, "metadata": dict, "distance": float}
        """
        if self._session_col.count() == 0:
            logger.warning("[Retrieval] Collection session_contents vide.")
            return []

        query_embedding = self.model.encode(query, show_progress_bar=False).tolist()

        try:
            results = self._session_col.query(
                query_embeddings=[query_embedding],
                n_results=min(top_k, self._session_col.count()),
                where={"session_id": session_id},
                include=["documents", "metadatas", "distances"],
            )
        except Exception as e:
            logger.error(f"[Retrieval] Erreur query session_contents : {e}")
            return []

        return self._format_results(results)

    def get_all_session_chunks(self, session_id: str, max_chunks: int = 60) -> list[dict]:
        """
        Récupère TOUS les chunks du support de cours d'une séance (dans leur ordre d'origine).
        Utilisé pour générer un résumé complet et exhaustif couvrant l'ensemble du cours.

        Args:
            session_id : UUID de la séance
            max_chunks : Limite de sécurité de sécurité pour la taille du contexte

        Returns:
            Liste de dicts {"text": str, "metadata": dict}
        """
        if self._session_col.count() == 0:
            return []

        try:
            res = self._session_col.get(
                where={"session_id": session_id},
                include=["documents", "metadatas"],
                limit=max_chunks,
            )
            docs  = res.get("documents", []) or []
            metas = res.get("metadatas", []) or []

            items = []
            for doc, meta in zip(docs, metas):
                items.append({
                    "text": doc,
                    "metadata": meta or {},
                    "chunk_index": (meta or {}).get("chunk_index", 0),
                })
            # Trier selon l'ordre original des chunks du document
            items.sort(key=lambda x: x.get("chunk_index", 0))
            return items
        except Exception as e:
            logger.error(f"[Retrieval] Erreur get_all_session_chunks : {e}")
            return self.query_session_content(session_id=session_id, query="cours", top_k=20)

    # ── Retrieval sur la base de connaissances ────────────────────────────────

    def query_knowledge_base(
        self,
        query: str,
        top_k: int = 3,
    ) -> list[dict]:
        """
        Recherche dans la base de connaissances pédagogiques générales.

        Le champ "contenu" de chaque entrée JSON est utilisé comme document.
        Le champ "source" est retourné dans les métadonnées.

        Args:
            query : Texte de la requête sémantique
            top_k : Nombre de résultats à retourner

        Returns:
            Liste de dicts {"text": str, "metadata": dict, "distance": float}
        """
        if self._kb_col.count() == 0:
            logger.warning("[Retrieval] Collection knowledge_base vide — base non ingérée ?")
            return []

        query_embedding = self.model.encode(query, show_progress_bar=False).tolist()

        try:
            results = self._kb_col.query(
                query_embeddings=[query_embedding],
                n_results=min(top_k, self._kb_col.count()),
                include=["documents", "metadatas", "distances"],
            )
        except Exception as e:
            logger.error(f"[Retrieval] Erreur query knowledge_base : {e}")
            return []

        return self._format_results(results)

    # ── Retrieval hybride (dual-RAG) ──────────────────────────────────────────

    def query_hybrid(
        self,
        session_id: str,
        query: str,
        top_k_session: int = 3,
        top_k_kb: int = 2,
    ) -> dict:
        """
        Combine les deux sources de retrieval pour la génération de recommandations.

        Args:
            session_id    : UUID de la séance
            query         : Texte de la requête
            top_k_session : Nombre de chunks du cours à récupérer
            top_k_kb      : Nombre d'entrées de la KB à récupérer

        Returns:
            {
              "course_context":       str (texte concaténé des chunks du cours),
              "pedagogical_context":  str (texte concaténé des entrées KB),
              "course_chunks":        list[dict],
              "kb_chunks":            list[dict],
            }
        """
        course_chunks  = self.query_session_content(session_id, query, top_k=top_k_session)
        kb_chunks      = self.query_knowledge_base(query, top_k=top_k_kb)

        course_context     = "\n\n".join(c["text"] for c in course_chunks)
        pedagogical_context = "\n\n".join(
            f"• {c['text']} (Source : {c['metadata'].get('source', '')})"
            for c in kb_chunks
        )

        return {
            "course_context":      course_context,
            "pedagogical_context": pedagogical_context,
            "course_chunks":       course_chunks,
            "kb_chunks":           kb_chunks,
        }

    # ── Helpers ───────────────────────────────────────────────────────────────

    @staticmethod
    def _format_results(chroma_results: dict) -> list[dict]:
        """Convertit les résultats ChromaDB en liste de dicts propres."""
        out = []
        docs      = chroma_results.get("documents", [[]])[0]
        metas     = chroma_results.get("metadatas", [[]])[0]
        distances = chroma_results.get("distances", [[]])[0]

        for doc, meta, dist in zip(docs, metas, distances):
            out.append({
                "text":     doc,
                "metadata": meta or {},
                "distance": round(float(dist), 4),
            })
        return out

    # ── Statistiques ──────────────────────────────────────────────────────────

    def get_stats(self) -> dict:
        """Retourne le nombre d'entrées dans chaque collection ChromaDB."""
        return {
            "session_contents_count": self._session_col.count(),
            "knowledge_base_count":   self._kb_col.count(),
        }
