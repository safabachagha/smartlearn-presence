# Module 6 — Frontend (Interfaces Utilisateur)

## Vue d'ensemble

Le frontend est une **Single Page Application (SPA)** construite avec React 18 et Vite. Il expose trois espaces distincts selon le rôle de l'utilisateur connecté : un espace enseignant, un espace étudiant et un espace administrateur. La navigation, l'authentification et le contrôle d'accès sont entièrement gérés côté client via React Router et un contexte d'authentification global.

---

## Stack technique

| Technologie | Version | Rôle |
|---|---|---|
| React | 18.3 | Bibliothèque UI principale |
| Vite | 5.4 | Bundler et serveur de développement |
| React Router DOM | 6.26 | Routage SPA côté client |
| Tailwind CSS | 3.4 | Styling utilitaire |
| Recharts | 2.12 | Graphiques (engagement, timeline, barres) |
| Lucide React | 0.436 | Icônes SVG |

Le frontend communique exclusivement avec le backend via HTTP REST. Aucune bibliothèque de gestion d'état globale (Redux, Zustand) n'est utilisée — l'état est géré localement dans chaque page avec `useState` et `useCallback`, complété par trois contextes React globaux.

---

## Structure des fichiers

```
frontend/src/
├── App.jsx                         # Routeur principal + guards d'authentification
├── main.jsx                        # Point d'entrée React
├── index.css                       # Styles globaux Tailwind
├── context/
│   ├── AuthContext.jsx             # Gestion du token JWT + profil utilisateur
│   ├── ThemeContext.jsx            # Mode clair / sombre (localStorage)
│   └── ToastContext.jsx            # Notifications toast globales
├── lib/
│   └── api.js                      # Client HTTP centralisé — toutes les routes API
├── components/
│   ├── Layout.jsx                  # Coquille principale (Sidebar + Topbar + contenu)
│   ├── Sidebar.jsx                 # Navigation latérale avec arbre hiérarchique
│   ├── Topbar.jsx                  # Barre supérieure (titre, avatar, thème)
│   ├── Card.jsx                    # Composant carte réutilisable
│   ├── Badge.jsx                   # Badge de statut
│   ├── ScanCapture.jsx             # Capture webcam / upload photo
│   ├── EngagementWebcamTracker.jsx # Tracker d'engagement en direct (webcam)
│   ├── EngagementTimelineChart.jsx # Graphique timeline d'engagement
│   ├── CommandPalette.jsx          # Palette de commandes (Ctrl+K)
│   └── PageTransition.jsx          # Animation de transition entre pages
└── pages/
    ├── AuthPage.jsx                # Connexion / inscription / reset mot de passe
    ├── ProfilePage.jsx             # Profil utilisateur + avatar
    ├── ChangePasswordPage.jsx      # Changement de mot de passe
    ├── TeacherDashboard.jsx        # Tableau de bord enseignant (séances + RAG)
    ├── TeacherCoursePage.jsx       # Page cours enseignant (liste des séances)
    ├── ClassesPage.jsx             # Gestion des classes et cours (enseignant)
    ├── EngagementPage.jsx          # Tableau d'engagement (enseignant + étudiant)
    ├── SettingsPage.jsx            # Paramètres de configuration (enseignant)
    ├── AdminDashboard.jsx          # Espace administration scolarité
    ├── StudentSpace.jsx            # Espace étudiant — rejoindre cours + RGPD
    ├── StudentCoursePage.jsx       # Page cours étudiant (liste des séances)
    ├── StudentSessionView.jsx      # Vue détaillée d'une séance (résumé, quiz, engagement)
    └── RecommendationsPage.jsx     # Recommandations pédagogiques (étudiant)
```

---

## Routage et contrôle d'accès

**Fichier :** `src/App.jsx`

Le routeur définit toutes les routes de l'application avec deux composants de protection :

**`RequireAuth`** — bloque toute route si l'utilisateur n'est pas authentifié et redirige vers `/connexion`.

**`RequireRole`** — vérifie que le rôle de l'utilisateur connecté correspond au rôle requis. En cas d'échec, redirige vers `/profil`.

**`RoleHomeRedirect`** — redirige automatiquement chaque rôle vers sa page d'accueil naturelle après connexion :

