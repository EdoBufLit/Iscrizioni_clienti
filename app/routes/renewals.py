from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from app import audit
from app.db import get_db
from app.middleware import get_client_ip
from app.models import AnnualMembershipTerm, MemberNotification
from app.routes import org_admin_quotes
from app.routes.org_admin_quotes import (
    ConfirmRenewalBody,
    ManualRenewalPaymentBody,
    SendRenewalRemindersBody,
    _get_org,
    _require_org_admin,
    confirm_org_admin_renewal,
    create_org_admin_manual_renewal_payment,
    export_org_admin_quotes,
    get_org_admin_quotes,
    send_org_admin_renewal_reminders,
)
from app.services.renewals import (
    create_renewal_checkout,
    get_account_member_from_session,
    request_renewal,
    serialize_annual_term,
    serialize_member_membership,
)
from app.services.sqlite_card_allocation_guard import sqlite_card_allocation_request_guard
from app.time_utils import utcnow_naive

router = APIRouter()

def _require_member(request: Request, db: Session):
    member = get_account_member_from_session(request, db)
    if member is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return member

@router.get("/api/member/membership")
def get_member_membership(
    request: Request,
    db: Session = Depends(get_db),
):
    member = _require_member(request, db)
    return serialize_member_membership(db, member=member)

@router.post(
    "/api/member/renewals",
    dependencies=[Depends(sqlite_card_allocation_request_guard)],
)
def create_member_renewal(
    request: Request,
    db: Session = Depends(get_db),
):
    member = _require_member(request, db)
    result = request_renewal(db, member=member)
    audit.log_operation(
        db,
        action="membership.renewal_requested",
        entity_type="annual_membership_term",
        entity_id=result.term.id,
        actor_member_id=member.id,
        actor_role="member",
        metadata={
            "org_id": member.org_id,
            "membership_year": result.term.membership_year,
            "action": result.action,
        },
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()
    return {
        "ok": True,
        "action": result.action,
        "checkout_required": result.checkout_required,
        "term": serialize_annual_term(db, result.term),
    }

@router.post(
    "/api/member/renewals/{term_id}/checkout",
    dependencies=[Depends(sqlite_card_allocation_request_guard)],
)
def create_member_renewal_checkout(
    term_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    member = _require_member(request, db)
    term = (
        db.query(AnnualMembershipTerm)
        .filter(
            AnnualMembershipTerm.id == term_id,
            AnnualMembershipTerm.member_id == member.id,
            AnnualMembershipTerm.org_id == member.org_id,
        )
        .first()
    )
    if term is None:
        raise HTTPException(status_code=404, detail="Rinnovo non trovato.")
    payment = create_renewal_checkout(
        db,
        member=member,
        term=term,
        request=request,
    )
    audit.log_operation(
        db,
        action="membership.renewal_checkout_created",
        entity_type="membership_payment",
        entity_id=payment.id,
        actor_member_id=member.id,
        actor_role="member",
        metadata={
            "org_id": member.org_id,
            "annual_term_id": term.id,
            "membership_year": term.membership_year,
        },
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()
    return {
        "payment_id": payment.id,
        "hosted_checkout_url": payment.hosted_checkout_url,
    }

@router.get("/api/member/notifications")
def list_member_notifications(
    request: Request,
    limit: int = Query(default=50, ge=1, le=100),
    unread_only: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    member = _require_member(request, db)
    query = db.query(MemberNotification).filter(
        MemberNotification.member_id == member.id,
        MemberNotification.org_id == member.org_id,
    )
    if unread_only:
        query = query.filter(MemberNotification.is_read.is_(False))
    items = query.order_by(MemberNotification.created_at.desc()).limit(limit).all()
    return {
        "items": [
            {
                "id": item.id,
                "type": item.type,
                "title": item.title,
                "body": item.body,
                "href": item.href,
                "is_read": bool(item.is_read),
                "created_at": item.created_at.isoformat() if item.created_at else None,
            }
            for item in items
        ],
        "unread_count": query.filter(MemberNotification.is_read.is_(False)).count(),
    }

@router.patch("/api/member/notifications/{notification_id}/read")
def mark_member_notification_read(
    notification_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    member = _require_member(request, db)
    notification = (
        db.query(MemberNotification)
        .filter(
            MemberNotification.id == notification_id,
            MemberNotification.member_id == member.id,
            MemberNotification.org_id == member.org_id,
        )
        .first()
    )
    if notification is None:
        raise HTTPException(status_code=404, detail="Notifica non trovata.")
    if not notification.is_read:
        notification.is_read = True
        notification.read_at = utcnow_naive()
        db.commit()
    return {"ok": True}

router.include_router(org_admin_quotes.router)
