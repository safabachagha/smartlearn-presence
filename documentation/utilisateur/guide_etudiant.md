# Guide Étudiant — SmartLearn-Presence

Ce guide couvre toutes les fonctionnalités accessibles aux étudiants : connexion, consentement RGPD, enrôlement facial, validation de présence, suivi d'engagement, consultation des séances et participation aux quiz.

---

## 1. Se connecter

1. Ouvrir **http://localhost:5173** dans un navigateur (Chrome ou Firefox recommandés).
2. Saisir votre email et mot de passe.
3. Cliquer sur **"Se connecter"**.

Vous êtes automatiquement redirigé vers l'**Espace étudiant** (`/espace-etudiant`).

> Si vous avez oublié votre mot de passe, cliquer sur **"Mot de passe oublié ?"** et suivre les instructions reçues par email.

---

## 2. Espace étudiant — Vue d'ensemble

L'espace étudiant comporte deux onglets accessibles en haut de la page :

| Onglet | Description |
|---|---|
| **Rejoindre un cours** | Valider sa présence à une séance active |
| **Empreinte faciale & RGPD** | Gérer le consentement et l'enrôlement biométrique |

---

## 3. Consentement RGPD (étape obligatoire)

Avant toute utilisation de la reconnaissance faciale, vous devez accorder votre consentement.

1. Aller dans l'onglet **"Empreinte faciale & RGPD"**.
2. Lire la politique de confidentialité affichée.
3. Activer le **toggle** sous la mention *"J'accepte que mon visage soit analysé et converti en signature biométrique chiffrée"*.

Le statut passe à **"Accordé"** (badge vert).

**Vos droits :**
- Vous pouvez révoquer ce consentement à tout moment en désactivant le toggle.
- En cas de révocation, votre empreinte faciale est **supprimée automatiquement et définitivement**.
- Vous pouvez exercer votre **droit à l'oubli** (RGPD Art. 17) depuis ce même onglet.

---

## 4. Enrôler son visage (une seule fois)

Après avoir accordé le consentement, une section **"Enrôlement de votre visage de référence"** apparaît.

1. Cliquer sur **"Prendre une photo"** (ou uploader une image depuis votre appareil).
2. Placer votre visage dans le cadre — bien éclairé, face à la caméra, sans objet occultant.
3. Cliquer sur **"Capturer"** pour prendre la photo.
4. Vérifier la photo et cliquer sur **"✓ Enregistrer mon visage"**.
5. Un écran de confirmation s'affiche : votre visage est enregistré et chiffré.

> L'enrôlement est à faire **une seule fois**. Si vous souhaitez mettre à jour votre empreinte (changement de look, lunettes...), supprimez-la d'abord puis ré-enrôlez-vous.

**Conseils pour un bon enrôlement :**
- Choisissez une pièce bien éclairée avec la lumière devant vous (pas derrière).
- Regardez directement la caméra.
- N'utilisez pas de filtre ou d'effet sur la caméra.

---

## 5. Rejoindre un cours (valider sa présence)

Quand un enseignant lance une séance, un **point rouge clignotant** apparaît sur le lien "Rejoindre un cours" dans la sidebar — c'est le signal qu'un cours est en cours.

1. Aller dans l'onglet **"Rejoindre un cours"**.
2. Sélectionner la séance active dans le menu déroulant.
3. Cliquer sur **"Prendre une photo"** et placer votre visage dans le cadre.
4. Vérifier la photo et cliquer sur **"✓ Valider ma présence"**.

Le système compare votre visage avec l'empreinte de référence et affiche le résultat :

- **Succès** — *"Présence validée avec succès ! (Score: 82.4% | Latence: 1.15s)"*
- **Échec** — message d'erreur indiquant le score obtenu et les conseils pour réessayer

> Une fois la présence validée, la section se transforme en confirmation verte. Vous ne pouvez pas valider deux fois la même séance.

---

## 6. Suivi d'engagement en direct

Après avoir validé votre présence, un bouton **"Aller à Mon engagement →"** apparaît. Cliquer dessus ouvre la page d'engagement (`/engagement`).

### Tracker webcam en direct

Si une séance est active, un composant webcam démarre automatiquement. Il capture une photo de votre visage toutes les **5 secondes** et calcule votre score d'engagement en temps réel.

Le graphique se met à jour à chaque mesure et affiche :
- Votre **score d'engagement** instantané (0–100)
- L'**évolution** depuis le début de la séance
- Une ligne rouge marquant le **seuil d'alerte à 60%**

> Votre webcam est utilisée uniquement pour calculer des scores numériques. Aucune vidéo n'est enregistrée ni stockée.

### Vos métriques personnelles

