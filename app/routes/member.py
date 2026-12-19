from app.time_utils import utcnow_naive
from fastapi import APIRouter, Depends, HTTPException, Request, Form, status, UploadFile, File
from fastapi.responses import RedirectResponse, FileResponse
from fastapi.concurrency import run_in_threadpool
from itsdangerous import BadData, URLSafeTimedSerializer
from hashlib import sha256
from pydantic import BaseModel, EmailStr, Field, TypeAdapter
from sqlalchemy import func, update, or_, and_
from sqlalchemy.orm import Session, joinedload
from datetime import datetime, timedelta
from typing import Literal
from zoneinfo import ZoneInfo
from app.db import get_db
from app.models import Booking, Form as FormModel, Member, MemberAccount, TokenType, MemberDocument, MemberStatus, PaymentMethod, Organization, AdminUser, AdminRole, DocStatus, SignupSource, MemberContactChange
from app.services.member_accounts import ensure_member_account, link_member_to_account, lock_account, member_login_email, verify_member_password
from app.services.member_account_consolidation import consume_and_consolidate_member_login, lock_member_login_email, lock_same_email_members
from app.services.email_outbox import build_email_payload, enqueue_email
from app.services.email_sender import build_sender_payload
from app.services.member_access_email import build_member_access_email_html
from app.services.system_email_layout import build_system_email_html
from app.utils import hash_token
from app.security import MIN_MEMBER_PASSWORD_LENGTH, get_password_hash
from app.config import settings
from app.middleware import get_client_ip
from app.services.security_rate_limits import enforce_auth_rate_limit
from app.services.member_sessions import (
    clear_member_session,
    consume_member_auth_token,
    establish_member_session,
    issue_member_auth_token,
    replace_member_password,
    resolve_member_session,
    resolve_account_session,
)
from app.services.card_verification import build_card_verification_token
from app.services.card_identity import DIGITAL_CARD_NAMESPACE, card_namespace, card_number_label
from app.services.card_design import resolve_card_design_variant
from app.services.apple_wallet_delivery import (
    APPLE_WALLET_RESPONSE_HEADERS,
    apple_wallet_available_for_member,
    apple_wallet_member_qr_token,
    apple_wallet_pass_response,
)
from app.services.google_wallet_delivery import prepare_google_wallet_link
from app.services.member_activity import get_member_inactive_reason, is_card_active, is_member_active
from app.services.member_membership import (
    membership_datetime_iso,
    membership_type_label,
    resolve_member_membership_type,
    resolve_member_valid_until,
)
from app.services.org_branding import resolve_card_logo_url, resolve_club_display_name
from app.services.org_admin_sessions import get_current_org_admin_from_request
from app.services.super_admin_auth import resolve_super_admin_session
from app.services.booking_customer_actions import cancel_member_booking, submit_booking_customer_note
from app.services.bookings import serialize_member_booking
from app.services.member_document_correction import (
    clear_document_correction_session,
    establish_document_correction_session,
    get_document_correction_context,
    serialize_document_correction_context,
)
from app.services.renewals import can_access_member_account
from app.services.member_documents import (
    MEMBER_DOCUMENT_TYPES,
    latest_member_documents,
    stage_member_document,
    store_member_document,
)
from app.services.member_contact_changes import (
    create_contact_change,
    decrypt_contact_value,
    email_in_use_for_membership,
    encrypt_contact_value,
    expire_stale_requests,
    rotate_contact_change_token,
    serialize_contact_change,
)
from app import audit
import os
import logging
from app.log_redaction import hash_identifier, redact_for_log, redact_url

logger = logging.getLogger(__name__)

router = APIRouter()

_PASSWORD_RESET_GENERIC_MESSAGE = (
    "Se l'email e associata a un account, riceverai un link per reimpostare la password."
)

_ALLOWED_PAYMENT_METHODS = {PaymentMethod.CASH.value, PaymentMethod.BONIFICO.value}
_ACCOUNT_NOT_ACTIVE_DETAIL = "account non attivo"
_REGISTRATION_CONTINUATION_SESSION_KEY = "registration_continuations"


class MemberBookingNoteBody(BaseModel):
    note: str = Field(..., min_length=1, max_length=4000)


class DocumentCorrectionSessionBody(BaseModel):
    token: str = Field(..., min_length=20, max_length=4096)


class MemberContactChangeBody(BaseModel):
    field: Literal["email", "phone"]
    new_value: str = Field(..., min_length=3, max_length=320)


class MemberContactChangeConfirmBody(BaseModel):
    token: str = Field(..., min_length=20, max_length=512)


class MemberCardLinkBody(BaseModel):
    org_slug: str = Field(..., min_length=1, max_length=200)
    card_number: str | int
    password: str = Field(..., min_length=1, max_length=1024)


class MemberCardEmailLinkBody(BaseModel):
    org_slug: str = Field(..., min_length=1, max_length=200)
    card_number: str = Field(..., min_length=1, max_length=12, pattern=r"^[0-9]+$")
    email: EmailStr


class MemberCardEmailConfirmBody(BaseModel):
    token: str = Field(..., min_length=20, max_length=1024)


_EMAIL_ADAPTER = TypeAdapter(EmailStr)


def _hash_email_for_log(email: str | None) -> str:
    return hash_identifier(email)


def _normalize_payment_method(raw_value: str | None) -> str | None:
    if raw_value is None:
        return None
    normalized = raw_value.strip().upper()
    if normalized == "":
        return None
    if normalized not in _ALLOWED_PAYMENT_METHODS:
        raise HTTPException(
            status_code=400,
            detail="Modalità di pagamento non valida. Valori ammessi: CASH, BONIFICO.",
        )
    return normalized


def _serialize_payment_method(value) -> str | None:
    if value is None:
        return None
    if isinstance(value, PaymentMethod):
        return value.value
    text = str(value).strip()
    if not text:
        return None
    upper = text.upper()
    return upper if upper in _ALLOWED_PAYMENT_METHODS else text


def _peek_registration_continuation(
    request: Request,
    *,
    member_id: int,
) -> str | None:
    current = request.session.get(_REGISTRATION_CONTINUATION_SESSION_KEY)
    if not isinstance(current, dict):
        return None

    raw_token = current.get(str(member_id))
    return raw_token if isinstance(raw_token, str) and raw_token else None


def _remove_registration_continuation(
    request: Request,
    *,
    member_id: int,
    expected_token: str,
) -> None:
    current = request.session.get(_REGISTRATION_CONTINUATION_SESSION_KEY)
    if not isinstance(current, dict):
        return

    continuations = dict(current)
    member_key = str(member_id)
    if continuations.get(member_key) != expected_token:
        return
    continuations.pop(member_key, None)
    if continuations:
        request.session[_REGISTRATION_CONTINUATION_SESSION_KEY] = continuations
    else:
        request.session.pop(_REGISTRATION_CONTINUATION_SESSION_KEY, None)


def _enqueue_member_password_reset(
    request: Request,
    db: Session,
    member: Member,
    *,
    now: datetime,
) -> None:
    destination = member_login_email(member)
    token_str, _token = issue_member_auth_token(
        db,
        member=member,
        purpose=TokenType.PASSWORD_RESET,
        expires_at=now + timedelta(minutes=settings.LOGIN_TOKEN_EXPIRE_MINUTES),
        recipient_email=destination,
    )
    db.flush()

    frontend_base = settings.FRONTEND_URL.rstrip("/")
    if not frontend_base:
        frontend_base = str(request.base_url).rstrip("/")

    link = f"{frontend_base}/recupera-password?token={token_str}"
    logger.info("Generated member password reset link: %s", redact_url(link))
    enqueue_email(
        db,
        email_type="member_password_reset",
        to_email=destination,
        subject="Recupero password Area Riservata - ASSO.N.A.M.",
        payload=build_email_payload(
            text_body=(
                f"Clicca qui per reimpostare la password della tua area riservata: {link}\n\n"
                f"Il link scade tra {settings.LOGIN_TOKEN_EXPIRE_MINUTES} minuti. "
                "Se non hai richiesto tu il recupero, puoi ignorare questa email."
            ),
            html_body=build_member_access_email_html(member, link, purpose="reset"),
            sender=build_sender_payload(
                mode="association",
                association=member.organization,
            ),
            meta={
                "member_id": member.id,
                "token_purpose": TokenType.PASSWORD_RESET.value,
            },
        ),
        priority=1,
    )


