from app.time_utils import utcnow_naive
import html
import logging
import os
import re
from pathlib import Path
from datetime import date, datetime
from time import monotonic
from fastapi import APIRouter, Depends, Form, HTTPException, Query, Request
from fastapi.responses import RedirectResponse, FileResponse, Response, HTMLResponse
from sqlalchemy import func, or_
from sqlalchemy.orm import Session
from app.db import get_db
from app.models import (
    AccountingShareLink,
    AnnualMembershipTerm,
    BookingEvent,
    Member,
    MembershipPayment,
    MembershipType,
    Organization,
    TemporaryMembershipPurchase,
    Form as AssociationForm,
)
from app.config import settings
from app.middleware import get_client_ip
from app.routes.member import get_current_member
from app.services.accounting import (
    build_accounting_file_response,
    resolve_accounting_share_link,
)
from app.services.apple_wallet_delivery import apple_wallet_download_qr_token, apple_wallet_pass_response
from app.services.google_wallet_delivery import google_wallet_email_response
from app.services.card_connessioni import CONNESSIONI_CARD_PATH, CONNESSIONI_CARD_SIZE
from app.services.card_design import (
    CONNESSIONI_2027,
    DEDICATED_ASSOCIATION,
    ORO_DIAGONALE_2027,
    is_2027_card_edition_active,
    organization_card_style,
    resolve_card_design_variant,
)
from app.services.card_verification import (
    SHORT_CARD_VERIFICATION_PATH,
    CardVerificationPayload,
    card_snapshot_membership_type,
    parse_card_verification_token,
    resolve_card_verification_membership,
)
from app.services.card_verification import card_snapshot_valid_until as _term_valid_until
from app.services.wallet_connessioni_artwork import APPLE_POSTER_SIZE, connessioni_wallet_png
from app.services.db_rate_limit import enforce_db_rate_limit
from app.services.forms import (
    create_booking_from_form_submission,
    create_submission,
    enqueue_submission_notifications,
    ensure_submission_allowed,
    ensure_forms_module_enabled,
    get_form_by_org_slug_and_form_slug_for_public,
    get_form_by_slug_for_public,
    normalize_form_slug,
    serialize_public_form,
    serialize_submission,
    validate_form_submission_payload,
)
from app.services.bookings import serialize_booking
from app.services.org_capacity import check_booking_capacity
from app.services.booking_event_availability import (
    form_uses_dynamic_booking_controls,
    public_booking_available_dates_payload,
    public_booking_events_payload,
)
from app.services.whatsapp_automation import (
    maybe_send_form_submission_whatsapp_automations,
    maybe_send_form_submission_whatsapp_message,
    prepare_form_submission_whatsapp_candidate,
)
from app.services.survey_email import maybe_enqueue_high_score_survey_thank_you
from app.services.booking_customer_actions import (
    BOOKING_ACTION_NOTE,
    consume_booking_action_token,
    get_booking_action_token,
    render_booking_action_auto_submit_page,
    render_booking_action_missing,
    render_booking_action_page,
    render_booking_action_result,
)
from app.services.member_activity import (
    MEMBER_INACTIVE_REASON_DELETED,
    MEMBER_INACTIVE_REASON_NOT_APPROVED,
    member_inactive_reason_label,
)
from app.services.member_membership import (
    membership_type_badge_label,
    membership_type_label,
    resolve_member_membership_type,
    serialize_membership_configuration,
)
from app.services.org_branding import (
    resolve_assonam_logo_url,
    resolve_card_logo_disk_path,
    resolve_card_logo_url,
    resolve_club_display_name,
)
from app.services.membership_payments import (
    payment_status_is_paid,
    serialize_public_membership_payment,
)
from app.services.card_pdf import generate_card_pdf_bytes
from app.services.card_identity import DIGITAL_CARD_NAMESPACE, PAPER_CARD_NAMESPACE, card_namespace, format_card_number_label
from app.services.card_image import generate_card_image_bytes
from app.services.google_wallet_artwork import render_google_wallet_artwork
from app.services.qr_code import build_qr_data_uri, generate_qr_png_bytes
from app.services.municipalities import search_municipalities

router = APIRouter()
logger = logging.getLogger(__name__)


def _display_card_number(number, payload):
    namespace = (payload or {}).get("card_namespace", DIGITAL_CARD_NAMESPACE)
    return format_card_number_label(number, namespace) if namespace == PAPER_CARD_NAMESPACE else number
_PLATFORM_STATS_CACHE_TTL_SECONDS = 60.0
_platform_stats_cache: dict[str, object] = {"expires_at": 0.0, "payload": None}
_ANNUAL_EDITION_YEAR = 2027
_ANNUAL_EDITION_ARTWORK_FILENAMES = frozenset({
    "artwork.webp",
    "login.webp",
    "login-mobile.webp",
    "banner.webp",
    "pattern.webp",
})
_ANNUAL_EDITION_CACHE_HEADERS = {"Cache-Control": "no-store"}
_TITLE_TAG_RE = re.compile(r"<title>.*?</title>", flags=re.IGNORECASE | re.DOTALL)
_CHARSET_META_RE = re.compile(
    r"<meta[^>]+charset=[\"']?[^\"'>\s]+[\"']?[^>]*>",
    flags=re.IGNORECASE,
)


def _normalize_meta_text(value: str | None) -> str:
    return " ".join((value or "").split()).strip()


def _resolve_frontend_base_url(request: Request) -> str:
    configured_base = (settings.FRONTEND_URL or "").strip().rstrip("/")
    if configured_base:
        return configured_base
    return str(request.base_url).rstrip("/")


def _resolve_assonam_social_image_url(
    *, frontend_base_url: str | None = None, backend_base_url: str | None = None
) -> str:
    if (frontend_base_url or "").strip():
        return f"{frontend_base_url.rstrip('/')}/logo.jpg"
    if (backend_base_url or "").strip():
        return f"{backend_base_url.rstrip('/')}/logo.jpg"
    return "/logo.jpg"


def _load_spa_index_html() -> str:
    candidate_paths = [
        Path(os.getenv("SPA_DIR", "frontend/dist")) / "index.html",
        Path("frontend/index.html"),
    ]
    for candidate in candidate_paths:
        if candidate.is_file():
            return candidate.read_text(encoding="utf-8")
    raise HTTPException(status_code=503, detail="Frontend HTML shell not available.")


def _upsert_title_tag(document: str, title: str) -> str:
    title_tag = f"<title>{html.escape(title)}</title>"
    if _TITLE_TAG_RE.search(document):
        return _TITLE_TAG_RE.sub(title_tag, document, count=1)
    return document.replace("</head>", f"    {title_tag}\n  </head>", 1)


def _upsert_meta_tag(document: str, attr: str, key: str, content: str) -> str:
    pattern = re.compile(
        rf"<meta[^>]+{attr}=[\"']{re.escape(key)}[\"'][^>]*>",
        flags=re.IGNORECASE,
    )
    meta_tag = (
        f'<meta {attr}="{html.escape(key, quote=True)}" '
        f'content="{html.escape(content, quote=True)}" />'
    )
    if pattern.search(document):
        return pattern.sub(meta_tag, document, count=1)
    return document.replace("</head>", f"    {meta_tag}\n  </head>", 1)


def _upsert_canonical_link(document: str, href: str) -> str:
    pattern = re.compile(
        r"<link[^>]+rel=[\"']canonical[\"'][^>]*>",
        flags=re.IGNORECASE,
    )
    link_tag = f'<link rel="canonical" href="{html.escape(href, quote=True)}" />'
    if pattern.search(document):
        return pattern.sub(link_tag, document, count=1)
    return document.replace("</head>", f"    {link_tag}\n  </head>", 1)


def _upsert_charset_tag(document: str) -> str:
    charset_tag = '<meta charset="UTF-8" />'
    if _CHARSET_META_RE.search(document):
        return _CHARSET_META_RE.sub(charset_tag, document, count=1)
    return document.replace("<head>", f"<head>\n    {charset_tag}", 1)


