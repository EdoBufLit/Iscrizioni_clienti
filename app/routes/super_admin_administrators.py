from datetime import timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, EmailStr
from sqlalchemy import func
from sqlalchemy.orm import Session

from app import audit
from app.config import settings
from app.db import get_db
from app.middleware import get_client_ip
from app.models import (
    AdminAuthChallenge,
    AdminMfaFactor,
    AdminRecoveryCode,
    AdminRole,
    AdminUser,
    OrgAdminSession,
    OrgAdminToken,
    Organization,
)
from app.routes.super_admin_shared import (
    _require_recent_super_admin_step_up,
    _require_super_admin,
    logger,
)
from app.services.affiliation_access import require_no_pending_affiliation_access
from app.services.email_outbox import enqueue_email
from app.services.org_admin_welcome_guide import build_org_admin_welcome_email_payload
from app.time_utils import utcnow_naive
from app.utils import generate_token, hash_token

router = APIRouter()

class CreateOrgAdmin(BaseModel):
    email: EmailStr
    org_id: int


class PatchOrgAdmin(BaseModel):
    is_active: bool


def _enqueue_org_admin_welcome_invite(
    db: Session,
    *,
    admin: AdminUser,
    org: Organization,
) -> str:
    token_str = generate_token()
    token = OrgAdminToken(
        admin_id=admin.id,
        token_hash=hash_token(token_str),
        expires_at=utcnow_naive()
        + timedelta(minutes=settings.LOGIN_TOKEN_EXPIRE_MINUTES),
    )
    db.add(token)
    db.flush()

    link = f"{settings.BASE_URL}/api/org-admin/auth/verify?token={token_str}"
    return enqueue_email(
        db,
        email_type="org_admin_invite",
        to_email=admin.email,
        subject="Invito area amministrazione associazione",
        payload=build_org_admin_welcome_email_payload(
            organization_name=org.name,
            invite_url=link,
            meta={
                "admin_id": admin.id,
                "org_id": admin.org_id,
            },
        ),
        priority=1,
    )


