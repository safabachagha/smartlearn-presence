# Prise en main — SmartLearn-Presence

Ce guide s'adresse à toute personne qui lance l'application pour la première fois, qu'il s'agisse d'un administrateur, d'un enseignant ou d'un étudiant.

---

## Lancer l'application (3 terminaux)

SmartLearn-Presence nécessite trois services qui doivent tous être démarrés avant d'ouvrir le navigateur.

### Terminal 1 — Microservice IA (Vision & Engagement)

```bash
.\venv\Scripts\Activate
pip install -r requirements.txt
python scripts/download_models.py    # une seule fois — télécharge les modèles IA
python -m uvicorn ai_engine.api:app --host 0.0.0.0 --port 8001 --reload
```

Quand vous voyez `Modèles prêts — Service opérationnel`, le microservice est prêt.

### Terminal 2 — Backend principal

```bash
.\venv\Scripts\Activate
python -m uvicorn backend.app:app --host 0.0.0.0 --port 8000 --reload
```

Quand vous voyez `Application startup complete`, le backend est prêt.

### Terminal 3 — Interface web (Frontend)

```bash
cd frontend
npm run dev
```

L'application est accessible sur **http://localhost:5173**

---

## Première connexion

Ouvrir **http://localhost:5173** dans un navigateur web (Chrome ou Firefox recommandés).

Un compte administrateur par défaut est créé automatiquement au premier démarrage :

| Champ | Valeur |
|---|---|
| Email | `admin@esprit.tn` (ou `DEFAULT_ADMIN_EMAIL` dans `.env`) |
| Mot de passe | Défini via `DEFAULT_ADMIN_PASSWORD` dans `.env` |

> Changez ce mot de passe immédiatement après la première connexion via **Profil → Changer le mot de passe**.

---

## Redirection automatique par rôle

Après connexion, chaque rôle est redirigé vers son espace dédié :

| Rôle | Page d'accueil |
|---|---|
| `admin` | Tableau de bord d'administration (`/admin`) |
| `teacher` | Tableau de bord enseignant (`/tableau-de-bord`) |
| `student` | Espace étudiant (`/espace-etudiant`) |

---

## Créer les premiers comptes

L'administrateur doit créer les comptes enseignants et importer les étudiants avant que la plateforme puisse être utilisée en cours.

Ordre recommandé pour démarrer :

1. Se connecter en tant qu'**admin**.
2. Aller dans **Administration → Structure des Classes** et créer les classes.
3. Aller dans **Administration → Gestion des Cours** et créer les cours.
4. Aller dans **Administration → Gestion des Comptes** et créer les comptes enseignants.
5. Dans la structure des classes, utiliser **Importer CSV** pour ajouter les étudiants d'une promotion.

Pour le détail de chaque étape, consulter le [Guide Administrateur](./guide_admin.md).

---

## Réinitialiser son mot de passe

Sur la page de connexion, cliquer sur **"Mot de passe oublié ?"**, saisir votre adresse email et suivre les instructions reçues par email.

Si le service email n'est pas configuré dans l'environnement, le lien de réinitialisation s'affiche directement dans la console du Terminal 2.

---

## Navigation générale

L'interface est organisée autour d'une barre latérale (sidebar) à gauche et d'une barre supérieure (topbar) en haut.

La sidebar peut être **réduite** en cliquant sur la flèche à son bord droit — elle n'affiche alors que les icônes, libérant de l'espace sur l'écran.

Le bouton en haut à droite de la topbar permet de basculer entre le **mode clair** et le **mode sombre**.

Un raccourci clavier **Ctrl + K** ouvre la palette de commandes pour naviguer rapidement entre les pages.