| Métrique | Description |
|---|---|
| Score moyen global | Moyenne de tous vos scores depuis le début |
| Rang dans la classe | Votre position parmi les étudiants de la classe |
| Tendance | Évolution par rapport à la dernière séance |

---

## 7. Mes cours — Navigation

La sidebar affiche la section **"Mes Cours"** avec la liste de tous les cours de votre classe. Un badge **LIVE** animé signale les cours ayant une séance active.

Cliquer sur un cours ouvre la **page du cours** avec toutes ses séances sous forme de cartes.

### Lire les cartes de séance

| Élément | Description |
|---|---|
| Puce colorée | Rouge = terminée, Verte = en direct, Grise = en attente |
| Titre | Nom de la séance |
| Badge résumé | Résumé disponible (si publié par l'enseignant) |
| Badge quiz | Quiz disponible (si publié par l'enseignant) |
| Bouton Accéder | Ouvre la page détail de la séance |

---

## 8. Page détail d'une séance

Cliquer sur **"Accéder"** ouvre la page complète d'une séance terminée. Elle contient jusqu'à 4 sections selon ce que l'enseignant a publié.

### Support de cours

Si le support a été publié, le nom du fichier est affiché. Contacter votre enseignant pour accéder au fichier complet.

### Résumé du cours

Le résumé généré automatiquement par l'IA est structuré en trois parties :
- Vue d'ensemble et objectifs du cours
- Notions fondamentales et définitions clés
- Synthèse et points essentiels à retenir

Cliquer sur l'en-tête **"Résumé du cours"** pour déplier ou replier la section.

### Quiz QCM

Si le quiz est publié, une interface interactive s'affiche avec les questions.

**Comment répondre :**
1. Lire chaque question et cliquer sur la réponse qui vous semble correcte.
2. Une fois toutes les questions répondues, le bouton **"Valider mes réponses"** s'active.
3. Cliquer sur **"Valider mes réponses (X/Y)"** pour soumettre.
4. Les bonnes réponses s'affichent en vert, vos erreurs en rouge, avec une explication pour chaque question.
5. Votre score, votre rang et l'horodatage de soumission sont affichés.

> Vous pouvez resoumettre le quiz autant de fois que vous le souhaitez. Seule la dernière soumission est conservée.

### Mon engagement

La section **"Mon engagement"** affiche vos métriques personnelles pour cette séance :

| Métrique | Description |
|---|---|
| Score moyen | Votre moyenne d'engagement sur la durée de la séance |
| Présence | Pourcentage de frames où votre visage était détecté |
| Regard | Pourcentage du temps où vous regardiez vers l'écran |
| Expression | Score de positivité de votre expression faciale |

Un graphique d'évolution minute par minute est également disponible.

---

## 9. Profil et compte

### Modifier son profil

Aller dans **Profil** (sidebar ou topbar) pour :
- Modifier votre nom complet et email
- Ajouter ou changer votre photo de profil
- Changer votre mot de passe via **"Changer mon mot de passe"**

### Déconnexion

Cliquer sur **"Se déconnecter"** en bas de la sidebar.

---

## 10. Supprimer ses données biométriques (RGPD)

Vous pouvez exercer votre **droit à l'oubli** (Article 17 du RGPD) à tout moment.

1. Aller dans l'onglet **"Empreinte faciale & RGPD"**.
2. Dans la section **"Droit à l'oubli (Article 17 du RGPD)"**, cliquer sur le bouton rouge **"Supprimer définitivement mon visage et mes données"**.
3. Confirmer la suppression.

Vos données biométriques sont supprimées immédiatement et définitivement. Votre consentement est automatiquement révoqué. Vous devrez ré-enrôler votre visage pour utiliser à nouveau la reconnaissance faciale.


---

### 6. Parcours de Séance Guidé & Nouveautés

1. **Parcours Guidé en 3 Étapes :**
   - *Étape 1 :* Donnez votre consentement RGPD et enregistrez votre visage (*Espace Étudiant > Empreinte faciale*).
   - *Étape 2 :* Validez votre présence en début de séance par reconnaissance faciale.
   - *Étape 3 :* Accédez au cours en direct avec la webcam IA d'engagement active.
2. **Passage du Quiz (10 Questions) :**
   - Répondez aux 10 questions du Quiz directement depuis la page de la séance. Votre score et votre rang sont calculés immédiatement à la soumission.
3. **Téléchargement du Support de Cours :**
   - Téléchargez en un clic le support officiel (PDF/PPTX) mis à disposition par votre enseignant.
4. **Envoi de Réclamations :**
   - En cas de panne matérielle de votre webcam ou de problème de pointage, déposez une réclamation officielle depuis le menu **« Réclamations »**.
