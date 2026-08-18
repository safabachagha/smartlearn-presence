"""
Tests unitaires — Module Auth.
Utilise les fixtures définies dans tests/conftest.py.
"""

import pytest


# ─── Tests d'inscription ──────────────────────────────────────────────────────

def test_register_user_success(client):
    """Inscription d'un étudiant avec succès."""
    resp = client.post("/api/v1/auth/register", json={
        "email": "etudiant@smartlearn.tn",
        "password": "PasswordSecure123!",
        "full_name": "Etudiant Test",
        "role": "student",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["email"] == "etudiant@smartlearn.tn"
    assert data["role"] == "student"
    assert "id" in data
    assert data["is_active"] is True


def test_register_duplicate_email(client):
    """Rejet si l'email est déjà enregistré."""
    payload = {
        "email": "dup@smartlearn.tn",
        "password": "PasswordSecure123!",
        "full_name": "User Dup",
        "role": "student",
    }
    r1 = client.post("/api/v1/auth/register", json=payload)
    assert r1.status_code == 201
    r2 = client.post("/api/v1/auth/register", json=payload)
    assert r2.status_code == 400
    assert "déjà enregistrée" in r2.json()["detail"]


def test_register_invalid_role(client):
    """Rejet si le rôle n'est pas teacher/student."""
    resp = client.post("/api/v1/auth/register", json={
        "email": "badrole@smartlearn.tn",
        "password": "PasswordSecure123!",
        "full_name": "Bad Role",
        "role": "hacker",
    })
    assert resp.status_code == 400


def test_register_password_too_short(client):
    """Rejet si le mot de passe est trop court (< 8 caractères)."""
    resp = client.post("/api/v1/auth/register", json={
        "email": "short@smartlearn.tn",
        "password": "abc123",
        "full_name": "Short Pass",
        "role": "student",
    })
    assert resp.status_code == 422


# ─── Tests de connexion ───────────────────────────────────────────────────────

def test_login_success(client):
    """Connexion réussie — retourne access_token ET refresh_token."""
    client.post("/api/v1/auth/register", json={
        "email": "login@smartlearn.tn",
        "password": "PasswordSecure123!",
        "full_name": "Login User",
        "role": "teacher",
    })
    resp = client.post("/api/v1/auth/login",
                       data={"username": "login@smartlearn.tn", "password": "PasswordSecure123!"})
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token"  in data, "access_token manquant"
    assert "refresh_token" in data, "refresh_token manquant"
    assert data["token_type"] == "bearer"


def test_login_wrong_password(client):
    """Rejet si le mot de passe est incorrect."""
    client.post("/api/v1/auth/register", json={
        "email": "wrongpwd@smartlearn.tn",
        "password": "PasswordSecure123!",
        "full_name": "Wrong Pwd",
        "role": "student",
    })
    resp = client.post("/api/v1/auth/login",
                       data={"username": "wrongpwd@smartlearn.tn", "password": "BAD!"})
    assert resp.status_code == 401
    assert resp.json()["detail"] == "Adresse email ou mot de passe incorrect"


def test_login_unknown_email(client):
    """Rejet si l'email n'existe pas."""
    resp = client.post("/api/v1/auth/login",
                       data={"username": "nobody@smartlearn.tn", "password": "test"})
    assert resp.status_code == 401


# ─── Tests du refresh token ───────────────────────────────────────────────────

def test_refresh_token_valid(client):
    """Le refresh token permet d'obtenir un nouvel access token (rotation)."""
    client.post("/api/v1/auth/register", json={
        "email": "refresh@smartlearn.tn",
        "password": "PasswordSecure123!",
        "full_name": "Refresh User",
        "role": "student",
    })
    login = client.post("/api/v1/auth/login",
                        data={"username": "refresh@smartlearn.tn", "password": "PasswordSecure123!"})
    old_refresh = login.json()["refresh_token"]

    resp = client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh})
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token"  in data
    assert "refresh_token" in data  # Rotation : nouveau refresh token


def test_refresh_token_invalid(client):
    """Un refresh token invalide retourne 401."""
    resp = client.post("/api/v1/auth/refresh",
                       json={"refresh_token": "token.invalide.bidon"})
    assert resp.status_code == 401


def test_refresh_token_access_token_rejected(client):
    """Un access token ne peut pas être utilisé comme refresh token."""
    client.post("/api/v1/auth/register", json={
        "email": "wrongtype@smartlearn.tn",
        "password": "PasswordSecure123!",
        "full_name": "Wrong Type",
        "role": "student",
    })
    login = client.post("/api/v1/auth/login",
                        data={"username": "wrongtype@smartlearn.tn", "password": "PasswordSecure123!"})
    access_token = login.json()["access_token"]

    # Utiliser l'access token comme refresh token — doit être rejeté
    resp = client.post("/api/v1/auth/refresh", json={"refresh_token": access_token})
    assert resp.status_code == 401


# ─── Tests du profil /me ──────────────────────────────────────────────────────

def test_get_me_success(client):
    """GET /me retourne le profil avec un token valide."""
    email = "me@smartlearn.tn"
    client.post("/api/v1/auth/register", json={
        "email": email, "password": "PasswordSecure123!",
        "full_name": "Me User", "role": "student",
    })
    login = client.post("/api/v1/auth/login",
                        data={"username": email, "password": "PasswordSecure123!"})
    token = login.json()["access_token"]

    resp = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["email"] == email
    assert data["full_name"] == "Me User"


def test_get_me_no_token(client):
    """GET /me sans token retourne 401."""
    resp = client.get("/api/v1/auth/me")
    assert resp.status_code == 401


# ─── Tests du mot de passe ────────────────────────────────────────────────────

def test_change_password_success(client):
    """Modification de mot de passe réussie."""
    email, old_pw, new_pw = "chpwd@smartlearn.tn", "OldPass123!", "NewPass456!"
    client.post("/api/v1/auth/register", json={
        "email": email, "password": old_pw, "full_name": "Chpwd", "role": "student",
    })
    login = client.post("/api/v1/auth/login", data={"username": email, "password": old_pw})
    token = login.json()["access_token"]

    resp = client.post("/api/v1/auth/change-password",
                       json={"old_password": old_pw, "new_password": new_pw},
                       headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200

    # Vérifier que la reconnexion avec le nouveau mot de passe fonctionne
    new_login = client.post("/api/v1/auth/login", data={"username": email, "password": new_pw})
    assert new_login.status_code == 200


def test_change_password_wrong_old(client):
    """Rejet si l'ancien mot de passe est incorrect."""
    email, pwd = "wrongold@smartlearn.tn", "OldPass123!"
    client.post("/api/v1/auth/register", json={
        "email": email, "password": pwd, "full_name": "Wrong Old", "role": "student",
    })
    login = client.post("/api/v1/auth/login", data={"username": email, "password": pwd})
    token = login.json()["access_token"]

    resp = client.post("/api/v1/auth/change-password",
                       json={"old_password": "MAUVAIS!", "new_password": "NewPass456!"},
                       headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 400
    assert resp.json()["detail"] == "L'ancien mot de passe est incorrect."


# ─── Test anti-énumération ────────────────────────────────────────────────────

def test_forgot_password_always_200(client):
    """forgot-password retourne 200 même si l'email n'existe pas (anti-énumération)."""
    resp = client.post("/api/v1/auth/forgot-password",
                       json={"email": "inexistant@smartlearn.tn"})
    assert resp.status_code == 200
    msg = resp.json()["message"].lower()
    assert "lien" in msg or "envoyé" in msg