def _render_signup_spa_html(
    *,
    request: Request,
    org: Organization,
) -> str:
    frontend_base = _resolve_frontend_base_url(request)
    backend_base = _get_backend_base_url(request)
    org_name = _normalize_meta_text(resolve_club_display_name(org)) or (
        _normalize_meta_text(getattr(org, "name", None)) or "associazione"
    )
    title = f"Iscriviti ora a {org_name}"
    description = f"Tesseramento online {org_name}"
    page_url = str(request.url)
    image_url = resolve_card_logo_url(org, base_url=frontend_base) or _resolve_assonam_social_image_url(
        frontend_base_url=frontend_base,
        backend_base_url=backend_base,
    )

    document = _load_spa_index_html()
    document = _upsert_charset_tag(document)
    document = _upsert_title_tag(document, title)
    document = _upsert_meta_tag(document, "name", "description", description)
    document = _upsert_meta_tag(document, "property", "og:title", title)
    document = _upsert_meta_tag(document, "property", "og:description", description)
    document = _upsert_meta_tag(document, "property", "og:image", image_url)
    document = _upsert_meta_tag(document, "property", "og:url", page_url)
    document = _upsert_meta_tag(document, "property", "og:type", "website")
    document = _upsert_meta_tag(document, "name", "twitter:card", "summary_large_image")
    document = _upsert_meta_tag(document, "name", "twitter:title", title)
    document = _upsert_meta_tag(document, "name", "twitter:description", description)
    document = _upsert_meta_tag(document, "name", "twitter:image", image_url)
    document = _upsert_canonical_link(document, page_url)
    return document


# ── Public SPA entry points ──────────────────────────────────────


@router.get("/associazioni")
def list_associazioni():
    return HTMLResponse(_load_spa_index_html(), headers={"Cache-Control": "no-cache"})


@router.get("/associazioni/{slug}")
def associazioni_detail(request: Request, slug: str, db: Session = Depends(get_db)):
    org = db.query(Organization).filter(
        Organization.slug == slug,
        Organization.is_active.is_(True),
        Organization.deleted_at.is_(None),
    ).first()
    if not org:
        return RedirectResponse(url="/associazioni")

    return HTMLResponse(_load_spa_index_html(), headers={"Cache-Control": "no-cache"})


@router.get("/associazioni/{slug}/iscrizione", response_class=HTMLResponse)
def associazioni_signup_page(
    request: Request,
    slug: str,
    db: Session = Depends(get_db),
):
    org = (
        db.query(Organization)
        .filter(
            Organization.slug == slug,
            Organization.deleted_at.is_(None),
            Organization.is_active.is_(True),
        )
        .first()
    )
    if not org:
        return RedirectResponse(url="/associazioni")

    return HTMLResponse(
        content=_render_signup_spa_html(request=request, org=org),
        media_type="text/html; charset=utf-8",
    )


# ── Public JSON API ───────────────────────────────────────────────


def _org_to_dict_summary(org: Organization) -> dict:
    display_name = resolve_club_display_name(org) or org.name
    return {
        "id": org.id,
        "name": display_name,
        "slug": org.slug,
        "city": org.city,
        "province": org.province,
        "description_short": (org.description or "")[:100] + "..."
        if org.description and len(org.description) > 100
        else org.description,
        "logo_url": f"/api/organizations/{org.slug}/logo" if org.logo_path else None,
    }


def _org_to_dict_detail(org: Organization) -> dict:
    display_name = resolve_club_display_name(org) or org.name
    return {
        "id": org.id,
        "name": display_name,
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
        "logo_url": f"/api/organizations/{org.slug}/logo" if org.logo_path else None,
        "is_active": org.is_active,
        "statute_version": org.statute_version,
        "statute_url": f"/api/organizations/{org.slug}/statute"
        if org.statute_pdf_path
        else None,
        "has_statute": bool(org.statute_pdf_path),
        "require_membership_document": bool(
            getattr(org, "require_membership_document", False)
        ),
        "adults_only_banner_enabled": bool(
            getattr(org, "adults_only_banner_enabled", False)
        ),
        "cash_only_signup_payment": bool(
            getattr(org, "cash_only_signup_payment", False)
        ),
        "membership_payment": serialize_public_membership_payment(org),
        "membership_config": serialize_membership_configuration(org),
    }


def _get_backend_base_url(request: Request) -> str:
    configured_base = (settings.BASE_URL or "").strip().rstrip("/")
    if configured_base:
        return configured_base
    return str(request.base_url).rstrip("/")


def _enforce_public_card_rate_limit(
    db: Session,
    request: Request,
    *,
    bucket: str,
) -> None:
    client_ip = get_client_ip(request)
    enforce_db_rate_limit(
        db,
        bucket=f"cards:{bucket}",
        client_ip=client_ip,
        window_seconds=settings.CARD_PUBLIC_RATE_LIMIT_WINDOW_SECONDS,
        max_requests=settings.CARD_PUBLIC_RATE_LIMIT_MAX_REQUESTS,
    )


def _enforce_public_form_submit_rate_limit(
    db: Session,
    request: Request,
    *,
    form: AssociationForm,
) -> None:
    client_ip = get_client_ip(request)
    enforce_db_rate_limit(
        db,
        bucket=f"forms:submit:{form.id}",
        client_ip=client_ip,
        window_seconds=settings.PUBLIC_FORM_RATE_LIMIT_WINDOW_SECONDS,
        max_requests=settings.PUBLIC_FORM_RATE_LIMIT_MAX_REQUESTS,
    )


def _build_qr_data_uri(value: str) -> str | None:
    try:
        return build_qr_data_uri(value)
    except Exception:
        logger.exception("Unable to generate QR data URI.")
        return None


def _ensure_form_is_visible(form, member: Member | None) -> None:
    if not bool(form.is_active):
        raise HTTPException(status_code=404, detail="Form non disponibile.")
    ensure_forms_module_enabled(form.organization)
    if (form.visibility or "").strip().lower() == "members_only":
        if member is None:
            raise HTTPException(
                status_code=403,
                detail="Questo form e riservato ai soci autenticati.",
            )
        if int(member.org_id or 0) != int(form.association_id or 0):
            raise HTTPException(status_code=403, detail="Form non accessibile.")


@router.get("/api/organizations")
def api_list_organizations(q: str = None, db: Session = Depends(get_db)):
    # Only active organizations
    display_name_order = func.lower(
        func.coalesce(Organization.club_display_name, Organization.name)
    )
    query = (
        db.query(Organization)
        .filter(Organization.is_active == True)
        .order_by(display_name_order, Organization.id)
    )

    if q:
        search = f"%{q}%"
        query = query.filter(
            or_(
                Organization.name.ilike(search),
                Organization.club_display_name.ilike(search),
            )
        )

    orgs = query.all()
    return [_org_to_dict_summary(o) for o in orgs]


@router.get("/api/stats/platform")
def api_platform_stats(db: Session = Depends(get_db)):
    now = monotonic()
    cached_payload = _platform_stats_cache.get("payload")
    cached_expires_at = float(_platform_stats_cache.get("expires_at") or 0.0)
    if isinstance(cached_payload, dict) and now < cached_expires_at:
        return cached_payload

    organizations = int(
        db.query(func.count(Organization.id))
        .filter(
            Organization.deleted_at.is_(None),
            Organization.is_active.is_(True),
        )
        .scalar()
        or 0
    )
    members = int(
        db.query(func.count(Member.id)).filter(Member.deleted_at.is_(None)).scalar() or 0
    )
    cities = int(
        db.query(func.count(func.distinct(func.lower(func.trim(Organization.city)))))
        .filter(
            Organization.deleted_at.is_(None),
            Organization.is_active.is_(True),
            Organization.city.is_not(None),
            func.trim(Organization.city) != "",
        )
        .scalar()
        or 0
    )

    payload = {
        "organizations": organizations,
        "members": members,
        "cities": cities,
    }
    _platform_stats_cache["payload"] = payload
    _platform_stats_cache["expires_at"] = now + _PLATFORM_STATS_CACHE_TTL_SECONDS
    return payload


@router.get("/api/capabilities")
def api_capabilities():
    raw_worker = os.getenv("AFFILIATION_VIDEO_WORKER_ENABLED", "")
    return {
        "affiliazioneEnabled": bool(settings.AFFILIAZIONE_ENABLED),
        "stripeEnabled": bool(settings.STRIPE_ENABLED),
        "stripeConnectDemoEnabled": bool(settings.ENABLE_STRIPE_CONNECT_DEMO),
        "affiliationVideoEnabled": bool(settings.AFFILIATION_VIDEO_ENABLED),
        "videoWorkerEnabled": raw_worker.strip().lower() in {"1", "true", "yes", "on"},
    }


def _published_annual_edition_artwork_dir() -> Path | None:
    if not is_2027_card_edition_active():
        return None
    artwork_dir = Path(settings.APP_DATA_DIR) / "annual-artwork" / str(_ANNUAL_EDITION_YEAR)
    if all((artwork_dir / filename).is_file() for filename in _ANNUAL_EDITION_ARTWORK_FILENAMES):
        return artwork_dir
    return None


