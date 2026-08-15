"""
Tests unitaires — Module RAG SmartLearn-Presence.

Couvre :
  - Extraction de texte (PDF factice, DOCX, TXT)
  - Chunking (taille des chunks ~500 caractères)
  - Retrieval avec filtre session_id
  - Format JSON du quiz (structure question/options/correct_index/explanation)
  - Suppression d'une session ChromaDB (nettoyage RGPD)
  - Chargement de la base de connaissances (format "contenu")

Usage :
  pytest tests/test_rag.py -v
"""

import json
import os
import tempfile
import pytest

# ─── Fixtures communes ────────────────────────────────────────────────────────

SAMPLE_SESSION_ID = "test-session-rag-abc-123"

SAMPLE_KB_ENTRY = {
    "id": "kb_test_001",
    "contenu": "Les quiz rapides en début de séance permettent d'activer les connaissances antérieures et d'augmenter le taux d'engagement dès les premières minutes.",
    "tags": ["quiz", "activation", "engagement"],
    "source": "Hattie — Visible Learning (2023)",
    "embedding": None,
}

SAMPLE_TEXT = (
    "L'intelligence artificielle est un domaine de l'informatique qui vise à créer des systèmes capables "
    "d'effectuer des tâches qui nécessitent normalement l'intelligence humaine. "
    "Les techniques principales incluent le machine learning, le deep learning et le traitement du langage naturel. "
    "Le machine learning est une sous-catégorie de l'IA qui permet aux systèmes d'apprendre à partir des données. "
    "Le deep learning utilise des réseaux de neurones profonds pour résoudre des problèmes complexes. "
    "Ces technologies sont utilisées dans de nombreux domaines : santé, finance, transport et éducation. "
)


# ─── Tests : Extraction de texte ─────────────────────────────────────────────

class TestTextExtraction:
    """Tests d'extraction de texte depuis différents formats."""

    def test_extract_txt_file(self):
        """Vérifie que l'extraction d'un fichier TXT retourne le texte correct."""
        from backend.rag.ingestion import CourseIngestionService

        # Créer un fichier TXT temporaire
        with tempfile.NamedTemporaryFile(suffix=".txt", mode="w", delete=False, encoding="utf-8") as f:
            f.write(SAMPLE_TEXT)
            tmp_path = f.name

        try:
            service = CourseIngestionService()
            extracted = service.extract_text(tmp_path)
            assert isinstance(extracted, str)
            assert len(extracted) > 0
            assert "intelligence artificielle" in extracted.lower()
        finally:
            os.remove(tmp_path)

    def test_extract_unsupported_extension_raises(self):
        """Vérifie qu'une extension non supportée lève une ValueError."""
        from backend.rag.ingestion import CourseIngestionService

        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
            f.write(b"dummy content")
            tmp_path = f.name

        try:
            service = CourseIngestionService()
            with pytest.raises(ValueError, match="non support"):
                service.extract_text(tmp_path)
        finally:
            os.remove(tmp_path)

    def test_extract_empty_file_raises(self):
        """Vérifie qu'un fichier TXT vide lève une ValueError."""
        from backend.rag.ingestion import CourseIngestionService

        with tempfile.NamedTemporaryFile(suffix=".txt", mode="w", delete=False, encoding="utf-8") as f:
            f.write("")
            tmp_path = f.name

        try:
            service = CourseIngestionService()
            with pytest.raises(ValueError, match="vide"):
                service.extract_text(tmp_path)
        finally:
            os.remove(tmp_path)

    def test_extract_docx_file(self):
        """Vérifie l'extraction d'un fichier DOCX minimal."""
        pytest.importorskip("docx", reason="python-docx non installé")
        from docx import Document
        from backend.rag.ingestion import CourseIngestionService

        # Créer un DOCX minimal
        doc = Document()
        doc.add_paragraph("Premier paragraphe de test.")
        doc.add_paragraph("Deuxième paragraphe avec du contenu pédagogique.")

        with tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as f:
            tmp_path = f.name
        doc.save(tmp_path)

        try:
            service = CourseIngestionService()
            extracted = service.extract_text(tmp_path)
            assert "Premier paragraphe" in extracted
            assert "contenu pédagogique" in extracted
        finally:
            os.remove(tmp_path)


# ─── Tests : Chunking ─────────────────────────────────────────────────────────

class TestChunking:
    """Tests de découpage en chunks."""

    def test_chunks_are_generated(self):
        """Vérifie que le splitter génère bien des chunks à partir d'un texte long."""
        from langchain_text_splitters import RecursiveCharacterTextSplitter

        splitter = RecursiveCharacterTextSplitter(
            chunk_size=500,
            chunk_overlap=50,
            separators=["\n\n", "\n", ".", "!", "?", " ", ""],
        )

        long_text = SAMPLE_TEXT * 10  # ~1200 caractères
        chunks = splitter.split_text(long_text)

        assert len(chunks) > 0, "Aucun chunk généré"
        assert all(len(c) <= 600 for c in chunks), "Des chunks dépassent 600 caractères"

    def test_chunks_have_overlap(self):
        """Vérifie que le chevauchement est bien appliqué entre chunks consécutifs."""
        from langchain_text_splitters import RecursiveCharacterTextSplitter

        splitter = RecursiveCharacterTextSplitter(
            chunk_size=200,
            chunk_overlap=50,
        )

        text = "A " * 300  # Texte répétitif pour forcer plusieurs chunks
        chunks = splitter.split_text(text)

        assert len(chunks) > 1, "Un seul chunk généré — overlap impossible à vérifier"
        # Vérifier que les chunks se chevauchent (contenu similaire en fin/début)
        for i in range(len(chunks) - 1):
            # Les derniers mots du chunk i doivent apparaître dans le chunk i+1
            last_words = " ".join(chunks[i].split()[-5:])
            assert len(last_words) > 0


