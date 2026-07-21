"""
Gestionnaire d'état de session utilisateur pour Streamlit.
Fournit des fonctions pour se connecter, se déconnecter et vérifier le statut d'authentification.
"""

import streamlit as st
from typing import Optional, Dict, Any
from frontend.utils.api_client import APIClient

class SessionManager:
    """
    Encapsule les opérations sur st.session_state pour la sécurité et la clarté.
    """
    
    @staticmethod
    def initialize():
        """Initialise les clés de session par défaut si elles n'existent pas."""
        if "token" not in st.session_state:
            st.session_state.token = None
        if "user" not in st.session_state:
            st.session_state.user = None
        if "logged_in" not in st.session_state:
            st.session_state.logged_in = False
        if "page" not in st.session_state:
            st.session_state.page = "login"

    @classmethod
    def login(cls, token: str, user_info: Dict[str, Any]):
        """Définit la session comme active."""
        st.session_state.token = token
        st.session_state.user = user_info
        st.session_state.logged_in = True
        st.session_state.page = "dashboard"

    @classmethod
    def logout(cls):
        """Réinitialise la session."""
        st.session_state.token = None
        st.session_state.user = None
        st.session_state.logged_in = False
        st.session_state.page = "login"

    @classmethod
    def get_token(cls) -> Optional[str]:
        """Retourne le token JWT actif."""
        return st.session_state.get("token")

    @classmethod
    def get_user(cls) -> Optional[Dict[str, Any]]:
        """Retourne l'utilisateur connecté."""
        return st.session_state.get("user")

    @classmethod
    def is_logged_in(cls) -> bool:
        """Indique si un utilisateur est connecté."""
        return st.session_state.get("logged_in", False)

    @classmethod
    def update_user_info(cls) -> bool:
        """
        Rafraîchit les informations de l'utilisateur depuis l'API backend (/auth/me).
        Utile après avoir modifié le consentement RGPD par exemple.
        """
        token = cls.get_token()
        if not token:
            return False
            
        response = APIClient.get("/auth/me", token=token)
        if response.status_code == 200:
            st.session_state.user = response.json()
            return True
        else:
            cls.logout()
            return False
