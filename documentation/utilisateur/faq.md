# Foire aux questions

**La caméra ne détecte pas les étudiants, que faire ?**
Vérifier l'éclairage de la salle et que les étudiants ne sont pas trop éloignés de l'écran. Le système nécessite un visage clairement visible pour fonctionner.

**Un étudiant refuse la reconnaissance faciale, est-ce possible ?**
Oui — le consentement est obligatoire et individuel (`consent_given` dans son profil). Sans consentement, l'étudiant n'est pas suivi par reconnaissance faciale ; sa présence doit être gérée manuellement.

**Le score d'engagement me semble faussé, pourquoi ?**
Le score dépend de la qualité de la détection faciale (éclairage, angle de caméra). Un score bas ponctuel n'est pas forcément un décrochage réel — c'est pourquoi l'alerte n'apparaît qu'après 5 minutes consécutives sous le seuil.

**Les données biométriques sont-elles stockées en clair ?**
Non, les embeddings faciaux sont chiffrés (AES-256) et ne sont jamais stockés sous forme d'image brute — voir [`architecture.md`](../technique/architecture.md#sécurité--rgpd).

**Comment supprimer les données d'un étudiant ?**
🚧 *TODO — procédure à documenter une fois la fonctionnalité de suppression RGPD implémentée côté technique (`SupprimerEmbedding()`, voir base_de_donnees.md).*

---
🚧 Cette FAQ doit être enrichie au fil des retours réels des enseignants testeurs.
