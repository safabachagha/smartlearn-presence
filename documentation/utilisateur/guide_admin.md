# Guide Administrateur — SmartLearn-Presence

Ce guide s'adresse aux **administrateurs de scolarité**. Il décrit toutes les opérations de gestion centralisée accessibles depuis l'espace d'administration.

---

## 1. Connexion et accès

L'administrateur se connecte avec la même page que les enseignants et étudiants. Le compte par défaut créé automatiquement est :

| Champ | Valeur |
|---|---|
| Email | `admin@esprit.tn` (ou `DEFAULT_ADMIN_EMAIL` dans `.env`) |
| Mot de passe | Défini via `DEFAULT_ADMIN_PASSWORD` dans `.env` |

> Changer ce mot de passe immédiatement après la première connexion.

Après connexion, vous êtes redirigé vers le tableau de bord d'administration (`/admin`).

---

## 2. Tableau de bord — KPIs globaux

Cinq indicateurs en haut de page affichent l'état de l'établissement en temps réel :

| Indicateur | Description |
|---|---|
| Étudiants | Nombre total d'étudiants inscrits |
| Enseignants | Nombre total d'enseignants |
| Classes | Nombre de classes créées |
| Cours | Nombre de cours enregistrés |
| Séances Actives | Nombre de séances en cours en ce moment |

---

## 3. Onglet — Structure des Classes

### Créer une classe

1. Cliquer sur **"Créer une classe"**.
2. Saisir le **nom** (ex : `4IA2`, `GL3-B`) et sélectionner le **niveau** (1ère à 5ème année).
3. Optionnellement, sélectionner un **enseignant responsable**.
4. Confirmer.

### Rechercher et filtrer les classes

- **Barre de recherche** — filtrer par nom de classe.
- **Menu déroulant Niveau** — afficher uniquement les classes d'un niveau spécifique.

### Ouvrir le panneau de gestion d'une classe

Cliquer sur **"Gérer cours & étudiants"** sur une carte de classe. Un panneau de détails s'ouvre sous la grille avec deux colonnes :

**Colonne Cours :**
- Liste des cours rattachés avec le nom de l'enseignant responsable
- Bouton crayon pour modifier le titre d'un cours
- Bouton corbeille pour supprimer un cours
- Bouton **"Ajouter un cours"**

**Colonne Étudiants :**
- Liste des étudiants inscrits avec email
- Barre de recherche dans la liste
- Bouton corbeille pour retirer un étudiant de la classe
- Boutons **"Importer CSV"** et **"Ajouter un étudiant"**

### Modifier une classe

Cliquer sur l'icône crayon à côté du nom de la classe dans le panneau de détails pour modifier son nom ou son niveau.

### Supprimer une classe

Cliquer sur l'icône corbeille rouge dans le panneau de détails et confirmer. Cette action est irréversible.

---

## 4. Import en masse via CSV

L'import CSV permet de créer toute une promotion en quelques secondes.

### Format du fichier CSV

```csv
full_name,email
Ahmed Ben Ali,ahmed.benali@esprit.tn
Oumayma Jouini,oumayma.jouini@esprit.tn
Sami Trabelsi,sami.trabelsi@esprit.tn
```

- La première ligne doit contenir les en-têtes `full_name,email` exactement.
- Une ligne par étudiant.
- Les emails doivent être uniques — les doublons sont ignorés sans erreur bloquante.

### Procédure d'import

1. Dans le panneau de gestion d'une classe, cliquer sur **"Importer CSV"**.
2. Sélectionner votre fichier `.csv`.
3. L'import démarre automatiquement.

Un message de confirmation s'affiche avec :
- Le nombre d'étudiants créés avec succès
- Le nombre de lignes ignorées (emails déjà existants)

Les étudiants importés sont directement assignés à la classe sélectionnée avec un mot de passe temporaire généré automatiquement.

---

## 5. Onglet — Gestion des Cours

Cet onglet affiche tous les cours de l'établissement avec des filtres avancés.

### Filtres disponibles

| Filtre | Description |
|---|---|
| Recherche par titre | Chercher un cours par son nom |
| Filtre par classe | Afficher les cours d'une classe spécifique |
| Filtre par enseignant | Afficher les cours d'un enseignant spécifique |

### Créer un cours

1. Cliquer sur **"Ajouter un cours"**.
2. Saisir le titre du cours.
3. Sélectionner la classe et l'enseignant responsable.
4. Confirmer.

### Modifier un cours

Cliquer sur l'icône crayon à côté du titre du cours dans la liste.

### Supprimer un cours

Cliquer sur l'icône corbeille et confirmer. Cette action est irréversible.

---

## 6. Onglet — Gestion des Comptes

Cet onglet liste tous les utilisateurs de la plateforme (étudiants, enseignants, admins).

### Filtres disponibles

- **Barre de recherche** — par nom complet ou email.
- **Filtre par rôle** — afficher uniquement les étudiants, enseignants ou admins.

### Créer un compte utilisateur

Cliquer sur **"Nouveau Compte"** (bouton en haut à droite dans le header rouge).

| Champ | Description |
|---|---|
| Nom complet | Prénom et nom |
| Email | Adresse email unique (identifiant de connexion) |
| Mot de passe initial | À communiquer à l'utilisateur |
| Rôle | `student`, `teacher` ou `admin` |

> Pour les comptes enseignants, il n'y a pas d'import CSV — chaque compte doit être créé individuellement.

---

## 7. Ordre recommandé pour démarrer l'année

Pour configurer une nouvelle promotion, suivre cet ordre :

1. **Créer les comptes enseignants** (onglet Gestion des Comptes).
2. **Créer les classes** (onglet Structure des Classes) avec l'enseignant responsable.
3. **Ajouter les cours** à chaque classe depuis le panneau de gestion.
4. **Importer les étudiants** via CSV dans chaque classe.

---

## 8. Réinitialisation de mot de passe d'un utilisateur

Les utilisateurs peuvent réinitialiser leur mot de passe eux-mêmes via **"Mot de passe oublié ?"** sur la page de connexion.

Si le service email n'est pas configuré, le lien de réinitialisation s'affiche dans la console du Terminal 2 (backend). L'administrateur peut communiquer ce lien manuellement à l'utilisateur.


---

### 5. Gestion des Réclamations Administratives

1. **Supervision Globale :**
   - Accédez à toutes les réclamations du système émises par les enseignants et les étudiants.
2. **Réclamations Ciblées :**
   - Envoyez des communications ciblées aux enseignants ou aux étudiants avec sélection nominative et traçabilité de résolution.
3. **Import CSV Sécurisé :**
   - Importez massivement les comptes étudiants avec validation de format automatique (limite 2 MB).
