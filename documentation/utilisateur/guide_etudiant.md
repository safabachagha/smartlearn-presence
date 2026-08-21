# Guide Étudiant — SmartLearn-Presence

Ce guide couvre toutes les fonctionnalités accessibles aux étudiants : connexion depuis n'importe quel appareil (PC, mobile, tablette), consentement RGPD, enrôlement facial, validation de présence, accès à Microsoft Teams, suivi d'engagement, anonymisation du visage, consultation des séances et participation aux quiz.

---

## 1. Se connecter

### Depuis un PC

1. Ouvrir l'URL de l'application dans Chrome ou Firefox.
2. Saisir votre email et mot de passe.
3. Cliquer sur **"Se connecter"**.

### Depuis un mobile ou une tablette

L'application est **entièrement accessible depuis votre téléphone ou tablette** dans le navigateur mobile — sans installation d'application.

1. Ouvrir **Chrome** (Android) ou **Safari** (iPhone/iPad).
2. Saisir l'URL de l'application.
3. Se connecter normalement.

> Pour une meilleure expérience mobile, vous pouvez ajouter l'application à votre écran d'accueil : dans Chrome → menu ⋮ → "Ajouter à l'écran d'accueil" / dans Safari → icône partage → "Sur l'écran d'accueil".

> Si vous avez oublié votre mot de passe, cliquer sur **"Mot de passe oublié ?"** et suivre les instructions reçues par email.

---

## 2. Espace étudiant — Vue d'ensemble

L'espace étudiant comporte deux onglets :

| Onglet | Description |
|---|---|
| **Rejoindre un cours** | Valider sa présence à une séance active |
| **Empreinte faciale & RGPD** | Gérer le consentement et l'enrôlement biométrique |

---

## 3. Consentement RGPD (étape obligatoire)

Avant toute utilisation de la reconnaissance faciale :

1. Aller dans l'onglet **"Empreinte faciale & RGPD"**.
2. Lire la politique de confidentialité.
3. Activer le **toggle** sous *"J'accepte que mon visage soit analysé et converti en signature biométrique chiffrée"*.

Le statut passe à **"Accordé"** (badge vert).

**Vos droits :**
- Révoquer le consentement à tout moment → empreinte supprimée automatiquement.
- Exercer votre **droit à l'oubli** (RGPD Art. 17) depuis ce même onglet.

---

## 4. Enrôler son visage (une seule fois)

1. Aller dans l'onglet **"Empreinte faciale & RGPD"**.
2. Cliquer sur **"Prendre une photo"** (ou uploader une image).
3. Placer votre visage dans le cadre — bien éclairé, face à la caméra.
4. Cliquer sur **"Capturer"** puis **"✓ Enregistrer mon visage"**.

> L'enrôlement est à faire **une seule fois**. Conseil : choisissez une pièce bien éclairée, regardez directement la caméra, sans filtre.

---

## 5. Rejoindre un cours — Parcours en 3 étapes

### Vue selon votre état dans la séance

#### Étape 1 — Empreinte ou consentement manquant

Un bandeau orange vous guide vers l'onglet RGPD pour compléter votre profil biométrique.

Le bouton Teams est **verrouillé** : `[🔒 Teams verrouillé (Validation requise)]`

#### Étape 2 — Présence non encore validée

La webcam s'active pour la reconnaissance faciale.

1. Placer votre visage dans le cadre de capture.
2. Cliquer sur **"Valider ma présence"**.

Résultats possibles :
- ✅ **Succès** — *"Présence validée ! (Score: 82.4%)"*
- ❌ **Échec** — score trop bas, essayez dans un meilleur éclairage

Une fois validé, le passage à l'étape 3 est automatique.

#### Étape 3 — Présence validée (cours en direct)

- La **webcam d'engagement IA** s'active automatiquement.
- Le bouton Teams se **déverrouille** : `[📹 Rejoindre la réunion Teams]`
- Vos métriques d'attention s'affichent en temps réel.

---

## 6. Accéder à Microsoft Teams (gating biométrique)

Si votre enseignant a associé un lien Teams à la séance, le bouton **[📹 Rejoindre la réunion Teams]** apparaît **uniquement après validation de votre présence**.

**Fonctionnement :**

| État | Bouton affiché |
|---|---|
| Présence NON validée | `[🔒 Teams verrouillé (Validation requise)]` — désactivé |
| Présence validée | `[📹 Rejoindre la réunion Teams]` — actif, ouvre Teams dans un nouvel onglet |

> **Important :** Après avoir cliqué sur le bouton Teams, gardez l'onglet SmartLearn ouvert. La webcam d'engagement continue d'analyser votre attention en tâche de fond pendant que vous êtes dans la réunion Teams.

---

