# Module 1 — Gestion des Utilisateurs & Authentification

## Vue d'ensemble

Ce module constitue le **socle de sécurité** de SmartLearn-Presence. Il prend en charge l'ensemble du cycle de vie des comptes utilisateurs, l'authentification par JWT, et la protection des données biométriques conformément au RGPD.

Trois rôles coexistent dans le système :

| Rôle      | Accès                                         | Particularités                                                  |
|-----------|-----------------------------------------------|-----------------------------------------------------------------|
| `admin`   | Toutes les routes                             | Créé automatiquement au démarrage si absent                     |
| `teacher` | Gestion des séances, classes, présences       | Ne peut pas s'inscrire via `/register`                          |
| `student` | Participation aux séances, engagement         | Doit donner son consentement RGPD pour la reconnaissance faciale|

---

## Structure des fichiers

```
backend/
├── app.py                        # Point d'entrée — création tables + compte admin par défaut
├── config/
│   ├── database.py               # Engine SQLAlchemy + SessionLocal + Base ORM
│   ├── security.py               # bcrypt (hachage/vérification) + génération JWT
│   └── crypto.py                 # Chiffrement AES-256-GCM des embeddings faciaux
├── models/
│   └── user.py                   # Modèle ORM — table PostgreSQL 'users'
└── auth/
    ├── routes.py                 # 11 endpoints REST sous /api/v1/auth/
    ├── crud.py                   # Toutes les requêtes SQL (aucune logique dans les routes)
    ├── schemas.py                # Schémas Pydantic (validation entrée / formatage sortie)
    ├── dependencies.py           # Guards JWT + contrôle d'accès par rôle (RBAC)
    └── email.py                  # Envoi SMTP du lien de réinitialisation de mot de passe
```

---

## Modèle de données — Table `users`

La table `users` stocke tous les profils de l'application, qu'il s'agisse d'administrateurs, d'enseignants ou d'étudiants.

| Colonne               | Type PostgreSQL  | Nullable | Description                                                           |
|-----------------------|------------------|:--------:|-----------------------------------------------------------------------|
| `id`                  | UUID             | Non      | Clé primaire générée automatiquement via `gen_random_uuid()`          |
| `email`               | VARCHAR(255)     | Non      | Adresse email unique, indexée                                         |
| `hashed_password`     | VARCHAR(255)     | Non      | Mot de passe haché avec bcrypt                                        |
| `full_name`           | VARCHAR(255)     | Non      | Nom complet de l'utilisateur                                          |
| `role`                | VARCHAR(20)      | Non      | `admin`, `teacher` ou `student`                                       |
| `is_active`           | BOOLEAN          | Non      | Compte actif — `true` par défaut                                      |
| `consent_given`       | BOOLEAN          | Non      | Consentement RGPD à la reconnaissance faciale — `false` par défaut    |
| `consent_granted_at`  | TIMESTAMP        | Oui      | Horodatage de l'acceptation du consentement                           |
| `consent_revoked_at`  | TIMESTAMP        | Oui      | Horodatage de la révocation du consentement                           |
| `reset_token`         | VARCHAR(255)     | Oui      | Jeton temporaire pour la réinitialisation du mot de passe             |
| `photo_url`           | VARCHAR(255)     | Oui      | Chemin relatif vers la photo de profil `/data/avatars/{id}.jpg`       |
| `class_id`            | UUID (FK)        | Oui      | Classe d'appartenance — étudiants uniquement, `NULL` pour les autres  |
| `created_at`          | TIMESTAMP        | Non      | Date de création, initialisée par le serveur via `now()`              |

### Relations ORM

