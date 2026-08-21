# Module 6 — Frontend (Interfaces Utilisateur)

## Vue d'ensemble

Le frontend est une **Single Page Application (SPA)** construite avec React 18 et Vite. Il expose trois espaces distincts selon le rôle de l'utilisateur connecté : un espace enseignant, un espace étudiant et un espace administrateur. La navigation, l'authentification et le contrôle d'accès sont entièrement gérés côté client via React Router et un contexte d'authentification global.

L'interface est **entièrement responsive** — elle s'adapte nativement aux écrans PC, tablette et mobile sans application native séparée. La webcam est accessible depuis n'importe quel navigateur moderne (Chrome, Safari iOS, Firefox Android).

---

## Stack technique

| Technologie | Version | Rôle |
|---|---|---|
| React | 18.3 | Bibliothèque UI principale |
| Vite | 5.4 | Bundler et serveur de développement |
| React Router DOM | 6.26 | Routage SPA côté client |
| Tailwind CSS | 3.4 | Styling utilitaire — classes responsive `sm:`, `md:`, `lg:` |
| Recharts | 2.12 | Graphiques (engagement, timeline, barres, comparateur) |
| Lucide React | 0.436 | Icônes SVG |

---

## Structure des fichiers

```
frontend/src/
├── App.jsx
├── main.jsx
├── index.css
├── context/
│   ├── AuthContext.jsx
│   ├── ThemeContext.jsx
│   └── ToastContext.jsx
├── lib/
│   └── api.js                          # Client HTTP centralisé — toutes les routes API
├── components/
│   ├── Layout.jsx                      # Coquille principale (Sidebar + Topbar + main responsive)
│   ├── Sidebar.jsx                     # Drawer mobile + sidebar desktop
│   ├── Topbar.jsx                      # Barre supérieure responsive
│   ├── Card.jsx
│   ├── Badge.jsx
│   ├── ScanCapture.jsx
│   ├── EngagementWebcamTracker.jsx     # Webcam + compression WebP + anonymisation
│   ├── EngagementTimelineChart.jsx
│   ├── SessionCompareModal.jsx         # NOUVEAU — Comparateur analytique de séances
│   ├── CommandPalette.jsx
│   └── PageTransition.jsx
└── pages/
    ├── AuthPage.jsx
    ├── ProfilePage.jsx
    ├── ChangePasswordPage.jsx
    ├── TeacherDashboard.jsx            # Tableau de bord + Teams + Comparateur + RAG feedback
    ├── TeacherCoursePage.jsx
    ├── ClassesPage.jsx
    ├── EngagementPage.jsx
    ├── SettingsPage.jsx
    ├── AdminDashboard.jsx
    ├── StudentSpace.jsx
    ├── StudentCoursePage.jsx
    ├── StudentSessionView.jsx          # Vue séance + accès Teams conditionnel
    ├── NotificationsPage.jsx
    └── RecommendationsPage.jsx
```

---

## Responsive Mobile

### Stratégie d'adaptation

L'application utilise exclusivement les **breakpoints Tailwind CSS** pour adapter l'interface aux différentes tailles d'écran. Aucune librairie de détection mobile n'est utilisée — tout est géré via des classes CSS utilitaires.

| Breakpoint Tailwind | Largeur | Cibles |
|---|---|---|
| (défaut) | 0px+ | Mobile (< 640px) |
| `sm:` | 640px+ | Mobile large / Petit mobile |
| `md:` | 768px+ | Tablette |
| `lg:` | 1024px+ | Desktop |

### Sidebar mobile (Drawer Pattern)

Sur mobile, la sidebar est `fixed z-40` et se translate hors écran par défaut (`-translate-x-full`). Un bouton hamburger ☰ dans la Topbar déclenche son ouverture (`translate-x-0`). Un overlay semi-transparent `bg-black/40` ferme la sidebar au clic extérieur.

```
Desktop (lg:)                  Mobile (< lg:)
┌──────────┬─────────────┐    ┌─────────────────┐
│ Sidebar  │  Contenu    │    │ ☰  Topbar       │
│ static   │  lg:px-8    │    │                 │
│ 256px    │             │    │  Contenu        │
│          │             │    │  px-4 sm:px-5   │
└──────────┴─────────────┘    └─────────────────┘
                                    ↓ ☰ cliqué
                               ┌────────────────┐
                               │ Sidebar fixed  │
                               │ z-40 shadow-2xl│
                               └────────────────┘
```

