"""
Routes FastAPI — Module RAG SmartLearn-Presence.

Endpoints :
  POST   /rag/ingest                      — Upload + ingestion d'un support de cours
  POST   /rag/summary                     — Génération & persistance du résumé du cours
  POST   /rag/quiz                        — Génération & persistance du quiz QCM
  POST   /rag/recommendations             — Génération & persistance des recommandations
  GET    /rag/session/{session_id}/saved  — Récupération des artéfacts RAG sauvegardés (résumé, quiz, recs)
  DELETE /rag/session/{session_id}        — Nettoyage RGPD des chunks d'une session
  GET    /rag/status                      — Statut des collections ChromaDB + LLM
"""

import os
import json
import logging
import tempfile
from pathlib import Path
from functools import lru_cache
from uuid import UUID

from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from backend.config.database import get_db
from backend.auth.dependencies import get_current_teacher, get_current_user
from backend.models.user import User
from backend.models.recommendations import Recommendation as RecommendationModel
from backend.rag.ingestion    import CourseIngestionService
from backend.rag.retrieval    import RAGRetrievalService
from backend.rag.generation   import RAGGenerationService
from backend.rag.models import (
    IngestionResponse,
    SummaryResponse,
    SummaryRequest,
    QuizResponse,
    QuizRequest,
    RecommendationResponse,
    RecommendationRequest,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/rag", tags=["RAG — Base de Connaissances Pédagogique"])

ALLOWED_EXTENSIONS = {".pdf", ".pptx", ".docx", ".txt"}
MAX_FILE_SIZE_MB   = 50


@lru_cache(maxsize=1)
def _get_ingestion_service() -> CourseIngestionService:
    return CourseIngestionService()


@lru_cache(maxsize=1)
def _get_retrieval_service() -> RAGRetrievalService:
    return RAGRetrievalService()


@lru_cache(maxsize=1)
def _get_generation_service() -> RAGGenerationService:
    retrieval = _get_retrieval_service()
    return RAGGenerationService(retrieval_service=retrieval)


def get_ingestion()  -> CourseIngestionService:  return _get_ingestion_service()
def get_retrieval()  -> RAGRetrievalService:      return _get_retrieval_service()
def get_generation() -> RAGGenerationService:     return _get_generation_service()


# ─── Helper de persistance PostgreSQL ──────────────────────────────────────

def _save_rag_artifact(db: Session, session_id_str: str, artifact_type: str, content: str, source_chunks: dict = None):
    """Enregistre ou met à jour un artéfact RAG (summary, quiz, recommendation) dans PostgreSQL."""
    try:
        sid = UUID(session_id_str)
    except ValueError:
        logger.warning(f"[RAG/DB] session_id invalide : {session_id_str}")
        return

    existing = db.query(RecommendationModel).filter(
        RecommendationModel.session_id == sid,
        RecommendationModel.type == artifact_type
    ).first()

    if existing:
        existing.content = content
        existing.source_chunks = source_chunks
    else:
        new_record = RecommendationModel(
            session_id=sid,
            type=artifact_type,
            content=content,
            source_chunks=source_chunks
        )
        db.add(new_record)

    try:
        db.commit()
    except Exception as e:
        db.rollback()
        logger.error(f"[RAG/DB] Erreur de sauvegarde PostgreSQL : {e}")


# ─── POST /rag/ingest ─────────────────────────────────────────────────────────

@router.post(
    "/ingest",
    response_model=IngestionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Ingestion d'un support de cours (PDF, PPTX, DOCX, TXT)",
)
async def ingest_course(
    session_id: str,
    file: UploadFile = File(..., description="Support de cours à ingérer"),
    current_teacher: User = Depends(get_current_teacher),
    ingestion: CourseIngestionService = Depends(get_ingestion),
):
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Extension '{ext}' non supportée. Formats acceptés : {', '.join(ALLOWED_EXTENSIONS)}",
        )

    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Le fichier uploadé est vide.",
        )

    if len(file_bytes) > MAX_FILE_SIZE_MB * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Fichier trop volumineux. Taille maximale : {MAX_FILE_SIZE_MB} Mo.",
        )

    with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp:
        tmp.write(file_bytes)
        tmp_path = tmp.name

    try:
        result = ingestion.ingest_course(
            session_id=session_id,
            file_path=tmp_path,
            filename=file.filename or "support_cours",
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"[Routes/RAG] Erreur ingestion : {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erreur lors de l'ingestion : {str(e)}",
        )
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

    # ── Persister pdf_filename dans la table sessions ──────────────────────
    try:
        from backend.config.database import SessionLocal
        from backend.sessions.crud import update_session_pdf
        db_local = SessionLocal()
        try:
            update_session_pdf(
                db=db_local,
                session_id=UUID(session_id),
                pdf_filename=file.filename or "support_cours",
                pdf_stored_path=tmp_path,
                pdf_chunks_count=result.get("chunks_indexed", result.get("chunks_count", 0)),
            )
        finally:
            db_local.close()
    except Exception as e:
        logger.warning(f"[Routes/RAG] Impossible de persister pdf_filename : {e}")

    return IngestionResponse(**result)


