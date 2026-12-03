"""Authorize and distribute a signed Apple Wallet membership pass."""

from datetime import datetime, timezone
import hashlib
import logging
from urllib.parse import urlsplit, urlunsplit

from fastapi import HTTPException, Response
from itsdangerous import BadData, SignatureExpired, URLSafeTimedSerializer
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Member
from app.services.apple_wallet import (
    APPLE_WALLET_MIME_TYPE,
    AppleWalletCardDataError,
    AppleWalletConfigError,
    apple_wallet_available,
    build_apple_wallet_pass,
)
from app.services.card_identity import DIGITAL_CARD_NAMESPACE, card_namespace
from app.services.card_verification import (
    CardVerificationPayload,
    build_card_verification_token,
    build_wallet_verification_url,
    card_snapshot_membership_type,
    card_snapshot_valid_until,
    parse_card_verification_token,
    resolve_card_verification_membership,
)
from app.services.member_activity import is_member_active

logger = logging.getLogger(__name__)
APPLE_WALLET_RESPONSE_HEADERS = {
    "Cache-Control": "no-store",
    "Referrer-Policy": "no-referrer",
}
_PASS_HEADERS = {
    **APPLE_WALLET_RESPONSE_HEADERS,
    "Content-Disposition": 'attachment; filename="tessera-assonam.pkpass"',
}
_DOWNLOAD_PREFIX = "/api/cards/"
_DOWNLOAD_SUFFIX = "/wallet/apple"
_HANDOFF_MAX_AGE = 30 * 60
_EMAIL_MAX_AGE = 7 * 24 * 60 * 60


def _download_signer(*, email: bool) -> URLSafeTimedSerializer:
    purpose = "email" if email else "completion"
    return URLSafeTimedSerializer(
        settings.SECRET_KEY,
        salt=f"assonam-apple-wallet-download-{purpose}-v1",
        signer_kwargs={"digest_method": hashlib.sha256},
    )


def _is_current_card(member: Member, payload: CardVerificationPayload) -> bool:
    return (
        member.id == payload["member_id"]
        and member.org_id == payload["org_id"]
        and member.card_no == payload["card_number"]
        and member.card_year == payload["card_year"]
        and card_namespace(member) == payload.get("card_namespace", DIGITAL_CARD_NAMESPACE)
    )


def _has_active_organization(member: Member) -> bool:
    org = member.organization
    return bool(org and org.is_active and org.deleted_at is None)


def apple_wallet_available_for_member(member: Member) -> bool:
    return (
        is_member_active(member)
        and _has_active_organization(member)
        and apple_wallet_available()
    )


def apple_wallet_member_qr_token(member: Member) -> str:
    return build_card_verification_token(
        member.id, member.org_id, member.card_no, member.card_year, card_namespace(member)
    )


def apple_wallet_download_url(
    member: Member, *, backend_base_url: str = "", for_email: bool = False
) -> str | None:
    if not apple_wallet_available_for_member(member):
        return None
    token = _download_signer(email=for_email).dumps(apple_wallet_member_qr_token(member))
    prefix = "e" if for_email else "c"
    return f"{backend_base_url.rstrip('/')}{_DOWNLOAD_PREFIX}{prefix}{token}{_DOWNLOAD_SUFFIX}"


def add_apple_wallet_handoff(card_page_url: str | None, download_url: str | None) -> str | None:
    if not card_page_url or not download_url:
        return card_page_url
    token = urlsplit(download_url).path.removeprefix(_DOWNLOAD_PREFIX).removesuffix(_DOWNLOAD_SUFFIX)
    page = urlsplit(card_page_url)
    fragment = f"{page.fragment}&" if page.fragment else ""
    return urlunsplit(page._replace(fragment=f"{fragment}apple_wallet_token={token}"))


def _pass_error(status_code: int, detail: str) -> HTTPException:
    return HTTPException(status_code=status_code, detail=detail, headers=APPLE_WALLET_RESPONSE_HEADERS)


def apple_wallet_download_qr_token(token: str) -> str:
    prefix = token[:1]
    if prefix not in {"c", "e"} or len(token) > 1024:
        raise _pass_error(404, "Link Apple Wallet non valido.")
    email = prefix == "e"
    try:
        qr_token = _download_signer(email=email).loads(
            token[1:], max_age=_EMAIL_MAX_AGE if email else _HANDOFF_MAX_AGE
        )
    except SignatureExpired:
        raise _pass_error(410, "Link Apple Wallet scaduto. Scarica la tessera dall’area riservata.") from None
    except BadData:
        raise _pass_error(404, "Link Apple Wallet non valido.") from None
    if not isinstance(qr_token, str):
        raise _pass_error(404, "Link Apple Wallet non valido.")
    return qr_token


def apple_wallet_pass_response(
    db: Session,
    *,
    qr_token: str,
    backend_base_url: str,
    head: bool,
) -> Response:
    payload = parse_card_verification_token(qr_token)
    if not payload:
        raise _pass_error(404, "Tessera non trovata.")
    now = datetime.now(timezone.utc)
    member, snapshot, inactive_reason = resolve_card_verification_membership(db, payload=payload, checked_at=now)
    if not member or not _is_current_card(member, payload):
        raise _pass_error(404, "Tessera non trovata.")
    if inactive_reason or not _has_active_organization(member):
        raise _pass_error(410, "Questa tessera non è più attiva.")

    if not apple_wallet_available():
        raise _pass_error(503, "Apple Wallet al momento non è disponibile.")
    if head:
        response = Response(headers=_PASS_HEADERS, media_type=APPLE_WALLET_MIME_TYPE)
        del response.headers["Content-Length"]
        return response

    try:
        pass_data = build_apple_wallet_pass(
            member=member,
            payload=payload,
            verification_url=build_wallet_verification_url(backend_base_url, **payload),
            issued_at=(getattr(snapshot, "issued_at", None) or member.valid_from or member.decision_at or member.joined_at),
            valid_until=card_snapshot_valid_until(snapshot, member),
            membership_type=card_snapshot_membership_type(snapshot, member),
            snapshot=snapshot,
        )
    except (AppleWalletConfigError, AppleWalletCardDataError) as exc:
        logger.warning("apple_wallet_pass_failed error_type=%s", type(exc).__name__)
        raise _pass_error(503, "Impossibile preparare la tessera Apple Wallet. Riprova più tardi.") from None
    return Response(pass_data, headers=_PASS_HEADERS, media_type=APPLE_WALLET_MIME_TYPE)
