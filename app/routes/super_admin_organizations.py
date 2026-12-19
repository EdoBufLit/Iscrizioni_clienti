# Extracted from app.routes.super_admin during Phase 5; behavior and route order are unchanged.
from app.time_utils import utcnow_naive
import math
from app import audit
from app.config import settings
from app.db import get_db
from app.middleware import get_client_ip
from app.models import AdminRole, CardBatch, NumberingScope, NumberingScopeType, Organization, WhatsAppConnection
from app.models_affiliation import AffiliationApplication
from app.services.affiliation_access import require_no_pending_affiliation_access
from app.services.association_delete import delete_association_and_release_range
from app.services.enrollment_qr import build_enrollment_qr
from app.services.membership_payments import encrypt_sumup_api_key, serialize_super_admin_membership_payment_settings, verify_sumup_api_key
from app.services.numbering_scopes import ASSONAM_CENTRAL_SCOPE_NAME, get_numbering_usage_state, get_target_scope_for_mode, serialize_numbering_config
from app.services.org_branding import sanitize_card_email_subject_template
from app.services.whatsapp_evolution import build_evolution_instance_name
from app.services.whatsapp_provider import SUPPORTED_WHATSAPP_PROVIDERS, WHATSAPP_PROVIDER_GREEN_API, WhatsAppProviderError, encrypt_green_api_token, get_provider_for_connection, hash_webhook_secret, normalize_provider_name
from app.services.whatsapp_sync import apply_connection_snapshot, serialize_connection
from datetime import datetime
from fastapi import Depends, HTTPException, Query, Request, APIRouter
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import and_, case, func, or_
from sqlalchemy.exc import OperationalError, ProgrammingError
from sqlalchemy.orm import Session, aliased, joinedload
from typing import Literal, Optional
from app.routes.super_admin_shared import _normalize_tag_culture, _require_recent_super_admin_step_up, _require_super_admin, _serialize_organization_row

associations_router = APIRouter()
router = APIRouter()

_ORGANIZATION_SORT_FIELDS = {
    "created_at": Organization.created_at,
    "name": Organization.name,
    "slug": Organization.slug,
    "city": Organization.city,
    "updated_at": Organization.updated_at,
}

def _normalize_org_search_term(raw_q: Optional[str]) -> Optional[str]:
    if raw_q is None:
        return None
    cleaned = raw_q.strip()
    return cleaned or None

def _organization_search_filter(raw_q: Optional[str]):
    search_term = _normalize_org_search_term(raw_q)
    if not search_term:
        return None

    pattern = f"%{search_term}%"
    return or_(
        Organization.name.ilike(pattern),
        Organization.slug.ilike(pattern),
        Organization.email.ilike(pattern),
        Organization.club_display_name.ilike(pattern),
    )

def _organization_sort_order(raw_sort: Optional[str]):
    default_field = "created_at"
    default_direction = "desc"

    field_name = default_field
    direction = default_direction
    normalized = (raw_sort or "").strip().lower()
    if normalized:
        candidate_field, separator, candidate_direction = normalized.partition(":")
        if (
            separator
            and candidate_field in _ORGANIZATION_SORT_FIELDS
            and candidate_direction in {"asc", "desc"}
        ):
            field_name = candidate_field
            direction = candidate_direction

    sort_column = _ORGANIZATION_SORT_FIELDS[field_name]
    primary = sort_column.asc() if direction == "asc" else sort_column.desc()
    if field_name == "name":
        return [primary, Organization.id.asc()]
    return [primary, Organization.name.asc(), Organization.id.asc()]

def _serialize_organization_detail(db: Session, org: Organization):
    card_range = db.query(
        func.min(CardBatch.start_no).label("card_min"),
        func.max(CardBatch.end_no).label("card_max"),
    ).filter(CardBatch.org_id == org.id, CardBatch.released_at.is_(None)).one()
    affiliation = db.query(
        AffiliationApplication.id,
        AffiliationApplication.status,
        AffiliationApplication.pending_org_admin_id,
    ).filter(
        AffiliationApplication.approved_org_id == org.id,
    ).order_by(AffiliationApplication.id.desc()).first()
    return _serialize_organization_row(
        org,
        card_min=card_range.card_min,
        card_max=card_range.card_max,
        affiliation_application_id=affiliation.id if affiliation else None,
        affiliation_status=affiliation.status if affiliation else None,
        affiliation_activation_pending=affiliation is not None and affiliation.pending_org_admin_id is not None,
    )

