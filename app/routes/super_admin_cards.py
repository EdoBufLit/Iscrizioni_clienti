# Extracted from app.routes.super_admin during Phase 5; behavior and route order are unchanged.
from app.time_utils import utcnow_naive
import uuid
from app import audit
from app.db import get_db
from app.middleware import get_client_ip
from app.models import AdminRole, CardBatch, CardMovement, Member, Organization, RechargeRequest
from app.services.annual_memberships import ROME_TIMEZONE, as_rome_datetime
from app.services.card_allocation import lock_card_allocation
from app.services.card_availability import CardBatchAvailability, batch_has_linked_terms_or_reservations, batches_with_linked_terms_or_reservations, card_batch_availability, card_lot_status, eligible_card_batches
from app.services.card_identity import DIGITAL_CARD_NAMESPACE
from app.services.card_lot_lifecycle import effective_issuance_year, is_closed_by_year, require_card_lot_year_open
from app.services.card_lot_registry import MAX_AUTOMATIC_LOT_QUANTITY, build_card_lots_workbook, create_automatic_card_lot, ensure_recharge_request_batch, find_batch_overlap, format_card_number, list_card_lot_registry_rows, preview_automatic_card_lot, serialize_card_lot_registry_batch, serialize_card_lot_registry_row
from app.services.card_replenishments import PORTAL_SOURCE, WHATSAPP_SOURCE, load_replenishment_request, replenishment_summary, serialize_replenishment_request, update_replenishment_accounting
from app.services.card_year_settings import new_batch_issuance_year, serialize_card_year_settings, update_card_year_settings
from app.services.numbering_scopes import serialize_numbering_config
from datetime import datetime
from fastapi import Depends, HTTPException, Query, Request, APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import String, and_, cast, func, or_, text
from sqlalchemy.orm import Session, joinedload
from typing import Literal, Optional
from app.routes.super_admin_shared import _require_recent_super_admin_step_up, _require_super_admin, logger

associations_router = APIRouter()
router = APIRouter()

_NUMBERING_SCOPE_UNSET = object()

class SetCardRange(BaseModel):
    from_no: int
    to_no: int
    year: Optional[int] = None

class AddCardBatch(BaseModel):
    from_no: int
    to_no: int
    year: Optional[int] = None

class CreateAutomaticCardLot(BaseModel):
    model_config = ConfigDict(extra="forbid")
    organization_id: int = Field(gt=0, strict=True)
    quantity: int = Field(gt=0, le=MAX_AUTOMATIC_LOT_QUANTITY, strict=True)
    year: Optional[int] = Field(default=None, strict=True)
    idempotency_key: uuid.UUID

class PatchCardLot(BaseModel):
    status: Optional[Literal["active", "inactive"]] = None
    year: Optional[int] = None
    notes: Optional[str] = None
    range_start: Optional[int] = None
    range_end: Optional[int] = None

class PatchCardReplenishmentAccountingBody(BaseModel):
    billing_status: Literal["unpaid", "paid"]
    paid_at: datetime | None = None
    payment_reference: str | None = Field(default=None, max_length=160)
    accounting_note: str | None = Field(default=None, max_length=2000)

def check_card_overlap(
    db: Session,
    start_no: int,
    end_no: int,
    *,
    org: Organization,
    exclude_batch_id: Optional[int] = None,
    domain_scope_id: object = _NUMBERING_SCOPE_UNSET,
):
    """
    Check if the given range [start_no, end_no] overlaps within the current numbering domain.

    Released batches are included as historical reservations so card numbers cannot
    be reused after a lot is released.
    """
    effective_scope_id = (
        org.numbering_scope_id
        if domain_scope_id is _NUMBERING_SCOPE_UNSET
        else domain_scope_id
    )
    return find_batch_overlap(
        db,
        start_no,
        end_no,
        domain_scope_id=effective_scope_id,
        exclude_batch_id=exclude_batch_id,
        include_released=True,
    )

def _resolve_batch_year(raw_year: Optional[int]) -> int:
    default_year = as_rome_datetime().year
    if raw_year is None:
        return default_year
    if raw_year < 2000 or raw_year > default_year + 20:
        raise HTTPException(status_code=400, detail="Anno lotto non valido")
    return raw_year