@router.get("/api/public/annual-edition")
def api_public_annual_edition(response: Response):
    response.headers.update(_ANNUAL_EDITION_CACHE_HEADERS)
    return {
        "year": _ANNUAL_EDITION_YEAR,
        "active": _published_annual_edition_artwork_dir() is not None,
    }


@router.api_route("/api/public/annual-edition/artwork/{filename}", methods=["GET", "HEAD"])
def api_public_annual_edition_artwork(filename: str):
    if is_2027_card_edition_active():
        if filename == CONNESSIONI_CARD_PATH.name and CONNESSIONI_CARD_PATH.is_file():
            return FileResponse(CONNESSIONI_CARD_PATH, media_type="image/webp", headers=_ANNUAL_EDITION_CACHE_HEADERS)
        if filename == "connessioni-wallet-poster.png":
            return Response(connessioni_wallet_png(APPLE_POSTER_SIZE, layout="poster"),
                            media_type="image/png", headers=_ANNUAL_EDITION_CACHE_HEADERS)
    if filename in _ANNUAL_EDITION_ARTWORK_FILENAMES:
        artwork_dir = _published_annual_edition_artwork_dir()
        if artwork_dir is not None:
            return FileResponse(
                artwork_dir / filename,
                media_type="image/webp",
                headers=_ANNUAL_EDITION_CACHE_HEADERS,
            )
    raise HTTPException(
        status_code=404,
        detail="Annual edition artwork not found",
        headers=_ANNUAL_EDITION_CACHE_HEADERS,
    )


@router.get("/api/municipalities")
def api_search_municipalities(q: str = "", limit: int = 10):
    return search_municipalities(q, limit=limit)


@router.get("/api/organizations/{slug}")
def api_organization_detail(slug: str, db: Session = Depends(get_db)):
    org = (
        db.query(Organization)
        .filter(
            Organization.slug == slug,
            Organization.deleted_at.is_(None),
            Organization.is_active.is_(True),
        )
        .first()
    )
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    return _org_to_dict_detail(org)


@router.get("/api/public/orgs/{org_slug}")
def api_public_org_info(org_slug: str, request: Request, db: Session = Depends(get_db)):
    org = (
        db.query(Organization)
        .filter(
            Organization.slug == org_slug,
            Organization.deleted_at.is_(None),
            Organization.is_active.is_(True),
        )
        .first()
    )
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    backend_base = _get_backend_base_url(request)
    club_display_name = resolve_club_display_name(org) or org.name
    card_logo_url = resolve_card_logo_url(org, base_url=backend_base)

    return {
        "slug": org.slug,
        "name": club_display_name,
        "club_display_name": club_display_name,
        "card_logo_url": card_logo_url,
        "wallet_enabled": False,
    }


def _load_public_form(
    db: Session,
    *,
    slug: str,
    org_slug: str | None = None,
):
    if org_slug:
        return get_form_by_org_slug_and_form_slug_for_public(
            db,
            org_slug=org_slug,
            slug=slug,
        )
    return get_form_by_slug_for_public(db, slug=slug)


@router.get("/b/{token}", response_class=HTMLResponse)
@router.get("/api/public/bookings/response/{token}", response_class=HTMLResponse)
@router.get("/prenotazioni/risposta/{token}", response_class=HTMLResponse)
def get_public_booking_response_page(token: str, db: Session = Depends(get_db)):
    try:
        action_token = get_booking_action_token(db, raw_token=token)
    except HTTPException as exc:
        return HTMLResponse(render_booking_action_missing(), status_code=exc.status_code)
    if action_token.action == BOOKING_ACTION_NOTE:
        return HTMLResponse(render_booking_action_page(token=action_token))
    return HTMLResponse(render_booking_action_auto_submit_page(token=action_token))


@router.get("/b/{token}/json")
@router.get("/api/public/bookings/response/{token}/json")
def get_public_booking_response_json(token: str, db: Session = Depends(get_db)):
    try:
        action_token = get_booking_action_token(db, raw_token=token)
    except HTTPException as exc:
        raise HTTPException(status_code=exc.status_code, detail="Link prenotazione non valido.")
    booking = action_token.booking
    return {
        "ok": True,
        "action": action_token.action,
        "expired": action_token.expires_at <= utcnow_naive(),
        "used": action_token.used_at is not None,
        "booking": {
            "customer_name": booking.customer_name,
            "booking_date": booking.booking_date.isoformat() if booking.booking_date else None,
            "booking_time": str(booking.booking_time)[:5] if booking.booking_time else None,
            "party_size": booking.party_size,
            "event_summary": serialize_booking(booking).get("event_summary"),
        },
    }


@router.post("/b/{token}", response_class=HTMLResponse)
@router.post("/api/public/bookings/response/{token}", response_class=HTMLResponse)
@router.post("/prenotazioni/risposta/{token}", response_class=HTMLResponse)
def post_public_booking_response_page(
    token: str,
    note: str | None = Form(default=None),
    db: Session = Depends(get_db),
):
    try:
        result = consume_booking_action_token(db, raw_token=token, note=note)
    except HTTPException as exc:
        if exc.status_code == 404:
            return HTMLResponse(render_booking_action_missing(), status_code=exc.status_code)
        try:
            action_token = get_booking_action_token(db, raw_token=token)
        except HTTPException:
            return HTMLResponse(render_booking_action_missing(), status_code=404)
        return HTMLResponse(
            render_booking_action_page(token=action_token, error=str(exc.detail)),
            status_code=exc.status_code,
        )
    db.commit()
    action = result.get("action")
    if not result.get("ok"):
        reason = result.get("reason")
        if reason == "expired":
            title = "Link non disponibile"
            message = "Questo link e' scaduto."
        elif reason == "used":
            title = "Risposta gia' registrata"
            message = "Questa risposta e' gia' stata registrata."
        else:
            title = "Link non disponibile"
            message = "Questo link non e' disponibile."
        return HTMLResponse(render_booking_action_result(title=title, message=message))
    message = {
        "confirm": "Perfetto, prenotazione confermata. La segreteria e' stata avvisata.",
        "cancel": "Prenotazione annullata. La segreteria e' stata avvisata.",
        "note": "Nota inviata. La segreteria la vedra' sulla prenotazione.",
    }.get(str(action), "Risposta registrata.")
    return HTMLResponse(render_booking_action_result(title="Risposta registrata", message=message))


@router.post("/b/{token}/json")
@router.post("/api/public/bookings/response/{token}/json")
def post_public_booking_response_json(
    token: str,
    note: str | None = Form(default=None),
    db: Session = Depends(get_db),
):
    try:
        result = consume_booking_action_token(db, raw_token=token, note=note)
    except HTTPException as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail)
    db.commit()
    action = result.get("action")
    if not result.get("ok"):
        reason = result.get("reason")
        if reason == "expired":
            title = "Link non disponibile"
            message = "Questo link e' scaduto."
        elif reason == "used":
            title = "Risposta gia' registrata"
            message = "Questa risposta e' gia' stata registrata."
        else:
            title = "Link non disponibile"
            message = "Questo link non e' disponibile."
        return {
            "ok": False,
            "action": action,
            "reason": reason,
            "title": title,
            "message": message,
        }
    messages = {
        "confirm": ("Prenotazione confermata", "Hai confermato la tua prenotazione con successo. La segreteria e' stata avvisata."),
        "cancel": ("Prenotazione annullata", "Hai annullato la tua prenotazione. La segreteria e' stata avvisata."),
        "note": ("Nota inviata", "La tua nota e' stata inviata. La segreteria la vedra' sulla prenotazione."),
    }
    title, message = messages.get(str(action), ("Risposta registrata", "La tua risposta e' stata registrata."))
    return {"ok": True, "action": action, "title": title, "message": message}


@router.get("/api/forms/{org_slug}/{slug}")
def get_public_form_scoped(
    org_slug: str,
    slug: str,
    request: Request,
    db: Session = Depends(get_db),
):
    member = get_current_member(request, db)
    form = _load_public_form(db, org_slug=org_slug, slug=slug)
    _ensure_form_is_visible(form, member)
    return {"form": serialize_public_form(form)}


@router.get("/api/forms/{org_slug}/{slug}/booking-events")
def get_public_form_booking_events_scoped(
    org_slug: str,
    slug: str,
    request: Request,
    date_value: date = Query(alias="date"),
    time_value: str | None = Query(default=None, alias="time"),
    db: Session = Depends(get_db),
):
    member = get_current_member(request, db)
    form = _load_public_form(db, org_slug=org_slug, slug=slug)
    _ensure_form_is_visible(form, member)
    return _public_booking_events_payload(db, form=form, date_value=date_value, time_value=time_value)


