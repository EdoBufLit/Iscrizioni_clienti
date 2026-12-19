from __future__ import annotations

from app.time_utils import utcnow_naive
import base64
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import json
import logging
import os
import re
from types import SimpleNamespace
from typing import Any
from urllib.parse import quote, urlparse

import requests

from app.config import settings
from app.models import Member, Organization
from app.models_wallet import GoogleWalletPass, _temporary_purchase
from sqlalchemy import inspect
from app.services.card_design import (
    CONNESSIONI_2027,
    DEDICATED_ASSOCIATION,
    ORO_DIAGONALE_2027,
    card_artwork_style,
    organization_card_style,
    resolve_card_design_variant,
)
from app.services.card_verification import build_wallet_verification_url
from app.services.card_identity import DIGITAL_CARD_NAMESPACE, card_namespace, card_number_label
from app.services.card_image import _card_style
from app.services.google_wallet_artwork import (
    ORO_WALLET_BACKGROUND,
    google_wallet_image_urls,
)
from app.services.wallet_connessioni_artwork import CONNESSIONI_WALLET_BACKGROUND
from app.services.member_activity import is_member_active
from app.services.member_membership import (
    membership_type_label,
    resolve_member_membership_type,
    resolve_member_valid_until,
)
from app.services.org_branding import (
    resolve_assonam_logo_url,
    resolve_card_logo_url,
    resolve_club_display_name,
    resolve_wallet_bg_color,
    resolve_wallet_hero_image_url,
    resolve_wallet_logo_url,
    resolve_wallet_title_override,
)

logger = logging.getLogger(__name__)

_WALLET_SCOPE = "https://www.googleapis.com/auth/wallet_object.issuer"
_WALLET_BASE_URL = "https://walletobjects.googleapis.com/walletobjects/v1"
_GOOGLE_SAVE_URL_PREFIX = "https://pay.google.com/gp/v/save/"
_DEFAULT_CLASS_SUFFIX = "assonam_membership_v1"


class GoogleWalletConfigError(RuntimeError):
    pass


class GoogleWalletApiError(RuntimeError):
    def __init__(self, *, status_code: int, message: str, response_body: str | None = None, retry_after: int | None = None):
        super().__init__(message)
        self.status_code = status_code
        self.response_body = response_body or ""
        self.retry_after = retry_after


@dataclass(frozen=True)
class GoogleWalletSaveLinkResult:
    url: str
    class_id: str
    object_id: str


def _env(name: str, default: str = "") -> str:
    value = os.getenv(name)
    if value is not None:
        return value
    return str(getattr(settings, name, default) or default)


def _require_google_wallet_issuer_id() -> str:
    issuer_id = _env("GOOGLE_WALLET_ISSUER_ID").strip()
    if issuer_id:
        return issuer_id
    raise GoogleWalletConfigError("Missing GOOGLE_WALLET_ISSUER_ID")


def load_google_wallet_service_account_info() -> dict[str, Any]:
    credentials_path = _env("GOOGLE_APPLICATION_CREDENTIALS").strip()
    if credentials_path:
        if not os.path.exists(credentials_path):
            raise GoogleWalletConfigError(
                f"Google Wallet credentials file not found: {credentials_path}"
            )
        try:
            with open(credentials_path, "r", encoding="utf-8") as handle:
                info = json.load(handle)
        except Exception as exc:
            raise GoogleWalletConfigError(
                f"Invalid Google Wallet credentials JSON file: {credentials_path}"
            ) from exc
        _validate_service_account_info(info)
        return info

    sa_b64 = _env("GOOGLE_WALLET_SA_B64").strip()
    if sa_b64:
        try:
            decoded = base64.b64decode(sa_b64, validate=False)
            info = json.loads(decoded.decode("utf-8"))
        except Exception as exc:
            raise GoogleWalletConfigError(
                "Invalid GOOGLE_WALLET_SA_B64 (base64 decode or JSON parse failed)"
            ) from exc
        _validate_service_account_info(info)
        return info

    raise GoogleWalletConfigError(
        "Google Wallet credentials not configured. Set GOOGLE_APPLICATION_CREDENTIALS "
        "or GOOGLE_WALLET_SA_B64."
    )


