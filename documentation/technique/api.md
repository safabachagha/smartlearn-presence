# API — Endpoints backend

Toutes les routes de l'API sont préfixées par `/api/v1`.

## Service Auth (Authentification, Sécurité & Profil) [IMPLÉMENTÉ]

| Méthode | Route | Description | Auth requise |
|---|---|---|---|
| `POST` | `/auth/register` | Inscription d'un utilisateur (étudiant ou enseignant) avec reCAPTCHA | Non |
| `POST` | `/auth/login` | Connexion OAuth2 standard (renvoie un token JWT) avec reCAPTCHA | Non |
| `POST` | `/auth/consent` | Accorder ou révoquer le consentement RGPD | Oui (Étudiant) |
| `GET` | `/auth/me` | Récupérer le profil de l'utilisateur connecté | Oui |
| `PATCH` | `/auth/me` | Mettre à jour des champs spécifiques du profil (Nom complet, email) | Oui |
| `POST` | `/auth/forgot-password` | Demander un lien de réinitialisation de mot de passe (SMTP / Simulation) | Non |
| `POST` | `/auth/reset-password` | Valider le nouveau mot de passe avec le jeton temporaire | Non |
| `POST` | `/auth/change-password` | Changer le mot de passe de l'utilisateur connecté (ancien & nouveau) | Oui |


### Formats des Payloads - Auth

#### Inscription (`POST /auth/register`)
- **Requête (JSON)** :
  ```json
  {
    "email": "nom.prenom@esprit.tn",
    "password": "mot_de_passe_securise",
    "full_name": "Nom Prénom",
    "role": "teacher" // ou "student"
  }
  ```
- **Réponse (JSON - Code 201)** :
  ```json
  {
    "id": "6847b018-5ed9-4fe0-9a03-d0470148e9a9",
    "email": "nom.prenom@esprit.tn",
    "full_name": "Nom Prénom",
    "role": "teacher",
    "is_active": true,
    "consent_given": false,
    "created_at": "2026-07-10T12:00:00Z"
  }
  ```

#### Connexion (`POST /auth/login`)
- **Requête (Form URL Encoded)** :
  - `username` : email de l'utilisateur (insensible à la casse)
  - `password` : mot de passe
- **Réponse (JSON - Code 200)** :
  ```json
  {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "token_type": "bearer"
  }
  ```

#### Modification du Profil (`PATCH /auth/me`)
- **Requête (JSON)** :
  ```json
  {
    "full_name": "Nouveau Nom",
    "email": "nouvel.email@esprit.tn"
  }
  ```
- **Réponse (JSON - Code 200)** : Renvoie le profil utilisateur mis à jour.

#### Demande de réinitialisation de mot de passe (`POST /auth/forgot-password`)
- **Requête (JSON)** :
  ```json
  {
    "email": "Bachagha.Safa@esprit.tn"
  }
  ```
- **Réponse (JSON - Code 200)** :
  ```json
  {
    "message": "Un lien de réinitialisation a été généré.",
    "sent_real": true,
    "dev_reset_link": "/reset-password?token=..."
  }
  ```

#### Nouveau mot de passe (`POST /auth/reset-password`)
- **Requête (JSON)** :
  ```json
  {
    "token": "jeton_temporaire_secure",
    "new_password": "nouveau_mot_de_passe"
  }
  ```
- **Réponse (JSON - Code 200)** :
  ```json
  {
    "message": "Mot de passe réinitialisé avec succès."
  }
  ```

---

## Service Sessions (Gestion des Séances) [IMPLÉMENTÉ]

| Méthode | Route | Description | Auth requise |
|---|---|---|---|
| `POST` | `/sessions/` | Créer une nouvelle séance de cours | Oui (Enseignant) |
| `PATCH` | `/sessions/{session_id}/start` | Lancer une séance (statut `pending` -> `active`) | Oui (Enseignant) |
| `PATCH` | `/sessions/{session_id}/end` | Arrêter une séance (statut `active` -> `ended`) | Oui (Enseignant) |
| `GET` | `/sessions/history` | Historique de toutes ses séances | Oui (Enseignant) |
| `GET` | `/sessions/{session_id}` | Consulter les détails d'une séance | Oui (Enseignant) |
| `GET` | `/sessions/active/all` | Liste de toutes les séances en cours | Oui (Étudiant) |

---

## Service Vision (Reconnaissance Faciale) [IMPLÉMENTÉ]

| Méthode | Route | Description | Auth requise |
|---|---|---|---|
| `POST` | `/vision/register-face` | Enregistrer l'embedding facial d'un étudiant | Oui (consentement requis) |
| `POST` | `/vision/recognize` | Reconnaître les visages présents dans une frame | Oui |
| `DELETE` | `/vision/face/{user_id}` | Supprimer l'embedding facial d'un utilisateur | Oui |

---

## Service Engagement [EN COURS]

| Méthode | Route | Description | Auth requise |
|---|---|---|---|
| `POST` | `/engagement/record` | Enregistrer un score d'engagement instantané | Oui |
| `GET` | `/engagement/session/{session_id}` | Historique d'engagement d'une séance | Oui (enseignant) |
| `GET` | `/engagement/alerts/{session_id}` | Alertes de décrochage d'une séance | Oui (enseignant) |

---

## Service RAG [EN COURS]

| Méthode | Route | Description | Auth requise |
|---|---|---|---|
| `POST` | `/rag/ingest` | Ajouter un document à la base de connaissances | Oui (enseignant) |
| `POST` | `/rag/generate` | Générer une recommandation pédagogique | Oui |
| `GET` | `/rag/recommendations/{session_id}` | Récupérer les recommandations d'une séance | Oui (enseignant) |

---

## Format de réponse standard (Cas d'Erreur)

```json
{
  "detail": "Jeton de sécurité invalide ou expiré"
}
```
