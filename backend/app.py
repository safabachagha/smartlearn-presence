from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from backend.auth.routes import router as auth_router
from backend.sessions.routes import router as sessions_router
from backend.vision.routes import router as vision_router
from backend.attendance.routes import router as attendance_router
from backend.engagement.routes import router as engagement_router
from backend.rag.routes import router as rag_router

app = FastAPI(
    title="SmartLearn-Presence RAG API",
    description="API de gestion de présence, d'analyse d'engagement et de recommandations pédagogiques",
    version="1.0.0"
)

# Configuration du middleware CORS (Cross-Origin Resource Sharing)
# Permet au frontend (ex: Streamlit ou React) d'appeler l'API en toute sécurité
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # À restreindre en production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from backend.config.database import Base, engine
import backend.models.user
import backend.models.session
import backend.models.engagement
import backend.models.attendance

# Création/vérification automatique des tables en base de données au démarrage
Base.metadata.create_all(bind=engine)

# Migration automatique pour la colonne type dans recommendations (Module RAG)
try:
    from sqlalchemy import text
    with engine.connect() as conn:
        conn.execute(text("ALTER TABLE recommendations ADD COLUMN IF NOT EXISTS type VARCHAR(50) DEFAULT 'recommendation';"))
        conn.commit()
except Exception as e:
    import logging
    logging.getLogger(__name__).warning(f"[DB] Migration recommendations.type: {e}")

# Serve static files (faces, avatars, etc.)
import os
os.makedirs("data/faces", exist_ok=True)
os.makedirs("data/avatars", exist_ok=True)
app.mount("/data", StaticFiles(directory="data"), name="data")

# Enregistrement des routeurs de l'API avec le préfixe standardisé
app.include_router(auth_router, prefix="/api/v1")
app.include_router(sessions_router, prefix="/api/v1")
app.include_router(vision_router, prefix="/api/v1")
app.include_router(attendance_router, prefix="/api/v1")
app.include_router(engagement_router, prefix="/api/v1")
app.include_router(rag_router, prefix="/api/v1", tags=["RAG"])


@app.get("/")
def read_root():
    """
    Route de test de santé (health check) pour l'API.
    """
    return {
        "status": "healthy",
        "service": "SmartLearn-Presence RAG API",
        "version": "1.0.0"
    }