def _validate_service_account_info(info: dict[str, Any]) -> None:
    if not isinstance(info, dict):
        raise GoogleWalletConfigError("Google Wallet service account JSON must be an object")
    required_keys = {"client_email", "private_key", "token_uri"}
    missing = [key for key in required_keys if not str(info.get(key) or "").strip()]
    if missing:
        raise GoogleWalletConfigError(
            f"Google Wallet service account JSON missing required keys: {', '.join(missing)}"
        )


def _load_google_auth_service_account_module():
    try:
        from google.oauth2 import service_account  # type: ignore
    except ImportError as exc:
        raise GoogleWalletConfigError(
            "Missing dependency 'google-auth'. Install requirements before using Google Wallet."
        ) from exc
    return service_account


def _load_google_auth_request():
    try:
        from google.auth.transport.requests import Request as GoogleAuthRequest  # type: ignore
    except ImportError as exc:
        raise GoogleWalletConfigError(
            "Missing dependency 'google-auth' transport support. Install requirements."
        ) from exc
    return GoogleAuthRequest


def _load_pyjwt_module():
    try:
        import jwt  # type: ignore
    except ImportError as exc:
        raise GoogleWalletConfigError(
            "Missing dependency 'PyJWT'. Install requirements before using Google Wallet."
        ) from exc
    return jwt


def build_google_wallet_credentials_from_info(service_account_info: dict[str, Any]):
    service_account = _load_google_auth_service_account_module()
    return service_account.Credentials.from_service_account_info(
        service_account_info,
        scopes=[_WALLET_SCOPE],
    )


def _get_google_wallet_access_token(service_account_info: dict[str, Any]) -> str:
    credentials = build_google_wallet_credentials_from_info(service_account_info)
    request_cls = _load_google_auth_request()
    auth_request = request_cls()
    def bounded_auth_request(*args, **kwargs):
        kwargs["timeout"] = 15
        return auth_request(*args, **kwargs)
    credentials.refresh(bounded_auth_request)
    token = str(credentials.token or "").strip()
    if token:
        return token
    raise GoogleWalletConfigError("Unable to obtain Google Wallet access token")


def _wallet_request(
    *,
    method: str,
    path: str,
    access_token: str,
    payload: dict[str, Any] | None = None,
) -> requests.Response:
    timeout = int(getattr(settings, "GOOGLE_WALLET_HTTP_TIMEOUT_SECONDS", 15) or 15)
    url = f"{_WALLET_BASE_URL}{path}"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Accept": "application/json",
    }
    if payload is not None:
        headers["Content-Type"] = "application/json"
    response = requests.request(
        method=method.upper(),
        url=url,
        headers=headers,
        json=payload,
        timeout=timeout,
    )
    return response


def _raise_google_wallet_api_error(response: requests.Response, *, action: str) -> None:
    body_text = (response.text or "").strip()
    body_preview = body_text[:1500]
    logger.error("Google Wallet API error during %s status=%s", action, response.status_code)
    try:
        retry_after = max(1, min(86400, int(getattr(response, "headers", {}).get("Retry-After", ""))))
    except (ValueError, TypeError):
        retry_after = None
    raise GoogleWalletApiError(
        status_code=int(response.status_code),
        message=f"Google Wallet API {action} failed ({response.status_code})",
        response_body=body_preview,
        retry_after=retry_after,
    )


def _localized_string(value: str, language: str = "it-IT") -> dict[str, Any]:
    return {"defaultValue": {"language": language, "value": value}}


def _sanitize_wallet_id_component(value: str, *, fallback: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "-", (value or "").strip().lower())
    cleaned = cleaned.strip(".-") or fallback
    return cleaned


