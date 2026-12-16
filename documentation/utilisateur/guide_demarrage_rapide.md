# Démarrage rapide — SmartLearn-Presence

Ce guide vous permet de démarrer en moins de 5 minutes. Pour le détail de chaque étape, consulter le guide correspondant à votre rôle.

---

## Lancer l'application (à faire une seule fois par session)

Ouvrir **3 terminaux** dans le dossier du projet et exécuter dans cet ordre :

| Terminal | Commande | Prêt quand vous voyez |
|---|---|---|
| 1 — IA | `.\venv\Scripts\Activate` puis `python -m uvicorn ai_engine.api:app --host 0.0.0.0 --port 8001 --reload` | `Modèles prêts — Service opérationnel` |
| 2 — Backend | `.\venv\Scripts\Activate` puis `python -m uvicorn backend.app:app --host 0.0.0.0 --port 8000 --reload` | `Application startup complete` |
| 3 — Frontend | `cd frontend` puis `npm run dev` | `Local: http://localhost:5173` |

Ouvrir **http://localhost:5173** dans le navigateur.

> La première fois uniquement, ajouter `python scripts/download_models.py` dans le Terminal 1 avant de lancer uvicorn.

---

## En 5 étapes selon votre rôle

### Administrateur — Configurer l'établissement

| Étape | Action | Où |
|---|---|---|
| 1 | Se connecter avec le compte administrateur configuré dans `.env` (`DEFAULT_ADMIN_EMAIL` / `DEFAULT_ADMIN_PASSWORD`) | Page de connexion |
| 2 | Créer les classes (nom + niveau) | Administration → Structure des Classes |
| 3 | Ajouter les cours à chaque classe | Panneau de gestion de la classe |
| 4 | Créer les comptes enseignants | Administration → Gestion des Comptes |
| 5 | Importer les étudiants via CSV | Bouton "Importer CSV" dans la classe |

Détail complet → [Guide Administrateur](./guide_admin.md)

---

### Enseignant — Animer une séance

| Étape | Action | Où |
|---|---|---|
| 1 | Se connecter et aller sur le tableau de bord | `/tableau-de-bord` |
| 2 | Créer une séance (titre + cours) | Bouton **"+ Nouvelle séance"** |
| 3 | Démarrer la séance | Bouton **"Démarrer la séance"** |
| 4 | Uploader le support de cours (PDF/PPTX) | Section "Support de cours" du tableau de bord |
| 5 | Terminer la séance → résumé, quiz et recommandations générés automatiquement | Bouton **"Terminer la séance"** |
| 6 | Publier le résumé et le quiz aux étudiants | Boutons **"Publier"** dans le tableau de bord |

Détail complet → [Guide Enseignant](./guide_enseignant.md)

---

### Étudiant — Participer à un cours

| Étape | Action | Où |
|---|---|---|
| 1 | Se connecter | Page de connexion |
| 2 | Accorder le consentement RGPD | Espace étudiant → onglet **"Empreinte faciale & RGPD"** |
| 3 | Enrôler son visage (une seule fois) | Même onglet → section "Enrôlement" |
| 4 | Rejoindre un cours actif (point rouge dans la sidebar) | Espace étudiant → Mes Cours → **"Accéder"** |
| 5 | **Valider sa présence par scan facial** (obligatoire en début de séance) | Page de la séance → bouton **"Valider ma présence"** |
| 6 | Suivre le cours en direct avec la webcam IA active | Page de la séance → flux en direct automatique |
| 7 | Consulter résumé, passer le quiz (10 questions) et télécharger le support | Sidebar → Mes Cours → séance terminée |

> ⚠️ **Important :** Sans validation de présence par scan facial, l'accès au cours en direct est bloqué. En cas de problème de caméra, déposez une **Réclamation** ou demandez un pointage manuel à votre enseignant.

Détail complet → [Guide Étudiant](./guide_etudiant.md)

---

## Comptes par défaut

| Rôle | Email | Mot de passe |
|---|---|---|
| Admin | `admin@esprit.tn` (ou `DEFAULT_ADMIN_EMAIL`) | Configuré via `DEFAULT_ADMIN_PASSWORD` dans `.env` |
| Enseignant | À créer via l'espace Admin | — |
| Étudiant | À créer via import CSV ou espace Admin | — |

> 📌 En cas de panne ou d'imprévu : consulter le [Guide Pannes & Recours](./guide_pannes_et_recours.md)

---

## En cas de problème

| Problème | Solution rapide |
|---|---|
| Page blanche ou erreur de connexion | Vérifier que les 3 terminaux sont bien démarrés |
| Reconnaissance faciale échouée | Améliorer l'éclairage, supprimer et ré-enrôler l'empreinte |
| Résumé/quiz non visible pour les étudiants | Cliquer sur "Publier" dans le tableau de bord |
| Service IA indisponible | Utiliser le pointage manuel dans le bandeau jaune |
| Mot de passe oublié | Cliquer sur "Mot de passe oublié ?" sur la page de connexion |

Toutes les questions → [FAQ](./faq.md)
