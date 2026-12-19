from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app import audit
from app.db import get_db
from app.middleware import get_client_ip
from app.models import AdminRole
from app.routes.super_admin_shared import _require_super_admin
from app.services.annual_memberships import (
    AnnualDeactivationNotAllowedError,
    AnnualDeactivationPreviewChangedError,
    build_annual_deactivation_preview,
    execute_annual_deactivation,
)
from app.services.low_cards_alerts import run_low_cards_alert_job
from app.services.super_admin_auth import require_recent_step_up
from app.time_utils import utcnow_naive

router = APIRouter()


class RunMaintenanceBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    purge_pii: bool = True


class AnnualCardDeactivationPreviewBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    membership_year: int = Field(ge=1900, le=9998)


class AnnualCardDeactivationExecuteBody(AnnualCardDeactivationPreviewBody):
    preview_hash: str = Field(min_length=64, max_length=64, pattern=r"^[a-f0-9]{64}$")
    confirmation: str = Field(min_length=1, max_length=64)


class RunLowCardsAlertJobBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    force: bool = False


@router.post("/maintenance/run")
def run_maintenance(
    request: Request,
    body: RunMaintenanceBody | None = None,
    db: Session = Depends(get_db),
):
    _require_super_admin(request, db)
    _ = body
    raise HTTPException(
        status_code=410,
        detail=(
            "La manutenzione distruttiva e la purga PII sono disabilitate. "
            "Usare l'anteprima e la disattivazione annuale sicura."
        ),
    )


@router.post("/annual-cards/deactivation/preview")
def preview_annual_card_deactivation(
    request: Request,
    body: AnnualCardDeactivationPreviewBody,
    db: Session = Depends(get_db),
):
    _require_super_admin(request, db)
    preview = build_annual_deactivation_preview(
        db,
        membership_year=body.membership_year,
    )
    preview.pop("term_ids", None)
    return {"ok": True, **preview}


@router.post("/annual-cards/deactivation/execute")
def run_annual_card_deactivation(
    request: Request,
    body: AnnualCardDeactivationExecuteBody,
    db: Session = Depends(get_db),
):
    admin = require_recent_step_up(request, db).admin
    expected_confirmation = f"DISATTIVA {body.membership_year}"
    if body.confirmation != expected_confirmation:
        raise HTTPException(
            status_code=409,
            detail=f"Conferma non valida. Digita esattamente {expected_confirmation}",
        )
    try:
        result = execute_annual_deactivation(
            db,
            membership_year=body.membership_year,
            preview_hash=body.preview_hash,
            actor_admin_id=admin.id,
        )
    except AnnualDeactivationNotAllowedError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except AnnualDeactivationPreviewChangedError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    audit.log_operation(
        db,
        action="annual_cards_deactivated",
        entity_type="annual_membership_term",
        actor_admin_id=admin.id,
        actor_role=AdminRole.SUPER_ADMIN.value,
        metadata={
            "membership_year": result["membership_year"],
            "valid_through": result["valid_through"],
            "deactivated_count": result["deactivated_count"],
            "run_id": result["run_id"],
            "already_executed": result["already_executed"],
        },
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()
    return {"ok": True, **result}


@router.post("/alerts/low-cards/run")
def run_low_cards_alerts(
    request: Request,
    body: RunLowCardsAlertJobBody | None = None,
    db: Session = Depends(get_db),
):
    admin = _require_super_admin(request, db)
    now = utcnow_naive()
    payload = body or RunLowCardsAlertJobBody()
    result = run_low_cards_alert_job(db=db, now=now, force=payload.force)

    audit.log_operation(
        db,
        action="low_cards_alert_job_run",
        entity_type="organization",
        actor_admin_id=admin.id,
        actor_role=AdminRole.SUPER_ADMIN.value,
        metadata={"force": payload.force, "result": result},
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()

    return {
        "ok": True,
        "ran_at": now.isoformat() + "Z",
        **result,
    }