| Relation          | Cardinalité | Modèle cible    | Description                                                              |
|-------------------|-------------|-----------------|--------------------------------------------------------------------------|
| `face_embedding`  | 1 → 0..1    | `FaceEmbedding` | Embedding facial chiffré — uniquement pour les étudiants consentants     |
| `sessions`        | 1 → N       | `Session`       | Séances de cours créées et gérées par l'enseignant                       |
| `classes_taught`  | 1 → N       | `Class_`        | Classes dont l'enseignant est responsable                                |
| `courses_taught`  | 1 → N       | `Course`        | Cours assignés à l'enseignant                                            |
| `student_class`   | N → 1       | `Class_`        | Classe à laquelle l'étudiant est rattaché                                |

La suppression d'une classe positionne `class_id` à `NULL` grâce à `ON DELETE SET NULL`, préservant ainsi le compte de l'étudiant.

---

## Sécurité & Cryptographie

### Hachage des mots de passe avec bcrypt

Le module utilise **bcrypt** directement pour hacher les mots de passe. Un sel aléatoire est généré à chaque hachage, ce qui immunise le système contre les attaques par tables arc-en-ciel. Le mot de passe en clair n'est jamais persisté ni loggué.

```python
hashed = hash_password("MonMotDePasse")           # génère un sel + hashpw()
is_valid = verify_password("MonMotDePasse", hashed)  # bcrypt.checkpw()
```

### Authentification par jeton JWT

L'authentification repose sur des jetons JWT signés en HS256 via la bibliothèque `python-jose`. À chaque connexion réussie, un token est généré et renvoyé au client. Ce token doit ensuite être fourni dans l'en-tête `Authorization: Bearer` à chaque requête protégée.

Le payload du token contient :

```json
{
  "sub": "utilisateur@email.com",
  "role": "teacher",
  "exp": 1720000000
}
```

Les paramètres de configuration sont les suivants :

| Paramètre             | Variable d'environnement | Valeur par défaut                           |
|-----------------------|--------------------------|---------------------------------------------|
| Clé secrète           | `SECRET_KEY`             | Valeur de secours — à remplacer en prod     |
| Algorithme            | `ALGORITHM`              | `HS256`                                     |
| Durée de validité     | `JWT_EXPIRE_MINUTES`     | `30` minutes                                |

### Chiffrement AES-256-GCM des embeddings faciaux

Les vecteurs faciaux (512 valeurs float32) sont chiffrés avant toute écriture en base de données. Le mode GCM garantit à la fois la confidentialité et l'intégrité des données — toute altération du ciphertext est détectée à la décryption.

| Paramètre          | Valeur                                                                      |
|--------------------|-----------------------------------------------------------------------------|
| Algorithme         | AES-256-GCM                                                                 |
| Taille de la clé   | 32 octets (256 bits), encodée en Base64 dans la variable `ENCRYPTION_KEY`   |
| Nonce (IV)         | 12 octets générés aléatoirement à chaque chiffrement                        |
| Format de stockage | `[12 octets nonce] + [ciphertext + tag GCM]` dans une colonne `BYTEA`       |

---

## Connexion à la base de données

La connexion à PostgreSQL est gérée par SQLAlchemy. Trois éléments sont instanciés au démarrage :

- **`engine`** — moteur SQLAlchemy connecté à PostgreSQL via `DATABASE_URL`.
- **`SessionLocal`** — fabrique de sessions avec `autocommit=False` et `autoflush=False`.
- **`Base`** — classe de base partagée par tous les modèles ORM.

La dépendance `get_db()` fournit une session par requête HTTP et garantit sa fermeture même en cas d'exception :