### Adaptations par composant

| Composant / Page | Adaptation mobile |
|---|---|
| `Layout.jsx` | `main` avec `px-4 sm:px-5 lg:px-8` |
| `TeacherDashboard.jsx` | Banner `p-4 sm:p-5`, KPIs `grid-cols-2 lg:grid-cols-4`, tableau Quiz `overflow-x-auto min-w-[480px]` |
| `AdminDashboard.jsx` | KPIs `grid-cols-2 sm:grid-cols-3 lg:grid-cols-5`, onglets `w-full sm:w-fit`, boutons `flex-wrap` |
| `EngagementWebcamTracker.jsx` | Webcam `h-[200px] sm:h-[230px]`, métriques `flex-col` sur mobile puis `sm:flex-row` |
| `StudentSpace.jsx` | Onglets `w-full sm:w-fit overflow-x-auto` |
| `ProfilePage.jsx` | Inputs d'édition `w-full max-w-[160/192px]` au lieu de largeurs fixes |
| `AuthPage.jsx` | ReCAPTCHA `origin-center` — centrage correct sur petit écran |
| `RecommendationsPage.jsx` | Chat `h-[420px] sm:h-[520px]` |
| `NotificationsPage.jsx` | `title`/`breadcrumb` ajoutés, padding géré par Layout |

### Webcam sur mobile

La webcam fonctionne nativement sur mobile via l'API `navigator.mediaDevices.getUserMedia`. Elle nécessite **HTTPS** en production (les navigateurs mobiles bloquent l'accès caméra sur HTTP non-localhost). En développement local sur le même réseau, `localhost` est considéré comme sécurisé.

---

## Intégration Microsoft Teams

### Architecture du gating biométrique

L'intégration Teams relie le lien de visioconférence à la validation biométrique. Le principe : **Teams n'est accessible à l'étudiant qu'après validation de sa présence par reconnaissance faciale**.

```
Création séance (enseignant)
        │
        ▼
POST /sessions/  { title, course_id, teams_url }
        │
        ▼
Colonne teams_url stockée dans table sessions (PostgreSQL)
        │
        ▼
Étudiant ouvre la séance
        │
        ├── Présence NON validée → bouton verrouillé  [🔒 Teams verrouillé]
        │
        └── Présence validée    → bouton déverrouillé [📹 Rejoindre la réunion Teams]
                                       → ouvre Teams dans un nouvel onglet
                                       → webcam IA continue en arrière-plan
```

### Côté enseignant (`TeacherDashboard.jsx`)

**Modal "Nouvelle Séance"** — champ optionnel `teams_url` :

```jsx
<input
  type="url"
  placeholder="https://teams.microsoft.com/l/meetup-join/..."
  value={newTeamsUrl}
  onChange={e => setNewTeamsUrl(e.target.value)}
/>
```

**Bandeau de séance** — bouton Teams conditionnel :

```jsx
{activeSession?.teams_url && (
  <a
    href={activeSession.teams_url}
    target="_blank"
    rel="noopener noreferrer"
    className="inline-flex items-center gap-1.5 px-3.5 py-2 bg-[#5B5FC7] ..."
  >
    <Video size={14} /> Ouvrir la réunion Teams
  </a>
)}
```

### Côté étudiant (`StudentSessionView.jsx`)

**Cas 1 — Présence non validée** (`!sessionDetail.is_presence_validated`) :

```jsx
<button disabled className="... cursor-not-allowed opacity-70">
  🔒 Teams verrouillé (Validation requise)
</button>
```

**Cas 2 — Présence validée** (`sessionDetail.is_presence_validated && sessionDetail.teams_url`) :

```jsx
<a
  href={sessionDetail.teams_url}
  target="_blank"
  rel="noopener noreferrer"
  className="bg-[#5B5FC7] text-white ..."
>
  <Video size={16} /> Rejoindre la réunion Teams
</a>
```

La webcam d'engagement continue de fonctionner en tâche de fond pendant que l'étudiant est dans Teams — l'onglet SmartLearn reste ouvert.

---

## Comparateur Analytique de Séances

### Composant `SessionCompareModal.jsx`

Modal accessible depuis le tableau de bord enseignant via le bouton **"Comparer des séances"**.

**Fonctionnalités :**
- Sélection de **2 à 4 séances** d'un même cours (depuis la liste `sessionHistory`)
- Comparaison visuelle sur **5 métriques clés** :
  - Score d'engagement global (/100)
  - Taux de présence (%)
  - Taux de regard focalisé (%)
  - Nombre d'alertes de décrochage
  - Score moyen au quiz (%)
