"""
Point d'entrée principal de l'application Streamlit SmartLearn-Presence.
Gère le routage et la structure générale au style de l'intranet ESPRIT-ARP.
"""

import sys
import os
# Assure que le dossier racine du projet est dans le chemin de recherche Python
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
from frontend.config import COLORS, APP_NAME, UNIVERSITY_NAME, ACADEMIC_YEAR
from frontend.utils.session_state import SessionManager
from frontend.pages.auth_page import render_auth_page
from frontend.pages.dashboard_teacher import render_teacher_dashboard
from frontend.pages.student_join import render_student_space

# Configuration de la page Streamlit
st.set_page_config(
    page_title=f"{UNIVERSITY_NAME} - {APP_NAME}",
    page_icon="🏫",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialisation de la session
SessionManager.initialize()

# CSS pour correspondre à la charte graphique ESPRIT-ARP
st.markdown(f"""
    <style>
    /* Style global de la page */
    .stApp {{
        background-color: {COLORS['white']};
        color: {COLORS['text_dark']};
    }}
    
    /* Style de la sidebar */
    [data-testid="stSidebar"] {{
        background-color: {COLORS['bg_sidebar']};
        border-right: 1px solid {COLORS['border']};
    }}
    
    /* Titre Intranet et barre d'accent */
    .intranet-header {{
        font-family: 'Helvetica Neue', Arial, sans-serif;
        font-size: 14px;
        color: {COLORS['text_gray']};
        margin-bottom: 20px;
    }}
    .esprit-red-accent {{
        height: 4px;
        background-color: {COLORS['primary']};
        width: 100%;
        margin-bottom: 20px;
    }}
    
    /* Bannière supérieure de style intranet */
    .intranet-top-bar {{
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 10px 0px;
        border-bottom: 1px solid {COLORS['border']};
        margin-bottom: 20px;
    }}
    .academic-info {{
        font-size: 13px;
        color: {COLORS['text_gray']};
        font-weight: 500;
    }}
    </style>
""", unsafe_allow_html=True)

# ─── NAVIGATION ET RENDU DE LA PAGE ──────────────────────────────────────────

if not SessionManager.is_logged_in():
    # Affichage de la page de connexion si non connecté
    render_auth_page()
else:
    user = SessionManager.get_user()
    
    # ─── BARRE SUPÉRIEURE (HEADER INTRANET) ───
    st.markdown(f"""
    <div class="intranet-top-bar">
        <div style="font-size: 18px; font-weight: 700; color: {COLORS['text_dark']};">
            SmartLearn Presence <span style="font-size: 12px; color: {COLORS['text_gray']};">({user['role'].upper()})</span>
        </div>
        <div class="academic-info">
            Année Universitaire : <b>{ACADEMIC_YEAR}</b> | Semestre 2 🌙
        </div>
    </div>
    """, unsafe_allow_html=True)
    st.markdown('<div class="esprit-red-accent"></div>', unsafe_allow_html=True)

    # ─── CONCEPTION DE LA SIDEBAR ESPRIT-ARP ───
    with st.sidebar:
        # En-tête de la sidebar avec Logo textuel ESPRIT
        st.markdown(f"""
        <div style="padding: 10px 0px; text-align: center; border-bottom: 1px solid {COLORS['border']}; margin-bottom: 20px;">
            <h1 style="color: {COLORS['text_dark']}; font-size: 32px; font-weight: 900; margin: 0; font-family: 'Arial Black', sans-serif;">
                esprit<span style="color: {COLORS['primary']};">.</span>
            </h1>
            <p style="font-size: 10px; color: {COLORS['text_gray']}; text-transform: uppercase; letter-spacing: 1px; margin: 5px 0 0 0;">
                Honor holds United Universities
            </p>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("### INTRANET")
        
        # Sélection de la page
        if user["role"] == "teacher":
            menu_options = ["Profil", "Tableau de Bord", "Configuration", "Déconnexion"]
            selected_option = st.radio("Menu principal", menu_options, label_visibility="collapsed")
        else:
            menu_options = ["Profil", "Rejoindre un cours & RGPD", "Déconnexion"]
            selected_option = st.radio("Menu principal", menu_options, label_visibility="collapsed")

        st.write("---")
        st.markdown(f"""
        <div style="padding: 10px; background-color: {COLORS['primary_light']}; border-radius: 4px; text-align: center;">
            <p style="font-size: 12px; color: {COLORS['primary']}; font-weight: bold; margin: 0;">Session Active</p>
            <p style="font-size: 13px; color: {COLORS['text_dark']}; margin: 5px 0 0 0; font-weight: 500;">{user['full_name']}</p>
        </div>
        """, unsafe_allow_html=True)

    # ─── ROUTAGE DU CONTENU PRINCIPAL ───
    if selected_option == "Déconnexion":
        SessionManager.logout()
        st.success("Déconnexion réussie.")
        st.rerun()
        
    elif selected_option == "Profil":
        st.markdown("### 👤 Votre Profil Utilisateur")
        st.markdown(f"""
        <div class="card">
            <p><b>Nom complet :</b> {user['full_name']}</p>
            <p><b>Adresse email :</b> {user['email']}</p>
            <p><b>Rôle :</b> {'Enseignant' if user['role'] == 'teacher' else 'Étudiant'}</p>
            <p><b>Statut du compte :</b> Actif ✅</p>
            <p><b>Date d'inscription :</b> {user.get('created_at', '-')[:10]}</p>
        </div>
        """, unsafe_allow_html=True)
        
    elif selected_option == "Tableau de Bord":
        render_teacher_dashboard()
        
    elif selected_option == "Rejoindre un cours & RGPD":
        render_student_space()
        
    elif selected_option == "Configuration":
        st.markdown("### ⚙️ Paramètres système (Config)")
        # Ici on peut intégrer la modification des paramètres stockés dans la table CONFIGS
        st.info("Cette section permettra à l'enseignant de modifier les paramètres globaux (seuil de reconnaissance, etc.).")
