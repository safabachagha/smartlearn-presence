"""
conftest.py — Configuration globale des tests pytest.

Ce fichier est chargé en PREMIER par pytest, avant tout module de test.
Il configure l'environnement COMPLET avant tout import de backend.

Stratégie :
1. Configurer les variables d'environnement (avant tout import)
2. Patcher backend.config.database pour utiliser SQLite en mémoire
3. Exposer engine + session factory aux tests via fixtures
"""

import os
import sys
import uuid

# ── ÉTAPE 1 : Variables d'environnement AVANT tout import ─────────────────────
# L'ordre est critique — ces variables doivent exister avant l'import de database.py
os.environ["DATABASE_URL"]        = "sqlite:///:memory:"
os.environ["SECRET_KEY"]          = "test-secret-key-uniquement-pour-les-tests-jamais-en-prod"
os.environ["ENCRYPTION_KEY"]      = "2Mjlu609HmF9YRirw2MXlkSujRUscEdDzcM5VO71JYY="
os.environ["GEMINI_API_KEY"]      = "test-key-not-used-in-tests"
os.environ["CHROMA_DB_DIR"]       = "./data/test_chroma"
os.environ["VISION_SERVICE_URL"]  = "http://localhost:8001"
os.environ["ALGORITHM"]           = "HS256"
os.environ["JWT_EXPIRE_MINUTES"]  = "60"
os.environ["CORS_ORIGINS"]        = "*"

# ── ÉTAPE 2 : Créer le engine SQLite en mémoire ───────────────────────────────
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

_TEST_DB_URL = "sqlite:///:memory:"

test_engine = create_engine(
    _TEST_DB_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

# Émuler les fonctions PostgreSQL spécifiques pour SQLite
@event.listens_for(test_engine, "connect")
def _register_pg_functions(dbapi_conn, _):
    dbapi_conn.create_function("gen_random_uuid", 0, lambda: str(uuid.uuid4()))
    dbapi_conn.create_function("now", 0, lambda: "2026-01-01 12:00:00.000000")

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=test_engine,
)

# ── ÉTAPE 3 : Patcher backend.config.database AVANT d'importer app ────────────
# C'est la clé : on remplace l'engine et get_db dans le module database
# avant que app.py ne l'importe et appelle create_all()
import backend.config.database as _db_module

_db_module.engine       = test_engine
_db_module.DATABASE_URL = _TEST_DB_URL
_db_module.SessionLocal = TestingSessionLocal

# Remplacer get_db par une version qui utilise SQLite
def _test_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

_db_module.get_db = _test_get_db

# ── ÉTAPE 4 : Importer Base et tous les modèles pour créer le schéma ──────────
from backend.config.database import Base  # noqa — doit venir après le patch

# Import de tous les modèles dans le bon ordre (FK dependencies)
import backend.models.class_
import backend.models.course
import backend.models.user
import backend.models.face_embedding
import backend.models.session
import backend.models.attendance
import backend.models.config
import backend.models.engagement
import backend.models.recommendations
import backend.models.quiz_submission
import backend.models.notification
import backend.models.claim

# ── ÉTAPE 5 : Importer app APRÈS le patch ─────────────────────────────────────
from backend.app import app  # noqa
from backend.config.database import get_db

# Override la dépendance FastAPI
app.dependency_overrides[get_db] = _test_get_db

# ── FIXTURES pytest ────────────────────────────────────────────────────────────

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="session")
def anyio_backend():
    return "asyncio"


@pytest.fixture(scope="function", autouse=True)
def reset_db():
    """
    Crée toutes les tables SQLite avant chaque test.
    Les supprime après (isolation complète).
    Utilise checkfirst=True pour éviter les erreurs si les tables existent déjà.
    """
    Base.metadata.create_all(bind=test_engine, checkfirst=True)
    yield
    # Vider les tables au lieu de les supprimer — évite les problèmes FK SQLite
    with test_engine.begin() as conn:
        conn.execute(__import__("sqlalchemy").text("PRAGMA foreign_keys = OFF"))
        for table in reversed(Base.metadata.sorted_tables):
            try:
                conn.execute(table.delete())
            except Exception:
                pass
        conn.execute(__import__("sqlalchemy").text("PRAGMA foreign_keys = ON"))


@pytest.fixture(scope="function")
def client(reset_db):
    """Client HTTP de test FastAPI — réutilisé pour toute la session."""
    return TestClient(app)