@router.get("/api/forms/{org_slug}/{slug}/booking-available-dates")
def get_public_form_booking_available_dates_scoped(
    org_slug: str,
    slug: str,
    request: Request,
    start_date: date | None = Query(default=None, alias="start"),
    days: int = Query(default=60, ge=1, le=180),
    db: Session = Depends(get_db),
):
    member = get_current_member(request, db)
    form = _load_public_form(db, org_slug=org_slug, slug=slug)
    _ensure_form_is_visible(form, member)
    return public_booking_available_dates_payload(
        db,
        form=form,
        start_date=start_date or date.today(),
        days=days,
    )


@router.get("/api/forms/{slug}")
def get_public_form(slug: str, request: Request, db: Session = Depends(get_db)):
    member = get_current_member(request, db)
    form = _load_public_form(db, slug=slug)
    _ensure_form_is_visible(form, member)
    return {"form": serialize_public_form(form)}


@router.get("/api/forms/{slug}/booking-events")
def get_public_form_booking_events(
    slug: str,
    request: Request,
    date_value: date = Query(alias="date"),
    time_value: str | None = Query(default=None, alias="time"),
    db: Session = Depends(get_db),
):
    member = get_current_member(request, db)
    form = _load_public_form(db, slug=slug)
    _ensure_form_is_visible(form, member)
    return _public_booking_events_payload(db, form=form, date_value=date_value, time_value=time_value)


@router.get("/api/forms/{slug}/booking-available-dates")
def get_public_form_booking_available_dates(
    slug: str,
    request: Request,
    start_date: date | None = Query(default=None, alias="start"),
    days: int = Query(default=60, ge=1, le=180),
    db: Session = Depends(get_db),
):
    member = get_current_member(request, db)
    form = _load_public_form(db, slug=slug)
    _ensure_form_is_visible(form, member)
    return public_booking_available_dates_payload(
        db,
        form=form,
        start_date=start_date or date.today(),
        days=days,
    )


def _public_booking_events_payload(
    db: Session,
    *,
    form: AssociationForm,
    date_value: date,
    time_value: str | None = None,
) -> dict[str, object]:
    return public_booking_events_payload(
        db,
        form=form,
        date_value=date_value,
        time_value=time_value,
    )


def _submit_public_form(
    *,
    slug: str,
    org_slug: str | None,
    request: Request,
    payload: dict,
    db: Session,
):
    member = get_current_member(request, db)
    form_slug = normalize_form_slug(slug)
    form = _load_public_form(db, org_slug=org_slug, slug=form_slug)
    _ensure_form_is_visible(form, member)
    _enforce_public_form_submit_rate_limit(db, request, form=form)
    validated_submission = validate_form_submission_payload(form=form, raw_payload=payload)
    if form_uses_dynamic_booking_controls(form):
        for dynamic_key in ("__booking_date", "__booking_event_series_id", "__booking_event_time"):
            if dynamic_key in payload:
                validated_submission.payload[dynamic_key] = payload.get(dynamic_key)
    ensure_submission_allowed(
        db,
        form=form,
        member=member,
        validated_submission=validated_submission,
    )
    submission = create_submission(
        db,
        form=form,
        member=member,
        validated_submission=validated_submission,
    )
    booking = create_booking_from_form_submission(
        db,
        form=form,
        submission=submission,
        validated_submission=validated_submission,
    )
    _future_whatsapp_candidate = prepare_form_submission_whatsapp_candidate(
        form=form,
        submission=submission,
        member=member,
        booking=booking,
    )
    whatsapp_dispatch_results: list[dict[str, object]] = []
    try:
        legacy_whatsapp_result = maybe_send_form_submission_whatsapp_message(
            db,
            form=form,
            submission=submission,
            member=member,
            booking=booking,
        )
    except Exception as exc:
        logger.exception(
            "submit_public_form_whatsapp_auto_reply_failed form_id=%s submission_id=%s",
            getattr(form, "id", None),
            submission.id,
        )
        legacy_whatsapp_result = {"sent": False, "reason": "exception", "error": str(exc)}
    whatsapp_dispatch_results.append({"kind": "form_auto_reply", "result": legacy_whatsapp_result})
    try:
        automation_whatsapp_result = maybe_send_form_submission_whatsapp_automations(
            db,
            form=form,
            submission=submission,
            member=member,
            booking=booking,
        )
    except Exception as exc:
        logger.exception(
            "submit_public_form_whatsapp_automation_failed form_id=%s submission_id=%s",
            getattr(form, "id", None),
            submission.id,
        )
        automation_whatsapp_result = {"sent": 0, "processed": 0, "reason": "exception", "error": str(exc), "results": []}
    whatsapp_dispatch_results.append({"kind": "form_automations", "result": automation_whatsapp_result})
    if booking is not None:
        db.add(
            BookingEvent(
                booking_id=booking.id,
                event_type="form_whatsapp_dispatch_result",
                payload_json={
                    "candidate": _future_whatsapp_candidate,
                    "results": whatsapp_dispatch_results,
                },
            )
        )
        db.flush()
    enqueue_submission_notifications(
        db,
        form=form,
        submission=submission,
        validated_submission=validated_submission,
        booking=booking,
    )
    maybe_enqueue_high_score_survey_thank_you(
        db,
        form=form,
        submission=submission,
        submitter_email=validated_submission.submitter_email,
        payload=validated_submission.payload,
    )
    if booking is not None:
        check_booking_capacity(db, booking)
    db.commit()
    db.refresh(submission)
    if booking is not None:
        db.refresh(booking)
    return {
        "ok": True,
        "message": (
            form.booking_success_message_override
            if booking is not None and getattr(form, "booking_success_message_override", None)
            else form.success_message
        )
        or "Richiesta inviata correttamente.",
        "submission": serialize_submission(submission),
        "booking": serialize_booking(booking) if booking is not None else None,
    }


@router.post("/api/forms/{org_slug}/{slug}/submit")
def submit_public_form_scoped(
    org_slug: str,
    slug: str,
    request: Request,
    payload: dict,
    db: Session = Depends(get_db),
):
    return _submit_public_form(
        slug=slug,
        org_slug=org_slug,
        request=request,
        payload=payload,
        db=db,
    )


@router.post("/api/forms/{slug}/submit")
def submit_public_form(
    slug: str,
    request: Request,
    payload: dict,
    db: Session = Depends(get_db),
):
    return _submit_public_form(
        slug=slug,
        org_slug=None,
        request=request,
        payload=payload,
        db=db,
    )


@router.get("/api/public/accounting-share/{token}")
def public_accounting_share_download(
    token: str,
    request: Request,
    download: bool = False,
    db: Session = Depends(get_db),
):
    del request
    share_link = resolve_accounting_share_link(db, token=token)
    document = share_link.document
    if document is None:
        raise HTTPException(status_code=404, detail="Documento non trovato.")
    return build_accounting_file_response(
        document,
        content_disposition_type="attachment" if download else "inline",
    )


@router.get("/api/organizations/{slug}/logo")
def get_organization_logo(slug: str, db: Session = Depends(get_db)):
    org = (
        db.query(Organization)
        .filter(
            Organization.slug == slug,
            Organization.deleted_at.is_(None),
            Organization.is_active.is_(True),
        )
        .first()
    )
    if not org or not org.logo_path:
        raise HTTPException(status_code=404, detail="Logo not found")

    # logo_path is relative to UPLOAD_DIR
    full_path = os.path.join(settings.UPLOAD_DIR, org.logo_path)
    if not os.path.exists(full_path):
        raise HTTPException(status_code=404, detail="File missing on disk")

    return FileResponse(full_path)


@router.api_route("/api/wallet/artwork/{org_id}/{rendition}/{version}.png", methods=["GET", "HEAD"])
def get_google_wallet_artwork(
    org_id: int, rendition: str, version: str, request: Request, db: Session = Depends(get_db)
):
    if org_id <= 0 or not re.fullmatch(r"[a-f0-9]{24}", version):
        raise HTTPException(status_code=404, detail="Wallet artwork not found")
    organization = (
        db.query(Organization)
        .filter(
            Organization.id == org_id,
            Organization.is_active.is_(True),
            Organization.deleted_at.is_(None),
        )
        .first()
    )
    artwork = render_google_wallet_artwork(organization, rendition, version)
    if artwork is None:
        raise HTTPException(status_code=404, detail="Wallet artwork not found")
    etag = f'"{version}"'
    headers = {
        "ETag": etag,
        "Cache-Control": "public, max-age=86400",
        "X-Content-Type-Options": "nosniff",
    }
    if request.headers.get("if-none-match") == etag:
        return Response(status_code=304, headers=headers)
    if request.method == "HEAD":
        headers["Content-Length"] = str(len(artwork))
        return Response(media_type="image/png", headers=headers)
    return Response(content=artwork, media_type="image/png", headers=headers)


