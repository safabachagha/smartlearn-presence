import pytest
import uuid
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from backend.config.database import Base, get_db
from backend.app import app

# Utiliser une base de données SQLite temporaire pour les tests unitaires
# Cela permet d'isoler les tests et d'éviter de polluer la base de données de production PostgreSQL
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_temp.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, 
    connect_args={"check_same_thread": False} # Requis pour SQLite avec FastAPI
)

# Émulation de la fonction PostgreSQL 'gen_random_uuid()' pour SQLite
@event.listens_for(engine, "connect")
def register_sqlite_functions(dbapi_connection, connection_record):
    dbapi_connection.create_function("gen_random_uuid", 0, lambda: str(uuid.uuid4()))
    dbapi_connection.create_function("now", 0, lambda: "2026-07-14 12:00:00")

TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Surcharge de la dépendance FastAPI pour utiliser la base de test
def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)

@pytest.fixture(autouse=True)
def setup_db():
    """
    Crée toutes les tables avant chaque test et les supprime après.
    Garantit des tests parfaitement isolés et reproductibles.
    """
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


def test_register_user_success():
    """
    Test de la création de compte étudiant avec succès.
    """
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "etudiant.test@smartlearn.tn",
            "password": "PasswordSecure123!",
            "full_name": "Etudiant Test",
            "role": "student"
        }
    )
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "etudiant.test@smartlearn.tn"
    assert data["role"] == "student"
    assert "id" in data
    assert data["is_active"] is True


def test_register_user_duplicate_email():
    """
    Test de rejet de création de compte si l'email existe déjà.
    """
    user_payload = {
        "email": "duplicate@smartlearn.tn",
        "password": "PasswordSecure123!",
        "full_name": "User Unique",
        "role": "student"
    }
    
    # 1. Premier enregistrement
    res1 = client.post("/api/v1/auth/register", json=user_payload)
    assert res1.status_code == 201
    
    # 2. Deuxième enregistrement avec le même email
    res2 = client.post("/api/v1/auth/register", json=user_payload)
    assert res2.status_code == 400
    assert res2.json()["detail"] == "Cette adresse email est déjà enregistrée"


def test_login_success():
    """
    Test de connexion réussie (obtention d'un jeton JWT valide).
    """
    # 1. Créer l'utilisateur
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "connexion.ok@smartlearn.tn",
            "password": "PasswordSecure123!",
            "full_name": "User Connexion",
            "role": "teacher"
        }
    )
    
    # 2. Se connecter
    response = client.post(
        "/api/v1/auth/login",
        data={
            "username": "connexion.ok@smartlearn.tn",
            "password": "PasswordSecure123!"
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_login_wrong_credentials():
    """
    Test de rejet de connexion avec un mauvais mot de passe.
    """
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "wrong.pass@smartlearn.tn",
            "password": "PasswordSecure123!",
            "full_name": "User Wrong",
            "role": "student"
        }
    )
    
    response = client.post(
        "/api/v1/auth/login",
        data={
            "username": "wrong.pass@smartlearn.tn",
            "password": "WrongPassword!"
        }
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Adresse email ou mot de passe incorrect"


def test_get_profile_me():
    """
    Test d'accès au profil /me avec authentification JWT.
    """
    email = "profil.jwt@smartlearn.tn"
    password = "PasswordSecure123!"
    
    # 1. Inscription
    client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": password,
            "full_name": "User Profil",
            "role": "student"
        }
    )
    
    # 2. Récupérer le token
    login_res = client.post(
        "/api/v1/auth/login",
        data={"username": email, "password": password}
    )
    token = login_res.json()["access_token"]
    
    # 3. Accès au profil
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == email
    assert data["full_name"] == "User Profil"


def test_change_password_success():
    """
    Test de modification de mot de passe réussie par un utilisateur connecté.
    """
    email = "changepwd.ok@smartlearn.tn"
    old_pwd = "OldPassword123!"
    new_pwd = "NewPassword456!"

    client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": old_pwd, "full_name": "Change Pwd", "role": "student"}
    )

    login_res = client.post("/api/v1/auth/login", data={"username": email, "password": old_pwd})
    token = login_res.json()["access_token"]

    change_res = client.post(
        "/api/v1/auth/change-password",
        json={"old_password": old_pwd, "new_password": new_pwd},
        headers={"Authorization": f"Bearer {token}"}
    )
    assert change_res.status_code == 200
    assert change_res.json()["message"] == "Mot de passe modifié avec succès."

    # Se connecter avec le nouveau mot de passe
    new_login_res = client.post("/api/v1/auth/login", data={"username": email, "password": new_pwd})
    assert new_login_res.status_code == 200


def test_change_password_wrong_old():
    """
    Test d'échec de modification si l'ancien mot de passe est incorrect.
    """
    email = "changepwd.fail@smartlearn.tn"
    pwd = "OldPassword123!"

    client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": pwd, "full_name": "Change Pwd Fail", "role": "student"}
    )

    login_res = client.post("/api/v1/auth/login", data={"username": email, "password": pwd})
    token = login_res.json()["access_token"]

    change_res = client.post(
        "/api/v1/auth/change-password",
        json={"old_password": "WrongOldPassword", "new_password": "NewPassword456!"},
        headers={"Authorization": f"Bearer {token}"}
    )
    assert change_res.status_code == 400
    assert change_res.json()["detail"] == "L'ancien mot de passe est incorrect."

