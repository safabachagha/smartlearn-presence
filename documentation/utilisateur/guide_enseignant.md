# Guide Enseignant — SmartLearn-Presence

Ce guide couvre toutes les fonctionnalités accessibles aux enseignants : gestion des séances, suivi des présences, analyse d'engagement, intégration Teams, comparateur de séances, génération de contenu pédagogique avec apprentissage actif 👍/👎, et publication aux étudiants.

---

## 1. Vue d'ensemble du tableau de bord

Le tableau de bord (`/tableau-de-bord`) est la page centrale de l'enseignant. Il affiche la séance active (ou la plus récente) avec quatre zones principales :

- **Métriques en temps réel** — score d'engagement global, taux de présence, nombre d'étudiants présents, alertes actives.
- **Liste des étudiants** — présents et absents, avec score individuel et photo de présence.
- **Graphique d'engagement** — courbe minute par minute avec seuil d'alerte.
- **Outils RAG** — support de cours, résumé, quiz, recommandations avec feedback 👍/👎.

Toutes les données se rafraîchissent automatiquement toutes les **2.5 secondes** pendant une séance active.

---

## 2. Gérer les classes et cours

### Créer une classe

1. Aller dans **Classes & Cours** depuis la sidebar.
2. Cliquer sur **"Nouvelle Classe"**.
3. Saisir le nom (ex : `4IA2`) et sélectionner le niveau.

### Ajouter un cours à une classe

1. Cliquer sur **"Gérer les cours & étudiants"** sur la carte de la classe.
2. Dans le panneau de détails, cliquer sur **"Nouveau Cours"**.
3. Saisir le titre du cours.

### Attribuer des étudiants

1. Dans le panneau de détails, cliquer sur **"Ajouter Étudiant"**.
2. Sélectionner l'étudiant dans la liste.
3. Cliquer sur **"Attribuer"**.

---

## 3. Navigation par cours — Sidebar

La sidebar affiche l'arborescence **Classes → Cours → Séances** avec chargement à la demande. Le bouton **`+`** à côté d'un cours crée une séance directement.

---

## 4. Créer et gérer une séance

### Créer une séance avec lien Microsoft Teams

Depuis le tableau de bord, cliquer sur **"+ Nouvelle séance"**.

1. Saisir le **titre** de la séance.
2. Sélectionner le **cours** associé.
3. (Optionnel) Coller un **lien Teams** dans le champ "📹 Lien Teams / Visioconférence".
4. Cliquer sur **"Créer"**.

> **Pourquoi ajouter un lien Teams ?**
> Quand un lien Teams est renseigné, un bouton violet **[📹 Ouvrir la réunion Teams]** apparaît automatiquement dans votre bandeau de séance. Les étudiants n'y ont accès qu'après avoir validé leur présence biométriquement — c'est le **gating biométrique** qui garantit que seuls les étudiants identifiés participent au cours en ligne.

### Lancer une séance

Cliquer sur **"Lancer la séance"**. Le statut passe à **● EN DIRECT** et les étudiants peuvent rejoindre.

### Terminer une séance

Cliquer sur **"Terminer la séance"**. À la fermeture, le système génère automatiquement :
- Le résumé du cours (si un support a été uploadé)
- Le quiz QCM (10 questions)
- Les recommandations pédagogiques

Ces artefacts restent **invisibles pour les étudiants** jusqu'à publication explicite.

---

## 5. Suivre les présences

### Indicateurs en temps réel

| Indicateur | Signification |
|---|---|
| 🟢 **En direct** | Étudiant actif devant sa caméra (mesure reçue < 45s) |
| ⚠️ **Caméra coupée** | Flux interrompu depuis > 90 secondes |
| ✓ Vert | Présence validée par reconnaissance faciale |
| ✗ Gris | Absent ou non encore validé |
| Photo miniature | Snapshot pris au moment de la validation |

Cliquer sur un étudiant ouvre un **modal de détail** avec son score d'engagement et ses alertes.

### Pointage manuel (mode dégradé)

Si le microservice IA est indisponible, un bandeau rouge s'affiche. Pour valider manuellement :

1. Saisir l'email de l'étudiant.
2. Cliquer sur **"Pointer"**.
3. La présence est enregistrée avec traçabilité "mode dégradé".

---

## 6. Analyser l'engagement

### Score d'engagement global

| Indicateur | Poids | Ce qu'il mesure |
|---|---|---|
| Présence du visage (YOLO) | 40% | L'étudiant est-il face à sa caméra ? |
| Direction du regard (L2CS-Net) | 30% | Regarde-t-il vers l'écran ? |
| Expression faciale (HSEmotion) | 30% | Son expression est-elle positive ou neutre ? |

### Graphique timeline

Courbe minute par minute depuis le début de la séance, avec **seuil d'alerte à 50%** matérialisé par une ligne rouge.

### Alertes de décrochage

Les alertes respectent le cahier des charges : **score < 50% pendant 5 minutes consécutives complètes**.

| Type | Condition | Signification |
|---|---|---|
| ⚠️ **WARNING** | EWMA < 50% + baisse stable | Attention durablement basse |
| 🔴 **CRITICAL** | EWMA < 50% + chute rapide | Décrochage sévère |

