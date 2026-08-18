# Guide Enseignant — SmartLearn-Presence

Ce guide couvre toutes les fonctionnalités accessibles aux enseignants : gestion des séances, suivi des présences, analyse d'engagement, génération de contenu pédagogique et publication aux étudiants.

---

## 1. Vue d'ensemble du tableau de bord

Le tableau de bord (`/tableau-de-bord`) est la page centrale de l'enseignant. Il affiche la séance active (ou la plus récente) avec quatre zones principales :

- **Métriques en temps réel** — score d'engagement global, taux de présence, nombre d'étudiants présents, alertes actives.
- **Liste des étudiants** — présents et absents, avec score individuel et photo de présence.
- **Graphique d'engagement** — courbe minute par minute avec seuil d'alerte à 60%.
- **Outils RAG** — gestion du support de cours, génération de résumé, quiz et recommandations.

Toutes les données se rafraîchissent automatiquement toutes les **5 secondes** pendant une séance active.

---

## 2. Gérer les classes et cours

### Accéder à la gestion des classes

Aller dans **Classes & Cours** depuis la sidebar ou la barre de navigation.

### Créer une classe

1. Cliquer sur **"Nouvelle Classe"**.
2. Saisir le nom (ex : `4IA2`) et sélectionner le niveau.
3. Confirmer.

### Ajouter un cours à une classe

1. Cliquer sur **"Gérer les cours & étudiants"** sur la carte de la classe.
2. Dans le panneau de détails, cliquer sur **"Nouveau Cours"**.
3. Saisir le titre du cours et confirmer.

### Attribuer des étudiants à une classe

1. Dans le panneau de détails de la classe, cliquer sur **"Ajouter Étudiant"**.
2. Sélectionner l'étudiant dans la liste déroulante.
3. Cliquer sur **"Attribuer"**.

---

## 3. Navigation par cours — Sidebar

La sidebar affiche une arborescence **Mes Classes → Classe → Cours**. Cliquer sur une classe la déplie et affiche ses cours.

**Cliquer sur un cours** ouvre la page dédiée du cours (`/enseignant/cours/:courseId`) avec toutes ses séances sous forme de cartes.

**Le bouton `+`** à droite d'un cours ouvre directement le tableau de bord avec le formulaire de création de séance pré-rempli pour ce cours.

---

## 4. Créer et gérer une séance

### Créer une séance