def get_current_member(request: Request, db: Session):
    member = resolve_member_session(request, db)
    if not member:
        return None
    if not is_member_active(member, now=utcnow_naive()):
        return None

    return member


def get_authenticated_member(request: Request, db: Session):
    """Resolve an active or expired annual account without widening feature access."""

    member = resolve_member_session(request, db)
    return member if can_access_member_account(member) else None


# ── Legacy HTML redirects ─────────────────────────────────────────

@router.get("/member/login")
def login_page(request: Request, org: str = None, db: Session = Depends(get_db)):
    return RedirectResponse(url="/login")


@router.get("/member/auth")
def auth_magic_link(request: Request, token: str, db: Session = Depends(get_db)):
    enforce_auth_rate_limit(db, client_ip=get_client_ip(request))
    personal = token.startswith("personal.")
    if personal:
        try:
            proof = _personal_login_signer().loads(
                token.removeprefix("personal."), max_age=settings.LOGIN_TOKEN_EXPIRE_MINUTES * 60,
            )
        except BadData:
            return RedirectResponse(url="/login")
        member = consume_and_consolidate_member_login(db, raw_token=proof["token"], verified_email=proof["email"])
    else:
        member = consume_member_auth_token(db, raw_token=token, purpose=TokenType.LOGIN_MAGIC_LINK)
    if not member:
        db.rollback()
        return RedirectResponse(url="/login")

    if not can_access_member_account(member):
        if personal:
            account = ensure_member_account(db, member)
            accessible = next((candidate for candidate in db.query(Member).filter(
                Member.account_id == account.id, Member.deleted_at.is_(None)
            ).order_by(Member.id).all() if can_access_member_account(candidate)), None)
            if accessible is None:
                db.commit()
                return RedirectResponse(url="/login?joined=pending", status_code=302)
            member = accessible
        else:
            db.rollback()
            raise HTTPException(status_code=403, detail=_ACCOUNT_NOT_ACTIVE_DETAIL)
    establish_member_session(request, member)
    db.commit()
    audit.member_verified(member_id=member.id, ip=get_client_ip(request))

    return RedirectResponse(url="/dashboard", status_code=status.HTTP_302_FOUND)


@router.get("/member/portal")
def member_portal(request: Request, db: Session = Depends(get_db)):
    member = get_current_member(request, db)
    if not member:
        clear_member_session(request)
        return RedirectResponse(url="/login")

    return RedirectResponse(url="/dashboard")


