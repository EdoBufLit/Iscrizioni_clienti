from app.time_utils import utcnow_naive
from app.routes.org_admin_shared import _get_current_org_admin, logger
import os
from fastapi import APIRouter, Depends, HTTPException, Request, Form
from sqlalchemy.orm import Session
from datetime import datetime
from fastapi import UploadFile, File
from starlette.concurrency import run_in_threadpool
from app.db import get_db
from app.models import Organization
from app.services.card_design import (
    card_artwork_style,
    organization_card_style,
    standard_card_design_variant,
)
from app.services.google_wallet import google_wallet_branding
from app.services.member_membership import (
    membership_amount_to_float,
    organization_allows_custom_membership_types,
    resolve_temporary_duration,
)
from app.services.membership_payments import organization_requires_membership_payment
from app.services.org_branding import resolve_card_logo_url
from app.services.statute_upload import (
    enforce_statute_request_size_from_headers,
    save_statute_pdf,
)
from app.services.wallet_asset_upload import (
    enforce_wallet_asset_request_size_from_headers,
    save_wallet_hero_image_file,
    save_wallet_logo_file,
)
from app.config import settings
from app.log_redaction import redact_for_log
from app.middleware import get_client_ip
from app import audit

router = APIRouter()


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
    org.statute_updated_at = utcnow_naive()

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
