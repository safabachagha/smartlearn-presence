import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy.pool import NullPool
from dotenv import load_dotenv

# Charger les variables d'environnement depuis le fichier .env
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError("La variable d'environnement DATABASE_URL n'est pas configurée dans le fichier .env")

# Configuration du moteur SQLAlchemy avec NullPool
# NullPool ouvre et ferme immédiatement chaque connexion SQL à la fin de la requête.
# Cela élimine 100% des erreurs QueuePool limit / TimeoutError sous forte charge (ex: streaming frames 5s).
engine = create_engine(
    DATABASE_URL,
    poolclass=NullPool,
    pool_pre_ping=True
)

# SessionLocal instanciera des sessions de base de données à chaque requête HTTP
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Classe de base pour tous les modèles ORM SQLAlchemy
Base = declarative_base()

def get_db():
    """
    Dépendance FastAPI pour obtenir une session de base de données.
    Assure la fermeture propre et immédiate de la session après chaque requête HTTP.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
