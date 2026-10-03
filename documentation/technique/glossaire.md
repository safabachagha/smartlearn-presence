# Glossaire technique — SmartLearn-Presence

Ce glossaire regroupe l'ensemble des termes techniques, acronymes et concepts utilisés dans la documentation du projet.

---

## Authentification & Sécurité

| Terme | Signification | Description dans le projet |
|---|---|---|
| **JWT** | JSON Web Token | Jeton d'authentification signé numériquement en HS256. Stocké côté client dans `localStorage`. Contient `sub` (email), `role` et `exp` (expiration 30 min). |
| **bcrypt** | — | Algorithme de hachage de mots de passe avec sel aléatoire. Immunise contre les attaques par rainbow table. Utilisé dans `backend/config/security.py`. |
| **AES-256-GCM** | Advanced Encryption Standard — 256 bits, mode Galois/Counter | Algorithme de chiffrement symétrique authentifié. Utilisé pour chiffrer les embeddings faciaux avant stockage en PostgreSQL. Format : `[12B nonce] + [ciphertext + tag GCM]`. |
| **RGPD** | Règlement Général sur la Protection des Données | Réglementation européenne. Les données biométriques (Art. 9) nécessitent un consentement explicite, un chiffrement, et un droit à l'effacement (Art. 17). |
| **OAuth2** | Open Authorization 2.0 | Standard d'authentification utilisé pour le formulaire de login (`application/x-www-form-urlencoded`, champ `username`). |
| **RBAC** | Role-Based Access Control | Contrôle d'accès par rôle. Trois rôles : `admin`, `teacher`, `student`. Implémenté via les dépendances FastAPI `get_current_teacher`, `get_current_student`, `get_current_admin`. |

---

## Intelligence Artificielle — Vision

| Terme | Signification | Description dans le projet |
|---|---|---|
| **YOLOv8n-face** | You Only Look Once v8 nano — face | Modèle de détection faciale. Version nano optimisée CPU. Seuil de confiance : 0.50. Fournit bounding box + score + landmarks 5 points. Fichier : `yolov8n-face.pt`. |
| **ArcFace** | Additive Angular Margin Face | Modèle d'extraction d'embeddings faciaux (InsightFace `buffalo_l`, ResNet-100). Entraîné sur MS1MV3 (5,8M identités). Précision LFW : 99,77 %. Sortie : vecteur float32 de 512 dimensions normalisé L2. |
| **InsightFace** | — | Bibliothèque Python open source pour l'analyse faciale. Utilisée pour le modèle ArcFace `buffalo_l` et l'alignement affine `norm_crop`. |
| **Embedding** | Représentation vectorielle | Transformation d'une donnée (visage, texte) en un vecteur numérique de haute dimension. Permet des comparaisons mathématiques par similarité cosinus. |
| **Similarité cosinus** | — | Mesure de proximité entre deux vecteurs normalisés : `cos(θ) = v1 · v2`. Résultat ∈ [−1, 1]. Seuil de validation de présence : **0.50**. |
| **Alignement affine** | — | Transformation géométrique appliquée au crop de visage à partir des 5 landmarks YOLO. Produit une image 112×112 alignée pour ArcFace (`insightface.norm_crop`). |
| **L2CS-Net** | L2CS — Gaze Estimation Network | Réseau ResNet-50 entraîné sur GazeCapture (2,4M images) pour estimer la direction du regard (yaw, pitch en degrés). Utilisé dans le module engagement. |
| **HSEmotion** | High-Speed Emotion Recognition | Modèle ONNX basé sur EfficientNet (Savchenko 2023, 1er prix ABAW-10). Prédit 8 émotions + valence/arousal. Utilisé pour calculer le score d'expression. |
| **Valence** | — | Dimension affective ∈ [−1, +1] indiquant le caractère positif/négatif d'une émotion. Normalisée en score d'expression : `(valence + 1) / 2`. |
| **Modèle circumplex de Russell** | — | Modèle psychologique (Russell 1980) classant les émotions sur deux axes : valence et arousal. Utilisé comme fallback quand le modèle VAD n'est pas disponible. |
| **One Euro Filter** | — | Filtre adaptatif temps réel (Casiez et al. CHI 2012). Ajuste son coefficient de lissage à la vitesse du signal. Élimine le jitter sans introduire de délai. Appliqué aux 3 métriques d'engagement. |

