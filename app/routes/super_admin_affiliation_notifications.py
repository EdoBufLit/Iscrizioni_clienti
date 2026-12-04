from datetime import timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import and_, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import get_db
from app.models_affiliation import AffiliationApplication, AffiliationEvent
from app.models_super_admin_notifications import SuperAdminAffiliationNoticeRead
from app.services.super_admin_auth import resolve_super_admin_session

router = APIRouter(prefix="/api/super-admin/affiliation-notifications")
SUBMISSION_NOTICE_FILTER = and_(
    AffiliationEvent.event_type == "application_submitted",
    AffiliationEvent.payload_json["notify_super_admin"].as_boolean().is_(True),
)


@router.get("")
def list_affiliation_notifications(
    request: Request,
    limit: int = Query(default=20, ge=1, le=50),
    db: Session = Depends(get_db),
):
    admin = resolve_super_admin_session(request, db).admin
    notice_feed = (
        db.query(
            AffiliationEvent,
            AffiliationApplication.organization_name,
            AffiliationApplication.organization_legal_name,
            SuperAdminAffiliationNoticeRead.event_id.label("read_event_id"),
        )
        .join(AffiliationApplication, AffiliationApplication.id == AffiliationEvent.application_id)
        .outerjoin(
            SuperAdminAffiliationNoticeRead,
            and_(
                SuperAdminAffiliationNoticeRead.admin_id == admin.id,
                SuperAdminAffiliationNoticeRead.event_id == AffiliationEvent.id,
            ),
        )
        .filter(SUBMISSION_NOTICE_FILTER)
    )
    unread_count = (
        notice_feed.with_entities(func.count(AffiliationEvent.id))
        .filter(SuperAdminAffiliationNoticeRead.event_id.is_(None))
        .scalar()
    )
    rows = (
        notice_feed.order_by(
            SuperAdminAffiliationNoticeRead.event_id.is_not(None),
            AffiliationEvent.created_at.desc(),
            AffiliationEvent.id.desc(),
        )
        .limit(limit)
        .all()
    )
    return {
        "unread_count": unread_count,
        "items": [
            {
                "id": event.id,
                "application_id": event.application_id,
                "organization_name": name or legal_name or "Associazione",
                "payment_status": (event.payload_json or {}).get("payment_status"),
                "created_at": event.created_at.replace(tzinfo=timezone.utc).isoformat(),
                "is_read": read_event_id is not None,
            }
            for event, name, legal_name, read_event_id in rows
        ],
    }


@router.post("/{event_id}/read")
def read_affiliation_notification(
    request: Request, event_id: int, db: Session = Depends(get_db)
):
    admin = resolve_super_admin_session(request, db).admin
    event_exists = (
        db.query(AffiliationEvent.id)
        .filter(AffiliationEvent.id == event_id, SUBMISSION_NOTICE_FILTER)
        .first()
    )
    if not event_exists:
        raise HTTPException(status_code=404, detail="Notifica non trovata.")

    receipt_key = (admin.id, event_id)
    if db.get(SuperAdminAffiliationNoticeRead, receipt_key) is None:
        try:
            with db.begin_nested():
                db.add(SuperAdminAffiliationNoticeRead(admin_id=admin.id, event_id=event_id))
        except IntegrityError:
            if db.get(SuperAdminAffiliationNoticeRead, receipt_key) is None:
                raise
        db.commit()
    return {"ok": True}
