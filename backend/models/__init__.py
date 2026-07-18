# Centralisation de tous les modèles SQLAlchemy pour faciliter les imports et les migrations
from backend.config.database import Base
from backend.models.user import User
from backend.models.face_embedding import FaceEmbedding
from backend.models.session import Session
from backend.models.attendance import Attendance
from backend.models.config import Config

__all__ = ["Base", "User", "FaceEmbedding", "Session", "Attendance", "Config"]
