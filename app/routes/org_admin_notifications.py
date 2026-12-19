from app.time_utils import utcnow_naive
from app.routes.org_admin_shared import _get_current_org_admin
from fastapi import APIRouter, Depends, HTTPException, Request, Query
from sqlalchemy import func
from sqlalchemy.orm import Session
from datetime import datetime
from app.db import get_db
from app.models import OrgAdminNotification
from app.services.affiliate_communications import record_communication_read

router = APIRouter()


def _serialize_org_admin_notification(
    notification: OrgAdminNotification,
) -> dict[str, object]:
    return {
        "id": notification.id,
        "type": notification.type,
        "title": notification.title,
        "body": notification.body,
        "href": notification.href,
        "is_read": bool(notification.is_read),
        "created_at": notification.created_at.isoformat()
        if notification.created_at
        else None,
        "read_at": notification.read_at.isoformat() if notification.read_at else None,
    }


@router.get("/notifications")
def list_org_admin_notifications(
    request: Request,
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    items = (
        db.query(OrgAdminNotification)
        .filter(
            OrgAdminNotification.admin_user_id == admin.id,
            OrgAdminNotification.org_id == admin.org_id,
        )
        .order_by(
            OrgAdminNotification.created_at.desc(),
            OrgAdminNotification.id.desc(),
        )
        .limit(limit)
        .all()
    )
    unread_count = (
        db.query(func.count(OrgAdminNotification.id))
        .filter(
            OrgAdminNotification.admin_user_id == admin.id,
            OrgAdminNotification.org_id == admin.org_id,
            OrgAdminNotification.is_read.is_(False),
        )
        .scalar()
        or 0
    )
    return {
        "items": [_serialize_org_admin_notification(item) for item in items],
        "unread_count": int(unread_count),
    }


@router.get("/notifications/unread-count")
def get_org_admin_notifications_unread_count(
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    unread_count = (
        db.query(func.count(OrgAdminNotification.id))
        .filter(
            OrgAdminNotification.admin_user_id == admin.id,
            OrgAdminNotification.org_id == admin.org_id,
            OrgAdminNotification.is_read.is_(False),
        )
        .scalar()
        or 0
    )
    return {"unread_count": int(unread_count)}


@router.post("/notifications/{notification_id}/read")
def mark_org_admin_notification_read(
    request: Request,
    notification_id: int,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    notification = (
        db.query(OrgAdminNotification)
        .filter(
            OrgAdminNotification.id == notification_id,
            OrgAdminNotification.admin_user_id == admin.id,
            OrgAdminNotification.org_id == admin.org_id,
        )
        .first()
    )
    if not notification:
        raise HTTPException(status_code=404, detail="Notifica non trovata.")

    if not notification.is_read:
        notification.is_read = True
        notification.read_at = utcnow_naive()
        if notification.communication_id is not None:
            record_communication_read(
                db, communication_id=notification.communication_id,
                admin_user_id=admin.id, now=notification.read_at,
            )
        db.add(notification)
        db.commit()

    return {"ok": True, "notification": _serialize_org_admin_notification(notification)}


@router.delete("/notifications/{notification_id}")
def delete_org_admin_notification(
    request: Request,
    notification_id: int,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    notification = (
        db.query(OrgAdminNotification)
        .filter(
            OrgAdminNotification.id == notification_id,
            OrgAdminNotification.admin_user_id == admin.id,
            OrgAdminNotification.org_id == admin.org_id,
        )
        .first()
    )
    if not notification:
        raise HTTPException(status_code=404, detail="Notifica non trovata.")

    was_unread = not bool(notification.is_read)
    db.delete(notification)
    db.commit()
    return {"ok": True, "deleted_notification_id": notification_id, "was_unread": was_unread}


@router.post("/notifications/read-all")
def mark_all_org_admin_notifications_read(
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    now = utcnow_naive()
    communication_notifications = db.query(OrgAdminNotification).filter(
        OrgAdminNotification.admin_user_id == admin.id,
        OrgAdminNotification.org_id == admin.org_id,
        OrgAdminNotification.communication_id.is_not(None),
        OrgAdminNotification.is_read.is_(False),
    ).all()
    for notification in communication_notifications:
        record_communication_read(
            db, communication_id=notification.communication_id,
            admin_user_id=admin.id, now=now,
        )
    updated = (
        db.query(OrgAdminNotification)
        .filter(
            OrgAdminNotification.admin_user_id == admin.id,
            OrgAdminNotification.org_id == admin.org_id,
            OrgAdminNotification.is_read.is_(False),
        )
        .update(
            {
                OrgAdminNotification.is_read: True,
                OrgAdminNotification.read_at: now,
            },
            synchronize_session=False,
        )
    )
    db.commit()
    return {"ok": True, "updated": int(updated or 0)}
