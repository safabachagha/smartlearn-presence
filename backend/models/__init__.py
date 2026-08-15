# Centralisation de tous les modèles SQLAlchemy — conforme au schéma officiel
from backend.config.database import Base
from backend.models.class_ import Class_
from backend.models.course import Course
from backend.models.user import User
from backend.models.face_embedding import FaceEmbedding
from backend.models.session import Session
from backend.models.attendance import Attendance
from backend.models.config import Config
from backend.models.engagement import EngagementRecord, EngagementAlert
from backend.models.recommendations import Recommendation
from backend.models.quiz_submission import QuizSubmission

__all__ = [
    "Base",
    "Class_",
    "Course",
    "User",
    "FaceEmbedding",
    "Session",
    "Attendance",
    "Config",
    "EngagementRecord",
    "EngagementAlert",
    "Recommendation",
    "QuizSubmission",
]
