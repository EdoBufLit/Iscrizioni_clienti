"""Durable card reservation state and row locks, independent of provider I/O."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import CardBatch, MembershipPayment
from app.services.annual_memberships import as_rome_datetime
from app.services.card_allocation import CardAllocationResult, allocate_next_card, lock_card_allocation
from app.services.card_availability import occupied_card_numbers
from app.services.card_lot_lifecycle import require_card_lot_year_open

RESERVATION_MINUTES = 15


STOCK_EXHAUSTED_MESSAGE = "Tessere esaurite: pagamento online temporaneamente non disponibile."


PAID_STATUSES = {"completed", "manual_completed"}


def _utc(value: datetime | None = None) -> datetime:
    value = value or datetime.now(timezone.utc)
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def _lock_payment(
    db: Session, payment: MembershipPayment, *, require_active: bool = False
) -> MembershipPayment:
    year = payment.reserved_card_year or payment.membership_year or _utc().year
    lock_card_allocation(db, payment.org_id, int(year), require_active=require_active)
    db.flush()
    if payment.id is None:
        raise ValueError("Payment must be persisted before reserving a card")
    return db.execute(
        select(MembershipPayment).where(MembershipPayment.id == payment.id)
        .with_for_update().execution_options(populate_existing=True)
    ).scalar_one()


def _allocation(payment: MembershipPayment) -> CardAllocationResult:
    if payment.reserved_card_no is None or payment.reserved_batch_id is None or payment.reserved_card_year is None:
        raise HTTPException(status_code=409, detail="Prenotazione tessera incompleta: verifica amministrativa necessaria.")
    return CardAllocationResult(
        card_no=payment.reserved_card_no, batch_id=payment.reserved_batch_id,
        year=payment.reserved_card_year, numbering_scope_id=payment.reserved_numbering_scope_id,
    )


def _require_reserved_year_open(allocation: CardAllocationResult, now: datetime | None) -> None:
    if allocation.year < as_rome_datetime(now).year:
        raise HTTPException(status_code=409, detail="La tessera prenotata appartiene a un'annualità conclusa: verifica amministrativa necessaria.")


def reserve_payment_card(db: Session, payment: MembershipPayment, *, now: datetime | None = None) -> CardAllocationResult:
    """Reserve under the allocation lock; caller commits BEFORE contacting SumUp."""
    payment = _lock_payment(db, payment, require_active=True)
    if payment.reservation_state == "held":
        allocation = _allocation(payment)
        _require_reserved_year_open(allocation, now)
        batch = db.get(CardBatch, allocation.batch_id)
        if batch is not None:
            require_card_lot_year_open(batch, now=now)
        return allocation
    if payment.reservation_state in {"consumed", "released"}:
        raise HTTPException(status_code=409, detail="Questo tentativo di pagamento è già concluso.")
    try:
        allocation = allocate_next_card(
            db, payment.org_id, int(payment.membership_year or as_rome_datetime(now).year),
            allow_year_override=payment.payment_kind != "renewal",
        )
    except HTTPException as exc:
        if exc.status_code == 409:
            raise HTTPException(status_code=409, detail=STOCK_EXHAUSTED_MESSAGE) from exc
        raise
    payment.reserved_card_no = allocation.card_no
    payment.reserved_batch_id = allocation.batch_id
    payment.reserved_card_year = allocation.year
    payment.reserved_numbering_scope_id = allocation.numbering_scope_id
    payment.reservation_expires_at = _utc(now) + timedelta(minutes=RESERVATION_MINUTES)
    payment.reservation_state = "held"
    db.flush()
    return allocation


def find_member_paid_reservation(db: Session, member_id: int, year: int | None = None) -> MembershipPayment | None:
    query = select(MembershipPayment).where(
        MembershipPayment.socio_id == member_id,
        MembershipPayment.payment_kind == "initial",
        MembershipPayment.status.in_(PAID_STATUSES),
        MembershipPayment.reservation_state == "held",
    )
    if year is not None:
        query = query.where(MembershipPayment.reserved_card_year == year)
    return db.execute(query.order_by(MembershipPayment.id.desc())).scalars().first()


def reserved_payment_allocation(db: Session, payment: MembershipPayment, *, now: datetime | None = None) -> CardAllocationResult | None:
    """Consume the exact paid hold within the member/term assignment transaction."""
    payment = _lock_payment(db, payment, require_active=True)
    if payment.reservation_state != "held":
        return None
    if payment.status not in PAID_STATUSES:
        raise HTTPException(status_code=409, detail="Pagamento non ancora confermato.")
    allocation = _allocation(payment)
    _require_reserved_year_open(allocation, now)
    batch = db.get(CardBatch, allocation.batch_id)
    if batch is not None:
        require_card_lot_year_open(batch, now=now)
    if (
        batch is None or batch.org_id != payment.org_id or batch.released_at is not None
        or not batch.is_enabled or allocation.year not in {batch.year, batch.year + 1}
        or not batch.start_no <= allocation.card_no <= batch.end_no
        or batch.numbering_scope_id != allocation.numbering_scope_id
    ):
        raise HTTPException(status_code=409, detail="Il lotto della tessera prenotata richiede una verifica amministrativa.")
    occupied = occupied_card_numbers(
        db, org_id=payment.org_id, scope_id=allocation.numbering_scope_id,
        start_no=allocation.card_no, end_no=allocation.card_no, year=allocation.year,
        exclude_payment_id=payment.id,
    )
    if allocation.card_no in occupied:
        raise HTTPException(status_code=409, detail="La tessera prenotata risulta già impegnata.")
    payment.reservation_state = "consumed"
    db.flush()
    return allocation


def _definitively_unpaid_expired(payload: dict[str, Any]) -> bool:
    if str(payload.get("status", "")).upper() != "EXPIRED":
        return False
    transactions = payload.get("transactions")
    if not isinstance(transactions, list):
        return False
    # FAILED describes one failed attempt and can still be retried on the same
    # checkout. EXPIRED + only failed/cancelled attempts is the required proof.
    return all(
        isinstance(tx, dict) and str(tx.get("status", "")).upper() in {"FAILED", "CANCELLED"}
        for tx in transactions
    )


def settle_paid_reservation_for_existing_card(db: Session, payment: MembershipPayment, owner) -> bool:
    """Settle a duplicate payment hold when this membership already owns a card.

    A manual issuance may precede a late online confirmation. Keep the issued
    card and release only the unused hold belonging to that paid membership.
    This is fulfillment reconciliation, never expiration of a paid checkout.
    """
    from app.models import AnnualMembershipTerm, Member, TemporaryMembershipPurchase

    payment = _lock_payment(db, payment)
    if payment.status not in PAID_STATUSES or payment.reservation_state != "held":
        return False
    if isinstance(owner, Member):
        identity_matches = payment.payment_kind == "initial" and payment.socio_id == owner.id
    elif isinstance(owner, AnnualMembershipTerm):
        identity_matches = payment.payment_kind == "renewal" and payment.annual_term_id == owner.id
    elif isinstance(owner, TemporaryMembershipPurchase):
        identity_matches = payment.payment_kind == "temporary" and payment.temporary_purchase_id == owner.id
    else:
        return False
    if (
        not identity_matches or owner.org_id != payment.org_id or owner.card_no is None
        or owner.card_year != payment.reserved_card_year or owner.batch_id is None
    ):
        return False
    batch = db.get(CardBatch, owner.batch_id)
    if (batch is None or batch.org_id != owner.org_id or owner.card_year not in {batch.year, batch.year + 1}
            or not batch.start_no <= owner.card_no <= batch.end_no):
        return False
    payment.reservation_state = "consumed" if owner.card_no == payment.reserved_card_no else "released"
    db.flush()
    return True


def release_payment_reservation(db: Session, payment: MembershipPayment, *, verified_payload: dict[str, Any]) -> bool:
    payment = _lock_payment(db, payment)
    if payment.reservation_state != "held" or payment.status in PAID_STATUSES:
        return False
    if not _definitively_unpaid_expired(verified_payload):
        return False
    if payment.sumup_checkout_id and str(verified_payload.get("id") or payment.sumup_checkout_id) != str(payment.sumup_checkout_id):
        return False
    payment.reservation_state = "released"
    payment.status = "expired"
    payment.raw_last_status_response = verified_payload
    db.flush()
    return True