def _list_organizations_payload(
    *,
    q: Optional[str],
    page: int,
    page_size: int,
    sort: Optional[str],
    db: Session,
    status: str = "all",
    scope: str = "all",
    numbering: str = "all",
):
    filters = []
    search_filter = _organization_search_filter(q)
    if search_filter is not None:
        filters.append(search_filter)

    normalized_status = (status or "all").strip().lower()
    normalized_scope = (scope or "all").strip().lower()
    normalized_numbering = (numbering or "all").strip().lower()

    active_condition = and_(Organization.is_active.is_(True), Organization.deleted_at.is_(None))
    suspended_condition = and_(Organization.is_active.is_not(True), Organization.deleted_at.is_(None))
    archived_condition = Organization.deleted_at.isnot(None)
    if normalized_status == "active":
        filters.append(active_condition)
    elif normalized_status == "suspended":
        filters.append(suspended_condition)
    elif normalized_status == "archived":
        filters.append(archived_condition)

    card_ranges_subquery = (
        db.query(
            CardBatch.org_id.label("org_id"),
            func.min(CardBatch.start_no).label("card_min"),
            func.max(CardBatch.end_no).label("card_max"),
        )
        .filter(CardBatch.released_at.is_(None))
        .group_by(CardBatch.org_id)
        .subquery()
    )

    latest_affiliation_subquery = (
        db.query(
            AffiliationApplication.approved_org_id.label("org_id"),
            func.max(AffiliationApplication.id).label("latest_affiliation_id"),
        )
        .filter(AffiliationApplication.approved_org_id.isnot(None))
        .group_by(AffiliationApplication.approved_org_id)
        .subquery()
    )
    latest_affiliation_alias = aliased(AffiliationApplication)
    shared_scope_filter = Organization.numbering_scope.has(
        or_(
            NumberingScope.name == ASSONAM_CENTRAL_SCOPE_NAME,
            NumberingScope.scope_type == NumberingScopeType.SHARED.value,
        )
    )

    if normalized_status == "pending":
        filters.append(latest_affiliation_alias.status == "under_review")
    if normalized_scope == "shared":
        filters.append(shared_scope_filter)
    elif normalized_scope == "dedicated":
        filters.append(Organization.numbering_scope_id.isnot(None))
        filters.append(~shared_scope_filter)
    if normalized_numbering == "configured":
        filters.append(card_ranges_subquery.c.card_min.isnot(None))
    elif normalized_numbering == "missing":
        filters.append(card_ranges_subquery.c.card_min.is_(None))

    pending_condition = latest_affiliation_alias.status == "under_review"
    dedicated_condition = and_(Organization.numbering_scope_id.isnot(None), ~shared_scope_filter)
    configured_condition = card_ranges_subquery.c.card_min.isnot(None)

    def _summary_count(condition):
        return func.coalesce(func.sum(case((condition, 1), else_=0)), 0)

    try:
        summary_row = (
            db.query(
                func.count(Organization.id).label("total"),
                _summary_count(active_condition).label("active"),
                _summary_count(suspended_condition).label("suspended"),
                _summary_count(archived_condition).label("archived"),
                _summary_count(pending_condition).label("pending"),
                _summary_count(shared_scope_filter).label("shared"),
                _summary_count(dedicated_condition).label("dedicated"),
                _summary_count(configured_condition).label("numbering_configured"),
                _summary_count(card_ranges_subquery.c.card_min.is_(None)).label("numbering_missing"),
                _summary_count(Organization.auto_approve_signup.is_(True)).label("auto"),
            )
            .outerjoin(
                card_ranges_subquery, card_ranges_subquery.c.org_id == Organization.id
            )
            .outerjoin(
                latest_affiliation_subquery,
                latest_affiliation_subquery.c.org_id == Organization.id,
            )
            .outerjoin(
                latest_affiliation_alias,
                latest_affiliation_alias.id
                == latest_affiliation_subquery.c.latest_affiliation_id,
            )
            .filter(*filters)
            .one()
        )
        total = int(summary_row.total or 0)
        summary = {
            "total": total,
            "active": int(summary_row.active or 0),
            "suspended": int(summary_row.suspended or 0),
            "archived": int(summary_row.archived or 0),
            "pending": int(summary_row.pending or 0),
            "shared": int(summary_row.shared or 0),
            "dedicated": int(summary_row.dedicated or 0),
            "numbering_configured": int(summary_row.numbering_configured or 0),
            "numbering_missing": int(summary_row.numbering_missing or 0),
            "auto": int(summary_row.auto or 0),
        }
        total_pages = max(1, math.ceil(total / page_size)) if page_size else 1
        results = (
            db.query(
                Organization,
                card_ranges_subquery.c.card_min,
                card_ranges_subquery.c.card_max,
                latest_affiliation_alias.id.label("affiliation_application_id"),
                latest_affiliation_alias.status.label("affiliation_status"),
                latest_affiliation_alias.pending_org_admin_id.isnot(None).label("affiliation_activation_pending"),
            )
            .options(joinedload(Organization.numbering_scope))
            .outerjoin(
                card_ranges_subquery, card_ranges_subquery.c.org_id == Organization.id
            )
            .outerjoin(
                latest_affiliation_subquery,
                latest_affiliation_subquery.c.org_id == Organization.id,
            )
            .outerjoin(
                latest_affiliation_alias,
                latest_affiliation_alias.id
                == latest_affiliation_subquery.c.latest_affiliation_id,
            )
            .filter(*filters)
            .order_by(*_organization_sort_order(sort))
            .offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        )
        items = [
            _serialize_organization_row(
                org,
                card_min=card_min,
                card_max=card_max,
                affiliation_application_id=affiliation_application_id,
                affiliation_status=affiliation_status,
                affiliation_activation_pending=affiliation_activation_pending,
            )
            for (
                org,
                card_min,
                card_max,
                affiliation_application_id,
                affiliation_status,
                affiliation_activation_pending,
            ) in results
        ]
    except (OperationalError, ProgrammingError):
        fallback_filters = list(filters)
        if normalized_status == "pending":
            total = 0
            total_pages = 1
            summary = {
                "total": 0,
                "active": 0,
                "suspended": 0,
                "archived": 0,
                "pending": 0,
                "shared": 0,
                "dedicated": 0,
                "numbering_configured": 0,
                "numbering_missing": 0,
                "auto": 0,
            }
            results = []
        else:
            total = (
                db.query(func.count(Organization.id))
                .outerjoin(
                    card_ranges_subquery, card_ranges_subquery.c.org_id == Organization.id
                )
                .filter(*fallback_filters)
                .scalar()
                or 0
            )
            total_pages = max(1, math.ceil(total / page_size)) if page_size else 1
            summary_row = (
                db.query(
                    func.count(Organization.id).label("total"),
                    _summary_count(active_condition).label("active"),
                    _summary_count(suspended_condition).label("suspended"),
                    _summary_count(archived_condition).label("archived"),
                    _summary_count(shared_scope_filter).label("shared"),
                    _summary_count(dedicated_condition).label("dedicated"),
                    _summary_count(configured_condition).label("numbering_configured"),
                    _summary_count(card_ranges_subquery.c.card_min.is_(None)).label("numbering_missing"),
                    _summary_count(Organization.auto_approve_signup.is_(True)).label("auto"),
                )
                .outerjoin(
                    card_ranges_subquery, card_ranges_subquery.c.org_id == Organization.id
                )
                .filter(*fallback_filters)
                .one()
            )
            summary = {
                "total": int(summary_row.total or 0),
                "active": int(summary_row.active or 0),
                "suspended": int(summary_row.suspended or 0),
                "archived": int(summary_row.archived or 0),
                "pending": 0,
                "shared": int(summary_row.shared or 0),
                "dedicated": int(summary_row.dedicated or 0),
                "numbering_configured": int(summary_row.numbering_configured or 0),
                "numbering_missing": int(summary_row.numbering_missing or 0),
                "auto": int(summary_row.auto or 0),
            }
            results = (
                db.query(
                    Organization,
                    card_ranges_subquery.c.card_min,
                    card_ranges_subquery.c.card_max,
                )
                .options(joinedload(Organization.numbering_scope))
                .outerjoin(
                    card_ranges_subquery, card_ranges_subquery.c.org_id == Organization.id
                )
                .filter(*fallback_filters)
                .order_by(*_organization_sort_order(sort))
                .offset((page - 1) * page_size)
                .limit(page_size)
                .all()
            )
        if normalized_status == "pending":
            items = []
        else:
            items = [
                _serialize_organization_row(
                    org,
                    card_min=card_min,
                    card_max=card_max,
                )
                for org, card_min, card_max in results
            ]

    return {
        "items": items,
        "page": page,
        "page_size": page_size,
        "total": total,
        "total_pages": total_pages,
        "summary": summary,
        # Legacy payload preserved for existing consumers.
        "data": items,
        "meta": {
            "page": page,
            "limit": page_size,
            "page_size": page_size,
            "total": total,
            "total_pages": total_pages,
        },
    }

