"""
Routes FastAPI — Quiz Submissions
POST /quiz/submit        — Étudiant soumet ses réponses
GET  /quiz/{session_id}/submissions — Enseignant consulte les soumissions
GET  /quiz/{session_id}/my-submission — Étudiant consulte sa soumission
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session as DBSession
from sqlalchemy import func
from uuid import UUID
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel

from backend.config.database import get_db
from backend.auth.dependencies import get_current_student, get_current_teacher, get_current_user
from backend.models.user import User
from backend.models.session import Session as SessionModel
from backend.models.quiz_submission import QuizSubmission
from backend.models.recommendations import Recommendation

import json

router = APIRouter(prefix="/quiz", tags=["Quiz Submissions"])


# ── Schémas ────────────────────────────────────────────────────────────────────

class QuizSubmitRequest(BaseModel):
    session_id: UUID
    answers: dict  # {question_index: selected_option_index}


from pydantic import BaseModel, ConfigDict

class QuizSubmissionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    session_id: UUID
    student_id: UUID
    student_name: str
    student_email: str
    score: int
    total: int
    score_pct: float
    submitted_at: datetime


class QuizSubmitResponse(BaseModel):
    success: bool
    score: int
    total: int
    score_pct: float
    submitted_at: datetime
    rank: Optional[int] = None
    message: str


# ── Calcul du score ────────────────────────────────────────────────────────────

def _calculate_score(answers: dict, questions: list) -> tuple[int, int]:
    """Retourne (nb_correctes, total)."""
    total = len(questions)
    correct = 0
    for i, q in enumerate(questions):
        user_ans = answers.get(str(i))
        if user_ans is not None and int(user_ans) == q.get("correct_index"):
            correct += 1
    return correct, total


# ── POST /quiz/submit ──────────────────────────────────────────────────────────

@router.post("/submit", response_model=QuizSubmitResponse, status_code=status.HTTP_201_CREATED)
def submit_quiz(
    body: QuizSubmitRequest,
    db: DBSession = Depends(get_db),
    current_student: User = Depends(get_current_student)
):
    """[ÉTUDIANT] Soumet les réponses au quiz d'une séance."""
    # Vérifier la séance
    db_session = db.query(SessionModel).filter(SessionModel.id == body.session_id).first()
    if not db_session:
        raise HTTPException(status_code=404, detail="Séance introuvable.")

    # Vérifier que le quiz est publié
    if not db_session.quiz_published:
        raise HTTPException(status_code=403, detail="Le quiz n'est pas encore disponible.")

    # Récupérer les questions du quiz
    quiz_rec = db.query(Recommendation).filter(
        Recommendation.session_id == body.session_id,
        Recommendation.type == "quiz"
    ).order_by(Recommendation.generated_at.desc()).first()

    if not quiz_rec:
        raise HTTPException(status_code=404, detail="Aucun quiz disponible pour cette séance.")

    try:
        quiz_data = json.loads(quiz_rec.content) if isinstance(quiz_rec.content, str) else quiz_rec.content
        questions = quiz_data if isinstance(quiz_data, list) else quiz_data.get("questions", [])
    except Exception:
        raise HTTPException(status_code=500, detail="Erreur de lecture du quiz.")

    # Calculer le score
    score, total = _calculate_score(body.answers, questions)
    score_pct = round((score / total * 100), 1) if total > 0 else 0.0

    # Vérifier si déjà soumis (upsert)
    existing = db.query(QuizSubmission).filter(
        QuizSubmission.session_id == body.session_id,
        QuizSubmission.student_id == current_student.id
    ).first()

    if existing:
        # Mise à jour (l'étudiant peut soumettre à nouveau)
        existing.answers = body.answers
        existing.score = score
        existing.total = total
        existing.score_pct = score_pct
        existing.submitted_at = datetime.utcnow()
        db.commit()
        submission = existing
    else:
        submission = QuizSubmission(
            session_id=body.session_id,
            student_id=current_student.id,
            answers=body.answers,
            score=score,
            total=total,
            score_pct=score_pct,
        )
        db.add(submission)
        db.commit()
        db.refresh(submission)

    # Calculer le classement
    better_count = db.query(func.count(QuizSubmission.id)).filter(
        QuizSubmission.session_id == body.session_id,
        QuizSubmission.score_pct > score_pct
    ).scalar()
    rank = (better_count or 0) + 1

    return QuizSubmitResponse(
        success=True,
        score=score,
        total=total,
        score_pct=score_pct,
        submitted_at=submission.submitted_at,
        rank=rank,
        message=f"Quiz soumis ! {score}/{total} ({score_pct}%) — Rang #{rank}"
    )


# ── GET /quiz/{session_id}/submissions ─────────────────────────────────────────

@router.get("/{session_id}/submissions", response_model=List[QuizSubmissionResponse])
def get_quiz_submissions(
    session_id: UUID,
    db: DBSession = Depends(get_db),
    current_teacher: User = Depends(get_current_teacher)
):
    """[ENSEIGNANT] Récupère toutes les soumissions du quiz d'une séance."""
    submissions = db.query(QuizSubmission).filter(
        QuizSubmission.session_id == session_id
    ).order_by(QuizSubmission.score_pct.desc(), QuizSubmission.submitted_at.asc()).all()

    result = []
    for s in submissions:
        result.append(QuizSubmissionResponse(
            id=s.id,
            session_id=s.session_id,
            student_id=s.student_id,
            student_name=s.student.full_name if s.student else "Étudiant",
            student_email=s.student.email if s.student else "",
            score=s.score,
            total=s.total,
            score_pct=s.score_pct,
            submitted_at=s.submitted_at,
        ))
    return result


# ── GET /quiz/{session_id}/my-submission ───────────────────────────────────────

@router.get("/{session_id}/my-submission")
def get_my_submission(
    session_id: UUID,
    db: DBSession = Depends(get_db),
    current_student: User = Depends(get_current_student)
):
    """[ÉTUDIANT] Vérifie si l'étudiant a déjà soumis ce quiz."""
    submission = db.query(QuizSubmission).filter(
        QuizSubmission.session_id == session_id,
        QuizSubmission.student_id == current_student.id
    ).first()

    if not submission:
        return {"submitted": False}

    # Calculer son rang
    better_count = db.query(func.count(QuizSubmission.id)).filter(
        QuizSubmission.session_id == session_id,
        QuizSubmission.score_pct > submission.score_pct
    ).scalar()
    rank = (better_count or 0) + 1

    total_students = db.query(func.count(QuizSubmission.id)).filter(
        QuizSubmission.session_id == session_id
    ).scalar()

    return {
        "submitted": True,
        "score": submission.score,
        "total": submission.total,
        "score_pct": submission.score_pct,
        "submitted_at": submission.submitted_at.isoformat(),
        "rank": rank,
        "total_students": total_students,
    }