L'alerte se résout automatiquement dès que l'étudiant retrouve un score > 50%. Une notification est affichée à l'étudiant dans un **banner rouge persistant** qu'il doit fermer manuellement.

---

## 7. Comparer des séances

Cliquer sur **"Comparer des séances"** dans le bandeau de séance.

1. Sélectionner **2 à 4 séances** dans la liste.
2. Cliquer sur **"Comparer"**.

Le modal affiche des graphiques comparatifs sur **5 métriques** :

| Métrique | Description |
|---|---|
| Score d'engagement | Score moyen /100 de la séance |
| Taux de présence | % d'étudiants présents |
| Taux de regard | % de regard focalisé sur l'écran |
| Alertes | Nombre total d'alertes déclenchées |
| Score quiz | Score moyen des étudiants au quiz |

> Utile pour identifier les séances où l'engagement a été particulièrement bas et ajuster la pédagogie.

---

## 8. Uploader un support de cours

1. Dans le tableau de bord, trouver la section **"Support de cours"**.
2. Cliquer sur **"Uploader un fichier"** ou glisser-déposer.
3. Formats acceptés : **PDF, PPTX, DOCX, TXT** — taille max 50 Mo.
4. Confirmation : *"cours.pdf indexé ! (47 segments)"*

---

## 9. Générer les artefacts pédagogiques (RAG)

### Résumé du cours

Cliquer sur **"Générer le résumé"**. Structure en 3 parties :
- 📖 Vue d'ensemble et objectifs
- 💡 Notions fondamentales
- 🎯 Synthèse et points à retenir

### Quiz QCM (10 questions)

Cliquer sur **"Générer le quiz"**. Contient **10 questions** à 4 options avec explications pédagogiques pour chaque réponse.

### Recommandations pédagogiques avec Apprentissage Actif

Cliquer sur **"Générer les recommandations"**.

Le système analyse les données d'engagement (présence, score, périodes de baisse) et propose **3 recommandations actionnables** présentées en cartes colorées.

**Chaque recommandation dispose de boutons de feedback individuels :**

```
┌─────────────────────────────────────────────────────┐
│ 🔴 Segmenter le Contenu pour Maintenir l'Attention  │
│                                                       │
│  • Action : Divisez le cours en segments...           │
│  • Objectif : Réduire les périodes de décrochage...   │
│                                                       │
│  [ 👍 Utile ]    [ 👎 Pas utile ]                    │
└─────────────────────────────────────────────────────┘
```

**Que se passe-t-il quand vous cliquez sur 👍 ?**

1. La recommandation est marquée comme "bonne pratique".
2. Elle est injectée dans la **base de connaissances pédagogiques** de l'IA.
3. Lors des **prochaines séances**, l'IA utilisera cette recommandation comme inspiration pour de nouvelles suggestions.
4. Plus plusieurs enseignants valident la même stratégie, plus elle remonte naturellement dans les résultats futurs.

> **Les recommandations ne sont jamais visibles par les étudiants.**

---

## 10. Publier les artefacts aux étudiants

Par défaut, aucun artefact n'est visible par les étudiants.

| Artefact | Ce que l'étudiant voit |
|---|---|
| **Publier le cours** | Fichier téléchargeable |
| **Publier le résumé** | Résumé formaté dans la page de la séance |
| **Publier le quiz** | Interface QCM interactive avec score et corrections |

Cliquer à nouveau sur le bouton dépublie l'artefact.

---

## 11. Consulter les résultats du quiz

Section **"Résultats du Quiz"** dans le tableau de bord :

- Liste des étudiants avec score (`7/10`) et pourcentage
- Classement avec médailles 🥇🥈🥉
- Horodatage de soumission
- Moyenne de la classe

Mise à jour automatique toutes les 2.5 secondes.

---

## 12. Gestion des réclamations

Aller dans **Notifications** pour traiter les réclamations des étudiants contestat une présence ou un score. L'enseignant peut :

- **Valider** la réclamation (corriger la présence)
- **Rejeter** la réclamation avec un motif

---

## 13. Profil et paramètres

**Profil** (icône utilisateur dans la topbar) :
- Modifier nom, email, photo
- Changer le mot de passe

**Configuration** (`/configuration`) :
- Ajuster les seuils d'alerte et paramètres selon les droits accordés

---

## Bonnes pratiques

| Situation | Recommandation |
|---|---|
| Séance en ligne (Teams) | Toujours renseigner le lien Teams à la création — les étudiants pourront y accéder après validation biométrique |
| Faible taux de présence | Vérifier si les étudiants ont bien enregistré leur visage (onglet RGPD de l'espace étudiant) |
| Score d'engagement bas | Consulter le comparateur de séances pour identifier les tendances récurrentes |
| Recommandations pertinentes | Cliquer sur 👍 pour enrichir la base de connaissances et améliorer les futures recommandations |
| Fin de séance | Ne pas oublier de publier les artefacts (résumé, quiz) pour que les étudiants y aient accès |
