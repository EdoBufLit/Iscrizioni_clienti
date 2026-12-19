"""Annual renewal fulfillment and promotion of paid terms."""
from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models import (
    AnnualMembershipTerm,
    AnnualMembershipTermStatus,
    Member,
    MemberNotification,
    MemberNotificationType,
    MembershipPayment,
    MembershipPaymentStatus,
    MembershipType,
    MemberStatus,
)
from app.services.annual_memberships import (
    ROME_TIMEZONE,
    allows_rolling_annual_validity,
    annual_membership_valid_through,
    annual_term_valid_through,
    as_rome_datetime,
    project_annual_term_validity,
    rolling_annual_valid_through,
)
from app.services.card_allocation import allocate_next_card, lock_card_allocation
from app.services.card_design import allocated_card_design_variant
from app.services.card_holds import reserved_payment_allocation
from app.services.card_identity import DIGITAL_CARD_NAMESPACE, card_namespace
from app.services.member_access import (
    can_access_member_account,
)
from app.services.payment_policy import PAID_MEMBERSHIP_STATUSES


def _utc_now(value: datetime | None = None) -> datetime:
    if value is None:
        return datetime.now(timezone.utc)
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _renewal_validity_period(
    current: AnnualMembershipTerm | None,
    *,
    membership_year: int,
    rolling: bool,
    now: datetime | None,
) -> tuple[date, date]:
    starts_on = as_rome_datetime(now).date() if rolling else date(membership_year, 1, 1)
    if current is not None and (rolling or current.rolling_validity):
        starts_on = max(starts_on, annual_term_valid_through(current) + timedelta(days=1))
    valid_through = (
        rolling_annual_valid_through(starts_on)
        if rolling
        else annual_membership_valid_through(membership_year)
    )
    return starts_on, valid_through


def _paid_payment_for_term(
    db: Session,
    term_id: int,
) -> MembershipPayment | None:
    return (
        db.query(MembershipPayment)
        .filter(
            MembershipPayment.annual_term_id == term_id,
            MembershipPayment.status.in_(list(PAID_MEMBERSHIP_STATUSES)),
        )
        .order_by(MembershipPayment.confirmed_at.desc(), MembershipPayment.id.desc())
        .first()
    )


def promote_renewal_term(
    db: Session,
    *,
    term: AnnualMembershipTerm,
    now: datetime | None = None,
) -> bool:
    org = lock_card_allocation(db, org_id=term.org_id, year=int(term.membership_year))
    if not org.is_active or org.deleted_at is not None:
        return False
    member = db.query(Member).filter(Member.id == term.member_id).with_for_update().populate_existing().first()
    db.query(AnnualMembershipTerm).filter(AnnualMembershipTerm.id == term.id).with_for_update().populate_existing().one()
    if term.card_no is None or term.card_year is None:
        return False
    local_today = as_rome_datetime(now).date()
    if term.status in {AnnualMembershipTermStatus.EXPIRED.value, AnnualMembershipTermStatus.CANCELLED.value}:
        return False
    if annual_term_valid_through(term) < local_today:
        term.status = AnnualMembershipTermStatus.EXPIRED.value
        term.deactivated_at = term.deactivated_at or _utc_now(now)
        return False
    if term.starts_on > local_today:
        term.status = AnnualMembershipTermStatus.SCHEDULED.value
        return False

    if member is None or member.deleted_at is not None:
        return False
    if not can_access_member_account(member):
        # A future paid/scheduled term must never silently undo an explicit
        # organization-admin rejection.
        return False
    if member.card_year is not None and int(member.card_year) > term.membership_year:
        return False
    from app.services.member_activity import is_member_active
    if member.membership_type == MembershipType.TEMPORARY.value and is_member_active(member, now=now):
        return False

    member.card_no = term.card_no
    member.card_namespace = card_namespace(term)
    member.card_year = term.card_year
    member.card_design_variant = term.card_design_variant
    member.batch_id = term.batch_id
    member.numbering_scope_id = term.numbering_scope_id
    member.membership_type = MembershipType.ANNUAL.value
    member.valid_from = (
        datetime.combine(term.starts_on, time.min, tzinfo=ROME_TIMEZONE)
        .astimezone(timezone.utc)
        .replace(tzinfo=None)
        if term.rolling_validity
        else datetime.combine(term.starts_on, time.min)
    )
    member.valid_until = None
    project_annual_term_validity(member, term)
    member.membership_fee_snapshot = term.fee_amount
    member.status = MemberStatus.ACTIVE
    member.expired_at = None

    paid = _paid_payment_for_term(db, term.id)
    if paid is not None:
        member.payment_status = paid.status
        member.payment_required = True
        member.payment_completed_at = paid.confirmed_at or _utc_now(now)
        member.card_is_paid = True
        member.card_paid_at = member.payment_completed_at
        member.card_payment_status = paid.status
    else:
        member.payment_required = False
        member.payment_status = MembershipPaymentStatus.NOT_REQUIRED.value
        member.payment_completed_at = None
        member.card_is_paid = False
        member.card_paid_at = None
        member.card_payment_status = None

    term.status = AnnualMembershipTermStatus.ACTIVE.value
    term.activated_at = term.activated_at or _utc_now(now)
    return True


