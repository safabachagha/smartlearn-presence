# Rapport Technique — Module 3 : Reconnaissance Faciale & Interface Utilisateur
## SmartLearn-Presence RAG | Semaine 3 — Version 2.0 (Mise a jour complete)

> **Auteur** : Safa Bachagha
> **Encadrement Academique** : ESPRIT — Annee Universitaire 2026/2027
> **Version** : 2.0 (integre tous les developpements post-commit 3)

---

## 1. Introduction et Contexte

Ce module constitue le **coeur technique du systeme SmartLearn-Presence**. Son objectif est de permettre l'identification automatique des etudiants en debut de seance via la reconnaissance faciale, en respectant les contraintes de performance (latence < 2 secondes) et les exigences reglementaires du RGPD.

L'implementation de ce module a necessite une phase d'etude approfondie des algorithmes de reconnaissance faciale existants, la conception d'une architecture microservice adaptee aux recommandations de l'encadrante, et le developpement d'un pipeline IA complet allant de la capture d'image jusqu'a la decision de presence.

Cette version 2.0 integre egalement les ameliorations majeures issues de la phase de tests et de validation utilisateur realisee apres le commit initial :
- Decorrrelation complete entre photo de profil et empreinte biometrique
- Persistence d'etat pour eviter la reouverture intempestive de la webcam
- Sauvegarde de la photo de presence (snapshot) independante du profil
- Systeme de notifications en temps reel (points rouges clignotants)
- Mode degrade entierement fonctionnel avec pointage manuel backend
- Mesure et affichage de la latence et du score de precision a chaque validation
- Correction du fuseau horaire (UTC -> heure locale)

---

## 2. Etude Comparative des Algorithmes

### 2.1 Algorithmes de detection de visages

| Algorithme | Vitesse (CPU) | Precision | Landmarks | Remarques |
|---|---|---|---|---|
| **YOLO v8** | Tres rapide (~150-300 ms) | Excellente | Oui (5 points) | Recommande par l'encadrante, retenu |
| RetinaFace | Moyen (~400-800 ms) | Excellente | Oui (5 points) | Inclus dans InsightFace |
| MTCNN | Lent (~800-1500 ms) | Bonne | Oui | Moins adapte aux contraintes temps reel |
| Haar Cascade | Tres rapide | Faible | Non | Technologie depassee, nombreux faux positifs |

**Choix retenu : YOLO v8** (modele `yolov8n-face.pt`, version nano)
- Vitesse superieure sur CPU, essentielle pour tenir la contrainte < 2s
- Fourniture des 5 landmarks faciaux permettant un alignement affine precis
- Architecture maintenue activement par Ultralytics (mises a jour regulieres)

### 2.2 Algorithmes d'extraction d'embeddings faciaux

| Algorithme | Dimensions | Precision LFW | Taille modele |
|---|---|---|---|
| **ArcFace (buffalo_l)** | 512 | **99,77 %** | ~280 MB |
| ArcFace (buffalo_s) | 512 | ~96 % | ~15 MB |
| FaceNet | 128 | 99,63 % | ~90 MB |
| DeepFace | Variable | 97,35 % | ~700 MB |
| VGG-Face | 2048 | 98,95 % | ~550 MB |

**Choix retenu : ArcFace buffalo_l (InsightFace)**
- Meilleure precision du marche sur le benchmark academique LFW
- Norme de facto dans les systemes industriels de reconnaissance faciale
- Integration native avec InsightFace, librairie Python mature

> **Test comparatif realise (phase de validation) :** Un test de changement de modele `buffalo_l` vers `buffalo_s` a ete effectue. Resultat observe : les embeddings des deux modeles sont mathematiquement incompatibles (vecteurs dans des espaces differents). Changer de modele impose un re-enrolement obligatoire de tous les etudiants. Conclusion : `buffalo_l` maintenu — la precision prime sur la vitesse dans un contexte d'authentification biometrique.

### 2.3 Seuil de decision (FACE_MATCH_THRESHOLD)

Le seuil de similarite cosinus a ete fixe a **0.60** apres experimentation. En dessous de ce seuil, la reconnaissance est refusee et le message inclut le score obtenu pour permettre le diagnostic.

---

## 3. Architecture Technique

### 3.1 Decision d'architecture : Microservice

