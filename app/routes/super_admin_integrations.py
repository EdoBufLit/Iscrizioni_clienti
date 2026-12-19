from app.time_utils import utcnow_naive
from app.routes.super_admin_shared import (
    _require_recent_super_admin_step_up,
    _require_super_admin,
    logger,
)
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session
from datetime import datetime
from typing import Optional
import secrets
from sqlalchemy.exc import IntegrityError, OperationalError
from app.db import get_db
from app.models import AdminRole, Organization, IntegrationApiKey
from app.security import hash_api_key
from app.middleware import get_client_ip
from app import audit

router = APIRouter()


_ALLOWED_INTEGRATION_SCOPES = {"issue_member"}


class CreateIntegrationKeyBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = "pienissimo"
    scopes: list[str] = Field(default_factory=lambda: ["issue_member"])


def _get_org_or_404(db: Session, org_id: int) -> Organization:
    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    return org


def _normalize_integration_name(raw_value: str | None) -> str:
    normalized = (raw_value or "").strip().lower()
    if not normalized:
        raise HTTPException(status_code=400, detail="Nome integrazione obbligatorio.")
    return normalized


def _normalize_integration_scopes(raw_scopes: list[str] | None) -> list[str]:
    provided_scopes = raw_scopes or ["issue_member"]
    cleaned_scopes = sorted(
        {scope.strip() for scope in provided_scopes if scope and scope.strip()}
    )
    if not cleaned_scopes:
        raise HTTPException(status_code=400, detail="Almeno uno scope ? obbligatorio.")

    invalid_scopes = [
        scope for scope in cleaned_scopes if scope not in _ALLOWED_INTEGRATION_SCOPES
    ]
    if invalid_scopes:
        raise HTTPException(
            status_code=400,
            detail=f"Scope non validi: {', '.join(invalid_scopes)}",
        )
    return cleaned_scopes


def _serialize_integration_key(key: IntegrationApiKey) -> dict:
    return {
        "id": key.id,
        "name": key.name,
        "scopes": key.scopes or [],
        "is_active": bool(key.is_active),
        "created_at": key.created_at.isoformat() if key.created_at else None,
        "last_used_at": key.last_used_at.isoformat() if key.last_used_at else None,
        "last_used_ip": key.last_used_ip,
    }


def _create_integration_key(
    db: Session,
    org_id: int,
    name: str,
    scopes: list[str],
) -> tuple[IntegrationApiKey, str]:
    def _is_org_name_unique_conflict(error: IntegrityError) -> bool:
        message = str(getattr(error, "orig", error)).lower()
        return (
            "unique" in message
            and "integration_api_keys.org_id" in message
            and "integration_api_keys.name" in message
        ) or "uix_integration_api_keys_org_name" in message

    def _is_key_hash_unique_conflict(error: IntegrityError) -> bool:
        message = str(getattr(error, "orig", error)).lower()
        return (
            "unique" in message and "integration_api_keys.key_hash" in message
        ) or "uq_integration_api_keys_key_hash" in message

    def _reuse_legacy_unique_row(
        key_hash: str,
    ) -> IntegrationApiKey | None:
        existing = (
            db.query(IntegrationApiKey)
            .filter(
                IntegrationApiKey.org_id == org_id,
                IntegrationApiKey.name == name,
            )
            .order_by(IntegrationApiKey.id.desc())
            .first()
        )
        if not existing:
            return None

        # Legacy DBs may still enforce UNIQUE(org_id, name). In that case we
        # rotate by updating the existing row in place.
        existing.key_hash = key_hash
        existing.scopes = scopes
        existing.is_active = True
        existing.created_at = utcnow_naive()
        existing.last_used_at = None
        existing.last_used_ip = None
        existing.last_used_user_agent = None
        db.commit()
        db.refresh(existing)
        return existing

    for attempt in range(2):
        raw_key = secrets.token_urlsafe(32)
        key_hash = hash_api_key(raw_key)
        key = IntegrationApiKey(
            org_id=org_id,
            name=name,
            key_hash=key_hash,
            scopes=scopes,
            is_active=True,
        )
        db.add(key)

        try:
            db.commit()
            db.refresh(key)
            return key, raw_key
        except IntegrityError as exc:
            db.rollback()
            if _is_key_hash_unique_conflict(exc) and attempt == 0:
                continue
            if _is_org_name_unique_conflict(exc):
                reused = _reuse_legacy_unique_row(key_hash=key_hash)
                if reused is not None:
                    logger.warning(
                        "integration_api_keys legacy unique(org_id,name) detected for org_id=%s name=%s; reusing key row id=%s",
                        org_id,
                        name,
                        reused.id,
                    )
                    return reused, raw_key
            raise HTTPException(
                status_code=409,
                detail="Impossibile creare la chiave integrazione. Verifica vincoli esistenti o ruota la chiave corrente.",
            ) from exc
        except OperationalError as exc:
            db.rollback()
            logger.exception("Integration key creation failed due to DB schema issue.")
            raise HTTPException(
                status_code=500,
                detail="Schema integrazioni non aggiornato. Esegui 'alembic upgrade head'.",
            ) from exc

    raise HTTPException(
        status_code=500,
        detail="Errore interno durante la generazione della chiave integrazione.",
    )


