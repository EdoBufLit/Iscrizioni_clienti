from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import and_, case, func, or_
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import DocStatus, Member, MemberDocument, MemberStatus
from app.response_contracts import DashboardMetrics, read_responses
from app.routes.org_admin_cards import _compute_org_card_stock
from app.routes.org_admin_shared import _get_current_org_admin
from app.services.member_activity import member_active_filters, member_expired_filters
from app.services.member_filters import member_expiring_filters
from app.time_utils import utcnow_naive

router = APIRouter()


@router.get("/metrics", responses=read_responses(DashboardMetrics, 401))
def org_metrics(request: Request, db: Session = Depends(get_db)):
    """Return scoped metrics for the authenticated org admin's organization.

    PERFORMANCE: member KPIs share one conditional aggregate; documents use a
    second aggregate and card stock stays bounded (3-5 SELECTs total).
    """
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    org_id = admin.org_id

    current_time = utcnow_naive()
    pending_statuses = [
        MemberStatus.PENDING_VERIFICATION,
        MemberStatus.PENDING_DOCS,
        MemberStatus.PENDING_CARDS,
    ]
    pending_documents = (
        db.query(MemberDocument.member_id.label("member_id"))
        .filter(
            MemberDocument.status.in_(
                [DocStatus.PENDING.value, DocStatus.UPLOADED.value]
            )
        )
        .group_by(MemberDocument.member_id)
        .subquery()
    )
    has_pending_documents = pending_documents.c.member_id.isnot(None)
    not_rejected_or_expired = Member.status.notin_(
        [MemberStatus.REJECTED, MemberStatus.EXPIRED]
    )
    review_condition = and_(
        Member.deleted_at.is_(None),
        or_(
            Member.status.in_(pending_statuses),
            and_(not_rejected_or_expired, has_pending_documents),
        ),
    )
    member_stats = (
        db.query(
            func.coalesce(
                func.sum(
                    case((and_(*member_active_filters(now=current_time)), 1), else_=0)
                ),
                0,
            ).label("active"),
            func.coalesce(
                func.sum(
                    case(
                        (
                            and_(
                                Member.deleted_at.is_(None),
                                Member.status.in_(pending_statuses),
                            ),
                            1,
                        ),
                        else_=0,
                    )
                ),
                0,
            ).label("pending"),
            func.coalesce(
                func.sum(
                    case((and_(*member_expiring_filters(now=current_time)), 1), else_=0)
                ),
                0,
            ).label("expiring"),
            func.coalesce(
                func.sum(case((review_condition, 1), else_=0)),
                0,
            ).label("review"),
            func.coalesce(
                func.sum(
                    case(
                        (
                            and_(
                                Member.deleted_at.is_(None),
                                not_rejected_or_expired,
                                has_pending_documents,
                            ),
                            1,
                        ),
                        else_=0,
                    )
                ),
                0,
            ).label("pending_documents_review"),
            func.coalesce(
                func.sum(
                    case((and_(*member_expired_filters(now=current_time)), 1), else_=0)
                ),
                0,
            ).label("expired"),
        )
        .select_from(Member)
        .outerjoin(pending_documents, pending_documents.c.member_id == Member.id)
        .filter(Member.org_id == org_id)
        .one()
    )

    active_members_count = int(member_stats.active or 0)
    pending_requests_count = int(member_stats.pending or 0)
    members_count = active_members_count + pending_requests_count
    expiring_members_count = int(member_stats.expiring or 0)
    members_to_review_count = int(member_stats.review or 0)
    members_pending_documents_review_count = int(member_stats.pending_documents_review or 0)
    expired_members_count = int(member_stats.expired or 0)

    # Query 2: Document counts with conditional aggregation.
    doc_stats = (
        db.query(
            func.sum(
                case(
                    (
                        MemberDocument.status.in_(
                            [DocStatus.PENDING.value, DocStatus.UPLOADED.value]
                        ),
                        1,
                    ),
                    else_=0,
                )
            ).label("pending"),
            func.sum(
                case((MemberDocument.status == DocStatus.REJECTED.value, 1), else_=0)
            ).label("rejected"),
        )
        .join(Member, MemberDocument.member_id == Member.id)
        .filter(
            Member.org_id == org_id,
            Member.deleted_at.is_(None),
            Member.status.notin_([MemberStatus.REJECTED, MemberStatus.EXPIRED]),
        )
        .first()
    )

    documents_pending_review = doc_stats.pending or 0
    documents_rejected = doc_stats.rejected or 0

    card_stock = _compute_org_card_stock(db, org_id, now=current_time)
    cards_total = card_stock["total"]
    cards_remaining = card_stock["remaining"]
    cards_used = card_stock["used"]

    return {
        "members_count": members_count,
        "active_members_count": active_members_count,
        "cards_total": cards_total,
        "cards_used": cards_used,
        "cards_remaining": cards_remaining,
        "pending_requests_count": pending_requests_count,
        "documents_pending_review": documents_pending_review,
        "members_pending_documents_review_count": members_pending_documents_review_count,
        "documents_rejected": documents_rejected,
        "expiring_members_count": expiring_members_count,
        "members_to_review_count": members_to_review_count,
        "expired_members_count": expired_members_count,
    }
