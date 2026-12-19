from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app import audit
from app.config import settings
from app.db import get_db
from app.log_redaction import hash_identifier
from app.middleware import get_client_ip
from app.models import (
    AdminAuthChallenge,
    AdminMfaFactor,
    AdminRole,
    AdminUser,
    SuperAdminSession,
)
from app.routes.super_admin_shared import (
    logger,
)
from app.security import get_password_hash, verify_password
from app.services.security_rate_limits import enforce_auth_rate_limit
from app.services.super_admin_auth import (
    active_totp_factor,
    build_provisioning_uri,
    clear_super_admin_session_cookie,
    consume_recovery_code,
    count_remaining_recovery_codes,
    create_super_admin_session,
    ensure_pending_totp_factor,
    generate_recovery_codes,
    issue_auth_challenge,
    load_auth_challenge,
    provisioning_qr_data_uri,
    record_challenge_failure,
    require_recent_step_up,
    resolve_super_admin_session,
    revoke_session_by_cookie,
    serialize_session,
    set_super_admin_session_cookie,
    verify_factor_code,
)
from app.time_utils import utcnow_naive

auth_router = APIRouter(prefix="/auth")

class LoginBody(BaseModel):
    email: str
    password: str

class MfaChallengeBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    challenge_token: str = Field(..., min_length=20, max_length=256)
    code: str = Field(..., min_length=6, max_length=32)

class MfaCodeBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str = Field(..., min_length=6, max_length=32)

class ChangeSuperAdminPasswordBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    current_password: str = Field(..., min_length=1, max_length=1024)
    new_password: str = Field(..., min_length=12, max_length=1024)

@auth_router.post("/login")
def super_admin_login(
    request: Request,
    body: LoginBody,
    db: Session = Depends(get_db),
):
    enforce_auth_rate_limit(db, client_ip=get_client_ip(request))
    admin = (
        db.query(AdminUser)
        .filter(
            AdminUser.email == body.email,
            AdminUser.role == AdminRole.SUPER_ADMIN,
            AdminUser.is_active.is_(True),
            AdminUser.deleted_at.is_(None),
        )
        .first()
    )

    if not admin:
        logger.warning(
            "super_admin_login: no admin found for email (hash=%s)",
            hash_identifier(body.email),
        )
        audit.super_admin_login_failed(ip=get_client_ip(request))
        raise HTTPException(status_code=401, detail="Invalid credentials")

    if not admin.password_hash:
        logger.warning(
            "super_admin_login: admin id=%d has empty password_hash", admin.id
        )
        audit.super_admin_login_failed(ip=get_client_ip(request))
        raise HTTPException(status_code=401, detail="Invalid credentials")

    if not verify_password(body.password, admin.password_hash):
        logger.warning("super_admin_login: credential mismatch for admin id=%d", admin.id)
        audit.super_admin_login_failed(ip=get_client_ip(request))
        raise HTTPException(status_code=401, detail="Invalid credentials")

    if not settings.SUPER_ADMIN_MFA_REQUIRED:
        _, raw_session = create_super_admin_session(
            db,
            admin,
            request,
            mfa_verified=False,
        )
        db.commit()
        response = JSONResponse({"ok": True, "status": "authenticated"})
        set_super_admin_session_cookie(response, raw_session)
        audit.super_admin_login(admin_id=admin.id, ip=get_client_ip(request))
        logger.info("super_admin_login: local compatibility success for admin id=%d", admin.id)
        return response

    factor = active_totp_factor(db, admin.id)
    if factor is not None:
        challenge_token = issue_auth_challenge(db, admin.id, "login")
        db.commit()
        return {
            "ok": True,
            "status": "mfa_required",
            "challenge_token": challenge_token,
            "expires_in_seconds": int(5 * 60),
        }

    _, secret = ensure_pending_totp_factor(db, admin)
    challenge_token = issue_auth_challenge(db, admin.id, "setup")
    provisioning_uri = build_provisioning_uri(admin.email, secret)
    db.commit()
    return {
        "ok": True,
        "status": "mfa_setup_required",
        "challenge_token": challenge_token,
        "secret": secret,
        "qr_data_uri": provisioning_qr_data_uri(provisioning_uri),
        "expires_in_seconds": int(5 * 60),
    }

