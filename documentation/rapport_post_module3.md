# 🎓 Rapport Détaillé des Développements — Post Module 3
> **Projet** : SmartLearn-Presence RAG  
> **Étudiante / Auteur** : Safa Bachagha  
> **Encadrement Académique** : ESPRIT — Année Universitaire 2026/2027  
> **Statut du dépôt** : Post-Commit 3 (`f7562ed` - Module 3 Reconnaissance Faciale)

---

## 📋 Table des Matières
1. [Introduction & Contexte](#1-introduction--contexte)
2. [Synthèse des Réalisations Post-Module 3](#2-synthèse-des-réalisations-post-module-3)
3. [Spécifications Techniques Backend](#3-spécifications-techniques-backend)
4. [Spécifications Frontend & Ergonomie UI/UX](#4-spécifications-frontend--ergonomie-uiux)
5. [Sécurité, RGPD et Robustesse](#5-sécurité-rgpd-et-robustesse)
6. [Validation & Tests](#6-validation--tests)
7. [Prochaines Étapes du Planning](#7-prochaines-étapes-du-planning)

---

## 1. Introduction & Contexte

Suite à la finalisation du **Module 3 (Reconnaissance Faciale)** validé par le commit `f7562ed`, le projet dispose d'un microservice de vision opérationnel capable d'extraire les descripteurs faciaux (*embeddings*) et de vérifier l'assiduité des étudiants. 

Afin de garantir un niveau de qualité professionnel indispensable pour la soutenance finale à **ESPRIT**, l'effort de développement s'est concentré sur la **consolidation du socle applicatif**, la **sécurisation complète de l'authentification**, et l'**optimisation fine de l'ergonomie utilisateur (UI/UX)**.

---

## 2. Synthèse des Réalisations Post-Module 3

Le tableau ci-dessous récapitule l'ensemble des modules et fonctionnalités développés depuis le commit 3 :

| Domaine | Composant / Fichier | Description de la réalisation |
|---|---|---|
| **Sécurité** | `backend/auth/routes.py`, `schemas.py` | Intégration de Google reCAPTCHA sur l'authentification & l'inscription |
| **Sécurité** | `backend/auth/email.py` | Création d'un service SMTP modulaire (Mail HTML réel + mode simulation dev) |
| **Sécurité** | `backend/auth/crud.py` | Gestion des recherches e-mail insensibles à la casse (`func.lower`) |
| **Base de Données** | `backend/models/user.py` | Ajout de la colonne `reset_token` (VARCHAR 255) dans PostgreSQL |
| **Sécurité & Auth** | `backend/auth/routes.py`, `crud.py`, `schemas.py` | Endpoint `POST /auth/change-password` avec vérification bcrypt de l'ancien mot de passe |
| **IHM & Compte** | `src/pages/ChangePasswordPage.jsx` | Écran dédié de changement de mot de passe (Ancien, Nouveau, Confirmation + masquage œil) |
| **Ergonomie UI/UX** | `src/components/Topbar.jsx` | Menu utilisateur mis à jour avec l'icône de clé et l'option "Changer le mot de passe" |
| **Profil Utilisateur** | `src/pages/ProfilePage.jsx` | Remplacement du bouton global par des icônes crayons d'édition inline |
| **Ergonomie UI/UX** | `src/components/Sidebar.jsx` | Redesign de la sidebar (logo ESPRIT agrandi, suppression de la ligne sous le logo) |
| **Ergonomie UI/UX** | `src/components/Layout.jsx` | Intégration du bouton chevron `<`/`>` sur la frontière de la sidebar sans clipping |
| **IHM / Auth** | `src/pages/AuthPage.jsx` | Alignement haut/bas sur-mesure et illustration d'intelligence artificielle |


---

## 3. Spécifications Techniques Backend

### 3.1. Évolutions de la Base de Données (PostgreSQL)
Le modèle de données `User` dans `backend/models/user.py` a été étendu pour accueillir le jeton de réinitialisation :
* **Champ ajouté** : `reset_token` (`Column(String(255), nullable=True)`).
* **Migration SQL exécutée** : `ALTER TABLE users ADD COLUMN reset_token VARCHAR(255);`.

### 3.2. Recherches Insensibles à la Casse
Afin d'éviter tout blocage lors de la saisie des adresses institutionnelles (ex: `Bachagha.Safa@esprit.tn` vs `bachagha.safa@esprit.tn`), la méthode `get_user_by_email` utilise désormais `func.lower()` :
```python
def get_user_by_email(db: Session, email: str) -> User:
    return db.query(User).filter(func.lower(User.email) == func.lower(email)).first()
```

### 3.3. Architecture du Service SMTP (`backend/auth/email.py`)
Pour concilier **exigence de sécurité professionnelle** et **facilité de démonstration**, le service d'e-mail implémente un pattern d'adaptateur avec fallback :
* **Mode Production / Réel** : Si les variables `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME` et `SMTP_PASSWORD` sont renseignées dans le fichier `.env`, le système établit une connexion TLS/SSL sécurisée et transmet un e-mail HTML responsive.
* **Mode Développement / Simulation** : Si les variables SMTP ne sont pas renseignées, la fonction loggue le lien de réinitialisation dans la console et retourne un jeton temporaire au frontend pour permettre un test fluide sans bloquer la démonstration.

---

## 4. Spécifications Frontend & Ergonomie UI/UX

### 4.1. Refonte du Profil Utilisateur (`ProfilePage.jsx`)
Conformément aux meilleures pratiques d'ergonomie (UX) :
* L'ancien bouton global "Modifier le profil" a été supprimé.
* Chaque champ modifiable (*Nom complet*, *Adresse e-mail*) dispose désormais d'un **bouton crayon inline (`Pencil`)**.
* Le clic sur le crayon bascule uniquement le champ sélectionné en mode édition, avec validation par coche verte (`Check`) et annulation par croix (`X`).

### 4.2. Barre Latérale (Sidebar) Dynamique & Rétractable
* **Bouton de Réduction** : Placé dans le conteneur `Layout.jsx` avec un positionnement absolu (`absolute -right-3 top-10 z-50`). Cette architecture résout définitivement tout problème de masquage ou d'écrêtage par `overflow: hidden`.
* **Design Institutionnel ESPRIT** : Redesign avec un fond blanc unifié (`bg-white`), logo ESPRIT agrandi (`h-14`), et suppression des lignes horizontales superflues sous l'en-tête.

### 4.3. Alignement & Responsive de `AuthPage.jsx`
* Réajustement des espacements verticaux (`padding-top` et `margin-bottom`) pour garantir un alignement harmonieux du logo ESPRIT et de la carte d'information par rapport aux champs du formulaire.

---

## 5. Sécurité, RGPD et Robustesse

1. **Sécurité des Mots de Passe** : Les mots de passe ne sont jamais stockés en clair. Ils sont hachés avec l'algorithme `bcrypt` (sel généré dynamiquement).
2. **Protection Anti-Robot** : Google reCAPTCHA valide chaque tentative de connexion/inscription avant envoi de la requête au backend.
3. **Protection des Données (RGPD)** :
   * Consentement explicite requis pour les étudiants avant tout traitement biométrique.
   * La révocation du consentement supprime immédiatement l'embedding facial de la base de données.
   * Les secrets d'application (clés JWT, identifiants SMTP) sont strictly isolés dans le fichier `.env` non versionné.

---

## 6. Validation & Tests

L'ensemble de la suite de tests automatisés (`pytest`) a été exécuté avec succès :
```bash
venv\Scripts\python -m pytest tests/ -v
```
**Résultat** : `13 passed` (100% de réussite sur l'authentification, la modification du mot de passe et le pipeline de vision).


---

## 7. Prochaines Étapes du Planning

Avec la finalisation complète de ce socle d'Authentification, Sécurité et Navigation, le projet est prêt pour l'étape suivante :
* **Module 4 (Semaine 7)** : Développement du **Tableau de Bord Enseignant** (Visualisation en temps réel de la présence faciale, courbe d'engagement et recommandations pédagogiques du RAG).
