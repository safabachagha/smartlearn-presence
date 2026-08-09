"""
Service d'ingestion de supports de cours — Module RAG SmartLearn-Presence.

Extrait le texte de fichiers PDF, PPTX ou DOCX uploadés par l'enseignant,
découpe en chunks, génère les embeddings et stocke dans ChromaDB
avec le metadata session_id pour isolation RGPD par séance.

Format du fichier JSON de base de connaissances attendu :
  [
    {
      "id": "kb_001",
      "contenu": "...",    ← champ texte principal
      "tags": ["..."],
      "source": "...",
      "embedding": null
    },
    ...
  ]
"""

import os
import json
import logging
import tempfile
from pathlib import Path
from typing import Optional

import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
from langchain_text_splitters import RecursiveCharacterTextSplitter

logger = logging.getLogger(__name__)

# ─── Configuration ────────────────────────────────────────────────────────────

CHROMA_DB_DIR = os.getenv("CHROMA_DB_DIR", "./data/chroma_db")
KB_JSON_PATH = os.path.join(
    os.path.dirname(__file__),
    "..", "..", "data", "knowledge_base", "knowledge_base_50_entries.json"
)

EMBEDDING_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
COLLECTION_SESSION   = "session_contents"
COLLECTION_KB        = "knowledge_base"

# ─── Singleton : modèle d'embedding (chargé une seule fois) ──────────────────

_embedding_model: Optional[SentenceTransformer] = None


def get_embedding_model() -> SentenceTransformer:
    """
    Retourne le modèle d'embedding (singleton).
    Charge all-MiniLM-L6-v2 une seule fois au premier appel.
    """
    global _embedding_model
    if _embedding_model is None:
        logger.info(f"[Ingestion] Chargement du modèle d'embedding : {EMBEDDING_MODEL_NAME}")
        _embedding_model = SentenceTransformer(EMBEDDING_MODEL_NAME)
        logger.info("[Ingestion] Modèle d'embedding chargé.")
    return _embedding_model


# ─── Singleton : client ChromaDB ─────────────────────────────────────────────

_chroma_client: Optional[chromadb.PersistentClient] = None


def get_chroma_client() -> chromadb.PersistentClient:
    """Retourne le client ChromaDB persistant (singleton)."""
    global _chroma_client
    if _chroma_client is None:
        os.makedirs(CHROMA_DB_DIR, exist_ok=True)
        _chroma_client = chromadb.PersistentClient(path=CHROMA_DB_DIR)
        logger.info(f"[Ingestion] ChromaDB initialisé : {CHROMA_DB_DIR}")
    return _chroma_client


# ─── Service d'ingestion ─────────────────────────────────────────────────────

