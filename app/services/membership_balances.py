"""Read models and payment guards shared by checkout and receipt reconciliation."""
from __future__ import annotations

from collections import defaultdict
from decimal import Decimal, InvalidOperation

from fastapi import HTTPException
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.models import (
    AnnualMembershipTerm,
    Member,
    MembershipPayment,
    Organization,
    TemporaryMembershipPurchase,
)
from app.models_accounting import AccountingAllocation, AccountingReceipt
from app.services.annual_memberships import as_rome_datetime

PAID = ("completed", "manual_completed")


MAX_CENTS = 1_000_000_000


def _name(member):
    return " ".join(part for part in (member.first_name, member.last_name) if part).strip() or f"Socio #{member.id}"


def _amount(value) -> int:
    try:
        amount = Decimal(str(value or 0))
        if not amount.is_finite() or abs(amount) > Decimal(MAX_CENTS) / 100 or amount != amount.quantize(Decimal("0.01")):
            raise InvalidOperation()
    except (InvalidOperation, ValueError, TypeError):
        raise HTTPException(422, "Importo non valido: usare al massimo due decimali.")
    return int(amount * 100)


def _payment_year(payment, member=None):
    return int(payment.membership_year or (payment.annual_term.membership_year if payment.annual_term else 0)
               or (payment.confirmed_at or payment.created_at).year or (member.card_year if member else as_rome_datetime().date().year))


def _payment_key(payment, member=None):
    if payment.payment_kind == "temporary" and payment.temporary_purchase_id:
        return f"temporary:{payment.temporary_purchase_id}"
    kind = "renewal" if payment.payment_kind == "renewal" else "initial"
    return f"{kind}:{payment.socio_id}:{_payment_year(payment, member)}"


def _context(db, members, year):
    """Bounded batch read shared by the ledger, Quote and bulk previews."""
    if not members:
        return {}, {}, {}, {}, {}
    ids = [m.id for m in members]
    terms = db.query(AnnualMembershipTerm).filter(AnnualMembershipTerm.member_id.in_(ids)).all()
    payments = db.query(MembershipPayment).options(joinedload(MembershipPayment.annual_term)).filter(
        MembershipPayment.socio_id.in_(ids), MembershipPayment.payment_kind != "temporary",
        or_(MembershipPayment.membership_year == year, MembershipPayment.membership_year.is_(None)),
    ).all()
    allocations = db.query(AccountingAllocation).options(joinedload(AccountingAllocation.receipt)).join(AccountingReceipt).filter(
        AccountingAllocation.member_id.in_(ids), AccountingAllocation.membership_year == year,
        AccountingAllocation.kind != "temporary",
    ).all()
    orgs = {o.id: o for o in db.query(Organization).filter(Organization.id.in_({m.org_id for m in members})).all()}
    term_map, payment_map, allocation_map = defaultdict(list), defaultdict(list), defaultdict(list)
    for item in terms:
        term_map[item.member_id].append(item)
    for item in payments:
        payment_map[item.socio_id].append(item)
    for item in allocations:
        allocation_map[item.member_id].append(item)
    return term_map, payment_map, allocation_map, orgs, {m.id: m for m in members}


def _annual_target(member, year, ctx):
    terms, payments, allocations, orgs, _ = ctx
    org = orgs.get(member.org_id)
    if org is None:
        return None
    history = terms.get(member.id, [])
    term = next((t for t in history if t.membership_year == year and t.org_id == member.org_id), None)
    if member.membership_type == "temporary" and term is None:
        return None
    first_year = min([t.membership_year for t in history] or [int(member.card_year or (member.joined_at.year if member.joined_at else year))])
    if year < first_year or year > max(first_year, as_rome_datetime().date().year) + 1:
        return None
    year_payments = [p for p in payments.get(member.id, []) if p.org_id == member.org_id and _payment_year(p, member) == year]
    kind = "renewal" if year > first_year or any(p.payment_kind == "renewal" for p in year_payments) else "initial"
    target_key = f"{kind}:{member.id}:{year}"
    matching = [a for a in allocations.get(member.id, []) if a.org_id == member.org_id and a.target_key == target_key]
    fee = term.fee_amount if term is not None and term.fee_amount is not None else member.membership_fee_snapshot if kind == "initial" and member.membership_fee_snapshot is not None else org.membership_fee_amount
    expected = max([a.expected_cents for a in matching] or [_amount(fee)])
    covered_ids = {a.payment_id for a in matching if a.payment_id is not None}
    paid = sum(a.amount_cents for a in matching if a.reversed_at is None and not a.receipt.voided)
    paid += sum(_amount(p.amount) for p in year_payments if p.status in PAID and p.id not in covered_ids and _payment_key(p, member) == target_key)
    return dict(target_key=target_key, kind=kind, target_id=term.id if term else None,
                member_id=member.id, member_name=_name(member), email=member.email,
                membership_year=year, label=f"{'Prima quota' if kind == 'initial' else 'Quota annuale'} {year}",
                currency=(term.currency if term else org.membership_fee_currency) or "EUR",
                expected_cents=expected, paid_cents=paid, outstanding_cents=max(0, expected - paid),
                already_paid=paid >= expected and expected > 0, exact_match=False, reasons=[])


