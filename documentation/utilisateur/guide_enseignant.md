# Guide enseignant — Lire le tableau de bord

## Vue d'ensemble du tableau de bord

Le tableau de bord affiche, pour chaque séance, trois blocs d'information :

1. **Présence** — qui est présent, taux de présence.
2. **Engagement** — score d'attention en temps réel et son évolution.
3. **Recommandations** — suggestions pédagogiques générées automatiquement en fin de séance.

🚧 *Capture d'écran du tableau de bord à ajouter une fois l'interface développée.*

## Comprendre le score d'engagement

Le score global combine trois indicateurs pondérés :

| Indicateur | Ce qu'il mesure | Seuil de bon niveau |
|---|---|---|
| Taux de présence | Le visage de l'étudiant est-il détecté à l'écran ? | > 80 % |
| Direction du regard | L'étudiant regarde-t-il l'écran ? | > 70 % |
| Expression | L'expression faciale est-elle positive/attentive ? | > 60 % |
| **Score d'engagement global** | Moyenne pondérée des trois | **> 70 = bon niveau** |

## Comprendre les alertes de décrochage

Une alerte apparaît automatiquement lorsque le score d'engagement d'un étudiant **descend sous 50** pendant **5 minutes consécutives**. Cela signale un décrochage probable — l'enseignant peut alors adapter son rythme ou reformuler une explication.

L'alerte disparaît automatiquement lorsque l'étudiant redevient engagé, ou peut être marquée comme résolue manuellement.

## Lire une recommandation pédagogique

À la fin de chaque séance, le système génère une recommandation textuelle basée sur :
- les moments de décrochage détectés pendant la séance,
- le contenu pédagogique pertinent trouvé dans la base de connaissances du cours.

Chaque recommandation indique ses sources (les passages de cours utilisés pour la générer), consultables en cliquant sur **Voir les sources**.

---
🚧 **TODO** — à compléter une fois l'interface développée :
- [ ] Captures d'écran réelles de chaque bloc du tableau de bord
- [ ] Exemple concret de recommandation générée
- [ ] Procédure pour exporter/imprimer le récapitulatif d'une séance