class PatchOrganization(BaseModel):
    name: Optional[str] = None
    club_display_name: Optional[str] = None
    card_email_subject: Optional[str] = None
    card_logo_url: Optional[str] = None
    description: Optional[str] = None
    description_short: Optional[str] = None
    address_line1: Optional[str] = None
    address_line2: Optional[str] = None
    city: Optional[str] = None
    province: Optional[str] = None
    postal_code: Optional[str] = None
    country: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    whatsapp_e164: Optional[str] = None
    website: Optional[str] = None
    is_active: Optional[bool] = None
    auto_approve_signup: Optional[bool] = None
    require_membership_document: Optional[bool] = None
    adults_only_banner_enabled: Optional[bool] = None
    accounting_enabled: Optional[bool] = None
    communications_enabled: Optional[bool] = None
    custom_membership_types_enabled: Optional[bool] = None

class PatchOrganizationNumbering(BaseModel):
    numbering_mode: Literal["shared_assonam", "dedicated"]

class PatchMembershipPaymentSettingsBody(BaseModel):
    payment_provider: Literal["none", "sumup"] = "none"
    payment_required_before_card: bool = False
    membership_payment_label: Optional[str] = None
    membership_fee_amount: Optional[float] = Field(default=None, gt=0)
    membership_fee_currency: Optional[str] = None
    payment_button_label: Optional[str] = None