- Graphiques Recharts : `BarChart` comparatif et `RadialBarChart`

**Endpoint utilisé :**

```
POST /api/v1/sessions/compare
Body: { "session_ids": ["uuid-1", "uuid-2", "uuid-3"] }
```

**Exemple de réponse :**

```json
[
  {
    "session_id": "uuid-1",
    "title": "Chapitre 3 — TCP/IP",
    "date": "2026-08-15",
    "global_engagement_score": 72.4,
    "presence_rate": 88.0,
    "gaze_focused_rate": 74.1,
    "alert_count": 1,
    "quiz_avg_score": 68.5
  }
]
```

**Intégration dans `TeacherDashboard.jsx` :**

```jsx
const [showCompareModal, setShowCompareModal] = useState(false);

// Bouton dans le bandeau
<button onClick={() => setShowCompareModal(true)}>
  <BarChart2 size={14} /> Comparer des séances
</button>

// Modal conditionnel
{showCompareModal && (
  <SessionCompareModal
    courses={courses}
    token={token}
    onClose={() => setShowCompareModal(false)}
  />
)}
```

---

## Anonymisation des Visages (Flou RGPD)

### Principe

L'étudiant peut activer un flou visuel sur son flux vidéo pour préserver sa vie privée visuellement, **sans interrompre l'analyse IA** qui s'exécute en arrière-plan.

### Implémentation technique

Le flou est appliqué via une classe Tailwind directement sur l'élément `<video>` :

```jsx
const [isAnonymized, setIsAnonymized] = useState(false);

// Élément vidéo
<video
  ref={videoRef}
  className={`h-full w-full object-cover -scale-x-100 transition-all duration-300
    ${isAnonymized ? "filter blur-md" : ""}`}
/>
```

**Pourquoi ce n'est qu'un flou d'affichage :**
- L'IA analyse les frames capturées depuis le `<canvas>`, **avant** que le filtre CSS soit appliqué au `<video>`.
- Le flux envoyé au serveur est toujours la frame originale non floutée.
- Seul l'affichage local à l'étudiant est flouté.

### Bouton de contrôle

```jsx
<button
  onClick={() => setIsAnonymized(!isAnonymized)}
  className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[10px] font-bold
    ${isAnonymized
      ? "bg-purple-100 text-purple-800 border-purple-300"
      : "bg-slate-100 text-slate-600 border-slate-200"
    }`}
>
  <Shield size={11} />
  {isAnonymized ? "🎭 Flou actif" : "Masquer visage"}
</button>
```

### Endpoint backend associé

L'enseignant peut également forcer l'anonymisation globalement via :

```
PATCH /api/v1/sessions/{session_id}/toggle-anonymization
```

Ce flag est stocké dans la colonne `anonymization_enabled` de la table `sessions` et transmis à l'étudiant via `GET /student/sessions/{id}`.

---

## Compression WebP Adaptative

### Implémentation dans `EngagementWebcamTracker.jsx`

Avant l'envoi de chaque frame au backend, le composant détecte automatiquement le support WebP :

```javascript
const isWebPSupported = (() => {
  try {
    return canvas.toDataURL("image/webp").startsWith("data:image/webp");
  } catch {
    return false;
  }
})();

const mimeType = isWebPSupported ? "image/webp" : "image/jpeg";
const fileExt  = isWebPSupported ? "webp"       : "jpg";
const quality  = isWebPSupported ? 0.75         : 0.85;