```python
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

Au démarrage de l'application, `Base.metadata.create_all()` crée automatiquement toutes les tables. Si aucun compte `admin` n'existe, le compte `admin@esprit.tn` est créé automatiquement.

---

## Couche CRUD

Toutes les opérations sur la table `users` sont centralisées dans `backend/auth/crud.py`. Les routes n'exécutent aucune requête SQL directement.

| Fonction                    | Description                                                                                 |
|-----------------------------|---------------------------------------------------------------------------------------------|
| `get_user_by_email`         | Recherche insensible à la casse via `func.lower`. Chargement eager de `face_embedding`.     |
| `get_user_by_id`            | Recherche par UUID.                                                                         |
| `create_user`               | Hachage bcrypt du mot de passe puis insertion. `consent_given` est `False` par défaut.      |
| `update_user_consent`       | Met à jour le consentement RGPD. Supprime automatiquement l'embedding si `consent=False`.   |
| `update_user`               | Mise à jour dynamique — seuls les champs fournis dans le dictionnaire sont modifiés.        |
| `set_password_reset_token`  | Stocke le jeton temporaire de réinitialisation.                                             |
| `get_user_by_reset_token`   | Recherche un utilisateur par son jeton de réinitialisation.                                 |
| `reset_password`            | Hache et applique le nouveau mot de passe. Invalide le jeton en le passant à `None`.        |
| `change_user_password`      | Vérifie l'ancien mot de passe avant d'appliquer le nouveau. Retourne un booléen.            |

---

## Schémas Pydantic

Les schémas Pydantic définis dans `backend/auth/schemas.py` assurent la validation des données entrantes et le formatage des réponses sortantes.

| Schéma            | Sens     | Description                                                                    |
|-------------------|----------|--------------------------------------------------------------------------------|
| `UserCreate`      | Entrée   | Inscription : `email`, `password` (min. 8 car.), `full_name` (min. 2 car.), `role` |
| `UserResponse`    | Sortie   | Profil public sans mot de passe. Le champ `has_face` est calculé dynamiquement.|
| `Token`           | Sortie   | Jeton JWT retourné après connexion : `access_token` et `token_type`.           |
| `TokenData`       | Interne  | Payload décodé du JWT : `email` et `role`.                                     |
| `UserUpdate`      | Entrée   | Mise à jour partielle du profil : `full_name` et/ou `email` (optionnels).      |
| `ConsentUpdate`   | Entrée   | Mise à jour du consentement RGPD : `consent: bool`.                            |
| `ForgotPassword`  | Entrée   | Demande de réinitialisation : `email`.                                         |
| `ResetPassword`   | Entrée   | Finalisation du reset : `token` et `new_password` (min. 8 car.).               |
| `ChangePassword`  | Entrée   | Changement de mot de passe : `old_password` et `new_password` (min. 8 car.).   |

Le champ `has_face` du schéma `UserResponse` est calculé automatiquement via la surcharge de `model_validate` — il vaut `True` si la relation ORM `face_embedding` est non nulle.

---

## Contrôle d'accès par rôle (RBAC)

La dépendance `get_current_user` est injectée dans toutes les routes protégées. Elle extrait et valide le jeton JWT de l'en-tête HTTP, vérifie l'existence de l'utilisateur en base et contrôle que son compte est actif. En cas d'échec, elle lève une exception `401 Unauthorized`.

Trois dépendances de rôle sont construites par-dessus `get_current_user` :

| Dépendance             | Rôles autorisés      | Code retourné si accès refusé |
|------------------------|----------------------|-------------------------------|
| `get_current_teacher`  | `teacher`, `admin`   | `403 Forbidden`               |
| `get_current_student`  | `student`            | `403 Forbidden`               |
| `get_current_admin`    | `admin`              | `403 Forbidden`               |

---

## Endpoints REST

Tous les endpoints sont exposés sous le préfixe `/api/v1/auth`.

| Méthode  | Endpoint              | Auth requise | Rôle autorisé        | Description                                       |
|----------|-----------------------|:------------:|----------------------|---------------------------------------------------|
| `POST`   | `/register`           | Non          | Public               | Inscription d'un nouvel utilisateur               |
| `POST`   | `/login`              | Non          | Public               | Connexion — retourne un jeton JWT                 |
| `GET`    | `/me`                 | Oui          | Tous                 | Consulter son propre profil                       |
| `PATCH`  | `/me`                 | Oui          | Tous                 | Modifier son nom ou son adresse email             |
| `POST`   | `/consent`            | Oui          | `student`            | Accorder ou révoquer le consentement RGPD         |
| `POST`   | `/forgot-password`    | Non          | Public               | Demander un lien de réinitialisation par email    |
| `POST`   | `/reset-password`     | Non          | Public               | Valider le nouveau mot de passe via le jeton      |
| `POST`   | `/change-password`    | Oui          | Tous                 | Changer son mot de passe (ancien mot de passe requis) |
| `POST`   | `/avatar`             | Oui          | Tous                 | Uploader une photo de profil                      |
| `DELETE` | `/avatar`             | Oui          | Tous                 | Supprimer sa photo de profil                      |
| `GET`    | `/users`              | Oui          | `teacher`, `admin`   | Lister les utilisateurs avec filtre optionnel par rôle |

### POST /register

Inscrit un nouvel utilisateur. Seuls les rôles `teacher` et `student` sont acceptés — les comptes `admin` sont créés directement en base au démarrage.

Contrôles effectués avant création : validation du rôle, unicité de l'email (insensible à la casse), puis hachage bcrypt du mot de passe.

```json
// Corps de la requête
{
  "email": "dupont@esprit.tn",
  "password": "Secret123",
  "full_name": "Jean Dupont",
  "role": "teacher"
}

