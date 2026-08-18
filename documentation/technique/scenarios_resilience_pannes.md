# Scénarios de Résilience & Tolérance aux Pannes — SmartLearn-Presence

Ce document formalise les mécanismes de haute disponibilité, de tolérance aux pannes et de dégradation gracieuse implémentés dans la plateforme **SmartLearn-Presence**.

---

## 🎯 Vue d'Ensemble des 5 Scénarios de Résilience

| # | Scénario de Panne | Composant Affecté | Comportement Sans Résilience | Comportement Avec Résilience (SmartLearn) |
|---|---|---|---|---|
| **1** | **Panne AI Engine (Port 8001)** | Microservice Vision IA | Écran bloqué, fausses alertes d'inattention, éjection de séance | Bascule automatique en **Mode Résilience** (`service_down=True`), neutralisation des alertes critiques, présence validée maintenue. |
| **2** | **Coupure Réseau / Wi-Fi** | Connectivité Client $\leftrightarrow$ Serveur | Déconnexion forcée, perte du statut présent, échec du cours | Reconnexions silencieuses en arrière-plan, alerte d'inactivité enseignant (`Caméra coupée`), reprise automatique au retour du réseau sans recharger. |
| **3** | **Saturation / Erreur Gemini** | API LLM Cloud (RAG) | Blocage infini du dashboard, crash de la génération | Interception propre des exceptions HTTP/API, notification claire à l'enseignant, tableau de bord 100% réactif. |
| **4** | **Caméra HS / Matériel Défaillant** | Périphérique Webcam | Étudiant marqué absent à 0% sans recours possible | **Pointage Manuel sécurisé** par l'enseignant + module officiel de **Réclamations** avec traçabilité. |
| **5** | **Arrêt Brutal du Serveur** | Panne de Courant / Crash Backend | Perte des présences et des métriques en mémoire | Persistance transactionnelle immédiate dans **PostgreSQL** (ACID). Récupération intégrale des états au redémarrage. |

---

## 🚨 Scénario 1 : Panne du Microservice IA (Port 8001)

### 1.1 Contexte et Enjeu
Le microservice d'analyse visuelle (`ai_engine/api.py` sur le port 8001) exécute des modèles lourds (YOLOv8-Face, MediaPipe FaceMesh 468 points, L2CS-Net et HSEmotion). En cas de surchauffe CPU, de manque de mémoire ou de plantage du processus, le serveur principal (`backend` sur le port 8000) ne doit pas faire échouer la séance de l'étudiant.

### 1.2 Implémentation Technique
- **Interception des Timeouts & Erreurs de Connexion (`backend/engagement/routes.py`) :**
  ```python
  try:
      async with httpx.AsyncClient(timeout=15.0) as client:
          resp = await client.post(f"{VISION_SERVICE_URL}/analyze-engagement", files=files, params={"student_id": str(current_student.id)})
      if resp.status_code == 200:
          vision_raw = resp.json()
      else:
          is_vision_down = True
  except Exception as exc:
      logger.warning(f"[Routes] Vision inaccessible (mode résilience actif) : {exc}")
      is_vision_down = True

  if is_vision_down:
      return schemas.EngagementRecordResponse(
          success=True,
          log_id="ai_engine_offline",
          engagement_score=None,
          is_attentive=True,
          alert_triggered=False,
          service_down=True,
          alert_message="Service d'analyse IA temporairement indisponible — Votre présence reste validée.",
          emotion_label="Service en pause",
          gaze_direction="Centre",
          bilstm_backend="unavailable",
          presence_score=1.0,
          engagement_level=2,
          temporal_ready=False
      )
  ```
- **Comportement Frontend (`EngagementWebcamTracker.jsx`) :**
  - Affichage d'un bandeau bleu rassurant : *« 🛡️ Mode Résilience Actif · Service d'analyse IA en pause. Votre présence au cours reste bien validée et comptabilisée. »*
  - Désactivation automatique des alertes d'inattention (pas de faux négatif).

---

## 🌐 Scénario 2 : Coupure de Connexion Internet / Wi-Fi

### 2.1 Contexte et Enjeu
Dans un contexte universitaire, des micro-coupures de Wi-Fi ou des pertes de paquets de 1 à 3 minutes peuvent survenir. L'étudiant ne doit pas être pénalisé pour une coupure temporaire.

