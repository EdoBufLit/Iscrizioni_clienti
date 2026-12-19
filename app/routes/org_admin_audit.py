from app.routes.org_admin_shared import _get_current_org_admin
from fastapi import APIRouter, Depends, HTTPException, Request, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from datetime import date
from typing import Literal
from app.db import get_db
from app.services.audit_registry import audit_events_csv, list_audit_events

router = APIRouter()


@router.get("/audit-events")
def get_org_admin_audit_events(
    request: Request,
    cursor: int | None = Query(default=None, ge=1),
    limit: int = Query(default=50, ge=1, le=100),
    category: str | None = Query(default=None, max_length=64),
    action: str | None = Query(default=None, max_length=160),
    outcome: Literal["success", "failure", "blocked", "warning"] | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    q: str | None = Query(default=None, max_length=120),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin or admin.org_id is None:
        raise HTTPException(status_code=401, detail="Non autenticato")
    return list_audit_events(
        db,
        org_id=admin.org_id,
        viewer=admin,
        cursor=cursor,
        limit=limit,
        category=category,
        action=action,
        outcome=outcome,
        date_from=date_from,
        date_to=date_to,
        search=q,
    )


@router.get("/audit-events/export.csv")
def export_org_admin_audit_events(
    request: Request,
    category: str | None = Query(default=None, max_length=64),
    action: str | None = Query(default=None, max_length=160),
    outcome: Literal["success", "failure", "blocked", "warning"] | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    q: str | None = Query(default=None, max_length=120),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin or admin.org_id is None:
        raise HTTPException(status_code=401, detail="Non autenticato")
    output = audit_events_csv(
        db,
        org_id=admin.org_id,
        category=category,
        action=action,
        outcome=outcome,
        date_from=date_from,
        date_to=date_to,
        search=q,
    )
    return StreamingResponse(
        output,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=registro-attivita.csv"},
    )