// Réponse 201 Created
{
  "id": "uuid-...",
  "email": "dupont@esprit.tn",
  "full_name": "Jean Dupont",
  "role": "teacher",
  "is_active": true,
  "consent_given": false,
  "has_face": false,
  "created_at": "2025-01-01T10:00:00"
}
```

### POST /login

Connexion standard OAuth2 `application/x-www-form-urlencoded`. Le champ `username` correspond à l'adresse email.

```json
// Réponse 200 OK
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

Retourne `401 Unauthorized` si l'email est inconnu ou le mot de passe incorrect.

### POST /consent

Permet à un étudiant d'accorder ou de révoquer son consentement RGPD à la reconnaissance faciale.

```json
{ "consent": false }
```

Si `consent` vaut `false`, l'embedding facial de l'étudiant est supprimé immédiatement et définitivement de la base de données. Un utilisateur non étudiant qui tente d'activer le consentement reçoit une erreur `400`.

### POST /forgot-password et POST /reset-password

La demande de réinitialisation génère un jeton cryptographique via `secrets.token_urlsafe(32)`, le stocke en base et déclenche l'envoi d'un email. La réponse est toujours `200 OK` avec un message générique, même si l'email n'existe pas — cela évite l'énumération de comptes.

La finalisation vérifie la validité du jeton, hache le nouveau mot de passe et invalide immédiatement le jeton en le passant à `None`.

### POST /avatar et DELETE /avatar

L'upload sauvegarde le fichier sous `data/avatars/{user_id}.jpg` et met à jour le champ `photo_url`. La suppression retire le fichier du disque et remet `photo_url` à `null`.

### GET /users

Accessible uniquement aux `teacher` et `admin`. Retourne la liste des utilisateurs triés par nom, avec filtrage optionnel via le paramètre `?role=student`.

---

## Service d'envoi d'email

Le service SMTP défini dans `backend/auth/email.py` fonctionne en deux modes selon la configuration disponible :

| Mode          | Condition                                       | Comportement                                       |
|---------------|-------------------------------------------------|----------------------------------------------------|
| Production    | Variables SMTP complètes dans le `.env`         | Envoi réel — SSL sur port 465, STARTTLS sinon      |
| Simulation    | Variables SMTP absentes ou connexion échouée    | Affichage du lien de reset dans la console         |

Le fallback en simulation garantit que le système ne bloque jamais même en absence de configuration SMTP.

---

## Conformité RGPD