@router.get("/api/organizations/{slug}/statute")
def get_organization_statute(slug: str, db: Session = Depends(get_db)):
    org = (
        db.query(Organization)
        .filter(
            Organization.slug == slug,
            Organization.deleted_at.is_(None),
            Organization.is_active.is_(True),
        )
        .first()
    )
    if not org or not org.statute_pdf_path:
        raise HTTPException(status_code=404, detail="Statute not found")

    # statute_pdf_path is relative to UPLOAD_DIR
    full_path = os.path.join(settings.UPLOAD_DIR, org.statute_pdf_path)
    if not os.path.exists(full_path):
        raise HTTPException(status_code=404, detail="File missing on disk")

    return FileResponse(
        full_path, media_type="application/pdf", filename=f"statuto_{org.slug}.pdf"
    )


# ── SEO: Sitemap ─────────────────────────────────────────────────

_STATIC_PAGES = [
    ("/", "1.0", "weekly"),
    ("/affiliazione", "0.8", "monthly"),
    ("/associazioni", "0.9", "weekly"),
    ("/contatti", "0.7", "monthly"),
    ("/privacy", "0.3", "yearly"),
]


@router.get("/sitemap.xml")
def sitemap_xml(db: Session = Depends(get_db)):
    base = settings.BASE_URL.rstrip("/")
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for path, priority, freq in _STATIC_PAGES:
        if path == "/affiliazione" and not settings.AFFILIAZIONE_ENABLED:
            continue
        lines.append(
            f"  <url><loc>{base}{path}</loc>"
            f"<priority>{priority}</priority>"
            f"<changefreq>{freq}</changefreq></url>"
        )
    orgs = (
        db.query(Organization.slug)
        .filter(Organization.is_active == True)
        .order_by(Organization.name)
        .all()
    )
    for (slug,) in orgs:
        lines.append(
            f"  <url><loc>{base}/associazioni/{slug}</loc>"
            f"<priority>0.7</priority>"
            f"<changefreq>weekly</changefreq></url>"
        )
    lines.append("</urlset>")
    return Response(content="\n".join(lines), media_type="application/xml")


def _prefers_json_response(request: Request) -> bool:
    requested_format = (request.query_params.get("format") or "").strip().lower()
    if requested_format == "json":
        return True
    if requested_format == "html":
        return False

    accept = (request.headers.get("accept") or "").lower()
    if "text/html" in accept:
        return False
    if "application/json" in accept:
        return True

    user_agent = (request.headers.get("user-agent") or "").lower()
    if "mozilla" in user_agent and accept in {"", "*/*"}:
        return False
    return True


def _member_initials(first_name: str | None, last_name: str | None) -> str:
    first = (first_name or "").strip()
    last = (last_name or "").strip()
    initials = f"{first[:1]}{last[:1]}".upper()
    return initials or "N/D"


def _render_card_status_html(
    *,
    token: str,
    is_valid: bool,
    reason: str,
    organization_name: str | None,
    member_first_name: str | None,
    member_last_name: str | None,
    card_number: int | None,
    card_year: int | None,
    membership_type_text: str | None,
    valid_until_text: str | None,
    checked_at: datetime,
    payment_label: str,
    payment_tone: str,
) -> str:
    status_title = "TESSERA ATTIVA" if is_valid else "TESSERA NON ATTIVA"
    status_color = "#0b9f55" if is_valid else "#c81e1e"
    reason_label = member_inactive_reason_label(reason)
    checked_at_label = checked_at.strftime("%d/%m/%Y %H:%M UTC")
    safe_org = html.escape((organization_name or "N/D").strip() or "N/D")
    safe_member = html.escape(_member_initials(member_first_name, member_last_name))
    safe_card_number = (
        html.escape(str(card_number)) if card_number is not None else "N/D"
    )
    safe_card_year = html.escape(str(card_year)) if card_year is not None else "N/D"
    safe_membership_type = html.escape((membership_type_text or "Annuale").strip() or "Annuale")
    safe_valid_until = html.escape((valid_until_text or "").strip())
    safe_reason = html.escape(reason_label)
    safe_payment_label = html.escape(payment_label)
    json_link = f"/api/cards/verify/{token}?format=json"

    reason_block = ""
    if not is_valid:
        reason_block = f"""
          <p style="margin:16px 0 0 0;font-size:16px;color:#8b1a1a;font-weight:700;">
            Motivo: {safe_reason}
          </p>
        """

    return f"""<!doctype html>
<html lang="it">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width,initial-scale=1" />
    <title>Verifica Tessera</title>
  </head>
  <body style="margin:0;padding:0;background:#F5F7F7;font-family:Arial,sans-serif;color:#152224;">
    <main style="max-width:560px;margin:0 auto;padding:24px 16px 42px;">
      <section style="background:#ffffff;border:1px solid #D9E0E2;border-radius:18px;padding:22px 20px;box-shadow:0 10px 28px rgba(16,37,63,0.08);">
        <h1 style="margin:0;font-size:31px;line-height:1.1;color:{status_color};">{status_title}</h1>
        <p style="margin:18px 0 0 0;font-size:15px;"><strong>Associazione:</strong> {safe_org}</p>
        <p style="margin:8px 0 0 0;font-size:15px;"><strong>Socio:</strong> {safe_member}</p>
        <p style="margin:8px 0 0 0;font-size:15px;"><strong>Tessera:</strong> {safe_card_number} / {safe_card_year}</p>
        <p style="margin:8px 0 0 0;font-size:15px;"><strong>Tipo tessera:</strong> {safe_membership_type}</p>
        {f'<p style="margin:8px 0 0 0;font-size:15px;"><strong>Scadenza reale:</strong> {safe_valid_until}</p>' if safe_valid_until else ''}
        <p style="margin:14px 0 0 0;">
          <span style="display:inline-flex;align-items:center;border-radius:999px;padding:8px 14px;font-size:13px;font-weight:700;background:{payment_tone};color:#152224;">
            Stato pagamento: {safe_payment_label}
          </span>
        </p>
        <p style="margin:8px 0 0 0;font-size:13px;color:#52636B;"><strong>Ultimo aggiornamento:</strong> {checked_at_label}</p>
        {reason_block}
      </section>
      <p style="margin:14px 4px 0;font-size:13px;">
        <a href="{json_link}" style="color:#2446C7;text-decoration:underline;">Mostra dati tecnici (JSON)</a>
      </p>
    </main>
  </body>
</html>"""


def _member_display_name(first_name: str | None, last_name: str | None) -> str:
    full_name = f"{(first_name or '').strip()} {(last_name or '').strip()}".strip()
    return full_name or "Socio"