canvas.toBlob(async (blob) => {
  const f = new File([blob], `frame-${Date.now()}.${fileExt}`, { type: mimeType });
  const res = await api.sendEngagementFrame(sessionId, f, token);
  // ...
}, mimeType, quality);
```

| Navigateur | Format | Taille/frame | Réduction |
|---|---|---|---|
| Chrome 17+, Edge, Firefox 65+, Safari 14+ | WebP (0.75) | ~4 Ko | 73% |
| Anciens navigateurs | JPEG (0.85) | ~10-15 Ko | — |

---

## Recommandations Pédagogiques avec Feedback 👍/👎

### Rendu en cartes colorées

Les recommandations sont parsées depuis le texte Markdown LLM et affichées en **cartes individuelles colorées**. Chaque carte a sa propre couleur thématique et ses propres boutons de feedback :

```javascript
const CARD_THEMES = [
  { bg: "bg-red-50",    border: "border-red-200",    header: "bg-red-100",    title: "text-red-800"    },
  { bg: "bg-amber-50",  border: "border-amber-200",  header: "bg-amber-100",  title: "text-amber-800"  },
  { bg: "bg-emerald-50",border: "border-emerald-200",header: "bg-emerald-100",title: "text-emerald-800"},
  { bg: "bg-blue-50",   border: "border-blue-200",   header: "bg-blue-100",   title: "text-blue-800"   },
  { bg: "bg-purple-50", border: "border-purple-200", header: "bg-purple-100", title: "text-purple-800" },
];
```

### Parser de recommandations

Le texte LLM est découpé en blocs individuels via une détection de titres `**...**` :

```javascript
const parseRecos = (text) => {
  // ...
  const isTitleLine =
    /\*\*[^*]{3,}\*\*/.test(line) &&    // contient **...**
    !line.startsWith("* ") &&             // pas un bullet
    !line.startsWith("- ") &&
    line.replace(/[\p{Emoji_Presentation}\p{Extended_Pictographic}]/gu, "").trim().length < 120;

  // Nettoyage du titre : suppression de TOUS les emojis Unicode + **
  const cleanTitle = line
    .replace(/[\p{Emoji_Presentation}\p{Extended_Pictographic}]/gu, "")
    .replace(/\*\*/g, "")
    .replace(/:$/, "")
    .trim();
};
```

Le regex `/[\p{Emoji_Presentation}\p{Extended_Pictographic}]/gu` supprime **tous les emojis Unicode** quelle que soit leur origine, évitant les caractères parasites dans les titres.

### État du feedback par carte

L'état `recoFeedback` est un objet indexé par position de carte :

```javascript
const [recoFeedback, setRecoFeedback] = useState({});
// Exemple après interaction : { 0: "positive", 1: "negative", 2: null }

// Mise à jour indépendante par carte
setRecoFeedback(prev => ({ ...prev, [idx]: "positive" }));
```

Réinitialisation automatique à chaque nouvelle génération :

```javascript
const handleGenerateReco = async () => {
  setRecoFeedback({});  // reset feedback
  // ...
};
```

---

## Composants réutilisables clés

| Composant | Nouveautés v3.0 | Description |
|---|---|---|
| `EngagementWebcamTracker` | WebP adaptatif, flou RGPD, banner alerte persistant | Tracker d'engagement — capture une frame toutes les 5s, envoie à `/engagement/frame` |
| `SessionCompareModal` | NOUVEAU | Modal comparateur multi-séances avec graphiques Recharts |
| `FormattedContent` | Parser renforcé (titres, bullets, numérotés, bold inline) | Rendu Markdown simplifié pour les artefacts LLM |
| `ScanCapture` | — | Interface de capture photo — webcam ou upload |
| `EngagementTimelineChart` | — | Courbe Recharts avec ligne de seuil |
| `CommandPalette` | — | Palette de commandes Ctrl+K |

### Banner alerte d'engagement persistant

Le banner d'alerte étudiant (score < 50% pendant 5 min) reste visible jusqu'à action manuelle :

```javascript
const [alertActive, setAlertActive] = useState(false);
const [alertDismissed, setAlertDismissed] = useState(false);

// Déclenchement : backend retourne alert_triggered = true
if (res.alert_triggered) {
  setAlertActive(true);
  setAlertDismissed(false);
}

