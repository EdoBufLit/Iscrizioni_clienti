from app.time_utils import utcnow_naive
from app.routes.super_admin_shared import _require_super_admin
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session, joinedload
from datetime import datetime
from typing import Optional
from sqlalchemy import case, cast, or_, String
from app.db import get_db
from app.services.member_search import member_name_search_match, normalize_member_search
from app.models import Organization, Member, PaymentMethod
from app.services.member_membership_correction import (
    MembershipTypeCorrectionBody,
    can_correct_membership_type,
    correct_temporary_membership_to_annual,
)
from app.services.member_activity import (
    get_member_lifecycle_status,
    is_member_active,
    member_active_filters,
    member_expired_filters,
)
from app.services.card_identity import card_namespace, card_number_label

router = APIRouter()


_ALLOWED_MEMBER_PAYMENT_METHODS = {
    PaymentMethod.CASH.value,
    PaymentMethod.BONIFICO.value,
}


def _serialize_member_payment_method(value) -> str | None:
    if value is None:
        return None
    if isinstance(value, PaymentMethod):
        return value.value
    text = str(value).strip()
    if not text:
        return None
    upper = text.upper()
    return upper if upper in _ALLOWED_MEMBER_PAYMENT_METHODS else text


@router.get("/members")
def super_admin_member_registry(
    request: Request,
    org_id: Optional[int] = None,
    q: Optional[str] = None,
    status: Optional[str] = None,
    order: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db),
):
    _require_super_admin(request, db)

    current_time = utcnow_naive()
    status_filter = (status or "").strip().lower()
    search_term = normalize_member_search(q)

    query = db.query(Member).options(joinedload(Member.organization)).filter(
        Member.deleted_at.is_(None)
    )

    if org_id is not None:
        query = query.filter(Member.org_id == org_id)

    if search_term:
        pattern = f"%{search_term}%"
        query = query.filter(
            or_(
                member_name_search_match(search_term),
                Member.email.ilike(pattern),
                Member.fiscal_code.ilike(pattern),
                cast(Member.card_no, String).ilike(pattern),
                Member.organization.has(Organization.name.ilike(pattern)),
            )
        )

    if status_filter == "active":
        query = query.filter(*member_active_filters(now=current_time))
    elif status_filter == "pending":
        query = query.filter(
            Member.status.in_(["pending_verification", "pending_docs", "pending_cards"])
        )
    elif status_filter == "rejected":
        query = query.filter(Member.status == "rejected")
    elif status_filter == "expired":
        query = query.filter(*member_expired_filters(now=current_time))

    total = query.count()

    status_rank = case(
        (Member.status == "active", 1),
        (Member.status == "pending_verification", 2),
        (Member.status == "pending_docs", 3),
        (Member.status == "pending_cards", 4),
        (Member.status == "rejected", 5),
        (Member.status == "expired", 6),
        else_=9,
    )
    sort_key = (order or "joined_at_desc").strip().lower()
    if sort_key == "card_no_desc":
        query = query.order_by(Member.card_no.desc().nullslast(), Member.id.desc())
    elif sort_key == "card_no_asc":
        query = query.order_by(Member.card_no.asc().nullslast(), Member.id.asc())
    elif sort_key == "joined_at_asc":
        query = query.order_by(Member.joined_at.is_(None), Member.joined_at.asc())
    elif sort_key == "name_asc":
        query = query.order_by(Member.last_name.asc(), Member.first_name.asc())
    elif sort_key == "name_desc":
        query = query.order_by(Member.last_name.desc(), Member.first_name.desc())
    elif sort_key == "status_asc":
        query = query.order_by(
            status_rank.asc(),
            Member.last_name.asc(),
            Member.first_name.asc(),
        )
    else:
        query = query.order_by(
            Member.joined_at.is_(None),
            Member.joined_at.desc(),
            Member.id.desc(),
        )

    members = query.offset(offset).limit(min(limit, 100)).all()

    base_counts_query = db.query(Member).filter(Member.deleted_at.is_(None))
    if org_id is not None:
        base_counts_query = base_counts_query.filter(Member.org_id == org_id)

    kpis = {
        "total": int(base_counts_query.count()),
        "active": int(
            base_counts_query.filter(*member_active_filters(now=current_time)).count()
        ),
        "pending": int(
            base_counts_query.filter(
                Member.status.in_(["pending_verification", "pending_docs", "pending_cards"])
            ).count()
        ),
        "expired": int(
            base_counts_query.filter(*member_expired_filters(now=current_time)).count()
        ),
        "rejected": int(base_counts_query.filter(Member.status == "rejected").count()),
    }

    return {
        "items": [
            {
                "id": member.id,
                "organization_id": member.org_id,
                "organization_name": member.organization.name if member.organization else None,
                "organization_slug": member.organization.slug if member.organization else None,
                "first_name": member.first_name,
                "last_name": member.last_name,
                "full_name": f"{member.first_name} {member.last_name}".strip(),
                "email": member.email,
                "phone": member.phone,
                "fiscal_code": member.fiscal_code,
                "status": get_member_lifecycle_status(member, now=current_time),
                "workflow_status": member.status.value
                if hasattr(member.status, "value")
                else str(member.status),
                "is_active": is_member_active(member, now=current_time),
                "card_no": member.card_no,
                "card_namespace": card_namespace(member),
                "card_number_label": card_number_label(member),
                "card_year": member.card_year,
                "joined_at": member.joined_at.isoformat() if member.joined_at else None,
            }
            for member in members
        ],
        "total": total,
        "kpis": kpis,
    }


@router.get("/members/{member_id}")
def super_admin_member_detail(
    request: Request,
    member_id: int,
    db: Session = Depends(get_db),
):
    _require_super_admin(request, db)

    member = (
        db.query(Member)
        .filter(
            Member.id == member_id,
            Member.deleted_at.is_(None),
        )
        .first()
    )
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    return {
        "id": member.id,
        "first_name": member.first_name,
        "last_name": member.last_name,
        "email": member.email,
        "phone": member.phone,
        "fiscal_code": member.fiscal_code,
        "payment_method": _serialize_member_payment_method(member.payment_method),
        "status": get_member_lifecycle_status(member, now=utcnow_naive()),
        "workflow_status": member.status.value
        if hasattr(member.status, "value")
        else str(member.status),
        "is_active": is_member_active(member, now=utcnow_naive()),
        "deleted_at": member.deleted_at.isoformat() if member.deleted_at else None,
        "card_no": member.card_no,
        "card_number": member.card_no,
        "card_namespace": card_namespace(member),
        "card_number_label": card_number_label(member),
        "card_year": member.card_year,
        "membership_type": "temporary" if member.membership_type == "temporary" else "annual",
        "can_correct_membership_type": can_correct_membership_type(member),
        "joined_at": member.joined_at.isoformat() if member.joined_at else None,
        "member_type": member.member_type,
        "internal_notes": member.internal_notes,
        "is_manual": bool(member.is_manual),
        "organization": {
            "id": member.organization.id,
            "name": member.organization.name,
            "slug": member.organization.slug,
        }
        if member.organization
        else None,
    }


@router.patch("/members/{member_id}/membership-type")
def correct_super_admin_member_membership_type(
    request: Request, member_id: int, body: MembershipTypeCorrectionBody,
    db: Session = Depends(get_db),
):
    admin = _require_super_admin(request, db)
    correct_temporary_membership_to_annual(db, member_id=member_id, actor=admin, request=request)
    db.commit()
    return super_admin_member_detail(request=request, member_id=member_id, db=db)
