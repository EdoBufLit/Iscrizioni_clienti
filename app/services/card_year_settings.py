"""Explicit, tenant-local exceptions for the year of unissued cards."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app import audit
from app.models import CardBatch, MembershipPayment, Organization, RechargeRequest
from app.services.annual_memberships import annual_membership_valid_through, as_rome_datetime
from app.services.card_allocation import lock_card_allocation
from app.services.card_availability import card_batch_availability
from app.services.card_lot_lifecycle import effective_issuance_year, is_closed_by_year
from app.services.numbering_scopes import NUMBERING_MODE_DEDICATED, get_numbering_mode


def _utc_naive(value: datetime) -> datetime:
    return value.replace(tzinfo=None) if value.tzinfo is None else value.astimezone(timezone.utc).replace(tzinfo=None)


def new_batch_issuance_year(
    org: Organization, source_year: int, *, requested_at: datetime | None = None,
    now: datetime | None = None,
) -> int | None:
    """Never backfill old requests or keep advancing cards after New Year."""
    current_year = as_rome_datetime(now).year
    enabled_at = org.next_year_card_requests_enabled_at
    if org.next_year_card_requests_source_year != current_year or source_year != current_year or enabled_at is None:
        return None
    if requested_at is not None and _utc_naive(requested_at) < _utc_naive(enabled_at):
        return None
    return current_year + 1


def serialize_card_year_settings(db: Session, org: Organization, *, now: datetime | None = None) -> dict:
    current_year = as_rome_datetime(now).year
    batches = db.query(CardBatch).filter(
        CardBatch.org_id == org.id, CardBatch.released_at.is_(None),
        or_(CardBatch.year >= current_year, CardBatch.issuance_year >= current_year),
    ).order_by(CardBatch.created_at.desc(), CardBatch.id.desc()).all()
    usage = card_batch_availability(db, batches)
    requests = dict(db.query(RechargeRequest.card_batch_id, RechargeRequest.id).filter(
        RechargeRequest.card_batch_id.in_([batch.id for batch in batches]),
    ).all()) if batches else {}
    items = []
    for batch in batches:
        snapshot = usage[batch.id]
        enabled = batch.issuance_year == batch.year + 1
        items.append({
            "id": batch.id, "year": batch.year, "issuance_year": batch.issuance_year,
            "effective_issuance_year": effective_issuance_year(batch),
            "next_year_enabled": enabled,
            "start_no": batch.start_no, "end_no": batch.end_no,
            "start_label": f"{batch.start_no:,}".replace(",", "."),
            "end_label": f"{batch.end_no:,}".replace(",", "."),
            "total": snapshot.total, "assigned": snapshot.assigned,
            "reserved": snapshot.reserved, "remaining": snapshot.remaining,
            "created_at": batch.created_at.isoformat() if batch.created_at else None,
            "recharge_request_id": requests.get(batch.id),
            "editable": batch.year == current_year and not is_closed_by_year(batch, now) and (
                enabled or (bool(batch.is_enabled) and snapshot.remaining > 0)
            ),
        })
    return {
        "organization_id": org.id, "current_year": current_year, "next_year": current_year + 1,
        "next_year_expires_on": annual_membership_valid_through(current_year + 1).isoformat(),
        "future_requests_next_year": org.next_year_card_requests_source_year == current_year,
        "future_requests_source_year": org.next_year_card_requests_source_year,
        "future_requests_enabled_at": org.next_year_card_requests_enabled_at.isoformat() if org.next_year_card_requests_enabled_at else None,
        "annual_card_rolling_validity": bool(org.annual_card_rolling_validity),
        "rolling_validity_eligible": get_numbering_mode(org) == NUMBERING_MODE_DEDICATED,
        "batches": items,
    }


def update_card_year_settings(
    db: Session, *, org_id: int, changes: dict, actor_admin_id: int,
    ip: str | None = None, now: datetime | None = None,
) -> dict:
    current_year = as_rome_datetime(now).year
    org = lock_card_allocation(db, org_id, current_year)
    if org.deleted_at is not None:
        raise HTTPException(status_code=409, detail="L'associazione è archiviata")
    if ("batch_id" in changes) != ("batch_next_year" in changes):
        raise HTTPException(status_code=422, detail="Seleziona un lotto e la relativa opzione annualità.")
    before = {}
    after = {}
    if "annual_card_rolling_validity" in changes:
        enabled = changes["annual_card_rolling_validity"]
        if enabled and get_numbering_mode(org) != NUMBERING_MODE_DEDICATED:
            raise HTTPException(
                status_code=409, detail="La validità di 12 mesi è disponibile per la numerazione dedicata."
            )
        if enabled != org.annual_card_rolling_validity:
            before["annual_card_rolling_validity"] = org.annual_card_rolling_validity
            org.annual_card_rolling_validity = enabled
            after["annual_card_rolling_validity"] = enabled
    if "batch_id" in changes:
        batch = db.query(CardBatch).filter(
            CardBatch.id == changes["batch_id"], CardBatch.org_id == org_id,
            CardBatch.released_at.is_(None),
        ).populate_existing().first()
        if batch is None:
            raise HTTPException(status_code=404, detail="Lotto tessere non trovato")
        if batch.year != current_year:
            raise HTTPException(status_code=409, detail="L'opzione è disponibile soltanto sui lotti dell'anno corrente.")
        enabled = bool(changes["batch_next_year"])
        target = current_year + 1 if enabled else None
        if target != batch.issuance_year:
            if not enabled and db.query(MembershipPayment.id).filter(
                MembershipPayment.org_id == org_id,
                MembershipPayment.reserved_batch_id == batch.id,
                MembershipPayment.reservation_state == "held",
                MembershipPayment.reserved_card_year == batch.year + 1,
            ).first() is not None:
                raise HTTPException(status_code=409, detail="Il lotto ha pagamenti con tessera già prenotata per l'anno prossimo. Completa o riconcilia questi pagamenti prima di disattivare l'opzione.")
            usage = card_batch_availability(db, [batch])[batch.id]
            if enabled and (not batch.is_enabled or usage.remaining <= 0):
                raise HTTPException(status_code=409, detail="Il lotto non ha tessere libere disponibili.")
            before["batch"] = {"id": batch.id, "issuance_year": batch.issuance_year}
            batch.issuance_year = target
            after["batch"] = {"id": batch.id, "issuance_year": target, "remaining": usage.remaining,
                              "assigned_preserved": usage.assigned, "reserved_preserved": usage.reserved}
    if "future_requests_next_year" in changes:
        source = current_year if changes["future_requests_next_year"] else None
        if source != org.next_year_card_requests_source_year:
            before["future_requests_source_year"] = org.next_year_card_requests_source_year
            org.next_year_card_requests_source_year = source
            org.next_year_card_requests_enabled_at = _utc_naive(now or datetime.now(timezone.utc)) if source else None
            after["future_requests_source_year"] = source
    if org.annual_card_rolling_validity and get_numbering_mode(org) == NUMBERING_MODE_DEDICATED:
        advances_future_requests = org.next_year_card_requests_source_year == current_year
        db.flush()
        advanced_lot = db.query(CardBatch.id).filter(
            CardBatch.org_id == org_id,
            CardBatch.year == current_year,
            CardBatch.issuance_year == current_year + 1,
            CardBatch.is_enabled.is_(True),
            CardBatch.released_at.is_(None),
        ).first()
        if advances_future_requests or advanced_lot is not None:
            raise HTTPException(
                status_code=409,
                detail="Disattiva l’anticipo all’anno successivo per usare la validità di 12 mesi.",
            )
    if after:
        audit.log_operation(
            db, action="org.cards.year_settings_updated", entity_type="organization", entity_id=org.id,
            actor_admin_id=actor_admin_id, actor_role="super_admin", org_id=org.id,
            metadata={"before": before, "after": after}, ip=ip,
        )
    db.flush()
    return serialize_card_year_settings(db, org, now=now)
