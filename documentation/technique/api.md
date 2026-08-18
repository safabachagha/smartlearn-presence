# API REST — Référence complète

Toutes les routes du backend principal sont préfixées par `/api/v1`.

Le microservice AI Engine (port 8001) expose ses propres endpoints documentés dans [`reconnaissance_faciale.md`](./reconnaissance_faciale.md) et [`analyse_engagement.md`](./analyse_engagement.md).

---

## Format de réponse standard (Erreurs)

```json
{ "detail": "Message d'erreur explicite" }
```

| Code HTTP | Signification |
|---|---|
| `400` | Données invalides ou contrainte métier violée |
| `401` | Non authentifié ou reconnaissance faciale échouée |
| `403` | Accès refusé — rôle insuffisant ou consentement RGPD manquant |
| `404` | Ressource introuvable |
| `409` | Conflit — doublon, étudiant déjà présent |
| `413` | Fichier trop volumineux (limite 50 Mo) |
| `415` | Format de fichier non supporté |
| `503` | Service IA indisponible |

---

## Auth — Authentification & Gestion des comptes

| Méthode | Route | Auth | Rôle | Description |
|---|---|:---:|:---:|---|
| `POST` | `/auth/register` | Non | Public | Inscription (`teacher` ou `student` uniquement) |
| `POST` | `/auth/login` | Non | Public | Connexion OAuth2 — retourne un JWT |
| `GET` | `/auth/me` | Oui | Tous | Profil de l'utilisateur connecté |
| `PATCH` | `/auth/me` | Oui | Tous | Modifier son nom ou adresse email |
| `POST` | `/auth/consent` | Oui | `student` | Accorder ou révoquer le consentement RGPD |
| `POST` | `/auth/forgot-password` | Non | Public | Demander un lien de réinitialisation |
| `POST` | `/auth/reset-password` | Non | Public | Valider le nouveau mot de passe via token |
| `POST` | `/auth/change-password` | Oui | Tous | Changer son mot de passe (ancien requis) |
| `POST` | `/auth/avatar` | Oui | Tous | Uploader une photo de profil |
| `DELETE` | `/auth/avatar` | Oui | Tous | Supprimer sa photo de profil |
| `GET` | `/auth/users` | Oui | `teacher`, `admin` | Lister les utilisateurs (filtre `?role=`) |

### POST /auth/register

```json
// Corps
{ "email": "dupont@esprit.tn", "password": "Secret123", "full_name": "Jean Dupont", "role": "teacher" }

// Réponse 201
{ "id": "uuid-...", "email": "dupont@esprit.tn", "full_name": "Jean Dupont",
  "role": "teacher", "is_active": true, "consent_given": false, "has_face": false, "created_at": "..." }
```

### POST /auth/login

Utilise `application/x-www-form-urlencoded` (standard OAuth2). Le champ `username` correspond à l'email.

```json
// Réponse 200
{ "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...", "token_type": "bearer" }
```

---

## Vision — Reconnaissance faciale

| Méthode | Route | Auth | Rôle | Description |
|---|---|:---:|:---:|---|
| `POST` | `/vision/register-face` | Oui | `student` | Enrôlement facial — consentement RGPD requis |
| `DELETE` | `/vision/face` | Oui | `student` | Suppression RGPD de l'embedding facial |
| `GET` | `/vision/status` | Oui | Tous | Disponibilité du microservice AI Engine |

---

## Sessions — Gestion des séances

| Méthode | Route | Auth | Rôle | Description |
|---|---|:---:|:---:|---|
| `POST` | `/sessions/` | Oui | `teacher` | Créer une nouvelle séance |
| `PATCH` | `/sessions/{id}/start` | Oui | `teacher` | Lancer la séance (`pending` → `active`) |
| `PATCH` | `/sessions/{id}/end` | Oui | `teacher` | Terminer la séance + déclenchement Dual RAG automatique |
| `PATCH` | `/sessions/{id}/publish` | Oui | `teacher` | Publier/masquer les artefacts aux étudiants |
| `GET` | `/sessions/history` | Oui | `teacher` | Historique complet des séances |
| `GET` | `/sessions/{id}` | Oui | `teacher` | Détail d'une séance (présences + artefacts) |
| `GET` | `/sessions/active/all` | Oui | `student` | Liste des séances actuellement actives |
| `POST` | `/sessions/{id}/join` | Oui | `student` | Valider sa présence par reconnaissance faciale |
| `POST` | `/sessions/{id}/manual-attend` | Oui | `teacher` | Pointage manuel en mode dégradé |

### PATCH /sessions/{id}/publish

Chaque artefact est contrôlé indépendamment. Les champs non envoyés ne sont pas modifiés.

```json
// Corps
{ "pdf_published": true, "summary_published": true, "quiz_published": false }
```

### POST /sessions/{id}/join

```json
// Réponse 200
{
  "success": true,
  "message": "Présence validée avec succès ! (Score: 82.4% | Latence: 1.15s)",
  "detected_at": "2025-01-15T09:35:12",
  "latency": 1.15,
  "precision": 0.824
}
```

---

## Classes — Hiérarchie pédagogique