def _count_assigned_cards_for_batch(db: Session, batch: CardBatch) -> int:
    return card_batch_availability(db, [batch])[batch.id].assigned

def _count_linked_members_for_batch(db: Session, batch: CardBatch) -> int:
    range_filter = and_(
        Member.deleted_at.is_(None),
        Member.card_year == batch.year,
        Member.card_no.isnot(None),
        Member.card_no >= batch.start_no,
        Member.card_no <= batch.end_no,
    )
    if batch.numbering_scope_id is not None:
        range_filter = and_(
            range_filter,
            or_(
                Member.numbering_scope_id == batch.numbering_scope_id,
                Member.batch_id == batch.id,
            ),
        )
        member_filter = or_(
            Member.batch_id == batch.id,
            range_filter,
        )
    else:
        member_filter = and_(
            Member.org_id == batch.org_id,
            or_(
                Member.batch_id == batch.id,
                range_filter,
            ),
        )
    return int(
        db.query(func.count(func.distinct(Member.id)))
        .filter(member_filter, Member.card_namespace == DIGITAL_CARD_NAMESPACE)
        .scalar()
        or 0
    )

def _batch_manual_enabled(batch: CardBatch) -> bool:
    value = batch.is_enabled
    if value is None:
        return True
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value != 0
    return bool(value)

def _serialize_batch_usage(db: Session, batch: CardBatch, availability: CardBatchAvailability | None = None, protected_references: bool | None = None) -> dict[str, object]:
    usage = availability or card_batch_availability(db, [batch])[batch.id]
    total = usage.total
    assigned = usage.assigned
    linked_members = _count_linked_members_for_batch(db, batch)
    if protected_references is None:
        protected_references = batch_has_linked_terms_or_reservations(db, batch)
    remaining = usage.remaining
    numbering_scope = getattr(batch, "numbering_scope", None)
    owner_org = getattr(batch, "organization", None)
    return {
        "id": batch.id,
        "start_no": batch.start_no,
        "end_no": batch.end_no,
        "start_label": format_card_number(batch.start_no),
        "end_label": format_card_number(batch.end_no),
        "next_no": usage.next_no,
        "year": batch.year,
        "issuance_year": batch.issuance_year,
        "effective_issuance_year": effective_issuance_year(batch),
        "is_enabled": _batch_manual_enabled(batch) and not is_closed_by_year(batch),
        "closed_by_year": is_closed_by_year(batch),
        "is_active": card_lot_status(batch, usage) == "Attivo",
        "status_label": card_lot_status(batch, usage),
        "notes": batch.notes,
        "total": total,
        "assigned": assigned,
        "remaining": remaining,
        "reserved": usage.reserved,
        "linked_members": linked_members,
        "range_editable": not is_closed_by_year(batch) and linked_members == 0 and not protected_references and not usage.assigned and not usage.reserved,
        "deletable": not is_closed_by_year(batch) and assigned == 0 and linked_members == 0 and not protected_references and not usage.reserved,
        "numbering_scope_id": batch.numbering_scope_id,
        "numbering_scope_name": getattr(numbering_scope, "name", None),
        "numbering_scope_type": getattr(numbering_scope, "scope_type", None),
        "owner_org_id": getattr(owner_org, "id", batch.org_id),
        "owner_org_name": getattr(owner_org, "name", None),
        "is_legacy_fallback_batch": batch.numbering_scope_id is None,
    }

class PatchCardYearSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")
    annual_card_rolling_validity: bool | None = None
    future_requests_next_year: bool | None = None
    batch_id: int | None = Field(default=None, gt=0)
    batch_next_year: bool | None = None

@router.get("/organizations/{org_id}/card-year-settings")
def get_organization_card_year_settings(request: Request, org_id: int, db: Session = Depends(get_db)):
    _require_super_admin(request, db)
    org = db.query(Organization).filter(Organization.id == org_id).first()
    if org is None:
        raise HTTPException(status_code=404, detail="Organization not found")
    return serialize_card_year_settings(db, org)

