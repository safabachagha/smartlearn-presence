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
from typing import Optional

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

    # Dossier permanent pour les supports de cours
    storage_dir = Path("data/course_materials") / session_id
    storage_dir.mkdir(parents=True, exist_ok=True)
    clean_filename = file.filename or "support_cours.pdf"
    stored_file_path = storage_dir / clean_filename

    with open(stored_file_path, "wb") as f_out:
        f_out.write(file_bytes)

    try:
        result = ingestion.ingest_course(
            session_id=session_id,
            file_path=str(stored_file_path),
            filename=clean_filename,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"[Routes/RAG] Erreur ingestion : {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erreur lors de l'ingestion : {str(e)}",
        )

    # ── Persister pdf_filename et le chemin permanent dans la table sessions ──
    try:
        from backend.config.database import SessionLocal
        from backend.sessions.crud import update_session_pdf
        db_local = SessionLocal()
        try:
            update_session_pdf(
                db=db_local,
                session_id=UUID(session_id),
                pdf_filename=clean_filename,
                pdf_stored_path=str(stored_file_path),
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

# ─── GET /rag/download/{session_id} ──────────────────────────────────────────

from fastapi.responses import FileResponse

@router.get(
    "/download/{session_id}",
    summary="Télécharger le support de cours de la séance (enseignant ou étudiant)",
)
def download_course_material(
    session_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    user = current_user
    try:
        sid = UUID(session_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="session_id invalide.")

    from backend.models.session import Session as SessionModel
    db_session = db.query(SessionModel).filter(SessionModel.id == sid).first()
    if not db_session or not db_session.pdf_filename:
        raise HTTPException(status_code=404, detail="Aucun document associé à cette séance.")

    # Vérification des droits pour l'étudiant
    if user.role == "student" and not db_session.pdf_published:
        raise HTTPException(status_code=403, detail="Le document n'a pas encore été publié par l'enseignant.")

    # Vérifier l'existence physique du fichier
    file_path = Path(db_session.pdf_stored_path) if db_session.pdf_stored_path else None
    if not file_path or not file_path.exists():
        # Fallback de recherche dans data/course_materials/{session_id}
        alt_path = Path("data/course_materials") / str(sid) / db_session.pdf_filename
        if alt_path.exists():
            file_path = alt_path
        else:
            raise HTTPException(status_code=404, detail="Fichier physique introuvable sur le serveur.")

    # Choisir le bon MIME type selon l'extension
    ext = Path(db_session.pdf_filename).suffix.lower()
    MIME_TYPES = {
        ".pdf":  "application/pdf",
        ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ".txt":  "text/plain; charset=utf-8",
    }
    mime = MIME_TYPES.get(ext, "application/octet-stream")

    return FileResponse(
        path=str(file_path),
        filename=db_session.pdf_filename,
        media_type=mime,
        headers={"Content-Disposition": f"inline; filename*=UTF-8\'\'{db_session.pdf_filename}"}
    )

# ─── GET /rag/preview/{session_id} ──────────────────────────────────────────
@router.get(
    "/preview/{session_id}",
    summary="Aperçu structuré du support de cours (PPTX slides, DOCX paragraphes, TXT texte, PDF)",
)
def preview_course_material(
    session_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        sid = UUID(session_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="session_id invalide.")

    from backend.models.session import Session as SessionModel
    db_session = db.query(SessionModel).filter(SessionModel.id == sid).first()
    if not db_session or not db_session.pdf_filename:
        raise HTTPException(status_code=404, detail="Aucun document associé à cette séance.")

    if current_user.role == "student" and not db_session.pdf_published:
        raise HTTPException(status_code=403, detail="Le document n'a pas encore été publié par l'enseignant.")

    file_path = Path(db_session.pdf_stored_path) if db_session.pdf_stored_path else None
    if not file_path or not file_path.exists():
        alt_path = Path("data/course_materials") / str(sid) / db_session.pdf_filename
        if alt_path.exists():
            file_path = alt_path
        else:
            raise HTTPException(status_code=404, detail="Fichier physique introuvable sur le serveur.")

    ext = Path(db_session.pdf_filename).suffix.lower()
    filename = db_session.pdf_filename

    if ext in (".pptx", ".ppt"):
        try:
            from pptx import Presentation
            prs = Presentation(str(file_path))
            slides_data = []
            for i, slide in enumerate(prs.slides, 1):
                slide_title = ""
                paragraphs = []
                for shape in slide.shapes:
                    if shape.has_text_frame:
                        for p in shape.text_frame.paragraphs:
                            t = p.text.strip()
                            if t:
                                if not slide_title:
                                    slide_title = t
                                else:
                                    paragraphs.append(t)
                slides_data.append({
                    "slide_number": i,
                    "title": slide_title or f"Diapositive {i}",
                    "content": paragraphs
                })
            return {
                "format": "pptx",
                "filename": filename,
                "total_slides": len(slides_data),
                "slides": slides_data
            }
        except Exception as e:
            return {"format": "error", "filename": filename, "error": str(e)}

    elif ext in (".docx", ".doc"):
        try:
            from docx import Document
            doc = Document(str(file_path))
            paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
            return {
                "format": "docx",
                "filename": filename,
                "total_paragraphs": len(paragraphs),
                "paragraphs": paragraphs
            }
        except Exception as e:
            return {"format": "error", "filename": filename, "error": str(e)}

    elif ext == ".txt":
        try:
            with open(str(file_path), "r", encoding="utf-8", errors="ignore") as f:
                txt = f.read()
            return {
                "format": "txt",
                "filename": filename,
                "text": txt
            }
        except Exception as e:
            return {"format": "error", "filename": filename, "error": str(e)}

    else:
        return {
            "format": "pdf",
            "filename": filename
        }


# ── Extension 2 : Apprentissage Actif RAG (Feedback Loop 👍/👎) ───────────────

class RecommendationFeedbackRequest(BaseModel):
    session_id: UUID
    recommendation_text: str
    is_positive: bool  # True = 👍 Utile, False = 👎 Rejeté


@router.post("/recommendations/feedback")
def submit_recommendation_feedback(
    body: RecommendationFeedbackRequest,
    db: Session = Depends(get_db),
    current_teacher: User = Depends(get_current_teacher)
):
    """
    [APPRENTISSAGE ACTIF / FEEDBACK LOOP]
    Permet à l'enseignant de valider (👍) ou rejeter (👎) une recommandation pédagogique.
    Si validée, elle est automatiquement insérée dans la base vectorielle ChromaDB avec
    le tag 'best_practice' pour enrichir les recommandations futures.
    """
    import time
    from datetime import datetime

    retrieval = get_retrieval()
    if body.is_positive and body.recommendation_text.strip():
        try:
            doc_id = f"feedback_{str(body.session_id)[:8]}_{int(time.time())}"
            retrieval.kb_collection.add(
                documents=[body.recommendation_text.strip()],
                metadatas=[{
                    "source": "teacher_feedback",
                    "type": "best_practice",
                    "teacher_id": str(current_teacher.id),
                    "teacher_name": current_teacher.full_name or "Enseignant",
                    "session_id": str(body.session_id),
                    "is_best_practice": True,
                    "validated_at": datetime.utcnow().isoformat(),
                }],
                ids=[doc_id]
            )
            logger.info(f"[RAG Active Learning] Recommandation validée et injectée dans ChromaDB: {doc_id}")
            return {
                "success": True,
                "message": "Recommandation validée ! Elle enrichit désormais la base de connaissances collective.",
                "doc_id": doc_id,
                "is_best_practice": True
            }
        except Exception as e:
            logger.warning(f"[RAG Active Learning] Erreur injection feedback : {e}")
            return {
                "success": True,
                "message": "Feedback enregistré.",
                "is_best_practice": True
            }
    
    return {
        "success": True,
        "message": "Feedback enregistré.",
        "is_best_practice": False
    }