def wallet_identity(member):
    """The annual identity survives renewal; temporary identities belong to an issuance."""

    prepared = getattr(member, "_prepared_wallet_identity", None)
    if prepared:
        return prepared
    issuer = _require_google_wallet_issuer_id()
    slug = _sanitize_wallet_id_component(getattr(member.organization, "slug", ""), fallback="assonam")
    kind = "temporary" if member.membership_type == "temporary" else "annual"
    db = inspect(member, raiseerr=False)
    db = db.session if db is not None else None
    if kind == "temporary":
        purchase = _temporary_purchase(db, member) if db is not None else None
        suffix = str(purchase.id) if purchase else f"legacy.{member.card_year}.{member.card_no}"
        object_id = f"{issuer}.{slug}.{member.id}.tmp.{suffix}"
    else:
        persisted = member.google_wallet_object_id
        record = db.query(GoogleWalletPass).filter_by(object_id=persisted).first() if db is not None and persisted else None
        if persisted and ((record is not None and record.kind == "annual") or (record is None and ".tmp." not in persisted)):
            object_id = persisted
        else:
            record = (db.query(GoogleWalletPass).filter_by(member_id=member.id, kind="annual", revoked=False)
                      .order_by(GoogleWalletPass.id).first()) if db is not None else None
            object_id = record.object_id if record else f"{issuer}.{slug}.{member.id}.{member.card_year}"
    return f"{issuer}.{_DEFAULT_CLASS_SUFFIX}", object_id


def _build_wallet_ids(*, issuer_id: str, member: Member) -> tuple[str, str]:
    return wallet_identity(member)


def _build_backend_base_url() -> str:
    return (_env("BASE_URL", "http://localhost:8000") or "http://localhost:8000").rstrip("/")


def _build_frontend_base_url() -> str:
    frontend = _env("FRONTEND_URL").strip().rstrip("/")
    if frontend:
        return frontend
    return _build_backend_base_url()


def _build_allowed_origins() -> list[str]:
    candidates = [_build_frontend_base_url(), _build_backend_base_url()]
    origins: list[str] = []
    seen: set[str] = set()
    for candidate in candidates:
        parsed = urlparse(candidate)
        if not parsed.scheme or not parsed.netloc:
            continue
        origin = f"{parsed.scheme}://{parsed.netloc}"
        if origin not in seen:
            seen.add(origin)
            origins.append(origin)
    return origins


def _is_public_wallet_image_url(url: str) -> bool:
    candidate = (url or "").strip()
    if not candidate:
        return False
    parsed = urlparse(candidate)
    hostname = (parsed.hostname or "").strip().lower()
    if parsed.scheme not in {"http", "https"}:
        return False
    if not hostname:
        return False
    if hostname in {"localhost", "127.0.0.1", "::1"}:
        return False
    return True


def _build_member_verify_url(member: Member, backend_base_url: str) -> str:
    if member.card_no is None or member.card_year is None:
        raise GoogleWalletConfigError("Member has no assigned card for Google Wallet")
    return build_wallet_verification_url(
        backend_base_url,
        member_id=member.id,
        org_id=member.org_id,
        card_number=member.card_no,
        card_year=member.card_year,
        card_namespace=card_namespace(member),
    )


def _build_member_login_url() -> str:
    return f"{_build_frontend_base_url()}/login"


def _member_full_name(member: Member) -> str:
    full_name = f"{(member.first_name or '').strip()} {(member.last_name or '').strip()}".strip()
    return full_name or (member.email or f"Socio #{member.id}")


def _member_state(member: Member) -> str:
    return "ACTIVE" if is_member_active(member, now=utcnow_naive()) else "INACTIVE"


def _wallet_demo_mode_enabled() -> bool:
    return bool(getattr(settings, "WALLET_DEMO_MODE", False))


def _wallet_test_prefix(org: Organization | None) -> str:
    if not _wallet_demo_mode_enabled():
        return ""
    if org is None:
        return ""
    if bool(getattr(org, "wallet_is_test_prefix", False)):
        return "[SOLO TEST] "
    return ""


def _organization_label(org: Organization | None) -> str:
    if org is None:
        return "ASSONAM"
    return resolve_club_display_name(org) or org.name or "ASSONAM"


