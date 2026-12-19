from app.routes.super_admin_shared import _require_super_admin
from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from datetime import date
from typing import Literal
from app.db import get_db
from app.services.audit_registry import audit_events_csv, list_audit_events

router = APIRouter()


@router.get("/audit-events")
def get_super_admin_audit_events(
    request: Request,
    cursor: int | None = Query(default=None, ge=1),
    limit: int = Query(default=50, ge=1, le=100),
    org_id: int | None = Query(default=None, ge=1),
    category: str | None = Query(default=None, max_length=64),
    action: str | None = Query(default=None, max_length=160),
    outcome: Literal["success", "failure", "blocked", "warning"] | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    q: str | None = Query(default=None, max_length=120),
    db: Session = Depends(get_db),
):
    admin = _require_super_admin(request, db)
    return list_audit_events(
        db,
        viewer=admin,
        cursor=cursor,
        limit=limit,
        org_id=org_id,
        category=category,
        action=action,
        outcome=outcome,
        date_from=date_from,
        date_to=date_to,
        search=q,
    )


@router.get("/audit-events/export.csv")
def export_super_admin_audit_events(
    request: Request,
    org_id: int | None = Query(default=None, ge=1),
    category: str | None = Query(default=None, max_length=64),
    action: str | None = Query(default=None, max_length=160),
    outcome: Literal["success", "failure", "blocked", "warning"] | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    q: str | None = Query(default=None, max_length=120),
    db: Session = Depends(get_db),
):
    _require_super_admin(request, db)
    output = audit_events_csv(
        db,
        org_id=org_id,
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
        headers={"Content-Disposition": "attachment; filename=registro-audit.csv"},
    )
