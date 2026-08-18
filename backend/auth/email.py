import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

# Charger les variables d'environnement
load_dotenv()

# Récupération des paramètres SMTP
SMTP_HOST = os.getenv("SMTP_HOST")
SMTP_PORT = os.getenv("SMTP_PORT")
SMTP_USERNAME = os.getenv("SMTP_USERNAME")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")

def send_reset_password_email(email_to: str, token: str) -> bool:
    """
    Envoie un email réel de réinitialisation de mot de passe à l'utilisateur.
    Si les configurations SMTP ne sont pas présentes, simule l'envoi dans la console.
    """
    # URL frontend depuis l'environnement (évite le hardcode localhost:5173)
    frontend_url = os.getenv("FRONTEND_URL", "http://localhost:5173")
    reset_link = f"{frontend_url}/reset-password?token={token}"
    
    # Sujet et corps de l'email (version HTML professionnelle)
    subject = "SmartLearn — Réinitialisation de votre mot de passe"
    
    html_content = f"""
    <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333333; max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #e5e7eb; border-radius: 8px;">
            <div style="text-align: center; margin-bottom: 20px;">
                <h2 style="color: #E11D48; margin: 0;">SmartLearn Presence</h2>
                <p style="font-size: 12px; color: #6b7280; margin-top: 5px;">Portail d'Assistance Académique</p>
            </div>
            <div style="background-color: #f9fafb; padding: 15px; border-radius: 6px; border-left: 4px solid #E11D48; margin-bottom: 20px;">
                <p style="margin: 0; font-weight: bold; font-size: 15px;">Demande de réinitialisation de mot de passe</p>
            </div>
            <p>Bonjour,</p>
            <p>Nous avons reçu une demande de réinitialisation de mot de passe pour votre compte SmartLearn Presence.</p>
            <p>Veuillez cliquer sur le bouton ci-dessous pour définir votre nouveau mot de passe. Ce lien est temporaire et hautement sécurisé :</p>
            <div style="text-align: center; margin: 25px 0;">
                <a href="{reset_link}" style="background-color: #E11D48; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px; font-weight: bold; display: inline-block;">
                    Réinitialiser mon mot de passe
                </a>
            </div>
            <p style="font-size: 13px; color: #4b5563;">
                Si le bouton ci-dessus ne fonctionne pas, copiez et collez le lien suivant dans votre navigateur :<br/>
                <a href="{reset_link}" style="color: #E11D48; word-break: break-all;">{reset_link}</a>
            </p>
            <hr style="border: 0; border-top: 1px solid #e5e7eb; margin: 20px 0;" />
            <p style="font-size: 11px; color: #9ca3af; text-align: center;">
                Si vous n'avez pas demandé ce changement, vous pouvez ignorer cet e-mail en toute sécurité. Votre mot de passe restera inchangé.
            </p>
        </body>
    </html>
    """

    # Vérifier si les configurations SMTP sont renseignées
    if not all([SMTP_HOST, SMTP_PORT, SMTP_USERNAME, SMTP_PASSWORD]):
        # Mode Simulation (Utile pour le développement local si pas de SMTP config)
        print(f"\n{'='*60}")
        print("[SMTP CONFIGURATION MANQUANTE - MODE SIMULATION]")
        print(f"Destinataire : {email_to}")
        print(f"Sujet        : {subject}")
        print(f"Lien de test : {reset_link}")
        print(f"{'='*60}\n")
        return False

    try:
        # Configuration du message
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = f"SmartLearn Presence <{SMTP_USERNAME}>"
        msg["To"] = email_to
        
        # Attacher le HTML
        msg.attach(MIMEText(html_content, "html"))
        
        # Connexion SMTP
        port = int(SMTP_PORT)
        if port == 465:
            server = smtplib.SMTP_SSL(SMTP_HOST, port)
        else:
            server = smtplib.SMTP(SMTP_HOST, port)
            server.starttls()  # Activer la sécurité TLS
            
        server.login(SMTP_USERNAME, SMTP_PASSWORD)
        server.sendmail(SMTP_USERNAME, email_to, msg.as_string())
        server.quit()
        
        print(f"📧 Email de réinitialisation réellement envoyé à {email_to}")
        return True
        
    except Exception as e:
        print(f"❌ Échec de l'envoi SMTP réel à {email_to} : {str(e)}")
        # En cas d'erreur de connexion SMTP, on fallback dans la console pour ne pas bloquer le système
        print(f"[SIMULATION FALLBACK] Lien de réinitialisation : {reset_link}")
        return False
