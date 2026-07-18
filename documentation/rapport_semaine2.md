# 📋 Rapport Technique — Semaine 2
## Module : Gestion des Utilisateurs & Base de Données
### Projet : SmartLearn-Presence RAG
---

> Ce rapport explique en détail tout ce qui a été réalisé dans ce module.
> Chaque notion technique est expliquée simplement pour que vous puissiez la comprendre et la défendre devant vos encadrants.

---

## 1. 🎯 Objectif du Module

L'objectif de la Semaine 2 était de construire **la fondation complète** du projet :

> *Avant de pouvoir reconnaître des visages, analyser l'engagement des étudiants ou générer des recommandations pédagogiques, nous devons savoir **QUI utilise l'application** et **sécuriser les accès**.*

Concrètement, nous avons réalisé trois grandes choses :
1. Créer et structurer la **base de données** du projet (où toutes les données sont stockées)
2. Implémenter le **système d'authentification** (comment les utilisateurs s'inscrivent et se connectent de manière sécurisée)
3. Développer les **fonctionnalités de gestion des séances** (création, lancement, arrêt, historique)

---

## 2. 🧱 C'est quoi une Base de Données ? (Pour commencer)

Imaginez une grande **armoire à tiroirs** dans votre bureau.

- Chaque **tiroir** contient un type d'information différent (un tiroir pour les étudiants, un pour les enseignants, un pour les cours, etc.)
- Chaque **fiche** dans le tiroir représente un enregistrement (ex: la fiche de l'étudiant "Safa Bachagha")
- Pour trouver une fiche, on cherche par son numéro unique

Une **base de données relationnelle** (comme celle que nous utilisons) fonctionne exactement comme ça, mais de manière numérique, ultra-rapide et sécurisée. Elle peut contenir des millions de fiches et les retrouver en quelques millisecondes.

---

## 3. 🐘 Pourquoi PostgreSQL ?

Nous avions le choix entre plusieurs "marques" de bases de données. Voici pourquoi nous avons choisi **PostgreSQL** :

| Critère | SQLite (l'alternative simple) | PostgreSQL (notre choix) |
|---|---|---|
| **Performance** | Lent avec beaucoup de données | Très rapide, conçu pour la production |
| **Sécurité** | Minimale | Avancée (chiffrement, rôles d'accès) |
| **Données complexes** | Limité | Supporte JSON, UUID, données binaires (pour les embeddings) |
| **Standard en entreprise** | Non | ✅ Oui, utilisé par Instagram, Spotify, etc. |
| **Données biométriques (RGPD)** | Non recommandé | ✅ Adapté aux données sensibles |

> **Justification professionnelle** : Notre projet traite des données biométriques (visages des étudiants). La RGPD impose des standards de sécurité élevés. PostgreSQL est le standard de l'industrie pour ce type d'application.

---

## 4. 📊 Les 7 Tables de la Base de Données

Nous avons créé **7 "tiroirs"** (tables) dans notre base de données `smartlearn`. Voici à quoi sert chacun :

### 🟦 Table 1 : `users` — Le registre des utilisateurs

C'est le tiroir le plus important. Il contient la fiche de chaque personne utilisant l'application.

| Colonne | Type | Ce que ça stocke |
|---|---|---|
| `id` | UUID | Un numéro d'identité unique (ex: `6847b018-5ed9...`) |
| `email` | Texte | L'adresse email (sert de nom d'utilisateur) |
| `hashed_password` | Texte | Le mot de passe **haché** (sécurisé, jamais en clair) |
| `full_name` | Texte | Le prénom et nom complet |
| `role` | Texte | `teacher` (enseignant) ou `student` (étudiant) |
| `is_active` | Vrai/Faux | Le compte est-il actif ? |
| `consent_given` | Vrai/Faux | A-t-il accepté la reconnaissance faciale ? (RGPD) |
| `created_at` | Date/Heure | Quand le compte a été créé |

---

### 🔴 Table 2 : `face_embeddings` — Les données biométriques

Ce tiroir contient les "empreintes mathématiques" des visages des étudiants.

> **Pourquoi un tiroir séparé ?** Parce que la loi RGPD l'impose ! Les données biométriques (visage, empreinte, ADN) sont des données ultra-sensibles. En les isolant dans une table séparée, si un pirate informatique vole les données d'un utilisateur normal, il n'accède PAS à son empreinte faciale. C'est une mesure de protection par architecture.

| Colonne | Ce que ça stocke |
|---|---|
| `user_id` | Le lien vers le compte étudiant correspondant |
| `embedding_encrypted` | L'empreinte du visage **chiffrée** en AES-256 |

---

### 🟨 Table 3 : `sessions` — Les séances de cours

Chaque cours créé par un enseignant est une ligne dans ce tiroir.

| Colonne | Ce que ça stocke |
|---|---|
| `teacher_id` | L'identifiant de l'enseignant qui a créé le cours |
| `title` | Le nom du cours (ex: "Cours IA - Semaine 3") |
| `status` | `pending` → `active` → `ended` |
| `started_at` | Heure exacte du lancement |
| `ended_at` | Heure exacte de la fin |

---

### 🟩 Table 4 : `attendances` — Les présences

Pour chaque étudiant détecté pendant un cours, une ligne est ajoutée ici automatiquement par la caméra (Semaine 3).

---

### Tables 5, 6, 7 : `engagement_records`, `engagement_alerts`, `recommendations`

Ces tables seront remplies par l'IA dans les semaines suivantes. Elles stockeront les scores d'attention, les alertes de décrochage et les recommandations pédagogiques.

> **Décision professionnelle** : Nous avons créé ces tables dès maintenant (même si elles sont vides) car en entreprise, on conçoit toute l'architecture avant de commencer à coder. Cela évite de tout refaire plus tard.

---

## 5. 🔑 C'est quoi l'Authentification ?

L'authentification, c'est répondre à la question : **"Qui es-tu vraiment ?"**

Sur internet, n'importe qui peut envoyer une requête à notre serveur en prétendant être un enseignant. Il faut donc un système pour **vérifier l'identité** de chaque personne avant de lui donner accès aux fonctionnalités de l'application.

Notre système fonctionne en **3 étapes** :

```
Étape 1 : INSCRIPTION (une seule fois)
L'utilisateur crée son compte avec email + mot de passe
     ↓
Étape 2 : CONNEXION (à chaque session)
L'utilisateur prouve son identité → il reçoit un BADGE TEMPORAIRE (JWT)
     ↓  
Étape 3 : ACCÈS SÉCURISÉ (à chaque action)
L'utilisateur montre son BADGE avant chaque action protégée
```

---

## 6. 🔐 C'est quoi bcrypt ? (Le hachage de mot de passe)

Voici le problème : si nous stockons les mots de passe en clair dans la base de données, et qu'un pirate y accède, il connaîtra tous les mots de passe.

**La solution : le hachage**

`bcrypt` est un algorithme qui transforme un mot de passe en une suite de caractères incompréhensibles et **irréversible** :

```
Mot de passe original :   MonMotDePasse123
                              ↓ bcrypt
Mot de passe haché :      $2b$12$xK9jLmNpQrStUvWxYzAbCdEfGhIjKlMnOpQrStUvWx
```

> **Propriétés importantes de bcrypt :**
> - **Irréversible** : Impossible de retrouver `MonMotDePasse123` à partir du hash
> - **Unique** : Deux hachages du même mot de passe donnent toujours un résultat différent (grâce au "sel")
> - **Standard de l'industrie** : Utilisé par Facebook, Twitter, GitHub, etc.

Quand l'utilisateur se connecte, bcrypt **compare** son mot de passe entré avec le hash stocké. Si ça correspond → connexion autorisée.

---

## 7. 🎫 C'est quoi un JWT ? (JSON Web Token)

**La question** : Une fois que l'utilisateur est connecté, comment l'API sait-il que chaque requête suivante vient bien de lui ?

**La solution : le JWT**

C'est exactement comme un **badge d'accès temporaire** dans une entreprise.

```
Analogie :
┌──────────────────────────────────────────┐
│ Badge d'accès SmartLearn                 │
│                                          │
│ Nom    : Bachagha Safa                   │
│ Rôle   : Enseignant                      │
│ Valide : jusqu'à 14h30 (30 minutes)      │
│ Signé  : Système de sécurité             │
└──────────────────────────────────────────┘
```

Le JWT est ce badge, mais sous forme numérique :
```
eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJzYWZhQGVzcHJpdC50biIsInJvbGUiOiJ0ZWFjaGVyIiwiZXhwIjoxNzIwNjAxMDAwfQ.SIGNATURE
```

Ce long texte contient 3 parties :
1. **En-tête** : L'algorithme utilisé (HS256)
2. **Payload** : Les informations (email, rôle, date d'expiration)
3. **Signature** : La preuve que le badge est authentique (non falsifié)

> **Pourquoi pas simplement utiliser email + mot de passe à chaque requête ?**
> Parce que ce serait comme retaper son code PIN à chaque porte dans un bâtiment. Le JWT est un badge : on s'identifie **une seule fois**, et ensuite on montre juste le badge.

---

## 8. 🛡️ C'est quoi la RGPD ? (et le consentement)

La **RGPD** (Règlement Général sur la Protection des Données) est une loi européenne qui protège la vie privée des citoyens.

Dans notre projet, nous capturons les **visages** des étudiants. C'est une donnée biométrique, la plus sensible qui existe. La loi dit clairement :

> *"Vous ne pouvez pas utiliser les données biométriques d'une personne sans son accord explicite et informé."*

**Ce que nous avons mis en place :**

1. Dans la table `users`, le champ `consent_given` est à `false` (Non) par défaut à l'inscription.
2. Un endpoint dédié `POST /api/v1/auth/consent` permet à l'étudiant d'activer (`true`) ou de désactiver (`false`) son consentement à tout moment.
3. **Si un étudiant révoque son consentement**, notre système supprime automatiquement son empreinte faciale de la base de données (conformité RGPD).
4. La table `face_embeddings` est **physiquement séparée** de la table `users` : c'est une exigence de **Privacy by Design** (principe de la RGPD).

---

## 9. 📖 C'est quoi Swagger UI ?

Swagger est une **documentation interactive automatique** de notre API.

Quand on code un backend, on a des "portes d'entrée" (appelées **endpoints**) vers lesquelles les applications envoient des requêtes. Swagger génère automatiquement une page web qui liste toutes ces portes, les explique, et vous permet de les **tester en direct**.

Notre API est accessible sur : `http://localhost:8000/docs`

---

## 10. 🏗️ C'est quoi le CRUD ?

CRUD est un acronyme qui désigne les **4 opérations fondamentales** sur une base de données :

| Lettre | Opération | Exemple dans notre projet |
|---|---|---|
| **C** | **Create** (Créer) | Inscrire un nouvel utilisateur |
| **R** | **Read** (Lire) | Consulter son profil (`/me`) |
| **U** | **Update** (Modifier) | Mettre à jour le consentement RGPD |
| **D** | **Delete** (Supprimer) | Supprimer l'empreinte faciale si consentement révoqué |

---

## 11. 📁 La Structure du Code — Explication

```
backend/
├── app.py                    ← Le point d'entrée : démarre toute l'application
│
├── config/
│   ├── database.py           ← Comment se connecter à PostgreSQL
│   └── security.py           ← bcrypt (mots de passe) + JWT (tokens)
│
├── models/
│   ├── user.py               ← La "fiche" d'un utilisateur (SQLAlchemy)
│   ├── face_embedding.py     ← La "fiche" d'une empreinte faciale
│   └── session.py            ← La "fiche" d'une séance de cours
│
├── auth/                     ← Tout ce qui concerne les utilisateurs
│   ├── schemas.py            ← Règles de validation des données entrantes
│   ├── crud.py               ← Les 4 opérations (Create, Read, Update, Delete)
│   ├── routes.py             ← Les "portes d'entrée" de l'API (register, login, me, consent)
│   └── dependencies.py       ← Les gardiens : "Es-tu enseignant ?" "Es-tu étudiant ?"
│
└── sessions/                 ← Tout ce qui concerne les séances de cours
    ├── schemas.py            ← Règles de validation des données de séance
    ├── crud.py               ← Créer, lancer, arrêter, consulter les séances
    └── routes.py             ← Les "portes d'entrée" de l'API pour les séances
```

---

## 12. 🔒 Comment fonctionne la sécurité par rôles ?

Notre système distingue deux types d'utilisateurs :

- **Enseignants** : Eux seuls peuvent créer, démarrer et arrêter les séances (`POST /sessions`, `PATCH /sessions/{id}/start`).
- **Étudiants** : Eux seuls peuvent voir les séances actives et gérer leur consentement RGPD.

Si un étudiant essaie d'accéder à une route enseignant → `403 Forbidden` (Accès Interdit).  
Si quelqu'un essaie d'accéder sans token → `401 Unauthorized` (Non Autorisé).

---

## 13. 🎬 Le Scénario de Démonstration (Swagger + DBeaver)

### 🟦 Scénario A : L'Enseignant

1. **Inscription** : L'enseignant s'inscrit (`POST /api/v1/auth/register`). Une ligne apparaît dans la table `users` de DBeaver.
2. **Connexion** : Il se connecte (`POST /api/v1/auth/login`) et s'authentifie dans Swagger.
3. **Création** : Il crée une séance (`POST /api/v1/sessions/`). La séance apparaît avec le statut `pending` dans la table `sessions` de DBeaver.
4. **Lancement** : Il lance la séance (`PATCH /api/v1/sessions/{id}/start`). Le statut passe à `active` et l'heure de début s'enregistre.
5. **Arrêt** : En fin de cours, il l'arrête (`PATCH /api/v1/sessions/{id}/end`). Le statut passe à `ended`.

### 🟩 Scénario B : L'Étudiant

1. **Inscription & Connexion** (mêmes étapes avec le rôle `student`).
2. **Consentement** : Il accepte la reconnaissance faciale (`POST /auth/consent`). Dans DBeaver, la case `consent_given` passe de `false` à `true`.
3. **Recherche de cours** : Il consulte la liste des cours en cours (`GET /sessions/active/all`) et voit la séance de son enseignant.

---

## 14. 🧪 Optimisation & Tests (Pytest)

Pour valider de manière professionnelle la stabilité et la sécurité de notre module d'authentification, nous avons mis en place des **tests unitaires et d'intégration** automatisés avec le framework **`pytest`**.

### A. Pourquoi écrire des tests automatisés ?
* **Non-régression** : S'assurer que les futurs développements (ex: reconnaissance faciale, RAG) ne casseront pas le système d'authentification existant.
* **Sécurité** : Valider les cas d'erreur de manière exhaustive (ex: mot de passe incorrect, doublons d'email, profil privé).
* **Isolation** : Les tests utilisent une base de données **SQLite en mémoire (`:memory:`) temporaire**. Ainsi, l'exécution des tests ne pollue pas et n'efface pas les données réelles de PostgreSQL.

### B. Les scénarios testés (`tests/test_auth/test_auth_api.py`)
1. **Création de compte réussie** (`test_register_user_success`) : Vérifie qu'un étudiant est créé correctement (code HTTP 201).
2. **Rejet des emails en doublon** (`test_register_user_duplicate_email`) : Vérifie que l'API renvoie une erreur 400 si l'email existe déjà en base.
3. **Connexion réussie** (`test_login_success`) : Valide les identifiants et vérifie qu'un jeton JWT valide (type Bearer) est généré (code HTTP 200).
4. **Rejet des mauvaises connexions** (`test_login_wrong_credentials`) : Tente une connexion avec un mauvais mot de passe et s'assure du rejet (code HTTP 401).
5. **Protection du profil** (`test_get_profile_me`) : Vérifie qu'un utilisateur muni d'un jeton JWT valide peut récupérer ses informations personnelles.

### C. Comment exécuter les tests ?
Les tests se lancent en une seule commande dans le terminal (environnement virtuel activé) :
```bash
pytest tests/test_auth/
```

