import os
from datetime import datetime, timedelta
from typing import Optional, Union
from jose import jwt
import bcrypt
from dotenv import load_dotenv

# Charger les variables d'environnement
load_dotenv()

# Récupération des paramètres de sécurité avec valeurs par défaut de secours
SECRET_KEY = os.getenv("SECRET_KEY", "cle_secrete_super_securisee_par_defaut_123456")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30")))

def hash_password(password: str) -> str:
    """
    Hache un mot de passe en utilisant directement l'algorithme bcrypt (sans passlib).
    """
    # bcrypt requiert des octets (bytes)
    pwd_bytes = password.encode('utf-8')
    # Génération d'un sel et hachage
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(pwd_bytes, salt)
    # Retourne sous forme de chaîne de caractères
    return hashed.decode('utf-8')

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Vérifie si un mot de passe en clair correspond à sa version hachée.
    """
    pwd_bytes = plain_password.encode('utf-8')
    hashed_bytes = hashed_password.encode('utf-8')
    return bcrypt.checkpw(pwd_bytes, hashed_bytes)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    Génère un jeton JWT d'accès sécurisé contenant les données fournies.
    
    Args:
        data: Les données à inclure dans le payload du token (ex: sub, role).
        expires_delta: La durée de validité du token. Si non fournie, utilise la valeur par défaut.
        
    Returns:
        Le jeton JWT sous forme de chaîne de caractères.
    """
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=JWT_EXPIRE_MINUTES)
    
    # Ajout du champ d'expiration standard (exp) dans le payload du JWT
    to_encode.update({"exp": expire})
    
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt
