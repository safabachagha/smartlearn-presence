# Guide enseignant — Tableau de bord SmartLearn-Presence

## Vue d'ensemble du tableau de bord

Le tableau de bord affiche, pour chaque seance, trois blocs d'information :

1. **Presence** — qui est present, taux de presence, photo de verification.
2. **Engagement** — score d'attention en temps reel et son evolution.
3. **Recommandations** — suggestions pedagogiques generees automatiquement en fin de seance.

---

## Gerer une seance

### Creer et lancer une seance

1. Cliquer sur **"+ Nouvelle seance"** dans le tableau de bord.
2. Saisir le titre du cours (ex. : "Cours de Machine Learning — Semaine 5").
3. Cliquer sur **"Lancer le cours"** pour passer la seance en etat actif.

Des que la seance est active, un **point rouge clignotant** apparait chez tous les etudiants dans leur menu lateral "Rejoindre un cours".

### Suivre les presences en temps reel

Cliquer sur **"Etudiants connectes"** pour ouvrir la liste des presences. Cette liste se rafraichit automatiquement toutes les 6 secondes.

Pour chaque etudiant present, l'interface affiche :
- Sa photo prise au moment de la validation (preuve de presence)
- Son nom complet
- L'heure de validation

> Un point rouge clignotant apparait sur le bouton "Etudiants connectes" a chaque nouvel arrivant.

### Terminer une seance

Cliquer sur **"Terminer le cours"** pour cloture la seance. Les etudiants ne peuvent plus valider leur presence apres la cloture.

---

## Mode degrade — Service Vision indisponible

Si le systeme de reconnaissance faciale (InsightFace) tombe en panne pendant une seance, le tableau de bord vous en informe immediatement et automatiquement.

### Ce que vous verrez

1. Une **notification rouge** apparait en haut de l'ecran :
   *"Service Vision indisponible ! Mode degrade active — utilisez le pointage manuel."*

2. Un **bandeau jaune** avec l'icone d'avertissement apparait dans la liste des presences.

### Comment valider manuellement

Dans le bandeau jaune, un champ de saisie vous permet de pointer manuellement :

1. Saisir l'email de l'etudiant present physiquement (ex. : `ahmed@esprit.tn`).
2. Cliquer sur **"Pointer"** ou appuyer sur **Entree**.
3. Un message de confirmation vert s'affiche : *"Presence de Ahmed Ben Ali validee manuellement."*
4. L'etudiant apparait instantanement dans la liste des presences.

> Le cours n'est jamais bloque — vous pouvez continuer a enseigner normalement.

### Retour a la normale

Quand le service Vision redemmarre, une notification verte apparait :
*"Service Vision de nouveau operationnel — reconnaissance faciale restauree !"*

---

## Comprendre le score d'engagement

Le score global combine trois indicateurs ponderes :

| Indicateur | Ce qu'il mesure | Seuil de bon niveau |
|---|---|---|
| Taux de presence | Le visage de l'etudiant est-il detecte a l'ecran ? | > 80 % |
| Direction du regard | L'etudiant regarde-t-il l'ecran ? | > 70 % |
| Expression | L'expression faciale est-elle positive/attentive ? | > 60 % |
| **Score global** | Moyenne ponderee des trois | **> 70 = bon niveau** |

## Comprendre les alertes de decrochage

Une alerte apparait lorsque le score d'engagement d'un etudiant **descend sous 50** pendant **5 minutes consecutives**. L'alerte disparait quand l'etudiant redevient engage.

## Lire une recommandation pedagogique

A la fin de chaque seance, le systeme genere une recommandation textuelle basee sur les moments de decrochage detectes et le contenu pedagogique pertinent.

---

## Agrandir la photo d'un etudiant

Dans la liste des presences, cliquer sur la **photo miniature** d'un etudiant pour l'afficher en plein ecran. Cliquer sur la croix ou en dehors de la photo pour fermer.

> La photo affichee est toujours celle prise au moment de la validation, independamment de tout changement ulterieur du profil de l'etudiant.