def _render_card_download_html(
    *,
    token: str,
    is_valid: bool,
    inactive_reason: str,
    checked_at: datetime,
    organization_slug: str | None,
    organization_name: str | None,
    club_display_name: str | None,
    member_first_name: str | None,
    member_last_name: str | None,
    card_number: int | None,
    card_year: int | None,
    membership_type_text: str | None,
    valid_until_text: str | None,
    verification_url: str,
    download_url: str,
    assonam_logo_url: str,
    organization_logo_url: str | None,
    requested_pdf_format: bool,
    design_variant: str | None = None,
) -> str:
    normalized_org_slug = (organization_slug or "").strip().lower()
    is_oasi2_card = normalized_org_slug in {"oasi-2", "golden-age-club"}
    safe_club = html.escape(
        (club_display_name or organization_name or "Associazione").strip()
    )
    association_label = club_display_name or organization_name
    safe_association = html.escape((association_label or "N/D").strip() or "N/D")
    safe_member = html.escape(_member_display_name(member_first_name, member_last_name))
    safe_card_number = (
        html.escape(str(card_number)) if card_number is not None else "N/D"
    )
    safe_card_year = html.escape(str(card_year)) if card_year is not None else "N/D"
    safe_membership_type = html.escape((membership_type_text or "Annuale").strip() or "Annuale")
    safe_valid_until = html.escape((valid_until_text or "").strip())
    safe_checked_at = html.escape(checked_at.strftime("%d/%m/%Y %H:%M UTC"))
    safe_verify_url = html.escape(verification_url)
    safe_download_url = html.escape(download_url)
    safe_download_pdf_url = html.escape(f"/api/cards/{token}/download.pdf")
    safe_assonam_logo = html.escape(assonam_logo_url)
    safe_org_logo = html.escape(organization_logo_url) if organization_logo_url else ""
    safe_reason = html.escape(member_inactive_reason_label(inactive_reason))

    qr_data_uri = _build_qr_data_uri(verification_url)
    qr_block = (
        (
            f'<img src="{html.escape(qr_data_uri)}" alt="QR verifica tessera" '
            'style="width:184px;height:184px;border-radius:14px;background:#ffffff;'
            'padding:8px;border:1px solid #dbe3e1;" />'
        )
        if qr_data_uri
        else (
            '<div style="width:184px;height:184px;border-radius:14px;background:#f3f6f5;'
            "border:1px solid #dbe3e1;display:inline-flex;align-items:center;justify-content:center;"
            'font-size:13px;color:#52636B;font-weight:600;">QR non disponibile</div>'
        )
    )

    status_title = "TESSERA ATTIVA" if is_valid else "TESSERA NON ATTIVA"
    status_tone = "#0b9f55" if is_valid else "#c81e1e"
    non_active_block = ""
    if not is_valid:
        non_active_block = f"""
          <div style="margin-top:16px;border-radius:12px;padding:12px 14px;background:#fff1f1;border:1px solid #f2c8c8;color:#8b1a1a;font-weight:700;">
            Stato: {status_title}<br />Motivo: {safe_reason}
          </div>
        """

    top_border_style = (
        "1px solid rgba(198,160,79,0.55)" if is_oasi2_card else "3px solid #c6a04f"
    )
    label_tone = "#c9a8b0" if is_oasi2_card else "#8aaba8"
    association_tone = "#fdf6e3" if is_oasi2_card else "#d0e2df"

    card_section_style = (
        "background:linear-gradient(135deg,#0b2e2c 0%,#143f3c 45%,#0f3a37 100%);"
        "border-radius:20px;overflow:hidden;border:1px solid #0f4b46;"
        "box-shadow:0 14px 28px rgba(12,42,39,0.25);"
    )
    if is_oasi2_card:
        card_section_style = (
            "background:#3a0015;"
            "border-radius:20px;overflow:hidden;border:1px solid rgba(198,160,79,0.34);"
            "box-shadow:0 14px 28px rgba(40,0,10,0.30);"
        )

    org_logo_top_block = ""
    if safe_org_logo:
        logo_style = (
            "display:block;margin:0 auto;width:180px;max-width:100%;height:auto;"
            if is_oasi2_card
            else "height:44px;max-width:220px;object-fit:contain;"
        )
        org_logo_top_block = f"""
        <div style="padding:14px 22px 0 22px;text-align:center;">
          <img src="{safe_org_logo}" alt="Logo associazione" style="{logo_style}" />
        </div>
        """

    pdf_hint = ""
    if requested_pdf_format:
        pdf_hint = """
        <p style="margin:10px 0 0;font-size:13px;color:#5b706d;">
          PDF server-side non configurato: usa "Scarica tessera (PDF)" o Stampa e seleziona "Salva come PDF".
        </p>
        """

    card_front = f"""
      <section style="{card_section_style}">
        {org_logo_top_block}
        <div style="padding:20px 22px;border-top:{top_border_style};border-bottom:1px solid rgba(198,160,79,0.25);display:flex;align-items:flex-start;justify-content:space-between;gap:14px;">
          <div>
            <p style="margin:0;font-size:11px;letter-spacing:2px;text-transform:uppercase;color:#c6a04f;">Tessera socio</p>
            <p style="margin:4px 0 0;font-size:32px;font-weight:700;color:#d4b45c;">{safe_card_year}</p>
            {f'<p style="margin:8px 0 0;font-size:12px;font-weight:800;letter-spacing:0.18em;text-transform:uppercase;color:#f6e7b6;">TEMPORANEA</p>' if safe_membership_type.lower() == 'temporanea' else ''}
            <p style="margin:8px 0 0;font-size:13px;color:{status_tone};font-weight:700;">{status_title}</p>
          </div>
          <div style="display:flex;align-items:center;gap:10px;margin-left:auto;">
            <img src="{safe_assonam_logo}" alt="Logo ASSONAM" style="height:46px;max-width:170px;object-fit:contain;" />
          </div>
        </div>
        <div style="padding:20px 22px;">
          <p style="margin:0;font-size:12px;letter-spacing:1.6px;text-transform:uppercase;color:{label_tone};">Nome e cognome</p>
          <p style="margin:7px 0 0;font-size:30px;line-height:1.12;color:#ffffff;font-weight:700;">{safe_member}</p>
          <p style="margin:16px 0 0;font-size:12px;letter-spacing:1.6px;text-transform:uppercase;color:{label_tone};">Associazione</p>
          <p style="margin:6px 0 0;font-size:16px;color:{association_tone};">{safe_association}</p>
        </div>
        <div style="padding:14px 22px 22px;border-top:1px solid rgba(198,160,79,0.25);display:flex;justify-content:space-between;align-items:flex-end;gap:14px;">
          <div>
            <p style="margin:0;font-size:12px;letter-spacing:1.6px;text-transform:uppercase;color:{label_tone};">N. tessera</p>
            <p style="margin:7px 0 0;font-size:24px;font-family:Courier New,monospace;font-weight:700;letter-spacing:2px;color:#d4b45c;">{safe_card_number}</p>
          </div>
          <span style="display:inline-block;width:56px;height:38px;border-radius:8px;background:linear-gradient(145deg,#d4b45c 0%,#a8883a 50%,#d4b45c 100%);"></span>
        </div>
      </section>
    """
    if design_variant in {CONNESSIONI_2027, ORO_DIAGONALE_2027, DEDICATED_ASSOCIATION}:
        image_url = html.escape(f"/api/cards/{token}/image.png")
        if design_variant == CONNESSIONI_2027:
            artwork_width, artwork_height = CONNESSIONI_CARD_SIZE
        else:
            artwork_width, artwork_height = (1712, 1080) if design_variant == ORO_DIAGONALE_2027 else (856, 540)
        artwork_description = (
            f"Tessera ASSONAM {safe_card_year} n. {safe_card_number} di {safe_member}, {safe_association}"
            if design_variant != DEDICATED_ASSOCIATION
            else f"Tessera {safe_association} {safe_card_year} n. {safe_card_number} di {safe_member}"
        )
        card_front = f"""
        <section>
          <img src="{image_url}" width="{artwork_width}" height="{artwork_height}"
               alt="{artwork_description}"
               style="display:block;width:100%;height:auto;" />
          <p style="margin:10px 0 0;font-size:13px;font-weight:700;color:{status_tone};">{status_title}</p>
        </section>"""

    return f"""<!doctype html>
<html lang="it">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width,initial-scale=1" />
    <title>Download Tessera</title>
  </head>
  <body style="margin:0;padding:0;background:#F5F7F7;font-family:Arial,sans-serif;color:#152224;">
    <main style="max-width:760px;margin:0 auto;padding:24px 16px 40px;">
      <header style="text-align:center;margin-bottom:16px;">
        <h1 style="margin:0;font-size:28px;color:#152224;">{safe_club}</h1>
        <p style="margin:8px 0 0;font-size:14px;color:#52636B;">Conferma tessera aggiornata al {safe_checked_at}</p>
      </header>

      {card_front}
      {non_active_block}

      <section style="margin-top:18px;background:#ffffff;border:1px solid #D9E0E2;border-radius:18px;padding:16px 18px;">
        <p style="margin:0;font-size:12px;letter-spacing:0.16em;text-transform:uppercase;color:#52636B;font-weight:700;">Dettagli tessera</p>
        <p style="margin:10px 0 0;font-size:15px;color:#152224;"><strong>Tipo tessera:</strong> {safe_membership_type}</p>
        {f'<p style="margin:8px 0 0;font-size:15px;color:#152224;"><strong>Scadenza reale:</strong> {safe_valid_until}</p>' if safe_valid_until else ''}
      </section>

      <section style="margin-top:18px;background:#ffffff;border:1px solid #D9E0E2;border-radius:18px;padding:16px 16px 20px;text-align:center;">
        {qr_block}
        <p style="margin:10px 0 0;font-size:13px;color:#52636B;">Scansiona il QR per verificare lo stato della tessera.</p>
        <div style="margin-top:14px;display:flex;flex-wrap:wrap;justify-content:center;gap:10px;">
          <a href="{safe_download_pdf_url}" style="display:inline-block;cursor:pointer;border:0;border-radius:10px;padding:12px 18px;background:#1E3A8A;color:#ffffff;font-size:14px;font-weight:700;text-decoration:none;">
            Scarica tessera (PDF)
          </a>
          <a href="{safe_verify_url}" style="display:inline-block;border-radius:10px;padding:12px 18px;background:#EEF1F9;border:1px solid #D9E0E2;color:#152224;text-decoration:none;font-size:14px;font-weight:700;">
            Verifica tessera
          </a>
        </div>
        {pdf_hint}
      </section>

      <p style="margin:14px 4px 0;font-size:12px;color:#52636B;">
        Link diretto download: <a href="{safe_download_url}" style="color:#2446C7;text-decoration:underline;">{safe_download_url}</a>
      </p>
    </main>
  </body>
</html>"""


