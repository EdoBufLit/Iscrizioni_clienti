from app.time_utils import utcnow_naive
from app.routes.org_admin_shared import _get_current_org_admin, logger
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict
from app.db import get_db
from app.models import AdminUser, Member, MemberDocument, DocStatus
from app.services.member_card_delivery import maybe_send_member_card_ready_email
from app.services.member_document_correction import (
    enqueue_document_rejection_email,
    notify_member_about_document_rejection,
    resend_document_correction_email,
)
from app.middleware import get_client_ip
from app import audit

router = APIRouter()


class ReviewBody(BaseModel):
    status: str
    notes: Optional[str] = None


class RejectBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    rejection_note: str


def _apply_doc_review(
    db: Session,
    request: Request,
    admin: AdminUser,
    doc: MemberDocument,
    status: str,
    rejection_note: Optional[str] = None,
):
    from app.services.member_bulk import acquire_sqlite_member_action_lock

    acquire_sqlite_member_action_lock(db)
    member = db.query(Member).filter(Member.id == doc.member_id, Member.org_id == admin.org_id,
        Member.deleted_at.is_(None)).with_for_update().populate_existing().first()
    if member is None:
        raise HTTPException(status_code=404, detail="Member not found")
    doc = db.query(MemberDocument).filter(MemberDocument.id == doc.id,
        MemberDocument.member_id == member.id).with_for_update().populate_existing().one()
    if doc.status in {DocStatus.APPROVED.value, DocStatus.REJECTED.value}:
        same_decision = doc.status == status and (status != DocStatus.REJECTED.value
            or (doc.rejection_note or "").strip() == (rejection_note or "").strip())
        if not same_decision:
            raise HTTPException(status_code=409, detail="Il documento è già stato valutato. La decisione e le note non possono essere modificate.")
        db.rollback()
        return {"email_status": "unchanged", "member_notification_status": "existing"}
    if doc.status not in {DocStatus.PENDING.value, "uploaded"}:
        raise HTTPException(status_code=409, detail="Il documento non è in attesa di verifica.")
    if db.query(MemberDocument.id).filter(MemberDocument.replaces_document_id == doc.id).first():
        raise HTTPException(status_code=409, detail="Questo documento è stato sostituito. Valuta la versione più recente.")

    doc.status = status
    doc.reviewed_at = utcnow_naive()
    doc.reviewed_by = admin.id
    doc.reviewed_by_admin_id = admin.id
    doc.rejection_note = rejection_note if status == DocStatus.REJECTED.value else None
    if status == DocStatus.REJECTED.value:
        doc.review_notes = rejection_note
    notification_created = status == DocStatus.REJECTED.value and notify_member_about_document_rejection(db, doc)
    audit.log_operation(
        db,
        action="member_doc.review",
        entity_type="member_document",
        entity_id=doc.id,
        actor_admin_id=admin.id,
        actor_role="org_admin",
        metadata={
            "status": status,
            "rejection_note": rejection_note,
            "member_id": doc.member_id,
        },
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()

    email_status = "not_requested"
    if status == DocStatus.REJECTED.value:
        reviewed_member_id = doc.member_id
        reviewed_document_id = doc.id
        try:
            queued = enqueue_document_rejection_email(db, request, doc)
            db.commit()
            email_status = "queued" if queued else "not_available"
        except Exception:
            # The immutable review and member notification already succeeded.
            # Report a queue failure so the admin can use the explicit resend.
            db.rollback()
            email_status = "failed"
            logger.exception("Failed to queue document correction email for member_id=%s doc_id=%s",
                reviewed_member_id, reviewed_document_id)
    if status == DocStatus.APPROVED.value:
        try:
            maybe_send_member_card_ready_email(db, request, doc.member_id)
        except Exception:
            logger.exception(
                "Failed post-verification card email hook for member_id=%s doc_id=%s",
                doc.member_id,
                doc.id,
            )
    return {"email_status": email_status,
        "member_notification_status": "created" if notification_created else "not_requested"}


@router.post("/documents/{doc_id}/approve")
def approve_document(
    request: Request,
    doc_id: int,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    doc = db.query(MemberDocument).filter(MemberDocument.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    if doc.member.org_id != admin.org_id:
        raise HTTPException(status_code=403, detail="Forbidden")

    result = _apply_doc_review(db, request, admin, doc, DocStatus.APPROVED.value)

    return {
        "ok": True,
        "doc_status": doc.status,
        "member_status": doc.member.status.value,
        **result,
    }


@router.post("/documents/{doc_id}/reject")
def reject_document(
    request: Request,
    doc_id: int,
    body: RejectBody,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    note = body.rejection_note.strip() if body.rejection_note else ""
    if not note:
        raise HTTPException(
            status_code=400, detail="La nota di rigetto è obbligatoria."
        )

    doc = db.query(MemberDocument).filter(MemberDocument.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    if doc.member.org_id != admin.org_id:
        raise HTTPException(status_code=403, detail="Forbidden")

    result = _apply_doc_review(
        db, request, admin, doc, DocStatus.REJECTED.value, rejection_note=note
    )

    return {
        "ok": True,
        "doc_status": doc.status,
        "member_status": doc.member.status.value,
        **result,
    }


@router.post("/documents/{doc_id}/review")
def review_document(
    request: Request,
    doc_id: int,
    body: ReviewBody,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    if body.status not in ["approved", "rejected"]:
        raise HTTPException(status_code=400, detail="Invalid status")

    doc = db.query(MemberDocument).filter(MemberDocument.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    if doc.member.org_id != admin.org_id:
        raise HTTPException(status_code=403, detail="Forbidden")

    if body.status == "rejected":
        note = body.notes.strip() if body.notes else ""
        if not note:
            raise HTTPException(
                status_code=400, detail="La nota di rigetto è obbligatoria."
            )
        result = _apply_doc_review(
            db, request, admin, doc, DocStatus.REJECTED.value, rejection_note=note
        )
    else:
        result = _apply_doc_review(db, request, admin, doc, DocStatus.APPROVED.value)

    return {
        "ok": True,
        "doc_status": doc.status,
        "member_status": doc.member.status.value,
        **result,
    }


@router.post("/documents/{doc_id}/resend-correction")
def resend_document_correction(
    request: Request,
    doc_id: int,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    from app.services.member_bulk import acquire_sqlite_member_action_lock

    acquire_sqlite_member_action_lock(db)
    doc = db.query(MemberDocument).filter(MemberDocument.id == doc_id).first()
    if doc is None or doc.member.org_id != admin.org_id:
        raise HTTPException(status_code=404, detail="Document not found")
    member = db.query(Member).filter(Member.id == doc.member_id, Member.org_id == admin.org_id,
        Member.deleted_at.is_(None)).with_for_update().populate_existing().first()
    if member is None:
        raise HTTPException(status_code=404, detail="Member not found")
    doc = db.query(MemberDocument).filter(MemberDocument.id == doc_id).with_for_update().populate_existing().one()
    outbox_id = resend_document_correction_email(db, request, doc)
    audit.log_operation(db, action="member.document.correction_requested", entity_type="member_document",
        entity_id=doc.id, actor_admin_id=admin.id, actor_role="org_admin", org_id=admin.org_id,
        metadata={"org_id": admin.org_id, "member_id": member.id, "outbox_id": outbox_id}, ip=get_client_ip(request))
    db.commit()
    return {"ok": True, "email_status": "queued"}
