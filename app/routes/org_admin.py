import csv
import io
import json

import os
import random
import re
import secrets
from urllib.parse import urlencode
from fastapi import APIRouter, Depends, HTTPException, Request, Form, Body, Header, Query
from fastapi.responses import StreamingResponse, FileResponse, Response
from sqlalchemy import func, or_, case, and_, select, cast, String
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, defer, joinedload, selectinload
from datetime import datetime, timedelta, date
from decimal import Decimal
from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field, TypeAdapter, field_validator, model_validator

from fastapi import UploadFile, File
from starlette.concurrency import run_in_threadpool
from app.db import get_db
from app.services.enrollment_qr import build_enrollment_qr
from app.services.org_admin_navigation import safe_org_admin_next
from app.services.member_membership_correction import MembershipTypeCorrectionBody, can_correct_membership_type, correct_temporary_membership_to_annual
from app.models import (
    AdminUser,
    AdminRole,
    Booking,
    BookingEvent,
    BookingEventSeries,
    BookingEventTimeSlot,
    OrgAdminToken,
    OrgAdminSession,
    AdminMfaFactor,
    Member,
    MemberStatus,
    PaymentMethod,
    CardBatch,
    CardMovement,
    Organization,
    MemberDocument,
    MembershipPayment,
    MembershipPaymentSource,
    DocStatus,
    MemberPayment,
    OperationLog,
    Token,
    TokenType,
    SignupSource,
    Referral,
    ReferralStatus,
    AffiliationEvent,
    OrganizationSharedDocument,
    OrganizationSharedDocumentAssignment,
    OrgAdminNotification,
    AccountingCategory,
    AccountingDocument,
    AccountingFolder,
    AccountingShareLink,
    EmailCampaign,
    EmailCampaignRecipient,
    EmailBuilderAsset,
    EmailTemplate,
    Form as AssociationForm,
    FormField,
    FormSubmission,
    WhatsAppAutomation,
    Room,
    RoomTable,
    RechargeRequest,
    MemberImportBatch,
)
from app.models_affiliation import (
    AffiliationApplication,
    AffiliationApplicationStatus,
    AffiliationDocsStatus,
    AffiliationPaymentStatus,
)
from app.services.email_outbox import build_email_payload, enqueue_email
from app.services.system_email_layout import build_system_email_html
from app.services.member_access_email import build_member_access_email_html
from app.services.file_deletion import enqueue_file_deletion
from app.services.csv_safety import neutralize_csv_formula
from app.services.member_search import normalize_member_search, search_member_page
from app.services.email_sender import (
    build_sender_payload,
    resolve_email_sender,
    sanitize_email_local_part,
)
from app.services.member_sessions import issue_member_auth_token, replace_member_password
from app.services.email_campaigns import (
    ALLOWED_AUDIENCE_TYPES,
    ALLOWED_RECIPIENT_MODES,
    communication_purpose_for_template_type,
    campaign_status_counts,
    create_campaign_draft,
    deserialize_selected_member_ids,
    normalize_recipient_mode,
    normalize_selected_member_ids,
    RECIPIENT_MODE_ALL_MEMBERS,
    RECIPIENT_MODE_SELECTED_MEMBERS,
    RECIPIENT_STATUS_FAILED,
    RECIPIENT_STATUS_PROCESSING,
    RECIPIENT_STATUS_QUEUED,
    RECIPIENT_STATUS_SENT,
    resolve_audience_recipients,
    send_test_email_now,
    send_campaign,
    update_campaign_draft,
)
from app.services.communications_email_usage import calculate_org_monthly_email_usage
from app.services.email_templates import (
    AVAILABLE_TEMPLATE_VARIABLES,
    EMAIL_TEMPLATE_CHANNEL,
    EMAIL_EDITOR_STATUS_DRAFT,
    EMAIL_EDITOR_STATUS_READY,
    EMAIL_TEMPLATE_TYPE_GENERIC_NOTICE,
    EMAIL_TEMPLATE_TYPES,
    decorate_rendered_email,
    build_template_context,
    build_linked_form_url,
    normalize_email_editor_status,
    normalize_email_design,
    normalize_email_template_type,
    normalize_template_bodies,
    normalize_template_channel,
    normalize_template_scope,
    render_template_content,
)
from app.services.email_builder_assets import (
    enforce_email_builder_asset_request_size_from_headers,
    save_email_builder_asset_file,
)
from app.services.accounting import (
    accounting_document_preview_available,
    build_accounting_file_response,
    create_accounting_share_link,
    ensure_accounting_seed_data,
)
from app.services.forms import (
    ALLOWED_FORM_FIELD_TYPES,
    ALLOWED_FORM_VISIBILITY,
    apply_form_field_updates,
    apply_form_updates,
    build_unique_form_slug,
    ensure_forms_module_enabled,
    export_submissions_csv,
    FORM_SUBMISSION_STATUS_CONFIRMED,
    FORM_SUBMISSION_STATUS_PENDING,
    FORM_SUBMISSION_STATUS_REJECTED,
    get_form_for_org_admin,
    normalize_form_whatsapp_template,
    normalize_submission_status,
    normalize_form_slug,
    serialize_form,
    serialize_form_field,
    serialize_submission,
    load_form_counts,
    serialize_form_summary,
)
from app.services.form_statistics import survey_statistics
from app.services.whatsapp_automation import (
    maybe_send_form_submission_decision_whatsapp_automations,
)
from app.services.accounting_capability import accounting_share_token
from app.services.whatsapp_automations import (
    ALLOWED_WHATSAPP_PHONE_SOURCES,
    ALLOWED_WHATSAPP_RECIPIENTS,
    ALLOWED_WHATSAPP_SOURCES,
    ALLOWED_WHATSAPP_TRIGGERS,
    apply_whatsapp_automation_updates,
    serialize_whatsapp_automation,
)
from app.services.whatsapp_evolution import normalize_phone
from app.services.bookings import (
    agenda_day_payload,
    agenda_week_payload,
    agenda_period_summary,
    list_bookings,
    serialize_booking,
    update_booking_status,
)
from app.services.org_capacity import check_booking_capacity
from app.services.booking_customer_actions import mark_booking_customer_note_reviewed
from app.services.booking_rooms import (
    BOOKING_OCCUPANCY_ACTIVE_STATUSES,
    apply_room_table_updates,
    apply_room_updates,
    get_room_for_org_admin,
    get_room_table_for_org_admin,
    list_room_tables_for_org_admin,
    list_room_summaries,
    resolve_assignment_targets,
    room_map_payload,
    serialize_room,
    serialize_room_table,
    update_table_positions,
    validate_booking_assignment,
)
from app.services.card_allocation import release_card_number
from app.services.apple_wallet import apple_wallet_branding_defaults
from app.services.card_design import (
    card_artwork_style,
    organization_card_style,
    resolve_card_design_variant,
    standard_card_design_variant,
)
from app.services.google_wallet import google_wallet_branding
from app.services.card_availability import CardBatchAvailability, card_batch_availability, card_lot_status
from app.services.annual_memberships import as_rome_datetime
from app.services.card_lot_lifecycle import effective_issuance_year, is_closed_by_year
from app.services.sqlite_card_allocation_guard import (
    sqlite_card_allocation_request_guard,
)
from app.services.card_inventory import compute_org_card_stock
from app.services.member_imports import (
    MAX_IMPORT_BYTES,
    MemberImportError,
    commit_member_import,
    member_import_template,
    parse_member_import,
    rollback_member_import,
    serialize_import_batch,
)
from app.services.member_exports import (
    MEMBER_EXPORT_HEADERS,
    build_members_workbook,
    iter_members_csv,
    member_export_values,
)
from app.services.card_lot_registry import format_card_number
from app.services.card_identity import card_namespace, card_number_label, card_number_for_render
from app.services.card_replenishments import (
    create_portal_replenishment_request,
    load_replenishment_request,
    replenishment_capability,
    replenishment_summary,
    serialize_replenishment_request,
)
from app.services.card_pdf import generate_card_pdf_bytes
from app.services.card_verification import build_card_verification_token
from app.services.fiscal_code import validate_fiscal_code
from app.utils import (
    PermanentEmailDeliveryError,
    RetryableEmailDeliveryError,
    generate_token,
    hash_token,
    send_email_via_transport_low_level,
)
from app.services.municipalities import (
    get_municipality_by_code,
    normalize_municipality_text,
)
from app.services.member_filters import build_org_member_query, member_expiring_filters, member_review_filters
from app.services.member_activity import (
    member_expired_filters,
    get_member_lifecycle_status,
    is_member_active,
    member_active_filters,
)
from app.services.member_membership import (
    membership_datetime_iso,
    MEMBERSHIP_TYPE_ANNUAL,
    MEMBERSHIP_TYPE_TEMPORARY,
    apply_membership_defaults,
    membership_amount_to_float,
    membership_type_label,
    normalize_membership_type,
    normalize_temporary_duration_unit,
    organization_allows_custom_membership_types,
    organization_membership_fee_amount,
    resolve_member_membership_type,
    resolve_member_valid_from,
    resolve_member_valid_until,
    resolve_temporary_duration,
    serialize_membership_configuration,
    quantize_membership_amount,
)
from app.services.member_card_delivery import (
    maybe_send_member_card_ready_email,
    queue_member_card_email,
)
from app.services.member_document_correction import (
    enqueue_document_rejection_email,
    notify_member_about_document_rejection,
    resend_document_correction_email,
)
from app.services.membership_payments import (
    PAID_MEMBERSHIP_STATUSES,
    apply_manual_membership_payment,
    create_legacy_manual_member_payment,
    maybe_fulfill_member_card,
    normalize_membership_payment_reason,
    organization_requires_membership_payment,
    payment_status_is_paid,
)
from app.services.org_branding import (
    resolve_card_logo_disk_path,
    resolve_card_logo_url,
    resolve_club_display_name,
    resolve_wallet_title_override,
)
from app.services.org_admin_sessions import (
    clear_org_admin_session_cookie,
    create_org_admin_persistent_session,
    get_current_org_admin_from_request,
    org_admin_access_conditions,
    resolve_org_admin_session,
    revoke_current_org_admin_persistent_session,
    serialize_org_admin_session,
    set_org_admin_session_cookie,
)
from app.services import org_admin_mfa_enrollment
from app.services.affiliate_communications import record_communication_read
from app.services.super_admin_auth import (
    active_totp_factor,
    build_provisioning_uri,
    consume_recovery_code,
    count_remaining_recovery_codes,
    ensure_pending_totp_factor,
    generate_recovery_codes,
    issue_auth_challenge,
    load_auth_challenge,
    provisioning_qr_data_uri,
    record_challenge_failure,
    verify_factor_code,
)
from app.services.audit_registry import audit_events_csv, list_audit_events
from app.services.statute_upload import (
    enforce_statute_request_size_from_headers,
    save_statute_pdf,
)
from app.services.wallet_asset_upload import (
    enforce_wallet_asset_request_size_from_headers,
    save_wallet_hero_image_file,
    save_wallet_logo_file,
)
from app.services.whatsapp_provider import whatsapp_feature_enabled
from app.config import settings
from app.log_redaction import hash_identifier, redact_for_log, redact_url
from app.middleware import get_client_ip
from app.services.security_rate_limits import (
    enforce_auth_rate_limit,
    enforce_org_admin_mfa_setup_rate_limit,
)
from app import audit
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/org-admin")

auth_router = APIRouter(prefix="/auth")

_ORG_SHARED_DOCUMENT_KINDS = {"general", "accounting"}
_EMAIL_STR_ADAPTER = TypeAdapter(EmailStr)
_ORG_ADMIN_LOGIN_MFA_PURPOSE = "org_admin_login"


class OrgAdminMfaVerifyBody(BaseModel):
    challenge: str = Field(min_length=20, max_length=512)
    code: str = Field(min_length=4, max_length=64)
    use_recovery_code: bool = False
    next: str | None = Field(default=None, max_length=2048)


class OrgAdminMfaCodeBody(BaseModel):
    code: str = Field(min_length=4, max_length=64)
    use_recovery_code: bool = False


class OrgAdminMfaSetupEmailCodeBody(BaseModel):
    code: str = Field(min_length=6, max_length=12)


class CreateCardReplenishmentBody(BaseModel):
    requested_cards: int = Field(ge=1, le=5000)
    requested_year: int | None = None
    notes: str | None = Field(default=None, max_length=1000)


