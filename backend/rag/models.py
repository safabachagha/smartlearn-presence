"""
Modèles Pydantic — Module RAG SmartLearn-Presence.

Définit les schémas de validation pour les inputs/outputs de toutes
les routes du module RAG (ingestion, résumé, quiz, recommandations).
"""

from pydantic import BaseModel, Field
from typing import List, Optional


# ─── Ingestion ────────────────────────────────────────────────────────────────

class IngestionResponse(BaseModel):
    """Réponse retournée après l'ingestion d'un support de cours."""
    session_id: str = Field(..., description="Identifiant unique de la séance")
    chunks_count: int = Field(..., description="Nombre de chunks vectorisés et stockés")
    filename: str = Field(..., description="Nom du fichier ingéré")


# ─── Résumé ───────────────────────────────────────────────────────────────────

class SummaryResponse(BaseModel):
    """Résumé structuré du contenu d'un support de cours généré par le LLM."""
    session_id: str = Field(..., description="Identifiant de la séance")
    summary: str = Field(..., description="Résumé en bullet points des points essentiels")


# ─── Quiz QCM ─────────────────────────────────────────────────────────────────

class QuizQuestion(BaseModel):
    """Une question QCM avec 4 options et la bonne réponse."""
    question: str = Field(..., description="Texte de la question")
    options: List[str] = Field(..., description="Liste de 4 options de réponse (A, B, C, D)")
    correct_index: int = Field(..., ge=0, le=3, description="Index (0-3) de la bonne réponse")
    explanation: str = Field(..., description="Explication de la bonne réponse")


class QuizResponse(BaseModel):
    """Quiz QCM complet généré à partir du contenu du cours."""
    session_id: str = Field(..., description="Identifiant de la séance")
    questions: List[QuizQuestion] = Field(default_factory=list)
    raw_response: Optional[str] = Field(
        None,
        description="Réponse brute du LLM en cas d'échec de parsing JSON"
    )


# ─── Recommandations ─────────────────────────────────────────────────────────

class EngagementData(BaseModel):
    """Données d'engagement de la séance passées en contexte au LLM."""
    presence: float = Field(..., ge=0.0, le=100.0, description="Taux de présence visuelle moyen (%)")
    score: float = Field(..., ge=0.0, le=100.0, description="Score d'engagement moyen (0-100)")
    drop_periods: List[str] = Field(
        default_factory=list,
        description="Périodes de baisse d'attention (ex: ['10:15-10:20', '11:05-11:12'])"
    )


class RecommendationResponse(BaseModel):
    """Recommandations pédagogiques générées par le RAG hybride."""
    session_id: str = Field(..., description="Identifiant de la séance")
    recommendations: str = Field(
        ...,
        description="Texte des recommandations (3-4 points actionnables)"
    )
    engagement_data: dict = Field(..., description="Données d'engagement utilisées en contexte")
    sources_used: Optional[List[str]] = Field(
        default_factory=list,
        description="Références bibliographiques des entrées de la base de connaissances utilisées"
    )


# ─── Requête de quiz (body) ───────────────────────────────────────────────────

class QuizRequest(BaseModel):
    """Corps de la requête POST /rag/quiz."""
    session_id: str
    num_questions: int = Field(default=10, ge=1, le=20)


# ─── Requête de résumé (body) ────────────────────────────────────────────────

class SummaryRequest(BaseModel):
    """Corps de la requête POST /rag/summary."""
    session_id: str


# ─── Requête de recommandations (body) ───────────────────────────────────────

class RecommendationRequest(BaseModel):
    """Corps de la requête POST /rag/recommendations."""
    session_id: str
    engagement_data: EngagementData