| Mesure                            | Implémentation                                                                    |
|-----------------------------------|-----------------------------------------------------------------------------------|
| Consentement explicite            | `consent_given = False` par défaut à l'inscription                                |
| Horodatage du consentement        | Colonnes `consent_granted_at` et `consent_revoked_at`                             |
| Droit à l'effacement              | Suppression automatique de `face_embedding` lors de la révocation du consentement |
| Chiffrement des données biométriques | AES-256-GCM sur les embeddings faciaux — jamais stockés en clair               |
| Minimisation des données          | `photo_url` et `face_embedding` sont entièrement optionnels                       |
| Sécurité des mots de passe        | Hachage bcrypt avec sel aléatoire — jamais stockés ni loggués en clair            |
| Protection contre l'énumération   | `/forgot-password` retourne toujours `200 OK` quel que soit l'email fourni        |

---

## Variables d'environnement

| Variable           | Obligatoire | Description                                                              |
|--------------------|:-----------:|--------------------------------------------------------------------------|
| `DATABASE_URL`     | Oui         | URL de connexion PostgreSQL                                              |
| `SECRET_KEY`       | Oui         | Clé secrète pour signer les jetons JWT — ne jamais exposer en production |
| `ENCRYPTION_KEY`   | Oui         | Clé AES-256 encodée en Base64 — doit décoder en exactement 32 octets    |
| `ALGORITHM`        | Non         | Algorithme JWT (défaut : `HS256`)                                        |
| `JWT_EXPIRE_MINUTES` | Non       | Durée de validité du token en minutes (défaut : `30`)                    |
| `SMTP_HOST`        | Non         | Hôte du serveur SMTP                                                     |
| `SMTP_PORT`        | Non         | Port SMTP — `465` pour SSL, `587` pour STARTTLS                          |
| `SMTP_USERNAME`    | Non         | Identifiant de connexion SMTP                                            |
| `SMTP_PASSWORD`    | Non         | Mot de passe SMTP                                                        |

Sans `DATABASE_URL`, `SECRET_KEY` ou `ENCRYPTION_KEY`, l'application refuse de démarrer. Sans variables SMTP, le service email bascule automatiquement en mode simulation console.


---

### 10. Améliorations de Sécurité & Robustesse Récentes

1. **Expiration et Nettoyage des Reset Tokens :**
   - La colonne `reset_token_expires_at` limite la validité d'un lien de réinitialisation de mot de passe à **30 minutes**.
   - Toute tentative d'utilisation d'un token expiré est rejetée et le token est purgé.
2. **Suppression de l'exposition du Reset Link HTTP :**
   - Le champ `dev_reset_link` a été supprimé des réponses HTTP de l'API. En environnement de développement sans serveur SMTP configuré, le lien est uniquement affiché dans les logs sécurisés du serveur.
3. **Validation Robuste des Mots de Passe & Emails :**
   - Validation de format via `EmailStr` de Pydantic.
   - Longueur minimale de 8 caractères pour les mots de passe.
4. **Validation Stricte des Uploads de Fichiers :**
   - *Avatars :* Contrôle strict du type MIME (`image/jpeg`, `image/png`, `image/webp`, `image/gif`) et limite de taille à 5 MB.
   - *Imports CSV d'étudiants :* Limite de taille à 2 MB et contrôle des colonnes requises (`full_name`, `email` ; `password` optionnel, assignation de classe via le paramètre d'URL `?class_id=`).
5. **CORS Dynamique & Configuration d'Environnement :**
   - Remplacement de `allow_origins=["*"]` par la variable d'environnement `CORS_ORIGINS`.
   - Utilisation de `FRONTEND_URL` dynamique pour construire les liens d'activation et de réinitialisation.
6. **Refresh Token JWT Automatique :**
   - Implémentation du endpoint `POST /api/v1/auth/refresh` et intégration dans le client frontend `api.js` avec intercepteur HTTP 401 pour renouveler la session sans déconnexion intempestive.