### 2.2 Implémentation Technique
- **Côté Étudiant :**
  - Le tracker webcam capture les frames et tente l'envoi via un client HTTP résilient.
  - En cas d'échec réseau (`FetchError` / `NetworkError`), l'application continue de fonctionner en arrière-plan sans bloquer l'affichage du cours.
  - Dès que la connexion est rétablie, l'envoi des frames reprend automatiquement sans nécessiter de rafraîchissement (`F5`) ni de re-scan facial.
- **Côté Enseignant (`TeacherDashboard.jsx` & `backend/engagement/crud.py`) :**
  - Si aucune frame n'est reçue pendant plus de 90 secondes, le statut de l'étudiant passe en `⚠️ Caméra coupée` et une alerte apparaît dans le panneau d'alertes :
    > 🔴 *« [Nom Étudiant] : Flux vidéo interrompu / Caméra inactive depuis X min »*
  - Dès la reconnexion de l'étudiant, l'alerte disparaît automatiquement et son statut repasse en `🟢 En direct`.

---

## 📄 Scénario 3 : Saturation ou Erreur de l'API Google Gemini

### 3.1 Contexte et Enjeu
La génération des résumés pédagogiques et des Quiz QCM de 10 questions repose sur l'API externe Google Gemini. En cas de dépassement de quota (HTTP 429), de clé API invalide ou d'indisponibilité de l'API Cloud, le tableau de bord enseignant ne doit pas crasher.

### 3.2 Implémentation Technique
- **Backend (`backend/rag/generation.py` & `routes.py`) :**
  - Les appels à `genai.GenerativeModel.generate_content` sont encapsulés dans des blocs `try/except` avec logging détaillé.
  - En cas d'erreur de clé ou de quota, une exception `HTTPException(status_code=503, detail="Service de génération IA temporairement indisponible...")` est levée avec un message explicite.
- **Frontend (`TeacherDashboard.jsx`) :**
  - L'état de chargement (`ragLoading`) est réinitialisé dans le bloc `finally`.
  - Un Toast d'erreur lisible est affiché à l'enseignant, laissant les autres fonctionnalités (présence, webcam, alertes) 100% opérationnelles.

---

## 📸 Scénario 4 : Caméra Défaillante / Refus Matériel

### 4.1 Contexte et Enjeu
Un étudiant dont la webcam est physiquement cassée ou dont le navigateur bloque l'accès à la caméra ne doit pas être bloqué sans alternative.

### 4.2 Implémentation Technique
- **Solution 1 : Pointage Manuel par l'Enseignant :**
  - Dans la liste des étudiants du tableau de bord enseignant, un bouton `+ Pointer` est présent à côté de chaque étudiant absent.
  - L'enseignant clique sur `+ Pointer` $\rightarrow$ Appel `POST /sessions/{id}/manual-attend` $\rightarrow$ L'étudiant est immédiatement marqué présent (`recognition_score=None`, `isManual=True`).
  - L'étudiant est identifié dans la liste par son initiale alphabétique colorée (différenciée des photos issues de la reconnaissance faciale).
- **Solution 2 : Module Officiel de Réclamations (`backend/claims/` & `ClaimsPage.jsx`) :**
  - L'étudiant dépose une réclamation formelle (catégorie *Problème technique caméra* ou *Absence justifiée*).
  - L'enseignant ou l'administrateur reçoit la réclamation avec le nom complet de l'étudiant, l'examine et peut valider la présence rétroactivement.

---

## 💾 Scénario 5 : Arrêt Brutal du Serveur (Coupure de Courant / Crash)

### 5.1 Contexte et Enjeu
Si la machine hôte s'éteint brutalement au cours d'une séance de 90 minutes, l'historique des présences et des mesures d'engagement déjà accumulées ne doit pas être perdu.

### 5.2 Implémentation Technique
- **Persistance Transactionnelle ACID (PostgreSQL) :**
  - Chaque frame analysée fait l'objet d'une transaction validée (`db.commit()`) dans la table `engagement_records`.
  - Chaque scan facial est immédiatement persisté dans `attendances`.
  - Aucune métrique critique n'est conservée uniquement en mémoire vive (RAM).
- **Récupération au Redémarrage :**
  - Au redémarrage d'Uvicorn/FastAPI, la base de données recharge instantanément l'intégralité des séances, présences et métriques chronologiques antérieures.