def google_wallet_branding(
    org: Organization | None,
    *,
    backend_base_url: str,
    frontend_base_url: str | None = None,
    design_variant: str | None = None,
    include_overrides: bool = True,
) -> dict[str, str | None]:
    inherited_org = (
        SimpleNamespace(**{
            field: getattr(org, field, None)
            for field in ("id", "slug", "name", "club_display_name", "card_style_json", "card_logo_url", "logo_path")
        })
        if org is not None and not include_overrides else org
    )
    style = organization_card_style(inherited_org)
    dedicated = design_variant == DEDICATED_ASSOCIATION
    slug = (getattr(inherited_org, "slug", None) or "").strip().lower()
    dedicated_background = str(getattr(inherited_org, "wallet_bg_color", None) or "").strip()
    wallet_logo = resolve_wallet_logo_url(inherited_org, base_url=backend_base_url)
    club_logo = resolve_card_logo_url(inherited_org, base_url=backend_base_url)
    issuer_logo = None if dedicated else resolve_assonam_logo_url(
        frontend_base_url=frontend_base_url, backend_base_url=backend_base_url,
    )
    images = google_wallet_image_urls(
        org, base_url=backend_base_url, design_variant=design_variant,
        include_overrides=include_overrides,
    )
    hero_url = images.get("hero")
    if hero_url is None and not dedicated:
        hero_url = resolve_wallet_hero_image_url(inherited_org, base_url=backend_base_url)
    artwork_root = f"{backend_base_url.rstrip('/')}/api/wallet/artwork/{getattr(org, 'id', '')}"
    mark_in_hero = (
        (design_variant == ORO_DIAGONALE_2027 and (hero_url or "").startswith(f"{artwork_root}/oro-hero/"))
        or (design_variant == CONNESSIONI_2027 and (hero_url or "").startswith(f"{artwork_root}/connessioni-hero/"))
    )
    logo_url = images.get("logo") or wallet_logo or club_logo or issuer_logo
    if mark_in_hero and not wallet_logo:
        logo_url = None
    if re.fullmatch(r"#[0-9A-Fa-f]{6}", dedicated_background):
        background_color = dedicated_background.upper()
    elif design_variant == CONNESSIONI_2027:
        background_color = CONNESSIONI_WALLET_BACKGROUND
    elif design_variant == ORO_DIAGONALE_2027:
        background_color = ORO_WALLET_BACKGROUND
    elif dedicated:
        background_color = str(_card_style(card_artwork_style(style, design_variant))["primary_color"])
    elif slug not in {"oasi-2", "golden-age-club"} and (
        style or getattr(inherited_org, "card_logo_url", None)
    ):
        background_color = str(_card_style(style)["primary_color"])
    else:
        background_color = resolve_wallet_bg_color(inherited_org)

    return {
        "background_color": background_color,
        "title": resolve_wallet_title_override(inherited_org) or _organization_label(inherited_org),
        "logo_url": logo_url,
        "hero_image_url": hero_url,
        "club_logo_url": club_logo,
        "assonam_logo_url": issuer_logo,
    }


def _build_generic_class_payload(*, class_id: str) -> dict[str, Any]:
    return {
        "id": class_id,
        "issuerName": "ASSO.N.A.M.",
        "reviewStatus": "UNDER_REVIEW",
    }