class CourseIngestionService:
    """
    Service d'ingestion des supports de cours.

    Responsabilités :
      - Extraire le texte de PDF / PPTX / DOCX
      - Découper en chunks (RecursiveCharacterTextSplitter)
      - Encoder avec sentence-transformers
      - Stocker dans ChromaDB collection "session_contents"
      - Ingérer la base de connaissances JSON dans "knowledge_base"
    """

    def __init__(self):
        self.model  = get_embedding_model()
        self.client = get_chroma_client()
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=500,
            chunk_overlap=50,
            separators=["\n\n", "\n", ".", "!", "?", " ", ""],
        )

        # Initialiser les collections
        self._session_col = self.client.get_or_create_collection(COLLECTION_SESSION)
        self._kb_col      = self.client.get_or_create_collection(COLLECTION_KB)

        # Ingérer la base de connaissances si elle est vide
        self._ensure_knowledge_base_ingested()

    # ── Extraction de texte ───────────────────────────────────────────────────

    def extract_text(self, file_path: str) -> str:
        """
        Détecte l'extension du fichier et extrait le texte brut.

        Args:
            file_path: Chemin absolu vers le fichier

        Returns:
            Texte brut extrait

        Raises:
            ValueError: Extension non supportée ou fichier vide
        """
        ext = Path(file_path).suffix.lower()
        text = ""

        if ext == ".pdf":
            text = self._extract_pdf(file_path)
        elif ext == ".pptx":
            text = self._extract_pptx(file_path)
        elif ext in (".docx", ".doc"):
            text = self._extract_docx(file_path)
        elif ext == ".txt":
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                text = f.read()
        else:
            raise ValueError(f"Extension '{ext}' non supportée. Formats acceptés : PDF, PPTX, DOCX, TXT.")

        text = text.strip()
        if not text:
            raise ValueError("Le fichier est vide ou son texte n'a pas pu être extrait.")

        return text

    def _extract_pdf(self, file_path: str) -> str:
        """Extraction PDF avec pdfplumber (meilleure gestion de la mise en page)."""
        try:
            import pdfplumber
        except ImportError:
            raise ImportError("pdfplumber est requis pour l'extraction PDF. Installez-le avec : pip install pdfplumber")

        pages_text = []
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    pages_text.append(page_text)

        return "\n\n".join(pages_text)

    def _extract_pptx(self, file_path: str) -> str:
        """Extraction PPTX avec python-pptx (titre + corps de chaque slide)."""
        try:
            from pptx import Presentation
        except ImportError:
            raise ImportError("python-pptx est requis. Installez-le avec : pip install python-pptx")

        prs = Presentation(file_path)
        slides_text = []
        for i, slide in enumerate(prs.slides, 1):
            slide_parts = [f"--- Slide {i} ---"]
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text.strip():
                    slide_parts.append(shape.text.strip())
            if len(slide_parts) > 1:
                slides_text.append("\n".join(slide_parts))

        return "\n\n".join(slides_text)

    def _extract_docx(self, file_path: str) -> str:
        """Extraction DOCX avec python-docx (paragraphes)."""
        try:
            from docx import Document
        except ImportError:
            raise ImportError("python-docx est requis. Installez-le avec : pip install python-docx")

        doc = Document(file_path)
        paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        return "\n\n".join(paragraphs)

    # ── Ingestion d'un support de cours ──────────────────────────────────────

    def ingest_course(self, session_id: str, file_path: str, filename: str) -> dict:
        """
        Pipeline complet d'ingestion d'un support de cours.

        1. Extrait le texte brut du fichier
        2. Découpe en chunks (500 chars, overlap 50)
        3. Encode les chunks avec sentence-transformers
        4. Stocke dans ChromaDB (collection "session_contents")

        Args:
            session_id: UUID de la séance (pour filtre RGPD)
            file_path: Chemin vers le fichier temporaire
            filename: Nom original du fichier

        Returns:
            {"session_id": str, "chunks_count": int, "filename": str}
        """
        logger.info(f"[Ingestion] Début ingestion pour session={session_id}, fichier={filename}")

        # 1. Extraction
        raw_text = self.extract_text(file_path)
        logger.info(f"[Ingestion] Texte extrait : {len(raw_text)} caractères")

        # 2. Chunking
        chunks = self.splitter.split_text(raw_text)
        if not chunks:
            raise ValueError("Aucun chunk généré depuis le fichier.")
        logger.info(f"[Ingestion] {len(chunks)} chunks générés")

        # 3. Encodage
        embeddings = self.model.encode(chunks, show_progress_bar=False).tolist()

        # 4. Stockage dans ChromaDB
        ids       = [f"{session_id}_chunk_{i}" for i in range(len(chunks))]
        metadatas = [
            {
                "session_id":  session_id,
                "source":      filename,
                "chunk_index": i,
                "type":        "course_content",
            }
            for i in range(len(chunks))
        ]

        self._session_col.add(
            ids=ids,
            documents=chunks,
            embeddings=embeddings,
            metadatas=metadatas,
        )

        logger.info(f"[Ingestion] {len(chunks)} chunks stockés dans ChromaDB (session={session_id})")
        return {"session_id": session_id, "chunks_count": len(chunks), "filename": filename}

    # ── Suppression d'une session (RGPD) ─────────────────────────────────────

    def delete_session(self, session_id: str) -> int:
        """
        Supprime tous les chunks d'une session de ChromaDB (nettoyage RGPD).

        Args:
            session_id: UUID de la séance à nettoyer

        Returns:
            Nombre de chunks supprimés
        """
        before = self._session_col.count()
        self._session_col.delete(where={"session_id": session_id})
        after  = self._session_col.count()
        deleted = before - after
        logger.info(f"[Ingestion] Session {session_id} nettoyée — {deleted} chunks supprimés")
        return deleted

    # ── Ingestion de la base de connaissances pédagogiques ───────────────────

    def _ensure_knowledge_base_ingested(self) -> None:
        """
        Charge et ingère le fichier knowledge_base_50_entries.json dans ChromaDB
        si la collection "knowledge_base" est vide.

        Format attendu du JSON :
          [{"id": "kb_001", "contenu": "...", "tags": [...], "source": "...", "embedding": null}]
        """
        if self._kb_col.count() > 0:
            logger.info(f"[Ingestion] Base de connaissances déjà ingérée ({self._kb_col.count()} entrées).")
            return

        kb_path = Path(KB_JSON_PATH).resolve()
        if not kb_path.exists():
            logger.warning(f"[Ingestion] Fichier base de connaissances introuvable : {kb_path}")
            return

        logger.info(f"[Ingestion] Ingestion de la base de connaissances : {kb_path}")

        with open(kb_path, "r", encoding="utf-8") as f:
            entries = json.load(f)

        if not isinstance(entries, list) or not entries:
            logger.error("[Ingestion] Le fichier JSON est vide ou mal formaté.")
            return

        # Adapter au format du fichier utilisateur :
        # {"id": "kb_001", "contenu": "...", "tags": [...], "source": "..."}
        ids        = []
        documents  = []
        metadatas  = []
        embeddings = []

        for entry in entries:
            entry_id = str(entry.get("id", ""))
            # Le champ texte principal est "contenu" (format de votre fichier)
            text = str(entry.get("contenu", entry.get("content", ""))).strip()
            if not text or not entry_id:
                continue

            tags   = entry.get("tags", [])
            source = str(entry.get("source", ""))

            ids.append(entry_id)
            documents.append(text)
            metadatas.append({
                "tags":   ", ".join(tags) if isinstance(tags, list) else str(tags),
                "source": source,
                "type":   "knowledge_base",
            })
            embeddings.append(self.model.encode(text, show_progress_bar=False).tolist())

        if not ids:
            logger.warning("[Ingestion] Aucune entrée valide dans la base de connaissances.")
            return

        self._kb_col.add(
            ids=ids,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
        )
        logger.info(f"[Ingestion] {len(ids)} entrées de la base de connaissances ingérées.")