@router.patch("/organizations/{org_id}/card-year-settings")
def patch_organization_card_year_settings(
    request: Request, org_id: int, body: PatchCardYearSettings, db: Session = Depends(get_db),
):
    admin = _require_super_admin(request, db)
    changes = body.model_dump(exclude_unset=True)
    if not changes or any(value is None for value in changes.values()):
        raise HTTPException(status_code=422, detail="Seleziona le opzioni annualità da aggiornare.")
    result = update_card_year_settings(
        db, org_id=org_id, changes=changes, actor_admin_id=admin.id, ip=get_client_ip(request),
    )
    db.commit()
    return result

def _normalize_batch_notes(raw_notes: Optional[str]) -> Optional[str]:
    if raw_notes is None:
        return None
    normalized = raw_notes.strip()
    return normalized or None

def _get_organization_and_batch_or_404(
    db: Session,
    org_id: int,
    lot_id: int,
) -> tuple[Organization, CardBatch]:
    org = (
        db.query(Organization)
        .options(joinedload(Organization.numbering_scope))
        .filter(Organization.id == org_id)
        .first()
    )
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    batch_query = (
        db.query(CardBatch)
        .options(joinedload(CardBatch.organization), joinedload(CardBatch.numbering_scope))
        .filter(
            CardBatch.id == lot_id,
            CardBatch.org_id == org_id,
            CardBatch.released_at.is_(None),
        )
    )
    batch = batch_query.first()
    if not batch:
        raise HTTPException(status_code=404, detail="Lotto tessere non trovato")

    return org, batch

def _begin_card_allocation_transaction(
    db: Session, *, restart_transaction: bool = True
) -> None:
    """Serialize card-range allocation for both SQLite and Postgres."""
    if restart_transaction:
        db.commit()

    bind = db.get_bind()
    dialect_name = ""
    if bind is not None and getattr(bind, "dialect", None) is not None:
        dialect_name = (bind.dialect.name or "").lower()

    if dialect_name == "sqlite":
        if not db.connection().connection.driver_connection.in_transaction:
            db.execute(text("BEGIN IMMEDIATE"))
        return

    if dialect_name == "postgresql":
        # Lock the shared batch table so overlap checks + inserts stay serialized.
        db.execute(text("LOCK TABLE card_batches IN SHARE ROW EXCLUSIVE MODE"))
        return

@router.post("/organizations/{org_id}/card-range", dependencies=[Depends(_require_recent_super_admin_step_up)])
def set_initial_card_range(
    request: Request,
    org_id: int,
    body: SetCardRange,
    db: Session = Depends(get_db),
):
    admin = _require_super_admin(request, db)
    # Ensure strict serialization for card allocation
    db.commit()
    lock_card_allocation(db, org_id, as_rome_datetime().year)
    _begin_card_allocation_transaction(db, restart_transaction=False)

    if body.from_no <= 0 or body.to_no <= 0:
        raise HTTPException(status_code=400, detail="Range must be positive integers")
    if body.from_no > body.to_no:
        raise HTTPException(
            status_code=400, detail="FROM must be less than or equal to TO"
        )
    batch_year = _resolve_batch_year(body.year)
    if batch_year < as_rome_datetime().year:
        raise HTTPException(status_code=409, detail="Non è possibile aprire un lotto di un'annualità conclusa.")

    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    # Check if org already has batches
    existing_count = (
        db.query(CardBatch)
        .filter(
            CardBatch.org_id == org_id,
            CardBatch.released_at.is_(None),
        )
        .count()
    )
    if existing_count > 0:
        raise HTTPException(
            status_code=400,
            detail="L'organizzazione ha già delle tessere assegnate. Usa 'Aggiungi tessere'.",
        )

    # Check global overlap
    conflict = check_card_overlap(db, body.from_no, body.to_no, org=org)
    if conflict:
        # Fetch conflicting org name
        conflicting_org = (
            db.query(Organization).filter(Organization.id == conflict.org_id).first()
        )
        org_name = (
            conflicting_org.name if conflicting_org else f"Org #{conflict.org_id}"
        )
        raise HTTPException(
            status_code=409,
            detail=f"Intervallo tessere in conflitto con {org_name} ({conflict.start_no}–{conflict.end_no})",
        )

    batch = CardBatch(
        org_id=org_id,
        numbering_scope_id=org.numbering_scope_id,
        year=batch_year,
        issuance_year=new_batch_issuance_year(org, batch_year),
        start_no=body.from_no,
        end_no=body.to_no,
        next_no=body.from_no,
    )
    db.add(batch)
    db.flush()

    movement = CardMovement(
        org_id=org_id,
        admin_id=admin.id,
        delta=(body.to_no - body.from_no + 1),
        reason="initial_allocation",
    )
    db.add(movement)

    audit.log_operation(
        db,
        action="org.cards.range_set",
        entity_type="organization",
        entity_id=org.id,
        actor_admin_id=admin.id,
        actor_role="super_admin",
        metadata={"from": body.from_no, "to": body.to_no},
        ip=get_client_ip(request),
    )
    db.commit()

    return {
        "ok": True,
        "year": batch_year,
        "start_no": body.from_no,
        "end_no": body.to_no,
    }

