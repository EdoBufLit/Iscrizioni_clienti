import json
import re
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy.orm import Session

from app import audit
from app.db import get_db
from app.middleware import get_client_ip
from app.models import Organization
from app.routes.org_admin_assets import _serialize_org_membership_settings
from app.routes.org_admin_shared import (
    _get_current_org_admin,
    _normalize_tag_culture,
    _serialize_org_admin_communications_settings,
)
from app.services.apple_wallet import apple_wallet_branding_defaults
from app.services.card_design import standard_card_design_variant
from app.services.enrollment_qr import build_enrollment_qr
from app.services.google_wallet import google_wallet_branding
from app.services.member_membership import (
    membership_amount_to_float,
    normalize_temporary_duration_unit,
    organization_allows_custom_membership_types,
    quantize_membership_amount,
    serialize_membership_configuration,
)
from app.services.membership_payments import organization_requires_membership_payment
from app.services.org_branding import resolve_card_logo_url, resolve_wallet_title_override

router = APIRouter()
update_router = APIRouter()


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


@update_router.patch("/organization")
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