@router.get("/member/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse(url="/login")


# ── File download (non-HTML, kept as-is) ──────────────────────────

@router.get("/member/download/{doc_id}")
def download_document(request: Request, doc_id: int, db: Session = Depends(get_db)):
    member = get_current_member(request, db)
    if not member:
        raise HTTPException(status_code=401, detail="Not authenticated")

    doc = db.query(MemberDocument).filter(MemberDocument.id == doc_id, MemberDocument.member_id == member.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    file_path = os.path.join(settings.UPLOAD_DIR, doc.rel_path)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found on server")

    return FileResponse(file_path, filename=doc.original_filename, media_type=doc.mime_type)


def _resolve_member_statute(member: Member) -> tuple[Organization, str]:
    org = member.organization
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    if not org.statute_pdf_path:
        raise HTTPException(status_code=404, detail="Statute not available")

    full_path = os.path.join(settings.UPLOAD_DIR, org.statute_pdf_path)
    if not os.path.exists(full_path):
        raise HTTPException(status_code=404, detail="Statute file not found")
    return org, full_path


@router.get("/api/me/organization/statute")
def get_my_organization_statute(request: Request, db: Session = Depends(get_db)):
    member = get_current_member(request, db)
    if not member:
        raise HTTPException(status_code=401, detail="Not authenticated")

    org = member.organization
    if not org or not org.statute_pdf_path:
        return {
            "available": False,
            "filename": None,
            "size_bytes": None,
            "mime_type": None,
            "download_url": None,
        }

    full_path = os.path.join(settings.UPLOAD_DIR, org.statute_pdf_path)
    if not os.path.exists(full_path):
        logger.warning(
            "Statute metadata requested but file missing on disk for org_id=%s rel_path=%s",
            org.id,
            redact_for_log(org.statute_pdf_path),
        )
        return {
            "available": False,
            "filename": None,
            "size_bytes": None,
            "mime_type": None,
            "download_url": None,
        }

    return {
        "available": True,
        "filename": f"statuto_{org.slug}.pdf",
        "size_bytes": os.path.getsize(full_path),
        "mime_type": "application/pdf",
        "download_url": "/api/me/organization/statute/download",
    }


@router.get("/api/me/organization/statute/download")
def download_my_organization_statute(request: Request, db: Session = Depends(get_db)):
    member = get_current_member(request, db)
    if not member:
        raise HTTPException(status_code=401, detail="Not authenticated")

    org, full_path = _resolve_member_statute(member)
    return FileResponse(
        full_path,
        media_type="application/pdf",
        filename=f"statuto_{org.slug}.pdf",
    )


@router.get("/api/me/documents/statute")
def download_my_statute_via_documents_alias(request: Request, db: Session = Depends(get_db)):
    return download_my_organization_statute(request, db)


def _queue_contact_change_confirmation(
    db: Session,
    *,
    member: Member,
    change_request: MemberContactChange,
    raw_token: str,
    normalized_value: str,
) -> None:
    frontend_base = settings.FRONTEND_URL.rstrip("/") or settings.BASE_URL.rstrip("/")
    link = f"{frontend_base}/conferma-contatto?token={raw_token}"
    target_email = normalized_value if change_request.field == "email" else member.email
    field_label = "indirizzo email per questa associazione" if change_request.field == "email" else "numero di telefono"
    login_note = " L'email di accesso al tuo account personale resta invariata." if change_request.field == "email" and member.account_id is not None else ""
    enqueue_email(
        db,
        email_type="member_contact_change_confirmation",
        to_email=target_email,
        subject=f"Conferma il nuovo {field_label} - ASSONAM",
        payload=build_email_payload(
            text_body=(
                f"Hai richiesto di modificare il tuo {field_label}.{login_note}\n\n"
                f"Per confermare, apri questo link e premi Conferma: {link}\n\n"
                "Il link è monouso e scade tra 24 ore. Se non hai richiesto tu la modifica, "
                "non confermare e contatta la tua associazione."
            ),
            html_body=build_system_email_html(
                title=f"Conferma il nuovo {field_label}", eyebrow="Sicurezza account",
                organization_name=resolve_club_display_name(member.organization),
                body=f"Hai richiesto di modificare il tuo {field_label}.{login_note} Usa il pulsante qui sotto per aprire la pagina di conferma. La modifica verrà applicata soltanto dopo la tua conferma.",
                cta_url=link, cta_label="Conferma il nuovo contatto",
                footer="Il link è personale, monouso e scade tra 24 ore. Se non hai richiesto tu la modifica, non confermare e contatta la tua associazione.",
            ),
            sender=build_sender_payload(mode="association", association=member.organization),
            meta={"member_id": member.id, "contact_change_id": change_request.id},
        ),
        priority=1,
        dedupe_key=f"member-contact-change-confirm:{change_request.id}:{change_request.token_hash}",
    )


def _queue_email_change_security_notice(
    db: Session,
    *,
    member: Member,
    subject: str,
    body: str,
    dedupe_key: str,
) -> None:
    if not member.email:
        return
    enqueue_email(
        db,
        email_type="member_email_change_security_notice",
        to_email=member.email,
        subject=subject,
        payload=build_email_payload(
            text_body=body,
            html_body=build_system_email_html(
                title="Email di contatto aggiornata", eyebrow="Contatti associazione",
                organization_name=resolve_club_display_name(member.organization), body=body,
                footer="Comunicazione di sicurezza della tua area socio. Se non riconosci la modifica, contatta subito la tua associazione.",
            ),
            sender=build_sender_payload(mode="association", association=member.organization),
            meta={"member_id": member.id},
        ),
        priority=1,
        dedupe_key=dedupe_key,
    )


def _queue_email_change_authorization(
    db: Session,
    *,
    member: Member,
    change_request: MemberContactChange,
    raw_token: str,
) -> None:
    if not member.email:
        return
    frontend_base = settings.FRONTEND_URL.rstrip("/") or settings.BASE_URL.rstrip("/")
    link = f"{frontend_base}/conferma-contatto?token={raw_token}&action=authorize"
    login_note = " L'email di accesso al tuo account personale resta invariata." if member.account_id is not None else ""
    enqueue_email(
        db,
        email_type="member_email_change_authorization",
        to_email=member.email,
        subject="Autorizza la modifica del tuo indirizzo email - ASSONAM",
        payload=build_email_payload(
            text_body=(
                f"È stata richiesta la modifica dell'indirizzo email di contatto per questa associazione.{login_note}\n\n"
                f"Per autorizzarla dalla casella attuale, apri questo link e premi Autorizza: {link}\n\n"
                "La modifica sarà applicata soltanto dopo questa autorizzazione e la conferma "
                "separata inviata al nuovo indirizzo. Il link è monouso e scade tra 24 ore. "
                "Se non hai richiesto tu la modifica, non autorizzare e contatta la tua associazione."
            ),
            html_body=build_system_email_html(
                title="Autorizza la modifica dell’email", eyebrow="Sicurezza account",
                organization_name=resolve_club_display_name(member.organization),
                body=f"È stata richiesta la modifica dell’indirizzo email di contatto per questa associazione.{login_note} Autorizzala dalla casella attuale con il pulsante qui sotto. La modifica sarà applicata soltanto dopo questa autorizzazione e la conferma separata inviata al nuovo indirizzo.",
                cta_url=link, cta_label="Autorizza la modifica",
                footer="Il link è personale, monouso e scade tra 24 ore. Se non hai richiesto tu la modifica, non autorizzare e contatta la tua associazione.",
            ),
            sender=build_sender_payload(mode="association", association=member.organization),
            meta={"member_id": member.id, "contact_change_id": change_request.id},
        ),
        priority=1,
        dedupe_key=(
            f"member-email-change-authorize:{change_request.id}:"
            f"{change_request.authorization_token_hash}"
        ),
    )


@router.get("/api/member/contact-changes")
def list_member_contact_changes(request: Request, db: Session = Depends(get_db)):
    member = get_authenticated_member(request, db)
    if not member:
        raise HTTPException(status_code=401, detail="Not authenticated")
    if expire_stale_requests(db, member_id=member.id):
        db.commit()
    rows = (
        db.query(MemberContactChange)
        .filter(MemberContactChange.member_id == member.id)
        .order_by(MemberContactChange.created_at.desc(), MemberContactChange.id.desc())
        .limit(20)
        .all()
    )
    return {"items": [serialize_contact_change(row) for row in rows]}


@router.post("/api/member/contact-changes")
def request_member_contact_change(
    payload: MemberContactChangeBody,
    request: Request,
    db: Session = Depends(get_db),
):
    member = get_authenticated_member(request, db)
    if not member:
        raise HTTPException(status_code=401, detail="Not authenticated")
    enforce_auth_rate_limit(db, client_ip=get_client_ip(request))
    new_value = payload.new_value
    if payload.field == "email":
        try:
            new_value = str(_EMAIL_ADAPTER.validate_python(new_value))
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="Inserisci un indirizzo email valido") from exc
    try:
        change_request, raw_token, normalized, raw_authorization_token = create_contact_change(
            db,
            member=member,
            field=payload.field,
            new_value=new_value,
            requested_ip_hash=hash_identifier(get_client_ip(request)),
        )
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    _queue_contact_change_confirmation(
        db,
        member=member,
        change_request=change_request,
        raw_token=raw_token,
        normalized_value=normalized,
    )
    if payload.field == "email" and raw_authorization_token:
        _queue_email_change_authorization(
            db,
            member=member,
            change_request=change_request,
            raw_token=raw_authorization_token,
        )
    audit.log_operation(
        db,
        action="member.contact_change_requested",
        category="member",
        entity_type="member_contact_change",
        entity_id=change_request.id,
        actor_member_id=member.id,
        actor_role="member",
        org_id=member.org_id,
        metadata={"field": payload.field},
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()
    db.refresh(change_request)
    return {"ok": True, "request": serialize_contact_change(change_request)}


@router.post("/api/member/contact-changes/{change_id}/resend")
def resend_member_contact_change(
    change_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    member = get_authenticated_member(request, db)
    if not member:
        raise HTTPException(status_code=401, detail="Not authenticated")
    enforce_auth_rate_limit(db, client_ip=get_client_ip(request))
    change_request = (
        db.query(MemberContactChange)
        .filter(
            MemberContactChange.id == change_id,
            MemberContactChange.member_id == member.id,
            MemberContactChange.status.in_(["pending", "expired"]),
        )
        .first()
    )
    if not change_request:
        raise HTTPException(status_code=404, detail="Richiesta non trovata")
    try:
        normalized = decrypt_contact_value(change_request.new_value_encrypted)
    except ValueError as exc:
        raise HTTPException(status_code=410, detail=str(exc)) from exc
    raw_token, raw_authorization_token = rotate_contact_change_token(change_request)
    _queue_contact_change_confirmation(
        db,
        member=member,
        change_request=change_request,
        raw_token=raw_token,
        normalized_value=normalized,
    )
    if change_request.field == "email" and raw_authorization_token:
        _queue_email_change_authorization(
            db,
            member=member,
            change_request=change_request,
            raw_token=raw_authorization_token,
        )
    db.commit()
    return {"ok": True, "request": serialize_contact_change(change_request)}


@router.delete("/api/member/contact-changes/{change_id}")
def cancel_member_contact_change(
    change_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    member = get_authenticated_member(request, db)
    if not member:
        raise HTTPException(status_code=401, detail="Not authenticated")
    change_request = (
        db.query(MemberContactChange)
        .filter(
            MemberContactChange.id == change_id,
            MemberContactChange.member_id == member.id,
            MemberContactChange.status == "pending",
        )
        .first()
    )
    if not change_request:
        raise HTTPException(status_code=404, detail="Richiesta non trovata")
    change_request.status = "cancelled"
    change_request.cancelled_at = utcnow_naive()
    change_request.new_value_encrypted = encrypt_contact_value("")
    change_request.authorization_token_hash = None
    db.commit()
    return {"ok": True}


@router.post("/api/member/contact-changes/authorize")
def authorize_member_email_change(
    payload: MemberContactChangeConfirmBody,
    request: Request,
    db: Session = Depends(get_db),
):
    """Authorize an email change from the member's current mailbox."""

    enforce_auth_rate_limit(db, client_ip=get_client_ip(request))
    now = utcnow_naive()
    token_digest = hash_token(payload.token)
    change_request = (
        db.query(MemberContactChange)
        .filter(
            MemberContactChange.authorization_token_hash == token_digest,
            MemberContactChange.field == "email",
            MemberContactChange.status == "pending",
            MemberContactChange.expires_at > now,
            MemberContactChange.authorized_at.is_(None),
        )
        .first()
    )
    if not change_request:
        raise HTTPException(status_code=410, detail="Link non valido, scaduto o già utilizzato")
    consumed = db.execute(
        update(MemberContactChange)
        .where(
            MemberContactChange.id == change_request.id,
            MemberContactChange.authorization_token_hash == token_digest,
            MemberContactChange.status == "pending",
            MemberContactChange.expires_at > now,
            MemberContactChange.authorized_at.is_(None),
        )
        .values(
            authorized_at=now,
            authorization_token_hash=None,
            updated_at=now,
        )
    )
    if consumed.rowcount != 1:
        db.rollback()
        raise HTTPException(status_code=410, detail="Link già utilizzato")
    audit.log_operation(
        db,
        action="member.email_change_authorized",
        category="member",
        entity_type="member_contact_change",
        entity_id=change_request.id,
        actor_member_id=change_request.member_id,
        actor_role="member_current_email_verification",
        org_id=change_request.org_id,
        metadata={"field": "email"},
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()
    return {"ok": True, "field": "email", "stage": "authorized"}


@router.post("/api/member/contact-changes/confirm")
def confirm_member_contact_change(
    payload: MemberContactChangeConfirmBody,
    request: Request,
    db: Session = Depends(get_db),
):
    enforce_auth_rate_limit(db, client_ip=get_client_ip(request))
    now = utcnow_naive()
    token_digest = hash_token(payload.token)
    change_request = (
        db.query(MemberContactChange)
        .filter(
            MemberContactChange.token_hash == token_digest,
            MemberContactChange.status == "pending",
            MemberContactChange.expires_at > now,
        )
        .first()
    )
    if not change_request:
        raise HTTPException(status_code=410, detail="Link non valido, scaduto o già utilizzato")
    member = db.query(Member).filter(Member.id == change_request.member_id).first()
    if not member or member.deleted_at is not None:
        raise HTTPException(status_code=410, detail="Account non disponibile")
    if change_request.field == "email" and change_request.authorized_at is None:
        raise HTTPException(
            status_code=409,
            detail="Autorizza prima la modifica dal link inviato al vecchio indirizzo email",
        )
    try:
        new_value = decrypt_contact_value(change_request.new_value_encrypted)
    except ValueError as exc:
        raise HTTPException(status_code=410, detail=str(exc)) from exc

    if change_request.field == "email":
        if email_in_use_for_membership(
            db,
            member=member,
            normalized_email=new_value.lower(),
        ):
            raise HTTPException(status_code=409, detail="L'indirizzo email non è più disponibile")

    confirmation_conditions = [
        MemberContactChange.id == change_request.id,
        MemberContactChange.status == "pending",
        MemberContactChange.expires_at > now,
    ]
    if change_request.field == "email":
        confirmation_conditions.append(MemberContactChange.authorized_at.isnot(None))
    consumed = db.execute(
        update(MemberContactChange)
        .where(*confirmation_conditions)
        .values(
            status="confirmed",
            confirmed_at=now,
            updated_at=now,
            # Dopo l'uso resta soltanto la prova minimizzata dell'operazione.
            new_value_encrypted=encrypt_contact_value(""),
            authorization_token_hash=None,
        )
    )
    if consumed.rowcount != 1:
        db.rollback()
        raise HTTPException(status_code=410, detail="Link già utilizzato")

    old_email = member.email
    setattr(member, change_request.field, new_value)
    audit.log_operation(
        db,
        action="member.contact_change_confirmed",
        category="member",
        entity_type="member_contact_change",
        entity_id=change_request.id,
        actor_member_id=member.id,
        actor_role="member_email_verification",
        org_id=member.org_id,
        metadata={"field": change_request.field},
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    if change_request.field == "email" and old_email:
        member.email = old_email
        _queue_email_change_security_notice(
            db,
            member=member,
            subject="Indirizzo email modificato - ASSONAM",
            body=(
                "L'indirizzo email di contatto per questa associazione è stato modificato. "
                + ("L'email di accesso al tuo account personale resta invariata. " if member.account_id is not None else "") +
                "Se non riconosci questa operazione, contatta immediatamente la tua associazione."
            ),
            dedupe_key=f"member-email-change-confirmed:{change_request.id}",
        )
        member.email = new_value
    db.commit()
    return {"ok": True, "field": change_request.field}


@router.get("/api/me/wallet/apple/pass")
@router.head("/api/me/wallet/apple/pass", include_in_schema=False)
def download_my_apple_wallet_pass(request: Request, db: Session = Depends(get_db)):
    member = resolve_member_session(request, db)
    if not member:
        raise HTTPException(status_code=401, detail="Accedi alla tua area riservata.", headers=APPLE_WALLET_RESPONSE_HEADERS)
    if member.card_no is None or member.card_year is None:
        raise HTTPException(status_code=404, detail="Tessera non trovata.", headers=APPLE_WALLET_RESPONSE_HEADERS)
    return apple_wallet_pass_response(
        db,
        qr_token=apple_wallet_member_qr_token(member),
        backend_base_url=(settings.BASE_URL or str(request.base_url)),
        head=request.method == "HEAD",
    )


@router.post("/api/me/wallet/google/save-link")
def create_google_wallet_save_link(request: Request, db: Session = Depends(get_db)):
    member = get_current_member(request, db)
    if not member:
        raise HTTPException(status_code=401, detail="Not authenticated")
    result = prepare_google_wallet_link(db, member)
    return {"url": result.url, "classId": result.class_id, "objectId": result.object_id}


@router.post("/api/member/documents")
async def upload_member_document(
    request: Request,
    doc_type: Literal["identity", "fiscal_code"] = Form(...),
    document: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    def preflight():
        member = get_current_member(request, db)
        if not member:
            raise HTTPException(status_code=401, detail="Not authenticated")
        snapshot = member.id, member.org_id, member.auth_version
        db.rollback()
        return snapshot

    member_id, org_id, auth_version = await run_in_threadpool(preflight)
    staged = await stage_member_document(document, member_id=member_id, org_id=org_id, doc_type=doc_type)
    return await run_in_threadpool(store_member_document, request, db, staged,
        member_id=member_id, expected_auth_version=auth_version)


@router.post("/api/member/documents/{doc_id}/resubmit")
async def resubmit_document(
    request: Request,
    doc_id: int,
    document: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    def preflight():
        member = get_current_member(request, db)
        if not member:
            raise HTTPException(status_code=401, detail="Not authenticated")
        doc = db.query(MemberDocument).filter(MemberDocument.id == doc_id, MemberDocument.member_id == member.id).first()
        if doc is None:
            raise HTTPException(status_code=404, detail="Document not found")
        if doc.status != DocStatus.REJECTED.value:
            raise HTTPException(status_code=400, detail="Il documento può essere reinviato solo se rigettato.")
        snapshot = member.id, member.org_id, member.auth_version, doc.doc_type
        db.rollback()
        return snapshot

    member_id, org_id, auth_version, doc_type = await run_in_threadpool(preflight)
    staged = await stage_member_document(document, member_id=member_id, org_id=org_id, doc_type=doc_type)
    return await run_in_threadpool(store_member_document, request, db, staged,
        member_id=member_id, expected_auth_version=auth_version, replace_document_id=doc_id)


@router.post("/api/member/document-correction/session")
def create_document_correction_session(
    body: DocumentCorrectionSessionBody,
    request: Request,
    db: Session = Depends(get_db),
):
    enforce_auth_rate_limit(db, client_ip=get_client_ip(request))
    context = establish_document_correction_session(request, db, body.token)
    return serialize_document_correction_context(context)


@router.get("/api/member/document-correction")
def get_document_correction(
    request: Request,
    db: Session = Depends(get_db),
):
    context = get_document_correction_context(request, db)
    return serialize_document_correction_context(context)


@router.post("/api/member/document-correction/documents/{doc_id}/resubmit")
async def resubmit_document_from_correction_session(
    request: Request,
    doc_id: int,
    document: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    def preflight():
        context = get_document_correction_context(request, db, document_id=doc_id)
        snapshot = context.member.id, context.member.org_id, context.document.doc_type
        db.rollback()
        return snapshot

    member_id, org_id, doc_type = await run_in_threadpool(preflight)
    staged = await stage_member_document(document, member_id=member_id, org_id=org_id, doc_type=doc_type)
    result = await run_in_threadpool(store_member_document, request, db, staged,
        member_id=member_id, replace_document_id=doc_id, limited_correction=True)
    clear_document_correction_session(request, doc_id)
    return result


@router.get("/api/member/documents")
def list_member_documents(
    request: Request,
    db: Session = Depends(get_db),
):
    member = get_current_member(request, db)
    if not member:
        raise HTTPException(status_code=401, detail="Not authenticated")

    docs = (
        db.query(MemberDocument)
        .filter(MemberDocument.member_id == member.id)
        .order_by(MemberDocument.uploaded_at.desc(), MemberDocument.id.desc())
        .all()
    )

    latest = latest_member_documents(db, member.id)
    return {
        "allowed_types": list(MEMBER_DOCUMENT_TYPES),
        "required_types": ["identity"] if member.organization.require_membership_document else [],
        "uploadable_types": [doc_type for doc_type in MEMBER_DOCUMENT_TYPES
            if doc_type not in latest or latest[doc_type].status == DocStatus.REJECTED.value],
        "items": [
            {
                "id": d.id,
                "type": d.doc_type,
                "filename": d.original_filename,
                "mime_type": d.mime_type,
                "size_bytes": d.size_bytes,
                "uploaded_at": d.uploaded_at.isoformat() if d.uploaded_at else None,
                "status": d.status,
                "rejection_note": d.rejection_note,
                "reviewed_at": d.reviewed_at.isoformat() if d.reviewed_at else None,
                "replaces_document_id": d.replaces_document_id,
                "download_url": f"/member/download/{d.id}",
            }
            for d in docs
        ],
    }


# ── JSON API ──────────────────────────────────────────────────────

@router.get("/api/member/bookings")
def list_member_bookings(
    request: Request,
    db: Session = Depends(get_db),
):
    member = get_current_member(request, db)
    if not member:
        raise HTTPException(status_code=401, detail="Not authenticated")

    bookings = (
        db.query(Booking)
        .options(
            joinedload(Booking.form),
            joinedload(Booking.events),
            joinedload(Booking.room),
            joinedload(Booking.table),
        )
        .filter(
            Booking.member_id == member.id,
            Booking.association_id == member.org_id,
        )
        .order_by(
            Booking.booking_date.desc().nulls_last(),
            Booking.booking_time.desc().nulls_last(),
            Booking.created_at.desc(),
            Booking.id.desc(),
        )
        .limit(50)
        .all()
    )
    org = db.query(Organization).filter(Organization.id == member.org_id).first()
    today = datetime.now(ZoneInfo("Europe/Rome")).date()
    available_forms = (
        db.query(FormModel)
        .filter(
            FormModel.association_id == member.org_id,
            FormModel.is_active.is_(True),
            (FormModel.member_booking_visibility == "permanent") | (
                (FormModel.member_booking_visibility == "until") &
                (FormModel.member_booking_visible_until >= today)
            ),
            (FormModel.create_booking.is_(True)) | (FormModel.booking_enabled.is_(True)) | (FormModel.form_type == "booking"),
            (FormModel.booking_event_date.is_(None)) | (FormModel.booking_event_date >= today),
        )
        .order_by(FormModel.id.desc())
        .all()
    )
    if not org or org.deleted_at is not None or not org.is_active or not org.communications_enabled:
        available_forms = []
    org_slug = org.slug if org else None
    return {
        "items": [serialize_member_booking(booking) for booking in bookings],
        "available_forms": [
            {
                "id": form_item.id,
                "title": form_item.title,
                "description": form_item.description,
                "public_slug": form_item.public_slug,
                "org_slug": org_slug,
            }
            for form_item in available_forms
        ],
    }


class Cancellation(BaseModel):
    confirm: Literal[True]
    revision: str = Field(max_length=40)


@router.post("/api/member/bookings/{booking_id}/cancel")
def cancel_booking(booking_id: int, body: Cancellation, request: Request, db: Session = Depends(get_db)):
    member = get_current_member(request, db)
    if not member:
        raise HTTPException(401, "Accedi all’area socio")
    if not member.organization or not member.organization.is_active or member.organization.deleted_at:
        raise HTTPException(403, "Associazione non attiva.")
    booking = cancel_member_booking(db, booking_id, member.id, member.org_id, body.revision)
    result = serialize_member_booking(booking)
    db.commit()
    return {"booking": result}


@router.post("/api/member/bookings/{booking_id}/note")
def submit_member_booking_note(
    booking_id: int,
    body: MemberBookingNoteBody,
    request: Request,
    db: Session = Depends(get_db),
):
    member = get_current_member(request, db)
    if not member:
        raise HTTPException(status_code=401, detail="Not authenticated")

    booking = (
        db.query(Booking)
        .options(
            joinedload(Booking.form),
            joinedload(Booking.organization),
            joinedload(Booking.events),
            joinedload(Booking.room),
            joinedload(Booking.table),
        )
        .filter(
            Booking.id == booking_id,
            Booking.member_id == member.id,
            Booking.association_id == member.org_id,
        )
        .first()
    )
    if booking is None:
        raise HTTPException(status_code=404, detail="Prenotazione non trovata.")

    submit_booking_customer_note(
        db,
        booking=booking,
        note=body.note,
        source="member_area",
        event_type="customer_note_from_member_area",
    )
    db.commit()
    db.refresh(booking)
    return {"booking": serialize_member_booking(booking)}


def _preferred_login_member(db: Session, member: Member) -> Member:
    if member.account_id is None or member.account is None or member.account.preferred_member_id is None:
        return member
    preferred = db.query(Member).filter(Member.id == member.account.preferred_member_id,
                                        Member.account_id == member.account_id, Member.deleted_at.is_(None)).first()
    return preferred if can_access_member_account(preferred) else member


def _personal_login_signer() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(
        settings.SECRET_KEY, salt="assonam-personal-mailbox-login-v1",
        signer_kwargs={"digest_method": sha256},
    )


def _enqueue_personal_login(request: Request, db: Session, member: Member, email: str, now: datetime) -> None:
    raw_token, _ = issue_member_auth_token(
        db, member=member, purpose=TokenType.LOGIN_MAGIC_LINK,
        expires_at=now + timedelta(minutes=settings.LOGIN_TOKEN_EXPIRE_MINUTES),
        recipient_email=email,
    )
    token = _personal_login_signer().dumps({"token": raw_token, "email": email})
    frontend_base = settings.FRONTEND_URL.rstrip("/") or str(request.base_url).rstrip("/")
    link = f"{frontend_base}/auth/verify?token=personal.{token}&role=member"
    enqueue_email(
        db,
        email_type="member_magic_link",
        to_email=email,
        subject="Accesso Area Riservata - ASSONAM",
        payload=build_email_payload(
            text_body=(
                f"Apri il link per accedere e riunire le iscrizioni collegate a questo indirizzo: {link}\n\n"
                f"Il link scade tra {settings.LOGIN_TOKEN_EXPIRE_MINUTES} minuti."
            ),
            html_body=build_member_access_email_html(member, link, purpose="personal"),
            sender=build_sender_payload(mode="association", association=member.organization),
            meta={"member_id": member.id, "token_purpose": TokenType.LOGIN_MAGIC_LINK.value},
        ),
        priority=1,
    )


@router.post("/api/auth/login")
def api_auth_login(request: Request, email: str = Form(...), password: str = Form(default=""), db: Session = Depends(get_db)):
    """
    Password login and magic-link requests are separate choices.
    Unknown emails get the same response as a bad password or a link request.
    """
    enforce_auth_rate_limit(db, client_ip=get_client_ip(request))

    email_norm = email.strip().lower()
    now = utcnow_naive()
    if password:
        lock_member_login_email(db, email_norm)
    matching_members = (
        db.query(Member)
        .outerjoin(MemberAccount, Member.account_id == MemberAccount.id)
        .filter(or_(func.lower(MemberAccount.email) == email_norm, and_(Member.account_id.is_(None), func.lower(Member.email) == email_norm)))
        .order_by(Member.id.desc())
        .all()
    )

    member = next(
        (candidate for candidate in matching_members if can_access_member_account(candidate)),
        None,
    )
    if member is None and matching_members:
        inactive_reason = get_member_inactive_reason(matching_members[0], now=now)
        logger.info(
            "Blocked login for non-active member email_hash=%s reason=%s",
            _hash_email_for_log(email_norm),
            inactive_reason,
        )
        raise HTTPException(status_code=403, detail=_ACCOUNT_NOT_ACTIVE_DETAIL)

    if password:
        proved = next((candidate for candidate in matching_members if can_access_member_account(candidate) and verify_member_password(candidate, password)), None)
        if proved is None:
            raise HTTPException(status_code=401, detail="Password errata.")
        proved = _preferred_login_member(db, proved)
        establish_member_session(request, proved)
        db.commit()
        audit.member_verified(member_id=proved.id, ip=get_client_ip(request))
        return {"status": "ok", "message": "Login successful.", "authenticated": True}

    if member:
        member = next((
            candidate for candidate in matching_members
            if candidate.account_id is not None and candidate.account and candidate.account.password_hash
            and can_access_member_account(candidate)
        ), member)
        _enqueue_personal_login(request, db, _preferred_login_member(db, member), email_norm, now)
        db.commit()

    audit.member_magic_link_requested(email=email, ip=get_client_ip(request))
    return {"status": "ok", "message": "If an account exists, a magic link has been sent."}


@router.post("/api/auth/password-reset/request")
def api_auth_password_reset_request(
    request: Request,
    email: str = Form(...),
    db: Session = Depends(get_db),
):
    """Request a one-time password reset link for active member accounts only."""
    enforce_auth_rate_limit(db, client_ip=get_client_ip(request))

    email_norm = email.strip().lower()
    now = utcnow_naive()
    matching_members = (
        db.query(Member)
        .outerjoin(MemberAccount, Member.account_id == MemberAccount.id)
        .filter(or_(func.lower(MemberAccount.email) == email_norm, and_(Member.account_id.is_(None), func.lower(Member.email) == email_norm)))
        .order_by(Member.id.desc())
        .all()
    )
    member = next(
        (candidate for candidate in matching_members if can_access_member_account(candidate)),
        None,
    )

    if member:
        _enqueue_member_password_reset(request, db, member, now=now)
        db.commit()

    return {"status": "ok", "message": _PASSWORD_RESET_GENERIC_MESSAGE}


@router.post("/api/auth/password-reset/confirm")
def api_auth_password_reset_confirm(
    request: Request,
    token: str = Form(...),
    new_password: str = Form(...),
    confirm_password: str = Form(...),
    db: Session = Depends(get_db),
):
    """Consume a one-time password reset token and update the member password."""
    enforce_auth_rate_limit(db, client_ip=get_client_ip(request))

    if len(new_password) < MIN_MEMBER_PASSWORD_LENGTH:
        raise HTTPException(status_code=400, detail=f"La password deve avere almeno {MIN_MEMBER_PASSWORD_LENGTH} caratteri.")
    if new_password != confirm_password:
        raise HTTPException(status_code=400, detail="Le password non coincidono.")

    now = utcnow_naive()
    member = consume_member_auth_token(
        db, raw_token=token, purpose=TokenType.PASSWORD_RESET, now=now
    )
    if not member or not can_access_member_account(member):
        db.rollback()
        raise HTTPException(status_code=400, detail="Link non valido o scaduto.")

    replace_member_password(
        db,
        member_id=member.id,
        expected_version=member.auth_version,
        password_hash=get_password_hash(new_password),
        now=now,
    )
    db.commit()
    clear_member_session(request)
    return {"status": "ok", "message": "Password aggiornata. Ora puoi accedere con la nuova password."}


@router.post("/api/auth/register")
def api_auth_register(
    request: Request,
    email: str = Form(...),
    password: str = Form(default=""),
    first_name: str = Form(...),
    last_name: str = Form(...),
    phone: str = Form(default=""),
    fiscal_code: str = Form(default=""),
    payment_method: str = Form(default=""),
    org_slug: str = Form(default=""),
    db: Session = Depends(get_db),
):
    """
    Register a new member with password auth.
    Requires a valid org_slug — public registration without an organization is disabled.
    """
    from fastapi import HTTPException

    enforce_auth_rate_limit(db, client_ip=get_client_ip(request))

    # Registration requires a valid organization
    if not org_slug:
        raise HTTPException(status_code=404, detail="Not found")

    org = db.query(Organization).filter(Organization.slug == org_slug).first()
    if not org:
        raise HTTPException(status_code=404, detail="Not found")

    if password and len(password) < MIN_MEMBER_PASSWORD_LENGTH:
        raise HTTPException(status_code=400, detail=f"La password deve avere almeno {MIN_MEMBER_PASSWORD_LENGTH} caratteri.")

    normalized_payment_method = _normalize_payment_method(payment_method)
    email_norm = email.strip().lower()
    _, same_email_members = lock_same_email_members(db, email_norm)

    # This is the second, transparent wizard step. Public profile fields are
    # never sufficient proof to create or claim a member account.
    existing = (
        db.query(Member)
        .filter(
            Member.org_id == org.id,
            func.lower(Member.email) == email_norm,
            Member.deleted_at.is_(None),
        )
        .order_by(Member.id.desc())
        .first()
    )
    if existing:
        now = utcnow_naive()
        continuation = _peek_registration_continuation(
            request,
            member_id=existing.id,
        )
        if continuation is not None:
            other_memberships = [
                candidate for candidate in same_email_members
                if candidate.id != existing.id and candidate.deleted_at is None
            ]
            proved_member = consume_member_auth_token(
                db,
                raw_token=continuation,
                purpose=TokenType.REGISTRATION_CONTINUATION,
                member_id=existing.id,
                now=now,
            )
            if proved_member is not None:
                existing = proved_member
                session_account = resolve_account_session(request, db)
                proved_account_member = next((
                    candidate for candidate in other_memberships
                    if (session_account is not None and candidate.account_id == session_account.id)
                    or verify_member_password(candidate, password)
                ), None)
                if existing.account_id is None and proved_account_member is not None:
                    account = ensure_member_account(db, proved_account_member)
                    existing = link_member_to_account(db, account=account, member=existing, trusted=True)
                elif password and not other_memberships and (
                    existing.account_id is None or getattr(existing, "_account_auth_proved", False)
                ):
                    existing = replace_member_password(
                        db, member_id=existing.id, expected_version=existing.auth_version,
                        password_hash=get_password_hash(password), now=now,
                        expected_account_version=existing.account.auth_version if existing.account else None,
                    )
                    ensure_member_account(db, existing)
                elif existing.account_id is None or proved_account_member is None:
                    destination = next(
                        (candidate for candidate in other_memberships if can_access_member_account(candidate)),
                        other_memberships[0] if other_memberships else existing,
                    )
                    _enqueue_personal_login(request, db, destination, email_norm, now)
                    db.commit()
                    _remove_registration_continuation(request, member_id=existing.id, expected_token=continuation)
                    return {
                        "status": "ok",
                        "message": "Controlla l’email per accedere e collegare l’iscrizione.",
                        "authenticated": False,
                        "email_confirmation_required": True,
                    }
                if not existing.signup_source:
                    existing.signup_source = SignupSource.ASSONAM_FORM.value
                if normalized_payment_method is not None:
                    existing.payment_method = normalized_payment_method
                login_member = existing if is_member_active(existing, now=now) else proved_account_member
                authenticate = can_access_member_account(login_member)
                if authenticate:
                    establish_member_session(request, login_member)
                db.commit()
                _remove_registration_continuation(
                    request,
                    member_id=existing.id,
                    expected_token=continuation,
                )

                if authenticate:
                    audit.member_verified(
                        member_id=existing.id,
                        ip=get_client_ip(request),
                    )
                    return {
                        "status": "ok",
                        "message": "Account attivato.",
                        "authenticated": True,
                    }
                return {
                    "status": "ok",
                    "message": "Registrazione ricevuta.",
                    "authenticated": False,
                }
            db.rollback()

        # A pre-existing account without an unconsumed internal proof is never
        # modified. Active members receive the standard non-enumerating reset.
        if is_member_active(existing, now=now):
            _enqueue_member_password_reset(request, db, existing, now=now)
            db.commit()
        return {
            "status": "ok",
            "message": "Registrazione ricevuta.",
            "authenticated": False,
        }
    return {
        "status": "ok",
        "message": "Registrazione ricevuta.",
        "authenticated": False,
    }


@router.post("/api/auth/logout")
def api_auth_logout(request: Request):
    request.session.clear()
    return {"status": "ok"}


@router.post("/api/auth/change-password")
def api_auth_change_password(
    request: Request,
    new_password: str = Form(...),
    db: Session = Depends(get_db),
):
    """Set or change password for the authenticated member."""
    member = get_authenticated_member(request, db)
    if not member:
        raise HTTPException(status_code=401, detail="Not authenticated")
    if member.account_id is not None and resolve_account_session(request, db) is None:
        raise HTTPException(status_code=401, detail="Accedi al tuo account personale per cambiare la password.")
    if len(new_password) < MIN_MEMBER_PASSWORD_LENGTH:
        raise HTTPException(status_code=400, detail=f"La password deve avere almeno {MIN_MEMBER_PASSWORD_LENGTH} caratteri.")
    # Capture the authenticated epoch before acquiring the credential-write
    # lock: a concurrent reset must not upgrade this old request's authority.
    expected_version = request.session.get("member_auth_version")
    member = replace_member_password(
        db,
        member_id=member.id,
        expected_version=expected_version,
        password_hash=get_password_hash(new_password),
        expected_account_version=request.session.get("member_account_auth_version"),
    )
    establish_member_session(request, member)
    db.commit()
    return {"status": "ok", "message": "Password aggiornata."}


@router.get("/api/auth/me")
def api_auth_me(request: Request, db: Session = Depends(get_db)):
    member = get_authenticated_member(request, db)
    if not member:
        raise HTTPException(status_code=401, detail="Not authenticated")
    if member.account_id is None and request.session.get("member_account_scope") != "membership":
        establish_member_session(request, member)
        db.commit()
    if member.card_no is not None and member.card_year is None:
        # Preserve the existing selected-card legacy backfill: without the
        # persisted year the public verifier cannot match its generated QR.
        member.card_year = member.joined_at.year if member.joined_at else utcnow_naive().year
        db.commit()

    result = _serialize_member_profile(request, member)
    account = resolve_account_session(request, db)
    result["account"] = {"id": account.id, "email": account.email} if account else None
    return result


@router.get("/api/member/cards")
def list_my_cards(request: Request, db: Session = Depends(get_db)):
    member = resolve_member_session(request, db)
    if member is not None and member.account_id is None and request.session.get("member_account_scope") != "membership":
        establish_member_session(request, member)
        db.commit()
    account = resolve_account_session(request, db)
    if account is not None:
        members = db.query(Member).filter(Member.account_id == account.id, Member.deleted_at.is_(None)).options(joinedload(Member.organization)).order_by(Member.id).all()
    elif member is not None:
        # An association-scoped proof cannot enumerate the personal account.
        members = [member]
    else:
        raise HTTPException(status_code=401, detail="Accedi alla tua area riservata.")
    items = []
    for item in members:
        profile = _serialize_member_profile(request, item)
        profile.pop("account", None)
        profile["can_select"] = bool(
            item.organization and item.organization.is_active
            and item.organization.deleted_at is None and can_access_member_account(item)
        )
        items.append(profile)
    return {"account": {"id": account.id, "email": account.email} if account else None,
            "selected_member_id": member.id if member else None, "items": items}


@router.post("/api/member/cards/{member_id}/select")
def select_my_card(member_id: int, request: Request, db: Session = Depends(get_db)):
    account = resolve_account_session(request, db)
    if account is None:
        raise HTTPException(status_code=401, detail="Accedi al tuo account personale.")
    expected_version = request.session.get("member_account_auth_version")
    account = lock_account(db, account.id)
    if account is None or account.auth_version != expected_version:
        raise HTTPException(status_code=401, detail="Sessione scaduta. Accedi nuovamente.")
    member = db.query(Member).filter(Member.id == member_id, Member.account_id == account.id, Member.deleted_at.is_(None)).populate_existing().with_for_update().first()
    if member is None:
        raise HTTPException(status_code=404, detail="Tessera non disponibile.")
    if member.organization is None or not member.organization.is_active or member.organization.deleted_at is not None:
        raise HTTPException(status_code=403, detail="Questa associazione è inattiva.")
    if not can_access_member_account(member):
        raise HTTPException(status_code=403, detail="Questa iscrizione non è ancora disponibile per l'accesso.")
    account.preferred_member_id = member.id
    establish_member_session(request, member)
    audit.log_operation(db, action="member.card_selected", entity_type="member", entity_id=member.id,
                        actor_member_id=member.id, actor_role="member", org_id=member.org_id,
                        metadata={"account_id": account.id}, ip=get_client_ip(request))
    db.commit()
    return {"status": "ok", "member_id": member.id}


@router.post("/api/member/cards/link")
def link_my_card(payload: MemberCardLinkBody, request: Request, db: Session = Depends(get_db)):
    enforce_auth_rate_limit(db, client_ip=get_client_ip(request))
    current = resolve_member_session(request, db)
    account = resolve_account_session(request, db)
    if account is None:
        raise HTTPException(status_code=401, detail="Accedi al tuo account personale.")
    raw_number = str(payload.card_number).strip()
    if not raw_number.isascii() or not raw_number.isdigit() or len(raw_number) > 12:
        raise HTTPException(status_code=400, detail="Non è stato possibile verificare la tessera con i dati indicati.")
    target = db.query(Member).join(Organization, Member.org_id == Organization.id).filter(
        Organization.slug == payload.org_slug.strip(), Member.card_no == int(raw_number),
        Organization.is_active.is_(True), Organization.deleted_at.is_(None),
        Member.card_namespace == DIGITAL_CARD_NAMESPACE, Member.deleted_at.is_(None)).first()
    if target is None:
        raise HTTPException(status_code=400, detail="Non è stato possibile verificare la tessera con i dati indicati.")
    already_linked = target.account_id == account.id
    target = link_member_to_account(db, account=account, member=target, password=payload.password,
                                    expected_account_version=request.session.get("member_account_auth_version"))
    if current is None:
        current = target
    current._account_auth_proved = True
    establish_member_session(request, current)
    if not already_linked:
        audit.log_operation(db, action="member.card_linked", entity_type="member", entity_id=target.id,
                            actor_member_id=current.id, actor_role="member", org_id=target.org_id,
                            metadata={"account_id": account.id, "proof": "password"}, ip=get_client_ip(request))
    db.commit()
    return {"status": "ok", "member_id": target.id}


def _card_link_signer() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(
        settings.SECRET_KEY, salt="assonam-member-card-email-link-v1",
        signer_kwargs={"digest_method": sha256},
    )


def _card_link_identity(member: Member) -> dict:
    return {
        "member": member.id,
        "member_version": member.auth_version,
        "previous_account": member.account_id,
        "previous_account_version": member.account.auth_version if member.account else None,
        "org": member.org_id,
        "number": member.card_no,
        "year": member.card_year,
        "email": hash_token((member.email or "").strip().lower()),
    }


@router.post("/api/member/cards/link/email")
def request_my_card_link(payload: MemberCardEmailLinkBody, request: Request, db: Session = Depends(get_db)):
    enforce_auth_rate_limit(db, client_ip=get_client_ip(request))
    account = resolve_account_session(request, db)
    if account is None:
        raise HTTPException(status_code=401, detail="Accedi al tuo account personale.")
    email = str(payload.email).strip().lower()
    targets = db.query(Member).join(Organization, Member.org_id == Organization.id).filter(
        Organization.slug == payload.org_slug.strip(),
        Organization.is_active.is_(True), Organization.deleted_at.is_(None),
        Member.card_no == int(payload.card_number),
        Member.card_namespace == DIGITAL_CARD_NAMESPACE, Member.deleted_at.is_(None),
        func.lower(func.trim(Member.email)) == email,
    ).limit(2).all()
    if len(targets) != 1 or targets[0].account_id == account.id:
        return {"status": "ok"}

    member = targets[0]
    token = _card_link_signer().dumps({
        "account": account.id, "account_version": account.auth_version,
        "card": _card_link_identity(member),
    })
    frontend_base = settings.FRONTEND_URL.rstrip("/") or settings.BASE_URL.rstrip("/")
    link = f"{frontend_base}/dashboard/tessere#collega={token}"
    footer = "Il link scade tra 30 minuti. Se non hai richiesto il collegamento, ignora questa email."
    enqueue_email(
        db, email_type="member_card_link_confirmation", to_email=member.email,
        subject="Conferma il collegamento della tessera - ASSO.N.A.M.",
        payload=build_email_payload(
            text_body=f"Apri il link e conferma dal tuo account personale: {link}\n\n{footer}",
            html_body=build_system_email_html(
                title="Conferma il collegamento della tessera", eyebrow="Area socio",
                organization_name=resolve_club_display_name(member.organization),
                body="Apri il link e conferma dal tuo account personale per aggiungere la tessera a Le mie tessere.",
                cta_url=link, cta_label="Apri conferma", footer=footer,
            ),
            sender=build_sender_payload(mode="association", association=member.organization),
            meta={"member_id": member.id},
        ),
        priority=1,
        dedupe_key=f"member-card-link:{account.id}:{member.id}:{int(datetime.now().timestamp()) // 300}",
    )
    db.commit()
    return {"status": "ok"}


@router.post("/api/member/cards/link/confirm")
def confirm_my_card_link(payload: MemberCardEmailConfirmBody, request: Request, db: Session = Depends(get_db)):
    enforce_auth_rate_limit(db, client_ip=get_client_ip(request))
    current = resolve_member_session(request, db)
    account = resolve_account_session(request, db)
    if account is None:
        raise HTTPException(status_code=401, detail="Accedi al tuo account personale.")
    try:
        proof = _card_link_signer().loads(payload.token, max_age=30 * 60)
    except BadData as exc:
        raise HTTPException(status_code=400, detail="Link non valido o scaduto. Richiedine uno nuovo.") from exc
    if proof["account"] != account.id:
        raise HTTPException(status_code=403, detail="Accedi con l'account che ha richiesto il collegamento.")
    if proof["account_version"] != account.auth_version:
        raise HTTPException(status_code=400, detail="Link già usato o scaduto. Richiedine uno nuovo.")

    target = db.get(Member, proof["card"]["member"])
    if target is None:
        raise HTTPException(status_code=400, detail="Tessera non disponibile.")

    def valid_proof(member: Member) -> bool:
        return (
            _card_link_identity(member) == proof["card"]
            and member.card_namespace == DIGITAL_CARD_NAMESPACE
            and member.organization is not None
            and member.organization.is_active
            and member.organization.deleted_at is None
        )

    target = link_member_to_account(
        db, account=account, member=target,
        expected_account_version=proof["account_version"], verify_email_proof=valid_proof,
    )
    current = current or target
    current._account_auth_proved = True
    establish_member_session(request, current)
    audit.log_operation(
        db, action="member.card_linked", entity_type="member", entity_id=target.id,
        actor_member_id=current.id, actor_role="member", org_id=target.org_id,
        metadata={"account_id": account.id, "proof": "email"}, ip=get_client_ip(request)),
    db.commit()
    return {"status": "ok", "member_id": target.id}


def _serialize_member_profile(request: Request, member: Member) -> dict:

    org = member.organization
    status_raw = member.status.value if isinstance(member.status, MemberStatus) else (str(member.status) if member.status is not None else "")
    card_year = member.card_year

    if member.card_no is not None and card_year is None:
        # A display fallback must not rewrite historical cards during listing.
        card_year = member.joined_at.year if member.joined_at else utcnow_naive().year

    backend_base = settings.BASE_URL.rstrip("/") if settings.BASE_URL else str(request.base_url).rstrip("/")
    verification_url = None
    if member.card_no is not None and card_year is not None:
        token = build_card_verification_token(
            member_id=member.id,
            org_id=member.org_id,
            card_number=member.card_no,
            card_year=card_year,
            card_namespace=card_namespace(member),
        )
        verification_url = f"{backend_base}/api/cards/verify/{token}"

    card_status = (
        "attiva"
        if org and org.is_active and org.deleted_at is None and is_card_active(member, now=utcnow_naive())
        else "non_attiva"
    )
    organization_club_display_name = resolve_club_display_name(org) if org else None
    organization_card_logo_url = resolve_card_logo_url(org, base_url=backend_base) if org else None
    membership_type = resolve_member_membership_type(member)
    valid_until = membership_datetime_iso(resolve_member_valid_until(member))
    design_variant = resolve_card_design_variant(member, org)

    return {
        "id": member.id,
        "first_name": member.first_name,
        "last_name": member.last_name,
        "email": member.email,
        "phone": member.phone,
        "fiscal_code": member.fiscal_code,
        "payment_method": _serialize_payment_method(member.payment_method),
        "status": status_raw,
        "card_no": member.card_no,
        "card_number_label": card_number_label(member),
        "card_namespace": card_namespace(member),
        "card_status": card_status,
        "card_year": card_year,
        "card_design_variant": design_variant,
        "membership_type": membership_type,
        "membership_type_label": membership_type_label(membership_type),
        "valid_until": valid_until,
        "card_verification_url": verification_url,
        "apple_wallet_available": apple_wallet_available_for_member(member),
        "card": {
            "number": member.card_no,
            "number_label": card_number_label(member),
            "card_namespace": card_namespace(member),
            "status": card_status,
            "year": card_year,
            "card_design_variant": design_variant,
            "verification_url": verification_url,
            "valid_until": valid_until,
        },
        "joined_at": member.joined_at.isoformat() if member.joined_at else None,
        "organization": {
            "id": org.id,
            "name": org.name,
            "slug": org.slug,
            "club_display_name": organization_club_display_name,
            "card_logo_url": organization_card_logo_url,
        } if org else None,
    }


@router.get("/api/auth/whoami")
def api_auth_whoami(request: Request, db: Session = Depends(get_db)):
    """Unified session check. Returns authenticated role and redirect target."""
    # 1. Super admin (highest priority)
    try:
        resolve_super_admin_session(request, db)
    except HTTPException:
        pass
    else:
        return {"authenticated": True, "role": "super_admin", "redirect_to": "/super-admin/org-admins"}

    # 2. Org admin
    admin = get_current_org_admin_from_request(request, db)
    if admin:
        return {"authenticated": True, "role": "org_admin", "redirect_to": "/org-admin"}

    # 3. Member
    member = get_authenticated_member(request, db)
    if member:
        return {"authenticated": True, "role": "member", "redirect_to": "/dashboard"}

    return {"authenticated": False}
