"""
Espace étudiant pour la gestion du consentement RGPD, l'enrôlement de l'empreinte faciale
et la connexion (reconnaissance faciale) aux séances de cours actives.
"""

import streamlit as st
from frontend.config import COLORS
from frontend.utils.api_client import APIClient
from frontend.utils.session_state import SessionManager

def render_student_space():
    user = SessionManager.get_user()
    token = SessionManager.get_token()
    
    if not user or not token:
        st.error("Session expirée. Veuillez vous reconnecter.")
        SessionManager.logout()
        st.rerun()

    # Style personnalisé
    st.markdown(f"""
        <style>
        .student-header {{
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
        }}
        .rgpd-container {{
            background-color: #FAFAFA;
            border-left: 5px solid {COLORS['primary']};
            padding: 15px;
            margin-bottom: 20px;
        }}
        </style>
    """, unsafe_allow_html=True)

    st.markdown(f'<p class="student-header">👨‍🎓 Espace Étudiant — {user["full_name"]}</p>', unsafe_allow_html=True)

    # Création des onglets
    tab_join, tab_rgpd = st.tabs(["🚀 Rejoindre un cours", "🔒 Empreinte faciale & RGPD"])

    # ─── ONGLET 1 : REJOINDRE UN COURS ──────────────────────────────────────────
    with tab_join:
        if not user.get("consent_given", False):
            st.warning("⚠️ Vous devez accorder votre consentement RGPD pour utiliser la reconnaissance faciale (allez dans l'onglet 'Empreinte faciale & RGPD').")
        else:
            # Récupérer les séances actives
            resp = APIClient.get("/sessions/active/all", token=token)
            active_sessions = []
            if resp.status_code == 200:
                active_sessions = resp.json()
            else:
                st.error("Erreur de récupération des cours actifs.")

            if not active_sessions:
                st.info("Aucun cours n'est actif pour le moment. Veuillez patienter que votre enseignant lance la séance.")
            else:
                st.markdown("### 🎓 Cours actifs actuellement")
                
                # Options de sélection
                options = {s["title"]: s["id"] for s in active_sessions}
                selected_title = st.selectbox("Choisissez le cours à rejoindre", list(options.keys()))
                session_id = options[selected_title]

                st.write("")
                st.markdown("#### 📸 Validation de votre identité")
                st.write("Veuillez charger une photo de votre visage (webcam ou fichier JPEG/PNG) pour vous enregistrer présent.")

                # Utiliser le sélecteur de fichier de Streamlit (très simple pour les tests réels)
                uploaded_file = st.file_uploader("Prenez/Sélectionnez une photo de votre visage", type=["jpg", "jpeg", "png"])

                if uploaded_file:
                    st.image(uploaded_file, caption="Photo sélectionnée", width=250)
                    
                    if st.button("🚀 Valider ma présence", key="join_btn"):
                        # Préparation du fichier pour httpx
                        files = {
                            "file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)
                        }
                        
                        # Appel API backend principal pour rejoindre
                        with st.spinner("Analyse faciale et validation en cours..."):
                            join_resp = APIClient.post_files(f"/sessions/{session_id}/join", files=files, token=token)
                        
                        if join_resp.status_code == 200:
                            data = join_resp.json()
                            st.success(f"✅ {data['message']}")
                        else:
                            detail = join_resp.json().get("detail", "Échec de la validation faciale.")
                            st.error(f"❌ {detail}")

    # ─── ONGLET 2 : EMPREINTE FACIALE & RGPD ──────────────────────────────────
    with tab_rgpd:
        st.markdown("### 📜 Consentement RGPD (Règlement Général sur la Protection des Données)")
        
        # Affichage du statut du consentement
        consent_status = "Accordé ✅" if user.get("consent_given", False) else "Non accordé ❌"
        st.write(f"**Statut actuel :** {consent_status}")
        
        st.markdown(f"""
        <div class="rgpd-container">
            <h4 style="margin: 0 0 10px 0; color: {COLORS['primary']};">Politique de Confidentialité des Données Biométriques</h4>
            <p style="font-size: 13px; color: #555; line-height: 1.6;">
                En acceptant, vous autorisez l'application SmartLearn Presence à générer une représentation vectorielle 
                de votre visage (embedding) afin de valider automatiquement votre présence en cours.
                <br><b>Sécurité :</b> Vos données sont chiffrées en base avec l'algorithme fort AES-256-GCM. 
                Aucune photo n'est stockée au repos, seul le vecteur chiffré est conservé.
                <br><b>Droit à l'oubli :</b> Vous pouvez retirer votre consentement et effacer vos données à tout moment d'un simple clic.
            </p>
        </div>
        """, unsafe_allow_html=True)

        # Activer / Désactiver le consentement
        new_consent = st.checkbox("J'accepte que mon visage soit analysé et converti en signature biométrique chiffrée pour la gestion de ma présence.", value=user.get("consent_given", False))
        
        if new_consent != user.get("consent_given", False):
            consent_resp = APIClient.post("/auth/consent", data={"consent": new_consent}, token=token)
            if consent_resp.status_code == 200:
                st.success("Consentement mis à jour avec succès !")
                # Mettre à jour l'état local du user
                SessionManager.update_user_info()
                st.rerun()
            else:
                st.error("Erreur de mise à jour du consentement.")

        st.write("---")

        # Section Enrôlement (Enregistrement du visage de référence)
        if user.get("consent_given", False):
            st.markdown("### 📸 Enrôlement de votre visage de référence")
            st.write("Pour pouvoir être reconnu lors des cours, vous devez d'abord enregistrer une photo claire de votre visage.")
            
            ref_file = st.file_uploader("Sélectionnez votre photo de référence (1 seul visage, bien éclairé)", type=["jpg", "jpeg", "png"], key="ref_file")
            
            if ref_file:
                st.image(ref_file, caption="Photo de référence", width=250)
                if st.button("💾 Enregistrer mon visage de référence"):
                    files = {
                        "file": (ref_file.name, ref_file.getvalue(), ref_file.type)
                    }
                    with st.spinner("Génération et chiffrement biométrique en cours..."):
                        reg_resp = APIClient.post_files("/vision/register-face", files=files, token=token)
                    
                    if reg_resp.status_code == 201:
                        st.success("✅ Votre empreinte faciale de référence a été enregistrée et chiffrée avec succès !")
                    else:
                        detail = reg_resp.json().get("detail", "Échec de l'enrôlement.")
                        st.error(f"❌ {detail}")

            st.write("---")
            st.markdown("### 🗑️ Droit à l'oubli (Article 17 du RGPD)")
            st.write("Vous pouvez effacer définitivement vos données biométriques et révoquer votre consentement en cliquant sur le bouton ci-dessous.")
            
            if st.button("❌ Supprimer définitivement mon visage et mes données", type="secondary"):
                del_resp = APIClient.delete("/vision/face", token=token)
                if del_resp.status_code == 200:
                    st.success("Vos données ont été supprimées définitivement.")
                    SessionManager.update_user_info()
                    st.rerun()
                else:
                    detail = del_resp.json().get("detail", "Échec de la suppression.")
                    st.error(f"Erreur : {detail}")