## 7. Suivi d'engagement en direct

### Tracker webcam

Pendant la séance, une frame est capturée et analysée toutes les **5 secondes**. L'interface affiche :

- **Score d'engagement** instantané (0–100) avec jauge circulaire colorée
- **Visage détecté** : pourcentage de présence
- **Direction du regard** : Sur l'écran ✅ ou Détourné ⚠️
- **Émotion dominante** : neutre, happy, surprise...
- **Historique** des 20 dernières mesures (barres colorées)
- **Niveau d'attention** : Excellente / Bonne / Moyenne / Faible / Critique

### Alerte de baisse d'attention

Si votre score reste **en dessous de 50% pendant 5 minutes consécutives**, un banner rouge s'affiche :

```
⚠️ Alerte Baisse d'Attention Prolongée
Votre score est resté sous 50% pendant 5 minutes.
Une notification a été transmise à l'enseignant.
```

Ce banner reste affiché jusqu'à ce que vous le fermiez manuellement (bouton ✕). Il ne disparaît pas automatiquement.

> Pour faire disparaître l'alerte : regardez vers l'écran, assurez-vous que votre visage est bien visible et bien éclairé.

---

## 8. Anonymiser son visage (Flou RGPD)

Pendant la séance, vous pouvez activer un **flou visuel** sur votre webcam pour masquer votre apparence à l'écran, sans interrompre l'analyse IA.

Cliquer sur le bouton **"Masquer visage"** sous la webcam :

- **Flou désactivé** : votre visage est visible normalement
- **Flou actif** : `[🎭 Flou actif]` — votre visage est flouté sur votre écran

> **Note importante :** Le flou est uniquement visuel (sur votre écran). L'IA continue d'analyser les frames originales pour calculer votre score d'engagement. Vos scores ne sont donc pas affectés.

---

## 9. Mes cours — Navigation

La sidebar affiche **"Mes Cours"** avec un badge **LIVE** animé pour les cours avec une séance active.

### Cartes de séance

| Élément | Description |
|---|---|
| 🔴 Point rouge | Séance terminée |
| 🟢 Point vert | Séance en direct |
| ⏳ Point gris | Séance en attente |
| Badge résumé | Résumé disponible |
| Badge quiz | Quiz disponible |

---

## 10. Page détail d'une séance

### Support de cours

Nom du fichier publié par l'enseignant — téléchargeable directement.

### Résumé du cours

Résumé IA structuré en 3 parties :
- 📖 Vue d'ensemble et objectifs
- 💡 Notions fondamentales
- 🎯 Points à retenir

Cliquer sur l'en-tête pour déplier/replier.

### Quiz QCM (10 questions)

1. Cliquer sur chaque réponse pour la sélectionner.
2. Cliquer sur **"Valider mes réponses (X/Y)"**.
3. Les corrections s'affichent : bonnes réponses en vert, erreurs en rouge avec explication.
4. Score, rang et horodatage affichés immédiatement.

> Vous pouvez resoumettre le quiz — seule la dernière soumission est conservée.

### Mon engagement

| Métrique | Description |
|---|---|
| Score moyen | Moyenne d'engagement sur la séance |
| Présence | % de frames avec visage détecté |
| Regard | % du temps regardant l'écran |
| Expression | Score de positivité de l'expression |

---

## 11. Profil et compte

Aller dans **Profil** pour modifier nom, email, photo, mot de passe.

**Déconnexion :** bouton "Se déconnecter" en bas de la sidebar.

---

## 12. Supprimer ses données biométriques (RGPD Art. 17)

1. Aller dans **"Empreinte faciale & RGPD"**.
2. Section **"Droit à l'oubli"** → bouton rouge **"Supprimer définitivement mon visage"**.
3. Confirmer.

Données supprimées immédiatement et définitivement. Consentement révoqué automatiquement.

---

## 13. Déposer une réclamation

En cas de problème (panne webcam, présence non enregistrée, etc.) :

1. Aller dans **Notifications** depuis la sidebar.
2. Utiliser la section **"Réclamations"** pour soumettre une demande.
3. L'enseignant et l'administration reçoivent votre réclamation et peuvent la traiter.

---

## Conseils pratiques

| Situation | Conseil |
|---|---|
| Score d'engagement bas | Vérifiez l'éclairage, regardez vers l'écran, évitez les objets devant votre visage |
| Reconnaissance faciale échoue | Bonne luminosité frontale, visage de face, pas de lunettes de soleil |
| Teams verrouillé | Complétez d'abord le scan facial de présence |
| Alerte rouge affichée | Fermer manuellement le banner (✕) et améliorer votre position |
| Application sur mobile | Utiliser Chrome (Android) ou Safari (iOS) pour la compatibilité webcam complète |
