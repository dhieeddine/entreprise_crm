import logging
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import Notification
from app.schemas import NotificationOut
from app.security import AuthenticatedUser, get_current_user

router = APIRouter(prefix="/api/notifications", tags=["Notifications"])
logger = logging.getLogger(get_settings().service_name)


def _scoped_query(db: Session, current_user: AuthenticatedUser):
    query = db.query(Notification)
    if current_user.role != "ADMIN":
        query = query.filter(
            or_(
                Notification.recipient_user_id == current_user.id,
                Notification.recipient_user_id.is_(None),
            )
        )
    return query


@router.get("", response_model=list[NotificationOut])
def list_notifications(
    unread_only: bool = Query(default=False),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> list[NotificationOut]:
    query = _scoped_query(db, current_user)
    if unread_only:
        query = query.filter(Notification.is_read.is_(False))
    items = query.order_by(Notification.created_at.desc(), Notification.id.desc()).limit(limit).all()
    return [NotificationOut.model_validate(item) for item in items]


@router.get("/unread-count")
def get_unread_count(
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> dict[str, int]:
    count = _scoped_query(db, current_user).filter(Notification.is_read.is_(False)).count()
    return {"unread_count": count}


@router.patch("/read-all")
def mark_all_as_read(
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> dict[str, int]:
    updated = (
        _scoped_query(db, current_user)
        .filter(Notification.is_read.is_(False))
        .update({"is_read": True}, synchronize_session=False)
    )
    db.commit()
    return {"updated": updated}


@router.patch("/{notification_id}/read", response_model=NotificationOut)
def mark_as_read(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> NotificationOut:
    notif = db.query(Notification).filter(Notification.id == notification_id).first()
    if not notif:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification introuvable.")
    if (
        current_user.role != "ADMIN"
        and notif.recipient_user_id is not None
        and notif.recipient_user_id != current_user.id
    ):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Accès refusé.")

    notif.is_read = True
    db.commit()
    db.refresh(notif)
    return NotificationOut.model_validate(notif)