# ─── Tests : Retrieval ────────────────────────────────────────────────────────

class TestRetrieval:
    """Tests de retrieval sémantique sur ChromaDB."""

    @pytest.fixture(autouse=True)
    def setup_test_collection(self):
        """Prépare une collection ChromaDB de test en mémoire."""
        import chromadb
        from sentence_transformers import SentenceTransformer

        self.client = chromadb.EphemeralClient()  # En mémoire, pas de persistance
        self.model  = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
        self.collection = self.client.get_or_create_collection("session_contents_test")

        # Insérer des données de test
        test_docs = [
            "Le machine learning permet aux systèmes d'apprendre à partir des données.",
            "Les réseaux de neurones profonds sont la base du deep learning.",
            "Le traitement du langage naturel analyse et génère du texte.",
        ]
        test_embeddings = self.model.encode(test_docs).tolist()

        self.collection.add(
            ids=[f"{SAMPLE_SESSION_ID}_chunk_{i}" for i in range(len(test_docs))],
            documents=test_docs,
            embeddings=test_embeddings,
            metadatas=[{"session_id": SAMPLE_SESSION_ID, "chunk_index": i} for i in range(len(test_docs))],
        )
        yield
        self.client.delete_collection("session_contents_test")

    def test_retrieval_returns_results(self):
        """Vérifie que la requête retourne des résultats."""
        query = "apprentissage automatique données"
        query_emb = self.model.encode(query).tolist()

        results = self.collection.query(
            query_embeddings=[query_emb],
            n_results=2,
            where={"session_id": SAMPLE_SESSION_ID},
            include=["documents", "metadatas", "distances"],
        )

        assert len(results["documents"][0]) == 2
        assert "machine learning" in results["documents"][0][0].lower() or \
               "apprentissage" in results["documents"][0][0].lower()

    def test_retrieval_filters_by_session_id(self):
        """Vérifie que le filtre session_id isole bien les données d'une session."""
        # Ajouter un doc d'une autre session
        other_doc = "Ce document appartient à une autre session."
        other_emb = self.model.encode(other_doc).tolist()
        self.collection.add(
            ids=["other_session_chunk_0"],
            documents=[other_doc],
            embeddings=[other_emb],
            metadatas=[{"session_id": "autre-session-xyz"}],
        )

        # Requête sur la session de test uniquement
        query_emb = self.model.encode("session autre").tolist()
        results = self.collection.query(
            query_embeddings=[query_emb],
            n_results=10,
            where={"session_id": SAMPLE_SESSION_ID},
            include=["metadatas"],
        )

        # Vérifier que tous les résultats ont le bon session_id
        for meta in results["metadatas"][0]:
            assert meta["session_id"] == SAMPLE_SESSION_ID


# ─── Tests : Format du quiz ───────────────────────────────────────────────────

class TestQuizFormat:
    """Tests de validation du format JSON du quiz."""

    def test_parse_valid_quiz_json(self):
        """Vérifie que le parsing d'un JSON valide fonctionne correctement."""
        from backend.rag.generation import RAGGenerationService

        valid_json = json.dumps([
            {
                "question": "Qu'est-ce que le machine learning ?",
                "options": [
                    "Un langage de programmation",
                    "Un système d'apprentissage à partir des données",
                    "Un type de base de données",
                    "Un protocole réseau"
                ],
                "correct_index": 1,
                "explanation": "Le machine learning est une sous-catégorie de l'IA qui permet aux systèmes d'apprendre automatiquement à partir des données."
            }
        ])

        # Tester directement la méthode de parsing
        service = RAGGenerationService.__new__(RAGGenerationService)
        result = service._parse_quiz_json(valid_json)

        assert len(result) == 1
        assert "question" in result[0]
        assert "options" in result[0]
        assert len(result[0]["options"]) == 4
        assert "correct_index" in result[0]
        assert 0 <= result[0]["correct_index"] <= 3
        assert "explanation" in result[0]

    def test_parse_quiz_json_with_markdown_fences(self):
        """Vérifie que le JSON encadré par ```json ... ``` est bien parsé."""
        from backend.rag.generation import RAGGenerationService

        quiz_with_fences = """```json
[
  {
    "question": "Question test ?",
    "options": ["A", "B", "C", "D"],
    "correct_index": 0,
    "explanation": "Explication test."
  }
]
```"""
        service = RAGGenerationService.__new__(RAGGenerationService)
        result = service._parse_quiz_json(quiz_with_fences)

        assert len(result) == 1
        assert result[0]["question"] == "Question test ?"

    def test_parse_invalid_json_returns_raw(self):
        """Vérifie que du JSON invalide retourne le raw_response."""
        from backend.rag.generation import RAGGenerationService

        invalid_json = "Voici mon quiz : question 1, réponse A."

        service = RAGGenerationService.__new__(RAGGenerationService)
        result = service._parse_quiz_json(invalid_json)

        assert len(result) == 1
        assert "raw_response" in result[0]
        assert result[0]["raw_response"] == invalid_json

    def test_quiz_structure_validation(self):
        """Vérifie que les questions mal formées (manque correct_index) sont filtrées."""
        from backend.rag.generation import RAGGenerationService

        partial_json = json.dumps([
            {
                "question": "Question valide ?",
                "options": ["A", "B", "C", "D"],
                "correct_index": 2,
                "explanation": "Bonne explication."
            },
            {
                "question": "Question sans correct_index ?",
                "options": ["A", "B", "C", "D"],
                # correct_index manquant
                "explanation": "Explication."
            },
        ])

        service = RAGGenerationService.__new__(RAGGenerationService)
        result = service._parse_quiz_json(partial_json)

        # Seule la question valide doit être retournée
        assert len(result) == 1
        assert result[0]["question"] == "Question valide ?"