def _load_challenge_admin(db: Session, challenge: AdminAuthChallenge) -> AdminUser:
    admin = (
        db.query(AdminUser)
        .filter(
            AdminUser.id == challenge.admin_id,
            AdminUser.role == AdminRole.SUPER_ADMIN,
            AdminUser.is_active.is_(True),
            AdminUser.deleted_at.is_(None),
        )
        .first()
    )
    if admin is None:
        raise HTTPException(status_code=403, detail="Forbidden")
    return admin

@auth_router.post("/mfa/totp/confirm")
def confirm_super_admin_totp(
    request: Request,
    body: MfaChallengeBody,
    db: Session = Depends(get_db),
):
    challenge = load_auth_challenge(db, body.challenge_token, purposes={"setup"})
    admin = _load_challenge_admin(db, challenge)
    factor = (
        db.query(AdminMfaFactor)
        .filter(
            AdminMfaFactor.admin_id == admin.id,
            AdminMfaFactor.status == "pending",
        )
        .first()
    )
    if factor is None:
        raise HTTPException(status_code=409, detail="MFA setup is no longer pending")
    if not verify_factor_code(db, factor, body.code, allow_pending=True):
        record_challenge_failure(db, challenge)
        raise HTTPException(status_code=401, detail="Invalid authentication code")

    now = utcnow_naive()
    factor.status = "active"
    factor.activated_at = now
    factor.updated_at = now
    challenge.consumed_at = now
    recovery_codes = generate_recovery_codes(db, admin.id)
    _, raw_session = create_super_admin_session(
        db,
        admin,
        request,
        mfa_verified=True,
    )
    db.commit()
    audit.super_admin_login(admin_id=admin.id, ip=get_client_ip(request))
    audit.log_operation(
        db,
        action="super_admin.mfa_enabled",
        entity_type="admin_user",
        entity_id=admin.id,
        actor_admin_id=admin.id,
        actor_role=AdminRole.SUPER_ADMIN.value,
        metadata={"factor": "totp"},
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()
    response = JSONResponse(
        {
            "ok": True,
            "status": "authenticated",
            "recovery_codes": recovery_codes,
        }
    )
    set_super_admin_session_cookie(response, raw_session)
    return response

@auth_router.post("/mfa/verify")
def verify_super_admin_mfa(
    request: Request,
    body: MfaChallengeBody,
    db: Session = Depends(get_db),
):
    challenge = load_auth_challenge(db, body.challenge_token, purposes={"login"})
    admin = _load_challenge_admin(db, challenge)
    factor = active_totp_factor(db, admin.id)
    if factor is None:
        raise HTTPException(status_code=409, detail="MFA factor is not configured")

    is_valid = verify_factor_code(db, factor, body.code)
    used_recovery_code = False
    if not is_valid:
        used_recovery_code = consume_recovery_code(db, admin.id, body.code)
        is_valid = used_recovery_code
    if not is_valid:
        record_challenge_failure(db, challenge)
        raise HTTPException(status_code=401, detail="Invalid authentication code")

    challenge.consumed_at = utcnow_naive()
    _, raw_session = create_super_admin_session(
        db,
        admin,
        request,
        mfa_verified=True,
    )
    db.commit()
    audit.super_admin_login(admin_id=admin.id, ip=get_client_ip(request))
    response = JSONResponse(
        {
            "ok": True,
            "status": "authenticated",
            "used_recovery_code": used_recovery_code,
            "recovery_codes_remaining": count_remaining_recovery_codes(db, admin.id),
        }
    )
    set_super_admin_session_cookie(response, raw_session)
    return response

@auth_router.get("/me")
def super_admin_me(request: Request, db: Session = Depends(get_db)):
    authenticated = resolve_super_admin_session(request, db)
    admin = authenticated.admin
    return {
        "id": admin.id,
        "email": admin.email,
        "role": AdminRole.SUPER_ADMIN.value,
        "mfa_enabled": active_totp_factor(db, admin.id) is not None,
        "recovery_codes_remaining": count_remaining_recovery_codes(db, admin.id),
        "session_id": authenticated.session.id,
    }

@auth_router.post("/logout")
def super_admin_logout(request: Request, db: Session = Depends(get_db)):
    revoke_session_by_cookie(request, db)
    request.session.pop("admin_id", None)
    response = JSONResponse({"ok": True})
    clear_super_admin_session_cookie(response)
    return response

@auth_router.post("/step-up")
def step_up_super_admin(
    request: Request,
    body: MfaCodeBody,
    db: Session = Depends(get_db),
):
    authenticated = resolve_super_admin_session(request, db)
    if not settings.SUPER_ADMIN_MFA_REQUIRED:
        return {"ok": True, "valid_for_seconds": settings.SUPER_ADMIN_STEP_UP_MINUTES * 60}
    factor = active_totp_factor(db, authenticated.admin.id)
    if factor is None:
        raise HTTPException(status_code=409, detail="MFA factor is not configured")
    is_valid = verify_factor_code(db, factor, body.code)
    if not is_valid:
        is_valid = consume_recovery_code(db, authenticated.admin.id, body.code)
    if not is_valid:
        db.rollback()
        raise HTTPException(status_code=401, detail="Invalid authentication code")
    authenticated.session.mfa_verified_at = utcnow_naive()
    db.commit()
    return {"ok": True, "valid_for_seconds": settings.SUPER_ADMIN_STEP_UP_MINUTES * 60}

@auth_router.get("/sessions")
def list_super_admin_sessions(request: Request, db: Session = Depends(get_db)):
    authenticated = resolve_super_admin_session(request, db)
    now = utcnow_naive()
    sessions = (
        db.query(SuperAdminSession)
        .filter(
            SuperAdminSession.admin_id == authenticated.admin.id,
            SuperAdminSession.revoked_at.is_(None),
            SuperAdminSession.idle_expires_at > now,
            SuperAdminSession.absolute_expires_at > now,
        )
        .order_by(SuperAdminSession.last_seen_at.desc())
        .all()
    )
    return {
        "items": [
            serialize_session(session, current_id=authenticated.session.id)
            for session in sessions
        ]
    }

@auth_router.delete("/sessions/{session_id}")
def revoke_super_admin_session(
    session_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    authenticated = resolve_super_admin_session(request, db)
    target = (
        db.query(SuperAdminSession)
        .filter(
            SuperAdminSession.id == session_id,
            SuperAdminSession.admin_id == authenticated.admin.id,
            SuperAdminSession.revoked_at.is_(None),
        )
        .first()
    )
    if target is None:
        raise HTTPException(status_code=404, detail="Session not found")
    target.revoked_at = utcnow_naive()
    db.commit()
    response = JSONResponse({"ok": True})
    if target.id == authenticated.session.id:
        clear_super_admin_session_cookie(response)
    return response

@auth_router.post("/sessions/revoke-others")
def revoke_other_super_admin_sessions(
    request: Request,
    db: Session = Depends(get_db),
):
    authenticated = resolve_super_admin_session(request, db)
    updated = (
        db.query(SuperAdminSession)
        .filter(
            SuperAdminSession.admin_id == authenticated.admin.id,
            SuperAdminSession.id != authenticated.session.id,
            SuperAdminSession.revoked_at.is_(None),
        )
        .update({SuperAdminSession.revoked_at: utcnow_naive()}, synchronize_session=False)
    )
    db.commit()
    return {"ok": True, "revoked": updated}

@auth_router.post("/recovery-codes/regenerate")
def regenerate_super_admin_recovery_codes(
    request: Request,
    db: Session = Depends(get_db),
):
    authenticated = require_recent_step_up(request, db)
    codes = generate_recovery_codes(db, authenticated.admin.id)
    db.commit()
    return {"ok": True, "recovery_codes": codes}

@auth_router.put("/password")
def change_super_admin_password(
    request: Request,
    body: ChangeSuperAdminPasswordBody,
    db: Session = Depends(get_db),
):
    authenticated = require_recent_step_up(request, db)
    if not verify_password(body.current_password, authenticated.admin.password_hash):
        raise HTTPException(status_code=401, detail="Current password is invalid")
    if body.current_password == body.new_password:
        raise HTTPException(status_code=422, detail="New password must be different")
    authenticated.admin.password_hash = get_password_hash(body.new_password)
    revoked = (
        db.query(SuperAdminSession)
        .filter(
            SuperAdminSession.admin_id == authenticated.admin.id,
            SuperAdminSession.id != authenticated.session.id,
            SuperAdminSession.revoked_at.is_(None),
        )
        .update({SuperAdminSession.revoked_at: utcnow_naive()}, synchronize_session=False)
    )
    db.commit()
    return {"ok": True, "revoked_other_sessions": revoked}
