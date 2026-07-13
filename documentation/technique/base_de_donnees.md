# Base de données

Deux systèmes de stockage complémentaires :
- **PostgreSQL 14+** pour les données relationnelles (utilisateurs, séances, présences, alertes, recommandations). PostgreSQL est le SGBD retenu pour l'ensemble du projet (développement et production).
- **ChromaDB** pour le stockage vectoriel du pipeline RAG (voir [`architecture.md`](./architecture.md)).

![Diagramme de classes](./assets/diagramme_classes.png)

## Tables PostgreSQL

### `USERS`
Centralise étudiants et enseignants via l'attribut `role` (authentification et consentement identiques pour les deux profils).

| Champ | Type | Description |
|---|---|---|
| `id` | uuid | Identifiant unique |
| `role` | string | `student` ou `teacher` |
| `full_name` | string | Nom complet |
| `email` | string | Adresse email |
| `consent_given` | boolean | Consentement RGPD à la reconnaissance faciale |
| `created_at` | timestamp | Date de création du compte |

**Méthodes** : `Inscrire()`, `Connecter()`, `ModifierProfil()`, `DonnerConsentement()`

### `FACE_EMBEDDINGS`
Isolée de `USERS` avec une cardinalité **0..1** : un utilisateur peut exister sans avoir consenti à la reconnaissance faciale. Cette isolation permet d'appliquer un chiffrement et une politique de suppression spécifiques à cette seule table.

| Champ | Type | Description |
|---|---|---|
| `id` | uuid | Identifiant unique |
| `user_id` | uuid | Référence vers `USERS` |
| `embedding_encrypted` | bytea | Embedding facial chiffré (AES-256) |
| `created_at` | timestamp | Date d'enregistrement |

**Méthodes** : `GenererEmbedding()`, `ComparerEmbedding()`, `SupprimerEmbedding()`

### `SESSIONS`
Une séance de cours, enseignée par un `teacher_id`.

| Champ | Type | Description |
|---|---|---|
| `id` | uuid | Identifiant unique |
| `teacher_id` | uuid | Référence vers `USERS` (role=teacher) |
| `title` | string | Titre de la séance |
| `started_at` | timestamp | Début de séance |
| `ended_at` | timestamp | Fin de séance |
| `status` | string | Statut (en cours / terminée) |

**Méthodes** : `DemarrerSeance()`, `TerminerSeance()`, `ConsulterStatut()`

### `ATTENDANCES`
Une détection de présence pour un étudiant sur une séance donnée (0..* par séance et par étudiant).

| Champ | Type | Description |
|---|---|---|
| `id` | uuid | Identifiant unique |
| `session_id` | uuid | Référence vers `SESSIONS` |
| `student_id` | uuid | Référence vers `USERS` |
| `detected_at` | timestamp | Horodatage de détection |
| `presence_rate` | float | Taux de présence |
| `recognition_score` | float | Score de similarité (reconnaissance faciale) |

**Méthodes** : `EnregistrerPresence()`, `ConsulterTauxPresence()`

### `ENGAGEMENT_RECORDS`
Suivi temporel du score d'engagement d'un étudiant pendant une séance.

| Champ | Type | Description |
|---|---|---|
| `id` | uuid | Identifiant unique |
| `session_id` | uuid | Référence vers `SESSIONS` |
| `student_id` | uuid | Référence vers `USERS` |
| `recorded_at` | timestamp | Horodatage de mesure |
| `presence_score` | float | Sous-score de présence du visage |
| `gaze_score` | float | Sous-score de direction du regard |
| `expression_score` | float | Sous-score d'expression faciale |
| `engagement_score` | float | Score global pondéré |

**Méthodes** : `EnregistrerScore()`, `CalculerEngagement()`

### `ENGAGEMENT_ALERTS`
Une alerte de décrochage, déclenchée par une séance lorsque le score d'engagement chute sous le seuil critique.

| Champ | Type | Description |
|---|---|---|
| `id` | uuid | Identifiant unique |
| `session_id` | uuid | Référence vers `SESSIONS` |
| `triggered_at` | timestamp | Horodatage de déclenchement |
| `engagement_score` | float | Score ayant déclenché l'alerte |
| `resolved_at` | timestamp | Horodatage de résolution (nullable) |

**Méthodes** : `DeclencherAlerte()`, `ResoudreAlerte()`

### `RECOMMENDATIONS`
Recommandation pédagogique générée par le pipeline RAG en fin de séance, avec traçabilité des sources utilisées.

| Champ | Type | Description |
|---|---|---|
| `id` | uuid | Identifiant unique |
| `session_id` | uuid | Référence vers `SESSIONS` |
| `generated_at` | timestamp | Horodatage de génération |
| `content` | text | Contenu de la recommandation |
| `source_chunks` | jsonb | Passages de la base de connaissances utilisés comme contexte |

**Méthodes** : `GenererRecommandation()`, `ConsulterRecommandations()`

## Relations principales

| Relation | Cardinalité |
|---|---|
| `USERS` possède `FACE_EMBEDDINGS` | 1 → 0..1 |
| `USERS` (teacher) enseigne `SESSIONS` | 1 → 0..* |
| `USERS` (student) est détecté dans `ATTENDANCES` | 1 → 0..* |
| `SESSIONS` concerne `ATTENDANCES` | 1 → 0..* |
| `SESSIONS` déclenche `ENGAGEMENT_ALERTS` | 1 → 0..* |
| `SESSIONS` produit `RECOMMENDATIONS` | 1 → 0..* |
| `USERS`/`SESSIONS` génère `ENGAGEMENT_RECORDS` | 1 → 0..* |

> Niveau de modélisation logique : toutes les relations sont des associations simples, privilégiant la cardinalité et le sens de dépendance plutôt que des contraintes d'intégrité détaillées.

---
🚧 **TODO** — à compléter au fur et à mesure du développement :
- [ ] Script de migration (Alembic ou équivalent)
- [ ] Contraintes d'intégrité exactes (clés étrangères, index) une fois le schéma implémenté
- [ ] Collection(s) ChromaDB : nom, dimension des vecteurs, métadonnées associées
