"""
Page d'authentification (Connexion & Inscription) au style ESPRIT-ARP.
"""

import streamlit as st
from frontend.config import COLORS
from frontend.utils.api_client import APIClient
from frontend.utils.session_state import SessionManager

def render_auth_page():
    # Style CSS injecté pour correspondre à ESPRIT-ARP
    st.markdown(f"""
        <style>
        /* Masquer les menus Streamlit inutiles */
        #MainMenu {{visibility: hidden;}}
        footer {{visibility: hidden;}}
        header {{visibility: hidden;}}
        
        .esprit-title {{
            font-size: 42px;
            font-weight: 800;
            color: #2D2D2D;
            margin-bottom: 5px;
        }}
        .esprit-accent {{
            color: {COLORS['primary']};
        }}
        .esprit-bar {{
            height: 4px;
            background-color: {COLORS['primary']};
            width: 100%;
            margin-bottom: 40px;
        }}
        .esprit-subtitle {{
            font-size: 16px;
            color: {COLORS['text_gray']};
            margin-bottom: 25px;
        }}
        /* Style des boutons */
        div.stButton > button {{
            background-color: {COLORS['primary']} !important;
            color: white !important;
            border-radius: 4px !important;
            border: none !important;
            width: 100% !important;
            height: 45px !important;
            font-size: 16px !important;
            font-weight: bold !important;
            transition: 0.3s;
        }}
        div.stButton > button:hover {{
            background-color: {COLORS['primary_dark']} !important;
            box-shadow: 0px 4px 10px rgba(227, 30, 36, 0.3) !important;
        }}
        </style>
    """, unsafe_allow_html=True)

    # Création de deux colonnes (Illustration à gauche, Formulaire à droite)
    col_left, col_right = st.columns([1.2, 1.0], gap="large")

    with col_left:
        st.write("") # Espacement
        st.markdown('<p class="esprit-title">Connectez-vous <span class="esprit-accent">ESPRIT-ARP</span>.</p>', unsafe_allow_html=True)
        st.markdown('<div class="esprit-bar"></div>', unsafe_allow_html=True)
        
        # Une belle illustration en SVG ou HTML pour représenter les étudiants et ESPRIT
        st.markdown(f"""
        <div style="background-color: #FAFAFA; border: 1px solid #E8E8E8; border-radius: 8px; padding: 30px; text-align: center; margin-top: 20px;">
            <h3 style="color: {COLORS['primary']}; font-weight: 800;">SmartLearn Presence RAG</h3>
            <p style="color: #666; font-size: 14px; margin-top: 15px;">
                Système intelligent de validation de présence par reconnaissance faciale 
                et analyse d'engagement pédagogique en temps réel.
            </p>
            <div style="font-size: 70px; margin: 30px 0;">🏫</div>
            <p style="color: #999; font-size: 12px;">© ESPRIT - Année universitaire 2025/2026</p>
        </div>
        """, unsafe_allow_html=True)

    with col_right:
        st.write("") # Espacement
        st.write("")
        
        # Onglets Connexion et Inscription
        tab_login, tab_register = st.tabs(["Se connecter", "S'inscrire"])
        
        with tab_login:
            st.markdown('<p class="esprit-subtitle">Veuillez entrer vos identifiants pour accéder à votre espace.</p>', unsafe_allow_html=True)
            
            # Formulaire de connexion
            with st.form("login_form"):
                email = st.text_input("Adresse e-mail universitaire", placeholder="exemple@esprit.tn")
                password = st.text_input("Mot de passe", type="password", placeholder="••••••••")
                
                submitted = st.form_submit_button("Se connecter")
                
                if submitted:
                    if not email or not password:
                        st.error("Veuillez remplir tous les champs.")
                    else:
                        # Appel API connexion OAuth2 (Form URL Encoded)
                        response = APIClient.post_form("/auth/login", data={
                            "username": email,
                            "password": password
                        })
                        
                        if response.status_code == 200:
                            token_data = response.json()
                            token = token_data["access_token"]
                            
                            # Récupération des infos utilisateur (/auth/me)
                            user_response = APIClient.get("/auth/me", token=token)
                            if user_response.status_code == 200:
                                user_info = user_response.json()
                                SessionManager.login(token, user_info)
                                st.success("Connexion réussie !")
                                st.rerun()
                            else:
                                st.error("Impossible de récupérer les informations de l'utilisateur.")
                        else:
                            detail = response.json().get("detail", "Échec de connexion.")
                            st.error(f"Erreur : {detail}")
                            
        with tab_register:
            st.markdown('<p class="esprit-subtitle">Créez votre compte SmartLearn Presence.</p>', unsafe_allow_html=True)
            
            # Formulaire d'inscription
            with st.form("register_form"):
                reg_name = st.text_input("Nom complet", placeholder="Nom & Prénom")
                reg_email = st.text_input("Adresse e-mail universitaire", placeholder="exemple@esprit.tn")
                reg_password = st.text_input("Mot de passe", type="password", placeholder="••••••••")
                reg_role = st.selectbox("Votre rôle", ["student", "teacher"], format_func=lambda x: "Étudiant" if x == "student" else "Enseignant")
                
                reg_submitted = st.form_submit_button("Créer mon compte")
                
                if reg_submitted:
                    if not reg_name or not reg_email or not reg_password:
                        st.error("Veuillez remplir tous les champs.")
                    else:
                        # Appel API Inscription
                        response = APIClient.post("/auth/register", data={
                            "email": reg_email,
                            "password": reg_password,
                            "full_name": reg_name,
                            "role": reg_role
                        })
                        
                        if response.status_code == 201:
                            st.success("Compte créé avec succès ! Vous pouvez maintenant vous connecter.")
                        else:
                            detail = response.json().get("detail", "Échec de l'inscription.")
                            st.error(f"Erreur : {detail}")