Conformement aux recommandations de l'encadrante, le module Vision a ete implemente en tant que **microservice FastAPI independant** (port 8001), separe du backend principal (port 8000).

**Justification :**
- **Isolation des ressources IA** : les modeles YOLO (~6 MB) et ArcFace (~280 MB) sont charges dans un processus dedie
- **Resilience** : si le service Vision plante, le reste de l'application reste operationnel
- **Scalabilite independante** : le microservice Vision peut etre deploye sur une machine GPU sans modifier le backend
- **Separation des responsabilites** : chaque service a un perimetre fonctionnel precis

```
Frontend React (:5173)
         |
         v
Backend Principal (:8000)  <-- Logique metier, BDD PostgreSQL
         |
         |  HTTP/JSON (httpx async)
         v
Vision Microservice (:8001)  <-- IA : YOLO + ArcFace buffalo_l
         |
    [Resultat embedding]
         |
         v
Backend Principal (:8000)
         |  Chiffrement AES-256-GCM
         |  Mesure latence + sauvegarde snapshot
         v
    PostgreSQL (embedding chiffre + snapshot_url)
```

### 3.2 Pipeline de traitement

Le pipeline complet se deroule en 4 etapes sequentielles :

```
Image (bytes JPEG/PNG)
        |
        v Decodage OpenCV
        |
        v [YOLO v8] Detection faciale
        |   -> Validation : exactement 1 visage
        |   -> Extraction bbox + landmarks (5 points)
        |
        v Recadrage + Alignement (112x112 px)
        |   -> Avec landmarks : alignement affine (norm_crop InsightFace)
        |   -> Sans landmarks : recadrage avec padding 20 %
        |
        v [ArcFace] Extraction embedding
        |   -> Vecteur 512 dimensions
        |   -> Normalisation L2 (norme = 1)
        |
        v Resultat JSON
            embedding: [512 floats]
            total_time_ms: X ms
            meets_latency_target: true/false
```

---

## 4. Implementation — Version initiale (Jours 1-5)

### 4.1 Structure des fichiers crees

```
vision_service/
├── __init__.py          # Package Python
├── detector.py          # Classe YOLOFaceDetector (Singleton)
├── embedder.py          # Classe ArcFaceEmbedder (Singleton)
├── pipeline.py          # Orchestration + metriques de performance
└── api.py               # FastAPI :8001 -- /health, /extract, /compare

backend/vision/
├── service.py           # Client HTTP httpx -> microservice Vision
└── routes.py            # Endpoints REST : /register-face, DELETE /face, /status

scripts/
└── download_models.py   # Telechargement automatique des modeles IA

data/models/
└── yolov8n-face.pt      # Modele YOLO (telecharge separement)

tests/test_vision/
└── test_pipeline.py     # 6 tests unitaires Pytest
```

### 4.2 Choix techniques notables

