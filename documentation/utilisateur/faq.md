# Foire aux questions

---

**La camera ne detecte pas mon visage, que faire ?**
Verifier l'eclairage — une piece trop sombre ou un contre-jour (fenetres derriere vous) peut empecher la detection. Assurez-vous que votre visage est bien face a la camera et qu'il n'y a qu'une seule personne dans le cadre.

---

**Le systeme dit "Empreinte faciale introuvable". Pourquoi ?**
Vous devez enregistrer votre empreinte biometrique une fois avant de pouvoir valider votre presence. Allez dans l'onglet "Rejoindre un cours" > section "Enregistrer mon visage".

---

**La reconnaissance echoue alors que c'est bien moi. Pourquoi ?**
Plusieurs raisons possibles :
- L'eclairage est trop different entre la photo d'enrolement et la photo de validation.
- Vous portez des lunettes ou une casquette que vous n'aviez pas lors de l'enrolement.
- La photo est trop floue.
Solution : supprimer votre empreinte et en enregistrer une nouvelle dans les conditions actuelles.

---

**Un etudiant refuse la reconnaissance faciale, est-ce possible ?**
Oui — le consentement est obligatoire et individuel. Sans consentement, l'etudiant ne peut pas valider sa presence via reconnaissance faciale. L'enseignant doit alors le pointer manuellement.

---

**La reconnaissance faciale est en panne pendant un cours. Que faire (enseignant) ?**
Le systeme bascule automatiquement en mode degrade. Un bandeau jaune apparait dans votre tableau de bord avec un champ de saisie. Entrez l'email de chaque etudiant present et cliquez "Pointer". Le cours n'est jamais interrompu.

---

**La photo de l'etudiant dans la liste de presences ne correspond pas a son profil actuel. Est-ce normal ?**
Oui, c'est voulu. La photo affichee est celle prise au moment exact de la validation de presence (preuve legale). Si l'etudiant change sa photo de profil apres le cours, la photo de presence reste inchangee.

---

**Un etudiant peut-il valider la presence de quelqu'un d'autre (fraude) ?**
Non. Le systeme compare l'empreinte faciale enregistree lors de l'enrolement avec la photo prise en direct. Le seuil de similarite est fixe a 0.60 (sur une echelle de 0 a 1). Une similarite inferieure est automatiquement rejetee avec affichage du score obtenu.

---

**Les donnees biometriques sont-elles stockees en clair ?**
Non. Les empreintes faciales sont chiffrees (AES-256-GCM) avant d'etre stockees dans la base de donnees. Elles ne sont jamais stockees sous forme d'image brute. Voir la documentation technique pour les details.

---

**Comment supprimer les donnees biometriques d'un etudiant ?**
L'etudiant peut le faire lui-meme depuis son espace : "Rejoindre un cours" > bouton "Supprimer mes donnees". Cela supprime l'empreinte chiffree et revoque le consentement RGPD (Article 17 — Droit a l'oubli).

---

**Le score d'engagement me semble fausse, pourquoi ?**
Le score depend de la qualite de la detection faciale (eclairage, angle de camera). Un score bas ponctuel n'est pas necessairement un decrochage reel — c'est pourquoi l'alerte n'apparait qu'apres 5 minutes consecutives sous le seuil.

---

**L'heure affiichee dans l'historique des seances est decalee. Est-ce normal ?**
Non, ce serait un probleme de configuration. Le systeme corrige automatiquement le fuseau horaire (les dates stockees en UTC sont converties vers l'heure locale de votre navigateur). Si l'heure reste incorrecte, verifier le fuseau horaire de votre systeme d'exploitation.