@router.get("/api/cards/verify/{token}")
@router.get(SHORT_CARD_VERIFICATION_PATH + "{token}", include_in_schema=False)
def verify_member_card(request: Request, token: str, db: Session = Depends(get_db)):
    _enforce_public_card_rate_limit(db, request, bucket="verify")
    prefers_json = _prefers_json_response(request)
    checked_at = utcnow_naive()
    payload = parse_card_verification_token(token)
    if not payload:
        if prefers_json:
            raise HTTPException(status_code=404, detail="Tessera non valida")
        return HTMLResponse(
            content=_render_card_status_html(
                token=token,
                is_valid=False,
                reason=MEMBER_INACTIVE_REASON_NOT_APPROVED,
                organization_name=None,
                member_first_name=None,
                member_last_name=None,
                card_number=None,
                card_year=None,
                membership_type_text=None,
                valid_until_text=None,
                checked_at=checked_at,
                payment_label="Pagamento non registrato",
                payment_tone="#fee2e2",
            ),
            status_code=200,
        )

    member, annual_term, inactive_reason = resolve_card_verification_membership(
        db,
        payload=payload,
        checked_at=checked_at,
    )
    organization = (
        member.organization
        if member and member.organization
        else db.query(Organization).filter(Organization.id == payload["org_id"]).first()
    )

    is_valid = inactive_reason == ""
    card_status = "attiva" if is_valid else "non_attiva"
    card_number = annual_term.card_no if annual_term else payload["card_number"]
    card_year = annual_term.card_year if annual_term else payload["card_year"]

    organization_display_name = resolve_club_display_name(organization) or (
        organization.name if organization else None
    )
    membership_type = card_snapshot_membership_type(annual_term, member)
    valid_until = _term_valid_until(annual_term, member)
    term_payment = (
        db.query(MembershipPayment)
        .filter(
            (MembershipPayment.temporary_purchase_id == annual_term.id)
            if membership_type == MembershipType.TEMPORARY.value
            else (MembershipPayment.annual_term_id == annual_term.id)
        )
        .order_by(MembershipPayment.id.desc())
        .first()
        if annual_term
        else None
    )
    is_paid = (
        payment_status_is_paid(term_payment.status)
        if term_payment is not None
        else bool(member and payment_status_is_paid(member.payment_status))
    )
    paper_no_charge = (
        payload.get("card_namespace") == PAPER_CARD_NAMESPACE and term_payment is None
        and (annual_term.fee_amount if annual_term else getattr(member, "membership_fee_snapshot", None)) == 0
    )
    if paper_no_charge:
        # A zero-cost digitalization does not attest payment of the original
        # paper membership, nor create a new outstanding amount.
        is_paid = False
        payment_label, payment_tone = "Nessun nuovo addebito", "#e2e8f0"
    else:
        payment_label = "Pagata" if is_paid else "Pagamento non registrato"
        payment_tone = "#dcfce7" if is_paid else "#fee2e2"

    response_payload = {
        "valid": is_valid,
        "card": {
            "number": card_number,
            "number_label": format_card_number_label(card_number, payload.get("card_namespace", DIGITAL_CARD_NAMESPACE)),
            "card_namespace": payload.get("card_namespace", DIGITAL_CARD_NAMESPACE),
            "status": card_status,
            "year": card_year,
            "membership_type": membership_type,
            "valid_until": valid_until.isoformat() if valid_until else None,
        },
        "member": {
            "first_name": member.first_name if member else None,
            "last_name": member.last_name if member else None,
        },
        "organization": {
            "name": organization_display_name,
            "slug": organization.slug if organization else None,
        },
        "payment": {
            "status": "not_required" if paper_no_charge else (term_payment.status if term_payment else (member.payment_status if member else None)),
            "is_paid": is_paid,
            "label": payment_label,
        },
        "checked_at": checked_at.isoformat() + "Z",
    }
    if not is_valid:
        response_payload["reason"] = inactive_reason

    if prefers_json:
        return response_payload

    return HTMLResponse(
        content=_render_card_status_html(
            token=token,
            is_valid=is_valid,
            reason=inactive_reason,
            organization_name=organization_display_name,
            member_first_name=member.first_name if member else None,
            member_last_name=member.last_name if member else None,
            card_number=_display_card_number(card_number, payload),
            card_year=card_year,
            membership_type_text=membership_type_label(membership_type),
            valid_until_text=(
                valid_until.strftime("%d/%m/%Y %H:%M") if valid_until else None
            ),
            checked_at=checked_at,
            payment_label=payment_label,
            payment_tone=payment_tone,
        ),
        status_code=200,
    )


def _card_png_head_response(headers: dict[str, str] | None = None) -> Response:
    response = Response(media_type="image/png", headers=headers)
    # The body is omitted for HEAD. The generated PNG does not have a known size yet.
    del response.headers["content-length"]
    return response


@router.get("/api/cards/{token}/qr.png")
@router.head("/api/cards/{token}/qr.png", include_in_schema=False)
def member_card_verification_qr_png(
    token: str,
    request: Request,
    db: Session = Depends(get_db),
) -> Response:
    """Return a locally generated QR for the existing public verification URL."""
    _enforce_public_card_rate_limit(db, request, bucket="qr_png")
    if not parse_card_verification_token(token):
        raise HTTPException(status_code=404, detail="Tessera non valida")
    headers = {"Content-Disposition": 'inline; filename="verifica-tessera.png"'}
    if request.method == "HEAD":
        return _card_png_head_response(headers)

    verification_url = f"{_get_backend_base_url(request)}/api/cards/verify/{token}"
    try:
        qr_png = generate_qr_png_bytes(verification_url)
    except Exception as exc:
        logger.exception("Card verification QR generation failed.")
        raise HTTPException(status_code=500, detail="Errore generazione QR") from exc

    return Response(
        content=qr_png,
        media_type="image/png",
        headers=headers,
    )


@router.get("/api/cards/{token}/download")
def download_member_card(token: str, request: Request, db: Session = Depends(get_db)):
    _enforce_public_card_rate_limit(db, request, bucket="download_html")
    checked_at = utcnow_naive()
    requested_format = (request.query_params.get("format") or "").strip().lower()
    wants_pdf = requested_format == "pdf"

    payload = parse_card_verification_token(token)
    member = None
    organization = None
    inactive_reason = MEMBER_INACTIVE_REASON_NOT_APPROVED
    card_number = None
    card_year = None
    annual_term = None

    if payload:
        member, annual_term, inactive_reason = resolve_card_verification_membership(
            db,
            payload=payload,
            checked_at=checked_at,
        )
        organization = (
            member.organization
            if member and member.organization
            else db.query(Organization)
            .filter(Organization.id == payload["org_id"])
            .first()
        )
        card_number = payload["card_number"]
        card_year = payload["card_year"]

    if not payload:
        inactive_reason = MEMBER_INACTIVE_REASON_NOT_APPROVED
    elif member is None:
        inactive_reason = MEMBER_INACTIVE_REASON_DELETED

    is_valid = bool(payload) and inactive_reason == ""
    backend_base = _get_backend_base_url(request)
    frontend_base = (settings.FRONTEND_URL or "").strip().rstrip("/") or backend_base
    verification_url = f"{backend_base}/api/cards/verify/{token}"
    download_url = f"{backend_base}/api/cards/{token}/download"

    assonam_logo_url = resolve_assonam_logo_url(
        frontend_base_url=frontend_base,
        backend_base_url=backend_base,
    )
    card_logo_url = resolve_card_logo_url(organization, base_url=backend_base)
    club_display_name = resolve_club_display_name(organization)
    membership_type = card_snapshot_membership_type(annual_term, member)
    valid_until = _term_valid_until(annual_term, member)

    html_content = _render_card_download_html(
        token=token,
        is_valid=is_valid,
        inactive_reason=inactive_reason,
        checked_at=checked_at,
        organization_slug=organization.slug if organization else None,
        organization_name=organization.name if organization else None,
        club_display_name=club_display_name,
        member_first_name=member.first_name if member else None,
        member_last_name=member.last_name if member else None,
        card_number=_display_card_number(card_number, payload),
        card_year=card_year,
        membership_type_text=membership_type_label(membership_type),
        valid_until_text=(
            valid_until.strftime("%d/%m/%Y %H:%M") if valid_until else None
        ),
        verification_url=verification_url,
        download_url=download_url,
        assonam_logo_url=assonam_logo_url,
        organization_logo_url=card_logo_url,
        requested_pdf_format=wants_pdf,
        design_variant=_verified_card_design_variant(payload, member, annual_term, organization),
    )
    return HTMLResponse(content=html_content, status_code=200)