---

## Intelligence Artificielle — Engagement

| Terme | Signification | Description dans le projet |
|---|---|---|
| **Formule CDC** | Cahier Des Charges — Section 4.3 | Formule de calcul du score d'engagement global : `engagement = (0.4 × présence + 0.3 × regard + 0.3 × expression) × 100`. |
| **EWMA** | Exponentially Weighted Moving Average | Moyenne mobile pondérée exponentiellement. Utilisée pour les alertes d'engagement. Demi-vie 30 secondes : `w_i = exp(t_i × ln2 / 30)`. |
| **Gaussienne 2D** | — | Fonction mathématique utilisée pour convertir les angles yaw/pitch en score de focalisation : `exp(-(yaw² + pitch²) / (2σ²))`, σ = 20° (fovea humaine). |
| **Seuil critique** | — | Score d'engagement en dessous duquel une alerte est déclenchée. Valeur par défaut : **50%** (conforme cahier des charges). Configurable via `ENGAGEMENT_THRESHOLD`. |
| **Alerte WARNING** | — | Alerte déclenchée quand EWMA < 50% avec une pente de régression ≥ −0.3 (baisse stable). |
| **Alerte CRITICAL** | — | Alerte déclenchée quand EWMA < 50% avec une pente de régression < −0.3 (chute rapide de l'attention). |
| **Drop-Oldest** | — | Stratégie de gestion de la file d'attente asynchrone du module engagement. Quand la queue est pleine (100 frames), la frame la plus ancienne est abandonnée. |

---

## RAG & Base de connaissances

| Terme | Signification | Description dans le projet |
|---|---|---|
| **RAG** | Retrieval-Augmented Generation | Technique IA combinant recherche dans une base de connaissances (ChromaDB) et génération par LLM (Gemini). Produit résumé, quiz et recommandations pédagogiques. |
| **Dual-RAG** | — | Mode RAG hybride utilisé pour les recommandations. Interroge deux sources simultanément : chunks du cours de la séance + base de connaissances pédagogiques. |
| **Chunking** | — | Découpage d'un document en fragments de 500 caractères (chevauchement 50) via `RecursiveCharacterTextSplitter`. Chaque chunk est indexé indépendamment dans ChromaDB. |
| **all-MiniLM-L6-v2** | — | Modèle sentence-transformers utilisé pour l'encodage des chunks et des requêtes. Produit des vecteurs de 384 dimensions. Exécuté localement (aucun appel externe). |
| **ChromaDB** | — | Base de données vectorielle open source. Stocke les embeddings de chunks avec leurs métadonnées. Deux collections : `session_contents` et `knowledge_base`. |
| **Top-K** | — | Nombre de chunks retournés par ChromaDB. Mode principal : récupération exhaustive ordonnée (`get_all_session_chunks`, max 60). Fallback sémantique : Top-K=20 (résumé), Top-K=15 (quiz). Dual-RAG Recommandations : 3 chunks cours + 2 chunks base pédagogique. |
| **Température LLM** | — | Paramètre de créativité du LLM (0.0 = déterministe, 1.0 = très créatif). Valeur utilisée : **0.3** pour des réponses précises et reproductibles. |
| **Gemini** | Google Gemini 2.5 Flash Lite | LLM exclusif du module RAG. Appelé via l'API Google (`generativelanguage.googleapis.com`). Aucun fallback — si la clé est absente, toutes les routes RAG retournent `503`. |
| **Base KB** | Base de Connaissances | Fichier `knowledge_base_50_entries.json` — 50 stratégies pédagogiques validées issues de la littérature scientifique. Ingérée une seule fois au démarrage. |

---

## Architecture & Développement

| Terme | Signification | Description dans le projet |
|---|---|---|
| **FastAPI** | — | Framework Python asynchrone pour les API REST. Génère automatiquement la documentation Swagger/OpenAPI. Backend principal sur le port 8000. |
| **AI Engine** | — | Microservice FastAPI dédié au traitement IA (port 8001). Indépendant du backend principal — ne communique jamais directement avec la base de données. |
| **SQLAlchemy** | — | ORM Python. Traduit les modèles Python en tables PostgreSQL et les requêtes en SQL. Utilise le pattern `Session` injecté par dépendance FastAPI. |
| **Pydantic** | — | Bibliothèque de validation de données utilisée par FastAPI. Tous les schémas d'entrée/sortie des routes sont des modèles Pydantic. |
| **ORM** | Object-Relational Mapper | Voir SQLAlchemy. |
| **Singleton** | — | Pattern de conception garantissant qu'une seule instance d'un objet est créée. Utilisé pour les modèles IA (YOLO, ArcFace, L2CS-Net, HSEmotion) afin d'éviter de charger plusieurs fois les poids en mémoire. |
| **UUID** | Universally Unique Identifier | Identifiant unique de 128 bits. Toutes les clés primaires du projet utilisent des UUID générés par PostgreSQL (`gen_random_uuid()`). |
| **SPA** | Single Page Application | Application web dont le routage est géré côté client sans rechargement de page. Le frontend SmartLearn-Presence est une SPA React. |
| **React Context** | — | Mécanisme de React pour partager de l'état global entre composants sans prop drilling. Utilisé pour `AuthContext`, `ThemeContext` et `ToastContext`. |
| **Tailwind CSS** | — | Framework CSS utilitaire. Toutes les classes CSS sont générées au build, aucun fichier CSS personnalisé volumineux. |
| **Mode dégradé** | — | Comportement de l'application quand le microservice AI Engine est indisponible. L'enseignant peut valider les présences manuellement via email. Le cours n'est jamais bloqué. |
| **CORS** | Cross-Origin Resource Sharing | Mécanisme HTTP permettant au frontend (`:5173`) d'appeler le backend (`:8000`). Configuré via `CORSMiddleware` dans `app.py`. |


---

## Nouveaux Modules — Sécurité, Notifications & Réclamations

| Terme | Signification | Description dans le projet |
|---|---|---|
| **Rate Limiting** | Limitation du taux de requêtes | Protection contre les attaques par force brute sur les endpoints sensibles (`/auth/login`, `/auth/forgot-password`). Implémenté avec `slowapi`. |
| **Refresh Token** | Jeton de renouvellement JWT | Mécanisme permettant de renouveler automatiquement le token d'accès JWT expiré sans demander à l'utilisateur de se reconnecter. Endpoint : `POST /auth/refresh`. |
| **Reset Token** | Jeton de réinitialisation de mot de passe | Jeton unique à usage unique, valide 30 minutes (`reset_token_expires_at`). Envoyé par email via SMTP ou affiché dans les logs serveur en mode développement. |
| **CORS** | Cross-Origin Resource Sharing | Mécanisme de sécurité navigateur contrôlant les requêtes cross-origines. Configuré dynamiquement via `CORS_ORIGINS` dans `.env`. |
| **One Euro Filter** | Filtre de lissage adaptatif (temps réel) | Filtre passe-bas adaptatif développé par Casiez et al. (2012). Lisse les scores d'engagement en éliminant le bruit de haute fréquence tout en préservant la réactivité. **Un filtre indépendant par étudiant** (`self._student_smoothers: Dict[str, EngagementSmoother]`). |
| **Notifications** | Alertes système utilisateur | Système de messages instantanés envoyés aux utilisateurs (enseignant, étudiant, admin) pour signaler des événements importants (nouvelle réclamation, résolution, alerte engagement). Persistées dans la table `notifications`. |
| **Claims / Réclamations** | Réclamations officielles | Système de communication formelle bidirectionnel permettant aux étudiants, enseignants et admins d'émettre et de traiter des demandes (problème de caméra, contestation de présence, question pédagogique). Persistées dans la table `claims`. Cycle de vie : `pending` → `resolved` / `rejected`. |
| **ACID** | Atomicité, Cohérence, Isolation, Durabilité | Propriétés garantissant la fiabilité des transactions PostgreSQL. Chaque commit de frame ou de présence est atomique et durable — aucune donnée n'est perdue en cas d'arrêt brutal du serveur. |
| **Polling Silencieux** | Synchronisation en arrière-plan | Technique de synchronisation périodique (toutes les 2.5s) sans affichage de spinner ni rechargement de page. Permet des mises à jour temps réel transparentes pour l'utilisateur. |
