# Prise en main — Guide etudiant

Ce guide s'adresse aux **etudiants** utilisant SmartLearn-Presence. Il ne necessite aucune connaissance technique.

---

## 1. Se connecter

1. Ouvrir l'application dans un navigateur web.
2. Saisir son email et son mot de passe.
3. Cliquer sur **"Se connecter"**.

---

## 2. Accorder le consentement RGPD

Avant toute utilisation, l'etudiant doit accorder son consentement a la reconnaissance faciale.

1. Aller dans l'onglet **"Rejoindre un cours"**.
2. Lire attentivement les informations sur le traitement des donnees biometriques.
3. Cliquer sur **"J'accepte"**.

> Vous pouvez retirer votre consentement a tout moment et supprimer vos donnees biometriques via le bouton "Supprimer mes donnees" (Droit a l'oubli RGPD, Article 17).

---

## 3. Enregistrer son visage (Enrolement biometrique)

Avant de pouvoir valider votre presence, vous devez enregistrer votre empreinte faciale une seule fois.

1. Dans l'onglet **"Rejoindre un cours"**, section **"Enregistrer mon visage"**.
2. Autoriser la camera du navigateur si demande.
3. Placer votre visage dans le cadre, bien eclaire et face a la camera.
4. Cliquer sur **"Capturer"** puis confirmer la photo.
5. Un message de confirmation apparait : *"Empreinte faciale enregistree avec succes."*

> Votre empreinte est chiffree (AES-256) avant d'etre stockee — elle ne peut pas etre lue par qui que ce soit.

---

## 4. Valider sa presence

Quand un enseignant lance un cours, un **point rouge clignotant** apparait sur le lien "Rejoindre un cours" dans le menu lateral.

1. Cliquer sur **"Rejoindre un cours"** dans le menu.
2. Selectionner la seance active dans la liste.
3. Placer votre visage dans le cadre de la camera.
4. Cliquer sur **"Capturer"**.
5. Verifier la photo, puis cliquer sur **"Valider ma presence"**.

Le systeme analyse votre visage et affiche le resultat :
- En cas de succes : *"Presence validee ! (Score: 82.4% | Latence: 1.15s)"*
- En cas d'echec : message d'erreur avec le score obtenu

> Une fois votre presence validee, la camera se ferme automatiquement et il n'est plus possible de re-valider pour la meme seance.

---

## 5. Gerer son profil

Dans l'onglet **"Profil"**, vous pouvez :

- Modifier votre nom complet et votre email
- Ajouter ou changer votre photo de profil
- Changer votre mot de passe

> Votre photo de profil est independante de votre empreinte biometrique. Les modifier l'une ne modifie pas l'autre.

---

## 6. Supprimer ses donnees biometriques

Vous pouvez a tout moment exercer votre droit a l'oubli (RGPD Art. 17) :

1. Aller dans **"Rejoindre un cours"** > section **"Mes donnees biometriques"**.
2. Cliquer sur le bouton rouge **"Supprimer mes donnees"**.
3. Confirmer la suppression.

Vos donnees sont supprimees definitivement et le consentement est revoque. Vous devrez reenregistrer votre visage si vous souhaitez utiliser la reconnaissance faciale a nouveau.
