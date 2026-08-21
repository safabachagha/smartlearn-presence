# Foire aux questions — SmartLearn-Presence

---

## Démarrage & Connexion

**L'application ne s'ouvre pas dans le navigateur. Que faire ?**
Vérifier que les trois services sont bien démarrés (microservice IA port 8001, backend port 8000, frontend port 5173). Si un terminal affiche une erreur, relire le guide de démarrage rapide.

---

**J'ai oublié mon mot de passe. Comment le récupérer ?**
Sur la page de connexion, cliquer sur **"Mot de passe oublié ?"** et saisir votre email. Un lien de réinitialisation vous sera envoyé. Si le service email n'est pas configuré, l'administrateur peut retrouver le lien dans la console du backend.

---

**Je me connecte mais je suis redirigé vers une page blanche ou une erreur.**
Votre token JWT a peut-être expiré (durée : 30 minutes). Déconnectez-vous et reconnectez-vous. Si le problème persiste, vider le cache (Ctrl+Shift+R).

---

**Puis-je utiliser l'application depuis mon téléphone ou ma tablette ?**
Oui. L'application est entièrement responsive et accessible depuis n'importe quel navigateur mobile — Chrome (Android) ou Safari (iOS). Aucune installation n'est requise. Ouvrez simplement l'URL de l'application dans votre navigateur mobile.

---

## Reconnaissance faciale & RGPD

**La caméra ne détecte pas mon visage. Que faire ?**
Vérifier l'éclairage — une pièce trop sombre ou un contre-jour empêche la détection. Assurez-vous que votre visage est bien face à la caméra, sans objet l'occultant, et qu'il n'y a qu'une seule personne dans le cadre.

---

**Le système affiche "Empreinte faciale introuvable". Pourquoi ?**
Vous devez enregistrer votre empreinte biométrique avant de valider votre présence. Aller dans l'onglet **"Empreinte faciale & RGPD"** et suivre la procédure d'enrôlement. Vérifiez aussi que votre consentement RGPD est bien activé.

---

**La reconnaissance échoue alors que c'est bien moi.**
Plusieurs causes possibles : éclairage différent de la photo d'enrôlement, port de lunettes absent lors de l'enrôlement, caméra de mauvaise qualité. Solution : supprimer l'empreinte existante et en enregistrer une nouvelle dans vos conditions actuelles.

---

**Mes données biométriques sont-elles stockées sous forme d'image ?**
Non. Votre visage est transformé en un vecteur numérique de 512 dimensions (embedding), puis chiffré avec AES-256-GCM avant stockage. Il est mathématiquement impossible de reconstruire une image à partir de cet embedding.

---

**Un étudiant peut-il valider la présence de quelqu'un d'autre ?**
Non. Le seuil de correspondance est de 0.50 sur une échelle de 0 à 1. Toute tentative avec un autre visage est automatiquement rejetée avec affichage du score obtenu.

---

