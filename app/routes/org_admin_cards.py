import secrets
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app import audit
from app.db import get_db
from app.middleware import get_client_ip
from app.models import AdminRole, CardBatch, Organization, RechargeRequest
from app.routes.org_admin_shared import _get_current_org_admin
from app.services.annual_memberships import as_rome_datetime
from app.services.card_availability import (
    CardBatchAvailability,
    card_batch_availability,
    card_lot_status,
)
from app.services.card_inventory import compute_org_card_stock
from app.services.card_lot_lifecycle import effective_issuance_year, is_closed_by_year
from app.services.card_lot_registry import format_card_number
from app.services.card_replenishments import (
    create_portal_replenishment_request,
    load_replenishment_request,
    replenishment_capability,
    replenishment_summary,
    serialize_replenishment_request,
)
from app.time_utils import utcnow_naive

router = APIRouter()


class CreateCardReplenishmentBody(BaseModel):
    requested_cards: int = Field(ge=1, le=5000)
    requested_year: int | None = None
    notes: str | None = Field(default=None, max_length=1000)


def _compute_org_card_stock(
    db: Session, org_id: int, now: datetime | None = None
) -> dict[str, int]:
    return compute_org_card_stock(db, org_id, now=now)


def _batch_enabled_flag(value: object) -> bool:
    if value is None:
        return True
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value != 0
    return bool(value)


def _serialize_org_admin_card_lot(batch: CardBatch, availability: CardBatchAvailability) -> dict[str, object]:
    return {
        "id": batch.id,
        "created_at": batch.created_at.isoformat() if batch.created_at else None,
        "year": batch.year,
        "issuance_year": batch.issuance_year,
        "effective_issuance_year": effective_issuance_year(batch),
        "range_start": batch.start_no,
        "range_end": batch.end_no,
        "range_start_label": format_card_number(batch.start_no),
        "range_end_label": format_card_number(batch.end_no),
        "quantity": int(batch.end_no - batch.start_no + 1),
        "status_label": card_lot_status(batch, availability),
        "closed_by_year": is_closed_by_year(batch),
        "remaining": availability.remaining,
    }


def _serialize_org_admin_card_lot_option(batch: CardBatch) -> dict[str, object]:
    return {
        "id": batch.id,
        "year": batch.year,
        "issuance_year": batch.issuance_year,
        "effective_issuance_year": effective_issuance_year(batch),
        "range_start": batch.start_no,
        "range_end": batch.end_no,
        "range_start_label": format_card_number(batch.start_no),
        "range_end_label": format_card_number(batch.end_no),
    }


@router.get("/cards")
def card_stock(request: Request, db: Session = Depends(get_db)):
    """Return card stock summary scoped to the org admin's organization."""
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    return _compute_org_card_stock(db, admin.org_id, now=utcnow_naive())


@router.get("/cards/movements")
def card_movements(
    request: Request,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    year: int | None = Query(default=None, ge=2000, le=9998),
    all_years: bool = False,
    status: str | None = Query(default=None, max_length=32),
    batch_id: int | None = Query(default=None, gt=0),
    db: Session = Depends(get_db),
):
    """Return assigned lots, filtered before pagination and scoped to the admin."""
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    if year is not None and all_years:
        raise HTTPException(status_code=422, detail="Scegli un anno oppure tutti gli anni.")
    status_labels = {
        "attivo": "Attivo", "active": "Attivo",
        "disattivo": "Disattivo", "inactive": "Disattivo",
        "esaurito": "Esaurito", "exhausted": "Esaurito",
        "closed": "Chiuso per annualità", "chiuso": "Chiuso per annualità",
        "chiuso per annualità": "Chiuso per annualità",
    }
    normalized_status = (status or "").strip().lower()
    if normalized_status and normalized_status not in status_labels:
        raise HTTPException(status_code=422, detail="Stato del lotto non valido.")
    selected_status = status_labels.get(normalized_status)
    current_year = as_rome_datetime().year
    selected_year = None if all_years else (year if year is not None else current_year)
    query = db.query(CardBatch).filter(
        CardBatch.org_id == admin.org_id,
        CardBatch.released_at.is_(None),
    )
    available_years = sorted({current_year, *(
        value for row in query.with_entities(CardBatch.year, CardBatch.issuance_year).distinct()
        for value in row if value is not None
    )}, reverse=True)
    if selected_year is not None:
        query = query.filter(or_(CardBatch.year == selected_year, CardBatch.issuance_year == selected_year))
    lot_options = query.order_by(CardBatch.year.desc(), CardBatch.start_no, CardBatch.id).all()
    if batch_id is not None:
        query = query.filter(CardBatch.id == batch_id)
    if selected_status == "Disattivo":
        query = query.filter(CardBatch.is_enabled.is_(False), func.coalesce(CardBatch.issuance_year, CardBatch.year) >= current_year)
    elif selected_status == "Chiuso per annualità":
        query = query.filter(func.coalesce(CardBatch.issuance_year, CardBatch.year) < current_year)
    elif selected_status:
        query = query.filter(or_(CardBatch.is_enabled.is_(True), CardBatch.is_enabled.is_(None)))
    query = query.order_by(CardBatch.created_at.desc(), CardBatch.id.desc())
    if selected_status in {"Attivo", "Esaurito"}:
        # The shared availability service accounts for live reservations and
        # historical assignments. Filter its snapshot before slicing the page.
        candidates = query.all()
        availability = card_batch_availability(db, candidates)
        matching = [batch for batch in candidates if card_lot_status(batch, availability[batch.id]) == selected_status]
        total = len(matching)
        batches = matching[offset:offset + limit]
    else:
        total = query.count()
        batches = query.offset(offset).limit(limit).all()
        availability = card_batch_availability(db, batches)
    return {
        "items": [_serialize_org_admin_card_lot(batch, availability[batch.id]) for batch in batches],
        "total": total,
        "current_year": current_year,
        "selected_year": selected_year,
        "available_years": available_years,
        "lot_options": [_serialize_org_admin_card_lot_option(batch) for batch in lot_options],
    }