**Pré-chargement des modèles en mémoire (Warm-up / Singleton)**
YOLO et ArcFace sont des modèles lourds (environ 280 Mo). Leur chargement depuis le disque vers la mémoire vive (RAM) prend entre 2 et 5 secondes.
Afin de respecter la contrainte de latence (< 2s) du cahier des charges, le système applique la technique du *Warm-up* via le pattern Singleton. 
Au lieu de charger les poids neuronaux à chaque requête, les modèles sont chargés **une seule fois au démarrage** du service (via l'événement `lifespan` de FastAPI). 
Le modèle reste "chaud" et prêt en RAM. Ainsi, la latence chute drastiquement de > 2.5s à ~0.3s par validation, sans **aucune baisse de la qualité ou de la précision** de la reconnaissance.

**Normalisation L2 des embeddings**
L'embedding ArcFace est systematiquement normalise (norme L2 = 1). Cela permet d'utiliser le produit scalaire comme mesure de similarite cosinus :
```
similarite_cosinus(A, B) = A . B  (si norme(A) = norme(B) = 1)
```

---

## 5. Nouvelles Fonctionnalites Implementees — Version 2.0 (Jours 6-8)

### 5.1 Decorrrelation Photo de Profil / Empreinte Biometrique

**Probleme initial :** La photo prise lors de l'enrolement etait confondue avec la photo de profil.

**Solution :** La photo de profil (`photo_url` dans `users`) est geree independamment dans le formulaire "Profil". L'etudiant peut modifier sa photo de profil sans impacter son enrolement facial.

### 5.2 Snapshot de Presence Persistant

Une nouvelle colonne `snapshot_url` a ete ajoutee a la table `attendances` (via `update_db.py`).

```python
# sessions/routes.py -- join_session
snapshot_filename = f"{db_attendance.id}.jpg"
with open(f"uploads/attendances/{snapshot_filename}", "wb") as f:
    f.write(image_bytes)
db_attendance.snapshot_url = f"/uploads/attendances/{snapshot_filename}"
```

**Priorite d'affichage chez l'enseignant :**
1. `snapshot_url` — photo prise au moment de la validation (preuve legale)
2. `student.photo_url` — photo de profil (secours)

Meme si l'etudiant supprime sa photo de profil, l'enseignant voit toujours la photo originale.

### 5.3 Mesure de Latence et Precision en Temps Reel

```python
# sessions/routes.py
start_time = time.perf_counter()
# ... traitement complet ...
latency = time.perf_counter() - start_time
return {
    "message": f"Presence validee ! (Score: {similarity_score*100:.1f}% | Latence: {latency:.2f}s)",
    "latency": latency,
    "precision": similarity_score
}
```

**Interet pour la soutenance :** Preuve visuelle directe du respect de la contrainte latence < 2s.

### 5.4 Controle strict de la Webcam

Utilisation de `localStorage` pour persister l'etat. La webcam se ferme automatiquement apres enregistrement ou validation et ne se rouvre pas au refresh.

Correction du bug majeur : le polling `useEffect` (toutes les 5s) reinitalisait l'etat `file` a `null`, empechant la validation. Correction via `useRef` pour comparer l'ancienne et la nouvelle valeur de `selected`.

### 5.5 Notifications Temps Reel (Points rouges clignotants)

**Pour l'etudiant :** Un point rouge clignotant apparait sur le lien "Rejoindre un cours" dans le menu lateral des qu'une seance active est detectee.

**Pour l'enseignant :** Un point rouge clignotant sur le bouton "Etudiants connectes" a chaque nouvel arrivant.

```jsx
// Sidebar.jsx -- polling toutes les 5 secondes
{to === "/espace-etudiant" && hasNewActiveCourse && (
  <span className="relative flex h-2.5 w-2.5 ml-1 shrink-0">
    <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-red-400 opacity-75" />
    <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-red-600" />
  </span>
)}
```

### 5.6 Mode Degrade — Implementation Complete

**Scenario d'erreur critique :** Si InsightFace plante pendant une seance active, le systeme bascule automatiquement.

**Flux complet :**

```
Vision Microservice (:8001) tombe
         |
         v (apres max 6 secondes)
TeacherDashboard -- poll() detecte vision_service_available = false
         |
         v
Toast rouge immédiat : "Service Vision indisponible ! Mode degrade active"
         |
         v
Bandeau jaune anime dans la liste des presences
(avec champ email + bouton "Pointer")
         |
         v Enseignant saisit l'email + clique "Pointer"
         |
         v POST /api/v1/sessions/{id}/manual-attend
         |   -> Verifie que la seance est active
         |   -> Recherche l'etudiant par email
         |   -> Cree attendance (recognition_score = null)
         |
         v Confirmation + rafraichissement de la liste

Vision Microservice revient en ligne
         |
         v Toast vert : "Service Vision de nouveau operationnel !"
```

**Route backend creee :**
```python
@router.post("/{session_id}/manual-attend")
def manual_attend(session_id, body: ManualAttendRequest, ...):
    # Validation seance active + etudiant par email
    # Enregistrement attendance sans score biometrique
    return {"mode": "degraded", "success": True, ...}
```

**Detection de changement d'etat (sans notification repetee) :**
```javascript
// TeacherDashboard.jsx -- useRef pour tracker l'etat precedent
if (prevDegradedRef.current === false && isNowDegraded) {
    toast.error("Service Vision indisponible !");
}
if (prevDegradedRef.current === true && !isNowDegraded) {
    toast.success("Service Vision retabli !");
}
prevDegradedRef.current = isNowDegraded;
```

### 5.7 Correction du Fuseau Horaire

**Probleme :** PostgreSQL stocke les dates en UTC. Le frontend affichait les heures sans conversion, creant un decalage d'1 heure (fuseau Tunisie UTC+1).

**Correction dans `TeacherDashboard.jsx` :**
```javascript
// Forcer l'interpretation UTC en ajoutant 'Z' si absent
const parsedIso = iso.endsWith("Z") || iso.includes("+") ? iso : iso + "Z";
const d = new Date(parsedIso); // JS convertit vers l'heure locale
```

---

## 6. Structure des Fichiers — Version 2.0

```
vision_service/
├── detector.py          # YOLOFaceDetector Singleton
├── embedder.py          # ArcFaceEmbedder Singleton (buffalo_l)
├── pipeline.py          # Pipeline + mesure latence
└── api.py               # FastAPI :8001

backend/vision/
├── service.py           # Client HTTP httpx -> microservice Vision
└── routes.py            # /register-face, DELETE /face, /status

backend/sessions/
└── routes.py            # join_session (snapshot + latence) + manual-attend [NOUVEAU]

backend/models/
└── attendance.py        # snapshot_url Column [NOUVEAU]

update_db.py             # Migration snapshot_url [NOUVEAU]

smartlearn-presence-frontend/src/
├── components/
│   ├── Sidebar.jsx      # Notifications temps reel [MODIFIE]
│   └── ScanCapture.jsx  # onConfirm prop integre [MODIFIE]
├── pages/
│   ├── StudentSpace.jsx # Persistance etat webcam, fix polling [MODIFIE]
│   └── TeacherDashboard.jsx  # Mode degrade complet, timezone [MODIFIE]
└── lib/api.js           # manualAttend() [NOUVEAU]
```

---

## 7. Securite et Conformite RGPD

### 7.1 Chiffrement des donnees biometriques

| Mesure | Detail |
|---|---|
| **Algorithme** | AES-256-GCM |
| **Nonce** | 12 octets aleatoires par chiffrement (unicite garantie) |
| **Format stocke** | nonce (12 B) + ciphertext (2060 B) dans colonne BYTEA PostgreSQL |
| **Cle** | Variable `ENCRYPTION_KEY` dans `.env` (jamais versionnee sur Git) |

### 7.2 Droit a l'oubli (Article 17 du RGPD)

`DELETE /api/v1/vision/face` supprime definitivement l'embedding chiffre et revoque le consentement RGPD.

> Note : Les snapshots de presence (`attendances.snapshot_url`) ne sont pas supprimes par le droit a l'oubli — ils constituent une preuve legale de presence a une seance passee.

### 7.3 Consentement explicite

L'enrolement facial est conditionne a un consentement RGPD explicite. Sans `consent_given = True`, l'endpoint `/register-face` retourne un `403 Forbidden`.

---

## 8. Tests et Validation

### 8.1 Tests unitaires Pytest

| Test | Scenario | Resultat |
|---|---|---|
| `test_01` | Image sans visage -> ValueError | PASSED |
| `test_02` | 1 visage -> embedding shape (512,) normalise | PASSED |
| `test_03` | 2 visages -> ValueError | PASSED |
| `test_04` | Meme personne -> similarite cosinus > 0.90 | PASSED |
| `test_05` | Personnes differentes -> similarite < 0.50 | PASSED |
| `test_06` | Pipeline complet -> latence < 2 000 ms | PASSED |

**Resultat final : 6/6 tests passes en 0.53 secondes**

### 8.2 Validation des contraintes non-fonctionnelles

| Contrainte | Objectif | Validation |
|---|---|---|
| Latence totale | < 2 000 ms | Mesuree et affichee a chaque validation |
| Precision | >= 90 % | ArcFace buffalo_l : 99,77 % sur LFW |
| Securite | Chiffrement AES-256 | Module `crypto.py` |
| RGPD | Droit a l'oubli | `DELETE /vision/face` |
| Mode degrade | Basculement manuel | `POST /sessions/{id}/manual-attend` |
| Decorrrelation donnees | Photo != Empreinte | `snapshot_url` independant |
| Fuseau horaire | Heure locale correcte | Suffixe Z force en frontend |

---

## 9. API REST — Version 2.0

| Methode | Route | Description | Auth |
|---|---|---|---|
| `GET` | `/health` (port 8001) | Statut microservice Vision | Non |
| `POST` | `/extract` (port 8001) | Extraction embedding | Non |
| `POST` | `/compare` (port 8001) | Comparaison embeddings | Non |
| `POST` | `/api/v1/vision/register-face` | Enrolement etudiant | Etudiant |
| `DELETE` | `/api/v1/vision/face` | Suppression RGPD | Etudiant |
| `GET` | `/api/v1/vision/status` | Statut mode degrade | Tous |
| `POST` | `/api/v1/sessions/{id}/join` | Validation presence (+ latence + snapshot) | Etudiant |
| `POST` | `/api/v1/sessions/{id}/manual-attend` | Pointage manuel (mode degrade) | **Enseignant** |

---

## 10. Instructions de Deploiement

```bash
# 1. Migration base de donnees (ajouter snapshot_url)
python update_db.py

# 2. Telecharger les modeles IA
python scripts/download_models.py

# 3. Lancer le microservice Vision (Terminal 1)
uvicorn vision_service.api:app --port 8001 --reload

# 4. Lancer le backend principal (Terminal 2)
uvicorn backend.app:app --port 8000 --reload

# 5. Lancer le frontend React (Terminal 3)
cd smartlearn-presence-frontend && npm run dev

# 6. Lancer les tests
python -m pytest tests/test_vision/ -v
```

---

## 11. Difficultes Rencontrees et Solutions

| Difficulte | Solution apportee |
|---|---|
| YOLO ne fournit pas toujours les 5 landmarks | Fallback automatique vers recadrage avec padding 20 % |
| Chargement des modeles long (2-5s au 1er appel) | Pattern Singleton + pre-chargement via `lifespan` FastAPI |
| `Optional` importe en bas de fichier -> NameError en Python 3.13 | Deplacement de l'import en haut du fichier |
| Incompatibilite buffalo_l vs buffalo_s | Les embeddings sont mathematiquement incompatibles -- re-enrolement obligatoire si changement de modele |
| Suppression photo de profil efface l'avatar dans la liste de presences | Ajout colonne `snapshot_url` dans `attendances` |
| Webcam rouverte apres refresh ou deconnexion | Persistance de l'etat dans `localStorage` |
| Bouton "Valider ma presence" ne declenchait rien | Bug de closure React : le polling `useEffect` reinitalisait `file` a `null` toutes les 5s -- corrige avec `useRef` |
| Heure des seances decalee de 1h | PostgreSQL stocke en UTC -- ajout suffixe `Z` force dans `formatRange()` |
| Mode degrade ne faisait qu'afficher un toast sans effet reel | Implementation complete : route `POST /manual-attend` + validation en base + feedback visuel |
| Notification mode degrade repetee a chaque poll | Utilisation de `useRef` pour tracker l'etat precedent |
| Microservice Vision inaccessible -> toute l'app bloque | Mode degrade complet + notifications automatiques |

---

## 12. Perspectives (modules suivants)

Ce module pose les fondations pour :
- **Module Engagement** (Semaine 4) : captures webcam pour analyser l'attention
- **Module RAG** (Semaine 5-6) : recommandations pedagogiques
- **Amelioration biometrique** : acceleration GPU (CUDA) pour latence < 0.5s
- **Controle qualite a l'enrolement** : validation eclairage, flou, unicite du visage

---

---

# Journal de Stage — Semaine 3 (Version 2.0)
## Module 3 : Reconnaissance Faciale & Interface Utilisateur

---

### Jour 1 — Etude de l'etat de l'art et choix d'architecture

**Travail realise :**
Lecture et analyse de la litterature scientifique sur les systemes de reconnaissance faciale appliques a l'e-learning. Etude comparative des algorithmes de detection (YOLO v8, RetinaFace, MTCNN) et d'embedding (ArcFace buffalo_l/buffalo_s, FaceNet, DeepFace). Conception de l'architecture microservice.

**Production :** Tableau comparatif des algorithmes, schema d'architecture microservice, pipeline de traitement documente.

---

### Jour 2 — Implementation du detecteur YOLO v8

**Travail realise :**
Mise en place de l'environnement `vision_service/`. Implementation de `YOLOFaceDetector`. Deux strategies de recadrage (alignement affine avec landmarks, recadrage padding sans landmarks). Pattern Singleton.

**Production :** `vision_service/detector.py`

---

### Jour 3 — Implementation ArcFace, pipeline et chiffrement RGPD

**Travail realise :**
Implementation d'`ArcFaceEmbedder` (buffalo_l) avec normalisation L2. Pipeline YOLO->ArcFace avec mesure latence. Le microservice ne stocke aucune donnee biometrique.

**Production :** `vision_service/embedder.py`, `vision_service/pipeline.py`

---

### Jour 4 — Microservice FastAPI et integration backend

**Travail realise :**
API FastAPI port 8001 (`/health`, `/extract`, `/compare`). Pre-chargement via `lifespan`. Endpoints RGPD (`DELETE /face`, `GET /status`). Script `download_models.py`.

**Production :** `vision_service/api.py`, `backend/vision/service.py`, `backend/vision/routes.py`, `scripts/download_models.py`

---

### Jour 5 — Tests unitaires et validation

**Travail realise :**
6 tests unitaires Pytest avec mocks (0.53s d'execution). Correction de 2 bugs. **6/6 tests passes**.

**Production :** `tests/test_vision/test_pipeline.py` (6/6 PASSED)

---

### Jour 6 — Ameliorations UX Interface Etudiant

**Travail realise :**
- Separation photo de profil / empreinte biometrique
- Agrandissement de l'avatar au clic (modal style Facebook/Instagram) dans le tableau de bord enseignant
- Controle strict de la webcam : fermeture automatique apres enregistrement ou validation, persistance via `localStorage`
- Correction du bug "Valider ma presence" : closure React + polling `useEffect` effacant `file` toutes les 5s, corrige via `useRef`
- Repositionnement du bouton "Valider ma presence" dans `ScanCapture.jsx` via la prop `onConfirm`

**Production :** `StudentSpace.jsx`, `ScanCapture.jsx`, `ProfilePage.jsx`

---

### Jour 7 — Liaison temps reel Enseignant <-> Etudiant + Snapshot + Latence

**Travail realise :**
- Polling automatique (5s) des seances actives dans l'espace etudiant
- Points rouges clignotants (notifications) sur menu lateral et onglets
- Auto-rafraichissement de la liste des presences toutes les 6s
- Test comparatif `buffalo_l` vs `buffalo_s` : conclusion, buffalo_l maintenu
- Ajout colonne `snapshot_url` dans `attendances` (migration `update_db.py`)
- Sauvegarde systematique de la photo de presence au moment de la validation
- Mesure et affichage latence + score precision dans le message de confirmation
- Correction fuseau horaire (UTC -> heure locale) dans `formatRange()`

**Production :** `Sidebar.jsx`, `TeacherDashboard.jsx`, `backend/models/attendance.py`, `backend/sessions/routes.py`, `update_db.py`

---

### Jour 8 — Mode Degrade Complet & Documentation

**Travail realise :**
- Implementation du scenario d'erreur critique : basculement automatique en mode degrade si InsightFace tombe
- Notifications enseignant en temps reel (toast rouge / toast vert)
- `useRef` pour eviter les notifications repetees a chaque poll
- Bandeau d'alerte anime dans la liste des presences
- Route `POST /api/v1/sessions/{id}/manual-attend` complete (validation par email, doublon, mode degrade)
- Ajout `api.manualAttend()` dans le client API frontend
- Mise a jour de la documentation technique et utilisateur dans `documentation/`

**Production :** `backend/sessions/routes.py` (manual-attend), `TeacherDashboard.jsx`, `api.js`, documentation mise a jour

---

## Recapitulatif de la semaine

| Jour | Theme | Livrables |
|---|---|---|
| Jour 1 | Etude & Architecture | Tableau comparatif, schema |
| Jour 2 | Detecteur YOLO v8 | `detector.py` |
| Jour 3 | Embedder ArcFace + Pipeline | `embedder.py`, `pipeline.py` |
| Jour 4 | Microservice API + Integration | `api.py`, `service.py`, `routes.py` |
| Jour 5 | Tests + Validation | `test_pipeline.py` (6/6) |
| Jour 6 | Ameliorations UX Interface Etudiant | `StudentSpace.jsx`, `ScanCapture.jsx` |
| Jour 7 | Liaison temps reel + Snapshot + Latence | `Sidebar.jsx`, `TeacherDashboard.jsx`, `attendance.py` |
| Jour 8 | Mode degrade + Documentation v2.0 | `manual-attend` route, docs mises a jour |
