from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from uuid import UUID
from backend.config.database import get_db
from backend.auth.dependencies import get_current_user
from backend.models.user import User
from backend.notifications import crud, schemas

router = APIRouter(prefix="/notifications", tags=["Centre de Notifications"])

@router.get("/", response_model=schemas.NotificationListResponse)
def get_my_notifications(
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Récupère les notifications de l'utilisateur connecté avec le nombre de non lues."""
    notifs = crud.get_user_notifications(db=db, user_id=current_user.id, limit=limit)
    unread = crud.count_unread_notifications(db=db, user_id=current_user.id)
    return schemas.NotificationListResponse(
        unread_count=unread,
        notifications=notifs
    )

@router.patch("/{notification_id}/read", response_model=schemas.NotificationResponse)
def mark_read(
    notification_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Marque une notification comme lue."""
    notif = crud.mark_notification_as_read(db=db, notification_id=notification_id, user_id=current_user.id)
    if not notif:
        raise HTTPException(status_code=404, detail="Notification introuvable.")
    return notif

@router.patch("/read-all")
def mark_all_read(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Marque toutes les notifications de l'utilisateur connecté comme lues."""
    count = crud.mark_all_as_read(db=db, user_id=current_user.id)
    return {"success": True, "marked_count": count}