# ─── POST /rag/summary ────────────────────────────────────────────────────────

@router.post(
    "/summary",
    response_model=SummaryResponse,
    summary="Génère le résumé structuré du cours d'une séance",
)
def generate_summary(
    request: SummaryRequest,
    db: Session = Depends(get_db),
    current_teacher: User = Depends(get_current_teacher),
    generation: RAGGenerationService = Depends(get_generation),
):
    try:
        summary = generation.generate_summary(session_id=request.session_id)
        _save_rag_artifact(db, request.session_id, "summary", summary)
    except (ValueError, RuntimeError) as e:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(e))
    except Exception as e:
        logger.error(f"[Routes/RAG] Erreur génération résumé : {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erreur génération résumé : {str(e)}",
        )

    return SummaryResponse(session_id=request.session_id, summary=summary)


# ─── POST /rag/quiz ───────────────────────────────────────────────────────────

@router.post(
    "/quiz",
    response_model=QuizResponse,
    summary="Génère un quiz QCM basé sur le contenu du cours",
)
def generate_quiz(
    request: QuizRequest,
    db: Session = Depends(get_db),
    current_teacher: User = Depends(get_current_teacher),
    generation: RAGGenerationService = Depends(get_generation),
):
    try:
        questions_raw = generation.generate_quiz(
            session_id=request.session_id,
            num_questions=request.num_questions,
        )
        _save_rag_artifact(db, request.session_id, "quiz", json.dumps(questions_raw, ensure_ascii=False))
    except (ValueError, RuntimeError) as e:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(e))
    except Exception as e:
        logger.error(f"[Routes/RAG] Erreur génération quiz : {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erreur génération quiz : {str(e)}",
        )

    if questions_raw and "raw_response" in questions_raw[0]:
        return QuizResponse(
            session_id=request.session_id,
            questions=[],
            raw_response=questions_raw[0]["raw_response"],
        )

    return QuizResponse(session_id=request.session_id, questions=questions_raw)


# ─── POST /rag/recommendations ────────────────────────────────────────────────

@router.post(
    "/recommendations",
    response_model=RecommendationResponse,
    summary="Génère des recommandations pédagogiques contextualisées",
)
def generate_recommendations(
    request: RecommendationRequest,
    db: Session = Depends(get_db),
    current_teacher: User = Depends(get_current_teacher),
    generation: RAGGenerationService = Depends(get_generation),
):
    engagement_dict = request.engagement_data.model_dump()
    try:
        result = generation.generate_recommendations(
            session_id=request.session_id,
            engagement_data=engagement_dict,
        )
    except (ValueError, RuntimeError) as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(e),
        )
    except Exception as e:
        logger.error(f"[Routes/RAG] Erreur génération recommandations : {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erreur interne lors de la génération des recommandations : {str(e)}",
        )

    rec_text = result.get("recommendations") or ""
    sources  = result.get("sources_used") or []

    _save_rag_artifact(
        db, request.session_id, "recommendation", rec_text,
        source_chunks={"sources_used": sources}
    )

    return RecommendationResponse(
        session_id=request.session_id,
        recommendations=rec_text,
        engagement_data=engagement_dict,
        sources_used=sources,
    )

# ─── POST /rag/ask ─────────────────────────────────────────────────────────────

class AskRequest(BaseModel):
    question: str

