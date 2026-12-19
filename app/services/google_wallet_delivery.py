"""Issue a Google Wallet link for a current member or their signed card email."""

from app.time_utils import utcnow_naive
from datetime import datetime, timedelta, timezone
import hashlib
import logging

from fastapi import HTTPException, Response
from fastapi.responses import RedirectResponse
from itsdangerous import BadData, SignatureExpired, URLSafeTimedSerializer
from sqlalchemy.orm import Session

from app.config import settings
from app.log_redaction import redact_for_log
from app.models import Member
from app.models_wallet import GoogleWalletPass
from app.services.card_identity import DIGITAL_CARD_NAMESPACE, card_namespace
from app.services.card_verification import (
    CardVerificationPayload,
    build_card_verification_token,
    parse_card_verification_token,
    resolve_card_verification_membership,
)
from app.services.google_wallet import (
    GoogleWalletApiError,
    GoogleWalletConfigError,
    GoogleWalletSaveLinkResult,
    _build_generic_object_payload,
    build_google_wallet_save_link,
    generate_google_wallet_save_link_for_member,
    load_google_wallet_service_account_info,
)
from app.services.google_wallet_sync import register_wallet_pass, revoke_provisioned_pass, snapshot_wallet_member
from app.services.member_activity import is_member_active

logger = logging.getLogger(__name__)
LINK_RESPONSE_HEADERS = {"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"}
_EMAIL_MAX_AGE = 7 * 24 * 60 * 60
_PROVIDER_CONFIRMATION_MAX_AGE = timedelta(days=1)
_TOKEN_PREFIX = "g"
_GOOGLE_HANDOFF_PATH = "/api/cards/{token}/wallet/google"


def _email_signer() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(
        settings.SECRET_KEY,
        salt="assonam-google-wallet-email-v1",
        signer_kwargs={"digest_method": hashlib.sha256},
    )


def _has_active_organization(member: Member) -> bool:
    org = member.organization
    return bool(org and org.is_active and org.deleted_at is None)


def google_wallet_email_url(member: Member, *, backend_base_url: str = "") -> str | None:
    if not is_member_active(member) or not _has_active_organization(member):
        return None
    qr_token = build_card_verification_token(
        member.id, member.org_id, member.card_no, member.card_year, card_namespace(member)
    )
    token = _TOKEN_PREFIX + _email_signer().dumps(qr_token)
    return backend_base_url.rstrip("/") + _GOOGLE_HANDOFF_PATH.format(token=token)


def _token_card_payload(token: str) -> CardVerificationPayload:
    detail = "Link Google Wallet non valido."
    if not token.startswith(_TOKEN_PREFIX) or len(token) > 1024:
        raise HTTPException(status_code=404, detail=detail, headers=LINK_RESPONSE_HEADERS)
    try:
        qr_token = _email_signer().loads(token[1:], max_age=_EMAIL_MAX_AGE)
    except SignatureExpired:
        raise HTTPException(
            status_code=410,
            detail="Link Google Wallet scaduto. Apri la tessera dall’area riservata.",
            headers=LINK_RESPONSE_HEADERS,
        ) from None
    except BadData:
        raise HTTPException(status_code=404, detail=detail, headers=LINK_RESPONSE_HEADERS) from None
    payload = parse_card_verification_token(qr_token) if isinstance(qr_token, str) else None
    if not payload:
        raise HTTPException(status_code=404, detail=detail, headers=LINK_RESPONSE_HEADERS)
    return payload


def google_wallet_email_response(db: Session, *, token: str, head: bool) -> Response:
    payload = _token_card_payload(token)
    card_identity = (
        payload["org_id"], payload["card_number"], payload["card_year"],
        payload.get("card_namespace", DIGITAL_CARD_NAMESPACE),
    )
    member, _, inactive_reason = resolve_card_verification_membership(db, payload=payload, checked_at=datetime.now(timezone.utc))
    if member is None or card_identity != (member.org_id, member.card_no, member.card_year, card_namespace(member)):
        raise HTTPException(status_code=404, detail="Tessera non trovata.", headers=LINK_RESPONSE_HEADERS)
    if inactive_reason:
        raise HTTPException(status_code=410, detail="Questa tessera non è più attiva.", headers=LINK_RESPONSE_HEADERS)
    if head:
        # Link previews may validate the URL without contacting the provider.
        return Response(headers=LINK_RESPONSE_HEADERS)
    try:
        result = prepare_google_wallet_link(db, member, expected_card=card_identity)
    except HTTPException as error:
        raise HTTPException(status_code=error.status_code, detail=error.detail, headers=LINK_RESPONSE_HEADERS) from None
    return RedirectResponse(result.url, status_code=303, headers=LINK_RESPONSE_HEADERS)


