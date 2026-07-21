"""
Configuration globale du frontend SmartLearn-Presence.
"""

# ─── URLs des APIs ────────────────────────────────────────────────────────────
API_BASE_URL = "http://localhost:8000/api/v1"
VISION_SERVICE_URL = "http://localhost:8001"

# ─── Identité ESPRIT ──────────────────────────────────────────────────────────
APP_NAME = "SmartLearn Presence"
UNIVERSITY_NAME = "ESPRIT"
ACADEMIC_YEAR = "2025/2026"

# ─── Palette de couleurs ESPRIT ───────────────────────────────────────────────
COLORS = {
    "primary":       "#E31E24",   # Rouge ESPRIT principal
    "primary_dark":  "#C41A1F",   # Rouge foncé (hover)
    "primary_light": "#FDECEA",   # Rouge très clair (fond menu actif)
    "white":         "#FFFFFF",
    "bg_sidebar":    "#F8F8F8",   # Fond sidebar gris clair
    "bg_card":       "#FFFFFF",   # Fond des cartes
    "text_dark":     "#2D2D2D",   # Texte principal
    "text_gray":     "#6B7280",   # Texte secondaire
    "border":        "#E8E8E8",   # Bordures
    "success":       "#10B981",   # Vert succès
    "warning":       "#F59E0B",   # Orange avertissement
    "danger":        "#EF4444",   # Rouge danger
}

# ─── Timeouts ─────────────────────────────────────────────────────────────────
REQUEST_TIMEOUT = 15.0   # secondes
