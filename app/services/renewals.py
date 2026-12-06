from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from typing import Any, Iterable

from fastapi import HTTPException, Request
from sqlalchemy import func, or_, and_, case, cast, Numeric
from sqlalchemy.orm import Session, aliased

from app.config import settings
from app.db import SessionLocal
from app.models import (
    AdminRole,
    AdminUser,
    AnnualMembershipTerm,
    AnnualMembershipTermStatus,
    Member,
    MemberNotification,
    MemberNotificationType,
    MemberStatus,
    MembershipPayment,
    MembershipPaymentKind,
    MembershipPaymentSource,
    MembershipPaymentStatus,
    MembershipType,
    OrgAdminNotification,
    OrgAdminNotificationType,
    Organization,
    OrganizationPaymentProvider,
)
from app.services.annual_memberships import (
    ROME_TIMEZONE,
    allows_rolling_annual_validity,
    annual_membership_valid_through,
    annual_term_valid_through,
    as_rome_datetime,
    project_annual_term_validity,
    rolling_annual_valid_through,
    sync_annual_membership_term,
)
from app.services.card_allocation import allocate_next_card, lock_card_allocation
from app.services.card_design import allocated_card_design_variant
from app.services.card_reservations import reserve_payment_card, reserved_payment_allocation
from app.services.system_email_layout import build_system_email_html
from app.services.email_outbox import build_email_payload, enqueue_email
from app.services.email_sender import build_sender_payload
from app.services.member_sessions import resolve_member_session
from app.services.card_identity import DIGITAL_CARD_NAMESPACE, card_namespace, card_number_label
from app.services.renewal_availability import RENEWALS_OPEN_ON, renewals_available, require_renewals_open
from app.services.quote_reminders import quote_reminder_unavailable_reason, require_quote_reminder_available
from app.services.membership_payments import (
    PAID_MEMBERSHIP_STATUSES,
    create_checkout_reference,
    create_sumup_hosted_checkout,
    organization_has_sumup_config,
    payment_status_is_paid,
    persist_sumup_checkout_creation,
    reuse_existing_sumup_checkout,
)


logger = logging.getLogger(__name__)

RENEWAL_WINDOW_DAYS = 60
_RENEWED_STATUSES = {
    AnnualMembershipTermStatus.APPROVED_WAITING_CARD.value,
    AnnualMembershipTermStatus.SCHEDULED.value,
    AnnualMembershipTermStatus.ACTIVE.value,
    AnnualMembershipTermStatus.PAID_WAITING_CARD.value,
}


@dataclass(frozen=True)
class RenewalAction:
    term: AnnualMembershipTerm
    created: bool
    action: str
    checkout_required: bool = False


def _utc_now(value: datetime | None = None) -> datetime:
    if value is None:
        return datetime.now(timezone.utc)
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _status_value(value: object) -> str:
    if isinstance(value, MemberStatus):
        return value.value
    return str(value or "").strip().lower()


def can_access_member_account(member: Member | None) -> bool:
    """Keep approved former cardholders able to purchase/renew after expiry."""

    if member is None or member.deleted_at is not None:
        return False
    if _status_value(member.status) == MemberStatus.ACTIVE.value:
        return True
    return (
        _status_value(member.status) == MemberStatus.EXPIRED.value
        and member.card_no is not None
        and member.card_year is not None
    )


def get_account_member_from_session(request: Request, db: Session) -> Member | None:
    member = resolve_member_session(request, db)
    return member if can_access_member_account(member) else None


def get_latest_annual_term(db: Session, member_id: int) -> AnnualMembershipTerm | None:
    return (
        db.query(AnnualMembershipTerm)
        .filter(AnnualMembershipTerm.member_id == member_id)
        .order_by(
            AnnualMembershipTerm.membership_year.desc(),
            AnnualMembershipTerm.id.desc(),
        )
        .first()
    )


def get_current_annual_term(db: Session, member: Member) -> AnnualMembershipTerm | None:
    """Resolve the term represented by the legacy Member card pointer.

    A renewal may already have created a later scheduled/due term.  That later
    row must not become the source for another renewal until it is actually
    promoted to the member's current card.
    """

    if member.card_no is not None and member.card_year is not None:
        current = (
            db.query(AnnualMembershipTerm)
            .filter(
                AnnualMembershipTerm.member_id == member.id,
                AnnualMembershipTerm.card_no == member.card_no,
                AnnualMembershipTerm.card_year == member.card_year,
                AnnualMembershipTerm.card_namespace == card_namespace(member),
            )
            .order_by(AnnualMembershipTerm.id.desc())
            .first()
        )
        if current is not None:
            return current
    return get_latest_annual_term(db, member.id)


def get_annual_term(
    db: Session,
    *,
    member_id: int,
    membership_year: int,
) -> AnnualMembershipTerm | None:
    return (
        db.query(AnnualMembershipTerm)
        .filter(
            AnnualMembershipTerm.member_id == member_id,
            AnnualMembershipTerm.membership_year == membership_year,
        )
        .first()
    )


def _renewal_window_opens_on(term: AnnualMembershipTerm) -> date:
    return max(RENEWALS_OPEN_ON, annual_term_valid_through(term) - timedelta(days=RENEWAL_WINDOW_DAYS))


def _decimal_amount(value: object | None) -> Decimal:
    if value is None:
        return Decimal("0.00")
    return Decimal(str(value)).quantize(Decimal("0.01"))


def renewal_membership_year(member: Member, *, now: datetime | None = None) -> int | None:
    """Renew the next/current year, never an already elapsed missing year."""
    if member.card_year is None:
        return None
    return _renewal_year_after(
        int(member.card_year),
        as_rome_datetime(now).date(),
        rolling_valid_through=(
            member.annual_rolling_valid_through
            if member.membership_type != MembershipType.TEMPORARY.value
            else None
        ),
    )