@router.post("/org-admins", dependencies=[Depends(_require_recent_super_admin_step_up)])
def create_org_admin(
    request: Request,
    body: CreateOrgAdmin,
    db: Session = Depends(get_db),
):
    _require_super_admin(request, db)

    org = db.query(Organization).filter(Organization.id == body.org_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    require_no_pending_affiliation_access(db, org.id)

    email_norm = body.email.strip().lower()
    existing = (
        db.query(AdminUser)
        .filter(
            func.lower(AdminUser.email) == email_norm,
        )
        .first()
    )

    if existing:
        if existing.deleted_at is not None:
            require_no_pending_affiliation_access(db, existing.org_id)
            # Restore
            existing.deleted_at = None
            existing.is_active = True
            existing.password_hash = ""  # Reset credentials
            existing.org_id = body.org_id
            outbox_id = _enqueue_org_admin_welcome_invite(db, admin=existing, org=org)
            db.commit()

            audit.org_admin_restored_on_create(
                admin_id=existing.id,
                org_id=existing.org_id,
                email_hash=audit._hash_email(email_norm),
            )

            return {
                "id": existing.id,
                "email": existing.email,
                "org_id": existing.org_id,
                "org_name": org.name,
                "is_active": existing.is_active,
                "created_at": existing.created_at.isoformat()
                if existing.created_at
                else None,
                "restored": True,
                "email_status": "queued",
                "outbox_id": outbox_id,
            }
        else:
            raise HTTPException(status_code=409, detail="admin_exists")

    admin = AdminUser(
        email=email_norm,
        password_hash="",
        role=AdminRole.ORG_ADMIN,
        org_id=body.org_id,
        is_active=True,
    )
    db.add(admin)
    db.flush()

    outbox_id = _enqueue_org_admin_welcome_invite(db, admin=admin, org=org)
    db.commit()

    audit.org_admin_created(
        admin_id=admin.id, org_id=admin.org_id, email_hash=audit._hash_email(email_norm)
    )

    return {
        "id": admin.id,
        "email": admin.email,
        "org_id": admin.org_id,
        "org_name": org.name,
        "is_active": admin.is_active,
        "created_at": admin.created_at.isoformat() if admin.created_at else None,
        "created": True,
        "email_status": "queued",
        "outbox_id": outbox_id,
    }


@router.get("/org-admins")
def list_org_admins(
    request: Request,
    org_id: Optional[int] = None,
    db: Session = Depends(get_db),
):
    _require_super_admin(request, db)

    query = db.query(AdminUser).filter(
        AdminUser.role == AdminRole.ORG_ADMIN, AdminUser.deleted_at.is_(None)
    )
    if org_id is not None:
        query = query.filter(AdminUser.org_id == org_id)

    admins = query.order_by(AdminUser.id).all()
    mfa_admin_ids = {
        row[0]
        for row in db.query(AdminMfaFactor.admin_id)
        .filter(
            AdminMfaFactor.admin_id.in_([item.id for item in admins] or [-1]),
            AdminMfaFactor.status == "active",
        )
        .all()
    }

    return [
        {
            "id": a.id,
            "email": a.email,
            "org_id": a.org_id,
            "org_name": a.organization.name if a.organization else None,
            "is_active": a.is_active,
            "created_at": a.created_at.isoformat() if a.created_at else None,
            "mfa_enabled": a.id in mfa_admin_ids,
        }
        for a in admins
    ]


@router.post("/org-admins/{admin_id}/mfa/reset", dependencies=[Depends(_require_recent_super_admin_step_up)])
def reset_org_admin_mfa(
    request: Request,
    admin_id: int,
    db: Session = Depends(get_db),
):
    super_admin = _require_super_admin(request, db)
    target = (
        db.query(AdminUser)
        .filter(
            AdminUser.id == admin_id,
            AdminUser.role == AdminRole.ORG_ADMIN,
            AdminUser.deleted_at.is_(None),
        )
        .first()
    )
    if target is None:
        raise HTTPException(status_code=404, detail="Org admin not found")

    now = utcnow_naive()
    revoked_sessions = (
        db.query(OrgAdminSession)
        .filter(
            OrgAdminSession.admin_id == target.id,
            OrgAdminSession.revoked_at.is_(None),
        )
        .update({OrgAdminSession.revoked_at: now}, synchronize_session=False)
    )
    (
        db.query(AdminAuthChallenge)
        .filter(
            AdminAuthChallenge.admin_id == target.id,
            AdminAuthChallenge.consumed_at.is_(None),
        )
        .update({AdminAuthChallenge.consumed_at: now}, synchronize_session=False)
    )
    db.query(AdminRecoveryCode).filter(
        AdminRecoveryCode.admin_id == target.id
    ).delete(synchronize_session=False)
    removed_factors = (
        db.query(AdminMfaFactor)
        .filter(AdminMfaFactor.admin_id == target.id)
        .delete(synchronize_session=False)
    )
    audit.log_operation(
        db,
        action="super_admin.org_admin_mfa_reset",
        entity_type="admin_user",
        entity_id=target.id,
        actor_admin_id=super_admin.id,
        org_id=target.org_id,
        actor_role=AdminRole.SUPER_ADMIN.value,
        category="security",
        metadata={
            "removed_factors": removed_factors,
            "revoked_sessions": revoked_sessions,
        },
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()
    return {
        "ok": True,
        "mfa_reset": bool(removed_factors),
        "revoked_sessions": revoked_sessions,
    }


@router.delete("/org-admins/{admin_id}", dependencies=[Depends(_require_recent_super_admin_step_up)])
def delete_org_admin(
    request: Request,
    admin_id: int,
    db: Session = Depends(get_db),
):
    admin = _require_super_admin(request, db)

    target = (
        db.query(AdminUser)
        .filter(
            AdminUser.id == admin_id,
            AdminUser.role == AdminRole.ORG_ADMIN,
        )
        .first()
    )

    if not target:
        raise HTTPException(status_code=404, detail="Org admin not found")
    require_no_pending_affiliation_access(db, target.org_id)

    if target.deleted_at is not None:
        return {"ok": True, "already_deleted": True}

    # Safety check: do NOT allow deleting the last active org-admin for that admin’s organization
    active_count = (
        db.query(func.count(AdminUser.id))
        .filter(
            AdminUser.org_id == target.org_id,
            AdminUser.role == AdminRole.ORG_ADMIN,
            AdminUser.deleted_at.is_(None),
            AdminUser.is_active.is_(True),
        )
        .scalar()
    )

    if active_count <= 1 and target.is_active:
        raise HTTPException(
            status_code=409,
            detail="Impossibile eliminare l'ultimo admin attivo dell'organizzazione.",
        )

    target.deleted_at = utcnow_naive()
    target.is_active = False
    db.commit()

    audit.org_admin_deleted(
        admin_id=target.id, org_id=target.org_id, super_admin_id=admin.id
    )
    logger.info(
        "super_admin.org_admin_deleted: admin_id=%d org_id=%d by super_admin=%d",
        target.id,
        target.org_id,
        admin.id,
    )

    return {"ok": True}


@router.post("/org-admins/{admin_id}/restore", dependencies=[Depends(_require_recent_super_admin_step_up)])
def restore_org_admin(
    request: Request,
    admin_id: int,
    db: Session = Depends(get_db),
):
    admin = _require_super_admin(request, db)

    target = (
        db.query(AdminUser)
        .filter(
            AdminUser.id == admin_id,
            AdminUser.role == AdminRole.ORG_ADMIN,
        )
        .first()
    )

    if not target:
        raise HTTPException(status_code=404, detail="Org admin not found")
    require_no_pending_affiliation_access(db, target.org_id)

    if target.deleted_at is None:
        return {"ok": True, "already_active": True}

    target.deleted_at = None
    target.is_active = True
    target.password_hash = ""  # Reset credentials
    db.commit()

    audit.org_admin_restored(
        admin_id=target.id, org_id=target.org_id, super_admin_id=admin.id
    )
    logger.info(
        "super_admin.org_admin_restored: admin_id=%d org_id=%d by super_admin=%d",
        target.id,
        target.org_id,
        admin.id,
    )

    return {"ok": True}


@router.patch("/org-admins/{admin_id}", dependencies=[Depends(_require_recent_super_admin_step_up)])
def patch_org_admin(
    request: Request,
    admin_id: int,
    body: PatchOrgAdmin,
    db: Session = Depends(get_db),
):
    _require_super_admin(request, db)

    target = (
        db.query(AdminUser)
        .filter(
            AdminUser.id == admin_id,
            AdminUser.role == AdminRole.ORG_ADMIN,
        )
        .first()
    )
    if not target:
        raise HTTPException(status_code=404, detail="Org admin not found")
    if body.is_active:
        require_no_pending_affiliation_access(db, target.org_id)

    target.is_active = body.is_active
    db.commit()

    return {
        "id": target.id,
        "email": target.email,
        "org_id": target.org_id,
        "is_active": target.is_active,
    }