@router.get("/cards/replenishments")
def list_card_replenishments(
    request: Request,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    year: int | None = Query(default=None, ge=2000, le=9998),
    all_years: bool = False,
    billing_status: Literal["paid", "unpaid", "not_applicable"] | None = None,
    card_batch_id: int | None = Query(default=None, gt=0),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin or admin.org_id is None:
        raise HTTPException(status_code=401, detail="Not authenticated")

    org = (
        db.query(Organization)
        .options(joinedload(Organization.numbering_scope))
        .filter(Organization.id == admin.org_id)
        .first()
    )
    if org is None:
        raise HTTPException(status_code=404, detail="Organization not found")

    if year is not None and all_years:
        raise HTTPException(status_code=422, detail="Scegli un anno oppure tutti gli anni.")

    query = (
        db.query(RechargeRequest)
        .options(joinedload(RechargeRequest.card_batch))
        .filter(
            RechargeRequest.association_id == admin.org_id,
            RechargeRequest.source.in_(["org_admin_portal", "whatsapp"]),
        )
    )
    current_year = as_rome_datetime().year
    available_years = sorted({current_year, *(row[0] for row in query.with_entities(RechargeRequest.requested_year).distinct())}, reverse=True)
    # Historical replenishment lists have always included all years by default.
    selected_year = year
    if selected_year is not None:
        query = query.filter(RechargeRequest.requested_year == selected_year)
    lot_options = db.query(CardBatch).filter(
        CardBatch.org_id == admin.org_id,
        CardBatch.id.in_(query.with_entities(RechargeRequest.card_batch_id)),
    ).order_by(CardBatch.year.desc(), CardBatch.start_no, CardBatch.id).all()
    if billing_status is not None:
        query = query.filter(RechargeRequest.billing_status == billing_status)
    if card_batch_id is not None:
        query = query.filter(RechargeRequest.card_batch_id == card_batch_id)
    total = int(query.count())
    items = (
        query.order_by(RechargeRequest.created_at.desc(), RechargeRequest.id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return {
        "items": [serialize_replenishment_request(item) for item in items],
        "total": total,
        "summary": replenishment_summary(db, query=query),
        "capability": replenishment_capability(db, org),
        "current_year": current_year,
        "selected_year": selected_year,
        "available_years": available_years,
        "lot_options": [_serialize_org_admin_card_lot_option(batch) for batch in lot_options],
    }


@router.post("/cards/replenishments", status_code=201)
def create_card_replenishment(
    body: CreateCardReplenishmentBody,
    request: Request,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin or admin.org_id is None:
        raise HTTPException(status_code=401, detail="Not authenticated")

    org = (
        db.query(Organization)
        .options(joinedload(Organization.numbering_scope))
        .filter(
            Organization.id == admin.org_id,
            Organization.deleted_at.is_(None),
            Organization.is_active.is_(True),
        )
        .first()
    )
    if org is None:
        raise HTTPException(status_code=404, detail="Organization not found")

    effective_idempotency_key = idempotency_key or secrets.token_urlsafe(18)
    try:
        replenishment, created = create_portal_replenishment_request(
            db,
            org=org,
            requested_by=admin,
            requested_cards=body.requested_cards,
            requested_year=body.requested_year,
            notes=body.notes,
            idempotency_key=effective_idempotency_key,
        )
    except IntegrityError as exc:
        db.rollback()
        replenishment = (
            db.query(RechargeRequest)
            .options(joinedload(RechargeRequest.card_batch))
            .filter(
                RechargeRequest.association_id == admin.org_id,
                RechargeRequest.idempotency_key == effective_idempotency_key,
            )
            .first()
        )
        if replenishment is None:
            raise HTTPException(
                status_code=409,
                detail="La richiesta e in elaborazione; aggiorna l'elenco tra pochi secondi",
            ) from exc
        created = False
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except RuntimeError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    if created:
        audit.log_operation(
            db,
            action="org.cards.replenishment_requested",
            entity_type="recharge_request",
            entity_id=replenishment.id,
            actor_admin_id=admin.id,
            org_id=admin.org_id,
            actor_role=AdminRole.ORG_ADMIN.value,
            category="cards",
            request_id=effective_idempotency_key,
            metadata={
                "org_id": admin.org_id,
                "requested_cards": replenishment.requested_cards,
                "requested_year": replenishment.requested_year,
                "amount_due_cents": replenishment.amount_due_cents,
                "currency": replenishment.currency,
                "billing_status": replenishment.billing_status,
                "card_batch_id": replenishment.card_batch_id,
            },
            ip=get_client_ip(request),
            user_agent=request.headers.get("user-agent"),
        )
    db.commit()

    persisted = load_replenishment_request(db, replenishment.id)
    if persisted is None:
        raise HTTPException(status_code=500, detail="Richiesta non disponibile dopo il salvataggio")
    return {
        "ok": True,
        "created": created,
        "item": serialize_replenishment_request(persisted),
    }