def _renewal_year_after(
    issued_year: int, today: date, *, rolling_valid_through: date | None
) -> int:
    target_year = max(issued_year + 1, today.year)
    if rolling_valid_through is not None:
        starts_after_coverage = rolling_valid_through + timedelta(days=1)
        if starts_after_coverage > annual_membership_valid_through(target_year):
            # Keep the year's stock usable even if rolling validity is turned
            # off before this renewal is actually issued.
            return starts_after_coverage.year
    return target_year


def _renewal_year_for_term(term: AnnualMembershipTerm, today: date) -> int:
    return _renewal_year_after(
        term.membership_year,
        today,
        rolling_valid_through=term.valid_through if term.rolling_validity else None,
    )


def _renewal_source(db: Session, member: Member, *, now: datetime | None = None):
    if not can_access_member_account(member):
        raise HTTPException(status_code=409, detail="Questo socio non può rinnovare la tessera.")
    current = get_current_annual_term(db, member)
    if current is None or (member.membership_type != MembershipType.TEMPORARY.value and (
        current.card_no != member.card_no or current.card_year != member.card_year
    )):
        current = sync_annual_membership_term(db, member, source="renewal_legacy", now=now)
        db.flush()
    if current is None or current.card_no is None:
        raise HTTPException(status_code=409, detail="Annualità corrente non disponibile.")
    return current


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


def ensure_renewal_term(
    db: Session,
    *,
    member: Member,
    membership_year: int | None = None,
    now: datetime | None = None,
) -> tuple[AnnualMembershipTerm, bool]:
    current = _renewal_source(db, member, now=now)
    local_today = as_rome_datetime(now).date()
    available_year = _renewal_year_for_term(current, local_today)
    target_year = int(membership_year or available_year)
    if local_today > annual_membership_valid_through(target_year):
        raise HTTPException(status_code=409, detail="Non è possibile emettere una tessera per un'annualità già scaduta.")
    existing = get_annual_term(
        db,
        member_id=member.id,
        membership_year=target_year,
    )
    if existing is not None:
        if existing.status in {AnnualMembershipTermStatus.CANCELLED.value, AnnualMembershipTermStatus.EXPIRED.value}:
            raise HTTPException(status_code=409, detail="Questo rinnovo è concluso e non può essere riaperto.")
        return existing, False

    if target_year <= current.membership_year:
        raise HTTPException(
            status_code=409,
            detail="Il rinnovo deve essere successivo all'ultima tessera emessa.",
        )
    if target_year > available_year:
        raise HTTPException(status_code=409, detail="Questa annualità non è ancora disponibile per il rinnovo.")
    if current.rolling_validity and current.valid_through >= annual_membership_valid_through(target_year):
        raise HTTPException(status_code=409, detail="Questa annualità termina prima che possa iniziare la nuova tessera.")

    org = member.organization or db.query(Organization).filter(Organization.id == member.org_id).first()
    if org is None:
        raise HTTPException(status_code=404, detail="Associazione non trovata.")
    rolling = allows_rolling_annual_validity(db, org=org, scope_id=org.numbering_scope_id)
    starts_on, valid_through = _renewal_validity_period(
        current, membership_year=target_year, rolling=rolling, now=now
    )

    term = AnnualMembershipTerm(
        member_id=member.id,
        org_id=member.org_id,
        membership_year=target_year,
        starts_on=starts_on,
        valid_through=valid_through,
        rolling_validity=rolling,
        status=AnnualMembershipTermStatus.DUE.value,
        fee_amount=_decimal_amount(org.membership_fee_amount),
        currency=str(org.membership_fee_currency or "EUR").upper(),
        source="renewal",
    )
    db.add(term)
    db.flush()
    return term, True


def assert_member_renewal_window_open(
    db: Session,
    member: Member,
    *,
    now: datetime | None = None,
) -> AnnualMembershipTerm:
    require_renewals_open(now=now)
    current = _renewal_source(db, member, now=now)
    local_today = as_rome_datetime(now).date()
    if local_today < _renewal_window_opens_on(current):
        raise HTTPException(
            status_code=409,
            detail=(
                "Il rinnovo sarà disponibile dal "
                f"{_renewal_window_opens_on(current).strftime('%d/%m/%Y')}."
            ),
        )
    return current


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