class SumUpApiKeyBody(BaseModel):
    api_key: str = Field(..., min_length=1)

class PatchWhatsAppProviderSettingsBody(BaseModel):
    provider: Literal["evolution", "green_api"] = "green_api"
    provider_instance_id: Optional[str] = None
    provider_api_url: Optional[str] = None
    provider_token: Optional[str] = None
    webhook_secret: Optional[str] = None
    clear_provider_token: bool = False
    clear_webhook_secret: bool = False

def _delete_association_handler(
    request: Request,
    association_id: int,
    mode: Literal["archive", "purge"],
    release_range: bool,
    force: bool,
    db: Session,
):
    admin = _require_super_admin(request, db)
    require_no_pending_affiliation_access(db, association_id)
    return delete_association_and_release_range(
        db,
        request=request,
        association_id=association_id,
        mode=mode,
        release_range=release_range,
        force=force,
        actor_admin_id=admin.id,
    )

@associations_router.delete("/associations/{association_id}", dependencies=[Depends(_require_recent_super_admin_step_up)])
def delete_association(
    request: Request,
    association_id: int,
    mode: Literal["archive", "purge"] = "archive",
    release_range: bool = True,
    force: bool = False,
    db: Session = Depends(get_db),
):
    return _delete_association_handler(
        request=request,
        association_id=association_id,
        mode=mode,
        release_range=release_range,
        force=force,
        db=db,
    )

@router.delete("/organizations/{org_id}", dependencies=[Depends(_require_recent_super_admin_step_up)])
def delete_organization(
    request: Request,
    org_id: int,
    db: Session = Depends(get_db),
):
    # Legacy endpoint compatibility: preserve hard-delete behavior.
    return _delete_association_handler(
        request=request,
        association_id=org_id,
        mode="purge",
        release_range=True,
        force=True,
        db=db,
    )

@router.get("/organizations")
@associations_router.get("/organizations")
def list_organizations(
    request: Request,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=10, le=200),
    limit: Optional[int] = Query(None, ge=10, le=200),
    q: Optional[str] = None,
    sort: Optional[str] = None,
    status: Literal["all", "active", "pending", "suspended", "archived"] = "all",
    scope: Literal["all", "shared", "dedicated"] = "all",
    numbering: Literal["all", "configured", "missing"] = "all",
    db: Session = Depends(get_db),
):
    _require_super_admin(request, db)
    resolved_page_size = limit or page_size
    return _list_organizations_payload(
        q=q,
        page=page,
        page_size=resolved_page_size,
        sort=sort,
        status=status,
        scope=scope,
        numbering=numbering,
        db=db,
    )

@router.get("/organizations/{org_id}/enrollment-qr")
@associations_router.get("/organizations/{org_id}/enrollment-qr")
def get_organization_enrollment_qr(
    request: Request,
    org_id: int,
    db: Session = Depends(get_db),
):
    _require_super_admin(request, db)
    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    return build_enrollment_qr(org, request)