def member_year_balances(db: Session, *, members: list[Member], year: int) -> dict[int, dict]:
    result = {}
    for start in range(0, len(members), 500):
        batch = members[start:start + 500]
        ctx = _context(db, batch, year)
        for member in batch:
            target = _annual_target(member, year, ctx)
            result[member.id] = {k: target[k] if target else ("EUR" if k == "currency" else 0)
                                 for k in ("expected_cents", "paid_cents", "outstanding_cents", "currency")}
    return result


def member_year_balance(db: Session, *, member: Member, year: int) -> dict:
    return member_year_balances(db, members=[member], year=year)[member.id]


def guard_partial_manual_payment(db: Session, *, member: Member, year: int | None = None,
                                 purchase: TemporaryMembershipPurchase | None = None):
    target = _temporary_target(db, purchase) if purchase else _annual_target(member, year or as_rome_datetime().year, _context(db, [member], year or as_rome_datetime().year))
    if target and 0 < target["paid_cents"] < target["expected_cents"]:
        raise HTTPException(409, "Quota parzialmente riconciliata: completa il saldo dal registro incassi.")


def _temporary_target(db, purchase):
    allocation_map, payment_map = _temporary_context(db, [purchase])
    return _temporary_target_from_context(purchase, allocation_map, payment_map)


def _temporary_context(db, purchases):
    """Batch allocations and provider/manual payments for temporary purchases."""
    if not purchases:
        return {}, {}
    org_ids = {purchase.org_id for purchase in purchases}
    member_ids = {purchase.member_id for purchase in purchases}
    purchase_ids = [purchase.id for purchase in purchases]
    target_keys = [f"temporary:{purchase_id}" for purchase_id in purchase_ids]
    allocations = (
        db.query(AccountingAllocation)
        .options(joinedload(AccountingAllocation.receipt))
        .filter(
            AccountingAllocation.org_id.in_(org_ids),
            AccountingAllocation.member_id.in_(member_ids),
            AccountingAllocation.target_key.in_(target_keys),
        )
        .all()
    )
    payments = (
        db.query(MembershipPayment)
        .filter(
            MembershipPayment.org_id.in_(org_ids),
            MembershipPayment.temporary_purchase_id.in_(purchase_ids),
            MembershipPayment.status.in_(PAID),
        )
        .all()
    )
    allocation_map = defaultdict(list)
    payment_map = defaultdict(list)
    for item in allocations:
        allocation_map[(item.org_id, item.member_id, item.target_key)].append(item)
    for item in payments:
        payment_map[(item.org_id, item.temporary_purchase_id)].append(item)
    return allocation_map, payment_map


def _temporary_target_from_context(purchase, allocation_map, payment_map):
    member = purchase.member
    key = f"temporary:{purchase.id}"
    allocations = allocation_map.get((purchase.org_id, member.id, key), [])
    covered = {a.payment_id for a in allocations if a.payment_id is not None}
    paid = sum(a.amount_cents for a in allocations if a.reversed_at is None and not a.receipt.voided)
    paid += sum(
        _amount(p.amount)
        for p in payment_map.get((purchase.org_id, purchase.id), [])
        if p.id not in covered
    )
    expected = max([a.expected_cents for a in allocations] or [_amount(purchase.amount)])
    return dict(target_key=key, kind="temporary", target_id=purchase.id,
                member_id=member.id, member_name=_name(member), email=member.email,
                membership_year=None, label=f"Tessera temporanea #{purchase.id}", currency=purchase.currency,
                expected_cents=expected, paid_cents=paid, outstanding_cents=max(0, expected - paid),
                already_paid=paid >= expected and expected > 0, exact_match=False, reasons=[],
                card_no=purchase.card_no, card_year=purchase.card_year)


def guard_open_checkout(db, target):
    query = db.query(MembershipPayment).filter(MembershipPayment.org_id == target["org_id"], MembershipPayment.socio_id == target["member_id"], MembershipPayment.source != "manual", or_(MembershipPayment.status == "pending", MembershipPayment.reservation_state == "held"))
    if target["kind"] == "temporary":
        query = query.filter(MembershipPayment.temporary_purchase_id == target["target_id"])
    else:
        query = query.filter(MembershipPayment.payment_kind == target["kind"], MembershipPayment.membership_year == target["membership_year"])
    if query.filter(or_(MembershipPayment.sumup_checkout_id.isnot(None), MembershipPayment.checkout_reference.isnot(None))).first():
        raise HTTPException(409, "È presente un checkout online ancora aperto. Verificarne prima la chiusura per evitare un doppio incasso.")