| Rôle | Redirection |
|---|---|
| `admin` | `/admin` |
| `teacher` | `/tableau-de-bord` |
| `student` | `/espace-etudiant` |

### Table des routes

| Route | Page | Rôles autorisés |
|---|---|---|
| `/connexion` | `AuthPage` | Public |
| `/reset-password` | `AuthPage` (mode reset) | Public |
| `/profil` | `ProfilePage` | Tous |
| `/changer-mot-de-passe` | `ChangePasswordPage` | Tous |
| `/tableau-de-bord` | `TeacherDashboard` | `teacher` |
| `/classes` | `ClassesPage` | `teacher`, `admin` |
| `/enseignant/cours/:courseId` | `TeacherCoursePage` | `teacher` |
| `/engagement` | `EngagementPage` | `teacher`, `student` |
| `/configuration` | `SettingsPage` | `teacher` |
| `/admin` | `AdminDashboard` | `admin` |
| `/espace-etudiant` | `StudentSpace` | `student` |
| `/etudiant/cours/:courseId` | `StudentCoursePage` | `student` |
| `/etudiant/seances/:sessionId` | `StudentSessionView` | `student` |
| `/recommandations` | `RecommendationsPage` | `student` |

---

## Contextes globaux

### AuthContext — `src/context/AuthContext.jsx`

Gère l'état d'authentification de toute l'application. Le token JWT est persisté dans `localStorage` sous la clé `smartlearn.token`.

| Valeur exposée | Type | Description |
|---|---|---|
| `token` | string | JWT Bearer actif |
| `user` | object | Profil complet (`id`, `email`, `role`, `consent_given`, `has_face`, etc.) |
| `isAuthenticated` | boolean | `true` si token ET user présents |
| `loading` | boolean | `true` pendant la vérification initiale (affiche le splash screen) |
| `login(email, password)` | fonction | Appelle `/auth/login` puis `/auth/me`, stocke le token |
| `logout()` | fonction | Vide localStorage, token et user |
| `refreshUser()` | fonction | Recharge le profil depuis `/auth/me` (après modification) |

### ThemeContext — `src/context/ThemeContext.jsx`

Gère le mode clair/sombre. Le choix est persisté dans `localStorage` sous `smartlearn.theme` et appliqué via la classe `dark` sur `<html>`.

### ToastContext

Fournit une fonction `toast.success()` et `toast.error()` accessible dans toutes les pages pour afficher des notifications non bloquantes.

---

## Client API — `src/lib/api.js`

Toutes les requêtes HTTP sont centralisées dans un objet `api`. Chaque méthode est une fonction qui appelle `request()`, un wrapper autour de `fetch` qui :

- Ajoute automatiquement l'en-tête `Authorization: Bearer <token>`.
- Gère les timeouts (15 secondes).
- Parse les réponses JSON.
- Lève une `ApiError` avec le message de détail du backend en cas d'erreur HTTP.

La `BASE_URL` est configurable via la variable d'environnement `VITE_API_BASE_URL` (défaut : `http://localhost:8000/api/v1`).

---

## Layout et navigation

**Fichier :** `src/components/Layout.jsx`

Toutes les pages utilisent le composant `Layout` qui fournit :

- La **sidebar** latérale (rétractable, persistée)
- La **topbar** supérieure (titre, breadcrumb, avatar, toggle thème)
- Un mode de navigation alternatif **horizontal** (barre de navigation en haut, sans sidebar) — persisté dans `localStorage` sous `smartlearn.layout`
- La **palette de commandes** (Ctrl+K)
- Les animations de transition entre pages

La sidebar est **rétractable** — un bouton réduit sa largeur de 256px à 72px, affichant uniquement les icônes. Le comportement est adapté au mobile avec un fond sombre (overlay).

---

## Espace Enseignant

### Tableau de bord — `TeacherDashboard`

Page principale de l'enseignant. Elle s'organise autour d'une séance active ou récente et regroupe :

**Gestion de séance :**
- Création d'une nouvelle séance (modal avec titre + cours associé).
- Démarrage (`pending` → `active`) et fin de séance (`active` → `ended`).
- Un polling automatique toutes les 5 secondes rafraîchit les présences, le score d'engagement, la timeline et les alertes.

**Données en temps réel :**
- KPI Cards : score d'engagement global, taux de présence, nombre d'étudiants présents, nombre d'alertes actives.
- Graphique timeline de l'engagement (courbe minute par minute).
- Liste des étudiants avec statut présent/absent, score individuel et accès à un modal de détail.