def _latest_payment_for_term(
    db: Session,
    term_id: int,
) -> MembershipPayment | None:
    return (
        db.query(MembershipPayment)
        .filter(MembershipPayment.annual_term_id == term_id)
        .order_by(MembershipPayment.created_at.desc(), MembershipPayment.id.desc())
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
            from app.services.card_reservations import settle_paid_reservation_for_existing_card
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


def _notify_org_admins_of_renewal_request(
    db: Session,
    *,
    member: Member,
    term: AnnualMembershipTerm,
    now: datetime | None = None,
) -> None:
    admins = (
        db.query(AdminUser)
        .filter(
            AdminUser.org_id == member.org_id,
            AdminUser.role == AdminRole.ORG_ADMIN,
            AdminUser.is_active.is_(True),
            AdminUser.deleted_at.is_(None),
        )
        .all()
    )
    local_today = as_rome_datetime(now).date()
    href = f"/org-admin/quote?year={term.membership_year}"
    body = (
        f"{member.first_name or ''} {member.last_name or ''} ha richiesto il rinnovo "
        f"per il {term.membership_year}."
    ).strip()
    day_start = datetime.combine(local_today, time.min)
    for admin in admins:
        duplicate = (
            db.query(OrgAdminNotification.id)
            .filter(
                OrgAdminNotification.admin_user_id == admin.id,
                OrgAdminNotification.type == OrgAdminNotificationType.RENEWAL.value,
                OrgAdminNotification.href == href,
                OrgAdminNotification.body == body,
                OrgAdminNotification.created_at >= day_start,
            )
            .first()
        )
        if duplicate is not None:
            continue
        db.add(
            OrgAdminNotification(
                admin_user_id=admin.id,
                org_id=member.org_id,
                type=OrgAdminNotificationType.RENEWAL.value,
                title="Nuova richiesta di rinnovo",
                body=body,
                href=href,
                is_read=False,
            )
        )


def request_renewal(
    db: Session,
    *,
    member: Member,
    now: datetime | None = None,
) -> RenewalAction:
    require_renewals_open(now=now)
    expected_auth_version = member.auth_version
    lock_card_allocation(db, member.org_id, as_rome_datetime(now).year, require_active=True)
    locked_member = db.query(Member).filter(Member.id == member.id).with_for_update().populate_existing().one_or_none()
    if locked_member is None or member.auth_version != expected_auth_version:
        raise HTTPException(status_code=401, detail="Sessione scaduta. Accedi nuovamente.")
    from app.services.temporary_memberships import assert_no_temporary_purchase
    assert_no_temporary_purchase(db, member)
    assert_member_renewal_window_open(db, member, now=now)
    term, created = ensure_renewal_term(db, member=member, now=now)
    if term.card_no is not None or term.status in _RENEWED_STATUSES:
        return RenewalAction(term=term, created=created, action="already_renewed")

    org = member.organization
    if org is None:
        raise HTTPException(status_code=404, detail="Associazione non trovata.")
    fee = _decimal_amount(term.fee_amount)
    requires_payment_before_card = bool(org.payment_required_before_card and fee > 0)

    if requires_payment_before_card:
        term.status = AnnualMembershipTermStatus.PAYMENT_PENDING.value
        action = "online_payment" if organization_has_sumup_config(org) else "manual_payment"
        result = RenewalAction(
            term=term,
            created=created,
            action=action,
            checkout_required=action == "online_payment",
        )
    elif bool(org.auto_approve_signup):
        allocated = allocate_renewal_card(
            db,
            term=term,
            now=now,
            approved_without_payment=True,
        )
        result = RenewalAction(
            term=term,
            created=created,
            action="renewed" if allocated or term.card_no is not None else "waiting_card",
        )
    else:
        term.status = AnnualMembershipTermStatus.DUE.value
        result = RenewalAction(term=term, created=created, action="org_confirmation")

    _notify_org_admins_of_renewal_request(db, member=member, term=term, now=now)
    _create_member_notification(
        db,
        member=member,
        title="Rinnovo preso in carico",
        body=_renewal_action_message(result.action, term.membership_year),
        dedupe_key=f"renewal-request:{term.id}",
    )
    return result


def _renewal_action_message(action: str, year: int) -> str:
    if action == "renewed":
        return f"La tessera {year} è stata predisposta."
    if action == "waiting_card":
        return "Rinnovo registrato: l'associazione assegnerà la tessera appena disponibile."
    if action == "online_payment":
        return "Completa il pagamento online per confermare il rinnovo."
    if action == "manual_payment":
        return "La richiesta è in attesa della registrazione del pagamento da parte dell'associazione."
    return "La richiesta è in attesa di conferma da parte dell'associazione."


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


def serialize_annual_term(
    db: Session,
    term: AnnualMembershipTerm | None,
) -> dict[str, Any] | None:
    if term is None:
        return None
    payment = _latest_payment_for_term(db, term.id)
    return {
        "id": term.id,
        "membership_year": term.membership_year,
        "starts_on": term.starts_on.isoformat(),
        "valid_through": annual_term_valid_through(term).isoformat(),
        "rolling_validity": term.rolling_validity,
        "status": term.status,
        "fee_amount": float(term.fee_amount or 0),
        "currency": term.currency,
        "card_no": term.card_no,
        "card_number_label": card_number_label(term),
        "card_namespace": card_namespace(term),
        "card_year": term.card_year,
        "issued_at": term.issued_at.isoformat() if term.issued_at else None,
        "payment": serialize_term_payment(payment),
    }


def serialize_term_payment(payment: MembershipPayment | None) -> dict[str, Any] | None:
    if payment is None:
        return None
    return {
        "id": payment.id,
        "status": payment.status,
        "source": payment.source,
        "amount": float(payment.amount),
        "currency": payment.currency,
        "confirmed_at": payment.confirmed_at.isoformat() if payment.confirmed_at else None,
        "hosted_checkout_url": payment.hosted_checkout_url,
    }


def serialize_member_membership(
    db: Session,
    *,
    member: Member,
    now: datetime | None = None,
) -> dict[str, Any]:
    terms = (
        db.query(AnnualMembershipTerm)
        .filter(AnnualMembershipTerm.member_id == member.id)
        .order_by(AnnualMembershipTerm.membership_year.desc())
        .all()
    )
    current = next(
        (
            item
            for item in terms
            if item.card_no == member.card_no and item.card_year == member.card_year and card_namespace(item) == card_namespace(member)
        ),
        terms[0] if terms else None,
    )
    local_today = as_rome_datetime(now).date()
    renewal_year = _renewal_year_for_term(current, local_today) if current else renewal_membership_year(member, now=now)
    future = next(
        (item for item in terms if item.membership_year == renewal_year),
        None,
    )
    renewal_opens_on = _renewal_window_opens_on(current) if current else (
        max(
            RENEWALS_OPEN_ON,
            (member.annual_rolling_valid_through or annual_membership_valid_through(int(member.card_year)))
            - timedelta(days=RENEWAL_WINDOW_DAYS),
        )
        if member.card_no is not None and member.card_year is not None and member.membership_type != MembershipType.TEMPORARY.value else None
    )
    can_renew = bool(
        renewals_available(now=now)
        and can_access_member_account(member)
        and renewal_opens_on
        and local_today >= renewal_opens_on
        and (future is None or future.status not in _RENEWED_STATUSES)
    )
    from app.services.temporary_memberships import current_purchase
    from app.services.member_activity import is_member_active
    if current_purchase(db, member.id) or (member.membership_type == "temporary" and is_member_active(member, now=now)):
        can_renew = False
    return {
        "current": serialize_annual_term(db, current),
        "renewal": serialize_annual_term(db, future),
        "renewal_opens_on": renewal_opens_on.isoformat() if renewal_opens_on else None,
        "can_renew": can_renew,
        "renewal_year": renewal_year,
        "renewal_checkout_available": bool(
            can_renew and future and future.card_no is None
            and future.status == AnnualMembershipTermStatus.PAYMENT_PENDING.value
            and _decimal_amount(future.fee_amount) > 0
            and member.organization and member.organization.payment_required_before_card
            and organization_has_sumup_config(member.organization)
        ),
        "is_account_only": _status_value(member.status) == MemberStatus.EXPIRED.value or bool(current and annual_term_valid_through(current) < local_today),
    }


def create_renewal_checkout(
    db: Session,
    *,
    member: Member,
    term: AnnualMembershipTerm,
    request: Request,
    now: datetime | None = None,
) -> MembershipPayment:
    require_renewals_open(now=now)
    if term.member_id != member.id or term.org_id != member.org_id:
        raise HTTPException(status_code=404, detail="Rinnovo non trovato.")
    expected_auth_version = member.auth_version
    lock_card_allocation(db, org_id=term.org_id, year=int(term.membership_year), require_active=True)
    locked_member = db.query(Member).filter(Member.id == member.id).with_for_update().populate_existing().one_or_none()
    if locked_member is None or member.auth_version != expected_auth_version:
        raise HTTPException(status_code=401, detail="Sessione scaduta. Accedi nuovamente.")
    from app.services.temporary_memberships import assert_no_temporary_purchase
    assert_no_temporary_purchase(db, member)
    db.refresh(term)
    if not can_access_member_account(member) or term.status in {AnnualMembershipTermStatus.CANCELLED.value, AnnualMembershipTermStatus.EXPIRED.value}:
        raise HTTPException(status_code=409, detail="Questo rinnovo non è più disponibile.")
    if annual_term_valid_through(term) < as_rome_datetime(now).date():
        raise HTTPException(status_code=409, detail="L'annualità di rinnovo è già scaduta.")
    from app.services.member_accounting import guard_partial_manual_payment
    guard_partial_manual_payment(db, member=member, year=int(term.membership_year))
    if term.card_no is not None:
        raise HTTPException(status_code=409, detail="Rinnovo già completato.")
    org = member.organization
    if org is None or not organization_has_sumup_config(org):
        raise HTTPException(status_code=409, detail="Pagamento online non disponibile.")

    existing_paid = _paid_payment_for_term(db, term.id)
    if existing_paid is not None:
        raise HTTPException(status_code=409, detail="Quota di rinnovo già pagata.")
    latest = _latest_payment_for_term(db, term.id)
    if latest is not None and reuse_existing_sumup_checkout(db, latest, org, request=request):
        return latest

    backend_base = (settings.BASE_URL or str(request.base_url)).rstrip("/")
    frontend_base = (settings.FRONTEND_URL or backend_base).rstrip("/")
    payment = MembershipPayment(
        org_id=org.id,
        socio_id=member.id,
        annual_term_id=term.id,
        membership_year=term.membership_year,
        payment_kind=MembershipPaymentKind.RENEWAL.value,
        provider=OrganizationPaymentProvider.SUMUP.value,
        payment_reason=f"Rinnovo quota associativa {term.membership_year}",
        amount=_decimal_amount(term.fee_amount),
        currency=term.currency,
        status=MembershipPaymentStatus.PENDING.value,
        source=MembershipPaymentSource.SUMUP.value,
        checkout_reference=create_checkout_reference(org, member),
    )
    db.add(payment)
    db.flush()
    reserve_payment_card(db, payment)
    term.status = AnnualMembershipTermStatus.PAYMENT_PENDING.value
    db.commit()
    try:
        payload = create_sumup_hosted_checkout(
            org=org,
            member=member,
            payment=payment,
            redirect_url=f"{frontend_base}/dashboard?renewal=payment-return",
            return_url=f"{backend_base}/api/webhooks/sumup",
        )
    except Exception as exc:
        persist_sumup_checkout_creation(db, payment, error=exc)
        raise
    persist_sumup_checkout_creation(db, payment, payload=payload)
    if not payment.hosted_checkout_url or not payment.sumup_checkout_id:
        raise HTTPException(status_code=502, detail="Risposta checkout SumUp incompleta.")
    return payment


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


def record_manual_renewal_payment(
    db: Session,
    *,
    member: Member,
    membership_year: int,
    admin_id: int,
    amount: Decimal,
    method: str,
    paid_at: datetime,
    notes: str | None,
    now: datetime | None = None,
) -> tuple[AnnualMembershipTerm, MembershipPayment, bool]:
    require_renewals_open(now=now)
    lock_card_allocation(db, member.org_id, membership_year)
    db.query(Member).filter(Member.id == member.id).with_for_update().populate_existing().one()
    from app.services.member_accounting import guard_partial_manual_payment
    guard_partial_manual_payment(db, member=member, year=membership_year)
    from app.services.temporary_memberships import assert_no_temporary_purchase
    assert_no_temporary_purchase(db, member)
    term, _ = ensure_renewal_term(
        db,
        member=member,
        membership_year=membership_year,
        now=now,
    )
    existing = _paid_payment_for_term(db, term.id)
    if existing is not None:
        if _decimal_amount(existing.amount) != _decimal_amount(amount):
            raise HTTPException(status_code=409, detail="La quota è già registrata con un importo diverso. Verifica Incassi e riconciliazione.")
        return term, existing, False
    from app.services.member_accounting import guard_open_checkout
    guard_open_checkout(db, {"org_id": member.org_id, "member_id": member.id,
                             "kind": "renewal", "membership_year": term.membership_year})
    if _decimal_amount(amount) != _decimal_amount(term.fee_amount):
        raise HTTPException(status_code=409, detail="L'importo deve corrispondere alla quota di rinnovo. Per acconti o rettifiche usa Incassi e riconciliazione.")
    payment = MembershipPayment(
        org_id=member.org_id,
        socio_id=member.id,
        annual_term_id=term.id,
        membership_year=term.membership_year,
        payment_kind=MembershipPaymentKind.RENEWAL.value,
        provider=OrganizationPaymentProvider.SUMUP.value,
        payment_reason=f"Rinnovo quota associativa {term.membership_year}",
        amount=amount.quantize(Decimal("0.01")),
        currency=term.currency,
        status=MembershipPaymentStatus.MANUAL_COMPLETED.value,
        source=MembershipPaymentSource.MANUAL.value,
        confirmed_at=paid_at,
        manual_marked_paid_by_user_id=admin_id,
        notes=(f"Metodo: {method}. {notes or ''}").strip(),
    )
    db.add(payment)
    db.flush()
    issued = complete_renewal_payment(db, payment=payment, now=now)
    return term, payment, issued


def confirm_unpaid_renewal(
    db: Session,
    *,
    member: Member,
    membership_year: int,
    now: datetime | None = None,
) -> tuple[AnnualMembershipTerm, bool]:
    require_renewals_open(now=now)
    lock_card_allocation(db, member.org_id, membership_year)
    db.query(Member).filter(Member.id == member.id).with_for_update().populate_existing().one()
    from app.services.temporary_memberships import assert_no_temporary_purchase
    assert_no_temporary_purchase(db, member)
    term, _ = ensure_renewal_term(
        db,
        member=member,
        membership_year=membership_year,
        now=now,
    )
    org = member.organization or (
        db.query(Organization).filter(Organization.id == member.org_id).first()
    )
    if org is None:
        raise HTTPException(status_code=404, detail="Associazione non trovata.")
    if bool(org.payment_required_before_card) and _decimal_amount(term.fee_amount) > 0:
        raise HTTPException(
            status_code=409,
            detail="Registra prima il pagamento della quota di rinnovo.",
        )
    from app.services.member_accounting import guard_open_checkout
    guard_open_checkout(db, {"org_id": member.org_id, "member_id": member.id,
                             "kind": "renewal", "membership_year": term.membership_year})
    return term, allocate_renewal_card(
        db,
        term=term,
        now=now,
        approved_without_payment=True,
    )


def _reminder_marker(source: AnnualMembershipTerm, today: date) -> str | None:
    days_left = (annual_term_valid_through(source) - today).days
    if days_left == -1:
        return "expired"
    return None


def send_renewal_reminder(
    db: Session,
    *,
    source: AnnualMembershipTerm,
    now: datetime | None = None,
    manual: bool = False,
) -> bool:
    member = source.member
    if member is None or member.deleted_at is not None or not member.email:
        return False
    local_today = as_rome_datetime(now).date()
    target_year = (
        _renewal_year_for_term(source, local_today)
        if source.rolling_validity else source.membership_year + 1
    )
    target = get_annual_term(db, member_id=source.member_id, membership_year=target_year)
    if target is not None and target.status in _RENEWED_STATUSES:
        return False
    if quote_reminder_unavailable_reason(target_year, now=now):
        return False
    valid_through = annual_term_valid_through(source)
    if valid_through >= local_today:
        return False
    marker = "manual" if manual else _reminder_marker(source, local_today)
    if marker is None:
        return False
    dedupe_marker = f"{marker}:{local_today.isoformat()}" if manual else marker
    dedupe_key = f"renewal-reminder:{source.id}:{dedupe_marker}"
    title = "Tessera scaduta: rinnova ora"
    body = (
        f"Accedi alla tua area riservata per rinnovare la tessera "
        f"{target_year}."
    )
    created = _create_member_notification(
        db,
        member=member,
        title=title,
        body=body,
        dedupe_key=dedupe_key,
    )
    if not created:
        return False

    frontend_base = (settings.FRONTEND_URL or settings.BASE_URL or "").rstrip("/")
    dashboard_url = f"{frontend_base}/dashboard" if frontend_base else "/dashboard"
    enqueue_email(
        db,
        email_type="renewal_reminder",
        to_email=member.email,
        subject=title,
        payload=build_email_payload(
            text_body=f"{title}\n\n{body}\n\n{dashboard_url}",
            html_body=build_system_email_html(
                title=title,
                eyebrow="Rinnovo tessera",
                organization_name=getattr(member.organization, "name", "") or "",
                body=body,
                preheader=body,
                cta_url=dashboard_url,
                cta_label="Apri area riservata",
                details=[("Validità tessera attuale", valid_through.strftime("%d/%m/%Y"))],
            ),
            sender=build_sender_payload(mode="association", association=member.organization),
            meta={
                "member_id": member.id,
                "org_id": member.org_id,
                "source_term_id": source.id,
                "reminder_marker": marker,
                "service_message": True,
            },
        ),
        priority=3,
        dedupe_key=dedupe_key,
    )
    return True


def retry_waiting_renewal_cards(
    db: Session,
    *,
    now: datetime | None = None,
) -> int:
    """Assign newly available stock only to renewals already approved or paid.

    Plain ``due`` rows are intentionally excluded: their presence alone is not
    an approval and the background worker must never advance them.
    """

    waiting_terms = (
        db.query(AnnualMembershipTerm)
        .filter(
            AnnualMembershipTerm.card_no.is_(None),
            AnnualMembershipTerm.valid_through >= as_rome_datetime(now).date(),
            AnnualMembershipTerm.status.in_(
                [
                    AnnualMembershipTermStatus.APPROVED_WAITING_CARD.value,
                    AnnualMembershipTermStatus.PAID_WAITING_CARD.value,
                ]
            ),
        )
        .order_by(
            AnnualMembershipTerm.membership_year.asc(),
            AnnualMembershipTerm.id.asc(),
        )
        .all()
    )
    assigned = 0
    for term in waiting_terms:
        is_paid_waiting = (
            term.status == AnnualMembershipTermStatus.PAID_WAITING_CARD.value
        )
        if is_paid_waiting and _paid_payment_for_term(db, term.id) is None:
            logger.warning(
                "renewal_waiting_card_skipped_missing_payment term_id=%s",
                term.id,
            )
            continue
        issued = allocate_renewal_card(
            db,
            term=term,
            now=now,
            approved_without_payment=not is_paid_waiting,
        )
        if not issued:
            continue
        assigned += 1
        if term.member is not None:
            _create_member_notification(
                db,
                member=term.member,
                title="Tessera di rinnovo assegnata",
                body=f"La tessera {term.membership_year} è stata predisposta nella tua area riservata.",
                dedupe_key=f"renewal-card-assigned:{term.id}",
            )
    return assigned


def activate_due_renewal_terms(
    db: Session,
    *,
    now: datetime | None = None,
) -> int:
    local_today = as_rome_datetime(now).date()
    terms = (
        db.query(AnnualMembershipTerm)
        .filter(
            AnnualMembershipTerm.status == AnnualMembershipTermStatus.SCHEDULED.value,
            AnnualMembershipTerm.starts_on <= local_today,
            AnnualMembershipTerm.card_no.isnot(None),
        )
        .all()
    )
    activated = 0
    for term in terms:
        if not promote_renewal_term(db, term=term, now=now):
            continue
        activated += 1
        _create_member_notification(
            db,
            member=term.member,
            title="La nuova tessera è attiva",
            body=f"La tessera {term.membership_year} è ora attiva nella tua area riservata.",
            dedupe_key=f"renewal-activated:{term.id}",
        )
    return activated


def dispatch_due_renewal_reminders(
    db: Session,
    *,
    now: datetime | None = None,
) -> dict[str, int]:
    local_today = as_rome_datetime(now).date()
    sources = (
        db.query(AnnualMembershipTerm)
        .join(Member, Member.id == AnnualMembershipTerm.member_id)
        .filter(
            AnnualMembershipTerm.valid_through >= local_today - timedelta(days=1),
            AnnualMembershipTerm.valid_through < local_today,
            AnnualMembershipTerm.status.in_(
                [
                    AnnualMembershipTermStatus.ACTIVE.value,
                    AnnualMembershipTermStatus.EXPIRED.value,
                ]
            ),
            Member.deleted_at.is_(None),
        )
        .all()
    )
    queued = sum(
        1
        for source in sources
        if send_renewal_reminder(db, source=source, now=now)
    )
    assigned = retry_waiting_renewal_cards(db, now=now)
    activated = activate_due_renewal_terms(db, now=now)
    from app.services.temporary_memberships import retry_paid_temporary_purchases
    temporary_assigned = retry_paid_temporary_purchases(db)
    return {
        "reminders_queued": queued,
        "cards_assigned": assigned,
        "terms_activated": activated,
        "temporary_cards_assigned": temporary_assigned,
    }


def run_renewal_reminder_job_once(*, now: datetime | None = None) -> dict[str, Any]:
    db = SessionLocal()
    try:
        result = dispatch_due_renewal_reminders(db, now=now)
        db.commit()
        return {"ok": True, **result}
    except Exception:
        db.rollback()
        logger.exception("renewal_reminder_job_failed")
        return {
            "ok": False,
            "reminders_queued": 0,
            "cards_assigned": 0,
            "terms_activated": 0,
        }
    finally:
        db.close()


def _quote_row(
    db: Session,
    *,
    member: Member,
    source: AnnualMembershipTerm | None,
    target: AnnualMembershipTerm | None,
    year: int,
    org: Organization,
    payment: MembershipPayment | None = None,
    accounting_fee=None,
    accounting_paid=None,
) -> dict[str, Any]:
    fee = _decimal_amount(accounting_fee if accounting_fee is not None else target.fee_amount if target else org.membership_fee_amount)
    paid_amount = _decimal_amount(accounting_paid if accounting_paid is not None else payment.amount if payment and payment_status_is_paid(payment.status) else 0)
    paid = paid_amount >= fee and paid_amount > 0
    renewal_status = target.status if target else AnnualMembershipTermStatus.DUE.value
    renewed = bool(
        target
        and target.card_no is not None
        and target.status
        in {
            AnnualMembershipTermStatus.SCHEDULED.value,
            AnnualMembershipTermStatus.ACTIVE.value,
        }
    )
    if paid:
        payment_state = "paid"
    elif paid_amount > 0:
        payment_state = "partial"
    elif payment and payment.status == MembershipPaymentStatus.PENDING.value:
        payment_state = "pending"
    elif fee <= 0:
        payment_state = "not_required"
    else:
        payment_state = "unpaid"
    return {
        "member_id": member.id,
        "first_name": member.first_name,
        "last_name": member.last_name,
        "email": member.email,
        "source_term_id": source.id if source else None,
        "renewal_term_id": target.id if target else None,
        "membership_year": year,
        "previous_valid_through": annual_term_valid_through(source).isoformat() if source else (
            annual_membership_valid_through(int(member.card_year)).isoformat()
            if member.card_year is not None and int(member.card_year) < year else None
        ),
        "renewal_status": renewal_status,
        "renewed": renewed,
        "fee_amount": float(fee),
        "can_confirm_without_payment": not (
            bool(org.payment_required_before_card) and fee > 0
        ),
        "currency": target.currency if target else (org.membership_fee_currency or "EUR"),
        "payment_state": payment_state,
        "accounting_balance": {
            "expected_cents": int(fee * 100), "paid_cents": int(paid_amount * 100),
            "outstanding_cents": int(max(fee - paid_amount, Decimal("0.00")) * 100),
            "currency": target.currency if target else (org.membership_fee_currency or "EUR"),
        },
        "payment": serialize_term_payment(payment),
        "new_card_no": target.card_no if target else None,
        "new_card_year": target.card_year if target else None,
    }


def _quote_query(db: Session, *, org: Organization, year: int):
    from sqlalchemy import extract
    from app.models_accounting import AccountingAllocation, AccountingReceipt
    source, target = aliased(AnnualMembershipTerm), aliased(AnnualMembershipTerm)
    prior = aliased(AnnualMembershipTerm)
    latest_prior_year = db.query(func.max(prior.membership_year)).filter(
        prior.member_id == Member.id, prior.org_id == org.id,
        prior.membership_year < year, prior.card_no.isnot(None),
    ).correlate(Member).scalar_subquery()
    ranked = db.query(
        MembershipPayment.id.label("id"), MembershipPayment.annual_term_id.label("term_id"),
        func.row_number().over(partition_by=MembershipPayment.annual_term_id,
                               order_by=(MembershipPayment.created_at.desc(), MembershipPayment.id.desc())).label("rank")
    ).filter(MembershipPayment.org_id == org.id, MembershipPayment.annual_term_id.isnot(None)).subquery()
    query = db.query(Member, source, target, MembershipPayment).select_from(Member).outerjoin(
        source, and_(source.member_id == Member.id, source.org_id == org.id, source.membership_year == latest_prior_year)
    ).outerjoin(target, and_(target.member_id == Member.id, target.org_id == org.id, target.membership_year == year)).outerjoin(
        ranked, and_(ranked.c.term_id == target.id, ranked.c.rank == 1)
    ).outerjoin(MembershipPayment, MembershipPayment.id == ranked.c.id).filter(
        Member.org_id == org.id, Member.deleted_at.is_(None), or_(
            source.id.isnot(None), target.id.isnot(None),
            and_(Member.card_no.isnot(None), Member.card_year < year,
                 or_(Member.membership_type.is_(None), Member.membership_type == MembershipType.ANNUAL.value)),
        )
    )
    # Aggregate ledger money once in SQL, including partial receipts and reversals.
    # A provider/manual row already represented by an allocation must not be counted twice.
    ledger = db.query(
        AccountingAllocation.member_id.label("member_id"),
        func.max(AccountingAllocation.expected_cents).label("expected_cents"),
        func.sum(case((and_(AccountingAllocation.reversed_at.is_(None), AccountingReceipt.voided.is_(False)), AccountingAllocation.amount_cents), else_=0)).label("paid_cents"),
    ).join(AccountingReceipt, AccountingReceipt.id == AccountingAllocation.receipt_id).filter(
        AccountingAllocation.org_id == org.id, AccountingAllocation.membership_year == year,
        AccountingAllocation.kind != "temporary", AccountingReceipt.org_id == org.id,
    ).group_by(AccountingAllocation.member_id).subquery()
    accounted = db.query(AccountingAllocation.id).filter(AccountingAllocation.payment_id == MembershipPayment.id).exists()
    payment_year = func.coalesce(MembershipPayment.membership_year, AnnualMembershipTerm.membership_year,
                                extract("year", func.coalesce(MembershipPayment.confirmed_at, MembershipPayment.created_at)))
    uncovered = db.query(MembershipPayment.socio_id.label("member_id"), func.sum(MembershipPayment.amount).label("paid_amount")).outerjoin(
        AnnualMembershipTerm, AnnualMembershipTerm.id == MembershipPayment.annual_term_id,
    ).filter(MembershipPayment.org_id == org.id, MembershipPayment.payment_kind != "temporary",
             MembershipPayment.status.in_(list(PAID_MEMBERSHIP_STATUSES)), payment_year == year, ~accounted).group_by(MembershipPayment.socio_id).subquery()
    query = query.outerjoin(ledger, ledger.c.member_id == Member.id).outerjoin(uncovered, uncovered.c.member_id == Member.id)
    fee = func.coalesce(cast(ledger.c.expected_cents, Numeric(14, 2)) / 100, target.fee_amount, _decimal_amount(org.membership_fee_amount))
    paid_amount = func.coalesce(cast(ledger.c.paid_cents, Numeric(14, 2)) / 100, 0) + func.coalesce(uncovered.c.paid_amount, 0)
    status = func.coalesce(target.status, AnnualMembershipTermStatus.DUE.value)
    paid = and_(paid_amount >= fee, paid_amount > 0)
    payment_state = case((paid, "paid"), (paid_amount > 0, "partial"), (MembershipPayment.status == MembershipPaymentStatus.PENDING.value, "pending"),
                         (fee <= 0, "not_required"), else_="unpaid")
    renewed = and_(target.card_no.isnot(None), target.status.in_([
        AnnualMembershipTermStatus.SCHEDULED.value, AnnualMembershipTermStatus.ACTIVE.value]))
    return query.add_columns(fee.label("accounting_fee"), paid_amount.label("accounting_paid")), source, target, fee, status, payment_state, renewed, paid_amount


def _filter_quote_query(query, *, search, status_filter, status, payment_state, renewed):
    normalized_search = (search or "").strip().lower()
    if normalized_search:
        name = func.lower(func.coalesce(Member.first_name, "") + " " + func.coalesce(Member.last_name, "")
                          + " " + func.coalesce(Member.email, ""))
        # contains(autoescape) preserves the previous literal substring matching.
        query = query.filter(name.contains(normalized_search, autoescape=True))
    normalized_status = (status_filter or "").strip().lower()
    if normalized_status == "renewed":
        query = query.filter(renewed)
    elif normalized_status == "unpaid":
        query = query.filter(payment_state.in_(["unpaid", "partial"]))
    elif normalized_status == "partial":
        query = query.filter(payment_state == "partial")
    elif normalized_status:
        query = query.filter(status == normalized_status)
    return query


def iter_quote_rows(db: Session, *, org: Organization, year: int, status_filter=None, search=None, member_id: int | None = None):
    query, source, target, fee, status, payment_state, renewed, paid_amount = _quote_query(db, org=org, year=year)
    if member_id is not None:
        query = query.filter(Member.id == member_id)
    query = _filter_quote_query(query, search=search, status_filter=status_filter, status=status,
                               payment_state=payment_state, renewed=renewed)
    for member, previous, current, payment, accounting_fee, accounting_paid in query.order_by(
        func.lower(func.coalesce(Member.last_name, "")), func.lower(func.coalesce(Member.first_name, "")), Member.id
    ).yield_per(500):
        yield _quote_row(db, member=member, source=previous, target=current, payment=payment, year=year, org=org,
                         accounting_fee=accounting_fee, accounting_paid=accounting_paid)


def build_quote_center(
    db: Session,
    *,
    org: Organization,
    year: int,
    status_filter: str | None = None,
    search: str | None = None,
    limit: int = 100,
    offset: int = 0,
    member_id: int | None = None,
) -> dict[str, Any]:
    query, source, target, fee, status, payment_state, renewed, paid_amount = _quote_query(db, org=org, year=year)
    if member_id is not None:
        query = query.filter(Member.id == member_id)
    count_if = lambda expression: func.coalesce(func.sum(case((expression, 1), else_=0)), 0)
    totals = query.with_entities(
        count_if(status == AnnualMembershipTermStatus.DUE.value), count_if(renewed),
        count_if(payment_state == "pending"), count_if(payment_state.in_(["unpaid", "partial"])),
        count_if(status == AnnualMembershipTermStatus.PAID_WAITING_CARD.value),
        count_if(status == AnnualMembershipTermStatus.APPROVED_WAITING_CARD.value),
        func.coalesce(func.sum(fee), 0),
        func.coalesce(func.sum(paid_amount), 0),
        func.coalesce(func.sum(case((fee > paid_amount, fee - paid_amount), else_=0)), 0),
    ).one()
    theoretical, paid_total = Decimal(str(totals[6])), Decimal(str(totals[7]))
    kpis = {
        "due": int(totals[0]), "renewed": int(totals[1]), "payment_pending": int(totals[2]),
        "unpaid": int(totals[3]), "paid_waiting_card": int(totals[4]), "approved_waiting_card": int(totals[5]),
        "theoretical_total": float(theoretical),
        "collected_total": float(paid_total),
        "outstanding_total": float(totals[8]),
        "currency": str(org.membership_fee_currency or "EUR"),
    }

    query = _filter_quote_query(query, search=search, status_filter=status_filter, status=status,
                               payment_state=payment_state, renewed=renewed)
    total = query.count()
    page = query.order_by(func.lower(func.coalesce(Member.last_name, "")),
                          func.lower(func.coalesce(Member.first_name, "")), Member.id).offset(offset).limit(limit).all()
    return {
        "renewals_available": renewals_available(),
        "renewal_opens_on": RENEWALS_OPEN_ON.isoformat(),
        "year": year,
        "kpis": kpis,
        "items": [_quote_row(db, member=member, source=previous, target=current, payment=payment, year=year, org=org,
                              accounting_fee=accounting_fee, accounting_paid=accounting_paid)
                  for member, previous, current, payment, accounting_fee, accounting_paid in page],
        "total": total,
    }


def get_quote_member(
    db: Session,
    *,
    org_id: int,
    member_id: int,
) -> Member:
    member = (
        db.query(Member)
        .filter(
            Member.id == member_id,
            Member.org_id == org_id,
            Member.deleted_at.is_(None),
        )
        .first()
    )
    if member is None:
        raise HTTPException(status_code=404, detail="Socio non trovato.")
    return member


def send_manual_quote_reminders(
    db: Session,
    *,
    org_id: int,
    membership_year: int,
    member_ids: Iterable[int] | None = None,
    now: datetime | None = None,
) -> int:
    require_quote_reminder_available(membership_year, now=now)
    query = db.query(AnnualMembershipTerm).filter(
        AnnualMembershipTerm.org_id == org_id,
        AnnualMembershipTerm.membership_year == membership_year - 1,
    )
    requested_ids = [int(value) for value in (member_ids or [])]
    if requested_ids:
        query = query.filter(AnnualMembershipTerm.member_id.in_(requested_ids))
    return sum(
        1
        for source in query.all()
        if send_renewal_reminder(db, source=source, now=now, manual=True)
    )
