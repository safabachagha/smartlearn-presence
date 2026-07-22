from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from backend.auth.routes import router as auth_router
from backend.sessions.routes import router as sessions_router
from backend.vision.routes import router as vision_router
from backend.attendance.routes import router as attendance_router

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

# Serve static files (avatars, etc.)
import os
os.makedirs("uploads/avatars", exist_ok=True)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

# Enregistrement des routeurs de l'API avec le préfixe standardisé
app.include_router(auth_router, prefix="/api/v1")
app.include_router(sessions_router, prefix="/api/v1")
app.include_router(vision_router, prefix="/api/v1")
app.include_router(attendance_router, prefix="/api/v1")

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