**Module RAG :**
- Upload du support de cours (PDF/PPTX/DOCX) pour indexation.
- Génération manuelle du résumé, du quiz et des recommandations.
- Contrôle de publication indépendant pour chaque artefact (résumé, quiz, PDF).
- Résultats des soumissions de quiz par les étudiants (tableau avec classement).
- Les artefacts sauvegardés sont rechargés depuis la BDD au démarrage (`ragSavedArtifacts`).

**Sidebar hiérarchique (`TeacherHierarchicalNav`) :**
La sidebar de l'enseignant affiche un arbre navigable : Classe → Cours → Séances. Chaque niveau se charge à la demande au clic (lazy loading). Un bouton `+` à côté de chaque cours permet de créer une nouvelle séance directement.

### Page cours enseignant — `TeacherCoursePage`

Affiche toutes les séances d'un cours donné sous forme de cartes. Depuis cette page, l'enseignant peut créer une nouvelle séance, accéder au tableau de bord d'une séance active, ou consulter le détail d'une séance terminée.

### Gestion des classes — `ClassesPage`

Accessible aux enseignants et admins. Permet de :
- Créer, modifier et supprimer des classes (nom + niveau).
- Créer et modifier des cours rattachés à une classe.
- Attribuer ou retirer des étudiants d'une classe.

Chaque classe est affichée sous forme de carte. La sélection d'une carte ouvre un panneau de détails en dessous de la grille (sans rechargement de page) affichant les cours et la liste des étudiants inscrits.

### Page d'engagement enseignant — `EngagementPage` (vue Teacher)

Affiche les métriques agrégées de la classe :
- Score moyen, taux d'étudiants au-dessus du seuil, meilleur score, nombre d'alertes actives.
- Graphique d'évolution par séance (AreaChart avec lignes de référence à 60%, 70%, 80%).
- Classement des 5 meilleurs étudiants avec médailles.
- Histogramme de distribution des scores par séance.
- Rafraîchissement automatique toutes les 15 secondes. En l'absence de données, des données de démonstration sont affichées avec une bannière explicative.

---

## Espace Étudiant

### Espace principal — `StudentSpace`

Deux onglets accessibles via des boutons :

**Onglet "Rejoindre un cours" :**
- Liste les séances actives en temps réel (polling toutes les 5 secondes).
- Capture photo via webcam ou upload de fichier (`ScanCapture`).
- Envoi de l'image au backend pour reconnaissance faciale.
- Une fois la présence validée, un bandeau vert s'affiche avec un lien vers la page d'engagement.
- Un badge animé rouge signale l'existence d'un cours actif non encore rejoint.

**Onglet "Empreinte faciale & RGPD" :**
- Toggle de consentement RGPD avec description de la politique de confidentialité.
- Enrôlement du visage de référence (capture + envoi au backend).
- Droit à l'oubli : bouton de suppression définitive de l'embedding facial.

### Sidebar étudiant (`StudentCoursesNav`)

La sidebar affiche tous les cours de l'étudiant chargés depuis `/student/courses`. Un badge LIVE animé signale les cours avec une séance active. Les cours s'actualisent toutes les 15 secondes.

### Page cours étudiant — `StudentCoursePage`

Liste toutes les séances d'un cours. Chaque séance affiche son statut (en attente, en direct, terminée) et des badges indiquant la disponibilité du résumé et du quiz.

### Vue séance étudiant — `StudentSessionView`

Page de détail d'une séance terminée, organisée en sections collapsibles :

**Support de cours :** affiche le nom du fichier PDF publié par l'enseignant.

**Résumé :** rendu Markdown formaté du résumé généré par le LLM. Affiché uniquement si l'enseignant l'a publié.

**Quiz :** interface de QCM interactive.
- Chaque question affiche 4 options cliquables.
- Après soumission, les bonnes réponses sont surlignées en vert, les mauvaises en rouge.
- L'explication de chaque question est révélée.
- Le score final, le rang et l'horodatage de soumission sont affichés.
- Si le quiz a déjà été soumis (rechargement de page), le résultat précédent est restauré depuis l'API.