def _pass_is_current(
    db: Session, member: Member, *, class_id: str, object_id: str, payload: dict,
) -> bool:
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    record = db.query(GoogleWalletPass).filter_by(
        object_id=object_id, member_id=member.id, org_id=member.org_id, class_id=class_id,
        revoked=False, provisioning=False,
    ).first()
    return (
        record is not None
        and record.last_synced_at is not None
        and record.last_synced_at > now - _PROVIDER_CONFIRMATION_MAX_AGE
        and record.last_error is None
        and record.synced_revision == record.desired_revision
        and record.next_check_at > now
        and record.payload_json == payload
    )


def prepare_google_wallet_link(
    db: Session, member: Member, *, expected_card: tuple[int, int, int, str] | None = None,
) -> GoogleWalletSaveLinkResult:
    # Serialize the creation intent for concurrent clicks without locking through provider I/O.
    member = db.get(Member, member.id, populate_existing=True, with_for_update=True)
    if member is None or not is_member_active(member):
        raise HTTPException(status_code=409, detail="Tessera non disponibile per Google Wallet")
    if not _has_active_organization(member):
        raise HTTPException(status_code=409, detail="Associazione inattiva")
    if expected_card is not None and expected_card != (member.org_id, member.card_no, member.card_year, card_namespace(member)):
        raise HTTPException(status_code=409, detail="La tessera è cambiata. Riaprila dall’area riservata.")

    member_id = member.id
    snapshot = snapshot_wallet_member(db, member)
    identity = snapshot._prepared_wallet_identity
    if identity:
        class_id, object_id = identity
        payload = _build_generic_object_payload(member=snapshot, class_id=class_id, object_id=object_id)
        can_reuse_pass = _pass_is_current(db, member, class_id=class_id, object_id=object_id, payload=payload)
        if not can_reuse_pass:
            record = register_wallet_pass(
                db, member, class_id=class_id, object_id=object_id, payload=payload, source_member=snapshot,
            )
            if record.id is None:
                record.provisioning = True
    else:
        can_reuse_pass = False
    # Persist intent before provider I/O, so a process crash cannot orphan a remote pass.
    db.commit()
    try:
        if can_reuse_pass:
            url = build_google_wallet_save_link(
                service_account_info=load_google_wallet_service_account_info(),
                object_id=object_id,
                class_id=class_id,
            )
            return GoogleWalletSaveLinkResult(url=url, class_id=class_id, object_id=object_id)
        result = generate_google_wallet_save_link_for_member(snapshot)
    except GoogleWalletConfigError as exc:
        safe_error = str(redact_for_log(str(exc)))
        logger.warning("Google Wallet config error for member_id=%s: %s", member_id, safe_error)
        member = db.get(Member, member_id)
        if member is not None:
            member.google_wallet_last_error = safe_error
        db.commit()
        raise HTTPException(status_code=500, detail="Google Wallet al momento non è disponibile.") from None
    except GoogleWalletApiError as exc:
        failure = f"Google Wallet API error ({exc.status_code})"
        logger.error(
            "Google Wallet API error for member_id=%s status=%s",
            member_id,
            exc.status_code,
        )
        member = db.get(Member, member_id)
        if member is not None:
            member.google_wallet_last_error = failure
        db.commit()
        raise HTTPException(status_code=502, detail="Impossibile preparare la tessera Google Wallet. Riprova tra poco.") from None
    except Exception:
        logger.exception("Unexpected Google Wallet error for member_id=%s", member_id)
        member = db.get(Member, member_id)
        if member is not None:
            member.google_wallet_last_error = "Unexpected Google Wallet error"
        db.commit()
        raise HTTPException(status_code=500, detail="Errore interno Google Wallet")

    initial_payload = _build_generic_object_payload(member=snapshot, class_id=result.class_id, object_id=result.object_id)
    member = db.get(Member, member_id, populate_existing=True, with_for_update=True)
    if member is None:
        revoke_provisioned_pass(db, class_id=result.class_id, object_id=result.object_id, source_member=snapshot)
        db.commit()
        raise HTTPException(status_code=409, detail="La tessera è cambiata. Aggiorna la pagina.")
    record = register_wallet_pass(db, member, class_id=result.class_id, object_id=result.object_id,
                                  payload=initial_payload, source_member=snapshot)
    record.provisioning = False
    if (
        (member.org_id, member.card_no, member.card_year, member.membership_type)
        != (snapshot.org_id, snapshot.card_no, snapshot.card_year, snapshot.membership_type)
        or member.annual_rolling_valid_through != snapshot.annual_rolling_valid_through
        or card_namespace(member) != card_namespace(snapshot)
        or not is_member_active(member)
        or not _has_active_organization(member)
    ):
        db.commit()
        raise HTTPException(status_code=409, detail="La tessera è cambiata. Aggiorna la pagina.")
    now = utcnow_naive()
    member.google_wallet_class_id = result.class_id
    member.google_wallet_object_id = result.object_id
    member.google_wallet_last_error = None
    member.google_wallet_last_synced_at = now
    if member.google_wallet_added_at is None:
        member.google_wallet_added_at = now
    db.commit()

    return result