Depuis le tableau de bord, cliquer sur **"+ Nouvelle séance"** (ou sur le bouton `+` d'un cours dans la sidebar).

1. Saisir le titre de la séance (ex : `Machine Learning — Semaine 5`).
2. Sélectionner le cours associé.
3. Cliquer sur **"Créer"**.

La séance est créée avec le statut **En attente** — les étudiants ne peuvent pas encore la rejoindre.

### Lancer une séance

Cliquer sur **"Démarrer la séance"**. Le statut passe à **En direct** et un point rouge clignotant apparaît chez tous les étudiants de la classe.

### Terminer une séance

Cliquer sur **"Terminer la séance"**. Une confirmation est demandée.

À la fermeture, le système génère automatiquement (si un support de cours a été uploadé) :
- Le résumé du cours
- Le quiz QCM (5 questions par défaut)
- Les recommandations pédagogiques

Ces artefacts sont sauvegardés mais restent **invisibles pour les étudiants** jusqu'à publication explicite.

---

## 5. Suivre les présences

### Liste des étudiants

Pendant une séance active, la liste affiche tous les étudiants de la classe avec leur statut :

| Indicateur | Signification |
|---|---|
| ✓ Vert | Présence validée par reconnaissance faciale |
| ✗ Gris | Absent ou pas encore validé |
| Photo miniature | Photo prise au moment de la validation (preuve légale) |
| Score | Score de similarité faciale obtenu |

Cliquer sur la photo ou le nom d'un étudiant ouvre un **modal de détail** avec son score d'engagement personnel et ses alertes.

### Mode dégradé — pointage manuel

Si le microservice IA est indisponible, un **bandeau d'alerte rouge** apparaît automatiquement.

Pour valider manuellement :
1. Saisir l'email de l'étudiant dans le champ prévu.
2. Cliquer sur **"Pointer"** ou appuyer sur Entrée.
3. La présence est enregistrée avec la mention "mode dégradé".

Le cours n'est jamais interrompu par une panne technique.

---

## 6. Analyser l'engagement

### Score d'engagement global

Le score de la classe (0–100) est affiché en permanence dans les KPI cards. Il combine trois indicateurs :

| Indicateur | Poids | Ce qu'il mesure |
|---|---|---|
| Présence du visage (YOLO) | 40 % | L'étudiant est-il face à sa caméra ? |
| Direction du regard (L2CS-Net) | 30 % | Regarde-t-il vers l'écran ? |
| Expression faciale (HSEmotion) | 30 % | Son expression est-elle positive ou neutre ? |

### Niveaux d'engagement

| Score | Niveau | Couleur |
|---|---|---|
| ≥ 75 | Très élevé | Vert |
| 50 – 74 | Élevé | Vert clair |
| 25 – 49 | Faible | Orange |
| < 25 | Très faible | Rouge |

### Graphique timeline

Le graphique affiche l'évolution du score minute par minute depuis le début de la séance. Une ligne rouge horizontale marque le **seuil d'alerte à 60%**.

### Alertes de décrochage

Les alertes sont calculées individuellement par étudiant sur une fenêtre glissante de 5 minutes :

- **Alerte WARNING** 🟡 — score moyen inférieur à 60% pendant 5 minutes.
- **Alerte CRITICAL** 🔴 — score inférieur à 60% avec une chute rapide détectée.

Les alertes se résolvent automatiquement dès que l'attention remonte au-dessus du seuil.

---

## 7. Uploader un support de cours

Pour permettre la génération de résumé et quiz, il faut d'abord indexer le support de cours.

1. Dans le tableau de bord, trouver la section **"Support de cours"**.
2. Cliquer sur **"Uploader un fichier"** ou faire glisser le fichier.
3. Formats acceptés : PDF, PPTX, DOCX, TXT — taille maximale 50 Mo.
4. Un message confirme le nombre de segments indexés : *"cours.pdf indexé ! (47 segments)"*

---

## 8. Générer les artefacts pédagogiques (RAG)

Les artefacts peuvent être générés manuellement à tout moment pendant ou après la séance, ou automatiquement à la fermeture.

### Résumé du cours

Cliquer sur **"Générer le résumé"**. Le résumé est structuré en trois parties :
- Vue d'ensemble et objectifs
- Notions fondamentales et définitions clés
- Synthèse et points essentiels à retenir

### Quiz QCM

Cliquer sur **"Générer le quiz"**. Le quiz contient 10 questions à choix multiples (4 options, 1 bonne réponse) avec une explication pour chaque réponse.

### Recommandations pédagogiques

Cliquer sur **"Générer les recommandations"**. Le système analyse les données d'engagement de la séance (présence, score moyen, périodes de baisse) et propose 3 recommandations actionnables adaptées au contexte.

> Les recommandations sont réservées à l'enseignant et ne sont jamais visibles par les étudiants.

---

## 9. Publier les artefacts aux étudiants

Par défaut, aucun artefact n'est visible par les étudiants. L'enseignant contrôle la publication de chaque artefact indépendamment.

Dans le tableau de bord de la séance terminée :

| Artefact | Bouton | Ce que l'étudiant voit |
|---|---|---|
| Support de cours | **Publier le cours** | Nom du fichier avec lien de téléchargement |
| Résumé | **Publier le résumé** | Résumé formaté dans la page de la séance |
| Quiz | **Publier le quiz** | Interface QCM interactive avec score et corrections |

Cliquer à nouveau sur le bouton dépublie l'artefact (toggle).

---

## 10. Consulter les résultats du quiz

Dans le tableau de bord, la section **"Résultats du Quiz"** affiche :
- La liste des étudiants ayant soumis leurs réponses
- Leur score (ex : `7/10`) et pourcentage
- L'horodatage de soumission
- Un classement avec médailles 🥇🥈🥉
- La moyenne de la classe en bas du tableau

Cette section se met à jour automatiquement toutes les 30 secondes.

---

## 11. Profil et paramètres

### Modifier son profil

Aller dans **Profil** (icône utilisateur dans la topbar ou la sidebar).
- Modifier nom complet et email
- Changer la photo de profil
- Changer le mot de passe

### Paramètres de configuration

Aller dans **Configuration** (`/configuration`) pour ajuster les seuils et paramètres de l'application (selon les droits accordés).


---

### 6. Fonctionnalités Récentes du Tableau de Bord

1. **Indicateurs de Flux & Badges en Direct :**
   - 🟢 **En direct :** L'étudiant est actif devant sa caméra (mesure reçue il y a $\le 30\text{s}$).
   - ⚠️ **Caméra coupée :** L'étudiant a fermé son flux ou perdu sa connexion depuis $> 45\text{s}$.
   - ✓ **Présent :** Présence validée (séance terminée).
   - ✗ **Absent :** Étudiant non validé.
2. **Pointage Manuel Instantané :**
   - Si un étudiant a un problème de caméra, cliquez sur **`+ Pointer`** à côté de son nom pour valider sa présence avec traçabilité.
3. **Génération & Publication des Ressources de Cours :**
   - **Génération du Quiz :** Crée automatiquement **10 questions QCM** basées sur votre support.
   - **Publication ciblée :** Choisissez indépendamment de publier le Résumé IA, le Quiz ou le Support pour la classe.
4. **Suivi des Quiz en Direct :**
   - Consultez la liste des soumissions des étudiants en temps réel avec leurs scores et leurs classements.
5. **Gestion des Réclamations :**
   - Accédez à l'onglet **« Réclamations »** pour traiter les demandes des étudiants et soumettre vos propres signalements à l'administration.