@router.post("/orgs/{org_id}/cards/add-batch", dependencies=[Depends(_require_recent_super_admin_step_up)])
def add_card_batch(
    request: Request,
    org_id: int,
    body: AddCardBatch,
    db: Session = Depends(get_db),
):
    """Add a new card batch with explicit from/to range."""
    admin = _require_super_admin(request, db)
    # Ensure strict serialization for card allocation
    db.commit()
    lock_card_allocation(db, org_id, as_rome_datetime().year)
    _begin_card_allocation_transaction(db, restart_transaction=False)

    if body.from_no <= 0 or body.to_no <= 0:
        raise HTTPException(
            status_code=400, detail="I numeri devono essere interi positivi"
        )
    if body.from_no > body.to_no:
        raise HTTPException(
            status_code=400,
            detail="Il numero iniziale deve essere minore o uguale al finale",
        )
    batch_year = _resolve_batch_year(body.year)
    if batch_year < as_rome_datetime().year:
        raise HTTPException(status_code=409, detail="Non è possibile aprire un lotto di un'annualità conclusa.")

    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    # Check global overlap (across all organizations)
    conflict = check_card_overlap(db, body.from_no, body.to_no, org=org)
    if conflict:
        conflicting_org = (
            db.query(Organization).filter(Organization.id == conflict.org_id).first()
        )
        org_name = (
            conflicting_org.name if conflicting_org else f"Org #{conflict.org_id}"
        )
        raise HTTPException(
            status_code=409,
            detail=f"Intervallo tessere in conflitto con {org_name} ({conflict.start_no}–{conflict.end_no})",
        )

    batch = CardBatch(
        org_id=org_id,
        numbering_scope_id=org.numbering_scope_id,
        year=batch_year,
        issuance_year=new_batch_issuance_year(org, batch_year),
        start_no=body.from_no,
        end_no=body.to_no,
        next_no=body.from_no,
    )
    db.add(batch)
    db.flush()

    amount = body.to_no - body.from_no + 1
    movement = CardMovement(
        org_id=org_id,
        admin_id=admin.id,
        delta=amount,
        reason="batch_added",
    )
    db.add(movement)
    db.commit()

    audit.log_operation(
        db,
        action="org.cards.batch_added",
        entity_type="organization",
        entity_id=org.id,
        actor_admin_id=admin.id,
        actor_role="super_admin",
        metadata={"from": body.from_no, "to": body.to_no, "batch_id": batch.id},
        ip=get_client_ip(request),
    )
    db.commit()

    # Return updated stock summary
    batches = (
        db.query(CardBatch)
        .options(joinedload(CardBatch.organization), joinedload(CardBatch.numbering_scope))
        .filter(
            CardBatch.org_id == org_id,
            or_(CardBatch.year == batch_year, CardBatch.issuance_year == batch_year),
            CardBatch.released_at.is_(None),
        )
        .order_by(CardBatch.start_no)
        .all()
    )
    availability = card_batch_availability(db, batches)
    protected_ids = batches_with_linked_terms_or_reservations(db, batches)
    serialized_batches = [_serialize_batch_usage(db, b, availability[b.id], b.id in protected_ids) for b in batches]
    eligible_ids = {b.id for b in eligible_card_batches(db, org_ids=[org_id], year=batch_year)}
    total = int(sum(int(item["total"]) for item in serialized_batches if item["id"] in eligible_ids))
    remaining = int(sum(int(item["remaining"]) for item in serialized_batches if item["id"] in eligible_ids))

    return {
        "ok": True,
        "batch_id": batch.id,
        "year": batch_year,
        "start_no": body.from_no,
        "end_no": body.to_no,
        "cards_total": total,
        "cards_remaining": remaining,
    }

