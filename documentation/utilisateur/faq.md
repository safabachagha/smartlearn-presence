# Foire aux questions — SmartLearn-Presence

---

## Démarrage & Connexion

**L'application ne s'ouvre pas dans le navigateur. Que faire ?**
Vérifier que les trois terminaux sont bien démarrés (microservice IA, backend, frontend). L'application est accessible sur http://localhost:5173. Si un terminal affiche une erreur, relire le guide de prise en main.

---

**J'ai oublié mon mot de passe. Comment le récupérer ?**
Sur la page de connexion, cliquer sur **"Mot de passe oublié ?"** et saisir votre email. Un lien de réinitialisation vous sera envoyé. Si le service email n'est pas configuré, l'administrateur peut retrouver le lien dans la console du backend (Terminal 2).

---

**Je me connecte mais je suis redirigé vers une page blanche ou une erreur. Pourquoi ?**
Votre token de connexion a peut-être expiré (durée de vie : 30 minutes). Essayez de vous déconnecter puis de vous reconnecter. Si le problème persiste, vider le cache du navigateur (Ctrl + Shift + R).

---

## Reconnaissance faciale & RGPD

**La caméra ne détecte pas mon visage. Que faire ?**
Vérifier l'éclairage — une pièce trop sombre ou un contre-jour (fenêtre derrière vous) empêche la détection. Assurez-vous que votre visage est bien face à la caméra, sans objet l'occultant (masque, casquette très basse), et qu'il n'y a qu'une seule personne dans le cadre.

---

**Le système affiche "Empreinte faciale introuvable". Pourquoi ?**
Vous devez enregistrer votre empreinte biométrique avant de pouvoir valider votre présence. Aller dans l'onglet **"Empreinte faciale & RGPD"** et suivre la procédure d'enrôlement. Si vous avez déjà enrôlé votre visage mais le message persiste, votre consentement a peut-être été révoqué — réactivez-le d'abord.

---

**La reconnaissance échoue alors que c'est bien moi. Pourquoi ?**
Plusieurs causes possibles :
- L'éclairage est très différent entre la photo d'enrôlement et la photo actuelle.
- Vous portez des lunettes ou accessoires absents lors de l'enrôlement.
- La qualité de la caméra est insuffisante ou la photo est floue.

Solution : supprimer l'empreinte existante et en enregistrer une nouvelle dans les conditions actuelles d'éclairage et d'apparence.

---

**J'ai accordé le consentement mais le bouton d'enrôlement n'apparaît pas.**
Après avoir activé le toggle de consentement, la page se met à jour automatiquement et la section d'enrôlement apparaît. Si ce n'est pas le cas, rafraîchir la page (F5).

---

**Mes données biométriques sont-elles stockées sous forme d'image ?**
Non. Votre visage est transformé en un vecteur numérique de 512 dimensions (embedding), puis chiffré avec l'algorithme AES-256-GCM avant d'être stocké. Il est mathématiquement impossible de reconstruire une image de votre visage à partir de cet embedding chiffré.

---

**Un étudiant peut-il valider la présence de quelqu'un d'autre ?**
Non. Le système compare l'embedding facial de la photo prise en direct avec l'embedding de référence enregistré lors de l'enrôlement. Le seuil de correspondance est de 0.50 (sur une échelle de 0 à 1). Toute tentative avec un autre visage sera automatiquement rejetée avec affichage du score obtenu.

---

