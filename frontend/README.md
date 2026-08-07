# SmartLearn Presence — Frontend

Nouveau frontend web pour **SmartLearn Presence**, développé en **React + Vite + Tailwind CSS**
pour remplacer le prototype Streamlit initial par une véritable application web interactive
(navigation instantanée sans rechargement de page, webcam en direct, notifications, animations
d'état), tout en reprenant fidèlement l'identité visuelle de l'intranet **ESPRIT-ARP** (rouge
#E31E24, cartes à bordure rouge, sidebar « INTRANET », badges de statut).

## Fonctionnalités interactives

- **Logo ESPRIT réel** partout (sidebar, page de connexion, icône d'onglet du navigateur) —
  utilise l'asset officiel fourni, pas une reconstitution textuelle.
- **Palette de commandes** (`Ctrl/Cmd + K`) pour naviguer instantanément entre les pages, comme
  dans un vrai outil professionnel.
- **Thème clair/sombre** fonctionnel (icône lune, comme sur l'intranet ESPRIT-ARP).
- **Capture webcam en direct** avec viseur biométrique et animation de scan, pour l'enrôlement
  facial et le pointage de présence (repli par fichier si pas de caméra).
- **Tableau de bord d'engagement** (élève : évolution personnelle + classement façon
  "Résultat" ESPRIT-ARP ; enseignant : moyenne par séance + classement de la classe), avec
  graphiques (`recharts`).
- **Recommandations pédagogiques (RAG)** : fil de suggestions personnalisées + assistant
  conversationnel, pensés pour brancher le pipeline RAG du projet.
- Notifications toast, transitions de page, présence en direct avec sondage automatique.

Les pages **Engagement** et **Recommandations IA** appellent des routes (`/engagement/...`,
`/recommendations/...`) qui n'existent pas encore côté backend au moment de la livraison de ce
frontend : elles affichent alors un bandeau bleu « Données de démonstration » et un jeu de
données d'exemple, pour que l'interface soit présentable dès maintenant sans jamais faire
croire à des données réelles. Elles se connecteront automatiquement dès que ces routes seront
implémentées côté API.

## Pourquoi ce changement de techno

Le prototype Streamlit permettait de valider rapidement les échanges avec le backend FastAPI,
mais son modèle de rendu (rerun complet de la page à chaque interaction) limite fortement
l'interactivité : pas de flux vidéo natif pour la reconnaissance faciale, pas de transitions,
navigation par rechargement. Une SPA React répond directement à l'exigence d'interactivité pour
les deux profils (étudiant et enseignant) — captures webcam en direct, mise à jour en temps réel
des présences, retours visuels animés — sans rien changer côté backend.

## Démarrage

```bash
cd frontend
npm install
cp .env.example .env   # ajustez l'URL de l'API si besoin
npm run dev            # http://localhost:5173
```

Le backend FastAPI doit tourner sur `http://localhost:8000` (voir `VITE_API_BASE_URL`).
La reconnaissance faciale en direct nécessite `https://` ou `localhost` pour l'accès à la
caméra (contrainte navigateur), donc `npm run dev` sur `localhost` fonctionne nativement.

## Contrat API repris à l'identique

Toutes les routes appelées dans `src/lib/api.js` reprennent exactement celles de l'ancien
`frontend/utils/api_client.py` :

| Fonctionnalité | Route |
|---|---|
| Connexion | `POST /auth/login` (form-urlencoded) |
| Utilisateur courant | `GET /auth/me` |
| Inscription | `POST /auth/register` |
| Consentement RGPD | `POST /auth/consent` |
| Créer une séance | `POST /sessions/` |
| Historique des séances | `GET /sessions/history` |
| Démarrer / terminer | `PATCH /sessions/{id}/start` `/end` |
| Détail d'une séance | `GET /sessions/{id}` |
| Séances actives (étudiant) | `GET /sessions/active/all` |
| Rejoindre une séance | `POST /sessions/{id}/join` (multipart) |
| Enrôlement facial | `POST /vision/register-face` (multipart) |
| Suppression biométrique | `DELETE /vision/face` |
| Statut du service vision | `GET /vision/status` |

Deux routes sont appelées en plus pour la page **Configuration** de l'enseignant :
`GET /configs` et `PATCH /configs`. Si elles ne sont pas encore implémentées côté backend,
la page affiche des valeurs par défaut sans planter (à brancher quand le endpoint existera).

Quatre routes supplémentaires sont prévues pour les pages **Engagement** et
**Recommandations IA** : `GET /engagement/me`, `GET /engagement/class`,
`GET /recommendations/me`, `POST /recommendations/ask`. Même logique : tant qu'elles ne
répondent pas, les pages basculent sur des données de démonstration clairement annoncées.

Le pointage manuel en mode dégradé (service vision indisponible) reste, comme dans la version
Streamlit, un retour visuel local — à relier à une vraie route backend si vous en créez une.

## Structure

```
src/
  lib/api.js              client HTTP (fetch) — un point d'entrée unique vers l'API
  context/AuthContext.jsx  session JWT (stockée en localStorage) + utilisateur courant
  context/ToastContext.jsx notifications (remplace st.success/st.error de Streamlit)
  components/
    Sidebar.jsx, Topbar.jsx, Layout.jsx   ossature de l'intranet
    Card.jsx, Badge.jsx                   éléments visuels réutilisables
    ScanCapture.jsx                       capture webcam/fichier + animation de scan
  pages/
    AuthPage.jsx           connexion / inscription
    ProfilePage.jsx        profil utilisateur
    TeacherDashboard.jsx   création & pilotage des séances, présences en direct
    StudentSpace.jsx       rejoindre un cours + consentement RGPD + enrôlement facial
    SettingsPage.jsx       configuration (seuil de reconnaissance, etc.)
```

## Build de production

```bash
npm run build      # génère dist/
npm run preview    # sert le build localement pour vérification
```