@router.get("/audit-events")
def get_org_admin_audit_events(
    request: Request,
    cursor: int | None = Query(default=None, ge=1),
    limit: int = Query(default=50, ge=1, le=100),
    category: str | None = Query(default=None, max_length=64),
    action: str | None = Query(default=None, max_length=160),
    outcome: Literal["success", "failure", "blocked", "warning"] | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    q: str | None = Query(default=None, max_length=120),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin or admin.org_id is None:
        raise HTTPException(status_code=401, detail="Non autenticato")
    return list_audit_events(
        db,
        org_id=admin.org_id,
        viewer=admin,
        cursor=cursor,
        limit=limit,
        category=category,
        action=action,
        outcome=outcome,
        date_from=date_from,
        date_to=date_to,
        search=q,
    )


@router.get("/audit-events/export.csv")
def export_org_admin_audit_events(
    request: Request,
    category: str | None = Query(default=None, max_length=64),
    action: str | None = Query(default=None, max_length=160),
    outcome: Literal["success", "failure", "blocked", "warning"] | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    q: str | None = Query(default=None, max_length=120),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin or admin.org_id is None:
        raise HTTPException(status_code=401, detail="Non autenticato")
    output = audit_events_csv(
        db,
        org_id=admin.org_id,
        category=category,
        action=action,
        outcome=outcome,
        date_from=date_from,
        date_to=date_to,
        search=q,
    )
    return StreamingResponse(
        output,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=registro-attivita.csv"},
    )


def _get_current_org_admin(request: Request, db: Session):
    """Resolve the Org Admin session independently of any Super Admin login."""
    return get_current_org_admin_from_request(request, db)


def _consume_all_pending_org_admin_login_tokens(
    db: Session,
    admin_id: int,
) -> datetime:
    """Consume both the link and code, plus any older outstanding login email."""
    consumed_at = datetime.utcnow()
    (
        db.query(OrgAdminToken)
        .filter(
            OrgAdminToken.admin_id == admin_id,
            OrgAdminToken.used_at.is_(None),
        )
        .update(
            {OrgAdminToken.used_at: consumed_at},
            synchronize_session=False,
        )
    )
    return consumed_at


def _begin_org_admin_login_after_first_factor(
    db: Session,
    admin: AdminUser,
) -> str | None:
    _consume_all_pending_org_admin_login_tokens(db, admin.id)
    if active_totp_factor(db, admin.id) is None:
        return None
    return issue_auth_challenge(db, admin.id, _ORG_ADMIN_LOGIN_MFA_PURPOSE)


def _require_org_admin_authentication(request: Request, db: Session):
    authenticated = resolve_org_admin_session(request, db)
    if authenticated is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return authenticated


def _verify_org_admin_mfa_or_recovery(
    db: Session,
    admin_id: int,
    factor: AdminMfaFactor,
    code: str,
    *,
    use_recovery_code: bool,
) -> bool:
    if use_recovery_code:
        return consume_recovery_code(db, admin_id, code)
    return verify_factor_code(db, factor, code)


def _hash_email_for_log(email: str | None) -> str:
    return hash_identifier(email)


def _normalize_login_email(email: str | None) -> str:
    return (email or "").strip().lower()


def _normalize_org_admin_login_code(code: str | None) -> str:
    return re.sub(r"\D+", "", code or "")[:6]


def _mask_org_admin_email(email: str) -> str:
    local_part, separator, domain = (email or "").strip().partition("@")
    if not separator or not local_part or not domain:
        return "email dell'account"
    visible = local_part[:2] if len(local_part) > 2 else local_part[:1]
    return f"{visible}{'*' * max(2, len(local_part) - len(visible))}@{domain}"


def _org_admin_login_code_token(email: str, code: str) -> str:
    return f"org-admin-login-code:{_normalize_login_email(email)}:{_normalize_org_admin_login_code(code)}"


def _generate_org_admin_login_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def _resolve_org_admin_magic_link_candidate(
    db: Session, normalized_email: str
) -> tuple[AdminUser | None, str, list[AdminUser]]:
    if not normalized_email:
        return None, "empty_email", []

    candidate_rows = (
        db.query(AdminUser, and_(*org_admin_access_conditions()).label("access_allowed"))
        .filter(
            func.lower(func.trim(AdminUser.email)) == normalized_email,
            AdminUser.role == AdminRole.ORG_ADMIN,
        )
        .order_by(AdminUser.id.desc())
        .all()
    )
    if not candidate_rows:
        return None, "admin_not_found", []

    candidates = [candidate for candidate, _ in candidate_rows]
    for candidate, access_allowed in candidate_rows:
        if access_allowed:
            return candidate, "ok", candidates

    if any(candidate.deleted_at is not None for candidate in candidates):
        return None, "admin_deleted", candidates
    if any(candidate.org_id is None for candidate in candidates):
        return None, "admin_missing_org", candidates
    if any(not candidate.is_active for candidate in candidates):
        return None, "admin_inactive", candidates
    return None, "organization_not_active", candidates


ACCESS_EMAIL_THROTTLE_MINUTES = 10
_ALLOWED_MEMBER_PAYMENT_METHODS = {
    PaymentMethod.CASH.value,
    PaymentMethod.BONIFICO.value,
}

REFERRAL_REWARD_OPTIONS = [
    {
        "code": "discount_10_next_year",
        "title": "10% di sconto sulla prossima affiliazione annuale",
        "description": "Sconto economico applicato al rinnovo dell'anno successivo.",
        "delivery_timing": "Applicazione automatica sulla prossima fattura annuale.",
        "weight": 34,
    },
    {
        "code": "cards_50_bonus",
        "title": "50 tessere digitali gratuite",
        "description": "Credito extra per emettere 50 tessere aggiuntive ai soci.",
        "delivery_timing": "Accredito operativo entro 10 giorni lavorativi.",
        "weight": 28,
    },
    {
        "code": "cards_100_bonus",
        "title": "100 tessere digitali gratuite",
        "description": "Pacchetto premium di 100 tessere digitali aggiuntive.",
        "delivery_timing": "Accredito operativo entro 15 giorni lavorativi.",
        "weight": 14,
    },
    {
        "code": "onboarding_premium",
        "title": "Onboarding premium segreteria (60 minuti)",
        "description": "Sessione dedicata con team ASSONAM su processi e best practice.",
        "delivery_timing": "Pianificazione call entro 30 giorni dalla conferma.",
        "weight": 14,
    },
    {
        "code": "communication_bundle",
        "title": "Pacchetto comunicazione soci",
        "description": "Template email/social per promuovere iscrizioni e rinnovi.",
        "delivery_timing": "Invio materiali entro 7 giorni lavorativi.",
        "weight": 10,
    },
]


def _normalize_tag_culture(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    return value.replace("T.A.G.", "TAG")


def _normalize_optional_text(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


def _validate_optional_email(value: Optional[str], *, field_name: str) -> Optional[str]:
    normalized = _normalize_optional_text(value)
    if normalized is None:
        return None
    try:
        return str(_EMAIL_STR_ADAPTER.validate_python(normalized))
    except Exception as exc:
        raise HTTPException(
            status_code=422,
            detail=f"{field_name} non valida.",
        ) from exc


def _parse_optional_birth_date(value: Optional[str | date]) -> Optional[date]:
    if value is None or isinstance(value, date):
        return value
    cleaned = value.strip()
    if not cleaned:
        return None
    try:
        return date.fromisoformat(cleaned)
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail="Data di nascita non valida.",
        ) from exc


def _normalize_member_identity_document_fields(
    *, birth_place: Optional[str], birth_place_code: Optional[str]
) -> tuple[Optional[str], Optional[str]]:
    normalized_name = normalize_municipality_text(birth_place)
    normalized_code = (birth_place_code or "").strip().upper() or None

    if normalized_name is None and normalized_code is None:
        return None, None
    if normalized_name is None or normalized_code is None:
        raise HTTPException(
            status_code=422,
            detail="Comune di nascita non valido. Seleziona un comune valido dall'elenco.",
        )

    municipality = get_municipality_by_code(normalized_code)
    if municipality is None:
        raise HTTPException(
            status_code=422,
            detail="Comune di nascita non valido. Seleziona un comune valido dall'elenco.",
        )
    if normalize_municipality_text(municipality["name"]) != normalized_name:
        raise HTTPException(
            status_code=422,
            detail="Comune di nascita non valido. Seleziona un comune valido dall'elenco.",
        )

    return municipality["name"], municipality["code"]


def _resolve_org_logo_disk_path(org: Organization | None) -> str | None:
    return resolve_card_logo_disk_path(org)


def _resolve_assonam_disk_path() -> str | None:
    static_dir = (settings.FRONTEND_STATIC_DIR or "").strip()
    if static_dir:
        candidate = os.path.join(static_dir, "logo-transparent.png")
        return candidate if os.path.exists(candidate) else None
    candidate = os.path.normpath(
        os.path.join(
            os.path.dirname(__file__),
            "..",
            "..",
            "frontend",
            "public",
            "logo-transparent.png",
        )
    )
    return candidate if os.path.exists(candidate) else None


def _serialize_card_style(org: Organization) -> dict[str, object]:
    style = {
        "primary_color": "#5A001F",
        "secondary_color": "#2A0010",
        "accent_color": "#D4B45C",
        "text_color": "#FFFFFF",
        "muted_text_color": "#F5D66D",
        "font_family": "classic",
        "surface_pattern": "geometric",
        "logo_mode": "watermark",
        "logo_position": "top-right",
        "logo_opacity": 0.18,
        "logo_blend": "normal",
        "remove_logo_background": False,
        "back_title": "Verifica tessera",
        "back_body": "",
        "back_show_member": True,
    }
    style.update(card_artwork_style(organization_card_style(org), standard_card_design_variant(org, 2027)) or {})
    return style


def _remove_light_logo_background_from_disk(path: str) -> None:
    try:
        from PIL import Image, ImageChops

        with Image.open(path) as image:
            rgba = image.convert("RGBA")
            red, green, blue, alpha = rgba.split()
            light_red = red.point(lambda value: 255 if value > 232 else 0)
            light_green = green.point(lambda value: 255 if value > 232 else 0)
            light_blue = blue.point(lambda value: 255 if value > 232 else 0)
            visible = alpha.point(lambda value: 255 if value > 0 else 0)
            light_mask = ImageChops.darker(
                ImageChops.darker(light_red, light_green),
                ImageChops.darker(light_blue, visible),
            )
            rgba.putalpha(ImageChops.subtract(alpha, light_mask))
            rgba.save(path, format="PNG")
    except Exception:
        logger.exception("Unable to remove light background from card logo path=%s", path)


def _member_card_pdf_bytes(member: Member, request: Request) -> bytes:
    if member.card_no is None or member.card_year is None:
        raise HTTPException(
            status_code=409,
            detail="Tessera non disponibile per questo socio.",
        )

    token = build_card_verification_token(
        member_id=member.id,
        org_id=member.org_id,
        card_number=member.card_no,
        card_year=member.card_year,
        card_namespace=card_namespace(member),
    )
    backend_base = (settings.BASE_URL or "").strip().rstrip("/") or str(request.base_url).rstrip("/")
    verification_url = f"{backend_base}/api/cards/verify/{token}"
    organization = member.organization
    if organization is None:
        raise HTTPException(status_code=404, detail="Associazione non trovata.")

    try:
        return generate_card_pdf_bytes(
            member_full_name=f"{(member.first_name or '').strip()} {(member.last_name or '').strip()}".strip() or "Socio",
            organization_name=organization.name or "ASSONAM",
            club_display_name=resolve_club_display_name(organization) or organization.name or "ASSONAM",
            organization_slug=organization.slug,
            card_number=card_number_for_render(member),
            card_year=member.card_year,
            card_status="attiva" if is_member_active(member, now=datetime.utcnow()) else "non_attiva",
            verification_url=verification_url,
            org_logo_path=_resolve_org_logo_disk_path(organization),
            assonam_logo_path=_resolve_assonam_disk_path(),
            membership_type_label=membership_type_label(
                resolve_member_membership_type(member)
            ),
            valid_until_text=(
                resolve_member_valid_until(member).strftime("%d/%m/%Y %H:%M")
                if resolve_member_valid_until(member)
                else None
            ),
            card_style=organization_card_style(organization),
            design_variant=resolve_card_design_variant(member, organization),
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Member card PDF generation failed for member_id=%s", member.id)
        raise HTTPException(
            status_code=500,
            detail="Errore generazione PDF tessera.",
        ) from exc


def _normalize_org_communications_update(
    update_data: dict[str, object],
) -> dict[str, object]:
    normalized = dict(update_data)

    if "sender_email_local_part" in normalized:
        raw_local_part = _normalize_optional_text(
            normalized.get("sender_email_local_part")  # type: ignore[arg-type]
        )
        normalized["sender_email_local_part"] = (
            sanitize_email_local_part(raw_local_part) if raw_local_part else None
        )

    if "email_from_name_override" in normalized:
        raw_override = _normalize_optional_text(
            normalized.get("email_from_name_override")  # type: ignore[arg-type]
        )
        normalized["email_from_name_override"] = (
            _normalize_tag_culture(raw_override) if raw_override else None
        )

    if "reply_to_email" in normalized:
        normalized["reply_to_email"] = _validate_optional_email(
            normalized.get("reply_to_email"),  # type: ignore[arg-type]
            field_name="reply_to_email",
        )

    if "booking_whatsapp_reminder_hours_before" in normalized:
        try:
            hours_before = int(normalized.get("booking_whatsapp_reminder_hours_before") or 24)
        except Exception:
            hours_before = 24
        normalized["booking_whatsapp_reminder_hours_before"] = min(max(hours_before, 1), 336)

    if "booking_whatsapp_reminder_template" in normalized:
        normalized["booking_whatsapp_reminder_template"] = _normalize_optional_text(
            normalized.get("booking_whatsapp_reminder_template")  # type: ignore[arg-type]
        )

    return normalized


COMMUNICATIONS_MODULE_LOCKED_MESSAGE = (
    "Modulo Comunicazioni non attivo. Contatta ASSONAM per abilitarlo."
)


def _require_active_communications_module(org: Organization) -> None:
    if not bool(org.communications_enabled):
        raise HTTPException(
            status_code=403,
            detail=COMMUNICATIONS_MODULE_LOCKED_MESSAGE,
        )


def _serialize_communications_sender(sender) -> dict[str, object]:
    return {
        "from_name": sender.from_name,
        "from_email": sender.from_email,
        "from_header": sender.from_header,
        "reply_to": sender.reply_to,
        "selected_mode": sender.selected_mode,
        "fallback_used": sender.fallback_used,
    }


def _serialize_org_admin_communications_settings(
    org: Organization,
) -> dict[str, object]:
    system_sender = resolve_email_sender(mode="system")
    association_sender = resolve_email_sender(mode="association", association=org)
    whatsapp_enabled = whatsapp_feature_enabled()
    return {
        "communications_enabled": bool(org.communications_enabled),
        "whatsapp_enabled": whatsapp_enabled,
        "whatsapp_provider": settings.WHATSAPP_PROVIDER,
        "whatsapp_evolution_enabled": whatsapp_enabled,
        "sender_email_local_part": org.sender_email_local_part,
        "email_from_name_override": org.email_from_name_override,
        "reply_to_email": org.reply_to_email,
        "booking_whatsapp_reminder_enabled": bool(getattr(org, "booking_whatsapp_reminder_enabled", False)),
        "booking_whatsapp_reminder_hours_before": int(
            getattr(org, "booking_whatsapp_reminder_hours_before", 24) or 24
        ),
        "booking_whatsapp_reminder_template": getattr(org, "booking_whatsapp_reminder_template", None),
        "mail_from_domain": (settings.MAIL_FROM_DOMAIN or "").strip().lower() or None,
        "system_email_sender": _serialize_communications_sender(system_sender),
        "association_email_sender": _serialize_communications_sender(association_sender),
    }


def _serialize_org_admin_organization(
    request: Request,
    org: Organization,
) -> dict[str, object]:
    base_url = str(request.base_url).rstrip("/")
    design_variant = standard_card_design_variant(org, 2027)
    google_default = google_wallet_branding(
        org, backend_base_url=base_url, design_variant=design_variant, include_overrides=False,
    )
    google_effective = google_wallet_branding(
        org, backend_base_url=base_url, design_variant=design_variant,
    )
    communications_settings = _serialize_org_admin_communications_settings(org)
    return {
        "id": org.id,
        "name": org.name,
        "slug": org.slug,
        "description": org.description,
        "address_line1": org.address_line1,
        "address_line2": org.address_line2,
        "city": org.city,
        "province": org.province,
        "postal_code": org.postal_code,
        "country": org.country,
        "email": org.email,
        "phone": org.phone,
        "website": org.website,
        "max_capacity": org.max_capacity,
        "logo_url": f"/api/organizations/{org.slug}/logo" if org.logo_path else None,
        "card_logo_url": resolve_card_logo_url(org),
        "statute_version": org.statute_version,
        "statute_updated_at": org.statute_updated_at,
        "statute_url": f"/api/organizations/{org.slug}/statute"
        if org.statute_pdf_path
        else None,
        "has_statute": bool(org.statute_pdf_path),
        "wallet_bg_color": org.wallet_bg_color,
        "wallet_logo_url": org.wallet_logo_url,
        "wallet_hero_image_url": org.wallet_hero_image_url,
        "wallet_title_override": org.wallet_title_override,
        "wallet_is_test_prefix": bool(org.wallet_is_test_prefix),
        "apple_wallet_background_color": org.apple_wallet_background_color,
        "apple_wallet_foreground_color": org.apple_wallet_foreground_color,
        "apple_wallet_label_color": org.apple_wallet_label_color,
        "apple_wallet_title": org.apple_wallet_title,
        "accounting_enabled": bool(org.accounting_enabled),
        "communications_enabled": communications_settings["communications_enabled"],
        "sender_email_local_part": communications_settings["sender_email_local_part"],
        "email_from_name_override": communications_settings["email_from_name_override"],
        "reply_to_email": communications_settings["reply_to_email"],
        "booking_whatsapp_reminder_enabled": communications_settings[
            "booking_whatsapp_reminder_enabled"
        ],
        "booking_whatsapp_reminder_hours_before": communications_settings[
            "booking_whatsapp_reminder_hours_before"
        ],
        "booking_whatsapp_reminder_template": communications_settings[
            "booking_whatsapp_reminder_template"
        ],
        "mail_from_domain": communications_settings["mail_from_domain"],
        "wallet_effective_bg_color": google_effective["background_color"],
        "wallet_effective_logo_url": google_effective["logo_url"],
        "wallet_effective_hero_image_url": google_effective["hero_image_url"],
        "wallet_effective_title_override": resolve_wallet_title_override(org),
        "wallet_branding_preview": {
            "source": design_variant or "organization",
            "apple": {
                **apple_wallet_branding_defaults(org, design_variant=design_variant),
                "assonam_logo_url": google_default["assonam_logo_url"],
                "club_logo_url": google_default["club_logo_url"],
            },
            "google": google_default,
        },
        "system_email_sender": communications_settings["system_email_sender"],
        "association_email_sender": communications_settings["association_email_sender"],
        "membership_config": serialize_membership_configuration(org),
    }


def _serialize_org_membership_settings(org: Organization) -> dict[str, object]:
    duration_value, duration_unit = resolve_temporary_duration(org)
    return {
        "custom_membership_types_enabled": organization_allows_custom_membership_types(org),
        "membership_fee_amount": membership_amount_to_float(org.membership_fee_amount),
        "temporary_membership_fee_amount": membership_amount_to_float(
            getattr(org, "temporary_membership_fee_amount", None)
        ),
        "membership_fee_currency": getattr(org, "membership_fee_currency", "EUR"),
        "temporary_membership_duration_value": duration_value,
        "temporary_membership_duration_unit": duration_unit,
        "cash_only_signup_payment": bool(
            getattr(org, "cash_only_signup_payment", False)
        ),
        "online_payment_required": organization_requires_membership_payment(org),
        "card_logo_url": (
            resolve_card_logo_url(org)
            if (getattr(org, "slug", "") or "").strip().lower() in {"oasi-2", "golden-age-club"}
            else getattr(org, "card_logo_url", None)
        ),
        "card_style": _serialize_card_style(org),
        "standard_card_design_variant": standard_card_design_variant(org, 2027),
        "card_style_locked": (getattr(org, "slug", "") or "").strip().lower() in {"oasi-2", "golden-age-club"},
    }


def _serialize_org_shared_document(
    document: OrganizationSharedDocument,
) -> dict[str, object]:
    return {
        "id": document.id,
        "title": document.title,
        "description": document.description,
        "kind": document.kind,
        "created_at": document.created_at.isoformat() if document.created_at else None,
        "original_filename": document.original_filename,
        "mime_type": document.mime_type,
        "size_bytes": document.size_bytes,
        "download_url": f"/api/org-admin/shared-documents/{document.id}/download",
    }


def _serialize_org_admin_accounting_share_link(
    request: Request,
    link: AccountingShareLink,
) -> dict[str, object]:
    base_url = str(request.base_url).rstrip("/")
    return {
        "id": link.id,
        "url": f"{base_url}/api/public/accounting-share/{accounting_share_token(link)}",
        "expires_at": link.expires_at.isoformat() if link.expires_at else None,
        "revoked_at": link.revoked_at.isoformat() if link.revoked_at else None,
        "created_at": link.created_at.isoformat() if link.created_at else None,
    }


def _serialize_org_admin_accounting_document(
    request: Request,
    document: AccountingDocument,
) -> dict[str, object]:
    preview_available = accounting_document_preview_available(document)
    active_share_links = [
        link
        for link in sorted(
            document.share_links or [],
            key=lambda item: (item.created_at or datetime.min),
            reverse=True,
        )
        if link.revoked_at is None
        and (link.expires_at is None or link.expires_at > datetime.utcnow())
    ]
    return {
        "id": document.id,
        "title": document.title,
        "description": document.description,
        "created_at": document.created_at.isoformat() if document.created_at else None,
        "updated_at": document.updated_at.isoformat() if document.updated_at else None,
        "original_filename": document.original_filename,
        "mime_type": document.mime_type,
        "file_size": document.file_size,
        "preview_enabled": bool(document.preview_enabled),
        "preview_available": preview_available,
        "is_share_enabled": bool(document.is_share_enabled),
        "folder": (
            {
                "id": document.folder.id,
                "name": document.folder.name,
                "slug": document.folder.slug,
                "year": document.folder.year,
                "sort_order": document.folder.sort_order,
            }
            if document.folder is not None
            else None
        ),
        "category": (
            {
                "id": document.category.id,
                "code": document.category.code,
                "name": document.category.name,
                "is_system": bool(document.category.is_system),
                "sort_order": document.category.sort_order,
            }
            if document.category is not None
            else None
        ),
        "download_url": f"/api/org-admin/accounting/documents/{document.id}/download",
        "preview_url": f"/api/org-admin/accounting/documents/{document.id}/preview"
        if preview_available
        else None,
        "open_url": (
            f"/api/org-admin/accounting/documents/{document.id}/preview"
            if preview_available
            else f"/api/org-admin/accounting/documents/{document.id}/download"
        ),
        "share_links": [
            _serialize_org_admin_accounting_share_link(request, link)
            for link in active_share_links
        ],
    }


def _get_org_admin_accounting_document_or_404(
    db: Session,
    *,
    admin: AdminUser,
    document_id: int,
) -> AccountingDocument:
    document = (
        db.query(AccountingDocument)
        .options(
            joinedload(AccountingDocument.folder),
            joinedload(AccountingDocument.category),
            joinedload(AccountingDocument.share_links),
        )
        .filter(
            AccountingDocument.id == document_id,
            AccountingDocument.org_id == admin.org_id,
        )
        .first()
    )
    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Documento contabile non trovato.",
        )
    if (
        document.folder is None
        or not bool(document.folder.is_active)
        or document.category is None
        or not bool(document.category.is_active)
    ):
        raise HTTPException(
            status_code=404,
            detail="Documento contabile non disponibile.",
        )
    return document


class CreateAccountingShareLinkBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expires_in_days: Optional[int] = Field(default=None, ge=1, le=365)


def _serialize_org_admin_notification(
    notification: OrgAdminNotification,
) -> dict[str, object]:
    return {
        "id": notification.id,
        "type": notification.type,
        "title": notification.title,
        "body": notification.body,
        "href": notification.href,
        "is_read": bool(notification.is_read),
        "created_at": notification.created_at.isoformat()
        if notification.created_at
        else None,
        "read_at": notification.read_at.isoformat() if notification.read_at else None,
    }


def _campaign_recipient_stats(
    db: Session,
    association_id: int,
    campaign_ids: list[int],
) -> dict[int, tuple[int, dict[str, int]]]:
    """Aggregate recipient totals and delivery states without loading rows."""
    empty_counts = {
        RECIPIENT_STATUS_QUEUED: 0,
        RECIPIENT_STATUS_PROCESSING: 0,
        RECIPIENT_STATUS_SENT: 0,
        RECIPIENT_STATUS_FAILED: 0,
    }
    result = {campaign_id: [0, dict(empty_counts)] for campaign_id in campaign_ids}
    if not campaign_ids:
        return {}
    rows = (
        db.query(
            EmailCampaignRecipient.campaign_id,
            EmailCampaignRecipient.delivery_status,
            func.count(EmailCampaignRecipient.id),
        )
        .filter(
            EmailCampaignRecipient.association_id == association_id,
            EmailCampaignRecipient.campaign_id.in_(campaign_ids),
        )
        .group_by(EmailCampaignRecipient.campaign_id, EmailCampaignRecipient.delivery_status)
        .all()
    )
    for campaign_id, delivery_status, count in rows:
        total_and_counts = result.get(campaign_id)
        if total_and_counts is None:
            continue
        total_and_counts[0] += int(count or 0)
        normalized = (delivery_status or "").strip().lower()
        if normalized in total_and_counts[1]:
            total_and_counts[1][normalized] += int(count or 0)
    return {
        campaign_id: (total_and_counts[0], total_and_counts[1])
        for campaign_id, total_and_counts in result.items()
    }


def _serialize_email_campaign(
    campaign: EmailCampaign,
    *,
    include_body: bool = False,
    recipient_count: int | None = None,
    recipient_status_counts: dict[str, int] | None = None,
) -> dict[str, object]:
    if recipient_count is None or recipient_status_counts is None:
        recipients = list(campaign.recipients or [])
        if recipient_count is None:
            recipient_count = len(recipients)
        if recipient_status_counts is None:
            recipient_status_counts = campaign_status_counts(recipients)
    recipient_mode = normalize_recipient_mode(
        getattr(campaign, "recipient_mode", None) or RECIPIENT_MODE_ALL_MEMBERS
    )
    selected_member_ids = deserialize_selected_member_ids(
        getattr(campaign, "selected_member_ids_json", None)
    )
    selected_member_count = len(selected_member_ids)
    target_summary = (
        f"{selected_member_count} socio selezionato"
        if selected_member_count == 1
        else f"{selected_member_count} soci selezionati"
    ) if recipient_mode == RECIPIENT_MODE_SELECTED_MEMBERS else (
        "Tutti i soci"
    )
    payload = {
        "id": campaign.id,
        "association_id": campaign.association_id,
        "name": campaign.name,
        "source_template_id": getattr(campaign, "source_template_id", None),
        "template_type": normalize_email_template_type(
            getattr(campaign, "template_type", None)
            or getattr(getattr(campaign, "source_template", None), "template_type", None)
            or EMAIL_TEMPLATE_TYPE_GENERIC_NOTICE
        ),
        "communication_purpose": communication_purpose_for_template_type(
            getattr(campaign, "template_type", None)
            or getattr(getattr(campaign, "source_template", None), "template_type", None)
            or EMAIL_TEMPLATE_TYPE_GENERIC_NOTICE
        ),
        "subject": campaign.subject,
        "audience_type": campaign.audience_type,
        "recipient_mode": recipient_mode,
        "selected_member_ids": selected_member_ids,
        "selected_member_count": selected_member_count,
        "target_summary": target_summary,
        "status": campaign.status,
        "editor_status": normalize_email_editor_status(
            getattr(campaign, "editor_status", None) or EMAIL_EDITOR_STATUS_DRAFT
        ),
        "created_at": campaign.created_at.isoformat() if campaign.created_at else None,
        "scheduled_at": campaign.scheduled_at.isoformat() if campaign.scheduled_at else None,
        "sent_at": campaign.sent_at.isoformat() if campaign.sent_at else None,
        "recipient_count": recipient_count,
        "planned_recipient_count": recipient_count or selected_member_count,
        "recipient_status_counts": recipient_status_counts,
        "design": normalize_email_design(getattr(campaign, "design_json", None)),
        "linked_form_id": getattr(campaign, "linked_form_id", None),
        "linked_form": _serialize_form_summary(getattr(campaign, "linked_form", None)),
        "source_template": _serialize_email_template(getattr(campaign, "source_template", None))
        if getattr(campaign, "source_template", None) is not None
        else None,
        "created_by": (
            {
                "id": campaign.created_by_user.id,
                "email": campaign.created_by_user.email,
            }
            if campaign.created_by_user is not None
            else None
        ),
    }
    if include_body:
        payload["body_html"] = campaign.body_html
        payload["body_text"] = campaign.body_text
        payload["grapesjs_project_json"] = getattr(campaign, "grapesjs_project_json", None)
        payload["mjml_source"] = getattr(campaign, "mjml_source", None)
        payload["compiled_html"] = getattr(campaign, "compiled_html", None)
    return payload


def _serialize_email_campaign_recipient(
    recipient: EmailCampaignRecipient,
) -> dict[str, object]:
    return {
        "id": recipient.id,
        "campaign_id": recipient.campaign_id,
        "association_id": recipient.association_id,
        "user_id": recipient.user_id,
        "recipient_email": recipient.recipient_email,
        "recipient_name": recipient.recipient_name,
        "provider_message_id": recipient.provider_message_id,
        "delivery_status": recipient.delivery_status,
        "error_message": recipient.error_message,
        "created_at": recipient.created_at.isoformat() if recipient.created_at else None,
        "sent_at": recipient.sent_at.isoformat() if recipient.sent_at else None,
    }


def _serialize_email_template(
    template: EmailTemplate | None,
    *,
    include_body: bool = False,
) -> dict[str, object] | None:
    if template is None:
        return None
    payload = {
        "id": template.id,
        "association_id": template.association_id,
        "is_system": bool(template.is_system),
        "name": template.name,
        "category": template.category,
        "template_type": normalize_email_template_type(
            getattr(template, "template_type", None)
            or getattr(template, "category", None)
            or EMAIL_TEMPLATE_TYPE_GENERIC_NOTICE
        ),
        "subject": template.subject,
        "channel": template.channel,
        "is_active": bool(template.is_active),
        "editor_status": normalize_email_editor_status(
            getattr(template, "editor_status", None) or EMAIL_EDITOR_STATUS_DRAFT
        ),
        "created_by_user_id": template.created_by_user_id,
        "created_at": template.created_at.isoformat() if template.created_at else None,
        "updated_at": template.updated_at.isoformat() if template.updated_at else None,
        "is_editable": not bool(template.is_system),
        "is_duplicable": True,
        "scope": "system" if template.is_system else "association",
        "design": normalize_email_design(getattr(template, "design_json", None)),
        "linked_form_id": getattr(template, "linked_form_id", None),
        "linked_form": _serialize_form_summary(getattr(template, "linked_form", None)),
    }
    if include_body:
        payload["body_html"] = template.body_html
        payload["body_text"] = template.body_text
        payload["grapesjs_project_json"] = getattr(template, "grapesjs_project_json", None)
        payload["mjml_source"] = getattr(template, "mjml_source", None)
        payload["compiled_html"] = getattr(template, "compiled_html", None)
    return payload


def _serialize_email_builder_asset(asset: EmailBuilderAsset) -> dict[str, object]:
    return {
        "id": asset.id,
        "association_id": asset.association_id,
        "created_by_user_id": asset.created_by_user_id,
        "name": asset.name,
        "file_name": asset.file_name,
        "mime_type": asset.mime_type,
        "size_bytes": asset.size_bytes,
        "storage_path": asset.storage_path,
        "public_url": asset.public_url,
        "created_at": asset.created_at.isoformat() if asset.created_at else None,
        "updated_at": asset.updated_at.isoformat() if asset.updated_at else None,
    }


def _resolve_email_builder_bodies(
    *,
    body_html: str | None,
    body_text: str | None,
    compiled_html: str | None,
) -> tuple[str | None, str | None, str | None]:
    normalized_compiled = (compiled_html or "").strip() or None
    normalized_html = normalized_compiled or body_html
    resolved_html, resolved_text = normalize_template_bodies(
        body_html=normalized_html,
        body_text=body_text,
    )
    return resolved_html, resolved_text, normalized_compiled or resolved_html


def _serialize_form_summary(form: AssociationForm | None) -> dict[str, object] | None:
    if form is None:
        return None
    public_path = (
        f"/forms/{form.organization.slug}/{form.public_slug}"
        if form.organization is not None and getattr(form.organization, "slug", None)
        else f"/forms/{form.public_slug}"
    )
    return {
        "id": form.id,
        "title": form.title,
        "public_slug": form.public_slug,
        "public_path": public_path,
        "public_url": build_linked_form_url(
            association=form.organization,
            linked_form=form,
        ),
    }


def _get_email_template_for_admin(
    db: Session,
    *,
    admin: AdminUser,
    template_id: int,
) -> EmailTemplate:
    template = (
        db.query(EmailTemplate)
        .filter(
            EmailTemplate.id == template_id,
            or_(
                EmailTemplate.is_system.is_(True),
                EmailTemplate.association_id == admin.org_id,
            ),
            EmailTemplate.channel == EMAIL_TEMPLATE_CHANNEL,
        )
        .first()
    )
    if template is None:
        raise HTTPException(status_code=404, detail="Template non trovato.")
    return template


def _normalize_template_name(value: str | None) -> str:
    normalized = _normalize_optional_text(value)
    if normalized is None:
        raise HTTPException(status_code=422, detail="Nome template obbligatorio.")
    return normalized


def _normalize_template_subject(value: str | None) -> str:
    normalized = _normalize_optional_text(value)
    if normalized is None:
        raise HTTPException(status_code=422, detail="Oggetto template obbligatorio.")
    return normalized


def _resolve_optional_linked_form_for_admin(
    db: Session,
    *,
    admin: AdminUser,
    form_id: int | None,
) -> AssociationForm | None:
    if form_id in (None, 0):
        return None
    form = (
        db.query(AssociationForm)
        .options(joinedload(AssociationForm.organization))
        .filter(
            AssociationForm.id == int(form_id),
            AssociationForm.association_id == admin.org_id,
        )
        .first()
    )
    if form is None:
        raise HTTPException(status_code=422, detail="Form collegato non trovato.")
    return form


def _resolve_optional_source_template_for_admin(
    db: Session,
    *,
    admin: AdminUser,
    template_id: int | None,
) -> EmailTemplate | None:
    if template_id in (None, 0):
        return None
    return _get_email_template_for_admin(db, admin=admin, template_id=int(template_id))


def _resolve_frontend_base(request: Request) -> str:
    configured = (settings.FRONTEND_URL or "").strip().rstrip("/")
    if configured:
        return configured
    return str(request.base_url).rstrip("/")


def _draw_referral_reward() -> dict[str, str]:
    total_weight = sum(int(item.get("weight", 0)) for item in REFERRAL_REWARD_OPTIONS)
    if total_weight <= 0:
        return {
            "code": "discount_10_next_year",
            "title": "10% di sconto sulla prossima affiliazione annuale",
            "description": "Sconto economico applicato al rinnovo dell'anno successivo.",
            "delivery_timing": "Applicazione automatica sulla prossima fattura annuale.",
        }

    # Non-security draw for referral rewards; not used for tokens, auth, or crypto.
    draw = random.randint(1, total_weight)  # nosec B311
    cumulative = 0
    for option in REFERRAL_REWARD_OPTIONS:
        cumulative += int(option.get("weight", 0))
        if draw <= cumulative:
            return {
                "code": str(option["code"]),
                "title": str(option["title"]),
                "description": str(option["description"]),
                "delivery_timing": str(option["delivery_timing"]),
            }

    last = REFERRAL_REWARD_OPTIONS[-1]
    return {
        "code": str(last["code"]),
        "title": str(last["title"]),
        "description": str(last["description"]),
        "delivery_timing": str(last["delivery_timing"]),
    }


def _derive_referral_invite_status(referral: Referral) -> str:
    application = referral.application
    app_status = (application.status or "").strip().lower() if application else ""

    if app_status == AffiliationApplicationStatus.APPROVED.value:
        return "under_review" if application.pending_org_admin_id is not None else "approved"
    if app_status == AffiliationApplicationStatus.REJECTED.value:
        return "rejected"
    if app_status in {
        AffiliationApplicationStatus.UNDER_REVIEW.value,
        AffiliationApplicationStatus.CHANGES_REQUESTED.value,
    }:
        if application and application.submitted_at and application.reviewed_at is None:
            return "completed_by_association"
        return "under_review"
    if application and application.submitted_at is not None:
        return "completed_by_association"
    return "invited"


def _is_referral_wheel_enabled(referral: Referral) -> bool:
    return (
        _derive_referral_invite_status(referral) == "approved"
        and (referral.status or "").strip().lower() == ReferralStatus.APPROVED.value
    )


def _serialize_org_admin_referral(referral: Referral) -> dict[str, object]:
    application = referral.application
    raw_wheel_result = referral.wheel_result
    wheel_result: dict[str, str] | None
    if isinstance(raw_wheel_result, dict):
        wheel_result = {
            "code": str(raw_wheel_result.get("code") or "") or None,
            "title": str(raw_wheel_result.get("title") or "") or None,
            "description": str(raw_wheel_result.get("description") or "") or None,
            "delivery_timing": str(raw_wheel_result.get("delivery_timing") or "") or None,
        }
    elif isinstance(raw_wheel_result, str):
        parsed = None
        try:
            parsed = json.loads(raw_wheel_result)
        except Exception:
            parsed = None
        if isinstance(parsed, dict):
            wheel_result = {
                "code": str(parsed.get("code") or "") or None,
                "title": str(parsed.get("title") or "") or None,
                "description": str(parsed.get("description") or "") or None,
                "delivery_timing": str(parsed.get("delivery_timing") or "") or None,
            }
        else:
            wheel_result = None
    else:
        wheel_result = None

    if wheel_result is None and referral.reward_title:
        wheel_result = {
            "code": referral.reward_code,
            "title": referral.reward_title,
            "description": referral.reward_description,
            "delivery_timing": referral.reward_delivery_timing,
        }

    wheel_spun_at = referral.wheel_spun_at or referral.rewarded_at
    invite_status = _derive_referral_invite_status(referral)

    return {
        "id": referral.id,
        "application_id": referral.application_id,
        "status": referral.status,
        "invite_status": invite_status,
        "wheel_enabled": _is_referral_wheel_enabled(referral),
        "created_at": referral.created_at.isoformat() if referral.created_at else None,
        "approved_at": referral.approved_at.isoformat() if referral.approved_at else None,
        "rewarded_at": referral.rewarded_at.isoformat() if referral.rewarded_at else None,
        "wheel_spun_at": wheel_spun_at.isoformat() if wheel_spun_at else None,
        "wheel_spun_by_org_admin_id": referral.wheel_spun_by_org_admin_id,
        "organization_name": (application.organization_name if application else None) or "-",
        "applicant_email": application.applicant_email if application else None,
        "reward_code": referral.reward_code,
        "reward_title": referral.reward_title,
        "reward_description": referral.reward_description,
        "reward_delivery_timing": referral.reward_delivery_timing,
        "wheel_result": wheel_result,
    }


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


def _normalize_member_payment_method(
    raw_value: Optional[str], required: bool = False
) -> Optional[str]:
    if raw_value is None:
        if required:
            raise HTTPException(
                status_code=400,
                detail="Modalità di pagamento obbligatoria. Seleziona CASH o BONIFICO.",
            )
        return None

    normalized = raw_value.strip().upper()
    if normalized == "":
        if required:
            raise HTTPException(
                status_code=400,
                detail="Modalità di pagamento obbligatoria. Seleziona CASH o BONIFICO.",
            )
        return None

    if normalized not in _ALLOWED_MEMBER_PAYMENT_METHODS:
        raise HTTPException(
            status_code=400,
            detail="Modalità di pagamento non valida. Valori ammessi: CASH, BONIFICO.",
        )
    return normalized


def _serialize_member_payment_method(value: Optional[object]) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, PaymentMethod):
        return value.value
    text = str(value).strip()
    if text == "":
        return None
    upper = text.upper()
    return upper if upper in _ALLOWED_MEMBER_PAYMENT_METHODS else text


def _get_last_access_email_token(db: Session, member_id: int) -> Optional[Token]:
    return (
        db.query(Token)
        .filter(
            Token.member_id == member_id,
            Token.purpose == TokenType.LOGIN_MAGIC_LINK,
        )
        .order_by(Token.created_at.desc())
        .first()
    )


def _document_status_from_statuses(statuses: list[Optional[str]]) -> str:
    normalized = [s for s in statuses if s]
    if not normalized:
        return "not_provided"
    if DocStatus.REJECTED.value in normalized:
        return DocStatus.REJECTED.value
    if any(
        s in {DocStatus.PENDING.value, DocStatus.UPLOADED.value} for s in normalized
    ):
        return DocStatus.PENDING.value
    if all(s == DocStatus.APPROVED.value for s in normalized):
        return DocStatus.APPROVED.value
    return DocStatus.PENDING.value


def _send_member_magic_link(
    db: Session,
    request: Request,
    member: Member,
) -> tuple[str, datetime]:
    if not is_member_active(member, now=datetime.utcnow()):
        raise HTTPException(status_code=403, detail="account non attivo")

    token_str, token = issue_member_auth_token(
        db,
        member=member,
        purpose=TokenType.LOGIN_MAGIC_LINK,
        expires_at=datetime.utcnow()
        + timedelta(minutes=settings.LOGIN_TOKEN_EXPIRE_MINUTES),
    )
    db.flush()

    frontend_base = settings.FRONTEND_URL.rstrip("/")
    if not frontend_base:
        frontend_base = str(request.base_url).rstrip("/")

    link = f"{frontend_base}/auth/verify?token={token_str}&role=member"
    logger.info("Generated member magic link: %s", redact_url(link))

    outbox_id = enqueue_email(
        db,
        email_type="member_magic_link",
        to_email=member.email,
        subject="Accesso Area Riservata - ASSO.N.A.M.",
        payload=build_email_payload(
            text_body=(
                "Sei stato registrato come socio. "
                f"Clicca qui per accedere alla tua area riservata: {link}\n\n"
                f"Il link scade tra {settings.LOGIN_TOKEN_EXPIRE_MINUTES} minuti."
            ),
            html_body=build_member_access_email_html(member, link, registered=True),
            sender=build_sender_payload(
                mode="association",
                association=member.organization,
            ),
            meta={
                "member_id": member.id,
                "token_purpose": TokenType.LOGIN_MAGIC_LINK.value,
            },
        ),
        priority=1,
    )
    return outbox_id, token.created_at or datetime.utcnow()


class CreateMemberBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    first_name: str = Field(..., min_length=1)
    last_name: str = Field(..., min_length=1)
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    fiscal_code: Optional[str] = None
    payment_method: Optional[str] = None
    joined_at: Optional[date] = None
    member_type: Optional[str] = None
    membership_type: Optional[Literal["annual", "temporary"]] = None
    membership_fee_snapshot: Optional[float] = Field(default=None, gt=0)
    internal_notes: Optional[str] = None
    is_manual: bool = True
    send_access_email: bool = False


class CommitMemberImportBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    policy: Literal["all_or_nothing", "valid_only"] = "all_or_nothing"
    activation_mode: Literal["pending", "active"] = "pending"
    confirmation: str = Field(..., min_length=6, max_length=64)


class UpdateMemberProfileBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    first_name: str = Field(..., min_length=1)
    last_name: str = Field(..., min_length=1)
    email: Optional[str] = None
    phone: Optional[str] = None
    birth_date: Optional[date] = None
    birth_place: Optional[str] = None
    birth_place_code: Optional[str] = None
    fiscal_code: Optional[str] = None
    membership_type: Optional[Literal["annual", "temporary"]] = None
    membership_fee_snapshot: Optional[float] = Field(default=None, gt=0)
    internal_notes: Optional[str] = None


def _get_org_admin_member_or_404(
    *,
    db: Session,
    admin: AdminUser,
    member_id: int,
    include_deleted: bool = True,
) -> Member:
    query = db.query(Member).options(joinedload(Member.organization)).filter(
        Member.id == member_id,
        Member.org_id == admin.org_id,
    )
    if not include_deleted:
        query = query.filter(Member.deleted_at.is_(None))
    member = query.first()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    return member


def _build_org_member_detail_payload(
    *,
    db: Session,
    admin: AdminUser,
    member: Member,
    request: Request,
) -> dict:
    current_time = datetime.utcnow()
    last_token = _get_last_access_email_token(db, member.id)
    last_access_email_at = (
        last_token.created_at.isoformat()
        if last_token and last_token.created_at
        else None
    )
    payments = (
        db.query(MemberPayment)
        .filter(MemberPayment.member_id == member.id)
        .order_by(MemberPayment.paid_at.desc(), MemberPayment.id.desc())
        .limit(5)
        .all()
    )
    membership_payments = (
        db.query(MembershipPayment)
        .filter(MembershipPayment.socio_id == member.id)
        .order_by(MembershipPayment.created_at.desc(), MembershipPayment.id.desc())
        .limit(10)
        .all()
    )
    doc_ids_sub = select(MemberDocument.id).where(MemberDocument.member_id == member.id)
    payment_ids_sub = select(MemberPayment.id).where(
        MemberPayment.member_id == member.id
    )
    membership_payment_ids_sub = select(MembershipPayment.id).where(
        MembershipPayment.socio_id == member.id
    )

    activities = (
        db.query(OperationLog)
        .filter(
            or_(
                and_(
                    OperationLog.entity_type == "member",
                    OperationLog.entity_id == member.id,
                ),
                and_(
                    OperationLog.entity_type == "member_document",
                    OperationLog.entity_id.in_(doc_ids_sub),
                ),
                and_(
                    OperationLog.entity_type == "member_payment",
                    OperationLog.entity_id.in_(payment_ids_sub),
                ),
                and_(
                    OperationLog.entity_type == "membership_payment",
                    OperationLog.entity_id.in_(membership_payment_ids_sub),
                ),
            )
        )
        .order_by(OperationLog.created_at.desc())
        .limit(20)
        .all()
    )
    admin_ids = {a.actor_admin_id for a in activities if a.actor_admin_id}
    admin_emails = {}
    if admin_ids:
        admin_rows = (
            db.query(AdminUser.id, AdminUser.email)
            .filter(
                AdminUser.id.in_(admin_ids),
                or_(
                    AdminUser.org_id == admin.org_id,
                    AdminUser.role == AdminRole.SUPER_ADMIN,
                ),
            )
            .all()
        )
        admin_emails = {row[0]: row[1] for row in admin_rows}
    document_status = _document_status_from_statuses(
        [d.status for d in member.documents]
    )

    card_token = None
    card_verification_url = None
    if member.card_no is not None and member.card_year is not None:
        card_token = build_card_verification_token(
            member_id=member.id,
            org_id=member.org_id,
            card_number=member.card_no,
            card_year=member.card_year,
            card_namespace=card_namespace(member),
        )
        backend_base = (settings.BASE_URL or "").strip().rstrip("/") or str(request.base_url).rstrip("/")
        card_verification_url = f"{backend_base}/api/cards/verify/{card_token}"

    return {
        "id": member.id,
        "first_name": member.first_name,
        "last_name": member.last_name,
        "email": member.email,
        "phone": member.phone,
        "birth_date": member.birth_date.isoformat() if member.birth_date else None,
        "birth_place": member.birth_place,
        "birth_place_code": member.birth_place_code,
        "fiscal_code": member.fiscal_code,
        "payment_method": _serialize_member_payment_method(member.payment_method),
        "payment_required": bool(member.payment_required),
        "payment_status": member.payment_status,
        "payment_completed_at": member.payment_completed_at.isoformat()
        if member.payment_completed_at
        else None,
        "card_is_paid": bool(member.card_is_paid),
        "card_paid_at": member.card_paid_at.isoformat() if member.card_paid_at else None,
        "card_payment_status": member.card_payment_status,
        "status": get_member_lifecycle_status(member, now=current_time),
        "workflow_status": member.status.value if member.status else None,
        "is_active": is_member_active(member, now=current_time),
        "deleted_at": member.deleted_at.isoformat() if member.deleted_at else None,
        "card_no": member.card_no,
        "card_number": member.card_no,
        "card_namespace": card_namespace(member),
        "card_number_label": card_number_label(member),
        "card_year": member.card_year,
        "card_design_variant": resolve_card_design_variant(member, member.organization),
        "membership_type": resolve_member_membership_type(member),
        "can_correct_membership_type": can_correct_membership_type(member),
        "membership_type_label": membership_type_label(
            resolve_member_membership_type(member)
        ),
        "valid_from": (
            membership_datetime_iso(resolve_member_valid_from(member))
            if resolve_member_valid_from(member)
            else None
        ),
        "valid_until": (
            membership_datetime_iso(resolve_member_valid_until(member))
            if resolve_member_valid_until(member)
            else None
        ),
        "membership_fee_snapshot": membership_amount_to_float(
            getattr(member, "membership_fee_snapshot", None)
        ),
        "card_token": card_token,
        "card_verification_url": card_verification_url,
        "joined_at": member.joined_at.isoformat() if member.joined_at else None,
        "member_type": member.member_type,
        "internal_notes": member.internal_notes,
        "decision_notes": member.decision_notes,
        "decision_at": member.decision_at.isoformat() if member.decision_at else None,
        "decision_by_admin_id": member.decision_by_admin_id,
        "signup_source": member.signup_source,
        "is_manual": member.is_manual,
        "has_access": bool(member.password_hash),
        "last_access_email_at": last_access_email_at,
        "document_status": document_status,
        "documents": [
            {
                "id": d.id,
                "type": d.doc_type,
                "filename": d.original_filename,
                "mime_type": d.mime_type,
                "size_bytes": d.size_bytes,
                "rel_path": d.rel_path,
                "download_url": f"/api/org-admin/members/{member.id}/documents/{d.id}",
                "uploaded_at": d.uploaded_at.isoformat(),
                "status": d.status,
                "review_notes": d.review_notes,
                "rejection_note": d.rejection_note,
                "reviewed_at": d.reviewed_at.isoformat() if d.reviewed_at else None,
                "reviewed_by_admin_id": d.reviewed_by_admin_id or d.reviewed_by,
                "replaces_document_id": d.replaces_document_id,
            }
            for d in member.documents
        ],
        "payments": [
            {
                "id": p.id,
                "amount_cents": p.amount_cents,
                "amount": round(p.amount_cents / 100, 2),
                "method": p.method,
                "paid_at": p.paid_at.isoformat() if p.paid_at else None,
                "notes": p.notes,
                "created_at": p.created_at.isoformat() if p.created_at else None,
            }
            for p in payments
        ],
        "membership_payments": [
            {
                "id": p.id,
                "provider": p.provider,
                "source": p.source,
                "status": p.status,
                "payment_reason": p.payment_reason,
                "amount": float(p.amount) if p.amount is not None else None,
                "currency": p.currency,
                "checkout_reference": p.checkout_reference,
                "sumup_checkout_id": p.sumup_checkout_id,
                "hosted_checkout_url": p.hosted_checkout_url,
                "confirmed_at": p.confirmed_at.isoformat() if p.confirmed_at else None,
                "created_at": p.created_at.isoformat() if p.created_at else None,
                "updated_at": p.updated_at.isoformat() if p.updated_at else None,
                "notes": p.notes,
            }
            for p in membership_payments
        ],
        "activities": [
            {
                "id": a.id,
                "action": a.action,
                "created_at": a.created_at.isoformat() if a.created_at else None,
                "actor_admin_id": a.actor_admin_id,
                "actor_admin_email": admin_emails.get(a.actor_admin_id)
                if a.actor_admin_id
                else None,
                "actor_member_id": a.actor_member_id,
                "actor_member_name": f"{member.first_name} {member.last_name}"
                if a.actor_member_id == member.id
                else None,
                "actor_role": a.actor_role,
                "entity_type": a.entity_type,
                "entity_id": a.entity_id,
                "metadata": a.metadata_json,
            }
            for a in activities
        ],
    }


@auth_router.post("/magic-link")
def request_magic_link(
    request: Request,
    email: str = Form(...),
    next_path: str | None = Form(default=None, alias="next"),
    db: Session = Depends(get_db),
):
    """
    Send a magic-link email to an active org admin.
    Always returns 200 to prevent email enumeration.
    """
    enforce_auth_rate_limit(db, client_ip=get_client_ip(request))
    client_ip = get_client_ip(request)
    normalized_email = _normalize_login_email(email)
    email_hash = _hash_email_for_log(normalized_email)
    normalization_changed = (email or "") != normalized_email
    logger.info(
        "org_admin_magic_link_request_received email_hash=%s normalized=%s normalization_changed=%s ip=%s",
        email_hash,
        bool(normalized_email),
        normalization_changed,
        client_ip,
    )

    admin, resolution, candidates = _resolve_org_admin_magic_link_candidate(
        db, normalized_email
    )
    logger.info(
        "org_admin_magic_link_lookup_result email_hash=%s resolution=%s candidate_count=%s matched_admin_ids=%s",
        email_hash,
        resolution,
        len(candidates),
        [candidate.id for candidate in candidates],
    )

    if admin is None:
        logger.warning(
            "org_admin_magic_link_blocked email_hash=%s block_reason=%s candidate_states=%s",
            email_hash,
            resolution,
            [
                {
                    "id": candidate.id,
                    "org_id": candidate.org_id,
                    "is_active": bool(candidate.is_active),
                    "deleted": candidate.deleted_at is not None,
                }
                for candidate in candidates
            ],
        )
        audit.org_admin_magic_link_requested(email=normalized_email, ip=client_ip)
        return {"ok": True}

    logger.info(
        "org_admin_magic_link_admin_selected email_hash=%s admin_id=%s org_id=%s is_active=%s",
        email_hash,
        admin.id,
        admin.org_id,
        bool(admin.is_active),
    )

    try:
        token_str = generate_token()
        login_code = _generate_org_admin_login_code()
        expires_at = datetime.utcnow() + timedelta(minutes=settings.LOGIN_TOKEN_EXPIRE_MINUTES)
        token = OrgAdminToken(
            admin_id=admin.id,
            token_hash=hash_token(token_str),
            expires_at=expires_at,
        )
        code_token = OrgAdminToken(
            admin_id=admin.id,
            token_hash=hash_token(_org_admin_login_code_token(normalized_email, login_code)),
            expires_at=expires_at,
        )
        db.add_all([token, code_token])
        db.flush()
        logger.info(
            "org_admin_magic_link_token_created email_hash=%s admin_id=%s token_id=%s code_token_id=%s expires_at=%s",
            email_hash,
            admin.id,
            token.id,
            code_token.id,
            expires_at.isoformat(),
        )

        frontend_base = settings.FRONTEND_URL.rstrip("/")
        if not frontend_base:
            frontend_base = str(request.base_url).rstrip("/")

        link = f"{frontend_base}/auth/verify?token={token_str}&role=org_admin"
        destination = safe_org_admin_next(next_path)
        if destination:
            link += "&" + urlencode({"next": destination})
        logger.info(
            "Generated org-admin magic link: %s", redact_url(link)
        )

        logger.info(
            "org_admin_magic_link_send_enqueuing email_hash=%s admin_id=%s",
            email_hash,
            admin.id,
        )
        outbox_id = enqueue_email(
            db,
            email_type="org_admin_magic_link",
            to_email=normalized_email,
            subject="Accesso area amministrazione associazione",
            payload=build_email_payload(
                text_body=(
                    "Accesso area amministrazione ASSONAM\n\n"
                    "Se sei nell'app ASSONAM, lascia aperta la schermata di login e inserisci questo codice:\n\n"
                    f"{login_code}\n\n"
                    "In alternativa puoi cliccare questo link:\n"
                    f"{link}\n\n"
                    "Il codice e il link scadono tra pochi minuti. Se non hai richiesto tu l'accesso, ignora questa email."
                ),
                html_body=build_system_email_html(
                    title="Accesso area amministrazione",
                    eyebrow="Accesso sicuro",
                    preheader="Il tuo codice per accedere all'area amministrazione ASSO.N.A.M.",
                    body="Se sei nell'app ASSONAM, lascia aperta la schermata di login e inserisci questo codice. In alternativa, apri il link di accesso qui sotto.",
                    metric_value=login_code,
                    metric_label="Codice di accesso",
                    cta_url=link,
                    cta_label="Apri il link di accesso",
                    footer="Il codice e il link scadono tra pochi minuti. Se non hai richiesto tu l'accesso, ignora questa email.",
                ),
                meta={
                    "admin_id": admin.id,
                    "token_purpose": "org_admin_magic_link",
                    "code_token_id": code_token.id,
                },
            ),
            priority=1,
        )
        logger.info(
            "org_admin_magic_link_send_enqueued email_hash=%s admin_id=%s outbox_id=%s",
            email_hash,
            admin.id,
            outbox_id,
        )
        db.commit()
        logger.info(
            "org_admin_magic_link_request_completed email_hash=%s admin_id=%s outbox_id=%s",
            email_hash,
            admin.id,
            outbox_id,
        )
    except Exception:
        db.rollback()
        logger.exception(
            "org_admin_magic_link_request_failed email_hash=%s admin_id=%s resolution=%s",
            email_hash,
            admin.id,
            resolution,
        )
        raise

    audit.org_admin_magic_link_requested(email=normalized_email, ip=client_ip)
    return {"ok": True}


@auth_router.get("/verify")
def verify_magic_link(
    request: Request,
    token: str,
    next_path: str | None = Query(default=None, alias="next"),
    db: Session = Depends(get_db),
):
    """Verify a magic-link token and create an org-admin session."""
    enforce_auth_rate_limit(db, client_ip=get_client_ip(request))
    client_ip = get_client_ip(request)
    token_hash = hash_token(token)
    token_hash_prefix = token_hash[:12]
    logger.info(
        "org_admin_magic_link_verify_received token_hash_prefix=%s ip=%s",
        token_hash_prefix,
        client_ip,
    )
    token_entry = (
        db.query(OrgAdminToken)
        .filter(
            OrgAdminToken.token_hash == token_hash,
            OrgAdminToken.expires_at > datetime.utcnow(),
            OrgAdminToken.used_at.is_(None),
        )
        .first()
    )

    if not token_entry:
        logger.warning(
            "org_admin_magic_link_verify_blocked token_hash_prefix=%s block_reason=token_not_found_or_expired",
            token_hash_prefix,
        )
        raise HTTPException(status_code=400, detail="Invalid or expired token")

    admin = (
        db.query(AdminUser)
        .filter(
            AdminUser.id == token_entry.admin_id,
            *org_admin_access_conditions(),
        )
        .first()
    )

    if not admin:
        logger.warning(
            "org_admin_magic_link_verify_blocked token_hash_prefix=%s admin_id=%s block_reason=admin_not_eligible",
            token_hash_prefix,
            token_entry.admin_id,
        )
        raise HTTPException(status_code=400, detail="Invalid or expired token")

    # Consuming either first factor invalidates every outstanding link/code for
    # this account. If optional MFA is enabled, no authenticated session exists
    # until the second factor succeeds.
    mfa_challenge = _begin_org_admin_login_after_first_factor(db, admin)
    if mfa_challenge is not None:
        audit.log_operation(
            db,
            action="org_admin.mfa_challenge_issued",
            entity_type="admin_user",
            entity_id=admin.id,
            actor_admin_id=admin.id,
            org_id=admin.org_id,
            actor_role=AdminRole.ORG_ADMIN.value,
            category="authentication",
            metadata={"first_factor": "magic_link"},
            ip=client_ip,
            user_agent=request.headers.get("user-agent"),
        )
        db.commit()
        return {
            "ok": True,
            "mfa_required": True,
            "challenge": mfa_challenge,
        }

    persistent_session, persistent_token = create_org_admin_persistent_session(
        db, admin, request
    )
    db.commit()
    logger.info(
        "org_admin_magic_link_verify_token_consumed token_hash_prefix=%s admin_id=%s used_at=%s",
        token_hash_prefix,
        admin.id,
        datetime.utcnow().isoformat(),
    )
    logger.info(
        "org_admin_persistent_session_created admin_id=%s session_id=%s expires_at=%s",
        admin.id,
        persistent_session.id,
        persistent_session.expires_at.isoformat(),
    )

    # Create session
    request.session["org_admin_id"] = admin.id
    audit.org_admin_verified(
        admin_id=admin.id, org_id=admin.org_id, ip=client_ip
    )
    logger.info(
        "org_admin_magic_link_verify_completed token_hash_prefix=%s admin_id=%s org_id=%s redirect_to=%s",
        token_hash_prefix,
        admin.id,
        admin.org_id,
        "/org-admin",
    )

    from fastapi.responses import RedirectResponse

    response = RedirectResponse(url=safe_org_admin_next(next_path) or "/org-admin", status_code=302)
    set_org_admin_session_cookie(response, persistent_token)
    return response


@auth_router.post("/verify-code")
def verify_magic_code(
    request: Request,
    response: Response,
    email: str = Form(...),
    code: str = Form(...),
    next_path: str | None = Form(default=None, alias="next"),
    db: Session = Depends(get_db),
):
    """Verify a short org-admin login code without leaving the app/PWA."""
    enforce_auth_rate_limit(db, client_ip=get_client_ip(request))
    client_ip = get_client_ip(request)
    normalized_email = _normalize_login_email(email)
    normalized_code = _normalize_org_admin_login_code(code)
    if not normalized_email or len(normalized_code) != 6:
        raise HTTPException(status_code=400, detail="Invalid or expired code")

    token_hash = hash_token(_org_admin_login_code_token(normalized_email, normalized_code))
    token_hash_prefix = token_hash[:12]
    logger.info(
        "org_admin_magic_code_verify_received email_hash=%s token_hash_prefix=%s ip=%s",
        _hash_email_for_log(normalized_email),
        token_hash_prefix,
        client_ip,
    )
    token_entry = (
        db.query(OrgAdminToken)
        .filter(
            OrgAdminToken.token_hash == token_hash,
            OrgAdminToken.expires_at > datetime.utcnow(),
            OrgAdminToken.used_at.is_(None),
        )
        .first()
    )

    if not token_entry:
        logger.warning(
            "org_admin_magic_code_verify_blocked email_hash=%s token_hash_prefix=%s block_reason=token_not_found_or_expired",
            _hash_email_for_log(normalized_email),
            token_hash_prefix,
        )
        raise HTTPException(status_code=400, detail="Invalid or expired code")

    admin = (
        db.query(AdminUser)
        .filter(
            AdminUser.id == token_entry.admin_id,
            AdminUser.email == normalized_email,
            *org_admin_access_conditions(),
        )
        .first()
    )

    if not admin:
        logger.warning(
            "org_admin_magic_code_verify_blocked token_hash_prefix=%s admin_id=%s block_reason=admin_not_eligible",
            token_hash_prefix,
            token_entry.admin_id,
        )
        raise HTTPException(status_code=400, detail="Invalid or expired code")

    mfa_challenge = _begin_org_admin_login_after_first_factor(db, admin)
    if mfa_challenge is not None:
        audit.log_operation(
            db,
            action="org_admin.mfa_challenge_issued",
            entity_type="admin_user",
            entity_id=admin.id,
            actor_admin_id=admin.id,
            org_id=admin.org_id,
            actor_role=AdminRole.ORG_ADMIN.value,
            category="authentication",
            metadata={"first_factor": "email_code"},
            ip=client_ip,
            user_agent=request.headers.get("user-agent"),
        )
        db.commit()
        return {
            "ok": True,
            "mfa_required": True,
            "challenge": mfa_challenge,
        }

    persistent_session, persistent_token = create_org_admin_persistent_session(
        db, admin, request
    )
    db.commit()
    logger.info(
        "org_admin_magic_code_verify_completed token_hash_prefix=%s admin_id=%s org_id=%s session_id=%s",
        token_hash_prefix,
        admin.id,
        admin.org_id,
        persistent_session.id,
    )

    request.session["org_admin_id"] = admin.id
    audit.org_admin_verified(admin_id=admin.id, org_id=admin.org_id, ip=client_ip)
    set_org_admin_session_cookie(response, persistent_token)
    return {"ok": True, "redirect_to": safe_org_admin_next(next_path) or "/org-admin"}


@auth_router.post("/mfa/verify")
def verify_org_admin_mfa(
    request: Request,
    response: Response,
    body: OrgAdminMfaVerifyBody,
    db: Session = Depends(get_db),
):
    """Complete an optional-MFA login after the email first factor."""
    enforce_auth_rate_limit(db, client_ip=get_client_ip(request))
    challenge = load_auth_challenge(
        db,
        body.challenge,
        purposes={_ORG_ADMIN_LOGIN_MFA_PURPOSE},
    )
    admin = (
        db.query(AdminUser)
        .filter(
            AdminUser.id == challenge.admin_id,
            *org_admin_access_conditions(),
        )
        .first()
    )
    factor = active_totp_factor(db, challenge.admin_id)
    if admin is None or factor is None:
        challenge.consumed_at = datetime.utcnow()
        db.commit()
        raise HTTPException(status_code=401, detail="Authentication challenge expired")

    verified = _verify_org_admin_mfa_or_recovery(
        db,
        admin.id,
        factor,
        body.code,
        use_recovery_code=body.use_recovery_code,
    )
    if not verified:
        record_challenge_failure(db, challenge)
        audit.log_operation(
            db,
            action="org_admin.mfa_login_blocked",
            entity_type="admin_user",
            entity_id=admin.id,
            actor_admin_id=admin.id,
            org_id=admin.org_id,
            actor_role=AdminRole.ORG_ADMIN.value,
            category="authentication",
            outcome="blocked",
            metadata={"attempts": challenge.attempts},
            ip=get_client_ip(request),
            user_agent=request.headers.get("user-agent"),
        )
        db.commit()
        raise HTTPException(status_code=401, detail="Invalid authentication code")

    challenge.consumed_at = datetime.utcnow()
    persistent_session, persistent_token = create_org_admin_persistent_session(
        db,
        admin,
        request,
        mfa_verified=True,
    )
    audit.log_operation(
        db,
        action="org_admin.mfa_login_completed",
        entity_type="admin_user",
        entity_id=admin.id,
        actor_admin_id=admin.id,
        org_id=admin.org_id,
        actor_role=AdminRole.ORG_ADMIN.value,
        category="authentication",
        metadata={"method": "recovery" if body.use_recovery_code else "totp"},
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()
    request.session["org_admin_id"] = admin.id
    set_org_admin_session_cookie(response, persistent_token)
    return {
        "ok": True,
        "redirect_to": safe_org_admin_next(body.next) or "/org-admin",
        "recovery_codes_remaining": count_remaining_recovery_codes(db, admin.id),
        "session_id": persistent_session.id,
    }


@auth_router.post("/mfa/setup/email/request")
def request_org_admin_mfa_setup_email_code(
    request: Request,
    db: Session = Depends(get_db),
):
    """Send a session-bound first-factor code before exposing a TOTP secret."""

    authenticated = _require_org_admin_authentication(request, db)
    if active_totp_factor(db, authenticated.admin.id) is not None:
        raise HTTPException(status_code=409, detail="MFA is already enabled")
    enforce_org_admin_mfa_setup_rate_limit(db, client_ip=get_client_ip(request))

    current_email = _normalize_login_email(authenticated.admin.email)
    if not current_email:
        raise HTTPException(
            status_code=409,
            detail="L'account non ha un indirizzo email valido",
        )

    # Requesting a new code also invalidates any previous setup authorization
    # on this session, so a resend cannot extend an old proof silently.
    authenticated.session.mfa_setup_authorized_at = None
    challenge, code = org_admin_mfa_enrollment.issue_setup_email_challenge(
        db,
        admin_id=authenticated.admin.id,
        session_id=authenticated.session.id,
    )
    enqueue_email(
        db,
        email_type="org_admin_mfa_setup_step_up",
        to_email=current_email,
        subject="Codice di sicurezza per attivare MFA",
        payload=build_email_payload(
            text_body=(
                "Attivazione verifica in due passaggi ASSONAM\n\n"
                "Inserisci questo codice nella tua area riservata:\n\n"
                f"{code}\n\n"
                "Il codice scade tra 5 minuti e può essere usato una sola volta. "
                "Se non hai richiesto tu l'attivazione, ignora questa email e revoca le sessioni sconosciute."
            ),
            html_body=build_system_email_html(
                title="Attivazione verifica in due passaggi",
                eyebrow="Sicurezza account",
                preheader="Il codice di sicurezza per attivare la verifica in due passaggi.",
                body="Inserisci questo codice nella tua area riservata ASSONAM.",
                metric_value=code,
                metric_label="Codice di sicurezza",
                footer="Il codice scade tra 5 minuti e può essere usato una sola volta. Se non hai richiesto tu l'attivazione, ignora questa email e revoca le sessioni sconosciute.",
            ),
            meta={
                "admin_id": authenticated.admin.id,
                "challenge_id": challenge.id,
                "token_purpose": "org_admin_mfa_setup_step_up",
                "service_message": True,
            },
        ),
        priority=1,
    )
    audit.log_operation(
        db,
        action="org_admin.mfa_setup_email_code_requested",
        entity_type="admin_user",
        entity_id=authenticated.admin.id,
        actor_admin_id=authenticated.admin.id,
        org_id=authenticated.admin.org_id,
        actor_role=AdminRole.ORG_ADMIN.value,
        category="security",
        metadata={"session_id": authenticated.session.id},
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()
    return {
        "ok": True,
        "masked_email": _mask_org_admin_email(current_email),
        "expires_in_seconds": int(
            org_admin_mfa_enrollment.MFA_SETUP_CHALLENGE_TTL.total_seconds()
        ),
        "resend_after_seconds": int(
            org_admin_mfa_enrollment.MFA_SETUP_RESEND_COOLDOWN.total_seconds()
        ),
    }


@auth_router.post("/mfa/setup/email/verify")
def verify_org_admin_mfa_setup_email_code(
    request: Request,
    body: OrgAdminMfaSetupEmailCodeBody,
    db: Session = Depends(get_db),
):
    authenticated = _require_org_admin_authentication(request, db)
    if active_totp_factor(db, authenticated.admin.id) is not None:
        raise HTTPException(status_code=409, detail="MFA is already enabled")
    enforce_org_admin_mfa_setup_rate_limit(db, client_ip=get_client_ip(request))
    org_admin_mfa_enrollment.verify_setup_email_challenge(
        db,
        admin_id=authenticated.admin.id,
        session_id=authenticated.session.id,
        code=body.code,
    )
    authenticated.session.mfa_setup_authorized_at = datetime.utcnow()
    audit.log_operation(
        db,
        action="org_admin.mfa_setup_email_verified",
        entity_type="admin_user",
        entity_id=authenticated.admin.id,
        actor_admin_id=authenticated.admin.id,
        org_id=authenticated.admin.org_id,
        actor_role=AdminRole.ORG_ADMIN.value,
        category="security",
        metadata={"session_id": authenticated.session.id},
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()
    return {
        "ok": True,
        "setup_authorized": True,
        "expires_in_seconds": int(
            org_admin_mfa_enrollment.MFA_SETUP_AUTHORIZATION_TTL.total_seconds()
        ),
    }


@auth_router.post("/mfa/setup")
def setup_org_admin_mfa(
    request: Request,
    db: Session = Depends(get_db),
):
    authenticated = _require_org_admin_authentication(request, db)
    if active_totp_factor(db, authenticated.admin.id) is not None:
        raise HTTPException(status_code=409, detail="MFA is already enabled")
    org_admin_mfa_enrollment.require_recent_setup_authorization(
        authenticated.session
    )
    _factor, secret = ensure_pending_totp_factor(db, authenticated.admin)
    provisioning_uri = build_provisioning_uri(authenticated.admin.email, secret)
    db.commit()
    return {
        "secret": secret,
        "provisioning_uri": provisioning_uri,
        "qr_data_uri": provisioning_qr_data_uri(provisioning_uri),
    }


@auth_router.post("/mfa/setup/confirm")
def confirm_org_admin_mfa_setup(
    request: Request,
    body: OrgAdminMfaCodeBody,
    db: Session = Depends(get_db),
):
    authenticated = _require_org_admin_authentication(request, db)
    if active_totp_factor(db, authenticated.admin.id) is not None:
        raise HTTPException(status_code=409, detail="MFA is already enabled")
    org_admin_mfa_enrollment.require_recent_setup_authorization(
        authenticated.session
    )
    factor = (
        db.query(AdminMfaFactor)
        .filter(
            AdminMfaFactor.admin_id == authenticated.admin.id,
            AdminMfaFactor.status == "pending",
        )
        .first()
    )
    if factor is None or not verify_factor_code(
        db,
        factor,
        body.code,
        allow_pending=True,
    ):
        db.rollback()
        raise HTTPException(status_code=400, detail="Invalid authentication code")

    now = datetime.utcnow()
    factor.status = "active"
    factor.activated_at = now
    factor.updated_at = now
    authenticated.session.mfa_verified_at = now
    authenticated.session.mfa_setup_authorized_at = None
    (
        db.query(OrgAdminSession)
        .filter(
            OrgAdminSession.admin_id == authenticated.admin.id,
            OrgAdminSession.id != authenticated.session.id,
            OrgAdminSession.revoked_at.is_(None),
        )
        .update({OrgAdminSession.revoked_at: now}, synchronize_session=False)
    )
    recovery_codes = generate_recovery_codes(db, authenticated.admin.id)
    audit.log_operation(
        db,
        action="org_admin.mfa_enabled",
        entity_type="admin_user",
        entity_id=authenticated.admin.id,
        actor_admin_id=authenticated.admin.id,
        org_id=authenticated.admin.org_id,
        actor_role=AdminRole.ORG_ADMIN.value,
        category="security",
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()
    return {"ok": True, "recovery_codes": recovery_codes}


@auth_router.get("/security")
def get_org_admin_security(
    request: Request,
    db: Session = Depends(get_db),
):
    authenticated = _require_org_admin_authentication(request, db)
    now = datetime.utcnow()
    sessions = (
        db.query(OrgAdminSession)
        .filter(
            OrgAdminSession.admin_id == authenticated.admin.id,
            OrgAdminSession.revoked_at.is_(None),
            OrgAdminSession.expires_at > now,
        )
        .order_by(OrgAdminSession.last_seen_at.desc(), OrgAdminSession.id.desc())
        .all()
    )
    return {
        "mfa_enabled": active_totp_factor(db, authenticated.admin.id) is not None,
        "recovery_codes_remaining": count_remaining_recovery_codes(
            db,
            authenticated.admin.id,
        ),
        "sessions": [
            serialize_org_admin_session(item, current_id=authenticated.session.id)
            for item in sessions
        ],
    }


@auth_router.post("/mfa/recovery-codes/regenerate")
def regenerate_org_admin_recovery_codes(
    request: Request,
    body: OrgAdminMfaCodeBody,
    db: Session = Depends(get_db),
):
    authenticated = _require_org_admin_authentication(request, db)
    factor = active_totp_factor(db, authenticated.admin.id)
    if factor is None or not _verify_org_admin_mfa_or_recovery(
        db,
        authenticated.admin.id,
        factor,
        body.code,
        use_recovery_code=body.use_recovery_code,
    ):
        db.rollback()
        raise HTTPException(status_code=400, detail="Invalid authentication code")
    recovery_codes = generate_recovery_codes(db, authenticated.admin.id)
    authenticated.session.mfa_verified_at = datetime.utcnow()
    audit.log_operation(
        db,
        action="org_admin.mfa_recovery_codes_regenerated",
        entity_type="admin_user",
        entity_id=authenticated.admin.id,
        actor_admin_id=authenticated.admin.id,
        org_id=authenticated.admin.org_id,
        actor_role=AdminRole.ORG_ADMIN.value,
        category="security",
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()
    return {"ok": True, "recovery_codes": recovery_codes}


@auth_router.delete("/sessions/{session_id}")
def revoke_org_admin_session(
    session_id: int,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    authenticated = _require_org_admin_authentication(request, db)
    target = (
        db.query(OrgAdminSession)
        .filter(
            OrgAdminSession.id == session_id,
            OrgAdminSession.admin_id == authenticated.admin.id,
            OrgAdminSession.revoked_at.is_(None),
        )
        .first()
    )
    if target is None:
        raise HTTPException(status_code=404, detail="Session not found")
    target.revoked_at = datetime.utcnow()
    is_current = target.id == authenticated.session.id
    audit.log_operation(
        db,
        action="org_admin.session_revoked",
        entity_type="org_admin_session",
        entity_id=target.id,
        actor_admin_id=authenticated.admin.id,
        org_id=authenticated.admin.org_id,
        actor_role=AdminRole.ORG_ADMIN.value,
        category="security",
        metadata={"current": is_current},
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()
    if is_current:
        request.session.pop("org_admin_id", None)
        clear_org_admin_session_cookie(response)
    return {"ok": True, "current": is_current}


@auth_router.post("/sessions/revoke-others")
def revoke_other_org_admin_sessions(
    request: Request,
    db: Session = Depends(get_db),
):
    authenticated = _require_org_admin_authentication(request, db)
    now = datetime.utcnow()
    count = (
        db.query(OrgAdminSession)
        .filter(
            OrgAdminSession.admin_id == authenticated.admin.id,
            OrgAdminSession.id != authenticated.session.id,
            OrgAdminSession.revoked_at.is_(None),
        )
        .update({OrgAdminSession.revoked_at: now}, synchronize_session=False)
    )
    audit.log_operation(
        db,
        action="org_admin.other_sessions_revoked",
        entity_type="admin_user",
        entity_id=authenticated.admin.id,
        actor_admin_id=authenticated.admin.id,
        org_id=authenticated.admin.org_id,
        actor_role=AdminRole.ORG_ADMIN.value,
        category="security",
        metadata={"revoked_count": count},
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()
    return {"ok": True, "revoked_count": count}


@auth_router.post("/logout")
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    """Clear the org-admin session."""
    revoke_current_org_admin_persistent_session(request, db)
    db.commit()
    request.session.pop("org_admin_id", None)
    clear_org_admin_session_cookie(response)
    return {"ok": True}


@auth_router.get("/me")
def me(request: Request, db: Session = Depends(get_db)):
    """Return the authenticated org admin profile."""
    authenticated = resolve_org_admin_session(request, db)
    if authenticated is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    admin = authenticated.admin

    return {
        "id": admin.id,
        "email": admin.email,
        "org_id": admin.org_id,
        "role": AdminRole.ORG_ADMIN.value,
        "mfa_enabled": active_totp_factor(db, admin.id) is not None,
        "session_id": authenticated.session.id,
        "organization": {
            "id": admin.organization.id,
            "name": admin.organization.name,
            "slug": admin.organization.slug,
            "accounting_enabled": bool(admin.organization.accounting_enabled),
            "communications_enabled": bool(admin.organization.communications_enabled),
        }
        if admin.organization
        else None,
    }


router.include_router(auth_router)


@router.get("/notifications")
def list_org_admin_notifications(
    request: Request,
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    items = (
        db.query(OrgAdminNotification)
        .filter(
            OrgAdminNotification.admin_user_id == admin.id,
            OrgAdminNotification.org_id == admin.org_id,
        )
        .order_by(
            OrgAdminNotification.created_at.desc(),
            OrgAdminNotification.id.desc(),
        )
        .limit(limit)
        .all()
    )
    unread_count = (
        db.query(func.count(OrgAdminNotification.id))
        .filter(
            OrgAdminNotification.admin_user_id == admin.id,
            OrgAdminNotification.org_id == admin.org_id,
            OrgAdminNotification.is_read.is_(False),
        )
        .scalar()
        or 0
    )
    return {
        "items": [_serialize_org_admin_notification(item) for item in items],
        "unread_count": int(unread_count),
    }


@router.get("/notifications/unread-count")
def get_org_admin_notifications_unread_count(
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    unread_count = (
        db.query(func.count(OrgAdminNotification.id))
        .filter(
            OrgAdminNotification.admin_user_id == admin.id,
            OrgAdminNotification.org_id == admin.org_id,
            OrgAdminNotification.is_read.is_(False),
        )
        .scalar()
        or 0
    )
    return {"unread_count": int(unread_count)}


@router.post("/notifications/{notification_id}/read")
def mark_org_admin_notification_read(
    request: Request,
    notification_id: int,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    notification = (
        db.query(OrgAdminNotification)
        .filter(
            OrgAdminNotification.id == notification_id,
            OrgAdminNotification.admin_user_id == admin.id,
            OrgAdminNotification.org_id == admin.org_id,
        )
        .first()
    )
    if not notification:
        raise HTTPException(status_code=404, detail="Notifica non trovata.")

    if not notification.is_read:
        notification.is_read = True
        notification.read_at = datetime.utcnow()
        if notification.communication_id is not None:
            record_communication_read(
                db, communication_id=notification.communication_id,
                admin_user_id=admin.id, now=notification.read_at,
            )
        db.add(notification)
        db.commit()

    return {"ok": True, "notification": _serialize_org_admin_notification(notification)}


@router.delete("/notifications/{notification_id}")
def delete_org_admin_notification(
    request: Request,
    notification_id: int,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    notification = (
        db.query(OrgAdminNotification)
        .filter(
            OrgAdminNotification.id == notification_id,
            OrgAdminNotification.admin_user_id == admin.id,
            OrgAdminNotification.org_id == admin.org_id,
        )
        .first()
    )
    if not notification:
        raise HTTPException(status_code=404, detail="Notifica non trovata.")

    was_unread = not bool(notification.is_read)
    db.delete(notification)
    db.commit()
    return {"ok": True, "deleted_notification_id": notification_id, "was_unread": was_unread}


@router.post("/notifications/read-all")
def mark_all_org_admin_notifications_read(
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    now = datetime.utcnow()
    communication_notifications = db.query(OrgAdminNotification).filter(
        OrgAdminNotification.admin_user_id == admin.id,
        OrgAdminNotification.org_id == admin.org_id,
        OrgAdminNotification.communication_id.is_not(None),
        OrgAdminNotification.is_read.is_(False),
    ).all()
    for notification in communication_notifications:
        record_communication_read(
            db, communication_id=notification.communication_id,
            admin_user_id=admin.id, now=now,
        )
    updated = (
        db.query(OrgAdminNotification)
        .filter(
            OrgAdminNotification.admin_user_id == admin.id,
            OrgAdminNotification.org_id == admin.org_id,
            OrgAdminNotification.is_read.is_(False),
        )
        .update(
            {
                OrgAdminNotification.is_read: True,
                OrgAdminNotification.read_at: now,
            },
            synchronize_session=False,
        )
    )
    db.commit()
    return {"ok": True, "updated": int(updated or 0)}


class PatchOrgOrganization(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    city: Optional[str] = None
    province: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    website: Optional[str] = None
    max_capacity: Optional[int] = Field(default=None, strict=True, ge=1, le=2_147_483_647)
    address_line1: Optional[str] = None
    address_line2: Optional[str] = None
    postal_code: Optional[str] = None
    country: Optional[str] = None
    wallet_bg_color: Optional[str] = None
    wallet_title_override: Optional[str] = None
    wallet_is_test_prefix: Optional[bool] = None
    clear_wallet_logo: bool = False
    clear_wallet_hero_image: bool = False
    apple_wallet_background_color: Optional[str] = None
    apple_wallet_foreground_color: Optional[str] = None
    apple_wallet_label_color: Optional[str] = None
    apple_wallet_title: Optional[str] = Field(default=None, max_length=40)

    @field_validator(
        "apple_wallet_background_color",
        "apple_wallet_foreground_color",
        "apple_wallet_label_color",
    )
    @classmethod
    def normalize_apple_wallet_color(cls, value):
        color = (value or "").strip().upper()
        if color and not re.fullmatch(r"#[0-9A-F]{6}", color):
            raise ValueError("Il colore deve essere in formato #RRGGBB.")
        return color or None

    @field_validator("apple_wallet_title")
    @classmethod
    def normalize_apple_wallet_title(cls, value):
        title = (value or "").strip()
        if not title.isprintable() and title:
            raise ValueError("Il titolo deve contenere solo caratteri stampabili.")
        return title or None


class PatchOrgMembershipSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    membership_fee_amount: Optional[float] = Field(default=None, gt=0)
    temporary_membership_fee_amount: Optional[float] = Field(default=None, gt=0)
    membership_fee_currency: Optional[str] = Field(default=None, min_length=3, max_length=3, pattern=r"^[A-Z]{3}$")
    temporary_membership_duration_value: Optional[int] = Field(default=None, ge=1, le=8760)
    temporary_membership_duration_unit: Optional[Literal["hours", "days"]] = None
    cash_only_signup_payment: Optional[bool] = None
    card_style: Optional[dict[str, object]] = None

    @field_validator("membership_fee_currency", mode="before")
    @classmethod
    def normalize_currency(cls, value):
        if value is None:
            return None
        if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z]{3}", value.strip()):
            raise ValueError("La valuta deve contenere tre lettere, ad esempio EUR.")
        return value.strip().upper()


class PatchOrgCardStyle(BaseModel):
    model_config = ConfigDict(extra="forbid")

    primary_color: str = Field(default="#5A001F", pattern=r"^#[0-9A-Fa-f]{6}$")
    secondary_color: str = Field(default="#2A0010", pattern=r"^#[0-9A-Fa-f]{6}$")
    accent_color: str = Field(default="#D4B45C", pattern=r"^#[0-9A-Fa-f]{6}$")
    text_color: str = Field(default="#FFFFFF", pattern=r"^#[0-9A-Fa-f]{6}$")
    muted_text_color: str = Field(default="#F5D66D", pattern=r"^#[0-9A-Fa-f]{6}$")
    font_family: Literal["classic", "modern", "serif"] = "classic"
    surface_pattern: Literal["geometric", "soft", "none"] = "geometric"
    logo_mode: Literal["none", "visible", "watermark", "both"] = "watermark"
    logo_position: Literal["top-left", "top-right", "bottom-left", "bottom-right", "center"] = "top-right"
    logo_opacity: float = Field(default=0.18, ge=0, le=1)
    logo_blend: Literal["normal", "soft", "multiply"] = "normal"
    remove_logo_background: bool = False
    back_title: str = Field(default="Verifica tessera", max_length=80)
    back_body: str = Field(default="", max_length=220)
    back_show_member: bool = True


class PutOrgCommunicationSettings(BaseModel):
    sender_email_local_part: Optional[str] = None
    email_from_name_override: Optional[str] = None
    reply_to_email: Optional[str] = None
    booking_whatsapp_reminder_enabled: Optional[bool] = None
    booking_whatsapp_reminder_hours_before: Optional[int] = Field(default=None, ge=1, le=336)
    booking_whatsapp_reminder_template: Optional[str] = Field(default=None, max_length=4000)


class SendOrgCommunicationTestEmailBody(BaseModel):
    to_email: EmailStr


class CreateEmailCampaignBody(BaseModel):
    name: Optional[str] = Field(default=None, max_length=160)
    subject: str = Field(min_length=1, max_length=255)
    body_html: Optional[str] = None
    body_text: Optional[str] = None
    compiled_html: Optional[str] = None
    mjml_source: Optional[str] = None
    grapesjs_project_json: Optional[dict[str, object]] = None
    audience_type: str
    recipient_mode: str = Field(default=RECIPIENT_MODE_ALL_MEMBERS, max_length=40)
    member_ids: list[int] = Field(default_factory=list)
    scheduled_at: Optional[datetime] = None
    design: Optional[dict[str, object]] = None
    linked_form_id: Optional[int] = None
    source_template_id: Optional[int] = None
    template_type: Optional[str] = Field(default=None, max_length=80)
    editor_status: Optional[str] = Field(default=None, max_length=40)


class CreateEmailTemplateBody(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    category: Optional[str] = Field(default=None, max_length=80)
    template_type: Optional[str] = Field(default=None, max_length=80)
    subject: str = Field(min_length=1, max_length=255)
    body_html: Optional[str] = None
    body_text: Optional[str] = None
    compiled_html: Optional[str] = None
    mjml_source: Optional[str] = None
    grapesjs_project_json: Optional[dict[str, object]] = None
    channel: str = Field(default=EMAIL_TEMPLATE_CHANNEL, max_length=40)
    editor_status: Optional[str] = Field(default=None, max_length=40)
    design: Optional[dict[str, object]] = None
    linked_form_id: Optional[int] = None


class UpdateEmailTemplateBody(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    category: Optional[str] = Field(default=None, max_length=80)
    template_type: Optional[str] = Field(default=None, max_length=80)
    subject: str = Field(min_length=1, max_length=255)
    body_html: Optional[str] = None
    body_text: Optional[str] = None
    compiled_html: Optional[str] = None
    mjml_source: Optional[str] = None
    grapesjs_project_json: Optional[dict[str, object]] = None
    channel: str = Field(default=EMAIL_TEMPLATE_CHANNEL, max_length=40)
    is_active: Optional[bool] = None
    editor_status: Optional[str] = Field(default=None, max_length=40)
    design: Optional[dict[str, object]] = None
    linked_form_id: Optional[int] = None


class DuplicateEmailTemplateBody(BaseModel):
    name: Optional[str] = Field(default=None, max_length=160)


class RenderEmailTemplatePreviewBody(BaseModel):
    template_id: Optional[int] = None
    subject: Optional[str] = None
    body_html: Optional[str] = None
    body_text: Optional[str] = None
    compiled_html: Optional[str] = None
    mjml_source: Optional[str] = None
    grapesjs_project_json: Optional[dict[str, object]] = None
    design: Optional[dict[str, object]] = None
    linked_form_id: Optional[int] = None


class SendCommunicationBuilderTestBody(BaseModel):
    to_email: EmailStr
    subject: str = Field(min_length=1, max_length=255)
    body_html: Optional[str] = None
    body_text: Optional[str] = None
    compiled_html: Optional[str] = None
    design: Optional[dict[str, object]] = None
    linked_form_id: Optional[int] = None
    message_name: Optional[str] = Field(default=None, max_length=160)


class CreateCampaignFromTemplateBody(BaseModel):
    template_id: int = Field(ge=1)
    name: Optional[str] = Field(default=None, max_length=160)
    subject: Optional[str] = Field(default=None, max_length=255)
    linked_form_id: Optional[int] = None
    audience_type: str
    recipient_mode: str = Field(default=RECIPIENT_MODE_ALL_MEMBERS, max_length=40)
    member_ids: list[int] = Field(default_factory=list)
    scheduled_at: Optional[datetime] = None
    design: Optional[dict[str, object]] = None


class UpsertWhatsAppAutomationBody(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    form_id: Optional[int] = Field(default=None, ge=1)
    source_type: str = Field(default="public_form", max_length=40)
    trigger_event: str = Field(default="form_submitted", max_length=40)
    recipient_type: str = Field(default="submitter", max_length=40)
    phone_source: str = Field(default="form_field", max_length=40)
    phone_field_key: Optional[str] = Field(default=None, max_length=64)
    custom_phone: Optional[str] = Field(default=None, max_length=40)
    template_name: str = Field(min_length=1, max_length=160)
    template_body: str = Field(min_length=1, max_length=4000)
    is_active: bool = True


class CreateAssociationFormBody(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    description: Optional[str] = None
    accent_color: Optional[str] = Field(default=None, max_length=16)
    submit_button_text: Optional[str] = Field(default=None, max_length=120)
    show_logo: bool = True
    cover_image_url: Optional[str] = None
    page_style: Optional[str] = Field(default="editorial", max_length=40)
    font_preset: Optional[str] = Field(default="classic", max_length=40)
    public_slug: Optional[str] = Field(default=None, max_length=120)
    is_active: bool = False
    visibility: str = Field(default="public", max_length=40)
    success_message: Optional[str] = None
    notification_email: Optional[EmailStr] = None
    allow_multiple_submissions: bool = True
    form_type: str = Field(default="generic", max_length=40)
    member_booking_visibility: Optional[str] = Field(default="hidden", max_length=16)
    member_booking_visible_until: Optional[date] = None
    booking_enabled: bool = False
    booking_requires_manual_confirmation: bool = True
    booking_success_message_override: Optional[str] = None
    booking_notification_enabled: bool = True
    booking_admin_confirmation_email_enabled: bool = True
    booking_admin_confirmation_email_subject: Optional[str] = Field(default=None, max_length=240)
    booking_admin_confirmation_email_body: Optional[str] = None
    booking_auto_assign_enabled: bool = False
    booking_field_mapping: dict[str, str] = Field(default_factory=dict)
    booking_event_date: Optional[date] = None
    booking_event_time: Optional[str] = Field(default=None, max_length=16)
    booking_event_details: Optional[str] = None
    booking_dynamic_events_enabled: bool = False
    booking_availability_mode: str = Field(default="all", max_length=20)
    booking_event_series_ids: list[int] = Field(default_factory=list)
    survey_post_event_enabled: bool = False
    survey_post_event_delay_hours: int = Field(default=2, ge=0, le=336)
    survey_post_event_message_template: Optional[str] = None
    notify_admin_on_submit: bool = True
    send_user_confirmation: bool = True
    whatsapp_auto_reply_enabled: bool = False
    whatsapp_auto_reply_template: Optional[str] = None
    whatsapp_confirmation_template: Optional[str] = None
    whatsapp_rejection_template: Optional[str] = None
    admin_notification_template_id: Optional[int] = None
    user_confirmation_template_id: Optional[int] = None
    create_internal_request: bool = False
    create_booking: bool = False


class UpdateAssociationFormBody(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    description: Optional[str] = None
    accent_color: Optional[str] = Field(default=None, max_length=16)
    submit_button_text: Optional[str] = Field(default=None, max_length=120)
    show_logo: bool = True
    cover_image_url: Optional[str] = None
    page_style: Optional[str] = Field(default="editorial", max_length=40)
    font_preset: Optional[str] = Field(default="classic", max_length=40)
    public_slug: Optional[str] = Field(default=None, max_length=120)
    is_active: bool = False
    visibility: str = Field(default="public", max_length=40)
    success_message: Optional[str] = None
    notification_email: Optional[EmailStr] = None
    allow_multiple_submissions: bool = True
    form_type: str = Field(default="generic", max_length=40)
    member_booking_visibility: Optional[str] = Field(default=None, max_length=16)
    member_booking_visible_until: Optional[date] = None
    booking_enabled: bool = False
    booking_requires_manual_confirmation: bool = True
    booking_success_message_override: Optional[str] = None
    booking_notification_enabled: bool = True
    booking_admin_confirmation_email_enabled: bool = True
    booking_admin_confirmation_email_subject: Optional[str] = Field(default=None, max_length=240)
    booking_admin_confirmation_email_body: Optional[str] = None
    booking_auto_assign_enabled: bool = False
    booking_field_mapping: dict[str, str] = Field(default_factory=dict)
    booking_event_date: Optional[date] = None
    booking_event_time: Optional[str] = Field(default=None, max_length=16)
    booking_event_details: Optional[str] = None
    booking_dynamic_events_enabled: bool = False
    booking_availability_mode: str = Field(default="all", max_length=20)
    booking_event_series_ids: list[int] = Field(default_factory=list)
    survey_post_event_enabled: bool = False
    survey_post_event_delay_hours: int = Field(default=2, ge=0, le=336)
    survey_post_event_message_template: Optional[str] = None
    notify_admin_on_submit: bool = True
    send_user_confirmation: bool = True
    whatsapp_auto_reply_enabled: bool = False
    whatsapp_auto_reply_template: Optional[str] = None
    whatsapp_confirmation_template: Optional[str] = None
    whatsapp_rejection_template: Optional[str] = None
    admin_notification_template_id: Optional[int] = None
    user_confirmation_template_id: Optional[int] = None
    create_internal_request: bool = False
    create_booking: bool = False


class DuplicateAssociationFormBody(BaseModel):
    title: Optional[str] = Field(default=None, max_length=160)
    public_slug: Optional[str] = Field(default=None, max_length=120)


class UpsertAssociationFormFieldBody(BaseModel):
    field_key: Optional[str] = Field(default=None, max_length=64)
    field_type: str = Field(min_length=1, max_length=40)
    label: str = Field(min_length=1, max_length=160)
    placeholder: Optional[str] = None
    help_text: Optional[str] = None
    is_required: bool = False
    sort_order: int = 0
    options: Optional[list[str] | str] = None


class UpdateFormSubmissionStatusBody(BaseModel):
    status: str = Field(min_length=1, max_length=40)
    reason: Optional[str] = None
    whatsapp_message: Optional[str] = None


class UpdateBookingStatusBody(BaseModel):
    status: str = Field(min_length=1, max_length=40)
    room_id: Optional[int] = None
    table_id: Optional[int] = None
    notes: Optional[str] = None
    notify_customer: bool = True
    customer_name: Optional[str] = Field(default=None, max_length=255)
    customer_email: Optional[str] = Field(default=None, max_length=255)
    customer_phone: Optional[str] = Field(default=None, max_length=40)
    booking_date: Optional[date] = None
    booking_time: Optional[str] = Field(default=None, max_length=5)
    party_size: Optional[int] = Field(default=None, ge=1, le=1000)


class UpdateBookingPhoneBody(BaseModel):
    customer_phone: Optional[str] = Field(default=None, max_length=40)


class UpsertBookingEventSeriesBody(BaseModel):
    title: Optional[str] = Field(default=None, max_length=160)
    name: Optional[str] = Field(default=None, max_length=160)
    description: Optional[str] = None
    recurrence_type: str = Field(default="weekly", max_length=20)
    weekday: Optional[int] = Field(default=None, ge=0, le=6)
    event_date: Optional[date] = None
    specific_date: Optional[date] = None
    is_active: bool = True
    is_default: bool = False
    is_closed: bool = False
    time_slots: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def require_title_or_legacy_name(self) -> "UpsertBookingEventSeriesBody":
        title = (self.title or self.name or "").strip()
        if not title:
            raise ValueError("Inserisci il nome della serata prenotabile.")
        self.title = title
        return self


class CreateRoomBody(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    is_active: bool = True


class UpdateRoomBody(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    is_active: bool = True


class CreateRoomTableBody(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    capacity: int = Field(default=2, ge=1, le=100)
    shape: str = Field(default="round", min_length=1, max_length=40)
    pos_x: int = Field(default=80, ge=0, le=4000)
    pos_y: int = Field(default=80, ge=0, le=4000)
    width: Optional[int] = Field(default=None, ge=40, le=600)
    height: Optional[int] = Field(default=None, ge=40, le=600)
    is_active: bool = True
    is_out_of_service: bool = False


class UpdateRoomTableBody(BaseModel):
    room_id: int = Field(ge=1)
    name: str = Field(min_length=1, max_length=120)
    capacity: int = Field(default=2, ge=1, le=100)
    shape: str = Field(default="round", min_length=1, max_length=40)
    pos_x: int = Field(default=80, ge=0, le=4000)
    pos_y: int = Field(default=80, ge=0, le=4000)
    width: Optional[int] = Field(default=None, ge=40, le=600)
    height: Optional[int] = Field(default=None, ge=40, le=600)
    is_active: bool = True
    is_out_of_service: bool = False


class SaveRoomMapBody(BaseModel):
    positions: list[dict[str, int | None]] = Field(default_factory=list)


class AssignBookingTableBody(BaseModel):
    room_id: Optional[int] = None
    table_id: Optional[int] = None


def _normalize_event_slot_time(value: str) -> str:
    normalized = str(value or "").strip()[:5]
    if not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", normalized):
        raise HTTPException(status_code=422, detail="Orario serata non valido.")
    return normalized


def _serialize_booking_event_series(series: BookingEventSeries) -> dict[str, object]:
    return {
        "id": series.id,
        "association_id": series.association_id,
        "title": series.title,
        "name": series.title,
        "description": series.description,
        "recurrence_type": series.recurrence_type,
        "weekday": series.weekday,
        "event_date": series.event_date.isoformat() if series.event_date else None,
        "specific_date": series.event_date.isoformat() if series.event_date else None,
        "is_active": bool(series.is_active),
        "is_default": bool(getattr(series, "is_default", False)),
        "is_closed": bool(getattr(series, "is_closed", False)),
        "time_slots": [
            {
                "id": slot.id,
                "event_series_id": series.id,
                "start_time": slot.start_time,
                "time": str(slot.start_time)[:5],
                "is_active": bool(slot.is_active),
                "sort_order": slot.sort_order,
            }
            for slot in list(series.time_slots or [])
        ],
        "created_at": series.created_at.isoformat() if series.created_at else None,
        "updated_at": series.updated_at.isoformat() if series.updated_at else None,
    }


@router.get("/organization")
def get_organization_detail(
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    org = admin.organization
    return _serialize_org_admin_organization(request, org)


@router.get("/organization/enrollment-qr")
def get_org_enrollment_qr(
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return build_enrollment_qr(admin.organization, request)


@router.get("/organization/membership-settings")
def get_org_membership_settings(
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return _serialize_org_membership_settings(admin.organization)


@router.patch("/organization/membership-settings")
def patch_org_membership_settings(
    request: Request,
    body: PatchOrgMembershipSettings,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    org = admin.organization
    updates = body.model_dump(exclude_unset=True)
    changed_fields: dict[str, object] = {}

    if "membership_fee_amount" in updates:
        org.membership_fee_amount = quantize_membership_amount(updates["membership_fee_amount"])
        changed_fields["membership_fee_amount"] = membership_amount_to_float(org.membership_fee_amount)

    if "membership_fee_currency" in updates:
        currency = str(updates["membership_fee_currency"] or "").strip().upper()
        if not currency:
            raise HTTPException(status_code=422, detail="Valuta quota obbligatoria.")
        org.membership_fee_currency = currency
        changed_fields["membership_fee_currency"] = currency

    if "cash_only_signup_payment" in updates:
        cash_only = bool(updates["cash_only_signup_payment"])
        if cash_only and organization_requires_membership_payment(org):
            raise HTTPException(
                status_code=409,
                detail=(
                    "Disattiva prima il pagamento online obbligatorio: "
                    "la modalità solo contanti non può essere attiva insieme a SumUp obbligatorio."
                ),
            )
        org.cash_only_signup_payment = cash_only
        changed_fields["cash_only_signup_payment"] = cash_only

    if organization_allows_custom_membership_types(org):
        if "temporary_membership_fee_amount" in updates:
            org.temporary_membership_fee_amount = quantize_membership_amount(
                updates["temporary_membership_fee_amount"]
            )
            changed_fields["temporary_membership_fee_amount"] = membership_amount_to_float(
                org.temporary_membership_fee_amount
            )
        if "temporary_membership_duration_value" in updates:
            org.temporary_membership_duration_value = int(updates["temporary_membership_duration_value"])
            changed_fields["temporary_membership_duration_value"] = org.temporary_membership_duration_value
        if "temporary_membership_duration_unit" in updates:
            org.temporary_membership_duration_unit = normalize_temporary_duration_unit(
                updates["temporary_membership_duration_unit"]
            )
            changed_fields["temporary_membership_duration_unit"] = org.temporary_membership_duration_unit

    if "card_style" in updates:
        locked = (getattr(org, "slug", "") or "").strip().lower() in {"oasi-2", "golden-age-club"}
        if locked:
            raise HTTPException(status_code=403, detail="Design tessera bloccato per questa associazione.")
        style = PatchOrgCardStyle.model_validate(updates["card_style"]).model_dump()
        org.card_style_json = json.dumps(style, ensure_ascii=False, separators=(",", ":"))
        changed_fields["card_style"] = style

    db.add(org)
    db.commit()
    db.refresh(org)

    audit.log_operation(
        db,
        action="org.membership_settings.update",
        entity_type="organization",
        entity_id=org.id,
        actor_admin_id=admin.id,
        actor_role="org_admin",
        metadata=changed_fields,
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()
    return {"ok": True, "settings": _serialize_org_membership_settings(org)}


@router.get("/shared-documents")
def list_org_shared_documents(
    request: Request,
    kind: str = Query(default="general"),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    normalized_kind = (kind or "").strip().lower()
    if normalized_kind not in _ORG_SHARED_DOCUMENT_KINDS:
        raise HTTPException(status_code=422, detail="Tipo documento non valido.")
    if normalized_kind == "accounting" and not bool(admin.organization.accounting_enabled):
        raise HTTPException(status_code=403, detail="Contabilità non abilitata.")

    documents = (
        db.query(OrganizationSharedDocument)
        .join(
            OrganizationSharedDocumentAssignment,
            OrganizationSharedDocumentAssignment.document_id == OrganizationSharedDocument.id,
        )
        .filter(
            OrganizationSharedDocumentAssignment.association_id == admin.org_id,
            OrganizationSharedDocument.kind == normalized_kind,
        )
        .order_by(
            OrganizationSharedDocument.created_at.desc(),
            OrganizationSharedDocument.id.desc(),
        )
        .all()
    )
    return {
        "items": [_serialize_org_shared_document(document) for document in documents],
        "total": len(documents),
    }


@router.get("/shared-documents/{document_id}/download")
def download_org_shared_document(
    request: Request,
    document_id: int,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    assignment = (
        db.query(OrganizationSharedDocumentAssignment)
        .join(
            OrganizationSharedDocument,
            OrganizationSharedDocument.id == OrganizationSharedDocumentAssignment.document_id,
        )
        .filter(
            OrganizationSharedDocumentAssignment.document_id == document_id,
            OrganizationSharedDocumentAssignment.association_id == admin.org_id,
        )
        .first()
    )
    if not assignment or not assignment.document:
        raise HTTPException(status_code=404, detail="Documento non trovato.")

    document = assignment.document
    if document.kind == "accounting" and not bool(admin.organization.accounting_enabled):
        raise HTTPException(status_code=403, detail="Contabilità non abilitata.")

    full_path = os.path.join(settings.UPLOAD_DIR, document.rel_path)
    if not os.path.exists(full_path):
        raise HTTPException(status_code=404, detail="File non trovato su disco.")

    return FileResponse(
        full_path,
        filename=document.original_filename,
        media_type=document.mime_type or "application/octet-stream",
        content_disposition_type="attachment",
    )


@router.get("/accounting/archive")
def get_org_admin_accounting_archive(
    request: Request,
    q: Optional[str] = Query(default=None),
    folder_id: Optional[int] = Query(default=None),
    category_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    if not bool(admin.organization.accounting_enabled):
        raise HTTPException(status_code=403, detail="Contabilità non abilitata.")

    ensure_accounting_seed_data(db)

    folder_query = (
        db.query(AccountingFolder)
        .filter(AccountingFolder.org_id.is_(None), AccountingFolder.is_active.is_(True))
        .order_by(
            AccountingFolder.sort_order.asc(),
            AccountingFolder.year.is_(None).asc(),
            AccountingFolder.year.desc(),
            AccountingFolder.name.asc(),
            AccountingFolder.id.asc(),
        )
    )
    category_query = (
        db.query(AccountingCategory)
        .filter(
            AccountingCategory.org_id.is_(None),
            AccountingCategory.is_active.is_(True),
        )
        .order_by(
            AccountingCategory.sort_order.asc(),
            AccountingCategory.name.asc(),
            AccountingCategory.id.asc(),
        )
    )
    folders = folder_query.all()
    categories = category_query.all()

    document_query = (
        db.query(AccountingDocument)
        .options(
            joinedload(AccountingDocument.folder),
            joinedload(AccountingDocument.category),
            joinedload(AccountingDocument.share_links),
        )
        .join(AccountingFolder, AccountingFolder.id == AccountingDocument.folder_id)
        .join(AccountingCategory, AccountingCategory.id == AccountingDocument.category_id)
        .filter(
            AccountingDocument.org_id == admin.org_id,
            AccountingFolder.is_active.is_(True),
            AccountingCategory.is_active.is_(True),
        )
    )
    normalized_q = _normalize_optional_text(q)
    if normalized_q:
        pattern = f"%{normalized_q}%"
        document_query = document_query.filter(
            or_(
                AccountingDocument.title.ilike(pattern),
                AccountingDocument.description.ilike(pattern),
                AccountingDocument.original_filename.ilike(pattern),
            )
        )
    if folder_id is not None:
        document_query = document_query.filter(AccountingDocument.folder_id == folder_id)
    if category_id is not None:
        document_query = document_query.filter(
            AccountingDocument.category_id == category_id
        )

    documents = (
        document_query.order_by(
            AccountingFolder.sort_order.asc(),
            AccountingCategory.sort_order.asc(),
            AccountingDocument.created_at.desc(),
            AccountingDocument.id.desc(),
        ).all()
    )

    grouped: dict[int, dict[str, object]] = {}
    for document in documents:
        if document.folder is None or document.category is None:
            continue
        folder_bucket = grouped.setdefault(
            document.folder.id,
            {
                "id": document.folder.id,
                "name": document.folder.name,
                "slug": document.folder.slug,
                "year": document.folder.year,
                "sort_order": document.folder.sort_order,
                "categories_map": {},
            },
        )
        categories_map = folder_bucket["categories_map"]
        category_bucket = categories_map.setdefault(
            document.category.id,
            {
                "id": document.category.id,
                "code": document.category.code,
                "name": document.category.name,
                "is_system": bool(document.category.is_system),
                "sort_order": document.category.sort_order,
                "documents": [],
            },
        )
        category_bucket["documents"].append(
            _serialize_org_admin_accounting_document(request, document)
        )

    folder_items = []
    for folder in folders:
        bucket = grouped.get(folder.id)
        if bucket is None:
            continue
        categories_map = bucket.pop("categories_map")
        category_items = sorted(
            categories_map.values(),
            key=lambda item: (item["sort_order"], item["name"], item["id"]),
        )
        folder_items.append(
            {
                **bucket,
                "document_count": sum(
                    len(item["documents"]) for item in category_items
                ),
                "categories": category_items,
            }
        )

    return {
        "items": folder_items,
        "filters": {
            "folders": [
                {
                    "id": folder.id,
                    "name": folder.name,
                    "year": folder.year,
                    "slug": folder.slug,
                }
                for folder in folders
            ],
            "categories": [
                {
                    "id": category.id,
                    "name": category.name,
                    "code": category.code,
                    "is_system": bool(category.is_system),
                }
                for category in categories
            ],
            "selected_folder_id": folder_id,
            "selected_category_id": category_id,
            "query": normalized_q,
        },
        "total_documents": len(documents),
    }


@router.get("/accounting/documents/{document_id}/preview")
def preview_org_admin_accounting_document(
    document_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    if not bool(admin.organization.accounting_enabled):
        raise HTTPException(status_code=403, detail="Contabilità non abilitata.")
    document = _get_org_admin_accounting_document_or_404(
        db,
        admin=admin,
        document_id=document_id,
    )
    if not accounting_document_preview_available(document):
        raise HTTPException(
            status_code=409,
            detail="Preview web non disponibile per questo file.",
        )
    return build_accounting_file_response(
        document,
        content_disposition_type="inline",
    )


@router.get("/accounting/documents/{document_id}/download")
def download_org_admin_accounting_document(
    document_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    if not bool(admin.organization.accounting_enabled):
        raise HTTPException(status_code=403, detail="Contabilità non abilitata.")
    document = _get_org_admin_accounting_document_or_404(
        db,
        admin=admin,
        document_id=document_id,
    )
    return build_accounting_file_response(
        document,
        content_disposition_type="attachment",
    )


@router.post("/accounting/documents/{document_id}/share-links", status_code=201)
def create_org_admin_accounting_share_link(
    document_id: int,
    body: CreateAccountingShareLinkBody,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    if not bool(admin.organization.accounting_enabled):
        raise HTTPException(status_code=403, detail="Contabilità non abilitata.")
    document = _get_org_admin_accounting_document_or_404(
        db,
        admin=admin,
        document_id=document_id,
    )
    expires_at = None
    if body.expires_in_days is not None:
        expires_at = datetime.utcnow() + timedelta(days=body.expires_in_days)
    link = create_accounting_share_link(
        db,
        document=document,
        created_by_admin_id=admin.id,
        expires_at=expires_at,
    )
    db.commit()
    db.refresh(link)
    return {"share_link": _serialize_org_admin_accounting_share_link(request, link)}


@router.get("/accounting/documents/{document_id}/share-links")
def list_org_admin_accounting_share_links(
    document_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    if not bool(admin.organization.accounting_enabled):
        raise HTTPException(status_code=403, detail="Contabilità non abilitata.")
    document = _get_org_admin_accounting_document_or_404(
        db,
        admin=admin,
        document_id=document_id,
    )
    items = [
        _serialize_org_admin_accounting_share_link(request, link)
        for link in sorted(
            document.share_links or [],
            key=lambda item: (item.created_at or datetime.min),
            reverse=True,
        )
        if link.revoked_at is None
        and (link.expires_at is None or link.expires_at > datetime.utcnow())
    ]
    return {"items": items, "total": len(items)}


@router.post("/accounting/share-links/{share_link_id}/revoke")
def revoke_org_admin_accounting_share_link(
    share_link_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    if not bool(admin.organization.accounting_enabled):
        raise HTTPException(status_code=403, detail="Contabilità non abilitata.")
    share_link = (
        db.query(AccountingShareLink)
        .join(AccountingDocument, AccountingDocument.id == AccountingShareLink.document_id)
        .filter(
            AccountingShareLink.id == share_link_id,
            AccountingDocument.org_id == admin.org_id,
        )
        .first()
    )
    if share_link is None:
        raise HTTPException(status_code=404, detail="Link di condivisione non trovato.")
    if share_link.revoked_at is None:
        share_link.revoked_at = datetime.utcnow()
        db.add(share_link)
        db.commit()
    return {"ok": True, "share_link_id": share_link_id}


@router.patch("/organization")
def patch_organization(
    request: Request,
    body: PatchOrgOrganization,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    org = admin.organization
    update_data = body.model_dump(exclude_unset=True)

    if update_data.pop("clear_wallet_logo", False):
        update_data["wallet_logo_url"] = None
    if update_data.pop("clear_wallet_hero_image", False):
        update_data["wallet_hero_image_url"] = None

    if "wallet_bg_color" in update_data:
        raw_color = str(update_data.get("wallet_bg_color") or "").strip()
        if raw_color == "":
            update_data["wallet_bg_color"] = None
        else:
            is_hex = (
                len(raw_color) == 7
                and raw_color.startswith("#")
                and all(ch in "0123456789abcdefABCDEF" for ch in raw_color[1:])
            )
            if not is_hex:
                raise HTTPException(
                    status_code=422,
                    detail="wallet_bg_color deve essere in formato #RRGGBB",
                )
            update_data["wallet_bg_color"] = raw_color.upper()

    if "wallet_title_override" in update_data:
        raw_title = str(update_data.get("wallet_title_override") or "").strip()
        update_data["wallet_title_override"] = _normalize_tag_culture(raw_title) or None

    if "name" in update_data:
        update_data["name"] = _normalize_tag_culture(update_data.get("name"))

    for key, value in update_data.items():
        setattr(org, key, value)

    db.commit()
    db.refresh(org)

    audit.log_operation(
        db,
        action="org.update",
        entity_type="organization",
        entity_id=org.id,
        actor_admin_id=admin.id,
        actor_role="org_admin",
        metadata=update_data,
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()

    return {
        "ok": True,
        "organization": _serialize_org_admin_organization(request, org),
    }


@router.get("/communications/settings")
def get_communications_settings(
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return _serialize_org_admin_communications_settings(admin.organization)


@router.get("/communications/usage")
def get_communications_usage(
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    _require_active_communications_module(admin.organization)
    return calculate_org_monthly_email_usage(db, org_id=admin.org_id)


@router.put("/communications/settings")
def put_communications_settings(
    request: Request,
    body: PutOrgCommunicationSettings,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    org = admin.organization
    _require_active_communications_module(org)
    update_data = _normalize_org_communications_update(body.model_dump(exclude_unset=True))

    for key, value in update_data.items():
        setattr(org, key, value)

    db.commit()
    db.refresh(org)

    audit.log_operation(
        db,
        action="org.communications_settings.update",
        entity_type="organization",
        entity_id=org.id,
        actor_admin_id=admin.id,
        actor_role="org_admin",
        metadata=update_data,
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()

    return {
        "ok": True,
        "settings": _serialize_org_admin_communications_settings(org),
    }


@router.post("/communications/test-email")
def send_communications_test_email(
    request: Request,
    body: SendOrgCommunicationTestEmailBody,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    org = admin.organization
    _require_active_communications_module(org)
    try:
        provider_message_id = send_test_email_now(
            organization=org,
            to_email=str(body.to_email),
            requested_by_user_id=admin.id,
        )
    except PermanentEmailDeliveryError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except RetryableEmailDeliveryError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    sender = resolve_email_sender(mode="association", association=org)
    return {
        "ok": True,
        "provider_message_id": provider_message_id,
        "sender": _serialize_communications_sender(sender),
        "message": "Email di test inviata correttamente.",
    }


@router.get("/communications/templates")
def list_communication_templates(
    request: Request,
    scope: str = Query(default="all"),
    include_inactive: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    normalized_scope = normalize_template_scope(scope)
    query = (
        db.query(EmailTemplate)
        .options(
            joinedload(EmailTemplate.linked_form).joinedload(AssociationForm.organization),
        )
        .filter(EmailTemplate.channel == EMAIL_TEMPLATE_CHANNEL)
        .order_by(
            EmailTemplate.is_system.desc(),
            EmailTemplate.name.asc(),
            EmailTemplate.id.desc(),
        )
    )
    if normalized_scope == "system":
        query = query.filter(EmailTemplate.is_system.is_(True))
    elif normalized_scope == "association":
        query = query.filter(
            EmailTemplate.is_system.is_(False),
            EmailTemplate.association_id == admin.org_id,
        )
    else:
        query = query.filter(
            or_(
                EmailTemplate.is_system.is_(True),
                EmailTemplate.association_id == admin.org_id,
            )
        )
    if not include_inactive:
        query = query.filter(EmailTemplate.is_active.is_(True))

    items = query.all()
    return {
        "items": [_serialize_email_template(item) for item in items],
        "total": len(items),
        "scope": normalized_scope,
    }


@router.post("/communications/templates", status_code=201)
def create_communication_template(
    request: Request,
    body: CreateEmailTemplateBody,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    _require_active_communications_module(admin.organization)
    body_html, body_text, compiled_html = _resolve_email_builder_bodies(
        body_html=body.body_html,
        body_text=body.body_text,
        compiled_html=body.compiled_html,
    )
    template = EmailTemplate(
        association_id=admin.org_id,
        is_system=False,
        name=_normalize_template_name(body.name),
        category=_normalize_optional_text(body.category),
        template_type=normalize_email_template_type(body.template_type or body.category),
        subject=_normalize_template_subject(body.subject),
        body_html=body_html,
        body_text=body_text,
        editor_status=normalize_email_editor_status(body.editor_status or EMAIL_EDITOR_STATUS_DRAFT),
        design_json=normalize_email_design(body.design),
        grapesjs_project_json=body.grapesjs_project_json,
        mjml_source=_normalize_optional_text(body.mjml_source),
        compiled_html=compiled_html,
        linked_form_id=(
            _resolve_optional_linked_form_for_admin(db, admin=admin, form_id=body.linked_form_id).id
            if body.linked_form_id
            else None
        ),
        channel=normalize_template_channel(body.channel),
        is_active=True,
        created_by_user_id=admin.id,
    )
    db.add(template)
    db.commit()
    db.refresh(template)
    return {
        "ok": True,
        "template": _serialize_email_template(template, include_body=True),
    }


@router.get("/communications/templates/variables")
def get_communication_template_variables(
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    fake_context = build_template_context(association=admin.organization, fake=True)
    return {
        "items": AVAILABLE_TEMPLATE_VARIABLES,
        "fake_context": fake_context,
    }


@router.post("/communications/templates/preview")
def preview_communication_template(
    request: Request,
    body: RenderEmailTemplatePreviewBody,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    _require_active_communications_module(admin.organization)
    template = None
    if body.template_id is not None:
        template = _get_email_template_for_admin(db, admin=admin, template_id=body.template_id)

    subject = _normalize_optional_text(body.subject) or (template.subject if template else None)
    body_html = _normalize_optional_text(body.body_html) if body.body_html is not None else (
        template.body_html if template else None
    )
    body_text = _normalize_optional_text(body.body_text) if body.body_text is not None else (
        template.body_text if template else None
    )
    compiled_html = _normalize_optional_text(body.compiled_html) if body.compiled_html is not None else (
        getattr(template, "compiled_html", None) if template else None
    )
    if subject is None:
        raise HTTPException(status_code=422, detail="Oggetto template obbligatorio.")
    linked_form = (
        _resolve_optional_linked_form_for_admin(db, admin=admin, form_id=body.linked_form_id)
        if body.linked_form_id is not None
        else getattr(template, "linked_form", None)
    )
    design = normalize_email_design(body.design if body.design is not None else getattr(template, "design_json", None))
    body_html, body_text, compiled_html = _resolve_email_builder_bodies(
        body_html=body_html,
        body_text=body_text,
        compiled_html=compiled_html,
    )
    rendered = render_template_content(
        subject=subject,
        body_html=compiled_html or body_html,
        body_text=body_text,
        association=admin.organization,
        fake=True,
        extra_context={
            "titolo_form": linked_form.title if linked_form is not None else "",
            "link_form_collegato": build_linked_form_url(
                association=admin.organization,
                linked_form=linked_form,
            ) or "",
        },
    )
    rendered = decorate_rendered_email(
        rendered,
        association=admin.organization,
        design=design,
        linked_form=linked_form,
    )
    return {
        "preview": {
            "subject": rendered.subject,
            "body_html": rendered.body_html,
            "body_text": rendered.body_text,
            "compiled_html": compiled_html,
        },
        "fake_context": rendered.context,
    }


@router.get("/communications/templates/{template_id}")
def get_communication_template_detail(
    template_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    template = _get_email_template_for_admin(db, admin=admin, template_id=template_id)
    return {
        "template": _serialize_email_template(template, include_body=True),
    }


@router.put("/communications/templates/{template_id}")
def update_communication_template(
    template_id: int,
    request: Request,
    body: UpdateEmailTemplateBody,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    _require_active_communications_module(admin.organization)
    template = _get_email_template_for_admin(db, admin=admin, template_id=template_id)
    if template.is_system:
        raise HTTPException(
            status_code=409,
            detail="I template di sistema non possono essere modificati direttamente.",
        )
    if template.association_id != admin.org_id:
        raise HTTPException(status_code=404, detail="Template non trovato.")

    body_html, body_text, compiled_html = _resolve_email_builder_bodies(
        body_html=body.body_html,
        body_text=body.body_text,
        compiled_html=body.compiled_html,
    )
    template.name = _normalize_template_name(body.name)
    template.category = _normalize_optional_text(body.category)
    template.template_type = normalize_email_template_type(body.template_type or body.category or template.category)
    template.subject = _normalize_template_subject(body.subject)
    template.body_html = body_html
    template.body_text = body_text
    template.editor_status = normalize_email_editor_status(body.editor_status or getattr(template, "editor_status", None))
    template.design_json = normalize_email_design(body.design)
    template.grapesjs_project_json = body.grapesjs_project_json
    template.mjml_source = _normalize_optional_text(body.mjml_source)
    template.compiled_html = compiled_html
    template.linked_form_id = (
        _resolve_optional_linked_form_for_admin(db, admin=admin, form_id=body.linked_form_id).id
        if body.linked_form_id
        else None
    )
    template.channel = normalize_template_channel(body.channel)
    if body.is_active is not None:
        template.is_active = bool(body.is_active)
    db.commit()
    db.refresh(template)
    return {
        "ok": True,
        "template": _serialize_email_template(template, include_body=True),
    }


@router.post("/communications/templates/{template_id}/duplicate", status_code=201)
def duplicate_communication_template(
    template_id: int,
    request: Request,
    body: DuplicateEmailTemplateBody,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    _require_active_communications_module(admin.organization)
    template = _get_email_template_for_admin(db, admin=admin, template_id=template_id)
    duplicate = EmailTemplate(
        association_id=admin.org_id,
        is_system=False,
        name=_normalize_template_name(body.name or f"{template.name} (copia)"),
        category=template.category,
        template_type=getattr(template, "template_type", None) or normalize_email_template_type(template.category),
        subject=template.subject,
        body_html=template.body_html,
        body_text=template.body_text,
        editor_status=getattr(template, "editor_status", None) or EMAIL_EDITOR_STATUS_DRAFT,
        design_json=normalize_email_design(getattr(template, "design_json", None)),
        grapesjs_project_json=getattr(template, "grapesjs_project_json", None),
        mjml_source=getattr(template, "mjml_source", None),
        compiled_html=getattr(template, "compiled_html", None),
        linked_form_id=getattr(template, "linked_form_id", None),
        channel=template.channel,
        is_active=True,
        created_by_user_id=admin.id,
    )
    db.add(duplicate)
    db.commit()
    db.refresh(duplicate)
    return {
        "ok": True,
        "template": _serialize_email_template(duplicate, include_body=True),
    }


@router.post("/communications/templates/{template_id}/archive")
def archive_communication_template(
    template_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    _require_active_communications_module(admin.organization)
    template = _get_email_template_for_admin(db, admin=admin, template_id=template_id)
    if template.is_system:
        raise HTTPException(
            status_code=409,
            detail="I template di sistema non possono essere archiviati.",
        )
    if template.association_id != admin.org_id:
        raise HTTPException(status_code=404, detail="Template non trovato.")

    template.is_active = False
    db.commit()
    db.refresh(template)
    return {
        "ok": True,
        "template": _serialize_email_template(template, include_body=True),
    }


@router.delete("/communications/templates/{template_id}")
def delete_communication_template(
    template_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    _require_active_communications_module(admin.organization)
    template = _get_email_template_for_admin(db, admin=admin, template_id=template_id)
    if template.is_system:
        raise HTTPException(
            status_code=409,
            detail="I template di sistema non possono essere eliminati.",
        )
    if template.association_id != admin.org_id:
        raise HTTPException(status_code=404, detail="Template non trovato.")

    db.delete(template)
    db.commit()
    return {"ok": True}


@router.get("/communications/assets")
def list_communication_assets(
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    items = (
        db.query(EmailBuilderAsset)
        .filter(EmailBuilderAsset.association_id == admin.org_id)
        .order_by(EmailBuilderAsset.created_at.desc(), EmailBuilderAsset.id.desc())
        .all()
    )
    return {
        "items": [_serialize_email_builder_asset(item) for item in items],
        "total": len(items),
    }


@router.post("/communications/assets", status_code=201)
async def upload_communication_asset(
    request: Request,
    file: UploadFile = File(...),
    name: Optional[str] = Form(default=None),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    _require_active_communications_module(admin.organization)
    enforce_email_builder_asset_request_size_from_headers(request.headers)
    rel_path, size_bytes, _sha = await save_email_builder_asset_file(file, org_id=admin.org_id)
    public_url = f"/uploads/{rel_path.replace(os.sep, '/')}"
    asset = EmailBuilderAsset(
        association_id=admin.org_id,
        created_by_user_id=admin.id,
        name=(name or file.filename or "Asset builder").strip()[:160] or "Asset builder",
        file_name=(file.filename or "asset").strip()[:255] or "asset",
        mime_type=file.content_type or "application/octet-stream",
        size_bytes=size_bytes,
        storage_path=rel_path.replace(os.sep, "/"),
        public_url=public_url,
    )
    db.add(asset)
    db.commit()
    db.refresh(asset)
    return {"ok": True, "asset": _serialize_email_builder_asset(asset)}


@router.delete("/communications/assets/{asset_id}")
def delete_communication_asset(
    asset_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    _require_active_communications_module(admin.organization)
    asset = (
        db.query(EmailBuilderAsset)
        .filter(
            EmailBuilderAsset.id == asset_id,
            EmailBuilderAsset.association_id == admin.org_id,
        )
        .first()
    )
    if asset is None:
        raise HTTPException(status_code=404, detail="Asset non trovato.")

    enqueue_file_deletion(db, asset.storage_path)
    db.delete(asset)
    db.commit()
    return {"ok": True, "deleted_asset_id": asset_id}


@router.get("/communications/whatsapp/automations")
def list_whatsapp_automations(
    request: Request,
    form_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    automations_query = (
        db.query(WhatsAppAutomation)
        .options(
            joinedload(WhatsAppAutomation.form).joinedload(AssociationForm.organization),
        )
        .filter(WhatsAppAutomation.association_id == admin.org_id)
        .order_by(
            WhatsAppAutomation.is_active.desc(),
            WhatsAppAutomation.updated_at.desc(),
            WhatsAppAutomation.id.desc(),
        )
    )
    if form_id is not None:
        automations_query = automations_query.filter(WhatsAppAutomation.form_id == form_id)
    items = automations_query.all()
    return {
        "items": [serialize_whatsapp_automation(item) for item in items],
        "total": len(items),
        "phone_source_options": sorted(ALLOWED_WHATSAPP_PHONE_SOURCES),
        "recipient_options": sorted(ALLOWED_WHATSAPP_RECIPIENTS),
        "source_options": sorted(ALLOWED_WHATSAPP_SOURCES),
        "trigger_options": sorted(ALLOWED_WHATSAPP_TRIGGERS),
    }


@router.post("/communications/whatsapp/automations", status_code=201)
def create_whatsapp_automation(
    request: Request,
    body: UpsertWhatsAppAutomationBody,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    _require_active_communications_module(admin.organization)
    form = _resolve_optional_linked_form_for_admin(db, admin=admin, form_id=body.form_id)
    automation = WhatsAppAutomation(
        association_id=admin.org_id,
        created_by_user_id=admin.id,
    )
    apply_whatsapp_automation_updates(
        automation,
        form=form,
        name=body.name,
        source_type=body.source_type,
        trigger_event=body.trigger_event,
        recipient_type=body.recipient_type,
        phone_source=body.phone_source,
        phone_field_key=body.phone_field_key,
        custom_phone=body.custom_phone,
        template_name=body.template_name,
        template_body=body.template_body,
        is_active=body.is_active,
    )
    db.add(automation)
    db.commit()
    db.refresh(automation)
    return {"ok": True, "automation": serialize_whatsapp_automation(automation)}


@router.put("/communications/whatsapp/automations/{automation_id}")
def update_whatsapp_automation(
    automation_id: int,
    request: Request,
    body: UpsertWhatsAppAutomationBody,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    _require_active_communications_module(admin.organization)
    automation = (
        db.query(WhatsAppAutomation)
        .options(
            joinedload(WhatsAppAutomation.form).joinedload(AssociationForm.organization),
        )
        .filter(
            WhatsAppAutomation.id == automation_id,
            WhatsAppAutomation.association_id == admin.org_id,
        )
        .first()
    )
    if automation is None:
        raise HTTPException(status_code=404, detail="Automazione WhatsApp non trovata.")
    form = _resolve_optional_linked_form_for_admin(db, admin=admin, form_id=body.form_id)
    apply_whatsapp_automation_updates(
        automation,
        form=form,
        name=body.name,
        source_type=body.source_type,
        trigger_event=body.trigger_event,
        recipient_type=body.recipient_type,
        phone_source=body.phone_source,
        phone_field_key=body.phone_field_key,
        custom_phone=body.custom_phone,
        template_name=body.template_name,
        template_body=body.template_body,
        is_active=body.is_active,
    )
    db.commit()
    db.refresh(automation)
    return {"ok": True, "automation": serialize_whatsapp_automation(automation)}


@router.delete("/communications/whatsapp/automations/{automation_id}")
def delete_whatsapp_automation(
    automation_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    _require_active_communications_module(admin.organization)
    automation = (
        db.query(WhatsAppAutomation)
        .filter(
            WhatsAppAutomation.id == automation_id,
            WhatsAppAutomation.association_id == admin.org_id,
        )
        .first()
    )
    if automation is None:
        raise HTTPException(status_code=404, detail="Automazione WhatsApp non trovata.")

    db.delete(automation)
    db.commit()
    return {"ok": True, "deleted_automation_id": automation_id}


@router.get("/communications/audience-estimate")
def get_communications_audience_estimate(
    request: Request,
    audience_type: str = Query(...),
    template_type: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    _require_active_communications_module(admin.organization)
    normalized_audience = (audience_type or "").strip()
    # Calls from older clients did not include a campaign type and historically
    # received the marketing-consented estimate.  New clients pass the already
    # selected type, so service-message estimates include all eligible members.
    normalized_template_type = normalize_email_template_type(
        template_type or "newsletter"
    )
    communication_purpose = communication_purpose_for_template_type(
        normalized_template_type
    )
    recipients = resolve_audience_recipients(
        db,
        association_id=admin.org_id,
        audience_type=normalized_audience,
        require_marketing_consent=communication_purpose == "promotional",
    )
    return {
        "audience_type": normalized_audience,
        "count": len(recipients),
        "template_type": normalized_template_type,
        "communication_purpose": communication_purpose,
        "available_audiences": sorted(ALLOWED_AUDIENCE_TYPES),
    }


@router.get("/communications/member-search")
def search_communications_members(
    request: Request,
    q: Optional[str] = Query(default=None),
    limit: int = Query(default=10, ge=1, le=25),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    _require_active_communications_module(admin.organization)
    query = (
        db.query(Member)
        .filter(
            Member.org_id == admin.org_id,
            Member.deleted_at.is_(None),
        )
        .order_by(Member.last_name.asc(), Member.first_name.asc(), Member.id.desc())
    )
    normalized_query = (q or "").strip()
    if normalized_query:
        pattern = f"%{normalized_query}%"
        query = query.filter(
            or_(
                Member.first_name.ilike(pattern),
                Member.last_name.ilike(pattern),
                Member.email.ilike(pattern),
                cast(Member.card_no, String).ilike(pattern),
            )
        )

    members = query.limit(limit).all()
    current_time = datetime.utcnow()
    return {
        "items": [
            {
                "id": member.id,
                "name": f"{member.first_name} {member.last_name}".strip() or member.email or f"Socio #{member.id}",
                "email": member.email,
                "card_no": member.card_no,
                "card_number": member.card_no,
                "card_namespace": card_namespace(member),
                "card_number_label": card_number_label(member),
                "status": get_member_lifecycle_status(member, now=current_time),
                "is_active": is_member_active(member, now=current_time),
            }
            for member in members
        ],
        "total": len(members),
        "query": normalized_query,
    }


@router.post("/communications/campaigns/from-template", status_code=201)
def create_communications_campaign_from_template(
    request: Request,
    body: CreateCampaignFromTemplateBody,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    _require_active_communications_module(admin.organization)
    template = _resolve_optional_source_template_for_admin(
        db,
        admin=admin,
        template_id=body.template_id,
    )
    if template is None:
        raise HTTPException(status_code=422, detail="Template sorgente obbligatorio.")
    campaign = create_campaign_draft(
        db,
        organization=admin.organization,
        created_by_user_id=admin.id,
        name=body.name or f"{template.name} - campagna",
        subject=body.subject or template.subject,
        body_html=template.body_html,
        body_text=template.body_text,
        audience_type=body.audience_type,
        recipient_mode=body.recipient_mode,
        selected_member_ids=body.member_ids,
        scheduled_at=body.scheduled_at,
        design=body.design or normalize_email_design(getattr(template, "design_json", None)),
        linked_form=_resolve_optional_linked_form_for_admin(
            db,
            admin=admin,
            form_id=body.linked_form_id if body.linked_form_id is not None else template.linked_form_id,
        ),
        source_template_id=template.id,
        template_type=getattr(template, "template_type", None),
        editor_status=EMAIL_EDITOR_STATUS_DRAFT,
        grapesjs_project_json=getattr(template, "grapesjs_project_json", None),
        mjml_source=getattr(template, "mjml_source", None),
        compiled_html=getattr(template, "compiled_html", None),
    )
    db.commit()
    campaign = (
        db.query(EmailCampaign)
        .options(
            joinedload(EmailCampaign.recipients),
            joinedload(EmailCampaign.created_by_user),
            joinedload(EmailCampaign.linked_form).joinedload(AssociationForm.organization),
            joinedload(EmailCampaign.source_template),
        )
        .filter(EmailCampaign.id == campaign.id)
        .first()
    )
    return {"ok": True, "campaign": _serialize_email_campaign(campaign, include_body=True)}


@router.post("/communications/campaigns/test-send")
def send_communications_builder_test(
    request: Request,
    body: SendCommunicationBuilderTestBody,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    _require_active_communications_module(admin.organization)
    linked_form = _resolve_optional_linked_form_for_admin(
        db,
        admin=admin,
        form_id=body.linked_form_id,
    )
    body_html, body_text, compiled_html = _resolve_email_builder_bodies(
        body_html=body.body_html,
        body_text=body.body_text,
        compiled_html=body.compiled_html,
    )
    rendered = render_template_content(
        subject=_normalize_template_subject(body.subject),
        body_html=compiled_html or body_html,
        body_text=body_text,
        association=admin.organization,
        fake=True,
        extra_context={
            "titolo_form": linked_form.title if linked_form is not None else "",
            "link_form_collegato": build_linked_form_url(
                association=admin.organization,
                linked_form=linked_form,
            ) or "",
            "nome_evento": body.message_name or "",
        },
    )
    rendered = decorate_rendered_email(
        rendered,
        association=admin.organization,
        design=normalize_email_design(body.design),
        linked_form=linked_form,
    )
    try:
        provider_message_id = send_email_via_transport_low_level(
            to_email=str(body.to_email),
            subject=rendered.subject,
            text_body=rendered.body_text or "",
            html_body=rendered.body_html,
            mode="association",
            association=admin.organization,
        )
    except PermanentEmailDeliveryError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except RetryableEmailDeliveryError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    sender = resolve_email_sender(mode="association", association=admin.organization)
    return {
        "ok": True,
        "provider_message_id": provider_message_id,
        "message": "Email di test builder inviata correttamente.",
        "preview": {
            "subject": rendered.subject,
            "body_html": rendered.body_html,
            "body_text": rendered.body_text,
        },
        "sender": _serialize_communications_sender(sender),
    }


@router.get("/communications/campaigns")
def list_communications_campaigns(
    request: Request,
    limit: int | None = Query(default=None, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    base_query = (
        db.query(EmailCampaign)
        .options(
            defer(EmailCampaign.body_html),
            defer(EmailCampaign.body_text),
            defer(EmailCampaign.compiled_html),
            defer(EmailCampaign.mjml_source),
            defer(EmailCampaign.grapesjs_project_json),
            joinedload(EmailCampaign.created_by_user),
            joinedload(EmailCampaign.linked_form).joinedload(AssociationForm.organization),
            joinedload(EmailCampaign.source_template).options(
                defer(EmailTemplate.body_html),
                defer(EmailTemplate.body_text),
                defer(EmailTemplate.compiled_html),
                defer(EmailTemplate.mjml_source),
                defer(EmailTemplate.grapesjs_project_json),
            ),
        )
        .filter(EmailCampaign.association_id == admin.org_id)
    )
    ordered_query = base_query.order_by(
        EmailCampaign.created_at.desc(), EmailCampaign.id.desc()
    )
    if limit is None and offset == 0:
        campaigns = ordered_query.all()
        total = len(campaigns)
    else:
        total = base_query.order_by(None).count()
        campaigns = (
            ordered_query.offset(offset).limit(limit)
            if limit is not None
            else ordered_query.offset(offset)
        ).all()
    recipient_stats = _campaign_recipient_stats(
        db, admin.org_id, [campaign.id for campaign in campaigns]
    )
    items = []
    for campaign in campaigns:
        recipient_count, status_counts = recipient_stats.get(
            campaign.id, (0, campaign_status_counts([]))
        )
        items.append(
            _serialize_email_campaign(
                campaign,
                recipient_count=recipient_count,
                recipient_status_counts=status_counts,
            )
        )
    return {
        "items": items,
        "total": total,
    }


@router.post("/communications/campaigns", status_code=201)
def create_communications_campaign(
    request: Request,
    body: CreateEmailCampaignBody,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    _require_active_communications_module(admin.organization)
    campaign = create_campaign_draft(
        db,
        organization=admin.organization,
        created_by_user_id=admin.id,
        name=body.name,
        subject=body.subject,
        body_html=body.body_html,
        body_text=body.body_text,
        audience_type=body.audience_type,
        recipient_mode=body.recipient_mode,
        selected_member_ids=body.member_ids,
        scheduled_at=body.scheduled_at,
        design=body.design,
        linked_form=_resolve_optional_linked_form_for_admin(
            db,
            admin=admin,
            form_id=body.linked_form_id,
        ),
        source_template_id=(
            _resolve_optional_source_template_for_admin(
                db,
                admin=admin,
                template_id=body.source_template_id,
            ).id
            if body.source_template_id
            else None
        ),
        template_type=body.template_type,
        editor_status=body.editor_status,
        grapesjs_project_json=body.grapesjs_project_json,
        mjml_source=body.mjml_source,
        compiled_html=body.compiled_html,
    )
    db.commit()
    campaign = (
        db.query(EmailCampaign)
        .options(
            joinedload(EmailCampaign.recipients),
            joinedload(EmailCampaign.created_by_user),
            joinedload(EmailCampaign.linked_form).joinedload(AssociationForm.organization),
            joinedload(EmailCampaign.source_template),
        )
        .filter(EmailCampaign.id == campaign.id)
        .first()
    )
    return {
        "ok": True,
        "campaign": _serialize_email_campaign(campaign, include_body=True),
    }


@router.get("/communications/campaigns/{campaign_id}")
def get_communications_campaign_detail(
    request: Request,
    campaign_id: int,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    campaign = (
        db.query(EmailCampaign)
        .options(
            joinedload(EmailCampaign.recipients),
            joinedload(EmailCampaign.created_by_user),
            joinedload(EmailCampaign.linked_form).joinedload(AssociationForm.organization),
            joinedload(EmailCampaign.source_template),
        )
        .filter(
            EmailCampaign.id == campaign_id,
            EmailCampaign.association_id == admin.org_id,
        )
        .first()
    )
    if campaign is None:
        raise HTTPException(status_code=404, detail="Campagna non trovata.")

    return {
        "campaign": _serialize_email_campaign(campaign, include_body=True),
    }


@router.put("/communications/campaigns/{campaign_id}")
def update_communications_campaign(
    request: Request,
    campaign_id: int,
    body: CreateEmailCampaignBody,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    _require_active_communications_module(admin.organization)
    campaign = (
        db.query(EmailCampaign)
        .filter(
            EmailCampaign.id == campaign_id,
            EmailCampaign.association_id == admin.org_id,
        )
        .first()
    )
    if campaign is None:
        raise HTTPException(status_code=404, detail="Campagna non trovata.")

    campaign = update_campaign_draft(
        db,
        campaign=campaign,
        organization=admin.organization,
        name=body.name,
        subject=body.subject,
        body_html=body.body_html,
        body_text=body.body_text,
        audience_type=body.audience_type,
        recipient_mode=body.recipient_mode,
        selected_member_ids=body.member_ids,
        scheduled_at=body.scheduled_at,
        design=body.design,
        linked_form=_resolve_optional_linked_form_for_admin(
            db,
            admin=admin,
            form_id=body.linked_form_id,
        ),
        source_template_id=(
            _resolve_optional_source_template_for_admin(
                db,
                admin=admin,
                template_id=body.source_template_id,
            ).id
            if body.source_template_id
            else None
        ),
        template_type=body.template_type,
        editor_status=body.editor_status,
        grapesjs_project_json=body.grapesjs_project_json,
        mjml_source=body.mjml_source,
        compiled_html=body.compiled_html,
    )
    db.commit()
    campaign = (
        db.query(EmailCampaign)
        .options(
            joinedload(EmailCampaign.recipients),
            joinedload(EmailCampaign.created_by_user),
            joinedload(EmailCampaign.linked_form).joinedload(AssociationForm.organization),
            joinedload(EmailCampaign.source_template),
        )
        .filter(EmailCampaign.id == campaign.id)
        .first()
    )
    return {
        "ok": True,
        "campaign": _serialize_email_campaign(campaign, include_body=True),
    }


@router.delete("/communications/campaigns/{campaign_id}")
def delete_communications_campaign(
    request: Request,
    campaign_id: int,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    _require_active_communications_module(admin.organization)
    campaign = (
        db.query(EmailCampaign)
        .filter(
            EmailCampaign.id == campaign_id,
            EmailCampaign.association_id == admin.org_id,
        )
        .first()
    )
    if campaign is None:
        raise HTTPException(status_code=404, detail="Campagna non trovata.")

    db.delete(campaign)
    db.commit()
    return {"ok": True}


@router.get("/communications/campaigns/{campaign_id}/recipients")
def get_communications_campaign_recipients(
    request: Request,
    campaign_id: int,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    _require_active_communications_module(admin.organization)
    campaign = (
        db.query(EmailCampaign)
        .filter(
            EmailCampaign.id == campaign_id,
            EmailCampaign.association_id == admin.org_id,
        )
        .first()
    )
    if campaign is None:
        raise HTTPException(status_code=404, detail="Campagna non trovata.")

    recipients = (
        db.query(EmailCampaignRecipient)
        .filter(
            EmailCampaignRecipient.campaign_id == campaign_id,
            EmailCampaignRecipient.association_id == admin.org_id,
        )
        .order_by(
            EmailCampaignRecipient.created_at.desc(),
            EmailCampaignRecipient.id.desc(),
        )
        .all()
    )
    return {
        "items": [_serialize_email_campaign_recipient(recipient) for recipient in recipients],
        "total": len(recipients),
    }


@router.post("/communications/campaigns/{campaign_id}/send")
def send_communications_campaign(
    request: Request,
    campaign_id: int,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    _require_active_communications_module(admin.organization)
    campaign = (
        db.query(EmailCampaign)
        .filter(
            EmailCampaign.id == campaign_id,
            EmailCampaign.association_id == admin.org_id,
        )
        .first()
    )
    if campaign is None:
        raise HTTPException(status_code=404, detail="Campagna non trovata.")

    campaign, recipient_count = send_campaign(
        db,
        campaign=campaign,
        organization=admin.organization,
    )
    db.commit()
    campaign = (
        db.query(EmailCampaign)
        .options(
            joinedload(EmailCampaign.recipients),
            joinedload(EmailCampaign.created_by_user),
            joinedload(EmailCampaign.linked_form).joinedload(AssociationForm.organization),
            joinedload(EmailCampaign.source_template),
        )
        .filter(EmailCampaign.id == campaign.id)
        .first()
    )
    return {
        "ok": True,
        "campaign": _serialize_email_campaign(campaign, include_body=True),
        "recipient_count": recipient_count,
        "message": "Campagna accodata correttamente per l'invio.",
    }


@router.post("/organization/statute")
async def upload_statute(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    try:
        enforce_statute_request_size_from_headers(request.headers)
        rel_path, size, sha = await save_statute_pdf(file)
    except HTTPException as exc:
        if exc.status_code in {413, 415, 422}:
            logger.warning(
                "Rejected statute upload status=%s request_id=%s org_id=%s content_length=%s filename=%s mime=%s",
                exc.status_code,
                getattr(request.state, "request_id", None),
                admin.org_id,
                request.headers.get("content-length"),
                redact_for_log(file.filename),
                redact_for_log(file.content_type),
            )
        raise

    org = admin.organization

    # Increment version logic
    new_version = "v1"
    if org.statute_version:
        # Try parsing as vN
        if org.statute_version.startswith("v") and org.statute_version[1:].isdigit():
            ver_num = int(org.statute_version[1:])
            new_version = f"v{ver_num + 1}"
        else:
            # Fallback or manual handling if it was custom
            new_version = f"{org.statute_version}_new"

    org.statute_pdf_path = rel_path
    org.statute_version = new_version
    org.statute_updated_at = datetime.utcnow()

    db.commit()

    audit.log_operation(
        db,
        action="org.statute.upload",
        entity_type="organization",
        entity_id=org.id,
        actor_admin_id=admin.id,
        actor_role="org_admin",
        metadata={
            "filename": file.filename,
            "size": size,
            "sha256": sha,
            "version": new_version,
        },
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()

    return {
        "statute_version": new_version,
        "updated_at": org.statute_updated_at,
        "has_statute": True,
    }


@router.post("/organization/wallet-assets")
async def upload_wallet_assets(
    request: Request,
    logo: UploadFile | None = File(None),
    hero_image: UploadFile | None = File(None),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    if logo is None and hero_image is None:
        raise HTTPException(
            status_code=400, detail="Carica almeno un asset (logo o hero image)."
        )

    org = admin.organization
    audit_metadata: dict[str, object] = {}

    try:
        enforce_wallet_asset_request_size_from_headers(request.headers)
        if logo is not None:
            logo_rel_path, logo_size, logo_sha = await save_wallet_logo_file(
                logo, org_id=org.id
            )
            org.wallet_logo_url = f"/uploads/{logo_rel_path.replace(os.sep, '/')}"
            audit_metadata["logo"] = {
                "filename": logo.filename,
                "size": logo_size,
                "sha256": logo_sha,
                "url": org.wallet_logo_url,
            }
        if hero_image is not None:
            hero_rel_path, hero_size, hero_sha = await save_wallet_hero_image_file(
                hero_image, org_id=org.id
            )
            org.wallet_hero_image_url = f"/uploads/{hero_rel_path.replace(os.sep, '/')}"
            audit_metadata["hero_image"] = {
                "filename": hero_image.filename,
                "size": hero_size,
                "sha256": hero_sha,
                "url": org.wallet_hero_image_url,
            }
    except HTTPException as exc:
        if exc.status_code in {400, 413, 415, 422}:
            logger.warning(
                "Rejected wallet asset upload status=%s request_id=%s org_id=%s content_length=%s logo=%s hero=%s",
                exc.status_code,
                getattr(request.state, "request_id", None),
                admin.org_id,
                request.headers.get("content-length"),
                redact_for_log(getattr(logo, "filename", None)),
                redact_for_log(getattr(hero_image, "filename", None)),
            )
        raise

    db.commit()

    audit.log_operation(
        db,
        action="org.wallet_assets.upload",
        entity_type="organization",
        entity_id=org.id,
        actor_admin_id=admin.id,
        actor_role="org_admin",
        metadata=audit_metadata,
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()

    google_effective = google_wallet_branding(
        org,
        backend_base_url=str(request.base_url).rstrip("/"),
        design_variant=standard_card_design_variant(org, 2027),
    )
    return {
        "ok": True,
        "wallet_logo_url": org.wallet_logo_url,
        "wallet_hero_image_url": org.wallet_hero_image_url,
        "wallet_effective_logo_url": google_effective["logo_url"],
        "wallet_effective_hero_image_url": google_effective["hero_image_url"],
    }


@router.post("/organization/card-assets")
async def upload_card_assets(
    request: Request,
    logo: UploadFile = File(...),
    remove_background: bool = Form(False),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    org = admin.organization
    if (getattr(org, "slug", "") or "").strip().lower() in {"oasi-2", "golden-age-club"}:
        raise HTTPException(status_code=403, detail="Design tessera bloccato per questa associazione.")

    try:
        enforce_wallet_asset_request_size_from_headers(request.headers)
        logo_rel_path, logo_size, logo_sha = await save_wallet_logo_file(logo, org_id=org.id)
        if remove_background:
            disk_path = os.path.join(settings.UPLOAD_DIR, logo_rel_path)
            await run_in_threadpool(_remove_light_logo_background_from_disk, disk_path)
        org.card_logo_url = f"/uploads/{logo_rel_path.replace(os.sep, '/')}"
    except HTTPException as exc:
        if exc.status_code in {400, 413, 415, 422}:
            logger.warning(
                "Rejected card asset upload status=%s request_id=%s org_id=%s content_length=%s logo=%s",
                exc.status_code,
                getattr(request.state, "request_id", None),
                admin.org_id,
                request.headers.get("content-length"),
                redact_for_log(getattr(logo, "filename", None)),
            )
        raise

    db.add(org)
    db.commit()
    db.refresh(org)
    audit.log_operation(
        db,
        action="org.card_assets.upload",
        entity_type="organization",
        entity_id=org.id,
        actor_admin_id=admin.id,
        actor_role="org_admin",
        metadata={
            "filename": logo.filename,
            "size": logo_size,
            "sha256": logo_sha,
            "url": org.card_logo_url,
            "remove_background": remove_background,
        },
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()
    return {
        "ok": True,
        "card_logo_url": org.card_logo_url,
        "settings": _serialize_org_membership_settings(org),
    }


@router.get("/metrics")
def org_metrics(request: Request, db: Session = Depends(get_db)):
    """Return scoped metrics for the authenticated org admin's organization.

    PERFORMANCE: member KPIs share one conditional aggregate; documents use a
    second aggregate and card stock stays bounded (3-5 SELECTs total).
    """
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    org_id = admin.org_id

    current_time = datetime.utcnow()
    pending_statuses = [
        MemberStatus.PENDING_VERIFICATION,
        MemberStatus.PENDING_DOCS,
        MemberStatus.PENDING_CARDS,
    ]
    pending_documents = (
        db.query(MemberDocument.member_id.label("member_id"))
        .filter(
            MemberDocument.status.in_(
                [DocStatus.PENDING.value, DocStatus.UPLOADED.value]
            )
        )
        .group_by(MemberDocument.member_id)
        .subquery()
    )
    has_pending_documents = pending_documents.c.member_id.isnot(None)
    not_rejected_or_expired = Member.status.notin_(
        [MemberStatus.REJECTED, MemberStatus.EXPIRED]
    )
    review_condition = and_(
        Member.deleted_at.is_(None),
        or_(
            Member.status.in_(pending_statuses),
            and_(not_rejected_or_expired, has_pending_documents),
        ),
    )
    member_stats = (
        db.query(
            func.coalesce(
                func.sum(
                    case((and_(*member_active_filters(now=current_time)), 1), else_=0)
                ),
                0,
            ).label("active"),
            func.coalesce(
                func.sum(
                    case(
                        (
                            and_(
                                Member.deleted_at.is_(None),
                                Member.status.in_(pending_statuses),
                            ),
                            1,
                        ),
                        else_=0,
                    )
                ),
                0,
            ).label("pending"),
            func.coalesce(
                func.sum(
                    case((and_(*member_expiring_filters(now=current_time)), 1), else_=0)
                ),
                0,
            ).label("expiring"),
            func.coalesce(
                func.sum(case((review_condition, 1), else_=0)),
                0,
            ).label("review"),
            func.coalesce(
                func.sum(
                    case(
                        (
                            and_(
                                Member.deleted_at.is_(None),
                                not_rejected_or_expired,
                                has_pending_documents,
                            ),
                            1,
                        ),
                        else_=0,
                    )
                ),
                0,
            ).label("pending_documents_review"),
            func.coalesce(
                func.sum(
                    case((and_(*member_expired_filters(now=current_time)), 1), else_=0)
                ),
                0,
            ).label("expired"),
        )
        .select_from(Member)
        .outerjoin(pending_documents, pending_documents.c.member_id == Member.id)
        .filter(Member.org_id == org_id)
        .one()
    )

    active_members_count = int(member_stats.active or 0)
    pending_requests_count = int(member_stats.pending or 0)
    members_count = active_members_count + pending_requests_count
    expiring_members_count = int(member_stats.expiring or 0)
    members_to_review_count = int(member_stats.review or 0)
    members_pending_documents_review_count = int(member_stats.pending_documents_review or 0)
    expired_members_count = int(member_stats.expired or 0)

    # Query 2: Document counts with conditional aggregation.
    doc_stats = (
        db.query(
            func.sum(
                case(
                    (
                        MemberDocument.status.in_(
                            [DocStatus.PENDING.value, DocStatus.UPLOADED.value]
                        ),
                        1,
                    ),
                    else_=0,
                )
            ).label("pending"),
            func.sum(
                case((MemberDocument.status == DocStatus.REJECTED.value, 1), else_=0)
            ).label("rejected"),
        )
        .join(Member, MemberDocument.member_id == Member.id)
        .filter(
            Member.org_id == org_id,
            Member.deleted_at.is_(None),
            Member.status.notin_([MemberStatus.REJECTED, MemberStatus.EXPIRED]),
        )
        .first()
    )

    documents_pending_review = doc_stats.pending or 0
    documents_rejected = doc_stats.rejected or 0

    card_stock = _compute_org_card_stock(db, org_id, now=current_time)
    cards_total = card_stock["total"]
    cards_remaining = card_stock["remaining"]
    cards_used = card_stock["used"]

    return {
        "members_count": members_count,
        "active_members_count": active_members_count,
        "cards_total": cards_total,
        "cards_used": cards_used,
        "cards_remaining": cards_remaining,
        "pending_requests_count": pending_requests_count,
        "documents_pending_review": documents_pending_review,
        "members_pending_documents_review_count": members_pending_documents_review_count,
        "documents_rejected": documents_rejected,
        "expiring_members_count": expiring_members_count,
        "members_to_review_count": members_to_review_count,
        "expired_members_count": expired_members_count,
    }


@router.get("/referrals/summary")
def org_referrals_summary(request: Request, db: Session = Depends(get_db)):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    organization = (
        db.query(Organization)
        .filter(
            Organization.id == admin.org_id,
            Organization.deleted_at.is_(None),
        )
        .first()
    )
    if organization is None:
        raise HTTPException(status_code=404, detail="Organizzazione non trovata")

    referrals = (
        db.query(Referral)
        .filter(Referral.referrer_org_id == organization.id)
        .order_by(Referral.created_at.desc(), Referral.id.desc())
        .all()
    )

    invite_count = len(referrals)
    approved_count = sum(
        1
        for item in referrals
        if item.status in {ReferralStatus.APPROVED.value, ReferralStatus.REWARDED.value}
    )
    rewarded_count = sum(1 for item in referrals if item.status == ReferralStatus.REWARDED.value)

    pending_reward_referrals = []
    recent_referrals = []
    for item in referrals[:10]:
        row = _serialize_org_admin_referral(item)
        recent_referrals.append(row)
        if bool(row["wheel_enabled"]):
            pending_reward_referrals.append(row)

    latest_reward = next(
        (
            {
                "id": item.id,
                "application_id": item.application_id,
                "reward_code": item.reward_code,
                "reward_title": item.reward_title,
                "reward_description": item.reward_description,
                "reward_delivery_timing": item.reward_delivery_timing,
                "rewarded_at": (
                    (item.wheel_spun_at or item.rewarded_at).isoformat()
                    if (item.wheel_spun_at or item.rewarded_at)
                    else None
                ),
                "wheel_spun_by_org_admin_id": item.wheel_spun_by_org_admin_id,
                "wheel_result": _serialize_org_admin_referral(item)["wheel_result"],
            }
            for item in referrals
            if item.status == ReferralStatus.REWARDED.value
        ),
        None,
    )

    frontend_base = _resolve_frontend_base(request)
    return {
        "referral_slug": organization.slug,
        "referral_link": f"{frontend_base}/affiliazione?ref={organization.slug}",
        "invite_route": f"{frontend_base}/invito/{organization.slug}",
        "stats": {
            "sent": invite_count,
            "approved": approved_count,
            "rewarded": rewarded_count,
        },
        "pending_reward_referrals": pending_reward_referrals,
        "recent_referrals": recent_referrals,
        "latest_reward": latest_reward,
        "reward_options": [
            {
                "code": option["code"],
                "title": option["title"],
                "delivery_timing": option["delivery_timing"],
            }
            for option in REFERRAL_REWARD_OPTIONS
        ],
    }


@router.get("/referrals/invites")
def list_org_referral_invites(
    request: Request,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    q: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    query = (
        db.query(Referral)
        .join(
            AffiliationApplication,
            AffiliationApplication.id == Referral.application_id,
        )
        .filter(Referral.referrer_org_id == admin.org_id)
    )

    normalized_q = (q or "").strip()
    if normalized_q:
        pattern = f"%{normalized_q}%"
        query = query.filter(
            or_(
                AffiliationApplication.organization_name.ilike(pattern),
                AffiliationApplication.organization_legal_name.ilike(pattern),
                AffiliationApplication.applicant_email.ilike(pattern),
            )
        )

    normalized_status = (status or "").strip().lower()
    referrals = query.order_by(Referral.created_at.desc(), Referral.id.desc()).all()
    serialized = [_serialize_org_admin_referral(item) for item in referrals]
    if normalized_status:
        serialized = [
            item
            for item in serialized
            if str(item.get("invite_status") or "").strip().lower() == normalized_status
        ]

    total = len(serialized)
    total_pages = max(1, (total + page_size - 1) // page_size) if total else 1
    start = (page - 1) * page_size
    end = start + page_size
    items = serialized[start:end]

    return {
        "items": items,
        "page": page,
        "page_size": page_size,
        "total": total,
        "total_pages": total_pages,
    }


class OrgAdminReferralInviteBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    applicant_email: EmailStr
    organization_name: str = Field(min_length=2, max_length=160)
    notes: Optional[str] = None


@router.post("/referrals/invite")
def create_referral_invite(
    request: Request,
    body: OrgAdminReferralInviteBody,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    organization = (
        db.query(Organization)
        .filter(
            Organization.id == admin.org_id,
            Organization.deleted_at.is_(None),
            Organization.is_active.is_(True),
        )
        .first()
    )
    if organization is None:
        raise HTTPException(status_code=404, detail="Organizzazione non trovata")

    applicant_email = body.applicant_email.strip().lower()
    organization_name = body.organization_name.strip()
    notes = body.notes.strip() if body.notes else None

    if organization.slug and organization.slug.lower() == organization_name.lower():
        raise HTTPException(
            status_code=400,
            detail="Nome associazione non valido per invito.",
        )

    for _ in range(5):
        public_token = secrets.token_urlsafe(24)
        exists = (
            db.query(AffiliationApplication.id)
            .filter(AffiliationApplication.public_token == public_token)
            .first()
        )
        if exists is None:
            break
    else:
        raise HTTPException(status_code=500, detail="Impossibile generare token pratica")

    application = AffiliationApplication(
        public_token=public_token,
        status=AffiliationApplicationStatus.DRAFT.value,
        docs_status=AffiliationDocsStatus.PENDING.value,
        payment_status=AffiliationPaymentStatus.UNPAID.value,
        payment_amount_cents=int(settings.STRIPE_AFFILIATION_PRICE_CENTS),
        organization_name=organization_name,
        applicant_email=applicant_email,
        notes=notes,
    )
    db.add(application)
    db.flush()

    referral = Referral(
        referrer_org_id=organization.id,
        application_id=application.id,
        status=ReferralStatus.PENDING.value,
    )
    db.add(referral)
    db.flush()

    db.add(
        AffiliationEvent(
            application_id=application.id,
            event_type="draft_created",
            actor_type="org_admin",
            actor_admin_id=admin.id,
            payload_json={"source": "org_admin_referral_invite", "ip": get_client_ip(request)},
        )
    )
    db.add(
        AffiliationEvent(
            application_id=application.id,
            event_type="referral_attached",
            actor_type="org_admin",
            actor_admin_id=admin.id,
            payload_json={
                "referrer_org_id": organization.id,
                "referrer_org_slug": organization.slug,
                "referrer_org_name": organization.name,
            },
        )
    )

    frontend_base = _resolve_frontend_base(request)
    invite_url = (
        f"{frontend_base}/affiliazione?token={public_token}&ref={organization.slug}"
    )

    enqueue_email(
        db,
        email_type="org_admin_referral_invite",
        to_email=applicant_email,
        subject=f"Invito ad affiliare {organization_name} su ASSONAM",
        payload=build_email_payload(
            text_body=(
                f"Hai ricevuto un invito ad affiliare '{organization_name}' su ASSONAM.\n"
                f"Apri questo link per completare la richiesta: {invite_url}\n\n"
                "La richiesta viene verificata dal Super Admin prima dell'attivazione."
            ),
            html_body=build_system_email_html(
                title="Invito ad affiliare la tua associazione", eyebrow="Affiliazione ASSONAM",
                organization_name=organization.name or "",
                body=f"Hai ricevuto un invito ad affiliare '{organization_name}' su ASSONAM. Usa il pulsante per completare la richiesta. La richiesta viene verificata dal Super Admin prima dell’attivazione.",
                cta_url=invite_url, cta_label="Completa la richiesta",
            ),
            sender=build_sender_payload(
                mode="association",
                association=organization,
            ),
            meta={
                "application_id": application.id,
                "referral_id": referral.id,
                "inviter_org_id": organization.id,
                "inviter_org_slug": organization.slug,
            },
        ),
        priority=2,
    )

    audit.log_operation(
        db,
        action="referral.invite_created",
        entity_type="referral",
        entity_id=referral.id,
        actor_admin_id=admin.id,
        actor_role=AdminRole.ORG_ADMIN.value,
        metadata={
            "application_id": application.id,
            "invited_email": applicant_email,
            "invited_organization_name": organization_name,
        },
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )

    db.commit()

    return {
        "ok": True,
        "application_id": application.id,
        "status": application.status,
        "invite_url": invite_url,
        "referral_id": referral.id,
        "invite_status": "invited",
        "wheel_enabled": False,
    }


@router.post("/referrals/{referral_id}/spin")
def spin_referral_reward(
    request: Request,
    referral_id: int,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    referral = (
        db.query(Referral)
        .filter(
            Referral.id == referral_id,
            Referral.referrer_org_id == admin.org_id,
        )
        .first()
    )
    if referral is None:
        raise HTTPException(status_code=404, detail="Referral non trovato")

    if referral.status == ReferralStatus.REWARDED.value:
        existing = _serialize_org_admin_referral(referral)
        wheel_result = existing.get("wheel_result")
        if not isinstance(wheel_result, dict):
            wheel_result = {
                "code": referral.reward_code,
                "title": referral.reward_title,
                "description": referral.reward_description,
                "delivery_timing": referral.reward_delivery_timing,
            }
        return {
            "ok": True,
            "referral_id": referral.id,
            "status": referral.status,
            "reward": {
                "code": referral.reward_code,
                "title": referral.reward_title,
                "description": referral.reward_description,
                "delivery_timing": referral.reward_delivery_timing,
                "rewarded_at": referral.rewarded_at.isoformat() if referral.rewarded_at else None,
            },
            "wheel_result": wheel_result,
            "wheel_spun_at": existing.get("wheel_spun_at"),
            "wheel_spun_by_org_admin_id": referral.wheel_spun_by_org_admin_id,
            "message": "Premio già assegnato per questo referral.",
            "super_admin_note": "Premio già registrato nel sistema.",
        }

    if not _is_referral_wheel_enabled(referral):
        raise HTTPException(
            status_code=409,
            detail="La ruota è disponibile solo quando il referral e approvato dal super admin.",
        )

    reward = _draw_referral_reward()
    now = datetime.utcnow()
    referral.status = ReferralStatus.REWARDED.value
    referral.rewarded_at = now
    referral.reward_code = reward["code"]
    referral.reward_title = reward["title"]
    referral.reward_description = reward["description"]
    referral.reward_delivery_timing = reward["delivery_timing"]
    referral.wheel_result = reward
    referral.wheel_spun_at = now
    referral.wheel_spun_by_org_admin_id = admin.id
    referral.super_admin_notified_at = now

    super_admin_note = (
        f"Referral #{referral.id} premiato con '{reward['title']}'. "
        f"Erogazione prevista: {reward['delivery_timing']}"
    )

    db.add(
        AffiliationEvent(
            application_id=referral.application_id,
            event_type="referral_rewarded",
            actor_type="org_admin",
            actor_admin_id=admin.id,
            payload_json={
                "referral_id": referral.id,
                "reward_code": reward["code"],
                "reward_title": reward["title"],
                "reward_delivery_timing": reward["delivery_timing"],
                "wheel_spun_at": now.isoformat(),
                "wheel_spun_by_org_admin_id": admin.id,
                "super_admin_note": super_admin_note,
            },
        )
    )

    audit.log_operation(
        db,
        action="referral.rewarded",
        entity_type="referral",
        entity_id=referral.id,
        actor_admin_id=admin.id,
        actor_role=AdminRole.ORG_ADMIN.value,
        metadata={
            "application_id": referral.application_id,
            "reward_code": reward["code"],
            "reward_title": reward["title"],
            "reward_delivery_timing": reward["delivery_timing"],
            "super_admin_note": super_admin_note,
        },
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )

    db.commit()

    return {
        "ok": True,
        "referral_id": referral.id,
        "status": referral.status,
        "reward": {
            "code": reward["code"],
            "title": reward["title"],
            "description": reward["description"],
            "delivery_timing": reward["delivery_timing"],
            "rewarded_at": now.isoformat(),
        },
        "wheel_result": reward,
        "wheel_spun_at": now.isoformat(),
        "wheel_spun_by_org_admin_id": admin.id,
        "message": "Premio assegnato. Il risultato è stato comunicato al super admin.",
        "super_admin_note": super_admin_note,
    }


@router.get("/members/imports/template.csv")
def download_member_import_template(request: Request, db: Session = Depends(get_db)):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return StreamingResponse(
        member_import_template(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=modello-import-soci.csv"},
    )


@router.get("/members/imports")
def list_member_import_batches(request: Request, db: Session = Depends(get_db)):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    batches = (
        db.query(MemberImportBatch)
        .filter(MemberImportBatch.org_id == admin.org_id)
        .order_by(MemberImportBatch.created_at.desc(), MemberImportBatch.id.desc())
        .limit(30)
        .all()
    )
    return {"items": [serialize_import_batch(batch, include_rows=False) for batch in batches]}


@router.post("/members/imports/preview")
def preview_member_import(
    request: Request,
    upload: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin or not admin.organization:
        raise HTTPException(status_code=401, detail="Not authenticated")
    filename = (upload.filename or "").strip().lower()
    if not filename.endswith(".csv"):
        raise HTTPException(status_code=415, detail="Carica un file con estensione .csv")
    content = upload.file.read(MAX_IMPORT_BYTES + 1)
    try:
        batch = parse_member_import(
            db,
            organization=admin.organization,
            admin=admin,
            content=content,
        )
        audit.log_operation(
            db,
            action="member.import_previewed",
            category="member",
            entity_type="member_import_batch",
            entity_id=batch.id,
            actor_admin_id=admin.id,
            actor_role=AdminRole.ORG_ADMIN.value,
            org_id=admin.org_id,
            metadata={
                "total_rows": batch.total_rows,
                "valid_rows": batch.valid_rows,
                "error_rows": batch.error_rows,
            },
            ip=get_client_ip(request),
            user_agent=request.headers.get("user-agent"),
        )
        db.commit()
        db.refresh(batch)
        return serialize_import_batch(batch)
    except MemberImportError as exc:
        db.rollback()
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/members/imports/{batch_id}")
def get_member_import_batch(
    batch_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    batch = (
        db.query(MemberImportBatch)
        .filter(MemberImportBatch.id == batch_id, MemberImportBatch.org_id == admin.org_id)
        .first()
    )
    if not batch:
        raise HTTPException(status_code=404, detail="Importazione non trovata")
    return serialize_import_batch(batch)


@router.get("/members/imports/{batch_id}/errors.csv")
def export_member_import_errors(
    batch_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    batch = (
        db.query(MemberImportBatch)
        .filter(MemberImportBatch.id == batch_id, MemberImportBatch.org_id == admin.org_id)
        .first()
    )
    if not batch:
        raise HTTPException(status_code=404, detail="Importazione non trovata")
    output = io.StringIO()
    output.write("\ufeff")
    writer = csv.writer(output)
    writer.writerow(["riga", "campo", "codice", "errore"])
    for row in batch.rows:
        for error in row.errors_json or []:
            writer.writerow(
                [
                    row.row_number,
                    neutralize_csv_formula(error.get("field") or ""),
                    neutralize_csv_formula(error.get("code") or ""),
                    neutralize_csv_formula(error.get("message") or ""),
                ]
            )
    output.seek(0)
    return StreamingResponse(
        output,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename=errori-import-{batch.id}.csv"},
    )


@router.post(
    "/members/imports/{batch_id}/commit",
    dependencies=[Depends(sqlite_card_allocation_request_guard)],
)
def commit_member_import_batch(
    batch_id: int,
    body: CommitMemberImportBody,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    batch = (
        db.query(MemberImportBatch)
        .filter(MemberImportBatch.id == batch_id, MemberImportBatch.org_id == admin.org_id)
        .first()
    )
    if not batch:
        raise HTTPException(status_code=404, detail="Importazione non trovata")
    expected = (
        f"ATTIVA {batch.valid_rows} SOCI"
        if body.activation_mode == "active"
        else f"IMPORTA {batch.valid_rows} SOCI"
    )
    if body.confirmation.strip() != expected:
        raise HTTPException(status_code=422, detail=f"Digita esattamente: {expected}")
    try:
        imported = commit_member_import(
            db,
            batch=batch,
            admin=admin,
            policy=body.policy,
            activation_mode=body.activation_mode,
        )
        audit.log_operation(
            db,
            action="member.import_committed",
            category="member",
            entity_type="member_import_batch",
            entity_id=batch.id,
            actor_admin_id=admin.id,
            actor_role=AdminRole.ORG_ADMIN.value,
            org_id=admin.org_id,
            metadata={
                "imported_rows": imported,
                "activation_mode": body.activation_mode,
                "commit_policy": body.policy,
            },
            ip=get_client_ip(request),
            user_agent=request.headers.get("user-agent"),
        )
        db.commit()
        return {"ok": True, "batch": serialize_import_batch(batch)}
    except MemberImportError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/members/imports/{batch_id}/rollback")
def rollback_member_import_batch(
    batch_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    batch = (
        db.query(MemberImportBatch)
        .filter(MemberImportBatch.id == batch_id, MemberImportBatch.org_id == admin.org_id)
        .first()
    )
    if not batch:
        raise HTTPException(status_code=404, detail="Importazione non trovata")
    try:
        removed = rollback_member_import(db, batch=batch)
        audit.log_operation(
            db,
            action="member.import_rolled_back",
            category="member",
            entity_type="member_import_batch",
            entity_id=batch.id,
            actor_admin_id=admin.id,
            actor_role=AdminRole.ORG_ADMIN.value,
            org_id=admin.org_id,
            metadata={"removed_rows": removed},
            ip=get_client_ip(request),
            user_agent=request.headers.get("user-agent"),
        )
        db.commit()
        return {"ok": True, "removed_rows": removed, "batch": serialize_import_batch(batch)}
    except MemberImportError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/members")
def list_org_members(
    request: Request,
    q: Optional[str] = None,
    status: Optional[str] = None,
    access: Optional[str] = None,
    source: Optional[str] = None,
    docs: Optional[str] = None,
    order: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    include_summary: bool = Query(default=True),
    db: Session = Depends(get_db),
):
    """Return a paginated list of members scoped to the org admin's organization."""
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    from app.services.member_filters import build_org_member_query

    current_time = datetime.utcnow()
    query = build_org_member_query(
        db, org_id=admin.org_id, status=status, access=access, source=source,
        docs=docs, order=order, now=current_time,
    )

    normalized_query = normalize_member_search(q)
    members, total, similar_member_ids = search_member_page(
        query,
        normalized_query,
        limit=max(1, min(limit, 100)),
        offset=max(0, offset),
    )

    # Aggregate document counts and precedence flags in one query.
    member_ids = [m.id for m in members]
    docs_counts = {}
    docs_statuses = {}
    if member_ids:
        nonempty_status = and_(
            MemberDocument.status.isnot(None),
            MemberDocument.status != "",
        )
        doc_rows = (
            db.query(
                MemberDocument.member_id,
                func.count(MemberDocument.id),
                func.sum(case((MemberDocument.status == DocStatus.REJECTED.value, 1), else_=0)),
                func.sum(
                    case(
                        (
                            MemberDocument.status.in_(
                                [DocStatus.PENDING.value, DocStatus.UPLOADED.value]
                            ),
                            1,
                        ),
                        else_=0,
                    )
                ),
                func.sum(case((nonempty_status, 1), else_=0)),
                func.sum(
                    case(
                        (and_(nonempty_status, MemberDocument.status != DocStatus.APPROVED.value), 1),
                        else_=0,
                    )
                ),
            )
            .filter(MemberDocument.member_id.in_(member_ids))
            .group_by(MemberDocument.member_id)
            .all()
        )
        for member_id, doc_count, rejected_count, pending_count, nonempty_count, non_approved_count in doc_rows:
            docs_counts[member_id] = int(doc_count or 0)
            if not nonempty_count:
                document_status = "not_provided"
            elif rejected_count:
                document_status = DocStatus.REJECTED.value
            elif pending_count:
                document_status = DocStatus.PENDING.value
            elif not non_approved_count:
                document_status = DocStatus.APPROVED.value
            else:
                document_status = DocStatus.PENDING.value
            docs_statuses[member_id] = document_status

    payments_latest = {}
    if member_ids:
        pay_rows = (
            db.query(MemberPayment.member_id, func.max(MemberPayment.paid_at))
            .filter(MemberPayment.member_id.in_(member_ids), MemberPayment.amount_cents > 0)
            .group_by(MemberPayment.member_id)
            .all()
        )
        payments_latest = {r[0]: r[1] for r in pay_rows}
    membership_latest = {}
    if member_ids:
        membership_rows = (
            db.query(MembershipPayment.socio_id, func.max(MembershipPayment.confirmed_at))
            .filter(
                MembershipPayment.socio_id.in_(member_ids),
                MembershipPayment.status.in_(list(PAID_MEMBERSHIP_STATUSES)),
            )
            .group_by(MembershipPayment.socio_id)
            .all()
        )
        membership_latest = {r[0]: r[1] for r in membership_rows}

    response = {
        "items": [
            {
                "id": m.id,
                "name": f"{m.first_name} {m.last_name}",
                "email": m.email,
                **({"search_match": "similar" if m.id in similar_member_ids else "exact"} if normalized_query else {}),
                "status": get_member_lifecycle_status(m, now=current_time),
                "workflow_status": m.status.value if m.status else None,
                "is_active": is_member_active(m, now=current_time),
                "deleted_at": m.deleted_at.isoformat() if m.deleted_at else None,
                "card_no": m.card_no,
                "card_number": m.card_no,
                "card_namespace": card_namespace(m),
                "card_number_label": card_number_label(m),
                "card_year": m.card_year,
                "membership_type": resolve_member_membership_type(m),
                "membership_type_label": membership_type_label(
                    resolve_member_membership_type(m)
                ),
                "valid_from": (
                    membership_datetime_iso(resolve_member_valid_from(m))
                    if resolve_member_valid_from(m)
                    else None
                ),
                "valid_until": (
                    membership_datetime_iso(resolve_member_valid_until(m))
                    if resolve_member_valid_until(m)
                    else None
                ),
                "membership_fee_snapshot": membership_amount_to_float(
                    getattr(m, "membership_fee_snapshot", None)
                ),
                "joined_at": m.joined_at.isoformat() if m.joined_at else None,
                "created_at": m.joined_at.isoformat()
                if m.joined_at
                else None,  # fallback if no created_at
                "docs_count": docs_counts.get(m.id, 0),
                "document_status": docs_statuses.get(m.id, "not_provided"),
                "is_paid": bool(
                    payment_status_is_paid(m.payment_status) or (
                        m.id in payments_latest and m.payment_status not in {"manual_partial", "manual_reversed"}
                    )
                ),
                "last_payment_at": (
                    membership_latest.get(m.id)
                    or payments_latest.get(m.id)
                    or m.payment_completed_at
                ).isoformat()
                if (
                    membership_latest.get(m.id)
                    or payments_latest.get(m.id)
                    or m.payment_completed_at
                )
                else None,
                "has_access": bool(m.password_hash),
                "is_manual": bool(m.is_manual),
                "signup_source": m.signup_source,
                "external_customer_id": m.external_customer_id,
            }
            for m in members
        ],
        "total": total,
    }
    if include_summary:
        summary_row = (
            db.query(
                func.coalesce(
                    func.sum(
                        case(
                            (
                                Member.membership_type == MEMBERSHIP_TYPE_TEMPORARY,
                                organization_membership_fee_amount(
                                    admin.organization, MEMBERSHIP_TYPE_TEMPORARY
                                )
                                or Decimal("0.00"),
                            ),
                            else_=organization_membership_fee_amount(
                                admin.organization, MEMBERSHIP_TYPE_ANNUAL
                            )
                            or Decimal("0.00"),
                        )
                    ),
                    0,
                ),
                func.count(Member.id),
            )
            .filter(
                Member.org_id == admin.org_id,
                Member.deleted_at.is_(None),
                Member.card_no.isnot(None),
                Member.card_year.isnot(None),
            )
            .one()
        )
        response["summary"] = {
            "total_theoretical_membership_fees": membership_amount_to_float(summary_row[0])
            or 0.0,
            "issued_members_count": int(summary_row[1] or 0),
        }
    return response


@router.post("/members")
def create_org_member(
    request: Request,
    body: CreateMemberBody,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    first_name = body.first_name.strip()
    last_name = body.last_name.strip()
    if not first_name or not last_name:
        raise HTTPException(status_code=400, detail="Nome e cognome sono obbligatori.")

    email = body.email.strip() if body.email else None
    if email == "":
        email = None
    phone = body.phone.strip() if body.phone else None
    if phone == "":
        phone = None
    fiscal_code = body.fiscal_code.strip() if body.fiscal_code else None
    if fiscal_code == "":
        fiscal_code = None
    member_type = body.member_type.strip() if body.member_type else None
    if member_type == "":
        member_type = None
    membership_type = normalize_membership_type(body.membership_type)
    if (
        membership_type == "temporary"
        and not organization_allows_custom_membership_types(admin.organization)
    ):
        raise HTTPException(
            status_code=400,
            detail="La tessera temporanea non ? abilitata per la tua associazione.",
        )
    internal_notes = body.internal_notes.strip() if body.internal_notes else None
    if internal_notes == "":
        internal_notes = None
    payment_method = _normalize_member_payment_method(body.payment_method)

    if email:
        existing = (
            db.query(Member)
            .filter(
                func.lower(Member.email) == email.lower(),
                Member.org_id == admin.org_id,
                Member.deleted_at.is_(None),
                Member.status != MemberStatus.REJECTED,
            )
            .first()
        )
        if existing:
            raise HTTPException(
                status_code=400, detail="Esiste già un socio con questa email."
            )

    if body.send_access_email and not email:
        raise HTTPException(
            status_code=400, detail="L'email è obbligatoria per inviare l'accesso."
        )

    joined_at_date = body.joined_at or datetime.utcnow().date()
    joined_at = datetime.combine(joined_at_date, datetime.min.time())

    member = Member(
        org_id=admin.org_id,
        first_name=first_name,
        last_name=last_name,
        email=email,
        phone=phone,
        fiscal_code=fiscal_code,
        payment_method=payment_method,
        status=MemberStatus.PENDING_DOCS,
        joined_at=joined_at,
        access_email_requested=bool(body.send_access_email),
        member_type=member_type,
        internal_notes=internal_notes,
        is_manual=body.is_manual,
        signup_source=SignupSource.ADMIN.value,
        signup_ip=get_client_ip(request),
        signup_user_agent=request.headers.get("user-agent"),
    )

    db.add(member)
    db.flush()
    apply_membership_defaults(
        member=member,
        org=admin.organization,
        membership_type=membership_type,
        reference_time=joined_at,
        membership_fee_snapshot=body.membership_fee_snapshot,
    )

    email_sent = False
    email_status = "not_requested"
    registration_email_status = "not_requested"
    if body.send_access_email:
        from app.services.member_onboarding import queue_member_onboarding

        queue_member_onboarding(db, request, member)
        email_status = "queued"
        registration_email_status = "queued"
    access_email_sent_at = None
    audit.log_operation(
        db,
        action="member.manual_create",
        entity_type="member",
        entity_id=member.id,
        actor_admin_id=admin.id,
        actor_role=AdminRole.ORG_ADMIN.value,
        metadata={
            "org_id": admin.org_id,
            "email_sent": email_sent,
            "email_status": email_status,
            "registration_email_status": registration_email_status,
            "is_manual": member.is_manual,
        },
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()

    return {
        "id": member.id,
        "first_name": member.first_name,
        "last_name": member.last_name,
        "email": member.email,
        "phone": member.phone,
        "fiscal_code": member.fiscal_code,
        "payment_method": _serialize_member_payment_method(member.payment_method),
        "status": member.status.value if member.status else None,
        "joined_at": member.joined_at.isoformat() if member.joined_at else None,
        "member_type": member.member_type,
        "membership_type": resolve_member_membership_type(member),
        "membership_type_label": membership_type_label(
            resolve_member_membership_type(member)
        ),
        "valid_from": (
            membership_datetime_iso(resolve_member_valid_from(member))
            if resolve_member_valid_from(member)
            else None
        ),
        "valid_until": (
            membership_datetime_iso(resolve_member_valid_until(member))
            if resolve_member_valid_until(member)
            else None
        ),
        "membership_fee_snapshot": membership_amount_to_float(
            getattr(member, "membership_fee_snapshot", None)
        ),
        "internal_notes": member.internal_notes,
        "is_manual": member.is_manual,
        "email_sent": email_sent,
        "email_status": email_status,
        "registration_email_status": registration_email_status,
        "access_email_sent_at": access_email_sent_at.isoformat()
        if access_email_sent_at
        else None,
    }


@router.get("/members/{member_id}")
def get_member_detail(
    request: Request,
    member_id: int,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    member = _get_org_admin_member_or_404(
        db=db,
        admin=admin,
        member_id=member_id,
    )
    return _build_org_member_detail_payload(
        db=db,
        admin=admin,
        member=member,
        request=request,
    )


@router.patch("/members/{member_id}/membership-type")
def correct_member_membership_type(
    request: Request, member_id: int, body: MembershipTypeCorrectionBody,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(401, "Not authenticated")
    member = correct_temporary_membership_to_annual(db, member_id=member_id, actor=admin, request=request)
    db.commit()
    return _build_org_member_detail_payload(db=db, admin=admin, member=member, request=request)


@router.patch("/members/{member_id}/profile")
def update_member_profile(
    request: Request,
    member_id: int,
    body: UpdateMemberProfileBody,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    member = _get_org_admin_member_or_404(
        db=db,
        admin=admin,
        member_id=member_id,
        include_deleted=False,
    )

    first_name = body.first_name.strip()
    last_name = body.last_name.strip()
    if not first_name or not last_name:
        raise HTTPException(status_code=422, detail="Nome e cognome sono obbligatori.")

    email = _validate_optional_email(body.email, field_name="Email")
    phone = _normalize_optional_text(body.phone)
    fiscal_code = _normalize_optional_text(body.fiscal_code)
    if fiscal_code:
        fiscal_validation = validate_fiscal_code(fiscal_code=fiscal_code)
        if not fiscal_validation.is_formally_valid:
            raise HTTPException(
                status_code=422,
                detail="Codice fiscale non valido. Verifica formato e checksum.",
            )
        fiscal_code = fiscal_validation.normalized

    birth_date = _parse_optional_birth_date(body.birth_date)
    birth_place_unchanged = (
        normalize_municipality_text(body.birth_place)
        == normalize_municipality_text(member.birth_place)
        and (body.birth_place_code or "").strip().upper()
        == (member.birth_place_code or "").strip().upper()
    )
    if birth_place_unchanged:
        # Imported profiles may lack a municipality code. Unrelated edits must
        # preserve that historical pair rather than require a new selection.
        birth_place, birth_place_code = member.birth_place, member.birth_place_code
    else:
        birth_place, birth_place_code = _normalize_member_identity_document_fields(
            birth_place=body.birth_place,
            birth_place_code=body.birth_place_code,
        )
    internal_notes = _normalize_optional_text(body.internal_notes)
    membership_type = normalize_membership_type(body.membership_type)
    if (
        membership_type == "temporary"
        and not organization_allows_custom_membership_types(admin.organization)
    ):
        raise HTTPException(
            status_code=400,
            detail="La tessera temporanea non ? abilitata per la tua associazione.",
        )
    membership_fee_snapshot = (
        quantize_membership_amount(body.membership_fee_snapshot)
        if body.membership_fee_snapshot is not None
        else None
    )

    if email:
        existing = (
            db.query(Member)
            .filter(
                Member.id != member.id,
                func.lower(Member.email) == email.lower(),
                Member.org_id == admin.org_id,
                Member.deleted_at.is_(None),
                Member.status != MemberStatus.REJECTED,
            )
            .first()
        )
        if existing:
            raise HTTPException(
                status_code=409,
                detail="Esiste già un socio con questa email per la tua associazione.",
            )

    membership_type_corrected = (
        body.membership_type is not None
        and resolve_member_membership_type(member) == "temporary"
        and membership_type == "annual"
    )
    if membership_type_corrected:
        # Lock and validate the financial workflow before changing identity data.
        member = correct_temporary_membership_to_annual(db, member_id=member.id, actor=admin, request=request)

    changed_fields: list[str] = []

    def apply_change(field_name: str, new_value):
        current_value = getattr(member, field_name)
        if current_value != new_value:
            setattr(member, field_name, new_value)
            changed_fields.append(field_name)

    apply_change("first_name", first_name)
    apply_change("last_name", last_name)
    apply_change("email", email)
    apply_change("phone", phone)
    apply_change("birth_date", birth_date)
    apply_change("birth_place", birth_place)
    apply_change("birth_place_code", birth_place_code)
    apply_change("fiscal_code", fiscal_code)
    apply_change("internal_notes", internal_notes)

    current_membership_type = resolve_member_membership_type(member)
    if membership_type_corrected:
        changed_fields.extend(["membership_type", "valid_until"])
        if membership_fee_snapshot is not None:
            apply_change("membership_fee_snapshot", membership_fee_snapshot)
    elif body.membership_type is not None and current_membership_type != membership_type:
        from app.services.annual_memberships import cancel_current_annual_membership_term
        cancel_current_annual_membership_term(db, member, now=datetime.utcnow())
        apply_membership_defaults(
            member=member, org=admin.organization, membership_type=membership_type,
            reference_time=member.joined_at or datetime.utcnow(), membership_fee_snapshot=membership_fee_snapshot,
        )
        changed_fields.extend(["membership_type", "valid_from", "valid_until", "membership_fee_snapshot"])
    elif membership_fee_snapshot is not None and member.membership_fee_snapshot != membership_fee_snapshot:
        member.membership_fee_snapshot = membership_fee_snapshot
        changed_fields.append("membership_fee_snapshot")

    if not changed_fields:
        return _build_org_member_detail_payload(
            db=db,
            admin=admin,
            member=member,
            request=request,
        )

    db.flush()
    audit.log_operation(
        db,
        action="member.update",
        entity_type="member",
        entity_id=member.id,
        actor_admin_id=admin.id,
        actor_role=AdminRole.ORG_ADMIN.value,
        metadata={
            "org_id": admin.org_id,
            "fields": changed_fields,
        },
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()
    db.refresh(member)

    return _build_org_member_detail_payload(
        db=db,
        admin=admin,
        member=member,
        request=request,
    )


@router.post("/members/{member_id}/card-email")
def send_member_card_email(
    request: Request,
    member_id: int,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    member = _get_org_admin_member_or_404(
        db=db,
        admin=admin,
        member_id=member_id,
        include_deleted=False,
    )
    result = queue_member_card_email(
        db,
        request,
        member.id,
        require_active=True,
        require_approved_document=False,
    )

    if not result.get("queued"):
        reason = result.get("reason")
        if reason == "member_email_missing":
            raise HTTPException(
                status_code=400,
                detail="Il socio non ha un'email valida salvata in anagrafica.",
            )
        if reason == "card_missing":
            raise HTTPException(
                status_code=409,
                detail="Tessera non disponibile per questo socio.",
            )
        if reason == "member_not_active":
            raise HTTPException(
                status_code=409,
                detail="La tessera può essere inviata solo a soci con tessera attiva.",
            )
        raise HTTPException(
            status_code=500,
            detail="Errore durante la preparazione dell'email tessera.",
        )

    audit.log_operation(
        db,
        action="member.card_email.manual",
        entity_type="member",
        entity_id=member.id,
        actor_admin_id=admin.id,
        actor_role=AdminRole.ORG_ADMIN.value,
        metadata={
            "org_id": admin.org_id,
            "outbox_id": result.get("outbox_id"),
        },
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()

    return {
        "ok": True,
        "queued": True,
        "outbox_id": result.get("outbox_id"),
    }


@router.get("/members/{member_id}/card.pdf")
def download_member_card_pdf(
    request: Request,
    member_id: int,
    disposition: str = Query(default="attachment"),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    member = _get_org_admin_member_or_404(
        db=db,
        admin=admin,
        member_id=member_id,
        include_deleted=False,
    )
    pdf_bytes = _member_card_pdf_bytes(member, request)
    safe_slug = ((member.organization.slug if member.organization else "assonam") or "assonam").replace("/", "_")
    filename = f"tessera_{safe_slug}_{member.card_year}_{member.card_no}.pdf"
    content_disposition = "inline" if disposition == "inline" else "attachment"

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'{content_disposition}; filename="{filename}"',
        },
    )


@router.get("/members/{member_id}/documents/{doc_id}")
def download_member_document(
    request: Request,
    member_id: int,
    doc_id: int,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    doc = db.query(MemberDocument).filter(MemberDocument.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    if doc.member_id != member_id:
        raise HTTPException(
            status_code=404, detail="Document not found for this member"
        )

    # Check ownership via member
    if doc.member.org_id != admin.org_id:
        raise HTTPException(status_code=403, detail="Forbidden")

    full_path = os.path.join(settings.UPLOAD_DIR, doc.rel_path)
    if not os.path.exists(full_path):
        raise HTTPException(status_code=404, detail="File missing on disk")

    return FileResponse(
        full_path,
        filename=doc.original_filename,
        media_type=doc.mime_type or "application/octet-stream",
        content_disposition_type="attachment",
    )


@router.get("/documents/{doc_id}")
def download_document(
    request: Request,
    doc_id: int,
    preview: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    doc = db.query(MemberDocument).filter(MemberDocument.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    # Check ownership via member
    if doc.member.org_id != admin.org_id:
        raise HTTPException(status_code=403, detail="Forbidden")

    full_path = os.path.join(settings.UPLOAD_DIR, doc.rel_path)
    if not os.path.exists(full_path):
        raise HTTPException(status_code=404, detail="File missing on disk")

    safe_inline_types = {"application/pdf", "image/jpeg", "image/png", "image/webp", "image/gif"}
    media_type = doc.mime_type or "application/octet-stream"
    return FileResponse(
        full_path, filename=doc.original_filename, media_type=media_type,
        content_disposition_type="inline" if preview and media_type in safe_inline_types else "attachment",
        headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"},
    )


class MemberDecisionBody(BaseModel):
    decision: str
    notes: Optional[str] = None


class ManualPaymentBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    amount: float = Field(..., gt=0)
    method: str
    paid_at: date
    notes: Optional[str] = None


@router.post("/members/{member_id}/send-access")
def send_member_access(
    request: Request,
    member_id: int,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    from app.services.member_bulk import acquire_sqlite_member_action_lock

    acquire_sqlite_member_action_lock(db)
    member = (
        db.query(Member)
        .filter(
            Member.id == member_id,
            Member.org_id == admin.org_id,
            Member.deleted_at.is_(None),
        )
        .populate_existing()
        .with_for_update()
        .first()
    )
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    if not is_member_active(member, now=datetime.utcnow()):
        raise HTTPException(status_code=403, detail="account non attivo")

    if not member.email:
        raise HTTPException(
            status_code=400, detail="Inserisci email per inviare accesso."
        )

    if member.password_hash:
        raise HTTPException(
            status_code=400, detail="Accesso già attivo per questo socio."
        )

    last_token = _get_last_access_email_token(db, member.id)
    if last_token and last_token.created_at:
        elapsed = datetime.utcnow() - last_token.created_at
        if elapsed < timedelta(minutes=ACCESS_EMAIL_THROTTLE_MINUTES):
            remaining_seconds = int(
                timedelta(minutes=ACCESS_EMAIL_THROTTLE_MINUTES).total_seconds()
                - elapsed.total_seconds()
            )
            remaining_minutes = max(1, int((remaining_seconds + 59) // 60))
            raise HTTPException(
                status_code=429,
                detail=f"Accesso inviato di recente. Riprova tra {remaining_minutes} minuti.",
            )

    _outbox_id, sent_at = _send_member_magic_link(db, request, member)
    email_sent = False
    email_status = "queued"

    audit.log_operation(
        db,
        action="member.access_sent",
        entity_type="member",
        entity_id=member.id,
        actor_admin_id=admin.id,
        actor_role=AdminRole.ORG_ADMIN.value,
        metadata={
            "org_id": admin.org_id,
            "email_sent": email_sent,
            "email_status": email_status,
        },
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()

    return {
        "ok": True,
        "email_sent": email_sent,
        "email_status": email_status,
        "last_access_email_at": sent_at.isoformat() if sent_at else None,
    }


@router.post("/members/{member_id}/send-onboarding")
def send_member_onboarding(
    request: Request,
    member_id: int,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    from app.services.member_bulk import acquire_sqlite_member_action_lock
    from app.services.member_onboarding import queue_member_onboarding

    acquire_sqlite_member_action_lock(db)
    member = (
        db.query(Member)
        .filter(Member.id == member_id, Member.org_id == admin.org_id, Member.deleted_at.is_(None))
        .populate_existing()
        .with_for_update()
        .first()
    )
    if member is None:
        raise HTTPException(status_code=404, detail="Member not found")
    pending_signup = member.status in {
        MemberStatus.PENDING_VERIFICATION, MemberStatus.PENDING_DOCS, MemberStatus.PENDING_CARDS,
    }
    active_without_password = is_member_active(member) and not member.password_hash
    if member.signup_source != SignupSource.ADMIN.value or not (pending_signup or active_without_password):
        raise HTTPException(status_code=409, detail="L'invito è disponibile per le iscrizioni manuali ancora da completare.")
    if not (member.email or "").strip():
        raise HTTPException(status_code=400, detail="Inserisci l'email del socio prima di inviare l'invito.")

    outbox_id = queue_member_onboarding(db, request, member)
    member.access_email_requested = True
    audit.log_operation(
        db, action="member.onboarding_invitation_queued", entity_type="member", entity_id=member.id,
        actor_admin_id=admin.id, actor_role=AdminRole.ORG_ADMIN.value,
        metadata={"org_id": admin.org_id, "email_status": "queued", "outbox_id": outbox_id},
        ip=get_client_ip(request), user_agent=request.headers.get("user-agent"),
    )
    db.commit()
    return {"ok": True, "email_sent": False, "email_status": "queued", "registration_email_status": "queued"}


@router.post(
    "/members/{member_id}/decision",
    dependencies=[Depends(sqlite_card_allocation_request_guard)],
)
def member_decision(
    request: Request,
    member_id: int,
    body: MemberDecisionBody,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    if body.decision not in ["approve", "reject"]:
        raise HTTPException(status_code=400, detail="Invalid decision")

    member = db.query(Member).filter(Member.id == member_id).first()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    if member.org_id != admin.org_id:
        raise HTTPException(status_code=403, detail="Forbidden")
    if member.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Member not found")

    org = member.organization or db.query(Organization).filter(Organization.id == member.org_id).first()
    requires_payment = organization_requires_membership_payment(org)
    activation_reason = None

    member.decision_at = datetime.utcnow()
    member.decision_by_admin_id = admin.id
    member.decision_notes = body.notes

    # Apply decision
    if body.decision == "approve":
        if requires_payment and not payment_status_is_paid(member.payment_status):
            member.status = MemberStatus.PENDING_CARDS
            activation_reason = "payment_pending"
        else:
            fulfillment = maybe_fulfill_member_card(
                db=db,
                member=member,
                org=org,
                request=None,
            )
            if fulfillment.reason == "member_deleted":
                db.rollback()
                raise HTTPException(status_code=404, detail="Member not found")
            if not fulfillment.issued_card and fulfillment.reason == "card_stock_exhausted":
                member.status = MemberStatus.PENDING_CARDS
            if member.status != MemberStatus.ACTIVE:
                activation_reason = fulfillment.reason
        if member.status == MemberStatus.ACTIVE:
            from app.services.annual_memberships import reactivate_current_annual_membership_term

            # maybe_fulfill_member_card dual-writes a pending annual term; flush
            # it before the explicit reactivation lookup to avoid a duplicate
            # in the same unit of work.
            db.flush()
            reactivate_current_annual_membership_term(db, member, now=member.decision_at)
    else:
        from app.services.annual_memberships import cancel_current_annual_membership_term

        cancel_current_annual_membership_term(db, member, now=member.decision_at)
        member.status = MemberStatus.REJECTED

    db.commit()

    audit.log_operation(
        db,
        action="member.decision",
        entity_type="member",
        entity_id=member.id,
        actor_admin_id=admin.id,
        actor_role="org_admin",
        metadata={
            "decision": body.decision,
            "notes": body.notes,
            "new_status": member.status.value,
        },
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()

    if body.decision == "approve" and member.status == MemberStatus.ACTIVE:
        try:
            maybe_send_member_card_ready_email(db, request, member.id)
        except Exception:
            logger.exception(
                "Failed card email hook after member approval for member_id=%s",
                member.id,
            )

    if body.decision == "reject":
        activation_status = "rejected"
    elif is_member_active(member, now=datetime.utcnow()):
        activation_status = "active"
    elif member.status == MemberStatus.ACTIVE:
        activation_status = "membership_expired"
    else:
        activation_status = activation_reason or "activation_pending"
    return {
        "ok": True, "status": member.status.value,
        "activation_status": activation_status,
        "reason": None if activation_status in {"active", "rejected"} else activation_status,
    }


@router.post(
    "/members/{member_id}/payments/manual",
    dependencies=[Depends(sqlite_card_allocation_request_guard)],
)
def create_manual_payment(
    request: Request,
    member_id: int,
    body: ManualPaymentBody,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    from app.services.card_allocation import lock_card_allocation
    lock_card_allocation(db, admin.org_id, datetime.utcnow().year)
    member = db.query(Member).filter(Member.id == member_id).with_for_update().populate_existing().first()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    if member.org_id != admin.org_id:
        raise HTTPException(status_code=403, detail="Forbidden")

    method = body.method.strip().lower()
    if method not in {
        "contanti",
        "bonifico",
        "altro",
        "cash",
        "bank_transfer",
        "other",
    }:
        raise HTTPException(status_code=400, detail="Metodo di pagamento non valido.")

    amount_cents = int(round(body.amount * 100))
    if amount_cents <= 0:
        raise HTTPException(status_code=400, detail="Importo non valido.")

    paid_at = datetime.combine(body.paid_at, datetime.min.time())
    notes = body.notes.strip() if body.notes else None
    if notes == "":
        notes = None

    org = member.organization or db.query(Organization).filter(Organization.id == member.org_id).first()
    requires_membership_payment = organization_requires_membership_payment(org)
    amount_decimal = Decimal(str(body.amount))
    if (
        not requires_membership_payment
        and not member.decision_at
        and member.status != MemberStatus.REJECTED
    ):
        member.decision_at = datetime.utcnow()
        member.decision_by_admin_id = admin.id
        if not member.decision_notes:
            member.decision_notes = "Pagamento manuale"
    membership_payment, fulfillment, _created = apply_manual_membership_payment(
        db=db,
        member=member,
        org=org,
        admin_id=admin.id,
        amount=amount_decimal,
        currency=(org.membership_fee_currency or "EUR") if org else "EUR",
        reason=normalize_membership_payment_reason(org) if org else "Quota associativa",
        notes=notes,
        request=None,
        paid_at=paid_at,
    )
    if not _created and membership_payment.source != MembershipPaymentSource.MANUAL.value:
        raise HTTPException(status_code=409, detail="La quota risulta già pagata online.")
    if not _created and (
        membership_payment.amount != amount_decimal.quantize(Decimal("0.01"))
        or (membership_payment.confirmed_at and membership_payment.confirmed_at.date() != body.paid_at)
    ):
        raise HTTPException(status_code=409, detail="La quota è già registrata con dati diversi. Verifica il pagamento esistente.")
    legacy_payment = create_legacy_manual_member_payment(
        db=db, member=member, org=org, admin_id=admin.id,
        amount=membership_payment.amount,
        method=method, notes=membership_payment.notes,
        paid_at=membership_payment.confirmed_at, membership_payment=membership_payment,
    )
    if not member.decision_at and member.status != MemberStatus.REJECTED:
        member.decision_at = datetime.utcnow()
        member.decision_by_admin_id = admin.id
        if not member.decision_notes:
            member.decision_notes = "Pagamento manuale"

    db.commit()
    db.refresh(legacy_payment)
    db.refresh(member)

    audit.log_operation(
        db,
        action="member.payment.manual",
        entity_type="member_payment",
        entity_id=legacy_payment.id,
        actor_admin_id=admin.id,
        actor_role=AdminRole.ORG_ADMIN.value,
        metadata={
            "org_id": admin.org_id,
            "member_id": member.id,
            "amount_cents": amount_cents,
            "method": method,
            "paid_at": paid_at.isoformat(),
            "membership_payment_id": membership_payment.id,
        },
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    audit.log_operation(
        db,
        action="member.payment.membership_manual",
        entity_type="membership_payment",
        entity_id=membership_payment.id,
        actor_admin_id=admin.id,
        actor_role=AdminRole.ORG_ADMIN.value,
        metadata={
            "org_id": admin.org_id,
            "member_id": member.id,
            "status": membership_payment.status,
            "source": membership_payment.source,
        },
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()

    if fulfillment.issued_card:
        try:
            maybe_send_member_card_ready_email(db, request, member.id)
        except Exception:
            logger.exception(
                "Failed card email hook after manual payment for member_id=%s",
                member.id,
            )

    return {
        "ok": True,
        "payment": {
            "id": legacy_payment.id,
            "amount_cents": legacy_payment.amount_cents,
            "amount": round(legacy_payment.amount_cents / 100, 2),
            "method": legacy_payment.method,
            "paid_at": legacy_payment.paid_at.isoformat() if legacy_payment.paid_at else None,
            "notes": legacy_payment.notes,
        },
        "member_status": member.status.value if member.status else None,
        "card_assigned": fulfillment.issued_card,
        "membership_payment": {
            "id": membership_payment.id,
            "status": membership_payment.status,
            "source": membership_payment.source,
            "amount": float(membership_payment.amount),
            "currency": membership_payment.currency,
            "payment_reason": membership_payment.payment_reason,
            "confirmed_at": membership_payment.confirmed_at.isoformat()
            if membership_payment.confirmed_at
            else None,
            "notes": membership_payment.notes,
        },
    }


@router.delete("/members/{member_id}")
def delete_member(
    request: Request,
    member_id: int,
    db: Session = Depends(get_db),
):
    """
    Delete (soft-delete) a member.
    Revokes access immediately.
    """
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    member = db.query(Member).filter(Member.id == member_id).first()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    if member.org_id != admin.org_id:
        raise HTTPException(status_code=403, detail="Forbidden")

    from app.services.annual_memberships import cancel_current_annual_membership_term

    now = datetime.utcnow()
    released_card_no = member.card_no
    released_card_namespace = getattr(member, "card_namespace", "digital")
    released_card_year = member.card_year
    released_batch_id = member.batch_id
    member = replace_member_password(
        db,
        member_id=member.id,
        expected_version=member.auth_version,
        password_hash=None,
    )
    cancel_current_annual_membership_term(db, member, now=now)
    release_card_number(
        db,
        org_id=member.org_id,
        year=released_card_year,
        card_no=released_card_no,
        card_namespace=released_card_namespace,
        batch_id=released_batch_id,
    )
    member.deleted_at = now
    member.deleted_by_admin_id = admin.id
    member.status = MemberStatus.REJECTED
    member.decision_at = now
    member.decision_by_admin_id = admin.id
    # Purge key identifiers so the member can be re-created later if needed.
    member.email = None
    member.phone = None
    member.fiscal_code = None
    member.birth_date = None
    member.birth_place = None
    member.birth_place_code = None
    member.gender = None
    member.password_hash = None
    member.card_no = None
    member.card_year = None
    member.card_design_variant = None
    member.batch_id = None
    member.numbering_scope_id = None
    member.external_customer_id = None
    if not member.decision_notes:
        member.decision_notes = "Disattivato da amministratore"

    db.commit()

    audit.log_operation(
        db,
        action="member.delete",
        entity_type="member",
        entity_id=member.id,
        actor_admin_id=admin.id,
        actor_role="org_admin",
        metadata={"email": member.email, "released_card_no": released_card_no},
        ip=get_client_ip(request),
    )
    db.commit()

    return {"ok": True}


class ReviewBody(BaseModel):
    status: str
    notes: Optional[str] = None


class RejectBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    rejection_note: str


def _apply_doc_review(
    db: Session,
    request: Request,
    admin: AdminUser,
    doc: MemberDocument,
    status: str,
    rejection_note: Optional[str] = None,
):
    from app.services.member_bulk import acquire_sqlite_member_action_lock

    acquire_sqlite_member_action_lock(db)
    member = db.query(Member).filter(Member.id == doc.member_id, Member.org_id == admin.org_id,
        Member.deleted_at.is_(None)).with_for_update().populate_existing().first()
    if member is None:
        raise HTTPException(status_code=404, detail="Member not found")
    doc = db.query(MemberDocument).filter(MemberDocument.id == doc.id,
        MemberDocument.member_id == member.id).with_for_update().populate_existing().one()
    if doc.status in {DocStatus.APPROVED.value, DocStatus.REJECTED.value}:
        same_decision = doc.status == status and (status != DocStatus.REJECTED.value
            or (doc.rejection_note or "").strip() == (rejection_note or "").strip())
        if not same_decision:
            raise HTTPException(status_code=409, detail="Il documento è già stato valutato. La decisione e le note non possono essere modificate.")
        db.rollback()
        return {"email_status": "unchanged", "member_notification_status": "existing"}
    if doc.status not in {DocStatus.PENDING.value, "uploaded"}:
        raise HTTPException(status_code=409, detail="Il documento non è in attesa di verifica.")
    if db.query(MemberDocument.id).filter(MemberDocument.replaces_document_id == doc.id).first():
        raise HTTPException(status_code=409, detail="Questo documento è stato sostituito. Valuta la versione più recente.")

    doc.status = status
    doc.reviewed_at = datetime.utcnow()
    doc.reviewed_by = admin.id
    doc.reviewed_by_admin_id = admin.id
    doc.rejection_note = rejection_note if status == DocStatus.REJECTED.value else None
    if status == DocStatus.REJECTED.value:
        doc.review_notes = rejection_note
    notification_created = status == DocStatus.REJECTED.value and notify_member_about_document_rejection(db, doc)
    audit.log_operation(
        db,
        action="member_doc.review",
        entity_type="member_document",
        entity_id=doc.id,
        actor_admin_id=admin.id,
        actor_role="org_admin",
        metadata={
            "status": status,
            "rejection_note": rejection_note,
            "member_id": doc.member_id,
        },
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()

    email_status = "not_requested"
    if status == DocStatus.REJECTED.value:
        reviewed_member_id = doc.member_id
        reviewed_document_id = doc.id
        try:
            queued = enqueue_document_rejection_email(db, request, doc)
            db.commit()
            email_status = "queued" if queued else "not_available"
        except Exception:
            # The immutable review and member notification already succeeded.
            # Report a queue failure so the admin can use the explicit resend.
            db.rollback()
            email_status = "failed"
            logger.exception("Failed to queue document correction email for member_id=%s doc_id=%s",
                reviewed_member_id, reviewed_document_id)
    if status == DocStatus.APPROVED.value:
        try:
            maybe_send_member_card_ready_email(db, request, doc.member_id)
        except Exception:
            logger.exception(
                "Failed post-verification card email hook for member_id=%s doc_id=%s",
                doc.member_id,
                doc.id,
            )
    return {"email_status": email_status,
        "member_notification_status": "created" if notification_created else "not_requested"}


@router.post("/documents/{doc_id}/approve")
def approve_document(
    request: Request,
    doc_id: int,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    doc = db.query(MemberDocument).filter(MemberDocument.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    if doc.member.org_id != admin.org_id:
        raise HTTPException(status_code=403, detail="Forbidden")

    result = _apply_doc_review(db, request, admin, doc, DocStatus.APPROVED.value)

    return {
        "ok": True,
        "doc_status": doc.status,
        "member_status": doc.member.status.value,
        **result,
    }


@router.post("/documents/{doc_id}/reject")
def reject_document(
    request: Request,
    doc_id: int,
    body: RejectBody,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    note = body.rejection_note.strip() if body.rejection_note else ""
    if not note:
        raise HTTPException(
            status_code=400, detail="La nota di rigetto è obbligatoria."
        )

    doc = db.query(MemberDocument).filter(MemberDocument.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    if doc.member.org_id != admin.org_id:
        raise HTTPException(status_code=403, detail="Forbidden")

    result = _apply_doc_review(
        db, request, admin, doc, DocStatus.REJECTED.value, rejection_note=note
    )

    return {
        "ok": True,
        "doc_status": doc.status,
        "member_status": doc.member.status.value,
        **result,
    }


@router.post("/documents/{doc_id}/review")
def review_document(
    request: Request,
    doc_id: int,
    body: ReviewBody,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    if body.status not in ["approved", "rejected"]:
        raise HTTPException(status_code=400, detail="Invalid status")

    doc = db.query(MemberDocument).filter(MemberDocument.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    if doc.member.org_id != admin.org_id:
        raise HTTPException(status_code=403, detail="Forbidden")

    if body.status == "rejected":
        note = body.notes.strip() if body.notes else ""
        if not note:
            raise HTTPException(
                status_code=400, detail="La nota di rigetto è obbligatoria."
            )
        result = _apply_doc_review(
            db, request, admin, doc, DocStatus.REJECTED.value, rejection_note=note
        )
    else:
        result = _apply_doc_review(db, request, admin, doc, DocStatus.APPROVED.value)

    return {
        "ok": True,
        "doc_status": doc.status,
        "member_status": doc.member.status.value,
        **result,
    }


@router.post("/documents/{doc_id}/resend-correction")
def resend_document_correction(
    request: Request,
    doc_id: int,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    from app.services.member_bulk import acquire_sqlite_member_action_lock

    acquire_sqlite_member_action_lock(db)
    doc = db.query(MemberDocument).filter(MemberDocument.id == doc_id).first()
    if doc is None or doc.member.org_id != admin.org_id:
        raise HTTPException(status_code=404, detail="Document not found")
    member = db.query(Member).filter(Member.id == doc.member_id, Member.org_id == admin.org_id,
        Member.deleted_at.is_(None)).with_for_update().populate_existing().first()
    if member is None:
        raise HTTPException(status_code=404, detail="Member not found")
    doc = db.query(MemberDocument).filter(MemberDocument.id == doc_id).with_for_update().populate_existing().one()
    outbox_id = resend_document_correction_email(db, request, doc)
    audit.log_operation(db, action="member.document.correction_requested", entity_type="member_document",
        entity_id=doc.id, actor_admin_id=admin.id, actor_role="org_admin", org_id=admin.org_id,
        metadata={"org_id": admin.org_id, "member_id": member.id, "outbox_id": outbox_id}, ip=get_client_ip(request))
    db.commit()
    return {"ok": True, "email_status": "queued"}


@router.get("/members.csv")
def export_members_csv(
    request: Request,
    db: Session = Depends(get_db),
):
    """Export all members as CSV, scoped to the org admin's organization."""
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    now = datetime.utcnow()
    return StreamingResponse(
        iter_members_csv(org_id=admin.org_id, now=now),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=soci.csv"},
    )


@router.get("/members.xlsx")
def export_members_xlsx(
    request: Request,
    member_id: int | None = Query(default=None, gt=0),
    status: str | None = Query(default=None),
    q: str | None = Query(default=None),
    access: str | None = Query(default=None),
    source: str | None = Query(default=None),
    docs: str | None = Query(default=None),
    order: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    """Export the authorized member register, optionally using the list filters."""
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    now = datetime.utcnow()
    pending_statuses = [
        MemberStatus.PENDING_VERIFICATION,
        MemberStatus.PENDING_DOCS,
        MemberStatus.PENDING_CARDS,
    ]
    if member_id is not None:
        members = [_get_org_admin_member_or_404(
            db=db, admin=admin, member_id=member_id, include_deleted=False,
        )]
    elif any(value is not None for value in (status, q, access, source, docs, order)):
        query = build_org_member_query(db, org_id=admin.org_id, status=status, access=access, source=source, docs=docs, order=order, now=now)
        members, _, _ = search_member_page(
            query, normalize_member_search(q), limit=2_147_483_647, offset=0
        )
    else:
        members = (
            db.query(Member)
            .filter(
                Member.org_id == admin.org_id,
                Member.deleted_at.is_(None),
                or_(
                    and_(*member_active_filters(now=now)),
                    Member.status.in_(pending_statuses),
                ),
            )
            .order_by(Member.last_name, Member.first_name)
            .all()
        )
    organization = admin.organization
    payload = build_members_workbook(
        organization=organization,
        members=members,
        generated_at=now,
    )
    safe_slug = re.sub(r"[^a-z0-9-]+", "-", (organization.slug or "associazione").lower()).strip("-")
    export_prefix = f"scheda-socio-{member_id}" if member_id is not None else "libro-soci"
    filename = f"{export_prefix}-{safe_slug or 'associazione'}-{now.strftime('%Y%m%d')}.xlsx"
    return StreamingResponse(
        payload,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/cards")
def card_stock(request: Request, db: Session = Depends(get_db)):
    """Return card stock summary scoped to the org admin's organization."""
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    return _compute_org_card_stock(db, admin.org_id, now=datetime.utcnow())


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


@router.get("/forms/summary")
def list_association_form_summaries(request: Request, db: Session = Depends(get_db)):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    forms = db.query(AssociationForm).options(joinedload(AssociationForm.organization)).filter(
        AssociationForm.association_id == admin.org_id
    ).order_by(AssociationForm.updated_at.desc(), AssociationForm.id.desc()).all()
    counts = load_form_counts(db, [form.id for form in forms])
    return {"items": [serialize_form_summary(form, counts[form.id]) for form in forms], "total": len(forms),
            "field_types": sorted(ALLOWED_FORM_FIELD_TYPES), "visibility_options": sorted(ALLOWED_FORM_VISIBILITY)}


@router.get("/forms")
def list_association_forms(
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)

    forms = (
        db.query(AssociationForm)
        .options(
            selectinload(AssociationForm.fields),
            selectinload(AssociationForm.whatsapp_automations),
            joinedload(AssociationForm.organization),
            joinedload(AssociationForm.admin_notification_template),
            joinedload(AssociationForm.user_confirmation_template),
        )
        .filter(AssociationForm.association_id == admin.org_id)
        .order_by(AssociationForm.updated_at.desc(), AssociationForm.id.desc())
        .all()
    )
    counts = load_form_counts(db, [form.id for form in forms])
    return {
        "items": [serialize_form(form, counts=counts[form.id]) for form in forms],
        "total": len(forms),
        "field_types": sorted(ALLOWED_FORM_FIELD_TYPES),
        "visibility_options": sorted(ALLOWED_FORM_VISIBILITY),
    }


@router.post("/forms", status_code=201)
def create_association_form(
    body: CreateAssociationFormBody,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)

    form = AssociationForm(
        association_id=admin.org_id,
        created_by_user_id=admin.id,
    )
    requested_slug = body.public_slug or body.title
    form.public_slug = build_unique_form_slug(db, base_slug=requested_slug)
    apply_form_updates(
        db,
        form=form,
        title=body.title,
        description=body.description,
        accent_color=body.accent_color,
        submit_button_text=body.submit_button_text,
        show_logo=body.show_logo,
        cover_image_url=body.cover_image_url,
        page_style=body.page_style,
        font_preset=body.font_preset,
        public_slug=form.public_slug,
        is_active=body.is_active,
        visibility=body.visibility,
        success_message=body.success_message,
        notification_email=body.notification_email,
        allow_multiple_submissions=body.allow_multiple_submissions,
        form_type=body.form_type,
        member_booking_visibility=body.member_booking_visibility,
        member_booking_visible_until=body.member_booking_visible_until,
        booking_enabled=body.booking_enabled,
        booking_requires_manual_confirmation=body.booking_requires_manual_confirmation,
        booking_success_message_override=body.booking_success_message_override,
        booking_notification_enabled=body.booking_notification_enabled,
        booking_admin_confirmation_email_enabled=body.booking_admin_confirmation_email_enabled,
        booking_admin_confirmation_email_subject=body.booking_admin_confirmation_email_subject,
        booking_admin_confirmation_email_body=body.booking_admin_confirmation_email_body,
        booking_auto_assign_enabled=body.booking_auto_assign_enabled,
        booking_field_mapping=body.booking_field_mapping,
        booking_event_date=body.booking_event_date,
        booking_event_time=body.booking_event_time,
        booking_event_details=body.booking_event_details,
        booking_dynamic_events_enabled=body.booking_dynamic_events_enabled,
        booking_availability_mode=body.booking_availability_mode,
        booking_event_series_ids=body.booking_event_series_ids,
        survey_post_event_enabled=body.survey_post_event_enabled,
        survey_post_event_delay_hours=body.survey_post_event_delay_hours,
        survey_post_event_message_template=body.survey_post_event_message_template,
        notify_admin_on_submit=body.notify_admin_on_submit,
        send_user_confirmation=body.send_user_confirmation,
        whatsapp_auto_reply_enabled=body.whatsapp_auto_reply_enabled,
        whatsapp_auto_reply_template=body.whatsapp_auto_reply_template,
        whatsapp_confirmation_template=body.whatsapp_confirmation_template,
        whatsapp_rejection_template=body.whatsapp_rejection_template,
        admin_notification_template_id=body.admin_notification_template_id,
        user_confirmation_template_id=body.user_confirmation_template_id,
        create_internal_request=body.create_internal_request,
        create_booking=body.create_booking,
    )
    db.add(form)
    db.commit()
    db.refresh(form)
    return {"form": serialize_form(get_form_for_org_admin(db, association_id=admin.org_id, form_id=form.id))}


@router.get("/forms/{form_id}")
def get_association_form_detail(
    form_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    form = get_form_for_org_admin(db, association_id=admin.org_id, form_id=form_id)
    return {"form": serialize_form(form)}


@router.put("/forms/{form_id}")
def update_association_form(
    form_id: int,
    body: UpdateAssociationFormBody,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    form = get_form_for_org_admin(db, association_id=admin.org_id, form_id=form_id)
    apply_form_updates(
        db,
        form=form,
        title=body.title,
        description=body.description,
        accent_color=body.accent_color,
        submit_button_text=body.submit_button_text,
        show_logo=body.show_logo,
        cover_image_url=body.cover_image_url,
        page_style=body.page_style,
        font_preset=body.font_preset,
        public_slug=body.public_slug or body.title,
        is_active=body.is_active,
        visibility=body.visibility,
        success_message=body.success_message,
        notification_email=body.notification_email,
        allow_multiple_submissions=body.allow_multiple_submissions,
        form_type=body.form_type,
        member_booking_visibility=body.member_booking_visibility,
        member_booking_visible_until=body.member_booking_visible_until,
        booking_enabled=body.booking_enabled,
        booking_requires_manual_confirmation=body.booking_requires_manual_confirmation,
        booking_success_message_override=body.booking_success_message_override,
        booking_notification_enabled=body.booking_notification_enabled,
        booking_admin_confirmation_email_enabled=body.booking_admin_confirmation_email_enabled,
        booking_admin_confirmation_email_subject=body.booking_admin_confirmation_email_subject,
        booking_admin_confirmation_email_body=body.booking_admin_confirmation_email_body,
        booking_auto_assign_enabled=body.booking_auto_assign_enabled,
        booking_field_mapping=body.booking_field_mapping,
        booking_event_date=body.booking_event_date,
        booking_event_time=body.booking_event_time,
        booking_event_details=body.booking_event_details,
        booking_dynamic_events_enabled=body.booking_dynamic_events_enabled,
        booking_availability_mode=body.booking_availability_mode,
        booking_event_series_ids=body.booking_event_series_ids,
        survey_post_event_enabled=body.survey_post_event_enabled,
        survey_post_event_delay_hours=body.survey_post_event_delay_hours,
        survey_post_event_message_template=body.survey_post_event_message_template,
        notify_admin_on_submit=body.notify_admin_on_submit,
        send_user_confirmation=body.send_user_confirmation,
        whatsapp_auto_reply_enabled=body.whatsapp_auto_reply_enabled,
        whatsapp_auto_reply_template=body.whatsapp_auto_reply_template,
        whatsapp_confirmation_template=body.whatsapp_confirmation_template,
        whatsapp_rejection_template=body.whatsapp_rejection_template,
        admin_notification_template_id=body.admin_notification_template_id,
        user_confirmation_template_id=body.user_confirmation_template_id,
        create_internal_request=body.create_internal_request,
        create_booking=body.create_booking,
    )
    db.commit()
    db.refresh(form)
    return {"form": serialize_form(get_form_for_org_admin(db, association_id=admin.org_id, form_id=form.id))}


@router.delete("/forms/{form_id}")
def delete_association_form(
    form_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    form = get_form_for_org_admin(db, association_id=admin.org_id, form_id=form_id)
    db.delete(form)
    db.commit()
    return {"ok": True}


@router.post("/forms/{form_id}/duplicate", status_code=201)
def duplicate_association_form(
    form_id: int,
    body: DuplicateAssociationFormBody,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    source_form = get_form_for_org_admin(db, association_id=admin.org_id, form_id=form_id)
    duplicate_title = (body.title or f"{source_form.title} copia").strip()
    duplicate_slug = build_unique_form_slug(
        db,
        base_slug=body.public_slug or f"{source_form.public_slug}-copy",
    )
    cloned_form = AssociationForm(
        association_id=admin.org_id,
        title=duplicate_title,
        description=source_form.description,
        accent_color=source_form.accent_color,
        submit_button_text=source_form.submit_button_text,
        show_logo=bool(source_form.show_logo),
        cover_image_url=source_form.cover_image_url,
        page_style=source_form.page_style,
        font_preset=getattr(source_form, "font_preset", "classic"),
        public_slug=duplicate_slug,
        is_active=False,
        visibility=source_form.visibility,
        success_message=source_form.success_message,
        notification_email=source_form.notification_email,
        allow_multiple_submissions=bool(source_form.allow_multiple_submissions),
        form_type=getattr(source_form, "form_type", "generic"),
        booking_enabled=bool(getattr(source_form, "booking_enabled", False) or source_form.create_booking),
        booking_requires_manual_confirmation=bool(
            getattr(source_form, "booking_requires_manual_confirmation", True)
        ),
        booking_success_message_override=getattr(source_form, "booking_success_message_override", None),
        booking_notification_enabled=bool(getattr(source_form, "booking_notification_enabled", True)),
        booking_admin_confirmation_email_enabled=bool(
            getattr(source_form, "booking_admin_confirmation_email_enabled", True)
        ),
        booking_admin_confirmation_email_subject=getattr(
            source_form, "booking_admin_confirmation_email_subject", None
        ),
        booking_admin_confirmation_email_body=getattr(
            source_form, "booking_admin_confirmation_email_body", None
        ),
        booking_field_mapping=getattr(source_form, "booking_field_mapping", None) or {},
        booking_event_date=getattr(source_form, "booking_event_date", None),
        booking_event_time=getattr(source_form, "booking_event_time", None),
        booking_event_details=getattr(source_form, "booking_event_details", None),
        booking_dynamic_events_enabled=bool(getattr(source_form, "booking_dynamic_events_enabled", False)),
        booking_availability_mode=getattr(source_form, "booking_availability_mode", "all"),
        booking_event_series_ids=getattr(source_form, "booking_event_series_ids", None) or [],
        notify_admin_on_submit=bool(source_form.notify_admin_on_submit),
        send_user_confirmation=bool(source_form.send_user_confirmation),
        whatsapp_auto_reply_enabled=bool(getattr(source_form, "whatsapp_auto_reply_enabled", False)),
        whatsapp_auto_reply_template=getattr(source_form, "whatsapp_auto_reply_template", None),
        whatsapp_confirmation_template=getattr(source_form, "whatsapp_confirmation_template", None),
        whatsapp_rejection_template=getattr(source_form, "whatsapp_rejection_template", None),
        admin_notification_template_id=source_form.admin_notification_template_id,
        user_confirmation_template_id=source_form.user_confirmation_template_id,
        create_internal_request=bool(source_form.create_internal_request),
        create_booking=bool(source_form.create_booking),
        created_by_user_id=admin.id,
    )
    db.add(cloned_form)
    db.flush()
    for source_field in sorted(
        list(source_form.fields or []),
        key=lambda item: (int(item.sort_order or 0), int(item.id or 0)),
    ):
        cloned_field = FormField(form_id=cloned_form.id)
        apply_form_field_updates(
            cloned_field,
            field_key=source_field.field_key,
            field_type=source_field.field_type,
            label=source_field.label,
            placeholder=source_field.placeholder,
            help_text=source_field.help_text,
            is_required=bool(source_field.is_required),
            sort_order=int(source_field.sort_order or 0),
            options=list(source_field.options_json or []),
        )
        db.add(cloned_field)
    db.commit()
    return {
        "form": serialize_form(
            get_form_for_org_admin(db, association_id=admin.org_id, form_id=cloned_form.id)
        )
    }


@router.post("/forms/{form_id}/activate")
def activate_association_form(
    form_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    form = get_form_for_org_admin(db, association_id=admin.org_id, form_id=form_id)
    form.is_active = True
    db.commit()
    db.refresh(form)
    return {"form": serialize_form(get_form_for_org_admin(db, association_id=admin.org_id, form_id=form.id))}


@router.post("/forms/{form_id}/deactivate")
def deactivate_association_form(
    form_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    form = get_form_for_org_admin(db, association_id=admin.org_id, form_id=form_id)
    form.is_active = False
    db.commit()
    db.refresh(form)
    return {"form": serialize_form(get_form_for_org_admin(db, association_id=admin.org_id, form_id=form.id))}


@router.post("/forms/{form_id}/fields", status_code=201)
def create_association_form_field(
    form_id: int,
    body: UpsertAssociationFormFieldBody,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    form = get_form_for_org_admin(db, association_id=admin.org_id, form_id=form_id)
    field = FormField(form_id=form.id)
    apply_form_field_updates(
        field,
        field_key=body.field_key,
        field_type=body.field_type,
        label=body.label,
        placeholder=body.placeholder,
        help_text=body.help_text,
        is_required=body.is_required,
        sort_order=body.sort_order,
        options=body.options,
    )
    db.add(field)
    db.commit()
    db.refresh(field)
    return {"field": serialize_form_field(field)}


@router.put("/forms/{form_id}/fields/{field_id}")
def update_association_form_field(
    form_id: int,
    field_id: int,
    body: UpsertAssociationFormFieldBody,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    get_form_for_org_admin(db, association_id=admin.org_id, form_id=form_id)
    field = (
        db.query(FormField)
        .filter(FormField.id == field_id, FormField.form_id == form_id)
        .first()
    )
    if field is None:
        raise HTTPException(status_code=404, detail="Campo non trovato.")
    apply_form_field_updates(
        field,
        field_key=body.field_key,
        field_type=body.field_type,
        label=body.label,
        placeholder=body.placeholder,
        help_text=body.help_text,
        is_required=body.is_required,
        sort_order=body.sort_order,
        options=body.options,
    )
    db.commit()
    db.refresh(field)
    return {"field": serialize_form_field(field)}


@router.delete("/forms/{form_id}/fields/{field_id}")
def delete_association_form_field(
    form_id: int,
    field_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    get_form_for_org_admin(db, association_id=admin.org_id, form_id=form_id)
    field = (
        db.query(FormField)
        .filter(FormField.id == field_id, FormField.form_id == form_id)
        .first()
    )
    if field is None:
        raise HTTPException(status_code=404, detail="Campo non trovato.")
    db.delete(field)
    db.commit()
    return {"ok": True}


@router.get("/forms/{form_id}/submissions")
def list_association_form_submissions(
    form_id: int,
    request: Request,
    limit: int | None = Query(default=None, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    status: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    form = get_form_for_org_admin(db, association_id=admin.org_id, form_id=form_id)
    query = db.query(FormSubmission).filter(FormSubmission.form_id == form_id)
    if status:
        normalized = normalize_submission_status(status)
        query = query.filter(FormSubmission.status.in_(["new", "pending"]) if normalized == "pending"
                             else FormSubmission.status == normalized)
    total = query.count()
    query = query.options(joinedload(FormSubmission.member), joinedload(FormSubmission.reviewed_by_admin),
                          selectinload(FormSubmission.bookings)).order_by(
                              FormSubmission.submitted_at.desc(), FormSubmission.id.desc()).offset(offset)
    if limit is not None:
        query = query.limit(limit)
    submissions = query.all()
    counts = load_form_counts(db, [form_id])[form_id]
    return {
        "form": serialize_form(form, counts=counts),
        "items": [serialize_submission(item) for item in submissions],
        "total": total,
        "summary": {**counts["statuses"], "booking": counts["booking_submissions"]},
    }


@router.get("/forms/{form_id}/statistics")
def association_form_statistics(form_id: int, request: Request, db: Session = Depends(get_db)):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    form = get_form_for_org_admin(db, association_id=admin.org_id, form_id=form_id)
    return survey_statistics(db, form)


@router.get("/forms/{form_id}/submissions/export.csv")
def export_association_form_submissions_csv(
    form_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    form = (
        db.query(AssociationForm)
        .options(
            selectinload(AssociationForm.fields),
            selectinload(AssociationForm.submissions),
            joinedload(AssociationForm.admin_notification_template),
            joinedload(AssociationForm.user_confirmation_template),
            selectinload(AssociationForm.bookings),
        )
        .filter(AssociationForm.id == form_id, AssociationForm.association_id == admin.org_id)
        .first()
    )
    if form is None:
        raise HTTPException(status_code=404, detail="Form non trovato.")
    csv_buffer = export_submissions_csv(form)
    filename = f"{normalize_form_slug(form.public_slug)}-submissions.csv"
    return StreamingResponse(
        csv_buffer,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@router.get("/forms/{form_id}/submissions/{submission_id}")
def get_association_form_submission_detail(
    form_id: int,
    submission_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    get_form_for_org_admin(db, association_id=admin.org_id, form_id=form_id)
    submission = (
        db.query(FormSubmission)
        .options(
            joinedload(FormSubmission.member),
            joinedload(FormSubmission.bookings),
            joinedload(FormSubmission.reviewed_by_admin),
        )
        .filter(
            FormSubmission.id == submission_id,
            FormSubmission.form_id == form_id,
            FormSubmission.association_id == admin.org_id,
        )
        .first()
    )
    if submission is None:
        raise HTTPException(status_code=404, detail="Risposta non trovata.")
    return {"submission": serialize_submission(submission)}


@router.patch("/forms/{form_id}/submissions/{submission_id}/status")
def update_association_form_submission_status(
    form_id: int,
    submission_id: int,
    body: UpdateFormSubmissionStatusBody,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)

    form = (
        db.query(AssociationForm)
        .options(joinedload(AssociationForm.organization))
        .filter(AssociationForm.id == form_id, AssociationForm.association_id == admin.org_id)
        .first()
    )
    if form is None:
        raise HTTPException(status_code=404, detail="Form non trovato.")

    submission = (
        db.query(FormSubmission)
        .options(
            joinedload(FormSubmission.member),
            joinedload(FormSubmission.reviewed_by_admin),
            joinedload(FormSubmission.bookings).joinedload(Booking.form),
            joinedload(FormSubmission.bookings).joinedload(Booking.submission).joinedload(FormSubmission.reviewed_by_admin),
            joinedload(FormSubmission.bookings).joinedload(Booking.room),
            joinedload(FormSubmission.bookings).joinedload(Booking.table),
            joinedload(FormSubmission.bookings).joinedload(Booking.events),
        )
        .filter(
            FormSubmission.id == submission_id,
            FormSubmission.form_id == form_id,
            FormSubmission.association_id == admin.org_id,
        )
        .first()
    )
    if submission is None:
        raise HTTPException(status_code=404, detail="Risposta non trovata.")

    next_status = normalize_submission_status(body.status)
    previous_status = normalize_submission_status(submission.status)
    status_changed = next_status != previous_status
    normalized_reason = _normalize_optional_text(body.reason)
    normalized_whatsapp_message = normalize_form_whatsapp_template(body.whatsapp_message)

    now = datetime.utcnow()
    submission.status = next_status
    if next_status == FORM_SUBMISSION_STATUS_PENDING:
        submission.reviewed_at = None
        submission.reviewed_by_admin_id = None
        submission.review_reason = None
    else:
        submission.reviewed_at = now
        submission.reviewed_by_admin_id = admin.id
        submission.review_reason = (
            normalized_reason if next_status == FORM_SUBMISSION_STATUS_REJECTED else None
        )

    booking = next(iter(submission.bookings or []), None)
    previous_booking_status = booking.status if booking is not None else None
    if booking is not None:
        target_booking_status = None
        if next_status == "confirmed":
            target_booking_status = "confirmed"
        elif next_status == FORM_SUBMISSION_STATUS_REJECTED:
            target_booking_status = "cancelled"
        elif next_status == FORM_SUBMISSION_STATUS_PENDING:
            target_booking_status = "pending"
        if target_booking_status:
            update_booking_status(
                db,
                booking=booking,
                next_status=target_booking_status,
                created_by_user_id=admin.id,
                room_id=booking.room_id,
                table_id=booking.table_id,
                notes=booking.notes,
                check_capacity=False,
            )

    whatsapp_result: dict[str, object] = {"sent": False, "reason": "unchanged"}
    if status_changed and next_status in {"confirmed", FORM_SUBMISSION_STATUS_REJECTED}:
        try:
            whatsapp_result = maybe_send_form_submission_decision_whatsapp_automations(
                db,
                form=form,
                submission=submission,
                member=submission.member,
                booking=booking,
                decision_status=next_status,
                review_reason=submission.review_reason,
            )
        except Exception as exc:
            logger.exception(
                "submission_review_whatsapp_failed form_id=%s submission_id=%s status=%s",
                form_id,
                submission_id,
                next_status,
            )
            whatsapp_result = {"sent": False, "reason": "exception", "error": str(exc)}
        else:
            sent_count = int(whatsapp_result.get("sent", 0) or 0)
            whatsapp_result = {
                **whatsapp_result,
                "sent_count": sent_count,
                "sent": sent_count > 0,
            }

    audit.log_operation(
        db,
        action="form_submission.reviewed",
        entity_type="form_submission",
        entity_id=submission.id,
        actor_admin_id=admin.id,
        actor_role=admin.role.value if isinstance(admin.role, AdminRole) else str(admin.role),
        metadata={
            "form_id": form.id,
            "from_status": previous_status,
            "to_status": next_status,
            "reason": submission.review_reason,
            "whatsapp_message_override": bool(normalized_whatsapp_message),
            "booking_id": booking.id if booking is not None else None,
            "whatsapp_result": whatsapp_result,
        },
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )

    if booking is not None and previous_booking_status not in BOOKING_OCCUPANCY_ACTIVE_STATUSES:
        check_booking_capacity(db, booking)
    db.commit()
    db.refresh(submission)
    if booking is not None:
        db.refresh(booking)

    return {
        "submission": serialize_submission(submission),
        "booking": serialize_booking(booking, include_events=True) if booking is not None else None,
        "whatsapp_result": whatsapp_result,
    }


@router.get("/rooms")
def list_org_admin_rooms(
    request: Request,
    include_inactive: bool = Query(default=True),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    rooms = list_room_summaries(
        db,
        association_id=admin.org_id,
        include_inactive=include_inactive,
    )
    return {"items": rooms, "total": len(rooms)}


@router.post("/rooms", status_code=201)
def create_org_admin_room(
    body: CreateRoomBody,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    room = Room(association_id=admin.org_id)
    apply_room_updates(room, name=body.name, is_active=body.is_active)
    db.add(room)
    db.commit()
    db.refresh(room)
    return {"room": serialize_room(room)}


@router.get("/rooms/{room_id}")
def get_org_admin_room(
    room_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    room = get_room_for_org_admin(db, association_id=admin.org_id, room_id=room_id)
    return {
        "room": serialize_room(room),
        "tables": [serialize_room_table(table) for table in list(room.tables or [])],
    }


@router.put("/rooms/{room_id}")
def update_org_admin_room(
    room_id: int,
    body: UpdateRoomBody,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    room = get_room_for_org_admin(db, association_id=admin.org_id, room_id=room_id)
    apply_room_updates(room, name=body.name, is_active=body.is_active)
    db.add(room)
    db.commit()
    db.refresh(room)
    return {"room": serialize_room(room)}


@router.delete("/rooms/{room_id}")
def delete_org_admin_room(
    room_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    room = get_room_for_org_admin(db, association_id=admin.org_id, room_id=room_id)
    table_ids = [table.id for table in list(room.tables or [])]
    (
        db.query(Booking)
        .filter(Booking.association_id == admin.org_id, Booking.room_id == room.id)
        .update({Booking.room_id: None}, synchronize_session=False)
    )
    if table_ids:
        (
            db.query(Booking)
            .filter(Booking.association_id == admin.org_id, Booking.table_id.in_(table_ids))
            .update({Booking.table_id: None}, synchronize_session=False)
        )
    db.delete(room)
    db.commit()
    return {"ok": True, "deleted_room_id": room_id}


@router.get("/rooms/{room_id}/tables")
def list_org_admin_room_tables(
    room_id: int,
    request: Request,
    include_inactive: bool = Query(default=True),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    get_room_for_org_admin(db, association_id=admin.org_id, room_id=room_id)
    tables = list_room_tables_for_org_admin(
        db,
        association_id=admin.org_id,
        room_id=room_id,
        include_inactive=include_inactive,
    )
    return {"items": [serialize_room_table(table) for table in tables], "total": len(tables)}


@router.post("/rooms/{room_id}/tables", status_code=201)
def create_org_admin_room_table(
    room_id: int,
    body: CreateRoomTableBody,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    get_room_for_org_admin(db, association_id=admin.org_id, room_id=room_id)
    table = RoomTable(association_id=admin.org_id, room_id=room_id)
    apply_room_table_updates(
        table,
        room_id=room_id,
        name=body.name,
        capacity=body.capacity,
        shape=body.shape,
        pos_x=body.pos_x,
        pos_y=body.pos_y,
        width=body.width,
        height=body.height,
        is_active=body.is_active,
        is_out_of_service=body.is_out_of_service,
    )
    db.add(table)
    db.commit()
    db.refresh(table)
    return {"table": serialize_room_table(table)}


@router.get("/tables/{table_id}")
def get_org_admin_room_table(
    table_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    table = get_room_table_for_org_admin(db, association_id=admin.org_id, table_id=table_id)
    return {"table": serialize_room_table(table)}


@router.put("/tables/{table_id}")
def update_org_admin_room_table(
    table_id: int,
    body: UpdateRoomTableBody,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    get_room_for_org_admin(db, association_id=admin.org_id, room_id=body.room_id)
    table = get_room_table_for_org_admin(db, association_id=admin.org_id, table_id=table_id)
    apply_room_table_updates(
        table,
        room_id=body.room_id,
        name=body.name,
        capacity=body.capacity,
        shape=body.shape,
        pos_x=body.pos_x,
        pos_y=body.pos_y,
        width=body.width,
        height=body.height,
        is_active=body.is_active,
        is_out_of_service=body.is_out_of_service,
    )
    db.add(table)
    db.commit()
    db.refresh(table)
    return {"table": serialize_room_table(table)}


@router.delete("/tables/{table_id}")
def delete_org_admin_room_table(
    table_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    table = get_room_table_for_org_admin(db, association_id=admin.org_id, table_id=table_id)
    (
        db.query(Booking)
        .filter(Booking.association_id == admin.org_id, Booking.table_id == table.id)
        .update({Booking.table_id: None}, synchronize_session=False)
    )
    db.delete(table)
    db.commit()
    return {"ok": True, "deleted_table_id": table_id}


@router.get("/rooms/{room_id}/map")
def get_org_admin_room_map(
    room_id: int,
    request: Request,
    date_value: Optional[date] = Query(default=None, alias="date"),
    time_value: Optional[str] = Query(default=None, alias="time"),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    return room_map_payload(
        db,
        association_id=admin.org_id,
        room_id=room_id,
        focus_date=date_value,
        focus_time=(time_value or "").strip() or None,
    )


@router.put("/rooms/{room_id}/map")
def save_org_admin_room_map(
    room_id: int,
    body: SaveRoomMapBody,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    tables = update_table_positions(
        db,
        association_id=admin.org_id,
        room_id=room_id,
        positions=body.positions,
    )
    db.commit()
    return {"ok": True, "items": [serialize_room_table(table) for table in tables]}


@router.get("/booking-event-series")
def list_org_admin_booking_event_series(
    request: Request,
    include_inactive: bool = Query(default=True),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    query = (
        db.query(BookingEventSeries)
        .options(joinedload(BookingEventSeries.time_slots))
        .filter(BookingEventSeries.association_id == admin.org_id)
    )
    if not include_inactive:
        query = query.filter(BookingEventSeries.is_active.is_(True))
    items = query.order_by(
        BookingEventSeries.is_default.desc(),
        BookingEventSeries.recurrence_type.asc(),
        BookingEventSeries.weekday.asc().nulls_last(),
        BookingEventSeries.event_date.asc().nulls_last(),
        BookingEventSeries.title.asc(),
    ).all()
    return {"items": [_serialize_booking_event_series(item) for item in items]}


@router.post("/booking-event-series", status_code=201)
def create_org_admin_booking_event_series(
    body: UpsertBookingEventSeriesBody,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    series = BookingEventSeries(association_id=admin.org_id)
    _apply_booking_event_series_updates(series, body)
    db.add(series)
    db.flush()
    _ensure_single_default_booking_event_series(db, series=series)
    _replace_booking_event_series_slots(db, series=series, slots=body.time_slots)
    db.commit()
    db.refresh(series)
    return {"series": _serialize_booking_event_series(series)}


@router.patch("/booking-event-series/{series_id}")
def update_org_admin_booking_event_series(
    series_id: int,
    body: UpsertBookingEventSeriesBody,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    series = (
        db.query(BookingEventSeries)
        .options(joinedload(BookingEventSeries.time_slots))
        .filter(BookingEventSeries.id == series_id, BookingEventSeries.association_id == admin.org_id)
        .first()
    )
    if series is None:
        raise HTTPException(status_code=404, detail="Serata non trovata.")
    _apply_booking_event_series_updates(series, body)
    _ensure_single_default_booking_event_series(db, series=series)
    _replace_booking_event_series_slots(db, series=series, slots=body.time_slots)
    db.commit()
    db.refresh(series)
    return {"series": _serialize_booking_event_series(series)}


@router.delete("/booking-event-series/{series_id}")
def delete_org_admin_booking_event_series(
    series_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    series = (
        db.query(BookingEventSeries)
        .filter(BookingEventSeries.id == series_id, BookingEventSeries.association_id == admin.org_id)
        .first()
    )
    if series is None:
        raise HTTPException(status_code=404, detail="Serata non trovata.")
    db.delete(series)
    db.commit()
    return {"ok": True, "deleted_series_id": series_id}


def _apply_booking_event_series_updates(series: BookingEventSeries, body: UpsertBookingEventSeriesBody) -> None:
    recurrence_type = (body.recurrence_type or "weekly").strip().lower()
    event_date = body.event_date or body.specific_date
    if recurrence_type not in {"weekly", "date"}:
        raise HTTPException(status_code=422, detail="Tipo ricorrenza serata non valido.")
    if recurrence_type == "weekly" and body.weekday is None:
        raise HTTPException(status_code=422, detail="Seleziona il giorno della settimana.")
    if recurrence_type == "date" and event_date is None:
        raise HTTPException(status_code=422, detail="Seleziona la data della serata.")
    series.title = (body.title or body.name or "").strip()
    series.description = (body.description or "").strip() or None
    series.recurrence_type = recurrence_type
    series.weekday = body.weekday if recurrence_type == "weekly" else None
    series.event_date = event_date if recurrence_type == "date" else None
    series.is_active = bool(body.is_active)
    series.is_closed = bool(body.is_closed)
    series.is_default = bool(body.is_default) and not bool(body.is_closed)
    series.updated_at = datetime.utcnow()


def _ensure_single_default_booking_event_series(db: Session, *, series: BookingEventSeries) -> None:
    if not bool(getattr(series, "is_default", False)):
        return
    db.query(BookingEventSeries).filter(
        BookingEventSeries.association_id == series.association_id,
        BookingEventSeries.id != series.id,
        BookingEventSeries.is_default.is_(True),
    ).update({BookingEventSeries.is_default: False}, synchronize_session=False)


def _replace_booking_event_series_slots(
    db: Session,
    *,
    series: BookingEventSeries,
    slots: list[str],
) -> None:
    normalized_slots: list[str] = []
    for raw_slot in slots:
        slot = _normalize_event_slot_time(raw_slot)
        if slot not in normalized_slots:
            normalized_slots.append(slot)
    if not normalized_slots and not bool(getattr(series, "is_closed", False)):
        raise HTTPException(status_code=422, detail="Inserisci almeno un orario disponibile.")
    for existing in list(series.time_slots or []):
        db.delete(existing)
    db.flush()
    for index, slot in enumerate(normalized_slots):
        db.add(
            BookingEventTimeSlot(
                series_id=series.id,
                start_time=slot,
                is_active=True,
                sort_order=index,
            )
        )


@router.get("/bookings")
def list_org_admin_bookings(
    request: Request,
    status: Optional[str] = Query(default=None),
    form_id: Optional[int] = Query(default=None),
    booking_date: Optional[date] = Query(default=None),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    items = list_bookings(
        db,
        association_id=admin.org_id,
        anchor_date=booking_date,
        status=status,
        form_id=form_id,
    )
    return {
        "items": [serialize_booking(item) for item in items],
        "total": len(items),
    }


@router.get("/bookings/agenda/day")
def org_admin_bookings_agenda_day(
    request: Request,
    date_value: Optional[date] = Query(default=None, alias="date"),
    status: Optional[str] = Query(default=None),
    form_id: Optional[int] = Query(default=None),
    limit: int | None = Query(default=None, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    queue: Literal["pending", "managed"] | None = None,
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    agenda_date = date_value or datetime.utcnow().date()
    return agenda_day_payload(
        db,
        association_id=admin.org_id,
        agenda_date=agenda_date,
        status=status,
        form_id=form_id,
        limit=limit,
        offset=offset,
        queue=queue,
    )


@router.get("/bookings/agenda/week")
def org_admin_bookings_agenda_week(
    request: Request,
    date_value: Optional[date] = Query(default=None, alias="date"),
    status: Optional[str] = Query(default=None),
    form_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    agenda_date = date_value or datetime.utcnow().date()
    return agenda_week_payload(
        db,
        association_id=admin.org_id,
        agenda_date=agenda_date,
        status=status,
        form_id=form_id,
    )


@router.get("/bookings/agenda/summary")
def org_admin_bookings_period_summary(request: Request, date_from: date, date_to: date,
                                     status: str | None = None, form_id: int | None = None,
                                     db: Session = Depends(get_db)):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    return agenda_period_summary(db, association_id=admin.org_id, date_from=date_from, date_to=date_to,
                                 status=status, form_id=form_id)


@router.get("/bookings/{booking_id}")
def get_org_admin_booking_detail(
    booking_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    booking = (
        db.query(Booking)
        .options(
            joinedload(Booking.form),
            joinedload(Booking.submission),
            joinedload(Booking.events),
            joinedload(Booking.room),
            joinedload(Booking.table),
        )
        .filter(
            Booking.id == booking_id,
            Booking.association_id == admin.org_id,
        )
        .first()
    )
    if booking is None:
        raise HTTPException(status_code=404, detail="Prenotazione non trovata.")
    return {"booking": serialize_booking(booking, include_events=True)}


@router.patch("/bookings/{booking_id}")
def patch_org_admin_booking(
    booking_id: int,
    body: UpdateBookingStatusBody,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    booking = (
        db.query(Booking)
        .options(
            joinedload(Booking.form).joinedload(AssociationForm.organization),
            joinedload(Booking.events),
            joinedload(Booking.submission).joinedload(FormSubmission.member),
            joinedload(Booking.room),
            joinedload(Booking.table),
        )
        .filter(
            Booking.id == booking_id,
            Booking.association_id == admin.org_id,
        )
        .first()
    )
    if booking is None:
        raise HTTPException(status_code=404, detail="Prenotazione non trovata.")
    linked_submission = booking.submission
    previous_request_status = (
        normalize_submission_status(linked_submission.status)
        if linked_submission is not None
        else None
    )
    detail_changes: dict[str, dict[str, object | None]] = {}

    def _track_detail_change(field: str, previous: object | None, next_value: object | None) -> None:
        if previous == next_value:
            return
        detail_changes[field] = {"from": previous, "to": next_value}

    submitted_fields = getattr(body, "model_fields_set", set())
    if "customer_name" in submitted_fields:
        next_customer_name = _normalize_optional_text(body.customer_name)
        if not next_customer_name:
            raise HTTPException(status_code=422, detail="Inserisci il nome della prenotazione.")
        _track_detail_change("customer_name", booking.customer_name, next_customer_name)
        booking.customer_name = next_customer_name
    if "customer_email" in submitted_fields:
        next_customer_email = _validate_optional_email(body.customer_email, field_name="Email cliente")
        _track_detail_change("customer_email", booking.customer_email, next_customer_email)
        booking.customer_email = next_customer_email
    if "customer_phone" in submitted_fields:
        raw_phone = _normalize_optional_text(body.customer_phone)
        next_customer_phone = normalize_phone(raw_phone) if raw_phone else None
        if raw_phone and not next_customer_phone:
            raise HTTPException(status_code=422, detail="Numero WhatsApp non valido.")
        _track_detail_change("customer_phone", booking.customer_phone, next_customer_phone)
        booking.customer_phone = next_customer_phone
    if "booking_date" in submitted_fields:
        previous_date = booking.booking_date.isoformat() if booking.booking_date else None
        next_date = body.booking_date.isoformat() if body.booking_date else None
        _track_detail_change("booking_date", previous_date, next_date)
        booking.booking_date = body.booking_date
    if "booking_time" in submitted_fields:
        next_booking_time = _normalize_optional_text(body.booking_time)
        if next_booking_time and not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", next_booking_time):
            raise HTTPException(status_code=422, detail="Orario prenotazione non valido.")
        _track_detail_change("booking_time", booking.booking_time, next_booking_time)
        booking.booking_time = next_booking_time
    if "party_size" in submitted_fields:
        _track_detail_change("party_size", booking.party_size, body.party_size)
        booking.party_size = body.party_size

    previous_booking_status = booking.status
    next_booking_status = str(body.status or "").strip().lower()
    # Status-only PATCH requests preserve assignments; explicit null still clears them.
    update_booking_status(
        db,
        booking=booking,
        next_status=body.status,
        created_by_user_id=admin.id,
        room_id=body.room_id if "room_id" in submitted_fields else booking.room_id,
        table_id=body.table_id if "table_id" in submitted_fields else booking.table_id,
        notes=body.notes,
        notify_customer=body.notify_customer,
        check_capacity=False,
    )
    if detail_changes:
        db.add(
            BookingEvent(
                booking_id=booking.id,
                event_type="details_updated",
                payload_json={"changes": detail_changes, "source": "org_admin"},
                created_by_user_id=admin.id,
            )
        )
    request_decision: dict[str, object] | None = None
    if (
        linked_submission is not None
        and booking.form is not None
        and previous_request_status == FORM_SUBMISSION_STATUS_PENDING
        and next_booking_status in {"confirmed", "cancelled"}
    ):
        next_request_status = (
            FORM_SUBMISSION_STATUS_CONFIRMED
            if next_booking_status == "confirmed"
            else FORM_SUBMISSION_STATUS_REJECTED
        )
        linked_submission.status = next_request_status
        linked_submission.reviewed_at = datetime.utcnow()
        linked_submission.reviewed_by_admin_id = admin.id
        linked_submission.review_reason = (
            None
            if next_request_status == FORM_SUBMISSION_STATUS_CONFIRMED
            else "Aggiornata da agenda prenotazioni."
        )
        whatsapp_result: dict[str, object] = {"sent": False, "reason": "unchanged"}
        try:
            whatsapp_result = maybe_send_form_submission_decision_whatsapp_automations(
                db,
                form=booking.form,
                submission=linked_submission,
                member=linked_submission.member,
                booking=booking,
                decision_status=next_request_status,
                review_reason=linked_submission.review_reason,
            )
        except Exception as exc:
            logger.exception(
                "booking_status_request_whatsapp_failed booking_id=%s submission_id=%s status=%s",
                booking.id,
                linked_submission.id,
                next_request_status,
            )
            whatsapp_result = {"sent": False, "reason": "exception", "error": str(exc)}
        else:
            sent_count = int(whatsapp_result.get("sent", 0) or 0)
            whatsapp_result = {
                **whatsapp_result,
                "sent_count": sent_count,
                "sent": sent_count > 0,
            }
        request_decision = {
            "submission_id": linked_submission.id,
            "status": next_request_status,
            "whatsapp_result": whatsapp_result,
        }
    if (
        previous_booking_status not in BOOKING_OCCUPANCY_ACTIVE_STATUSES
        or "booking_date" in detail_changes
        or "party_size" in detail_changes
    ):
        check_booking_capacity(db, booking)
    db.commit()
    db.refresh(booking)
    return {
        "booking": serialize_booking(booking, include_events=True),
        "request_decision": request_decision,
    }


@router.patch("/bookings/{booking_id}/phone")
def patch_org_admin_booking_phone(
    booking_id: int,
    body: UpdateBookingPhoneBody,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    booking = (
        db.query(Booking)
        .options(
            joinedload(Booking.form),
            joinedload(Booking.submission),
            joinedload(Booking.events),
            joinedload(Booking.room),
            joinedload(Booking.table),
        )
        .filter(Booking.id == booking_id, Booking.association_id == admin.org_id)
        .first()
    )
    if booking is None:
        raise HTTPException(status_code=404, detail="Prenotazione non trovata.")

    raw_phone = _normalize_optional_text(body.customer_phone)
    normalized_phone = normalize_phone(raw_phone) if raw_phone else None
    if raw_phone and not normalized_phone:
        raise HTTPException(status_code=422, detail="Numero WhatsApp non valido.")
    previous_phone = booking.customer_phone
    booking.customer_phone = normalized_phone
    db.add(
        BookingEvent(
            booking_id=booking.id,
            event_type="customer_phone_updated",
            payload_json={
                "from": previous_phone,
                "to": normalized_phone,
                "source": "org_admin",
            },
            created_by_user_id=admin.id,
        )
    )
    audit.log_operation(
        db,
        action="booking.customer_phone_updated",
        entity_type="booking",
        entity_id=booking.id,
        actor_admin_id=admin.id,
        actor_role=admin.role.value if isinstance(admin.role, AdminRole) else str(admin.role),
        metadata={"from": previous_phone, "to": normalized_phone},
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()
    db.refresh(booking)
    return {"booking": serialize_booking(booking, include_events=True)}


@router.post("/bookings/{booking_id}/reject-silent")
def reject_org_admin_booking_without_message(
    booking_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    booking = (
        db.query(Booking)
        .options(
            joinedload(Booking.form),
            joinedload(Booking.submission),
            joinedload(Booking.events),
            joinedload(Booking.room),
            joinedload(Booking.table),
        )
        .filter(Booking.id == booking_id, Booking.association_id == admin.org_id)
        .first()
    )
    if booking is None:
        raise HTTPException(status_code=404, detail="Prenotazione non trovata.")
    update_booking_status(
        db,
        booking=booking,
        next_status="cancelled",
        created_by_user_id=admin.id,
        room_id=booking.room_id,
        table_id=booking.table_id,
        notes=booking.notes,
        notify_customer=False,
    )
    if booking.submission is not None:
        booking.submission.status = FORM_SUBMISSION_STATUS_REJECTED
        booking.submission.reviewed_at = datetime.utcnow()
        booking.submission.reviewed_by_admin_id = admin.id
        booking.submission.review_reason = "Rifiutata senza invio messaggio."
    db.add(
        OperationLog(
            actor_admin_id=admin.id,
            actor_role="org_admin",
            action="booking.rejected_without_message",
            entity_type="booking",
            entity_id=booking.id,
            metadata_json={
                "booking_id": booking.id,
                "submission_id": booking.submission_id,
                "message_sent": False,
            },
        )
    )
    db.commit()
    db.refresh(booking)
    return {"booking": serialize_booking(booking, include_events=True), "message_sent": False}


@router.post("/bookings/{booking_id}/customer-note/read")
def mark_org_admin_booking_customer_note_read(
    booking_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    booking = (
        db.query(Booking)
        .options(joinedload(Booking.events), joinedload(Booking.room), joinedload(Booking.table))
        .filter(Booking.id == booking_id, Booking.association_id == admin.org_id)
        .first()
    )
    if booking is None:
        raise HTTPException(status_code=404, detail="Prenotazione non trovata.")
    mark_booking_customer_note_reviewed(db, booking=booking, admin_id=admin.id)
    db.commit()
    db.refresh(booking)
    return {"booking": serialize_booking(booking, include_events=True)}


@router.post("/bookings/{booking_id}/assignment")
def assign_org_admin_booking(
    booking_id: int,
    body: AssignBookingTableBody,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    booking = (
        db.query(Booking)
        .options(
            joinedload(Booking.form),
            joinedload(Booking.events),
            joinedload(Booking.submission),
            joinedload(Booking.room),
            joinedload(Booking.table),
        )
        .filter(Booking.id == booking_id, Booking.association_id == admin.org_id)
        .first()
    )
    if booking is None:
        raise HTTPException(status_code=404, detail="Prenotazione non trovata.")
    resolved_room, resolved_table = resolve_assignment_targets(
        db,
        association_id=admin.org_id,
        room_id=body.room_id,
        table_id=body.table_id,
    )
    validate_booking_assignment(
        db,
        booking=booking,
        room=resolved_room,
        table=resolved_table,
    )
    update_booking_status(
        db,
        booking=booking,
        next_status=booking.status,
        created_by_user_id=admin.id,
        room_id=resolved_room.id if resolved_room is not None else None,
        table_id=resolved_table.id if resolved_table is not None else None,
        notes=booking.notes,
    )
    db.commit()
    db.refresh(booking)
    return {"booking": serialize_booking(booking, include_events=True)}


@router.delete("/bookings/{booking_id}/assignment")
def unassign_org_admin_booking(
    booking_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    booking = (
        db.query(Booking)
        .options(
            joinedload(Booking.form),
            joinedload(Booking.events),
            joinedload(Booking.submission),
            joinedload(Booking.room),
            joinedload(Booking.table),
        )
        .filter(Booking.id == booking_id, Booking.association_id == admin.org_id)
        .first()
    )
    if booking is None:
        raise HTTPException(status_code=404, detail="Prenotazione non trovata.")
    update_booking_status(
        db,
        booking=booking,
        next_status=booking.status,
        created_by_user_id=admin.id,
        room_id=None,
        table_id=None,
        notes=booking.notes,
    )
    db.commit()
    db.refresh(booking)
    return {"booking": serialize_booking(booking, include_events=True)}

class CreateManualBookingBody(BaseModel):
    customer_name: str = Field(..., min_length=1, max_length=255)
    customer_email: Optional[str] = Field(None, max_length=255)
    customer_phone: Optional[str] = Field(None, max_length=64)
    booking_date: Optional[date] = None
    booking_time: Optional[str] = Field(None, max_length=16)
    party_size: Optional[int] = Field(None, ge=1)
    room_id: Optional[int] = None
    table_id: Optional[int] = None
    status: str = Field(default="confirmed")
    notes: Optional[str] = None

@router.post("/bookings", status_code=201)
def create_org_admin_manual_booking(
    body: CreateManualBookingBody,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    
    # Valida che la sala/tavolo appartengano a questa organizzazione se passati
    if body.room_id:
        room = (
            db.query(Room)
            .filter(Room.id == body.room_id, Room.association_id == admin.org_id)
            .first()
        )
        if not room:
            raise HTTPException(status_code=400, detail="Sala non trovata o non autorizzata")
            
        if body.table_id:
            table = (
                db.query(RoomTable)
                .filter(
                    RoomTable.id == body.table_id,
                    RoomTable.room_id == body.room_id,
                    RoomTable.association_id == admin.org_id,
                )
                .first()
            )
            if not table:
                raise HTTPException(status_code=400, detail="Tavolo non trovato o non autorizzato")
    elif body.table_id:
        raise HTTPException(
            status_code=400,
            detail="Seleziona una sala prima di assegnare un tavolo.",
        )
                
    now = datetime.utcnow()
    booking = Booking(
        association_id=admin.org_id,
        status=body.status,
        customer_name=body.customer_name,
        customer_email=body.customer_email,
        customer_phone=body.customer_phone,
        booking_date=body.booking_date,
        booking_time=body.booking_time,
        party_size=body.party_size,
        room_id=body.room_id,
        table_id=body.table_id,
        notes=body.notes,
        confirmed_at=now if body.status == "confirmed" else None,
        created_at=now,
        updated_at=now
    )
    db.add(booking)
    db.flush()
    check_booking_capacity(db, booking)
    db.commit()
    db.refresh(booking)
    return {"booking": serialize_booking(booking)}