| Méthode | Route | Auth | Rôle | Description |
|---|---|:---:|:---:|---|
| `GET` | `/classes/` | Oui | `teacher`, `admin` | Lister les classes |
| `POST` | `/classes/` | Oui | `teacher`, `admin` | Créer une classe |
| `GET` | `/classes/{id}` | Oui | `teacher`, `admin` | Détail d'une classe (cours + étudiants) |
| `PATCH` | `/classes/{id}` | Oui | `teacher`, `admin` | Modifier nom ou niveau |
| `DELETE` | `/classes/{id}` | Oui | `teacher`, `admin` | Supprimer une classe |
| `GET` | `/classes/{id}/students` | Oui | `teacher` | Lister les étudiants d'une classe |
| `POST` | `/classes/{id}/students/{student_id}` | Oui | `teacher`, `admin` | Assigner un étudiant à une classe |
| `DELETE` | `/classes/{id}/students/{student_id}` | Oui | `teacher`, `admin` | Retirer un étudiant d'une classe |

---

## Cours

| Méthode | Route | Auth | Rôle | Description |
|---|---|:---:|:---:|---|
| `GET` | `/courses/` | Oui | `teacher` | Lister les cours (filtre optionnel `?class_id=`) |
| `POST` | `/courses/` | Oui | `teacher`, `admin` | Créer un cours |
| `GET` | `/courses/{id}` | Oui | `teacher` | Détail d'un cours |
| `PATCH` | `/courses/{id}` | Oui | `teacher`, `admin` | Modifier le titre |
| `DELETE` | `/courses/{id}` | Oui | `teacher`, `admin` | Supprimer un cours |
| `GET` | `/courses/{id}/sessions` | Oui | `teacher` | Lister les séances d'un cours |

---

## Engagement — Analyse d'attention

| Méthode | Route | Auth | Rôle | Description |
|---|---|:---:|:---:|---|
| `POST` | `/engagement/frame` | Oui | `student` | Soumettre une frame webcam — pipeline complet |
| `POST` | `/engagement/record` | Oui | `student` | Enregistrement direct sans traitement IA (tests) |
| `GET` | `/engagement/session/{id}/stats` | Oui | Tous | KPI globaux de la séance |
| `GET` | `/engagement/session/{id}/timeline` | Oui | Tous | Courbe temporelle minute par minute |
| `GET` | `/engagement/session/{id}/alerts` | Oui | Tous | Alertes d'attention de la séance |
| `GET` | `/engagement/me` | Oui | `student` | Synthèse d'engagement de l'étudiant connecté |
| `GET` | `/engagement/class` | Oui | `teacher` | Synthèse globale de la classe |

### GET /engagement/session/{id}/stats

```json
{
  "global_engagement_score": 69.3,
  "presence_rate": 87.2,
  "gaze_focused_rate": 74.1,
  "positive_expression_rate": 61.3,
  "sample_count": 142,
  "active_alerts_count": 2,
  "status": "Bon",
  "student_scores": [
    { "student_id": "uuid-...", "name": "Ali Ben Ali", "score": 81.2 }
  ]
}
```

---

## RAG — Génération de contenu pédagogique

| Méthode | Route | Auth | Rôle | Description |
|---|---|:---:|:---:|---|
| `POST` | `/rag/ingest` | Oui | `teacher` | Upload + ingestion d'un support de cours (PDF/PPTX/DOCX/TXT, max 50 Mo) |
| `POST` | `/rag/summary` | Oui | `teacher` | Générer et persister le résumé du cours |
| `POST` | `/rag/quiz` | Oui | `teacher` | Générer et persister le quiz QCM |
| `POST` | `/rag/recommendations` | Oui | `teacher` | Générer et persister les recommandations pédagogiques |
| `POST` | `/rag/ask` | Oui | Tous | Assistant pédagogique interactif (question libre) |
| `GET` | `/rag/session/{id}/saved` | Oui | Tous | Récupérer les artefacts RAG sauvegardés |
| `DELETE` | `/rag/session/{id}` | Oui | `teacher` | Nettoyage RGPD des chunks ChromaDB et PostgreSQL |
| `GET` | `/rag/status` | Oui | Tous | Statut ChromaDB + LLM |

### Déclenchement automatique en fin de séance

Quand l'enseignant clique "Terminer la séance" (`PATCH /sessions/{id}/end`), le backend déclenche automatiquement le Dual RAG :

1. **RAG Cours** — résumé + quiz QCM depuis le support de cours indexé (si un PDF existe).
2. **RAG Recommandations** — stratégies pédagogiques depuis les stats d'engagement + base KB.

Tous les artefacts sont persistés dans la table `recommendations`. Les drapeaux de publication restent à `false` — l'enseignant publie manuellement.

---

## Espace Étudiant

| Méthode | Route | Auth | Rôle | Description |
|---|---|:---:|:---:|---|
| `GET` | `/student/courses` | Oui | `student` | Cours accessibles via la classe de l'étudiant |
| `GET` | `/student/sessions` | Oui | `student` | Toutes les séances de ses cours |
| `GET` | `/student/sessions/{id}` | Oui | `student` | Détail d'une séance (artefacts publiés + engagement personnel) |