@router.get("/organizations/{org_id}")
@associations_router.get("/organizations/{org_id}")
def get_organization(
    request: Request,
    org_id: int,
    db: Session = Depends(get_db),
):
    _require_super_admin(request, db)
    org = (
        db.query(Organization)
        .options(joinedload(Organization.numbering_scope))
        .filter(Organization.id == org_id)
        .first()
    )
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    return _serialize_organization_detail(db, org)

@router.patch("/organizations/{org_id}")
@associations_router.patch("/organizations/{org_id}")
def update_organization(
    request: Request,
    org_id: int,
    body: PatchOrganization,
    db: Session = Depends(get_db),
):
    admin = _require_super_admin(request, db)
    update_data = body.model_dump(exclude_unset=True)
    updates_access = "is_active" in update_data
    organization_query = db.query(Organization).filter(Organization.id == org_id)
    if updates_access:
        organization_query = organization_query.with_for_update()
    org = organization_query.first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    previous_is_active = org.is_active
    if updates_access:
        if org.deleted_at is not None:
            raise HTTPException(status_code=409, detail="L’associazione è archiviata.")
        if update_data["is_active"]:
            require_no_pending_affiliation_access(db, org_id)
        if update_data["is_active"] == previous_is_active:
            update_data.pop("is_active")
            if not update_data:
                return _serialize_organization_detail(db, org)

    if "description_short" in update_data:
        short = update_data.pop("description_short")
        if "description" not in update_data:
            update_data["description"] = short

    if "name" in update_data:
        update_data["name"] = _normalize_tag_culture(update_data.get("name"))
    if "club_display_name" in update_data:
        update_data["club_display_name"] = _normalize_tag_culture(
            update_data.get("club_display_name")
        )
    if "card_email_subject" in update_data:
        update_data["card_email_subject"] = sanitize_card_email_subject_template(
            _normalize_tag_culture(update_data.get("card_email_subject"))
        )
    if "auto_approve_signup" in update_data:
        update_data["auto_approve_signup"] = bool(update_data["auto_approve_signup"])
    if "require_membership_document" in update_data:
        update_data["require_membership_document"] = bool(
            update_data["require_membership_document"]
        )
    if "adults_only_banner_enabled" in update_data:
        update_data["adults_only_banner_enabled"] = bool(
            update_data["adults_only_banner_enabled"]
        )
    if "accounting_enabled" in update_data:
        update_data["accounting_enabled"] = bool(update_data["accounting_enabled"])
    if "communications_enabled" in update_data:
        update_data["communications_enabled"] = bool(update_data["communications_enabled"])
    if "custom_membership_types_enabled" in update_data:
        update_data["custom_membership_types_enabled"] = bool(
            update_data["custom_membership_types_enabled"]
        )

    for key, value in update_data.items():
        setattr(org, key, value)

    audit_metadata = dict(update_data)
    if "is_active" in update_data:
        audit_metadata["previous_is_active"] = previous_is_active
    audit.log_operation(
        db,
        action="org.update",
        entity_type="organization",
        entity_id=org.id,
        actor_admin_id=admin.id,
        actor_role="super_admin",
        metadata=audit_metadata,
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()
    return _serialize_organization_detail(db, org)

@router.get("/organizations/{org_id}/membership-payment-settings")
def get_organization_membership_payment_settings(
    request: Request,
    org_id: int,
    db: Session = Depends(get_db),
):
    _require_super_admin(request, db)
    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    return serialize_super_admin_membership_payment_settings(org)

@router.patch("/organizations/{org_id}/membership-payment-settings", dependencies=[Depends(_require_recent_super_admin_step_up)])
def patch_organization_membership_payment_settings(
    request: Request,
    org_id: int,
    body: PatchMembershipPaymentSettingsBody,
    db: Session = Depends(get_db),
):
    admin = _require_super_admin(request, db)
    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    provider = (body.payment_provider or "none").strip().lower()
    payment_label = (body.membership_payment_label or "").strip() or None
    currency = (body.membership_fee_currency or "EUR").strip().upper() or "EUR"
    button_label = (body.payment_button_label or "Paga con carta").strip() or "Paga con carta"
    requires_payment = bool(body.payment_required_before_card)

    if requires_payment and provider != "sumup":
        raise HTTPException(
            status_code=400,
            detail="Se il pagamento ? obbligatorio il provider deve essere SumUp.",
        )
    if requires_payment:
        org.cash_only_signup_payment = False
    if provider == "sumup":
        if not payment_label:
            raise HTTPException(status_code=400, detail="Causale pagamento obbligatoria.")
        if body.membership_fee_amount is None or body.membership_fee_amount <= 0:
            raise HTTPException(status_code=400, detail="Importo quota non valido.")
        if not currency:
            raise HTTPException(status_code=400, detail="Valuta obbligatoria.")
        if requires_payment and not org.sumup_api_key_encrypted:
            raise HTTPException(
                status_code=400,
                detail="Configura prima la API key SumUp per questa associazione.",
            )

    if provider == "none":
        org.payment_provider = "none"
        org.payment_required_before_card = False
        org.membership_payment_label = None
        org.membership_fee_amount = None
        org.membership_fee_currency = "EUR"
        org.payment_button_label = "Paga con carta"
        org.sumup_enabled = False
    else:
        org.payment_provider = "sumup"
        org.payment_required_before_card = requires_payment
        org.membership_payment_label = payment_label
        org.membership_fee_amount = body.membership_fee_amount
        org.membership_fee_currency = currency
        org.payment_button_label = button_label
        org.sumup_enabled = True

    audit.log_operation(
        db,
        action="org.membership_payment_settings.updated",
        entity_type="organization",
        entity_id=org.id,
        actor_admin_id=admin.id,
        actor_role=AdminRole.SUPER_ADMIN.value,
        metadata={
            "payment_provider": org.payment_provider,
            "payment_required_before_card": org.payment_required_before_card,
            "membership_payment_label": org.membership_payment_label,
            "membership_fee_amount": float(org.membership_fee_amount)
            if org.membership_fee_amount is not None
            else None,
            "membership_fee_currency": org.membership_fee_currency,
            "payment_button_label": org.payment_button_label,
            "sumup_enabled": org.sumup_enabled,
            "cash_only_signup_payment": bool(
                getattr(org, "cash_only_signup_payment", False)
            ),
        },
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()
    db.refresh(org)
    return serialize_super_admin_membership_payment_settings(org)

@router.post("/organizations/{org_id}/sumup-api-key", dependencies=[Depends(_require_recent_super_admin_step_up)])
def save_organization_sumup_api_key(
    request: Request,
    org_id: int,
    body: SumUpApiKeyBody,
    db: Session = Depends(get_db),
):
    admin = _require_super_admin(request, db)
    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    normalized_api_key = body.api_key.strip()
    verify_sumup_api_key(normalized_api_key)
    org.sumup_api_key_encrypted = encrypt_sumup_api_key(normalized_api_key)
    org.sumup_api_key_last4 = normalized_api_key[-4:]
    org.sumup_api_key_configured_at = utcnow_naive()

    audit.log_operation(
        db,
        action="org.sumup_api_key.saved",
        entity_type="organization",
        entity_id=org.id,
        actor_admin_id=admin.id,
        actor_role=AdminRole.SUPER_ADMIN.value,
        metadata={
            "sumup_api_key_last4": org.sumup_api_key_last4,
            "configured_at": org.sumup_api_key_configured_at.isoformat(),
        },
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()
    db.refresh(org)
    return serialize_super_admin_membership_payment_settings(org)

@router.delete("/organizations/{org_id}/sumup-api-key", dependencies=[Depends(_require_recent_super_admin_step_up)])
def delete_organization_sumup_api_key(
    request: Request,
    org_id: int,
    db: Session = Depends(get_db),
):
    admin = _require_super_admin(request, db)
    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    org.sumup_api_key_encrypted = None
    org.sumup_api_key_last4 = None
    org.sumup_api_key_configured_at = None
    org.sumup_enabled = False
    if org.payment_provider == "sumup":
        org.payment_required_before_card = False

    audit.log_operation(
        db,
        action="org.sumup_api_key.deleted",
        entity_type="organization",
        entity_id=org.id,
        actor_admin_id=admin.id,
        actor_role=AdminRole.SUPER_ADMIN.value,
        metadata={},
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()
    db.refresh(org)
    return serialize_super_admin_membership_payment_settings(org)

def _get_or_create_whatsapp_connection_for_org(db: Session, org: Organization) -> WhatsAppConnection:
    connection = (
        db.query(WhatsAppConnection)
        .filter(WhatsAppConnection.org_id == org.id)
        .first()
    )
    if connection is None:
        connection = WhatsAppConnection(
            org_id=org.id,
            instance_name=build_evolution_instance_name(org.id),
            provider=WHATSAPP_PROVIDER_GREEN_API,
            provider_api_url=settings.GREEN_API_BASE_URL,
            status="not_connected",
        )
        db.add(connection)
        db.flush()
    elif not connection.instance_name:
        connection.instance_name = build_evolution_instance_name(org.id)
    return connection

def _serialize_super_admin_whatsapp_settings(connection: WhatsAppConnection | None) -> dict[str, object]:
    payload = serialize_connection(connection)
    payload.update(
        {
            "provider_token_configured": bool(
                getattr(connection, "provider_token_encrypted", None)
            )
            if connection is not None
            else False,
            "webhook_secret_configured": bool(
                getattr(connection, "provider_webhook_secret_hash", None)
            )
            if connection is not None
            else False,
            "provider_api_url": getattr(connection, "provider_api_url", None)
            if connection is not None
            else None,
        }
    )
    return payload

@router.get("/organizations/{org_id}/whatsapp-provider-settings")
def get_organization_whatsapp_provider_settings(
    request: Request,
    org_id: int,
    db: Session = Depends(get_db),
):
    _require_super_admin(request, db)
    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    connection = (
        db.query(WhatsAppConnection)
        .filter(WhatsAppConnection.org_id == org.id)
        .first()
    )
    return _serialize_super_admin_whatsapp_settings(connection)

@router.patch("/organizations/{org_id}/whatsapp-provider-settings", dependencies=[Depends(_require_recent_super_admin_step_up)])
def patch_organization_whatsapp_provider_settings(
    request: Request,
    org_id: int,
    body: PatchWhatsAppProviderSettingsBody,
    db: Session = Depends(get_db),
):
    admin = _require_super_admin(request, db)
    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    provider = normalize_provider_name(body.provider)
    if provider not in SUPPORTED_WHATSAPP_PROVIDERS:
        raise HTTPException(status_code=400, detail="Provider WhatsApp non supportato.")

    connection = _get_or_create_whatsapp_connection_for_org(db, org)
    connection.provider = provider
    if provider == WHATSAPP_PROVIDER_GREEN_API:
        instance_id = (body.provider_instance_id or connection.provider_instance_id or "").strip()
        if not instance_id:
            raise HTTPException(status_code=400, detail="ID istanza Green API obbligatorio.")
        duplicate = (
            db.query(WhatsAppConnection)
            .filter(
                WhatsAppConnection.provider == WHATSAPP_PROVIDER_GREEN_API,
                WhatsAppConnection.provider_instance_id == instance_id,
                WhatsAppConnection.org_id != org.id,
            )
            .first()
        )
        if duplicate is not None:
            raise HTTPException(
                status_code=409,
                detail="ID istanza Green API gia configurato su un'altra associazione.",
            )
        connection.provider_instance_id = instance_id
        connection.provider_api_url = (
            (body.provider_api_url or "").strip()
            or connection.provider_api_url
            or settings.GREEN_API_BASE_URL
        )
        if body.clear_provider_token:
            connection.provider_token_encrypted = None
        if body.provider_token and body.provider_token.strip():
            connection.provider_token_encrypted = encrypt_green_api_token(body.provider_token)
        if not connection.provider_token_encrypted:
            raise HTTPException(status_code=400, detail="Token Green API obbligatorio.")
        if body.clear_webhook_secret:
            connection.provider_webhook_secret_hash = None
        if body.webhook_secret and body.webhook_secret.strip():
            connection.provider_webhook_secret_hash = hash_webhook_secret(body.webhook_secret)
    else:
        connection.provider_instance_id = None
        connection.provider_api_url = None
        if body.clear_provider_token:
            connection.provider_token_encrypted = None
        if body.clear_webhook_secret:
            connection.provider_webhook_secret_hash = None

    audit.log_operation(
        db,
        action="org.whatsapp_provider_settings.updated",
        entity_type="organization",
        entity_id=org.id,
        actor_admin_id=admin.id,
        actor_role=AdminRole.SUPER_ADMIN.value,
        metadata={
            "provider": connection.provider,
            "provider_instance_id": connection.provider_instance_id,
            "provider_api_url": connection.provider_api_url,
            "provider_token_configured": bool(connection.provider_token_encrypted),
            "webhook_secret_configured": bool(connection.provider_webhook_secret_hash),
        },
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()
    db.refresh(connection)
    return _serialize_super_admin_whatsapp_settings(connection)

@router.post("/organizations/{org_id}/whatsapp-provider-settings/state")
def refresh_organization_whatsapp_provider_state(
    request: Request,
    org_id: int,
    db: Session = Depends(get_db),
):
    _require_super_admin(request, db)
    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    connection = (
        db.query(WhatsAppConnection)
        .filter(WhatsAppConnection.org_id == org.id)
        .first()
    )
    if connection is None:
        raise HTTPException(status_code=404, detail="Connessione WhatsApp non configurata.")
    try:
        snapshot = get_provider_for_connection(connection).get_state(connection)
    except WhatsAppProviderError as exc:
        raise HTTPException(status_code=503 if exc.retryable else 400, detail=str(exc)) from exc
    apply_connection_snapshot(connection, snapshot)
    connection.last_healthcheck_at = utcnow_naive()
    db.commit()
    db.refresh(connection)
    return _serialize_super_admin_whatsapp_settings(connection)

@router.post("/organizations/{org_id}/whatsapp-provider-settings/qr")
def refresh_organization_whatsapp_provider_qr(
    request: Request,
    org_id: int,
    db: Session = Depends(get_db),
):
    _require_super_admin(request, db)
    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    connection = (
        db.query(WhatsAppConnection)
        .filter(WhatsAppConnection.org_id == org.id)
        .first()
    )
    if connection is None:
        raise HTTPException(status_code=404, detail="Connessione WhatsApp non configurata.")
    try:
        snapshot = get_provider_for_connection(connection).get_qr(connection)
    except WhatsAppProviderError as exc:
        raise HTTPException(status_code=503 if exc.retryable else 400, detail=str(exc)) from exc
    apply_connection_snapshot(connection, snapshot)
    db.commit()
    db.refresh(connection)
    return _serialize_super_admin_whatsapp_settings(connection)

@router.get("/organizations/{org_id}/numbering")
def get_organization_numbering_configuration(
    request: Request,
    org_id: int,
    db: Session = Depends(get_db),
):
    _require_super_admin(request, db)
    org = (
        db.query(Organization)
        .options(joinedload(Organization.numbering_scope))
        .filter(Organization.id == org_id)
        .first()
    )
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    return {
        "organization_id": org.id,
        "organization_name": org.name,
        **serialize_numbering_config(db, org),
    }

@router.patch("/organizations/{org_id}/numbering", dependencies=[Depends(_require_recent_super_admin_step_up)])
def patch_organization_numbering_configuration(
    request: Request,
    org_id: int,
    body: PatchOrganizationNumbering,
    db: Session = Depends(get_db),
):
    admin = _require_super_admin(request, db)
    org = (
        db.query(Organization)
        .options(joinedload(Organization.numbering_scope))
        .filter(Organization.id == org_id)
        .first()
    )
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    state_before = get_numbering_usage_state(db, org)
    old_scope = org.numbering_scope
    target_scope = get_target_scope_for_mode(
        db,
        org=org,
        numbering_mode=body.numbering_mode,
    )

    batch_backfill_count = 0
    if org.numbering_scope_id != target_scope.id:
        org.numbering_scope_id = target_scope.id

    if state_before.is_freely_editable:
        batches = (
            db.query(CardBatch)
            .filter(
                CardBatch.org_id == org.id,
                CardBatch.released_at.is_(None),
            )
            .all()
        )
        for batch in batches:
            if batch.numbering_scope_id != target_scope.id:
                batch.numbering_scope_id = target_scope.id
                batch_backfill_count += 1

    db.flush()
    db.refresh(org)

    audit.log_operation(
        db,
        action="org.numbering_scope.updated",
        entity_type="organization",
        entity_id=org.id,
        actor_admin_id=admin.id,
        actor_role="super_admin",
        metadata={
            "organization_id": org.id,
            "old_scope_id": getattr(old_scope, "id", None),
            "old_scope_name": getattr(old_scope, "name", None),
            "new_scope_id": target_scope.id,
            "new_scope_name": target_scope.name,
            "numbering_mode": body.numbering_mode,
            "is_freely_editable": state_before.is_freely_editable,
            "is_sensitive": state_before.is_sensitive,
            "batch_backfill_count": batch_backfill_count,
        },
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()
    db.refresh(org)

    return {
        "ok": True,
        "organization_id": org.id,
        "organization_name": org.name,
        "batch_backfill_count": batch_backfill_count,
        **serialize_numbering_config(db, org),
    }