// Affichage conditionnel
{alertActive && !alertDismissed && !metrics?.service_down && (
  <div className="flex items-center gap-3 rounded-2xl bg-gradient-to-r from-red-50 to-rose-100 ...">
    <AlertOctagon size={24} className="text-red-600 shrink-0" />
    <p>⚠️ Alerte Baisse d'Attention Prolongée</p>
    <button onClick={() => setAlertDismissed(true)}>✕</button>
  </div>
)}
```

---

## Client API — `src/lib/api.js`

Toutes les requêtes HTTP sont centralisées. Méthodes ajoutées en v3.0 :

| Méthode | Endpoint | Description |
|---|---|---|
| `compareSessions(sessionIds, token)` | `POST /sessions/compare` | Comparaison analytique multi-séances |
| `toggleAnonymization(sessionId, token)` | `PATCH /sessions/{id}/toggle-anonymization` | Basculer l'anonymisation globale |
| `sendRecommendationFeedback(sessionId, text, isPositive, token)` | `POST /rag/recommendations/feedback` | Feedback individuel 👍/👎 |

---

## Routage et contrôle d'accès

**`RequireAuth`** — bloque toute route si non authentifié → redirige vers `/connexion`.

**`RequireRole`** — vérifie le rôle requis. En cas d'échec → redirige vers `/profil`.

**`RoleHomeRedirect`** — redirection post-connexion :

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
| `/notifications` | `NotificationsPage` | Tous |
| `/espace-etudiant` | `StudentSpace` | `student` |
| `/etudiant/cours/:courseId` | `StudentCoursePage` | `student` |
| `/etudiant/seances/:sessionId` | `StudentSessionView` | `student` |
| `/recommandations` | `RecommendationsPage` | `student` |

---

## Contextes globaux

### AuthContext

| Valeur exposée | Type | Description |
|---|---|---|
| `token` | string | JWT Bearer actif |
| `user` | object | Profil complet (`id`, `email`, `role`, `consent_given`, `has_face`, etc.) |
| `isAuthenticated` | boolean | `true` si token ET user présents |
| `loading` | boolean | `true` pendant la vérification initiale |
| `login(email, password)` | fonction | Appelle `/auth/login` puis `/auth/me` |
| `logout()` | fonction | Vide localStorage, token et user |
| `refreshUser()` | fonction | Recharge le profil depuis `/auth/me` |

### ThemeContext

Gère le mode clair/sombre. Persisté dans `localStorage` sous `smartlearn.theme`, appliqué via la classe `dark` sur `<html>`.

---

## Espace Enseignant

### Tableau de bord — `TeacherDashboard`

Page principale de l'enseignant. Polling automatique toutes les **2.5 secondes** pour les présences, engagement, timeline et alertes.

**Fonctionnalités :**
- Création de séance avec champ `teams_url` optionnel
- Démarrage / fin de séance
- KPI Cards : engagement global, présence, meilleur score, alertes
- Timeline d'engagement (Recharts)
- Liste des étudiants avec score individuel et modal de détail
- Module RAG complet : résumé, quiz, recommandations avec feedback 👍/👎
- **Comparateur de séances** (bouton + `SessionCompareModal`)
- **Bouton Teams** dans le bandeau si `teams_url` défini
- Résultats quiz avec tableau scrollable sur mobile

### Sidebar hiérarchique (`TeacherHierarchicalNav`)

Arbre navigable : Classe → Cours → Séances avec lazy loading à chaque niveau. Bouton `+` pour créer une séance directement depuis la sidebar.

---

## Espace Étudiant

### Vue séance — `StudentSessionView`

Parcours en 3 états progressifs :

**État 1 — Empreinte ou consentement manquant :**
- Banner orange avec guide vers l'onglet RGPD
- Teams verrouillé `[🔒 Teams verrouillé (Validation requise)]`

**État 2 — Présence non encore validée :**
- Composant `ScanCapture` pour le scan facial
- Teams verrouillé
- Une fois validé → passage automatique à l'état 3

**État 3 — Présence validée :**
- `EngagementWebcamTracker` actif (webcam + métriques temps réel)
- Bouton Teams déverrouillé `[📹 Rejoindre la réunion Teams]`
- Sections collapsibles : support de cours, résumé, quiz interactif, engagement personnel

---

## Espace Administrateur — `AdminDashboard`

| Onglet | Fonctionnalités |
|---|---|
| Structure des Classes | KPIs globaux, grille classes responsive, panneau détails, import CSV |
| Gestion des Cours | CRUD cours, attribution enseignant |
| Gestion des Comptes | Liste utilisateurs, filtres, création de comptes |

---

## Variables d'environnement

| Variable | Défaut | Description |
|---|---|---|
| `VITE_API_BASE_URL` | `http://localhost:8000/api/v1` | URL de base du backend FastAPI |
| `VITE_VISION_SERVICE_URL` | `http://localhost:8001` | URL du microservice AI Engine |

---

## Lancement

```bash
cd frontend
npm install
npm run dev      # Serveur de développement — http://localhost:5173
npm run build    # Build de production — frontend/dist/
npm run preview  # Prévisualisation du build de production
```

### Configuration Vite (vite.config.js)

```javascript
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    host: true,   // Expose sur le réseau local — accessible depuis mobile via IP
  },
});
```

`host: true` permet d'accéder à l'application depuis un autre appareil sur le même réseau via `http://<IP_PC>:5173`.