@router.post("/ask", summary="Assistant pédagogique interactif (Question/Réponse)")
def ask_pedagogical_question(
    request: AskRequest,
    current_user: User = Depends(get_current_user),
    retrieval: RAGRetrievalService = Depends(get_retrieval),
    generation: RAGGenerationService = Depends(get_generation),
):
    """Interroge la base de connaissances pédagogiques et répond à l'utilisateur via le RAG."""
    kb_chunks = retrieval.query_knowledge_base(request.question, top_k=3)
    pedagogical_context = "\n\n".join(
        f"• {c['text']} (Source: {c['metadata'].get('source', '')})"
        for c in kb_chunks
    )
    prompt = (
        f"Tu es un assistant pédagogique intelligent. Réponds de façon claire, "
        f"bienveillante et structurée à la question suivante de l'utilisateur.\n\n"
        f"QUESTION : {request.question}\n\n"
        f"CONNAISSANCES PÉDAGOGIQUES DISPONIBLES :\n{pedagogical_context}\n\n"
        f"RÉPONSE :"
    )
    try:
        answer = generation._call_llm(prompt)
    except Exception as e:
        answer = "Je n'ai pas pu générer de réponse actuellement. Veuillez vérifier la connexion au modèle LLM."

    return {"answer": answer, "sources": [c['metadata'].get('source', '') for c in kb_chunks if c['metadata'].get('source')]}


# ─── GET /rag/session/{session_id}/saved ─────────────────────────────────────

@router.get(
    "/session/{session_id}/saved",
    summary="Récupère les artéfacts RAG sauvegardés (résumé, quiz, recommandations) pour une séance",
)
def get_saved_rag_artifacts(
    session_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Consulte PostgreSQL pour retourner les artéfacts déjà générés pour cette séance.
    Permet la persistance des données lors d'un rechargement de page.
    """
    try:
        sid = UUID(session_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="UUID session_id invalide.")

    records = db.query(RecommendationModel).filter(
        RecommendationModel.session_id == sid
    ).all()

    summary_text = None
    quiz_questions = None
    recommendations_text = None
    sources_used = []

    for r in records:
        if r.type == "summary":
            summary_text = r.content
        elif r.type == "quiz":
            try:
                quiz_questions = json.loads(r.content)
            except Exception:
                quiz_questions = None
        elif r.type == "recommendation":
            recommendations_text = r.content
            if r.source_chunks and isinstance(r.source_chunks, dict):
                sources_used = r.source_chunks.get("sources_used", [])

    return {
        "session_id": session_id,
        "summary": summary_text,
        "quiz": quiz_questions,
        "recommendations": recommendations_text,
        "sources_used": sources_used,
        "has_data": bool(summary_text or quiz_questions or recommendations_text)
    }


# ─── DELETE /rag/session/{session_id} ────────────────────────────────────────

@router.delete(
    "/session/{session_id}",
    summary="Nettoyage RGPD — Supprime les chunks d'une session de ChromaDB et PostgreSQL",
)
def delete_session_chunks(
    session_id: str,
    db: Session = Depends(get_db),
    current_teacher: User = Depends(get_current_teacher),
    ingestion: CourseIngestionService = Depends(get_ingestion),
):
    try:
        deleted_count = ingestion.delete_session(session_id=session_id)
        # Supprimer aussi en PostgreSQL
        try:
            sid = UUID(session_id)
            db.query(RecommendationModel).filter(RecommendationModel.session_id == sid).delete()
            db.commit()
        except Exception as e:
            db.rollback()
            logger.warning(f"[RAG/Delete] Erreur suppression PostgreSQL : {e}")

    except Exception as e:
        logger.error(f"[Routes/RAG] Erreur suppression session {session_id} : {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erreur suppression : {str(e)}",
        )

    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={
            "message":       f"Session {session_id} nettoyée avec succès.",
            "deleted_chunks": deleted_count,
            "session_id":    session_id,
        },
    )


# ─── GET /rag/status ──────────────────────────────────────────────────────────

@router.get(
    "/status",
    summary="Statut du module RAG (ChromaDB + LLM)",
)
def rag_status(
    current_user: User = Depends(get_current_user),
    retrieval:  RAGRetrievalService  = Depends(get_retrieval),
    generation: RAGGenerationService = Depends(get_generation),
):
    chroma_stats = retrieval.get_stats()
    llm_info     = generation.get_llm_info()

    return {
        "status": "healthy",
        "chroma": chroma_stats,
        "llm":    llm_info,
    }
