# API — Endpoints backend

Toutes les routes de l'API sont prefixees par `/api/v1`.

---

## Service Auth (Authentification, Securite & Profil) [IMPLEMENTE]

| Methode | Route | Description | Auth requise |
|---|---|---|---|
| `POST` | `/auth/register` | Inscription (etudiant ou enseignant) | Non |
| `POST` | `/auth/login` | Connexion OAuth2 (renvoie token JWT) | Non |
| `POST` | `/auth/consent` | Accorder ou revoquer le consentement RGPD | Oui (Etudiant) |
| `GET` | `/auth/me` | Recuperer le profil de l'utilisateur connecte | Oui |
| `PATCH` | `/auth/me` | Mettre a jour le profil (nom, email, photo) | Oui |
| `POST` | `/auth/forgot-password` | Demander un lien de reinitialisation de mot de passe | Non |
| `POST` | `/auth/reset-password` | Valider le nouveau mot de passe avec le jeton | Non |
| `POST` | `/auth/change-password` | Changer le mot de passe (ancien + nouveau) | Oui |

### Formats des Payloads - Auth

#### Inscription (`POST /auth/register`)
```json
{
  "email": "nom.prenom@esprit.tn",
  "password": "mot_de_passe_securise",
  "full_name": "Nom Prenom",
  "role": "teacher"
}
```

Reponse (201) :
```json
{
  "id": "6847b018-5ed9-4fe0-9a03-d0470148e9a9",
  "email": "nom.prenom@esprit.tn",
  "full_name": "Nom Prenom",
  "role": "teacher",
  "is_active": true,
  "consent_given": false,
  "created_at": "2026-07-10T12:00:00Z"
}
```

#### Connexion (`POST /auth/login`)
- Requete : Form URL Encoded (`username` = email, `password`)
- Reponse : `{ "access_token": "eyJ...", "token_type": "bearer" }`

---

## Service Sessions (Gestion des Seances) [IMPLEMENTE]

| Methode | Route | Description | Auth requise |
|---|---|---|---|
| `POST` | `/sessions/` | Creer une nouvelle seance de cours | Oui (Enseignant) |
| `PATCH` | `/sessions/{session_id}/start` | Lancer une seance (pending -> active) | Oui (Enseignant) |
| `PATCH` | `/sessions/{session_id}/end` | Arreter une seance (active -> ended) | Oui (Enseignant) |
| `GET` | `/sessions/history` | Historique de toutes ses seances | Oui (Enseignant) |
| `GET` | `/sessions/{session_id}` | Consulter les details d'une seance | Oui (Enseignant) |
| `GET` | `/sessions/active/all` | Liste de toutes les seances en cours | Oui (Etudiant) |
| `POST` | `/sessions/{session_id}/join` | Valider sa presence (reconnaissance faciale) | Oui (Etudiant) |
| `POST` | `/sessions/{session_id}/manual-attend` | Pointage manuel mode degrade | **Oui (Enseignant)** |

### Details — `POST /sessions/{id}/join`

Permet a un etudiant de valider sa presence via reconnaissance faciale.

Requete : `multipart/form-data`, champ `file` (photo webcam JPEG)

Reponse (200) :
```json
{
  "success": true,
  "message": "Presence validee avec succes ! (Score: 82.4% | Latence: 1.15s)",
  "detected_at": "2026-07-22T11:43:00Z",
  "latency": 1.15,
  "precision": 0.824
}
```

Erreurs :
| Code | Cas |
|---|---|
| `400` | Aucune empreinte enregistree / aucun visage detecte |
| `401` | Reconnaissance echouee (score < seuil) |
| `403` | Consentement RGPD manquant |
| `409` | Presence deja enregistree pour cette seance |

### Details — `POST /sessions/{id}/manual-attend` (Mode degrade)

Permet a l'enseignant de valider manuellement la presence d'un etudiant quand le service Vision est indisponible.

Requete :
```json
{ "email": "etudiant@esprit.tn" }
```

Reponse (200) :
```json
{
  "success": true,
  "message": "Presence de Ahmed Ben Ali validee manuellement (mode degrade).",
  "mode": "degraded"
}
```

Erreurs : `404` (etudiant introuvable), `409` (deja present), `400` (seance non active)

---

## Service Vision (Reconnaissance Faciale) [IMPLEMENTE]

| Methode | Route | Description | Auth requise |
|---|---|---|---|
| `POST` | `/vision/register-face` | Enregistrer l'embedding facial | Oui (consentement requis) |
| `DELETE` | `/vision/face` | Supprimer l'embedding (droit a l'oubli RGPD) | Oui (Etudiant) |
| `GET` | `/vision/status` | Statut du microservice Vision (mode degrade) | Oui |

### Details — `GET /vision/status`

Reponse si service actif :
```json
{
  "vision_service_available": true,
  "mode": "normal",
  "message": "Service Vision operationnel."
}
```

Reponse si service indisponible :
```json
{
  "vision_service_available": false,
  "mode": "degraded",
  "message": "Service Vision indisponible - mode degrade actif."
}
```

---

## Service Engagement (Analyse & Alertes d'Attention) [IMPLEMENTE]

| Methode | Route | Description | Auth requise |
|---|---|---|---|
| `POST` | `/engagement/frame` | Transmettre une frame webcam pour analyse et suivi | Oui (Etudiant) |
| `GET` | `/engagement/session/{session_id}/stats` | Statistiques globales d'engagement de la séance | Oui (Enseignant) |
| `GET` | `/engagement/session/{session_id}/timeline` | Courbe temporelle minute par minute de la séance | Oui (Enseignant) |
| `GET` | `/engagement/session/{session_id}/alerts` | Alertes de baisse d'attention de la séance | Oui (Enseignant) |
| `GET` | `/engagement/me` | Synthèse individuelle d'engagement de l'étudiant | Oui (Etudiant) |
| `GET` | `/engagement/class` | Synthèse globale de la classe pour l'enseignant | Oui (Enseignant) |

---

## Service RAG [EN COURS]

| Methode | Route | Description | Auth requise |
|---|---|---|---|
| `POST` | `/rag/ingest` | Ajouter un document a la base de connaissances | Oui (enseignant) |
| `POST` | `/rag/generate` | Generer une recommandation pedagogique | Oui |
| `GET` | `/rag/recommendations/{session_id}` | Recuperer les recommandations d'une seance | Oui (enseignant) |

---

## Format de reponse standard (Cas d'Erreur)

```json
{
  "detail": "Jeton de securite invalide ou expire"
}
```
