# API — Endpoints backend

Toutes les routes de l'API sont préfixées par `/api/v1`.

## Service Auth (Authentification & Consentement) [IMPLÉMENTÉ]

| Méthode | Route | Description | Auth requise |
|---|---|---|---|
| `POST` | `/auth/register` | Inscription d'un utilisateur (étudiant ou enseignant) | Non |
| `POST` | `/auth/login` | Connexion OAuth2 standard (renvoie un token JWT) | Non |
| `POST` | `/auth/consent` | Accorder ou révoquer le consentement RGPD | Oui (Étudiant) |
| `GET` | `/auth/me` | Récupérer le profil de l'utilisateur connecté | Oui |

### Formats des Payloads - Auth

#### Inscription (`POST /auth/register`)
- **Requête (JSON)** :
  ```json
  {
    "email": "nom.prenom@smartlearn.edu",
    "password": "mot_de_passe_securise",
    "full_name": "Nom Prénom",
    "role": "teacher" // ou "student"
  }
  ```
- **Réponse (JSON - Code 201)** :
  ```json
  {
    "id": "6847b018-5ed9-4fe0-9a03-d0470148e9a9",
    "email": "nom.prenom@smartlearn.edu",
    "full_name": "Nom Prénom",
    "role": "teacher",
    "is_active": true,
    "consent_given": false,
    "created_at": "2026-07-10T12:00:00Z"
  }
  ```

#### Connexion (`POST /auth/login`)
- **Requête (Form URL Encoded)** :
  - `username` : email de l'utilisateur
  - `password` : mot de passe
- **Réponse (JSON - Code 200)** :
  ```json
  {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "token_type": "bearer"
  }
  ```

#### Consentement (`POST /auth/consent`)
- **Requête (JSON)** :
  ```json
  {
    "consent": true // true pour accepter la reconnaissance faciale, false pour refuser/retirer
  }
  ```
- **Réponse (JSON - Code 200)** : Renvoie le profil utilisateur mis à jour.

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

### Formats des Payloads - Sessions

#### Création d'une séance (`POST /sessions/`)
- **Requête (JSON)** :
  ```json
  {
    "title": "Cours de Deep Learning - Semaine 2"
  }
  ```
- **Réponse (JSON - Code 201)** :
  ```json
  {
    "id": "a9afc59d-8bc3-4e36-b7d4-d44c32463afc",
    "teacher_id": "6847b018-5ed9-4fe0-9a03-d0470148e9a9",
    "title": "Cours de Deep Learning - Semaine 2",
    "status": "pending",
    "started_at": null,
    "ended_at": null,
    "created_at": "2026-07-10T12:05:00Z"
  }
  ```

#### Lancement de séance (`PATCH /sessions/{session_id}/start`)
- **Réponse (JSON - Code 200)** : Renvoie le modèle avec `status = active` et `started_at` mis à jour.

---

## Service Vision (reconnaissance faciale) [A VENIR]

| Méthode | Route | Description | Auth requise |
|---|---|---|---|
| `POST` | `/vision/register-face` | Enregistrer l'embedding facial d'un étudiant | Oui (consentement requis) |
| `POST` | `/vision/recognize` | Reconnaître les visages présents dans une frame | Oui |
| `DELETE` | `/vision/face/{user_id}` | Supprimer l'embedding facial d'un utilisateur | Oui |

---

## Service Engagement [A VENIR]

| Méthode | Route | Description | Auth requise |
|---|---|---|---|
| `POST` | `/engagement/record` | Enregistrer un score d'engagement instantané | Oui |
| `GET` | `/engagement/session/{session_id}` | Historique d'engagement d'une séance | Oui (enseignant) |
| `GET` | `/engagement/alerts/{session_id}` | Alertes de décrochage d'une séance | Oui (enseignant) |

---

## Service RAG [A VENIR]

| Méthode | Route | Description | Auth requise |
|---|---|---|---|
| `POST` | `/rag/ingest` | Ajouter un document à la base de connaissances | Oui (enseignant) |
| `POST` | `/rag/generate` | Générer une recommandation pédagogique | Oui |
| `GET` | `/rag/recommendations/{session_id}` | Récupérer les recommandations d'une séance | Oui (enseignant) |

---

## Format de réponse standard (Cas d'Erreur)

En cas d'erreur, l'API FastAPI renvoie les messages standardisés suivants :

```json
{
  "detail": "Jeton de sécurité invalide ou expiré"
}
```

## Codes HTTP Standardisés

| Code HTTP | Type | Signification |
|---|---|---|
| 200 | Succès | Requête traitée avec succès (ex: profil récupéré, login réussi) |
| 201 | Succès | Ressource créée avec succès (ex: inscription, création de séance) |
| 204 | Succès | Requête traitée mais pas de contenu à renvoyer (ex: suppression d'embedding) |
| 400 | Erreur Client | Requête malformée ou règle métier non respectée |
| 401 | Erreur Client | Non authentifié (token manquant ou invalide) |
| 403 | Erreur Client | Droits insuffisants (ex: étudiant accédant à une route enseignant) |
| 404 | Erreur Client | Ressource introuvable (ex: séance inexistante) |
| 422 | Erreur Client | Payload invalide (validation Pydantic échouée : champs manquants/incorrects) |
| 500 | Erreur Serveur | Erreur interne inattendue du serveur |

