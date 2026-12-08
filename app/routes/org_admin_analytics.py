from calendar import monthrange
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from app.db import get_db
from app.services.org_admin_analytics import attendance_leaderboard, member_attendance_summary, membership_trend
from app.services.org_admin_sessions import get_current_org_admin_from_request


router = APIRouter(prefix="/api/org-admin/analytics", tags=["org-admin-analytics"])


def _current_org_id(request: Request, db: Session = Depends(get_db)) -> int:
    admin = get_current_org_admin_from_request(request, db)
    if admin is None or admin.org_id is None:
        raise HTTPException(status_code=401, detail="Non autenticato")
    return admin.org_id


@router.get("/membership")
def get_membership_trend(
    org_id: int = Depends(_current_org_id),
    db: Session = Depends(get_db),
):
    return membership_trend(db, org_id)


@router.get("/attendance")
def get_attendance_leaderboard(
    month: Annotated[str | None, Query(pattern=r"^[0-9]{4}-(0[1-9]|1[0-2])$")] = None,
    org_id: int = Depends(_current_org_id),
    db: Session = Depends(get_db),
):
    first = last = None
    if month is not None:
        try:
            first = date.fromisoformat(f"{month}-01")
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="Mese non valido.") from exc
        last = first.replace(day=monthrange(first.year, first.month)[1])
    return attendance_leaderboard(db, org_id, month_start=first, month_end=last)


@router.get("/attendance/members/{member_id}")
def get_member_attendance(
    member_id: int,
    org_id: int = Depends(_current_org_id),
    db: Session = Depends(get_db),
):
    summary = member_attendance_summary(db, org_id, member_id)
    if summary is None:
        raise HTTPException(status_code=404, detail="Socio non trovato.")
    return summary
