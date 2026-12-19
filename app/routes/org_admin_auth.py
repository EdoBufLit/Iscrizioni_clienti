import re
import secrets
from datetime import datetime, timedelta
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Form, HTTPException, Query, Request
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy import and_, func
from sqlalchemy.orm import Session

from app import audit
from app.config import settings
from app.db import get_db
from app.log_redaction import hash_identifier, redact_url
from app.middleware import get_client_ip
from app.models import (
    AdminMfaFactor,
    AdminRole,
    AdminUser,
    OrgAdminSession,
    OrgAdminToken,
)
from app.routes.org_admin_shared import (
    logger,
)
from app.services import org_admin_mfa_enrollment
from app.services.email_outbox import build_email_payload, enqueue_email
from app.services.org_admin_navigation import safe_org_admin_next
from app.services.org_admin_sessions import (
    clear_org_admin_session_cookie,
    create_org_admin_persistent_session,
    org_admin_access_conditions,
    resolve_org_admin_session,
    revoke_current_org_admin_persistent_session,
    serialize_org_admin_session,
    set_org_admin_session_cookie,
)
from app.services.security_rate_limits import (
    enforce_auth_rate_limit,
    enforce_org_admin_mfa_setup_rate_limit,
)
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
from app.services.system_email_layout import build_system_email_html
from app.time_utils import utcnow_naive
from app.utils import generate_token, hash_token

auth_router = APIRouter(prefix="/auth")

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

def _consume_all_pending_org_admin_login_tokens(
    db: Session,
    admin_id: int,
) -> datetime:
    """Consume both the link and code, plus any older outstanding login email."""
    consumed_at = utcnow_naive()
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
        expires_at = utcnow_naive() + timedelta(minutes=settings.LOGIN_TOKEN_EXPIRE_MINUTES)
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
            OrgAdminToken.expires_at > utcnow_naive(),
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
        utcnow_naive().isoformat(),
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
            OrgAdminToken.expires_at > utcnow_naive(),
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
        challenge.consumed_at = utcnow_naive()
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

    challenge.consumed_at = utcnow_naive()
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
    authenticated.session.mfa_setup_authorized_at = utcnow_naive()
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

    now = utcnow_naive()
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
    now = utcnow_naive()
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
    authenticated.session.mfa_verified_at = utcnow_naive()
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
    target.revoked_at = utcnow_naive()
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
    now = utcnow_naive()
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