**Un étudiant refuse la reconnaissance faciale. Que se passe-t-il ?**
Le consentement est strictement individuel et facultatif. Sans consentement, l'étudiant ne peut pas valider sa présence automatiquement. L'enseignant doit alors utiliser le pointage manuel (saisie de l'email).

---

## Présences & Séances

**La reconnaissance faciale est en panne pendant un cours. Que faire ?**
Le tableau de bord de l'enseignant affiche automatiquement un bandeau d'alerte rouge. Utiliser le champ de saisie apparu pour entrer l'email de chaque étudiant présent et valider manuellement. Le cours n'est jamais interrompu.

---

**La photo d'un étudiant dans la liste de présences ne correspond pas à son profil actuel. Est-ce normal ?**
Oui, c'est voulu. La photo affichée est celle prise au moment exact de la validation (preuve légale indépendante). Même si l'étudiant change sa photo de profil par la suite, la photo de présence reste inchangée.

---

**Un étudiant est présent physiquement mais n'apparaît pas dans la liste. Que faire ?**
L'étudiant doit valider sa présence lui-même depuis son espace étudiant. Si le service Vision est indisponible, l'enseignant peut le pointer manuellement via le mode dégradé (saisie de l'email dans le bandeau jaune).

---

**Peut-on valider sa présence après la fin de la séance ?**
Non. La validation de présence n'est possible que pendant qu'une séance est en statut "En direct". Une séance terminée ne peut plus recevoir de nouvelles présences.

---

## Engagement

**Le score d'engagement semble anormalement bas. Pourquoi ?**
Le score dépend de la qualité de la détection faciale. Un éclairage insuffisant, une caméra de mauvaise qualité ou un angle défavorable peuvent faire baisser le score. Un score bas ponctuel n'est pas problématique — c'est pourquoi les alertes ne se déclenchent qu'après 5 minutes consécutives sous le seuil de 60%.

---

**L'alerte d'engagement se déclenche dès le début d'une séance. Est-ce normal ?**
Non. L'alerte nécessite au moins 2 enregistrements dans une fenêtre de 5 minutes. Si elle se déclenche très tôt, vérifier que le microservice IA (Terminal 1) est bien démarré et que les étudiants ont bien accordé leur consentement.

---

**Mon étudiant a un score CRITICAL mais semble attentif en cours. Que faire ?**
Le système mesure ce qu'il peut détecter via la caméra. Un étudiant prenant des notes sur papier (tête baissée) ou regardant un second écran peut avoir un score bas sans être distrait. Utiliser le score comme indicateur complémentaire, pas comme seul outil d'évaluation.

---

## RAG — Résumé, Quiz, Recommandations

**Le résumé généré est incomplet ou coupe au milieu d'une phrase.**
Cela peut arriver si le support de cours est très long et dépasse la limite de tokens du LLM. Essayer de régénérer le résumé — si le problème persiste, diviser le support de cours en fichiers plus petits et les uploader séparément.

---

**Le quiz est affiché comme `{"raw_response": "..."}`. Que faire ?**
Le LLM n'a pas produit un JSON valide. Cliquer sur **"Régénérer le quiz"** pour relancer la génération. Si le problème persiste, vérifier que la clé `GEMINI_API_KEY` dans le fichier `.env` est valide et n'a pas expiré.

---

**Les étudiants ne voient pas le résumé/quiz alors que je l'ai généré.**
Il faut **publier** les artefacts explicitement. Dans le tableau de bord de la séance terminée, cliquer sur **"Publier le résumé"** et/ou **"Publier le quiz"**. Les artefacts sont invisibles par défaut jusqu'à publication.

---

**Les recommandations pédagogiques ne sont pas visibles par les étudiants. Est-ce normal ?**
Oui, c'est voulu. Les recommandations sont réservées à l'enseignant et ne sont jamais publiées aux étudiants. Elles sont consultables uniquement depuis le tableau de bord enseignant.

---

## Navigation & Interface

**En cliquant sur un cours dans la sidebar, je ne vois plus les séances directement. Est-ce normal ?**
Oui. Cliquer sur un cours ouvre une page dédiée (`/enseignant/cours/:id`) affichant toutes les séances sous forme de cartes. La sidebar ne déplie plus l'arbre des séances — c'est le nouveau comportement depuis la version 2.

---

**Le bouton `+` dans la sidebar n'ouvre pas le formulaire de création.**
Vérifiez que vous êtes bien sur la page `/tableau-de-bord`. Si vous venez d'arriver sur cette page depuis un autre endroit, attendez 1-2 secondes que le composant soit chargé. Si le problème persiste, recharger la page.

---

**L'interface est en mode clair mais je préfère le mode sombre.**
Cliquer sur l'icône en haut à droite dans la topbar pour basculer entre mode clair et mode sombre. Ce choix est sauvegardé dans le navigateur.

---

**La sidebar occupe trop d'espace. Comment la réduire ?**
Cliquer sur la flèche (`<`) visible sur le bord droit de la sidebar pour la réduire. Elle affiche uniquement les icônes. Cliquer à nouveau pour la déplier.


---

### 26. Que se passe-t-il si la caméra d'un étudiant est en panne ?
L'enseignant peut valider sa présence manuellement d'un simple clic sur le bouton **`+ Pointer`** dans son tableau de bord. L'étudiant peut également soumettre une réclamation officielle dans l'onglet **« Réclamations »**.

### 27. Combien de questions contient le Quiz QCM généré par l'IA ?
Chaque Quiz généré à partir du support de cours contient **exactement 10 questions QCM** à choix multiples avec 4 options et une explication pédagogique en français.

### 28. Que se passe-t-il si ma connexion Wi-Fi coupe pendant le cours ?
Votre navigateur se reconnecte automatiquement en arrière-plan dès que le réseau revient. Votre présence reste comptabilisée et vous n'avez **pas besoin de refaire le scan facial**.
