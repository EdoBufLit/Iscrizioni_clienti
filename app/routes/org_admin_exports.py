import re

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import and_, or_
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Member, MemberStatus
from app.routes.org_admin_members import _get_org_admin_member_or_404
from app.routes.org_admin_shared import _get_current_org_admin
from app.services.member_activity import member_active_filters
from app.services.member_exports import build_members_workbook, iter_members_csv
from app.services.member_filters import build_org_member_query
from app.services.member_search import normalize_member_search, search_member_page
from app.time_utils import utcnow_naive

router = APIRouter()


@router.get("/members.csv")
def export_members_csv(
    request: Request,
    db: Session = Depends(get_db),
):
    """Export all members as CSV, scoped to the org admin's organization."""
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    now = utcnow_naive()
    return StreamingResponse(
        iter_members_csv(org_id=admin.org_id, now=now),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=soci.csv"},
    )


@router.get("/members.xlsx")
def export_members_xlsx(
    request: Request,
    member_id: int | None = Query(default=None, gt=0),
    status: str | None = Query(default=None),
    q: str | None = Query(default=None),
    access: str | None = Query(default=None),
    source: str | None = Query(default=None),
    docs: str | None = Query(default=None),
    order: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    """Export the authorized member register, optionally using the list filters."""
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    now = utcnow_naive()
    pending_statuses = [
        MemberStatus.PENDING_VERIFICATION,
        MemberStatus.PENDING_DOCS,
        MemberStatus.PENDING_CARDS,
    ]
    if member_id is not None:
        members = [_get_org_admin_member_or_404(
            db=db, admin=admin, member_id=member_id, include_deleted=False,
        )]
    elif any(value is not None for value in (status, q, access, source, docs, order)):
        query = build_org_member_query(db, org_id=admin.org_id, status=status, access=access, source=source, docs=docs, order=order, now=now)
        members, _, _ = search_member_page(
            query, normalize_member_search(q), limit=2_147_483_647, offset=0
        )
    else:
        members = (
            db.query(Member)
            .filter(
                Member.org_id == admin.org_id,
                Member.deleted_at.is_(None),
                or_(
                    and_(*member_active_filters(now=now)),
                    Member.status.in_(pending_statuses),
                ),
            )
            .order_by(Member.last_name, Member.first_name)
            .all()
        )
    organization = admin.organization
    payload = build_members_workbook(
        organization=organization,
        members=members,
        generated_at=now,
    )
    safe_slug = re.sub(r"[^a-z0-9-]+", "-", (organization.slug or "associazione").lower()).strip("-")
    export_prefix = f"scheda-socio-{member_id}" if member_id is not None else "libro-soci"
    filename = f"{export_prefix}-{safe_slug or 'associazione'}-{now.strftime('%Y%m%d')}.xlsx"
    return StreamingResponse(
        payload,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