L'endpoint `/student/sessions/{id}` respecte les drapeaux de publication. Un artefact non publié retourne `null`. Les recommandations pédagogiques ne sont jamais transmises aux étudiants.

---

## Quiz — Soumissions

| Méthode | Route | Auth | Rôle | Description |
|---|---|:---:|:---:|---|
| `POST` | `/quiz/submit` | Oui | `student` | Soumettre ses réponses au quiz |
| `GET` | `/quiz/{session_id}/submissions` | Oui | `teacher` | Résultats de tous les étudiants |
| `GET` | `/quiz/{session_id}/my-submission` | Oui | `student` | Résultat personnel (score, rang, horodatage) |

### POST /quiz/submit

```json
// Corps
{ "session_id": "uuid-...", "answers": { "0": 2, "1": 0, "2": 3 } }

// Réponse 200
{ "score": 7, "total": 10, "score_pct": 70, "rank": 3, "submitted_at": "2025-01-15T10:15:00", "message": "Quiz soumis ! 7/10" }
```

---

## Administration Scolarité

| Méthode | Route | Auth | Rôle | Description |
|---|---|:---:|:---:|---|
| `GET` | `/admin/stats` | Oui | `admin` | KPIs globaux de l'établissement |
| `GET` | `/admin/users` | Oui | `admin` | Lister tous les utilisateurs (filtres `role`, `search`) |
| `POST` | `/admin/users` | Oui | `admin` | Créer un compte (tous rôles) |
| `POST` | `/admin/import-csv` | Oui | `admin` | Importer une promotion en masse via CSV |

### GET /admin/stats

```json
{
  "total_users": 145,
  "total_students": 130,
  "total_teachers": 14,
  "total_classes": 8,
  "total_courses": 22,
  "total_sessions": 47,
  "active_sessions": 2
}
```

### POST /admin/import-csv

Format CSV attendu :

```
full_name,email
Ahmed Ben Ali,ahmed.benali@esprit.tn
Oumayma Jouini,oumayma.jouini@esprit.tn
```

Paramètre optionnel `?class_id=uuid` pour assigner directement les étudiants à une classe.

```json
// Réponse 200
{ "success_count": 43, "error_count": 2, "errors": ["ligne 12 : email invalide"] }
```

---

## Présences

| Méthode | Route | Auth | Rôle | Description |
|---|---|:---:|:---:|---|
| `GET` | `/attendance/me` | Oui | `student` | Liste de toutes les présences validées de l'étudiant connecté |

---

## Configuration

| Méthode | Route | Auth | Rôle | Description |
|---|---|:---:|:---:|---|
| `GET` | `/configs` | Oui | `teacher` | Récupérer les paramètres de configuration |
| `PATCH` | `/configs` | Oui | `teacher` | Mettre à jour un ou plusieurs paramètres |


---

## 9. Endpoints Récents & Modules Complémentaires

### Module Authentification (Complément)
| Méthode | Endpoint | Description | Rôle requis |
|---|---|---|---|
| `POST` | `/api/v1/auth/refresh` | Rafraîchissement automatique du token d'accès JWT sans déconnexion | Authentifié (Refresh Token) |

### Module Notifications
| Méthode | Endpoint | Description | Rôle requis |
|---|---|---|---|
| `GET` | `/api/v1/notifications` | Récupère la liste des notifications de l'utilisateur connecté | Tous |
| `PATCH` | `/api/v1/notifications/{id}/read` | Marque une notification spécifique comme lue | Propriétaire |
| `PATCH` | `/api/v1/notifications/read-all` | Marque toutes les notifications de l'utilisateur comme lues | Tous |

### Module Réclamations (Claims)
| Méthode | Endpoint | Description | Rôle requis |
|---|---|---|---|
| `POST` | `/api/v1/claims` | Création et envoi d'une réclamation avec ciblage du rôle et destinataire | Tous |
| `GET` | `/api/v1/claims/my` | Récupère la liste des réclamations émises par l'utilisateur connecté | Tous |
| `GET` | `/api/v1/claims/teacher` | Récupère les réclamations destinées à l'enseignant connecté | Enseignant |
| `GET` | `/api/v1/claims/all` | Récupère l'ensemble des réclamations du système | Admin |
| `PATCH` | `/api/v1/claims/{id}/resolve` | Résout ou rejette une réclamation avec une note explicative | Enseignant, Admin |

### Module Quiz & Évaluations
| Méthode | Endpoint | Description | Rôle requis |
|---|---|---|---|
| `POST` | `/api/v1/rag/quiz` | Génération d'un Quiz QCM de 10 questions via Google Gemini | Enseignant |
| `POST` | `/api/v1/quiz/{session_id}/submit` | Soumission des réponses du Quiz par l'étudiant et calcul du score/rang | Étudiant |
| `GET` | `/api/v1/quiz/{session_id}/submissions` | Liste des soumissions et résultats des étudiants pour une séance | Enseignant |
| `GET` | `/api/v1/quiz/{session_id}/my-submission` | Consultation du score et du rang personnel au Quiz | Étudiant |