@router.get("/orgs/{org_id}/integration-keys")
def list_org_integration_keys(
    request: Request,
    org_id: int,
    name: Optional[str] = None,
    db: Session = Depends(get_db),
):
    _require_super_admin(request, db)
    _get_org_or_404(db, org_id)

    query = db.query(IntegrationApiKey).filter(IntegrationApiKey.org_id == org_id)
    if name is not None:
        query = query.filter(
            IntegrationApiKey.name == _normalize_integration_name(name)
        )

    keys = query.order_by(
        IntegrationApiKey.created_at.desc(), IntegrationApiKey.id.desc()
    ).all()
    return {"items": [_serialize_integration_key(key) for key in keys]}


@router.post("/orgs/{org_id}/integration-keys", dependencies=[Depends(_require_recent_super_admin_step_up)])
def create_org_integration_key(
    request: Request,
    org_id: int,
    body: CreateIntegrationKeyBody,
    db: Session = Depends(get_db),
):
    admin = _require_super_admin(request, db)
    _get_org_or_404(db, org_id)

    normalized_name = _normalize_integration_name(body.name)
    normalized_scopes = _normalize_integration_scopes(body.scopes)
    key, raw_key = _create_integration_key(
        db=db,
        org_id=org_id,
        name=normalized_name,
        scopes=normalized_scopes,
    )

    audit.log_operation(
        db,
        action="integration_key_created",
        entity_type="integration_api_key",
        entity_id=key.id,
        actor_admin_id=admin.id,
        actor_role=AdminRole.SUPER_ADMIN.value,
        metadata={
            "org_id": org_id,
            "name": key.name,
            "scopes": key.scopes,
            "is_active": bool(key.is_active),
        },
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()

    return {
        "id": key.id,
        "created_at": key.created_at.isoformat() if key.created_at else None,
        "raw_key": raw_key,
    }


@router.post("/orgs/{org_id}/integration-keys/{key_id}/rotate", dependencies=[Depends(_require_recent_super_admin_step_up)])
def rotate_org_integration_key(
    request: Request,
    org_id: int,
    key_id: int,
    db: Session = Depends(get_db),
):
    admin = _require_super_admin(request, db)
    _get_org_or_404(db, org_id)

    current_key = (
        db.query(IntegrationApiKey)
        .filter(IntegrationApiKey.id == key_id, IntegrationApiKey.org_id == org_id)
        .first()
    )
    if not current_key:
        raise HTTPException(status_code=404, detail="Integration key not found")

    current_key.is_active = False
    db.commit()

    new_key, raw_key = _create_integration_key(
        db=db,
        org_id=org_id,
        name=current_key.name,
        scopes=_normalize_integration_scopes(current_key.scopes or ["issue_member"]),
    )

    audit.log_operation(
        db,
        action="integration_key_rotated",
        entity_type="integration_api_key",
        entity_id=new_key.id,
        actor_admin_id=admin.id,
        actor_role=AdminRole.SUPER_ADMIN.value,
        metadata={
            "org_id": org_id,
            "previous_key_id": current_key.id,
            "name": new_key.name,
            "scopes": new_key.scopes,
        },
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()

    return {
        "id": new_key.id,
        "created_at": new_key.created_at.isoformat() if new_key.created_at else None,
        "raw_key": raw_key,
        "replaced_key_id": current_key.id,
    }


@router.delete("/orgs/{org_id}/integration-keys/{key_id}", dependencies=[Depends(_require_recent_super_admin_step_up)])
def disable_org_integration_key(
    request: Request,
    org_id: int,
    key_id: int,
    db: Session = Depends(get_db),
):
    admin = _require_super_admin(request, db)
    _get_org_or_404(db, org_id)

    key = (
        db.query(IntegrationApiKey)
        .filter(IntegrationApiKey.id == key_id, IntegrationApiKey.org_id == org_id)
        .first()
    )
    if not key:
        raise HTTPException(status_code=404, detail="Integration key not found")

    key.is_active = False
    db.commit()

    audit.log_operation(
        db,
        action="integration_key_disabled",
        entity_type="integration_api_key",
        entity_id=key.id,
        actor_admin_id=admin.id,
        actor_role=AdminRole.SUPER_ADMIN.value,
        metadata={"org_id": org_id, "name": key.name, "is_active": bool(key.is_active)},
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()

    return {"ok": True, **_serialize_integration_key(key)}