@router.get("/organizations/{org_id}/batches")
def get_org_batches(
    request: Request,
    org_id: int,
    year: Optional[int] = None,
    db: Session = Depends(get_db),
):
    """Get all card batches for an organization."""
    _require_super_admin(request, db)

    now = as_rome_datetime()
    target_year = _resolve_batch_year(year if year is not None else now.year)
    next_reset = datetime(target_year + 1, 1, 1, tzinfo=ROME_TIMEZONE)

    org = (
        db.query(Organization)
        .options(joinedload(Organization.numbering_scope))
        .filter(Organization.id == org_id)
        .first()
    )
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    batches = (
        db.query(CardBatch)
        .options(joinedload(CardBatch.organization), joinedload(CardBatch.numbering_scope))
        .filter(
            CardBatch.org_id == org_id,
            or_(CardBatch.year == target_year, CardBatch.issuance_year == target_year),
            CardBatch.released_at.is_(None),
        )
        .order_by(CardBatch.start_no, CardBatch.id.asc())
        .all()
    )
    availability = card_batch_availability(db, batches)
    protected_ids = batches_with_linked_terms_or_reservations(db, batches)
    serialized_batches = [_serialize_batch_usage(db, b, availability[b.id], b.id in protected_ids) for b in batches]
    eligible_ids = {b.id for b in eligible_card_batches(db, org_ids=[org_id], year=target_year)}
    summary_total = int(sum(int(item["total"]) for item in serialized_batches if item["id"] in eligible_ids))
    summary_assigned = int(sum(int(item["assigned"]) for item in serialized_batches if item["id"] in eligible_ids))
    summary_remaining = int(sum(int(item["remaining"]) for item in serialized_batches if item["id"] in eligible_ids))
    summary_reserved = int(sum(int(item["reserved"]) for item in serialized_batches if item["id"] in eligible_ids))

    return {
        "batches": serialized_batches,
        "current_year": target_year,
        "next_reset_at": next_reset.isoformat(),
        "numbering": serialize_numbering_config(db, org),
        "summary": {
            "total": summary_total,
            "assigned": summary_assigned,
            "remaining": summary_remaining,
            "reserved": summary_reserved,
        },
    }

@router.get("/card-lots")
def get_card_lot_registry(
    request: Request,
    db: Session = Depends(get_db),
):
    _require_super_admin(request, db)
    rows = list_card_lot_registry_rows(db)
    return {
        "items": [serialize_card_lot_registry_row(row) for row in rows],
        "total": len(rows),
    }

@router.get("/card-lots/preview")
def preview_card_lot_from_registry(
    request: Request,
    organization_id: int = Query(gt=0),
    quantity: int = Query(gt=0, le=MAX_AUTOMATIC_LOT_QUANTITY),
    year: Optional[int] = None,
    db: Session = Depends(get_db),
):
    _require_super_admin(request, db)
    org = db.query(Organization).filter(Organization.id == organization_id).first()
    if org is None:
        raise HTTPException(status_code=404, detail="Associazione non trovata")
    return preview_automatic_card_lot(db, org=org, quantity=quantity, year=_resolve_batch_year(year))

@router.post("/card-lots", dependencies=[Depends(_require_recent_super_admin_step_up)])
def create_card_lot_from_registry(
    request: Request,
    body: CreateAutomaticCardLot,
    db: Session = Depends(get_db),
):
    admin = _require_super_admin(request, db)
    batch, reused = create_automatic_card_lot(
        db, organization_id=body.organization_id, quantity=body.quantity,
        year=_resolve_batch_year(body.year), idempotency_key=str(body.idempotency_key),
        actor_admin_id=admin.id, ip=get_client_ip(request),
    )
    item = serialize_card_lot_registry_batch(db, batch)
    db.commit()
    return {"ok": True, "item": item, "reused": reused}

