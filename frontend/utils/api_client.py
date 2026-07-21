"""
Client API HTTP pour communiquer avec le backend principal (port 8000).
Gère l'authentification par Token JWT et les requêtes.
"""

import httpx
from typing import Optional, Dict, Any, Union
from frontend.config import API_BASE_URL, REQUEST_TIMEOUT

class APIClient:
    """
    Client synchrone pour simplifier les appels d'API dans Streamlit.
    """
    
    @staticmethod
    def _get_headers(token: Optional[str] = None) -> Dict[str, str]:
        headers = {}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        return headers

    @classmethod
    def post(cls, endpoint: str, data: Optional[Dict[str, Any]] = None, token: Optional[str] = None) -> httpx.Response:
        """Envoie une requête POST avec un body JSON."""
        url = f"{API_BASE_URL}{endpoint}"
        headers = cls._get_headers(token)
        with httpx.Client(timeout=REQUEST_TIMEOUT) as client:
            response = client.post(url, json=data, headers=headers)
            return response

    @classmethod
    def post_form(cls, endpoint: str, data: Optional[Dict[str, Any]] = None, token: Optional[str] = None) -> httpx.Response:
        """Envoie une requête POST avec des données Form URL Encoded (utilisé pour /auth/login)."""
        url = f"{API_BASE_URL}{endpoint}"
        headers = cls._get_headers(token)
        with httpx.Client(timeout=REQUEST_TIMEOUT) as client:
            response = client.post(url, data=data, headers=headers)
            return response

    @classmethod
    def post_files(cls, endpoint: str, files: Dict[str, Any], token: Optional[str] = None) -> httpx.Response:
        """Envoie une requête POST de type multipart/form-data pour téléverser des fichiers (images)."""
        url = f"{API_BASE_URL}{endpoint}"
        headers = cls._get_headers(token)
        with httpx.Client(timeout=REQUEST_TIMEOUT) as client:
            response = client.post(url, files=files, headers=headers)
            return response

    @classmethod
    def get(cls, endpoint: str, token: Optional[str] = None, params: Optional[Dict[str, Any]] = None) -> httpx.Response:
        """Envoie une requête GET."""
        url = f"{API_BASE_URL}{endpoint}"
        headers = cls._get_headers(token)
        with httpx.Client(timeout=REQUEST_TIMEOUT) as client:
            response = client.get(url, headers=headers, params=params)
            return response

    @classmethod
    def patch(cls, endpoint: str, data: Optional[Dict[str, Any]] = None, token: Optional[str] = None) -> httpx.Response:
        """Envoie une requête PATCH."""
        url = f"{API_BASE_URL}{endpoint}"
        headers = cls._get_headers(token)
        with httpx.Client(timeout=REQUEST_TIMEOUT) as client:
            response = client.patch(url, json=data, headers=headers)
            return response

    @classmethod
    def delete(cls, endpoint: str, token: Optional[str] = None) -> httpx.Response:
        """Envoie une requête DELETE."""
        url = f"{API_BASE_URL}{endpoint}"
        headers = cls._get_headers(token)
        with httpx.Client(timeout=REQUEST_TIMEOUT) as client:
            response = client.delete(url, headers=headers)
            return response
