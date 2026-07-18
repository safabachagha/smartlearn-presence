import os
import base64
import numpy as np
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from dotenv import load_dotenv

# Charger les variables d'environnement
load_dotenv()

ENCRYPTION_KEY_B64 = os.getenv("ENCRYPTION_KEY")

if not ENCRYPTION_KEY_B64:
    raise ValueError("La variable ENCRYPTION_KEY n'est pas définie dans le fichier .env")

# Décoder la clé depuis Base64 pour obtenir la clé brute de 32 octets (256 bits)
try:
    ENCRYPTION_KEY = base64.b64decode(ENCRYPTION_KEY_B64)
    if len(ENCRYPTION_KEY) != 32:
        raise ValueError("La clé décodée ENCRYPTION_KEY doit faire exactement 32 octets")
except Exception as e:
    raise ValueError(f"Clé ENCRYPTION_KEY invalide ou mal encodée en Base64 : {e}")

def encrypt_embedding(embedding: np.ndarray) -> bytes:
    """
    Chiffre un embedding (tableau numpy de dimension 512) en AES-256-GCM.
    
    Format de sortie : [12 octets de nonce] + [données chiffrées]
    Cette concaténation permet de stocker le tout dans une seule colonne BYTEA.
    """
    aesgcm = AESGCM(ENCRYPTION_KEY)
    # Générer un nonce (vecteur d'initialisation) de 12 octets
    nonce = os.urandom(12)
    # Convertir l'embedding float32 en octets bruts
    data_bytes = embedding.astype(np.float32).tobytes()
    # Chiffrer
    ciphertext = aesgcm.encrypt(nonce, data_bytes, None)
    # Retourner la concaténation
    return nonce + ciphertext

def decrypt_embedding(encrypted_data: bytes) -> np.ndarray:
    """
    Déchiffre les données stockées et reconstruit l'embedding numpy d'origine.
    """
    if len(encrypted_data) < 12:
        raise ValueError("Les données chiffrées sont corrompues ou trop courtes (le nonce est manquant)")
        
    aesgcm = AESGCM(ENCRYPTION_KEY)
    # Séparer le nonce et le texte chiffré
    nonce = encrypted_data[:12]
    ciphertext = encrypted_data[12:]
    # Déchiffrer
    decrypted_bytes = aesgcm.decrypt(nonce, ciphertext, None)
    # Reconstruire le tableau NumPy de float32
    return np.frombuffer(decrypted_bytes, dtype=np.float32)
