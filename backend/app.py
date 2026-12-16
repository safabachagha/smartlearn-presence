import os
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse

# ── Rate Limiter — import optionnel (fallback no-op si slowapi absent) ─────────
try:
    from slowapi import Limiter, _rate_limit_exceeded_handler
    from slowapi.util import get_remote_address
    from slowapi.errors import RateLimitExceeded
    _SLOWAPI_AVAILABLE = True
except ImportError:  # pragma: no cover
    import logging as _log
    _log.getLogger(__name__).warning(
        "[RateLimit] slowapi non installé — rate limiting désactivé. "
        "Installez-le avec : pip install slowapi==0.1.9"
    )
    _SLOWAPI_AVAILABLE = False

    class _NoOpLimiter:
        """Fallback no-op quand slowapi est absent (tests unitaires, CI)."""
        def hit(self, *args, **kwargs): pass
        def __call__(self, *args, **kwargs):
            def decorator(func): return func
            return decorator

    def get_remote_address(request): return "127.0.0.1"
    RateLimitExceeded = Exception
    Limiter = _NoOpLimiter
# Import des routeurs disponibles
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
from backend.notifications.routes import router as notification_router
from backend.claims.routes import router as claim_router
from backend.configs.routes import router as configs_router

# ── Rate Limiter global (slowapi) ─────────────────────────────────────────────
# Utilise l'IP du client comme clé de rate limiting.
# Les limites par endpoint sont définies directement sur les routes sensibles.
limiter = Limiter(key_func=get_remote_address, default_limits=[])

app = FastAPI(
    title="SmartLearn-Presence RAG API",
    description="API de gestion de présence, d'analyse d'engagement et de recommandations pédagogiques",
    version="2.0.0"
)

# Attacher le limiter à l'état de l'app (requis par slowapi)
app.state.limiter = limiter

# Gestionnaire d'erreur 429 personnalisé (uniquement si slowapi est disponible)
if _SLOWAPI_AVAILABLE:
    @app.exception_handler(RateLimitExceeded)
    async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
        return JSONResponse(
            status_code=429,
            content={
                "detail": f"Trop de requêtes — limite atteinte ({exc.detail}). "
                          "Veuillez patienter avant de réessayer."
            },
        )

# ── CORS — origines autorisées depuis la variable d'environnement ──────────────
# En développement : CORS_ORIGINS=* ou laisser vide → autorise localhost:5173
# En production    : CORS_ORIGINS=https://smartlearn.esprit.tn
_raw_origins = os.getenv("CORS_ORIGINS", "")
if _raw_origins.strip() == "*":
    _allowed_origins = ["*"]
else:
    _allowed_origins = [
        o.strip() for o in _raw_origins.split(",") if o.strip()
    ] or [
        "http://localhost:5173",   # Vite dev server
        "http://localhost:3000",   # CRA / autre
        "http://localhost:8501",   # Streamlit
        "http://127.0.0.1:5173",
    ]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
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
import backend.models.notification
import backend.models.claim

# Création/vérification automatique des tables en base de données au démarrage
Base.metadata.create_all(bind=engine)

# ── Auto-création d'un compte Administrateur par défaut si aucun n'existe ──────
try:
    from backend.models.user import User
    from backend.config.security import hash_password
    db = SessionLocal()
    admin_user = db.query(User).filter(User.role == "admin").first()
    if not admin_user:
        admin_email = os.getenv("DEFAULT_ADMIN_EMAIL", "admin@esprit.tn")
        admin_password = os.getenv("DEFAULT_ADMIN_PASSWORD", "admin123")
        db_admin = User(
            email=admin_email,
            full_name="Administration ESPRIT",
            hashed_password=hash_password(admin_password),
            role="admin",
            is_active=True,
            consent_given=True
        )
        db.add(db_admin)
        db.commit()
        import logging
        logging.getLogger(__name__).info(f"[DB] Compte administrateur créé par défaut ({admin_email})")
    db.close()
except Exception as e:
    import logging
    logging.getLogger(__name__).warning(f"[DB] Création compte admin par défaut : {e}")

# ── Servir les fichiers statiques (photos, avatars) ────────────────────────────
import os
os.makedirs("data/faces", exist_ok=True)
os.makedirs("data/avatars", exist_ok=True)
os.makedirs("data/course_materials", exist_ok=True)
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
app.include_router(notification_router, prefix="/api/v1")
app.include_router(claim_router, prefix="/api/v1")
app.include_router(configs_router, prefix="/api/v1")


@app.get("/")
def read_root():
    """Route de test de santé (health check) pour l'API."""
    return {
        "status": "healthy",
        "service": "SmartLearn-Presence RAG API",
        "version": "2.0.0"
    }