def _build_generic_object_payload(*, member: Member, class_id: str, object_id: str) -> dict[str, Any]:
    org = member.organization
    backend_base_url = _build_backend_base_url()
    frontend_base_url = _build_frontend_base_url()
    verify_url = _build_member_verify_url(member, backend_base_url)
    login_url = _build_member_login_url()
    organization_label = _organization_label(org)
    full_name = _member_full_name(member)
    card_year = int(member.card_year or utcnow_naive().year)
    card_number = card_number_label(member) or "0"
    barcode_label = f"Tessera n. {card_number}"
    if card_namespace(member) == DIGITAL_CARD_NAMESPACE:
        barcode_label += f" · {card_year}"
    member_state = _member_state(member)
    membership_type = resolve_member_membership_type(member)
    membership_label = membership_type_label(membership_type)
    valid_until = resolve_member_valid_until(member)
    from app.services.annual_memberships import as_rome_datetime
    validity_label = (
        as_rome_datetime(valid_until).strftime("%d/%m/%Y %H:%M")
        if valid_until is not None
        else str(card_year)
    )

    branding = google_wallet_branding(
        org,
        backend_base_url=backend_base_url,
        frontend_base_url=frontend_base_url,
        design_variant=resolve_card_design_variant(member, org),
    )
    logo_url = branding["logo_url"]
    hero_url = branding["hero_image_url"]
    title = branding["title"] or organization_label
    logo_description = "Logo della tessera associativa"

    payload: dict[str, Any] = {
        "id": object_id,
        "classId": class_id,
        "genericType": "GENERIC_OTHER",
        "state": member_state,
        "cardTitle": _localized_string(f"{_wallet_test_prefix(org)}{title}".strip()),
        "header": _localized_string(full_name),
        "subheader": _localized_string(
            "Tessera socio" if title.casefold() == organization_label.casefold() else organization_label
        ),
        "hexBackgroundColor": branding["background_color"],
        "textModulesData": [
            {
                "id": "membership",
                "header": "Tessera",
                "body": f"N. {card_number} · {card_year} · {membership_label}",
            },
            {
                "id": "validity",
                "header": "Validità",
                "body": (
                    f"Attiva · fino al {validity_label}"
                    if member_state == "ACTIVE"
                    else f"Non attiva · {validity_label}"
                ),
            },
        ],
        "barcode": {
            "type": "QR_CODE",
            "value": verify_url,
            "alternateText": barcode_label,
        },
        "linksModuleData": {
            "uris": [
                {
                    "uri": verify_url,
                    "description": "Verifica tessera",
                },
                {
                    "uri": login_url,
                    "description": "Area riservata ASSONAM",
                },
            ]
        },
    }

    valid_from = getattr(member, "valid_from", None)
    if valid_until is not None:
        def wallet_date(value):
            aware = value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)
            return aware.isoformat().replace("+00:00", "Z")
        payload["validTimeInterval"] = {"end": {"date": wallet_date(valid_until)}}
        if valid_from is not None:
            payload["validTimeInterval"]["start"] = {"date": wallet_date(valid_from)}

    if logo_url is None:
        # Clear an older header logo on an already saved pass.
        payload["logo"] = None
    elif _is_public_wallet_image_url(logo_url):
        payload["logo"] = {
            "sourceUri": {"uri": logo_url},
            "contentDescription": _localized_string(logo_description),
        }
    elif logo_url:
        logger.info(
            "Skipping Google Wallet logo because URL is not publicly reachable url=%s",
            logo_url,
        )

    if hero_url and _is_public_wallet_image_url(hero_url):
        payload["heroImage"] = {
            "sourceUri": {"uri": hero_url},
            "contentDescription": _localized_string(f"Grafica tessera {organization_label}"),
        }
    elif hero_url:
        logger.info(
            "Skipping Google Wallet hero image because URL is not publicly reachable url=%s",
            hero_url,
        )
    return payload


def ensure_google_wallet_generic_class(*, class_id: str, access_token: str) -> None:
    encoded_id = quote(class_id, safe="")
    get_response = _wallet_request(
        method="GET",
        path=f"/genericClass/{encoded_id}",
        access_token=access_token,
    )
    if get_response.status_code == 200:
        logger.info("Google Wallet generic class exists class_id=%s", class_id)
        return
    if get_response.status_code != 404:
        _raise_google_wallet_api_error(get_response, action="get_generic_class")

    create_payload = _build_generic_class_payload(class_id=class_id)
    create_response = _wallet_request(
        method="POST",
        path="/genericClass",
        access_token=access_token,
        payload=create_payload,
    )
    if create_response.status_code in {200, 201}:
        logger.info("Google Wallet generic class created class_id=%s", class_id)
        return
    if create_response.status_code == 409:
        logger.info(
            "Google Wallet generic class already exists after create attempt (race/idempotent) class_id=%s",
            class_id,
        )
        return
    if create_response.status_code not in {200, 201}:
        _raise_google_wallet_api_error(create_response, action="create_generic_class")