**Mon engagement :** données personnelles d'engagement pour cette séance depuis la BDD.
- 4 KPI cards : score moyen, présence, regard, expression.
- Graphique AreaChart de l'évolution minute par minute.

### Page d'engagement étudiant — `EngagementPage` (vue Student)

**Tracker en direct (`EngagementWebcamTracker`) :** si une séance est active, un composant webcam capture automatiquement des frames toutes les 5 secondes et les envoie à `/engagement/frame`. Les métriques retournées (score, émotion, direction du regard) alimentent le graphique en temps réel.

**KPI Cards :** score moyen global, rang dans la classe, tendance par rapport à la dernière séance.

**Graphique d'évolution :** affiche soit les données historiques depuis la BDD, soit les mesures en direct si le tracker webcam est actif.

---

## Espace Administrateur

### Tableau de bord admin — `AdminDashboard`

Accessible uniquement au rôle `admin`. Organisé en trois onglets :

**Structure des Classes :**
- KPIs globaux : nombre d'étudiants, enseignants, classes, cours, séances actives.
- Grille des classes avec filtres (recherche par nom, filtre par niveau).
- Sélection d'une classe → panneau de détails avec liste des cours et étudiants.
- Création, modification et suppression de classes.
- Import en masse d'étudiants via fichier CSV.

**Gestion des Cours :**
- Création, modification et suppression de cours.
- Attribution d'un enseignant responsable à chaque cours.

**Gestion des Comptes :**
- Liste complète de tous les utilisateurs avec filtre par rôle et recherche par nom/email.
- Création de nouveaux comptes (tous rôles, dont `admin`).

---

## Composants réutilisables clés

| Composant | Description |
|---|---|
| `ScanCapture` | Interface de capture photo — webcam en temps réel ou upload de fichier. Gère les états : idle, ready, scanning, success, error. |
| `EngagementWebcamTracker` | Tracker d'engagement en direct — capture une frame toutes les 5 secondes et appelle `/engagement/frame`. Remonte l'historique des scores au parent via `onHistoryChange`. |
| `EngagementTimelineChart` | Graphique Recharts de la timeline d'engagement avec ligne de seuil à 60%. |
| `CommandPalette` | Palette de commandes accessible via Ctrl+K — recherche rapide de pages. |
| `Card` | Conteneur avec titre, icône et contenu. Utilisé dans toutes les pages. |

---

## Variables d'environnement

| Variable | Défaut | Description |
|---|---|---|
| `VITE_API_BASE_URL` | `http://localhost:8000/api/v1` | URL de base du backend FastAPI |
| `VITE_VISION_SERVICE_URL` | `http://localhost:8001` | URL du microservice AI Engine |

Ces variables sont définies dans `frontend/.env` (non versionné) à partir du modèle `frontend/.env.example`.

---

## Lancement

```bash
cd frontend
npm install
npm run dev      # Démarre le serveur de développement sur http://localhost:5173
npm run build    # Génère le build de production dans frontend/dist/
```


---

### 6. Optimisations de Rendu & Expérience Utilisateur

1. **Centralisation de la Séance Étudiant (`StudentSessionView.jsx`) :**
   - Suppression du composant et de la route orpheline `/engagement`.
   - Tous les flux d'accès (clic sur la carte de séance ou bouton *Accéder à ma séance en direct*) convergent vers la vue unique `/etudiant/seances/:id`.
2. **Stabilisation du Flux Vidéo Webcam (`React.memo` & `useRef streamRef`) :**
   - Le composant `EngagementWebcamTracker` est mémoïsé et conserve la référence du flux matériel. La soumission de quiz ou les changements d'état parents ne provoquent plus de clignotement ou d'extinction de la caméra.
3. **Parcours de Gating Guidé en 3 Étapes :**
   - *Étape 1 :* Vérification de l'empreinte faciale et du consentement RGPD.
   - *Étape 2 :* Validation obligatoire de la présence par scan facial.
   - *Étape 3 :* Déblocage complet du cours et du suivi d'engagement par webcam IA.
4. **Polling Silencieux sans Clignotement (< 2.5s) :**
   - Les requêtes d'arrière-plan mettent à jour les statuts en temps réel sans réactiver les spinners de chargement (`setLoading(false)`).
5. **Topbar Dynamique :**
   - Affichage contextuel adapté selon le rôle : *Espace Administration*, *Espace Enseignant*, *Espace Étudiant*.
