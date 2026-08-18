import os
import sys
from datetime import datetime, timedelta
from typing import Optional
from jose import jwt
import bcrypt
from dotenv import load_dotenv

load_dotenv()

# ── Clé secrète JWT ───────────────────────────────────────────────────────────
SECRET_KEY = os.getenv("SECRET_KEY", "")
if not SECRET_KEY:
    import secrets as _secrets
    SECRET_KEY = _secrets.token_hex(32)
    import logging as _log
    _log.getLogger(__name__).warning(
        "[SÉCURITÉ] SECRET_KEY non définie dans .env — clé éphémère générée. "
        "Tous les tokens JWT seront invalidés au prochain redémarrage. "
        "Définissez SECRET_KEY dans votre fichier .env pour la production."
    )

ALGORITHM          = os.getenv("ALGORITHM", "HS256")
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60")))

# Durée du refresh token — 7 jours par défaut, configurable
REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))


def hash_password(password: str) -> str:
    """Hache un mot de passe avec bcrypt."""
    pwd_bytes = password.encode("utf-8")
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(pwd_bytes, salt)
    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Vérifie un mot de passe en clair contre son hash bcrypt."""
    return bcrypt.checkpw(
        plain_password.encode("utf-8"),
        hashed_password.encode("utf-8"),
    )


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    Génère un access token JWT (courte durée — 60 min par défaut).
    Payload : sub (email), role, type='access', exp.
    """
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=JWT_EXPIRE_MINUTES))
    to_encode.update({"exp": expire, "type": "access"})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def create_refresh_token(data: dict) -> str:
    """
    Génère un refresh token JWT (longue durée — 7 jours par défaut).
    Payload : sub (email), type='refresh', exp.

    Le refresh token ne contient PAS le rôle — il sert uniquement
    à obtenir un nouvel access token via POST /auth/refresh.
    """
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire, "type": "refresh"})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def decode_token(token: str) -> dict:
    """
    Décode et valide un token JWT (access ou refresh).

    Returns:
        Payload dict du token.

    Raises:
        jose.JWTError : Token invalide, expiré ou signature incorrecte.
    """
    return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