def allocate_renewal_card(
    db: Session,
    *,
    term: AnnualMembershipTerm,
    now: datetime | None = None,
    approved_without_payment: bool = False,
    payment: MembershipPayment | None = None,
) -> bool:
    org = lock_card_allocation(db, org_id=term.org_id, year=int(term.membership_year))
    payment = payment or _paid_payment_for_term(db, term.id)
    if payment is not None:
        db.query(MembershipPayment).filter(MembershipPayment.id == payment.id).with_for_update().first()
    db.query(Member).filter(Member.id == term.member_id).with_for_update().populate_existing().first()
    db.query(AnnualMembershipTerm).filter(AnnualMembershipTerm.id == term.id).with_for_update().populate_existing().one()
    if term.status in {AnnualMembershipTermStatus.EXPIRED.value, AnnualMembershipTermStatus.CANCELLED.value}:
        return False
    if annual_term_valid_through(term) < as_rome_datetime(now).date():
        term.status = AnnualMembershipTermStatus.EXPIRED.value
        term.deactivated_at = term.deactivated_at or _utc_now(now)
        return False
    if term.member is None or not can_access_member_account(term.member):
        return False
    if term.card_no is not None:
        if payment is not None:
            from app.services.card_holds import settle_paid_reservation_for_existing_card
            settle_paid_reservation_for_existing_card(db, payment, term)
        promote_renewal_term(db, term=term, now=now)
        return False

    try:
        allocation = reserved_payment_allocation(db, payment, now=now) if payment is not None else None
        if allocation is None:
            allocation = allocate_next_card(db, org_id=term.org_id, year=term.membership_year, allow_year_override=False)
    except HTTPException as exc:
        if exc.status_code != 409:
            raise
        term.status = (
            AnnualMembershipTermStatus.PAID_WAITING_CARD.value
            if _paid_payment_for_term(db, term.id) is not None
            else (
                AnnualMembershipTermStatus.APPROVED_WAITING_CARD.value
                if approved_without_payment
                else AnnualMembershipTermStatus.DUE.value
            )
        )
        return False

    prior_term = (
        db.query(AnnualMembershipTerm)
        .filter(
            AnnualMembershipTerm.member_id == term.member_id,
            AnnualMembershipTerm.membership_year < term.membership_year,
            AnnualMembershipTerm.card_no.isnot(None),
        )
        .order_by(AnnualMembershipTerm.membership_year.desc())
        .first()
    )
    rolling = allows_rolling_annual_validity(db, org=org, scope_id=allocation.numbering_scope_id)
    term.starts_on, term.valid_through = _renewal_validity_period(
        prior_term, membership_year=term.membership_year, rolling=rolling, now=now
    )
    term.rolling_validity = rolling
    term.card_no = allocation.card_no
    term.card_namespace = DIGITAL_CARD_NAMESPACE
    term.card_year = allocation.year
    term.card_design_variant = allocated_card_design_variant(db, org, allocation)
    term.batch_id = allocation.batch_id
    term.numbering_scope_id = allocation.numbering_scope_id
    term.issued_at = term.issued_at or _utc_now(now)
    term.status = AnnualMembershipTermStatus.SCHEDULED.value
    promote_renewal_term(db, term=term, now=now)
    return True


def _create_member_notification(
    db: Session,
    *,
    member: Member,
    title: str,
    body: str,
    dedupe_key: str,
    href: str = "/dashboard",
) -> bool:
    if (
        db.query(MemberNotification.id)
        .filter(MemberNotification.dedupe_key == dedupe_key)
        .first()
        is not None
    ):
        return False
    db.add(
        MemberNotification(
            member_id=member.id,
            org_id=member.org_id,
            type=MemberNotificationType.RENEWAL.value,
            title=title,
            body=body,
            href=href,
            dedupe_key=dedupe_key,
        )
    )
    return True


def complete_renewal_payment(
    db: Session,
    *,
    payment: MembershipPayment,
    now: datetime | None = None,
) -> bool:
    term = payment.annual_term
    if term is None:
        return False
    issued = allocate_renewal_card(db, term=term, now=now, payment=payment)
    if not issued and term.card_no is None and term.status not in {AnnualMembershipTermStatus.EXPIRED.value, AnnualMembershipTermStatus.CANCELLED.value}:
        term.status = AnnualMembershipTermStatus.PAID_WAITING_CARD.value
    if term.status in {AnnualMembershipTermStatus.EXPIRED.value, AnnualMembershipTermStatus.CANCELLED.value}:
        _create_member_notification(
            db, member=term.member, title="Pagamento ricevuto per un'annualità non attiva",
            body=f"La quota {term.membership_year} è stata registrata, ma la tessera non può essere attivata. Contatta l'associazione per verificare il pagamento.",
            dedupe_key=f"renewal-payment-confirmed:{payment.id}",
        )
        return False
    _create_member_notification(
        db,
        member=term.member,
        title="Pagamento rinnovo confermato",
        body=(
            f"La quota {term.membership_year} è stata registrata. "
            + (
                "La nuova tessera è disponibile."
                if term.card_no is not None
                else "La tessera sarà assegnata appena disponibile."
            )
        ),
        dedupe_key=f"renewal-payment-confirmed:{payment.id}",
    )
    return issued