@router.get("/api/cards/{token}/wallet/apple")
@router.head("/api/cards/{token}/wallet/apple", include_in_schema=False)
def card_wallet_apple(token: str, request: Request, db: Session = Depends(get_db)):
    _enforce_public_card_rate_limit(db, request, bucket="apple_wallet")
    return apple_wallet_pass_response(
        db,
        qr_token=apple_wallet_download_qr_token(token),
        backend_base_url=_get_backend_base_url(request),
        head=request.method == "HEAD",
    )


@router.get("/api/cards/{token}/wallet/google")
@router.head("/api/cards/{token}/wallet/google", include_in_schema=False)
def card_wallet_google(token: str, request: Request, db: Session = Depends(get_db)):
    _enforce_public_card_rate_limit(db, request, bucket="google_wallet")
    return google_wallet_email_response(db, token=token, head=request.method == "HEAD")


# ── Disk-path helpers (used by PDF and PNG endpoints) ─────────────────────────


def _resolve_logo_disk_path(org: Organization | None) -> str | None:
    """Return the absolute disk path for the org logo, or None if unavailable."""
    return resolve_card_logo_disk_path(org)


def _verified_card_design_variant(
    payload: CardVerificationPayload | None,
    member: Member | None,
    snapshot: AnnualMembershipTerm | TemporaryMembershipPurchase | None,
    organization: Organization | None,
) -> str | None:
    if snapshot is not None:
        return resolve_card_design_variant(snapshot, organization)
    if (
        member is not None
        and payload is not None
        and member.card_no == payload["card_number"]
        and member.card_year == payload["card_year"]
        and card_namespace(member) == payload.get("card_namespace", DIGITAL_CARD_NAMESPACE)
    ):
        return resolve_card_design_variant(member, organization)
    return None


def _resolve_assonam_disk_path() -> str | None:
    """Return the absolute disk path for the ASSONAM logo PNG."""
    static_dir = (settings.FRONTEND_STATIC_DIR or "").strip()
    if static_dir:
        p = os.path.join(static_dir, "logo-transparent.png")
        return p if os.path.exists(p) else None
    rel = os.path.normpath(
        os.path.join(
            os.path.dirname(__file__),
            "..",
            "..",
            "frontend",
            "public",
            "logo-transparent.png",
        )
    )
    return rel if os.path.exists(rel) else None


# ── PDF direct download ────────────────────────────────────────────────────────


@router.get("/api/cards/{token}/download.pdf")
def download_card_pdf(token: str, request: Request, db: Session = Depends(get_db)):
    """Return a 2-page PDF (front + back) as a direct download — no print dialog."""
    _enforce_public_card_rate_limit(db, request, bucket="download_pdf")
    checked_at = utcnow_naive()
    payload = parse_card_verification_token(token)
    if not payload:
        raise HTTPException(status_code=404, detail="Tessera non valida")

    member, annual_term, inactive_reason = resolve_card_verification_membership(
        db,
        payload=payload,
        checked_at=checked_at,
    )
    organization = (
        member.organization
        if member and member.organization
        else db.query(Organization).filter(Organization.id == payload["org_id"]).first()
    )

    is_valid = inactive_reason == ""
    card_status = "attiva" if is_valid else "non_attiva"
    card_number = annual_term.card_no if annual_term else payload["card_number"]
    card_year = annual_term.card_year if annual_term else payload["card_year"]

    backend_base = _get_backend_base_url(request)
    verification_url = f"{backend_base}/api/cards/verify/{token}"
    club_display_name = resolve_club_display_name(organization) or (
        organization.name if organization else ""
    )
    org_logo_path = _resolve_logo_disk_path(organization)
    assonam_logo_path = _resolve_assonam_disk_path()
    membership_type = card_snapshot_membership_type(annual_term, member)
    valid_until = _term_valid_until(annual_term, member)

    try:
        pdf_bytes = generate_card_pdf_bytes(
            member_full_name=_member_display_name(
                member.first_name if member else None,
                member.last_name if member else None,
            ),
            organization_name=organization.name if organization else "N/D",
            club_display_name=club_display_name
            or (organization.name if organization else "N/D"),
            organization_slug=organization.slug if organization else None,
            card_number=_display_card_number(card_number, payload) or 0,
            card_year=card_year or 0,
            card_status=card_status,
            verification_url=verification_url,
            org_logo_path=org_logo_path,
            assonam_logo_path=assonam_logo_path,
            membership_type_label=membership_type_label(membership_type),
            valid_until_text=(
                valid_until.strftime("%d/%m/%Y %H:%M") if valid_until else None
            ),
            card_style=organization_card_style(organization),
            design_variant=_verified_card_design_variant(payload, member, annual_term, organization),
        )
    except Exception as exc:
        logger.exception("Card PDF generation failed.")
        raise HTTPException(status_code=500, detail="Errore generazione PDF") from exc

    slug = (organization.slug if organization else "card").replace("/", "_")
    filename = f"tessera_{slug}_{card_year}_{card_number}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# ── Card image PNG ─────────────────────────────────────────────────────────────


@router.get("/api/cards/{token}/image.png")
@router.head("/api/cards/{token}/image.png", include_in_schema=False)
def card_image_png(token: str, request: Request, db: Session = Depends(get_db)):
    """Return the card front using a lighter PNG for email previews."""
    _enforce_public_card_rate_limit(db, request, bucket="image_png")
    checked_at = utcnow_naive()
    payload = parse_card_verification_token(token)
    if not payload:
        raise HTTPException(status_code=404, detail="Tessera non valida")
    email_preview = request.query_params.get("email") == "1"
    headers = {"Referrer-Policy": "no-referrer"} if email_preview else None
    if request.method == "HEAD":
        return _card_png_head_response(headers)

    member, annual_term, inactive_reason = resolve_card_verification_membership(
        db,
        payload=payload,
        checked_at=checked_at,
    )
    organization = (
        member.organization
        if member and member.organization
        else db.query(Organization).filter(Organization.id == payload["org_id"]).first()
    )

    is_valid = inactive_reason == ""
    card_status = "attiva" if is_valid else "non_attiva"
    card_number = annual_term.card_no if annual_term else payload["card_number"]
    card_year = annual_term.card_year if annual_term else payload["card_year"]
    club_display_name = resolve_club_display_name(organization) or (
        organization.name if organization else ""
    )
    org_logo_path = _resolve_logo_disk_path(organization)
    assonam_logo_path = _resolve_assonam_disk_path()
    membership_type = card_snapshot_membership_type(annual_term, member)
    valid_until = _term_valid_until(annual_term, member)
    expiry_format = "%d/%m/%Y %H:%M" if membership_type == "temporary" else "%d/%m/%Y"

    try:
        png_bytes = generate_card_image_bytes(
            member_full_name=_member_display_name(
                member.first_name if member else None,
                member.last_name if member else None,
            ),
            organization_name=organization.name if organization else "N/D",
            club_display_name=club_display_name
            or (organization.name if organization else "N/D"),
            organization_slug=organization.slug if organization else None,
            card_number=_display_card_number(card_number, payload) or 0,
            card_year=card_year or 0,
            card_status=card_status,
            membership_type_label=membership_type_label(membership_type),
            valid_until_text=valid_until.strftime(expiry_format) if valid_until else None,
            org_logo_path=org_logo_path,
            assonam_logo_path=assonam_logo_path,
            card_style=organization_card_style(organization),
            design_variant=_verified_card_design_variant(payload, member, annual_term, organization),
            email_preview=email_preview,
        )
    except Exception as exc:
        logger.exception("Card image generation failed.")
        raise HTTPException(
            status_code=500, detail="Errore generazione immagine"
        ) from exc

    return Response(content=png_bytes, media_type="image/png", headers=headers)