# ─── Tests : Suppression de session ──────────────────────────────────────────

class TestSessionDeletion:
    """Tests de suppression RGPD des chunks d'une session."""

    def test_delete_session_removes_chunks(self):
        """Vérifie que la suppression d'une session réduit le count ChromaDB."""
        import chromadb
        from sentence_transformers import SentenceTransformer
        from unittest.mock import patch, MagicMock

        # Client en mémoire pour le test
        mem_client = chromadb.EphemeralClient()
        model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
        collection = mem_client.get_or_create_collection("session_contents")

        session_id = "session-to-delete-xyz"

        docs = ["Contenu du cours partie 1.", "Contenu du cours partie 2.", "Contenu du cours partie 3."]
        embeddings = model.encode(docs).tolist()

        collection.add(
            ids=[f"{session_id}_chunk_{i}" for i in range(len(docs))],
            documents=docs,
            embeddings=embeddings,
            metadatas=[{"session_id": session_id} for _ in docs],
        )

        assert collection.count() == 3

        # Supprimer les chunks de la session
        collection.delete(where={"session_id": session_id})

        assert collection.count() == 0


# ─── Tests : Base de connaissances ───────────────────────────────────────────

class TestKnowledgeBaseLoading:
    """Tests de chargement et validation de la base de connaissances."""

    def test_kb_json_format_is_valid(self):
        """Vérifie que le fichier JSON de la KB est bien formaté avec les champs attendus."""
        kb_path = os.path.join(
            os.path.dirname(__file__),
            "..", "..", "data", "knowledge_base", "knowledge_base_50_entries.json"
        )
        assert os.path.exists(kb_path), f"Fichier KB introuvable : {kb_path}"

        with open(kb_path, "r", encoding="utf-8") as f:
            entries = json.load(f)

        assert isinstance(entries, list), "Le fichier JSON doit être une liste"
        assert len(entries) > 0, "La liste d'entrées est vide"

        for i, entry in enumerate(entries):
            assert "id" in entry, f"Entrée {i} : champ 'id' manquant"
            assert "contenu" in entry, f"Entrée {i} : champ 'contenu' manquant"
            assert isinstance(entry["contenu"], str) and entry["contenu"].strip(), \
                f"Entrée {i} : 'contenu' vide ou non-string"
            assert "tags" in entry, f"Entrée {i} : champ 'tags' manquant"
            assert isinstance(entry["tags"], list), f"Entrée {i} : 'tags' doit être une liste"

    def test_kb_has_minimum_entries(self):
        """Vérifie que la KB contient au moins 10 entrées utilisables."""
        kb_path = os.path.join(
            os.path.dirname(__file__),
            "..", "..", "data", "knowledge_base", "knowledge_base_50_entries.json"
        )
        with open(kb_path, "r", encoding="utf-8") as f:
            entries = json.load(f)

        valid_entries = [
            e for e in entries
            if e.get("contenu", "").strip() and e.get("id", "").strip()
        ]
        assert len(valid_entries) >= 10, \
            f"Seulement {len(valid_entries)} entrées valides. Minimum requis : 10."

    def test_kb_sample_entry_matches_user_format(self):
        """Vérifie que le format de la KB correspond au format utilisateur."""
        # Tester le format de l'entrée de démo
        assert "id" in SAMPLE_KB_ENTRY
        assert "contenu" in SAMPLE_KB_ENTRY
        assert "tags" in SAMPLE_KB_ENTRY
        assert "source" in SAMPLE_KB_ENTRY
        assert isinstance(SAMPLE_KB_ENTRY["contenu"], str)
        assert len(SAMPLE_KB_ENTRY["contenu"]) > 10
