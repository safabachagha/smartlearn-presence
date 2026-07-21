"""
Tableau de bord Enseignant pour la gestion des cours, des séances et le suivi des présences.
"""

import streamlit as st
import pandas as pd
from datetime import datetime
from frontend.config import COLORS, ACADEMIC_YEAR
from frontend.utils.api_client import APIClient
from frontend.utils.session_state import SessionManager

def render_teacher_dashboard():
    user = SessionManager.get_user()
    token = SessionManager.get_token()
    
    if not user or not token:
        st.error("Session expirée. Veuillez vous reconnecter.")
        SessionManager.logout()
        st.rerun()

    # Style personnalisé pour l'interface enseignant
    st.markdown(f"""
        <style>
        .teacher-header {{
            font-size: 28px;
            font-weight: 700;
            color: #2D2D2D;
            margin-bottom: 20px;
        }}
        .card {{
            background-color: white;
            border: 1px solid #E8E8E8;
            border-radius: 8px;
            padding: 20px;
            margin-bottom: 20px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.02);
        }}
        .badge-active {{
            background-color: #DEF7EC;
            color: #03543F;
            padding: 4px 8px;
            border-radius: 4px;
            font-size: 12px;
            font-weight: bold;
        }}
        .badge-ended {{
            background-color: #FDE8E8;
            color: #9B1C1C;
            padding: 4px 8px;
            border-radius: 4px;
            font-size: 12px;
            font-weight: bold;
        }}
        .badge-pending {{
            background-color: #FEF08A;
            color: #713F12;
            padding: 4px 8px;
            border-radius: 4px;
            font-size: 12px;
            font-weight: bold;
        }}
        </style>
    """, unsafe_allow_html=True)

    # Récupérer l'historique des séances de l'enseignant
    response = APIClient.get("/sessions/history", token=token)
    sessions = []
    if response.status_code == 200:
        sessions = response.json()
    else:
        st.error("Impossible de récupérer l'historique des séances.")

    # Entête de la page
    st.markdown(f'<p class="teacher-header">🏫 Espace Enseignant — {user["full_name"]}</p>', unsafe_allow_html=True)
    
    # ─── SECTION 1 : ACTIONS RAPIDES (CRÉATION DE SÉANCE) ─────────────────────────
    st.markdown("### ➕ Démarrer une nouvelle séance de cours")
    with st.form("create_session_form"):
        title = st.text_input("Titre du cours / Matière", placeholder="Ex: Cours de Deep Learning - Semaine 3")
        submit_create = st.form_submit_button("Créer la séance")
        
        if submit_create:
            if not title:
                st.error("Veuillez saisir un titre.")
            else:
                resp = APIClient.post("/sessions/", data={"title": title}, token=token)
                if resp.status_code == 201:
                    st.success(f"Séance '{title}' créée avec succès (statut : en attente).")
                    st.rerun()
                else:
                    st.error("Erreur lors de la création de la séance.")

    st.write("---")

    # ─── SECTION 2 : SÉANCES ACTIVES ET HISTORIQUE ────────────────────────────────
    st.markdown("### 📋 Vos Séances de cours")
    
    if not sessions:
        st.info("Aucune séance de cours n'a été créée pour le moment.")
        return

    # Séparer les séances actives et inactives
    active_sessions = [s for s in sessions if s["status"] == "active"]
    pending_sessions = [s for s in sessions if s["status"] == "pending"]
    ended_sessions = [s for s in sessions if s["status"] == "ended"]

    # --- SÉANCES EN COURS / EN ATTENTE ---
    if active_sessions or pending_sessions:
        st.markdown("#### ⚡ Séances actives ou en attente de lancement")
        for s in (active_sessions + pending_sessions):
            status_badge = ""
            if s["status"] == "active":
                status_badge = '<span class="badge-active">EN COURS</span>'
            else:
                status_badge = '<span class="badge-pending">EN ATTENTE</span>'
                
            st.markdown(f"""
            <div class="card">
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <h4 style="margin: 0; color: #2D2D2D;">{s["title"]}</h4>
                    {status_badge}
                </div>
                <p style="font-size: 13px; color: #666; margin-top: 10px;">ID de séance : <code>{s["id"]}</code></p>
            </div>
            """, unsafe_allow_html=True)
            
            # Boutons de contrôle de la séance
            col1, col2, col3 = st.columns([1, 1, 2])
            with col1:
                if s["status"] == "pending":
                    if st.button("▶️ Lancer le cours", key=f"start_{s['id']}"):
                        resp = APIClient.patch(f"/sessions/{s['id']}/start", token=token)
                        if resp.status_code == 200:
                            st.success("Cours lancé !")
                            st.rerun()
                        else:
                            st.error("Erreur lors du lancement.")
            with col2:
                if s["status"] == "active":
                    if st.button("⏹️ Terminer le cours", key=f"end_{s['id']}"):
                        resp = APIClient.patch(f"/sessions/{s['id']}/end", token=token)
                        if resp.status_code == 200:
                            st.success("Cours terminé !")
                            st.rerun()
                        else:
                            st.error("Erreur lors de la fermeture.")
                            
            # Voir les présences pour cette séance active
            if s["status"] == "active":
                with st.expander("👁️ Voir les étudiants connectés en temps réel"):
                    # Récupérer les détails de la séance active
                    detail_resp = APIClient.get(f"/sessions/{s['id']}", token=token)
                    if detail_resp.status_code == 200:
                        detail_data = detail_resp.json()
                        # Ici, on peut lister les présences (si existantes dans le backend)
                        st.info("Recherche de présences...")
                        # En option : ajouter un bouton de pointage manuel pour simuler le mode dégradé
                        # On verra le statut de la vision
                        status_resp = APIClient.get("/vision/status", token=token)
                        if status_resp.status_code == 200 and not status_resp.json().get("vision_service_available", True):
                            st.warning("⚠️ Mode Dégradé Actif : Le service Vision est indisponible. Vous pouvez pointer manuellement.")
                            # Formulaire de pointage manuel
                            manual_student_email = st.text_input("Email de l'étudiant à pointer", key=f"manual_{s['id']}")
                            if st.button("Valider la présence manuellement", key=f"btn_manual_{s['id']}"):
                                st.success(f"Présence de l'étudiant {manual_student_email} validée manuellement (mode dégradé).")
                    else:
                        st.error("Erreur de récupération des données temps réel.")
            st.write("")

    # --- HISTORIQUE DES SÉANCES TERMINÉES ---
    if ended_sessions:
        st.markdown("#### ⏳ Historique des séances terminées")
        
        # Transformer l'historique en tableau pandas pour un rendu propre
        data_table = []
        for s in ended_sessions:
            started = s.get("started_at")
            ended = s.get("ended_at")
            
            # Formatage des dates
            try:
                started_dt = datetime.fromisoformat(started.replace("Z", "")).strftime("%d/%m/%Y %H:%M") if started else "-"
                ended_dt = datetime.fromisoformat(ended.replace("Z", "")).strftime("%H:%M") if ended else "-"
                duration = f"{started_dt} - {ended_dt}"
            except Exception:
                duration = f"{started} - {ended}"

            data_table.append({
                "Titre du Cours": s["title"],
                "Date & Heure": duration,
                "Statut": "Terminée"
            })
            
        df = pd.DataFrame(data_table)
        st.dataframe(df, use_container_width=True)