**Un étudiant refuse la reconnaissance faciale.**
Sans consentement, l'étudiant ne peut pas valider automatiquement. L'enseignant doit utiliser le pointage manuel (saisie de l'email).

---

## Présences & Séances

**La reconnaissance faciale est en panne pendant un cours.**
Le tableau de bord enseignant affiche un bandeau d'alerte rouge. Utiliser le champ de saisie pour entrer l'email de chaque étudiant et valider manuellement. Le cours n'est jamais interrompu.

---

**Un étudiant est présent mais n'apparaît pas dans la liste.**
L'étudiant doit valider sa présence lui-même depuis son espace étudiant. En mode dégradé, l'enseignant peut le pointer manuellement.

---

**Peut-on valider sa présence après la fin de la séance ?**
Non. La validation n'est possible que pendant une séance en statut "En direct".

---

## Engagement

**Le score d'engagement semble anormalement bas.**
Le score dépend de la qualité de la détection faciale. Un éclairage insuffisant ou un mauvais angle font baisser le score. Un score bas ponctuel n'est pas problématique — les alertes ne se déclenchent qu'après **5 minutes consécutives sous le seuil de 50%**.

---

**Quel est le seuil exact de déclenchement d'une alerte d'engagement ?**
Le seuil est de **50%** conformément au cahier des charges. L'alerte se déclenche uniquement si le score reste en dessous de 50% pendant **5 minutes complètes et consécutives**. Une baisse ponctuelle ne déclenche aucune alerte.

---

**L'alerte rouge chez l'étudiant disparaît-elle automatiquement ?**
Non. Le banner d'alerte rouge côté étudiant reste affiché jusqu'à ce qu'il le ferme manuellement en cliquant sur le bouton ✕. Cela garantit que l'étudiant a bien pris connaissance de l'alerte.

---

**Mon étudiant a un score CRITICAL mais semble attentif.**
Le système mesure ce qu'il détecte via la caméra. Un étudiant prenant des notes (tête baissée) ou regardant un second écran peut avoir un score bas. Utilisez le score comme indicateur complémentaire.

---

**L'alerte est transmise à l'enseignant mais le score remonté. L'alerte disparaît-elle ?**
Oui. Les alertes se résolvent automatiquement côté enseignant dès que le score EWMA repasse au-dessus de 50%. L'historique des alertes reste visible pour consultation.

---

## Microsoft Teams

**Le bouton Teams est verrouillé pour les étudiants. Pourquoi ?**
Le système applique un **gating biométrique** : l'accès à Teams n'est débloqué qu'après validation de la présence par reconnaissance faciale. C'est une mesure de sécurité garantissant que seuls les étudiants identifiés participent au cours.

---

**Comment associer un lien Teams à une séance ?**
Lors de la création de la séance (bouton "+ Nouvelle séance"), un champ optionnel **"📹 Lien Teams / Visioconférence"** permet de coller le lien. Il peut être de type Microsoft Teams, Google Meet ou tout autre outil de visioconférence.

---

**L'étudiant a cliqué sur Teams — la webcam d'engagement s'arrête-t-elle ?**
Non. La webcam d'engagement continue de fonctionner dans l'onglet SmartLearn. L'étudiant doit garder les deux onglets ouverts : Teams dans un onglet, SmartLearn dans l'autre.

---

## Comparateur de séances

**Comment accéder au comparateur de séances ?**
Dans le tableau de bord enseignant, cliquer sur le bouton **"Comparer des séances"** dans le bandeau rouge de la séance. Sélectionner 2 à 4 séances pour lancer la comparaison.

---

**Quelles métriques sont comparées ?**
Score d'engagement global, taux de présence, taux de regard focalisé, nombre d'alertes de décrochage, et score moyen au quiz.

---

## Apprentissage Actif RAG (Feedback 👍/👎)

**À quoi servent les boutons 👍 et 👎 sous les recommandations ?**
Ils permettent d'enrichir la base de connaissances de l'IA. Quand vous cliquez sur 👍, la recommandation est injectée dans la base ChromaDB avec la mention "bonne pratique". Les séances futures utiliseront cette recommandation comme inspiration pour générer de meilleures suggestions.

---

**Si plusieurs enseignants valident la même recommandation, qu'est-ce qui se passe ?**
La recommandation devient statistiquement plus présente dans la base vectorielle. Elle remonte plus souvent dans les résultats de recherche sémantique lors des prochaines générations — c'est l'effet "meilleures pratiques validées par le corps professoral".

---

**Le bouton 👍/👎 réapparaît-il si je régénère les recommandations ?**
Oui. À chaque génération, les boutons de feedback sont réinitialisés pour les nouvelles recommandations.

---

## Anonymisation des visages

**À quoi sert le bouton "Masquer visage" dans le tracker webcam ?**
Il applique un flou CSS sur le flux vidéo affiché localement. L'étudiant qui ne veut pas voir son propre visage à l'écran peut l'activer. L'analyse IA n'est pas affectée — les scores restent calculés normalement.

---

**Le flou est-il visible par l'enseignant ou stocké quelque part ?**
Non. Le flou est un effet CSS purement local sur l'écran de l'étudiant. Aucune image floutée n'est transmise au serveur — les frames envoyées restent les originales non modifiées.

---

## RAG — Résumé, Quiz, Recommandations

**Le résumé généré est incomplet ou coupe au milieu d'une phrase.**
Cela peut arriver si le support de cours est très long. Essayer de régénérer. Si le problème persiste, diviser le support en fichiers plus petits.

---

**Le quiz est affiché comme `{"raw_response": "..."}`. Que faire ?**
Le LLM n'a pas produit un JSON valide. Cliquer sur **"Actualiser"** pour régénérer. Si le problème persiste, vérifier que la clé `GEMINI_API_KEY` dans le fichier `.env` est valide.

---

**Les étudiants ne voient pas le résumé/quiz.**
Il faut publier les artefacts explicitement : **"Publier le résumé"** et/ou **"Publier le quiz"** dans le tableau de bord de la séance terminée. Les artefacts sont invisibles par défaut.

---

**Combien de questions contient le Quiz QCM généré ?**
Exactement **10 questions QCM** à 4 choix multiples avec explication pédagogique en français pour chaque réponse.

---

**Les recommandations pédagogiques sont-elles visibles par les étudiants ?**
Non. Elles sont réservées à l'enseignant et ne peuvent pas être publiées aux étudiants.

---

## Navigation & Interface

**La sidebar occupe trop d'espace.**
Cliquer sur la flèche `<` sur le bord droit de la sidebar pour la réduire à 72px (icônes uniquement).

---

**L'interface est en mode clair, je préfère le mode sombre.**
Cliquer sur l'icône lune en haut à droite dans la topbar. Ce choix est sauvegardé dans le navigateur.

---

**Que se passe-t-il si ma connexion Wi-Fi coupe pendant le cours ?**
Le navigateur se reconnecte automatiquement dès que le réseau revient. Votre présence reste comptabilisée et vous n'avez **pas besoin de refaire le scan facial**.

---

**La webcam ne s'active pas sur mobile.**
Sur mobile, la webcam nécessite **HTTPS** en production (les navigateurs bloquent la caméra sur HTTP). En développement local sur le même réseau Wi-Fi, utiliser Chrome sur Android — il autorise la caméra sur les IP locales.