def ensure_google_wallet_generic_object(
    *,
    member: Member,
    class_id: str,
    object_id: str,
    access_token: str,
) -> dict[str, Any]:
    object_payload = _build_generic_object_payload(member=member, class_id=class_id, object_id=object_id)
    encoded_id = quote(object_id, safe="")

    get_response = _wallet_request(
        method="GET",
        path=f"/genericObject/{encoded_id}",
        access_token=access_token,
    )
    if get_response.status_code == 404:
        create_response = _wallet_request(
            method="POST",
            path="/genericObject",
            access_token=access_token,
            payload={key: value for key, value in object_payload.items() if value is not None},
        )
        if create_response.status_code in {200, 201}:
            logger.info("Google Wallet generic object created object_id=%s member_id=%s", object_id, member.id)
            return object_payload
        if create_response.status_code == 409:
            logger.info(
                "Google Wallet generic object already exists after create attempt (race/idempotent), patching object_id=%s member_id=%s",
                object_id,
                member.id,
            )
            patch_after_conflict = _wallet_request(
                method="PATCH",
                path=f"/genericObject/{encoded_id}",
                access_token=access_token,
                payload=object_payload,
            )
            if patch_after_conflict.status_code not in {200, 201}:
                _raise_google_wallet_api_error(patch_after_conflict, action="patch_generic_object_after_conflict")
            logger.info(
                "Google Wallet generic object patched after create conflict object_id=%s member_id=%s",
                object_id,
                member.id,
            )
            return object_payload
        _raise_google_wallet_api_error(create_response, action="create_generic_object")

    if get_response.status_code != 200:
        _raise_google_wallet_api_error(get_response, action="get_generic_object")

    patch_response = _wallet_request(
        method="PATCH",
        path=f"/genericObject/{encoded_id}",
        access_token=access_token,
        payload=object_payload,
    )
    if patch_response.status_code not in {200, 201}:
        _raise_google_wallet_api_error(patch_response, action="patch_generic_object")
    logger.info("Google Wallet generic object patched object_id=%s member_id=%s", object_id, member.id)
    return object_payload


def build_google_wallet_save_link(*, service_account_info: dict[str, Any], object_id: str, class_id: str) -> str:
    jwt_module = _load_pyjwt_module()
    now = datetime.now(timezone.utc)
    claims = {
        "iss": str(service_account_info.get("client_email") or "").strip(),
        "aud": "google",
        "typ": "savetowallet",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(hours=1)).timestamp()),
        "origins": _build_allowed_origins(),
        "payload": {
            "genericObjects": [{"id": object_id, "classId": class_id}],
        },
    }
    private_key = str(service_account_info.get("private_key") or "").strip()
    if not private_key:
        raise GoogleWalletConfigError("Google Wallet credentials missing private_key")
    key_id = str(service_account_info.get("private_key_id") or "").strip() or None
    encoded = jwt_module.encode(
        claims,
        private_key,
        algorithm="RS256",
        headers={"kid": key_id} if key_id else None,
    )
    token = encoded.decode("utf-8") if isinstance(encoded, bytes) else str(encoded)
    return f"{_GOOGLE_SAVE_URL_PREFIX}{token}"


def generate_google_wallet_save_link_for_member(member: Member) -> GoogleWalletSaveLinkResult:
    if member is None:
        raise GoogleWalletConfigError("Member not found")
    if member.card_no is None or member.card_year is None:
        raise GoogleWalletConfigError("Member has no active card assigned")
    if member.organization is None:
        raise GoogleWalletConfigError("Member organization not found")

    issuer_id = _require_google_wallet_issuer_id()
    service_account_info = load_google_wallet_service_account_info()
    access_token = _get_google_wallet_access_token(service_account_info)
    class_id, object_id = _build_wallet_ids(issuer_id=issuer_id, member=member)

    ensure_google_wallet_generic_class(class_id=class_id, access_token=access_token)
    ensure_google_wallet_generic_object(
        member=member,
        class_id=class_id,
        object_id=object_id,
        access_token=access_token,
    )
    save_url = build_google_wallet_save_link(
        service_account_info=service_account_info,
        object_id=object_id,
        class_id=class_id,
    )
    return GoogleWalletSaveLinkResult(url=save_url, class_id=class_id, object_id=object_id)


def patch_google_wallet_object(*, object_id: str, payload: dict[str, Any]) -> bool:
    """Update an already provisioned pass; never create historical passes in a worker."""
    info = load_google_wallet_service_account_info()
    token = _get_google_wallet_access_token(info)
    response = _wallet_request(method="PATCH", path=f"/genericObject/{quote(object_id, safe='')}",
                               access_token=token, payload=payload)
    if response.status_code == 404:
        # A removed remote pass can be provisioned again by its owner via Save.
        return False
    if response.status_code not in {200, 201}:
        _raise_google_wallet_api_error(response, action="sync_generic_object")
    return True
