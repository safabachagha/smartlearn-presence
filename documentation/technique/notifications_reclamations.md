# Architecture des Modules Notifications & Réclamations

Ce document décrit l'architecture, les modèles de données et les flux de communication des modules de **Notifications** et de **Réclamations (Claims)** dans **SmartLearn-Presence**.

---

## 1. Module de Notifications

### 1.1 Modèle de Données (`backend/models/notification.py`)
```sql
CREATE TABLE notifications (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    message TEXT NOT NULL,
    type VARCHAR(50) NOT NULL DEFAULT 'info', -- 'info', 'warning', 'success', 'alert', 'claim'
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE INDEX ix_notifications_user_id ON notifications(user_id);
CREATE INDEX ix_notifications_is_read ON notifications(is_read);
```

### 1.2 Endpoints REST (`backend/notifications/routes.py`)
- `GET /api/v1/notifications` : Récupère la liste des notifications de l'utilisateur connecté (triées par date décroissante).
- `PATCH /api/v1/notifications/{id}/read` : Marque une notification spécifique comme lue.
- `PATCH /api/v1/notifications/read-all` : Marque toutes les notifications de l'utilisateur comme lues.

### 1.3 Intégration Frontend & Badge Temps Réel
- Le composant [`Sidebar.jsx`](file:///c:/Users/Lenovo/Desktop/smartlearn-presence/frontend/src/components/Sidebar.jsx) interroge l'API toutes les 2.5 secondes.
- Si des notifications non-lues existent (`is_read == false`), une pastille rouge animée affiche le décompte exact.
- La page [`NotificationsPage.jsx`](file:///c:/Users/Lenovo/Desktop/smartlearn-presence/frontend/src/pages/NotificationsPage.jsx) permet de filtrer, consulter et marquer comme lues les notifications.

---

## 2. Module de Réclamations (Claims)

### 2.1 Modèle de Données (`backend/models/claim.py`)
```sql
CREATE TABLE claims (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    sender_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    recipient_id UUID REFERENCES users(id) ON DELETE SET NULL,
    recipient_role VARCHAR(50) NOT NULL, -- 'teacher', 'student', 'admin'
    claim_type VARCHAR(100) NOT NULL, -- 'camera_issue', 'attendance_dispute', 'pedagogical', 'technical', 'other'
    title VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'pending', -- 'pending', 'resolved', 'rejected'
    resolution_note TEXT,
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE INDEX ix_claims_sender_id ON claims(sender_id);
CREATE INDEX ix_claims_recipient_id ON claims(recipient_id);
CREATE INDEX ix_claims_status ON claims(status);
```

### 2.2 Matrice des Flux de Communication
```
┌─────────────────┐       Émet réclamation technique/absence      ┌─────────────────┐
│                 ├───────────────────────────────────────────────►│                 │
│    ÉTUDIANT     │                                               │   ENSEIGNANT    │
│                 │◄───────────────────────────────────────────────┤                 │
└────────┬────────┘       Réponse / Résolution / Note             └────────┬────────┘
         │                                                                 │
         │ Demande administrative                                          │ Signalement classe / scolarité
         ▼                                                                 ▼
┌───────────────────────────────────────────────────────────────────────────────────┐
│                                   ADMINISTRATEUR                                  │
│                 (Vision globale, arbitrage et réclamations ciblées)               │
└───────────────────────────────────────────────────────────────────────────────────┘
```

### 2.3 Endpoints REST (`backend/claims/routes.py`)
- `POST /api/v1/claims` : Création d'une nouvelle réclamation (avec ciblage du rôle et destinataire optionnel).
- `GET /api/v1/claims/my` : Récupère les réclamations envoyées par l'utilisateur connecté.
- `GET /api/v1/claims/teacher` : Récupère les réclamations adressées à l'enseignant connecté.
- `GET /api/v1/claims/all` : [Admin] Récupère l'ensemble des réclamations du système.
- `PATCH /api/v1/claims/{id}/resolve` : Résout ou rejette une réclamation avec une note explicative.

### 2.4 Notifications Automatiques sur Événements de Réclamation
- À la création d'une réclamation, le destinataire (enseignant ou admin) reçoit immédiatement une notification système.
- À la résolution d'une réclamation, l'émetteur (étudiant ou enseignant) reçoit une notification avec la décision et la note de résolution.
