from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from backend.auth.routes import router as auth_router
from backend.sessions.routes import router as sessions_router
from backend.vision.routes import router as vision_router
from backend.attendance.routes import router as attendance_router
from backend.engagement.routes import router as engagement_router
from backend.rag.routes import router as rag_router
from backend.classes.routes import router as classes_router
from backend.courses.routes import router as courses_router
from backend.student.routes import router as student_router
from backend.admin.routes import router as admin_router
from backend.quiz.routes import router as quiz_router

app = FastAPI(
    title="SmartLearn-Presence RAG API",
    description="API de gestion de présence, d'analyse d'engagement et de recommandations pédagogiques",
    version="2.0.0"
)

# Configuration du middleware CORS (Cross-Origin Resource Sharing)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # À restreindre en production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Import des modèles (ordre important : Class_ et Course avant User et Session) ──
from backend.config.database import Base, engine, SessionLocal
import backend.models.class_
import backend.models.course
import backend.models.user
import backend.models.session
import backend.models.engagement
import backend.models.attendance
import backend.models.face_embedding
import backend.models.recommendations
import backend.models.config
import backend.models.quiz_submission

# Création/vérification automatique des tables en base de données au démarrage
Base.metadata.create_all(bind=engine)

# ── Auto-création d'un compte Administrateur par défaut si aucun n'existe ──────
try:
    from backend.models.user import User
    from backend.config.security import hash_password
    db = SessionLocal()
    admin_user = db.query(User).filter(User.role == "admin").first()
    if not admin_user:
        db_admin = User(
            email="admin@esprit.tn",
            full_name="Administration ESPRIT",
            hashed_password=hash_password("admin123"),
            role="admin",
            is_active=True,
            consent_given=True
        )
        db.add(db_admin)
        db.commit()
        import logging
        logging.getLogger(__name__).info("[DB] Compte administrateur créé par défaut (admin@esprit.tn / admin123)")
    db.close()
except Exception as e:
    import logging
    logging.getLogger(__name__).warning(f"[DB] Création compte admin par défaut : {e}")

# ── Servir les fichiers statiques (photos, avatars) ────────────────────────────
import os
os.makedirs("data/faces", exist_ok=True)
os.makedirs("data/avatars", exist_ok=True)
app.mount("/data", StaticFiles(directory="data"), name="data")

# ── Enregistrement des routeurs de l'API ──────────────────────────────────────
app.include_router(auth_router, prefix="/api/v1")
app.include_router(sessions_router, prefix="/api/v1")
app.include_router(vision_router, prefix="/api/v1")
app.include_router(attendance_router, prefix="/api/v1")
app.include_router(engagement_router, prefix="/api/v1")
app.include_router(rag_router, prefix="/api/v1", tags=["RAG"])
app.include_router(classes_router, prefix="/api/v1")
app.include_router(courses_router, prefix="/api/v1")
app.include_router(student_router, prefix="/api/v1")
app.include_router(admin_router, prefix="/api/v1")
app.include_router(quiz_router, prefix="/api/v1")


@app.get("/")
def read_root():
    """Route de test de santé (health check) pour l'API."""
    return {
        "status": "healthy",
        "service": "SmartLearn-Presence RAG API",
        "version": "2.0.0"
    }