@router.get("/card-lots/export.xlsx")
def export_card_lot_registry(
    request: Request,
    db: Session = Depends(get_db),
):
    _require_super_admin(request, db)
    try:
        rows = list_card_lot_registry_rows(db)
        workbook_stream = build_card_lots_workbook(rows)
    except Exception:
        logger.exception("card_lot_registry_export_failed")
        raise HTTPException(
            status_code=500,
            detail="Impossibile generare l'export Excel del registro lotti",
        )

    filename = f"registro-lotti-{utcnow_naive().strftime('%Y%m%d-%H%M%S')}.xlsx"
    headers = {
        "Content-Disposition": f'attachment; filename="{filename}"',
    }
    return StreamingResponse(
        iter([workbook_stream.getvalue()]),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers=headers,
    )

@router.get("/recharge-credits")
def list_recharge_credits(
    request: Request,
    billing_status: Literal["all", "unpaid", "paid", "not_applicable"] = "all",
    allocation_status: str | None = Query(default=None, max_length=64),
    org_id: int | None = Query(default=None, ge=1),
    q: str | None = Query(default=None, max_length=120),
    scope: Literal["portal", "whatsapp", "historical", "all"] = "all",
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    _require_super_admin(request, db)
    query = db.query(RechargeRequest).options(
        joinedload(RechargeRequest.card_batch),
        joinedload(RechargeRequest.accounting_events),
    )
    if scope == "portal":
        query = query.filter(RechargeRequest.source == PORTAL_SOURCE)
    elif scope == "whatsapp":
        query = query.filter(RechargeRequest.source == WHATSAPP_SOURCE)
    elif scope == "historical":
        query = query.filter(RechargeRequest.source != PORTAL_SOURCE)
    if billing_status != "all":
        query = query.filter(RechargeRequest.billing_status == billing_status)
    if allocation_status:
        query = query.filter(RechargeRequest.status == allocation_status.strip())
    if org_id is not None:
        query = query.filter(RechargeRequest.association_id == org_id)
    normalized_q = (q or "").strip()
    if normalized_q:
        pattern = f"%{normalized_q}%"
        query = query.filter(
            or_(
                RechargeRequest.association_name.ilike(pattern),
                cast(RechargeRequest.id, String).ilike(pattern),
            )
        )

    summary = replenishment_summary(db, query=query)
    total = summary["total"]
    items = (
        query.order_by(RechargeRequest.created_at.desc(), RechargeRequest.id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return {
        "items": [
            serialize_replenishment_request(item, include_events=True)
            for item in items
        ],
        "total": total,
        "summary": summary,
    }

@router.patch(
    "/recharge-credits/{recharge_request_id}/accounting",
    dependencies=[Depends(_require_recent_super_admin_step_up)],
)
def patch_recharge_credit_accounting(
    recharge_request_id: int,
    body: PatchCardReplenishmentAccountingBody,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _require_super_admin(request, db)
    recharge_request = load_replenishment_request(db, recharge_request_id)
    if recharge_request is None:
        raise HTTPException(status_code=404, detail="Richiesta tessere non trovata")

    previous_status = recharge_request.billing_status
    try:
        event = update_replenishment_accounting(
            db,
            recharge_request=recharge_request,
            actor=admin,
            billing_status=body.billing_status,
            paid_at=body.paid_at,
            payment_reference=body.payment_reference,
            accounting_note=body.accounting_note,
        )
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    audit.log_operation(
        db,
        action="super_admin.cards.replenishment_accounting_updated",
        entity_type="recharge_request",
        entity_id=recharge_request.id,
        actor_admin_id=admin.id,
        org_id=recharge_request.association_id,
        actor_role=AdminRole.SUPER_ADMIN.value,
        category="cards",
        request_id=getattr(request.state, "request_id", None),
        metadata={
            "org_id": recharge_request.association_id,
            "previous_status": previous_status,
            "new_status": recharge_request.billing_status,
            "accounting_event_id": event.id,
            "amount_due_cents": recharge_request.amount_due_cents,
            "currency": recharge_request.currency,
        },
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()
    persisted = load_replenishment_request(db, recharge_request.id)
    return {
        "ok": True,
        "item": serialize_replenishment_request(persisted, include_events=True),
    }

@router.post(
    "/recharge-credits/{recharge_request_id}/retry-allocation",
    dependencies=[Depends(_require_recent_super_admin_step_up)],
)
def retry_recharge_credit_allocation(
    recharge_request_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _require_super_admin(request, db)
    recharge_request = load_replenishment_request(db, recharge_request_id)
    if recharge_request is None:
        raise HTTPException(status_code=404, detail="Richiesta tessere non trovata")

    try:
        batch = ensure_recharge_request_batch(db, recharge_request.id)
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    outcome = "success" if batch is not None else "blocked"
    audit.log_operation(
        db,
        action="super_admin.cards.replenishment_allocation_retried",
        entity_type="recharge_request",
        entity_id=recharge_request.id,
        actor_admin_id=admin.id,
        org_id=recharge_request.association_id,
        actor_role=AdminRole.SUPER_ADMIN.value,
        category="cards",
        outcome=outcome,
        request_id=getattr(request.state, "request_id", None),
        metadata={
            "org_id": recharge_request.association_id,
            "requested_year": recharge_request.requested_year,
            "card_batch_id": batch.id if batch is not None else None,
            "allocation_status": recharge_request.status,
        },
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()
    persisted = load_replenishment_request(db, recharge_request.id)
    return {
        "ok": batch is not None,
        "message": (
            "Lotto collegato correttamente"
            if batch is not None
            else "Allocazione automatica non disponibile per questa numerazione"
        ),
        "item": serialize_replenishment_request(persisted, include_events=True),
    }

@associations_router.patch("/organizations/{org_id}/card-lots/{lot_id}", dependencies=[Depends(_require_recent_super_admin_step_up)])
def patch_org_card_lot(
    request: Request,
    org_id: int,
    lot_id: int,
    body: PatchCardLot,
    db: Session = Depends(get_db),
):
    admin = _require_super_admin(request, db)
    lock_card_allocation(db, org_id, utcnow_naive().year)
    org, batch = _get_organization_and_batch_or_404(db, org_id, lot_id)
    payload = body.model_dump(exclude_unset=True)
    if not payload:
        return {"ok": True, "item": _serialize_batch_usage(db, batch)}
    if is_closed_by_year(batch) and any(key != "notes" for key in payload):
        require_card_lot_year_open(batch)

    current_enabled = _batch_manual_enabled(batch)
    current_notes = _normalize_batch_notes(batch.notes)
    requested_year = batch.year
    requested_start = batch.start_no
    requested_end = batch.end_no

    if "year" in payload:
        requested_year = _resolve_batch_year(payload["year"])
    if "range_start" in payload and payload["range_start"] is not None:
        requested_start = int(payload["range_start"])
    if "range_end" in payload and payload["range_end"] is not None:
        requested_end = int(payload["range_end"])

    range_changed = requested_start != batch.start_no or requested_end != batch.end_no
    year_changed = requested_year != batch.year
    if year_changed:
        raise HTTPException(status_code=409, detail="L'annualità di un lotto non è modificabile. Crea un nuovo lotto per il nuovo anno.")
    if range_changed:
        if requested_start <= 0 or requested_end <= 0:
            raise HTTPException(
                status_code=400, detail="I numeri devono essere interi positivi"
            )
        if requested_start > requested_end:
            raise HTTPException(
                status_code=400,
                detail="Il numero iniziale deve essere minore o uguale al finale",
            )

    linked_members = _count_linked_members_for_batch(db, batch)
    usage = card_batch_availability(db, [batch])[batch.id]
    protected_references = batch_has_linked_terms_or_reservations(db, batch)
    if (linked_members > 0 or protected_references or usage.assigned or usage.reserved) and range_changed:
        raise HTTPException(
            status_code=409,
            detail="Impossibile modificare il range o l'anno: esistono tessere già assegnate",
        )

    if payload.get("status") == "inactive" and usage.reserved:
        raise HTTPException(status_code=409, detail="Impossibile disattivare: esistono tessere prenotate per pagamenti online")

    if range_changed:
        # Keep the allocation-domain lock acquired before the ownership checks.
        # A commit here would let a checkout claim the old range before resize.
        _begin_card_allocation_transaction(db, restart_transaction=False)
        conflict = check_card_overlap(
            db,
            requested_start,
            requested_end,
            org=org,
            exclude_batch_id=batch.id,
            domain_scope_id=batch.numbering_scope_id,
        )
        if conflict:
            conflicting_org = (
                db.query(Organization)
                .filter(Organization.id == conflict.org_id)
                .first()
            )
            org_name = (
                conflicting_org.name if conflicting_org else f"Org #{conflict.org_id}"
            )
            raise HTTPException(
                status_code=409,
                detail=(
                    f"Intervallo tessere in conflitto con {org_name} "
                    f"({conflict.start_no}-{conflict.end_no})"
                ),
            )

    changes: dict[str, object] = {}

    if "status" in payload:
        next_enabled = payload["status"] == "active"
        if next_enabled != current_enabled:
            batch.is_enabled = next_enabled
            changes["status"] = payload["status"]

    if "notes" in payload:
        next_notes = _normalize_batch_notes(payload["notes"])
        if next_notes != current_notes:
            batch.notes = next_notes
            changes["notes"] = next_notes

    if range_changed:
        batch.start_no = requested_start
        batch.end_no = requested_end
        batch.next_no = requested_start
        changes["range"] = {
            "start_no": requested_start,
            "end_no": requested_end,
        }

    if not changes:
        return {"ok": True, "item": _serialize_batch_usage(db, batch)}

    db.flush()
    audit.log_operation(
        db,
        action="org.cards.batch_updated",
        entity_type="card_batch",
        entity_id=batch.id,
        actor_admin_id=admin.id,
        actor_role="super_admin",
        metadata={
            "org_id": org.id,
            "batch_id": batch.id,
            "changes": changes,
        },
        ip=get_client_ip(request),
    )
    db.commit()
    db.refresh(batch)

    return {
        "ok": True,
        "item": _serialize_batch_usage(db, batch),
    }

@associations_router.delete("/organizations/{org_id}/card-lots/{lot_id}", dependencies=[Depends(_require_recent_super_admin_step_up)])
def delete_org_card_lot(
    request: Request,
    org_id: int,
    lot_id: int,
    db: Session = Depends(get_db),
):
    admin = _require_super_admin(request, db)
    lock_card_allocation(db, org_id, utcnow_naive().year)
    org, batch = _get_organization_and_batch_or_404(db, org_id, lot_id)
    require_card_lot_year_open(batch)

    assigned = _count_assigned_cards_for_batch(db, batch)
    linked_members = _count_linked_members_for_batch(db, batch)
    usage = card_batch_availability(db, [batch])[batch.id]
    if assigned > 0 or linked_members > 0 or usage.reserved or batch_has_linked_terms_or_reservations(db, batch):
        raise HTTPException(
            status_code=409,
            detail="Impossibile eliminare: esistono tessere già assegnate",
        )

    snapshot = {
        "org_id": org.id,
        "batch_id": batch.id,
        "year": batch.year,
        "start_no": batch.start_no,
        "end_no": batch.end_no,
        "is_enabled": _batch_manual_enabled(batch),
        "notes": batch.notes,
    }

    batch.released_at = utcnow_naive()
    audit.log_operation(
        db,
        action="org.cards.batch_deleted",
        entity_type="card_batch",
        entity_id=lot_id,
        actor_admin_id=admin.id,
        actor_role="super_admin",
        metadata=snapshot,
        ip=get_client_ip(request),
    )
    db.commit()

    return {
        "ok": True,
        "deleted_lot_id": lot_id,
        "released_at": batch.released_at.isoformat() + "Z" if batch.released_at else None,
    }

@router.post("/orgs/{org_id}/cards/increase", dependencies=[Depends(_require_recent_super_admin_step_up)])
def increase_card_stock_legacy(
    request: Request,
    org_id: int,
    db: Session = Depends(get_db),
):
    """Deprecated: use /orgs/{org_id}/cards/add-batch instead."""
    _require_super_admin(request, db)
    raise HTTPException(
        status_code=400,
        detail="Endpoint deprecato. Usa il nuovo formato con range dalla/alla.",
    )
