"""Temporary card fulfillment and preservation of previous issuances."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models import (
    AnnualMembershipTerm,
    Member,
    MemberNotification,
    MembershipPayment,
    MemberStatus,
    TemporaryMembershipPurchase,
)
from app.services.annual_memberships import as_rome_datetime, sync_annual_membership_term
from app.services.card_allocation import allocate_next_card, lock_card_allocation
from app.services.card_design import allocated_card_design_variant
from app.services.member_activity import is_member_active

PAID_STATUSES = ("completed", "manual_completed")


def utc(value: datetime | None = None) -> datetime:
    value = value or datetime.now(timezone.utc)
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def blocking_annual_term(db: Session, member_id: int, *, now: datetime | None = None) -> AnnualMembershipTerm | None:
    today = as_rome_datetime(now).date()
    return db.query(AnnualMembershipTerm).filter(
        AnnualMembershipTerm.member_id == member_id,
        AnnualMembershipTerm.status.notin_(("expired", "cancelled")),
        or_(
            (AnnualMembershipTerm.source == "renewal") & AnnualMembershipTerm.status.in_(
                ("due", "payment_pending", "approved_waiting_card", "paid_waiting_card", "scheduled")
            ),
            (AnnualMembershipTerm.card_no.isnot(None)) & (AnnualMembershipTerm.valid_through >= today),
        ),
    ).order_by(AnnualMembershipTerm.membership_year.desc()).first()


def _approved_account(member: Member) -> bool:
    status = member.status.value if isinstance(member.status, MemberStatus) else str(member.status)
    return bool(member.deleted_at is None and status in ("active", "expired")
                and member.card_no is not None and member.card_year is not None)


def preserve_current_card(db: Session, member: Member) -> None:
    """Keep the old token/stock identity before replacing Member's current pointer."""
    if member.card_no is None or member.card_year is None:
        return
    if member.membership_type != "temporary":
        sync_annual_membership_term(db, member, source="before_temporary_purchase")
        db.flush()
        return
    existing = db.query(TemporaryMembershipPurchase.id).filter(
        TemporaryMembershipPurchase.member_id == member.id,
        TemporaryMembershipPurchase.card_no == member.card_no,
        TemporaryMembershipPurchase.card_year == member.card_year,
    ).first()
    if not existing:
        db.add(TemporaryMembershipPurchase(
            member_id=member.id, org_id=member.org_id, source="legacy", method="legacy",
            status="expired", amount=member.membership_fee_snapshot,
            currency=member.organization.membership_fee_currency or "EUR",
            card_no=member.card_no, card_year=member.card_year, batch_id=member.batch_id,
            card_design_variant=member.card_design_variant,
            numbering_scope_id=member.numbering_scope_id,
            issued_at=member.valid_from or member.joined_at,
            valid_from=member.valid_from, valid_until=member.valid_until,
        ))
        db.flush()


def fulfill_purchase(db: Session, *, purchase: TemporaryMembershipPurchase, payment: MembershipPayment,
                     now: datetime | None = None) -> bool:
    from app.services.card_holds import reserved_payment_allocation, settle_paid_reservation_for_existing_card
    if payment.status not in PAID_STATUSES or payment.temporary_purchase_id != purchase.id:
        raise HTTPException(status_code=409, detail="Pagamento temporanea non confermato.")
    lock_card_allocation(db, purchase.org_id, int(payment.reserved_card_year or as_rome_datetime(now).year))
    member = db.execute(select(Member).where(Member.id == purchase.member_id).with_for_update()
                        .execution_options(populate_existing=True)).scalar_one()
    purchase = db.execute(select(TemporaryMembershipPurchase).where(
        TemporaryMembershipPurchase.id == purchase.id).with_for_update()
        .execution_options(populate_existing=True)).scalar_one()
    if purchase.card_no is not None:
        settle_paid_reservation_for_existing_card(db, payment, purchase)
        return False
    purchase.status = "paid_waiting_card"
    if not _approved_account(member) or not member.organization.is_active:
        purchase.issue_reason = "account_requires_review"
        return False
    if is_member_active(member, now=now):
        purchase.issue_reason = "another_card_is_valid"
        return False
    if blocking_annual_term(db, member.id, now=now):
        purchase.issue_reason = "annual_membership_in_progress"
        return False
    preserve_current_card(db, member)
    try:
        allocation = reserved_payment_allocation(db, payment, now=now)
        if allocation is None:
            allocation = allocate_next_card(db, member.org_id, as_rome_datetime(now).year)
    except HTTPException as exc:
        if exc.status_code != 409:
            raise
        purchase.issue_reason = "card_stock_unavailable"
        return False
    released_at = utc(now)
    duration = timedelta(**{"hours" if purchase.duration_unit == "hours" else "days": purchase.duration_value})
    purchase.card_no, purchase.card_year = allocation.card_no, allocation.year
    purchase.card_design_variant = allocated_card_design_variant(db, member.organization, allocation)
    purchase.batch_id, purchase.numbering_scope_id = allocation.batch_id, allocation.numbering_scope_id
    purchase.issued_at = purchase.valid_from = released_at
    purchase.valid_until = released_at + duration
    purchase.status, purchase.issue_reason = "active", None
    member.card_no, member.card_year = allocation.card_no, allocation.year
    member.card_design_variant = purchase.card_design_variant
    member.card_namespace = "digital"
    member.batch_id, member.numbering_scope_id = allocation.batch_id, allocation.numbering_scope_id
    member.membership_type = "temporary"
    member.annual_rolling_valid_through = None
    member.valid_from = released_at.replace(tzinfo=None)
    member.valid_until = purchase.valid_until.replace(tzinfo=None)
    member.membership_fee_snapshot = purchase.amount
    member.status, member.expired_at = MemberStatus.ACTIVE, None
    member.payment_required, member.payment_status = True, payment.status
    member.payment_completed_at = payment.confirmed_at
    member.card_is_paid, member.card_paid_at, member.card_payment_status = True, payment.confirmed_at, payment.status
    member.card_email_sent_at = member.card_delivered_at = None
    db.flush()
    if not db.query(MemberNotification.id).filter(
        MemberNotification.dedupe_key == f"temporary-issued:{purchase.id}"
    ).first():
        db.add(MemberNotification(
            member_id=member.id, org_id=member.org_id, type="renewal", title="Tessera temporanea attiva",
            body="La durata della tessera decorre da questo rilascio. La trovi nella tua area riservata.",
            href="/dashboard", dedupe_key=f"temporary-issued:{purchase.id}",
        ))
    from app.services.member_deferred_access import queue_activation_email
    queue_activation_email(db, member, dedupe_key=f"temporary-issued-email:{purchase.id}")
    return True
