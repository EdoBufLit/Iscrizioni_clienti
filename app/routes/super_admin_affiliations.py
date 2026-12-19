"""Privileged review, approval and organization provisioning for affiliations."""
from __future__ import annotations

import math
import re
import unicodedata
from datetime import datetime, timedelta
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app import audit
from app.config import settings
from app.db import get_db
from app.middleware import get_client_ip
from app.models import (
    AdminRole,
    AdminUser,
    OrgAdminSession,
    OrgAdminToken,
    Organization,
)
from app.models_affiliation import (
    AffiliationApplication,
    AffiliationApplicationStatus,
    AffiliationDocsStatus,
    AffiliationDocument,
    AffiliationDocumentStatus,
    AffiliationPaymentStatus,
    AffiliationVideoMode,
    ReferralStatus,
)
from app.routes.affiliation_shared import (
    MANUAL_PAYMENT_METHODS,
    REQUIRED_DOCUMENT_TYPES,
    _application_download_path,
    _can_approve,
    _normalize_optional_email,
    _normalize_text,
    _payment_is_ok,
    _recompute_docs_status,
    _record_affiliation_event,
    _safe_iso,
    _serialize_affiliation,
    _serialize_document_admin,
)
from app.services.affiliation_access import require_no_pending_affiliation_access
from app.services.affiliation_video import enqueue_affiliation_video_job, process_video_jobs_once
from app.services.email_outbox import enqueue_email
from app.services.file_deletion import enqueue_file_deletion
from app.services.org_admin_welcome_guide import build_org_admin_welcome_email_payload
from app.services.super_admin_auth import require_recent_step_up, resolve_super_admin_session
from app.time_utils import utcnow_naive
from app.utils import generate_token, hash_token

super_admin_router = APIRouter(prefix="/api/super-admin")


associations_router = APIRouter(prefix="/api/admin")


class ReviewAffiliationDocumentBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str
    notes: str | None = None


class VerifyAffiliationPaymentBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    verified: bool = True
    notes: str | None = None


class AffiliationDecisionBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    notes: str | None = None


class RunAffiliationVideoBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    limit: int = Field(default=1, ge=1, le=10)


def _ensure_super_admin(request: Request, db: Session) -> AdminUser:
    return resolve_super_admin_session(request, db).admin


def _ensure_recent_super_admin(
    request: Request,
    db: Session = Depends(get_db),
) -> AdminUser:
    return require_recent_step_up(request, db).admin


def _slugify(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value or "")
    ascii_value = normalized.encode("ascii", "ignore").decode("ascii")
    ascii_value = ascii_value.lower()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_value).strip("-")
    return slug or "associazione"


def _unique_organization_slug(db: Session, base_slug: str) -> str:
    base = _slugify(base_slug)
    slug = base
    counter = 2

    while (
        db.query(Organization.id)
        .filter(func.lower(Organization.slug) == slug.lower())
        .first()
        is not None
    ):
        slug = f"{base}-{counter}"
        counter += 1

    return slug


def _invite_org_admin(
    db: Session,
    *,
    admin: AdminUser,
    organization_name: str,
) -> None:
    token_str = generate_token()
    token = OrgAdminToken(
        admin_id=admin.id,
        token_hash=hash_token(token_str),
        expires_at=utcnow_naive() + timedelta(minutes=settings.LOGIN_TOKEN_EXPIRE_MINUTES),
    )
    db.add(token)
    db.flush()

    frontend_base = (settings.FRONTEND_URL or settings.BASE_URL or "").strip().rstrip("/")
    invite_url = f"{frontend_base}/auth/verify?token={token_str}&role=org_admin"

    enqueue_email(
        db,
        email_type="affiliation_approved_org_admin_invite",
        to_email=admin.email,
        subject="Affiliazione approvata · accesso amministratore attivato",
        payload=build_org_admin_welcome_email_payload(
            organization_name=organization_name,
            invite_url=invite_url,
            meta={"admin_id": admin.id, "org_id": admin.org_id},
        ),
        priority=1,
    )


def _provision_organization_and_admin(
    db: Session,
    *,
    application: AffiliationApplication,
) -> tuple[Organization, AdminUser]:
    applicant_email = (_normalize_text(application.applicant_email) or "").lower()
    if not applicant_email:
        raise HTTPException(status_code=409, detail="Manca l’email del referente.")

    organization_name = (
        _normalize_text(application.organization_name)
        or _normalize_text(application.organization_legal_name)
        or f"Associazione #{application.id}"
    )
    slug_candidate = _normalize_text(application.organization_slug_candidate) or organization_name
    organization_slug = _unique_organization_slug(db, slug_candidate)

    organization = Organization(
        name=organization_name,
        slug=organization_slug,
        statute_version="v1",
        privacy_version="v1",
        address_line1=_normalize_text(application.address_line1),
        address_line2=_normalize_text(application.address_line2),
        city=_normalize_text(application.city),
        province=_normalize_text(application.province),
        postal_code=_normalize_text(application.postal_code),
        country=_normalize_text(application.country) or "Italy",
        email=_normalize_text(application.applicant_email),
        phone=_normalize_text(application.applicant_phone),
        is_active=False,
        auto_approve_signup=False,
    )
    db.add(organization)
    db.flush()

    existing_admin = (
        db.query(AdminUser)
        .filter(func.lower(AdminUser.email) == applicant_email)
        .with_for_update()
        .first()
    )

    if existing_admin is None:
        admin_user = AdminUser(
            email=applicant_email,
            password_hash="",
            role=AdminRole.ORG_ADMIN,
            org_id=organization.id,
            is_active=False,
        )
        db.add(admin_user)
        db.flush()
        return organization, admin_user

    if existing_admin.role == AdminRole.SUPER_ADMIN:
        raise HTTPException(
            status_code=409,
            detail="Email richiedente già associata a un super admin.",
        )

    require_no_pending_affiliation_access(db, existing_admin.org_id)
    if existing_admin.deleted_at is not None:
        existing_admin.deleted_at = None

    if existing_admin.org_id not in {None, organization.id} and existing_admin.is_active:
        raise HTTPException(
            status_code=409,
            detail="Email richiedente già associata a un'altra organizzazione.",
        )

    now = utcnow_naive()
    db.query(OrgAdminToken).filter(
        OrgAdminToken.admin_id == existing_admin.id, OrgAdminToken.used_at.is_(None)
    ).update({OrgAdminToken.used_at: now}, synchronize_session=False)
    db.query(OrgAdminSession).filter(
        OrgAdminSession.admin_id == existing_admin.id, OrgAdminSession.revoked_at.is_(None)
    ).update({OrgAdminSession.revoked_at: now}, synchronize_session=False)
    existing_admin.org_id = organization.id
    existing_admin.is_active = False
    existing_admin.role = AdminRole.ORG_ADMIN
    if not existing_admin.password_hash:
        existing_admin.password_hash = ""
    db.flush()
    return organization, existing_admin


def _get_affiliation_for_update(db: Session, application_id: int) -> AffiliationApplication:
    application = db.query(AffiliationApplication).filter(
        AffiliationApplication.id == application_id
    ).with_for_update().first()
    if application is None:
        raise HTTPException(status_code=404, detail="Affiliazione non trovata")
    return application


def _enable_affiliation_access(
    db: Session,
    application: AffiliationApplication,
    organization: Organization,
    org_admin: AdminUser,
    actor_admin_id: int,
) -> None:
    organization.is_active = True
    org_admin.is_active = True
    application.pending_org_admin_id = None
    _invite_org_admin(db, admin=org_admin, organization_name=organization.name)

    referral = application.referral
    if referral is not None and referral.status == ReferralStatus.PENDING.value:
        referral.status = ReferralStatus.APPROVED.value
        referral.approved_at = utcnow_naive()
        _record_affiliation_event(
            db,
            application_id=application.id,
            event_type="referral_approved",
            actor_type="super_admin",
            actor_admin_id=actor_admin_id,
            payload={
                "referral_id": referral.id,
                "referrer_org_id": referral.referrer_org_id,
            },
        )

    enqueue_affiliation_video_job(
        db,
        application_id=application.id,
        mode=AffiliationVideoMode.APPROVED.value,
        payload={"trigger": "activate", "organization_id": organization.id},
    )


def _pause_affiliation_access(db: Session, application: AffiliationApplication) -> None:
    organization = (
        db.get(Organization, application.approved_org_id, with_for_update=True)
        if application.approved_org_id is not None
        else None
    )
    if organization is None or organization.deleted_at is not None:
        raise HTTPException(status_code=409, detail="L’associazione della pratica non è disponibile.")

    applicant_email = _normalize_optional_email(application.applicant_email)
    org_admin = (
        db.query(AdminUser)
        .filter(
            AdminUser.org_id == organization.id,
            AdminUser.role == AdminRole.ORG_ADMIN,
            AdminUser.deleted_at.is_(None),
        )
        .order_by((func.lower(AdminUser.email) == applicant_email).desc(), AdminUser.is_active.desc(), AdminUser.id)
        .with_for_update()
        .first()
    )
    if org_admin is None:
        raise HTTPException(status_code=409, detail="Nessun amministratore da associare alla riattivazione.")

    organization.is_active = False
    org_admin.is_active = False
    application.pending_org_admin_id = org_admin.id


@super_admin_router.get("/affiliations")
def list_affiliations(
    request: Request,
    q: str | None = Query(default=None),
    status: str | None = Query(default=None),
    order: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    _ensure_super_admin(request, db)

    base_query = db.query(AffiliationApplication)
    normalized_q = _normalize_text(q)
    if normalized_q:
        pattern = f"%{normalized_q}%"
        base_query = base_query.filter(
            or_(
                AffiliationApplication.organization_name.ilike(pattern),
                AffiliationApplication.organization_legal_name.ilike(pattern),
                AffiliationApplication.applicant_email.ilike(pattern),
                AffiliationApplication.applicant_full_name.ilike(pattern),
                AffiliationApplication.city.ilike(pattern),
            )
        )

    summary = {
        "total": int(base_query.count()),
        "in_review": int(
            base_query.filter(
                AffiliationApplication.status.in_(
                    [
                        AffiliationApplicationStatus.UNDER_REVIEW.value,
                        AffiliationApplicationStatus.CHANGES_REQUESTED.value,
                    ]
                )
            ).count()
        ),
        "approved": int(
            base_query.filter(
                AffiliationApplication.status == AffiliationApplicationStatus.APPROVED.value
            ).count()
        ),
        "rejected": int(
            base_query.filter(
                AffiliationApplication.status == AffiliationApplicationStatus.REJECTED.value
            ).count()
        ),
        "payment_pending": int(
            base_query.filter(
                AffiliationApplication.payment_status.in_(
                    [
                        AffiliationPaymentStatus.PAYMENT_UNDER_REVIEW.value,
                        AffiliationPaymentStatus.CHECKOUT_PENDING.value,
                    ]
                )
            ).count()
        ),
    }

    query = base_query
    normalized_status = (_normalize_text(status) or "").lower()
    if normalized_status == "todo":
        query = query.filter(
            AffiliationApplication.status.in_(
                [
                    AffiliationApplicationStatus.UNDER_REVIEW.value,
                    AffiliationApplicationStatus.CHANGES_REQUESTED.value,
                ]
            )
        )
    elif normalized_status:
        query = query.filter(AffiliationApplication.status == normalized_status)

    total = int(query.count())
    total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1
    oldest_first = (_normalize_text(order) or "").lower() == "oldest"
    ordering = (
        (
            AffiliationApplication.submitted_at.asc().nullslast(),
            AffiliationApplication.created_at.asc(),
            AffiliationApplication.id.asc(),
        )
        if oldest_first
        else (
            AffiliationApplication.submitted_at.desc().nullslast(),
            AffiliationApplication.created_at.desc(),
            AffiliationApplication.id.desc(),
        )
    )
    items = query.order_by(*ordering).offset((page - 1) * page_size).limit(page_size).all()

    item_ids = [item.id for item in items]
    documents_approved: dict[int, int] = {}
    if item_ids:
        latest_documents: dict[tuple[int, str], tuple[datetime, int, str]] = {}
        document_rows = (
            db.query(
                AffiliationDocument.application_id,
                AffiliationDocument.doc_type,
                AffiliationDocument.status,
                AffiliationDocument.uploaded_at,
                AffiliationDocument.id,
            )
            .filter(AffiliationDocument.application_id.in_(item_ids))
            .all()
        )
        for row in document_rows:
            uploaded_at = row.uploaded_at or datetime.min
            key = (row.application_id, row.doc_type)
            current = latest_documents.get(key)
            if current is None or (uploaded_at, row.id) >= (current[0], current[1]):
                latest_documents[key] = (uploaded_at, row.id, row.status)
        for (application_id, doc_type), (_, _, doc_status) in latest_documents.items():
            if (
                doc_type in REQUIRED_DOCUMENT_TYPES
                and doc_status == AffiliationDocumentStatus.APPROVED.value
            ):
                documents_approved[application_id] = documents_approved.get(application_id, 0) + 1

    return {
        "items": [
            {
                "id": item.id,
                "public_token": None,
                "organization_name": item.organization_name,
                "applicant_full_name": item.applicant_full_name,
                "applicant_email": item.applicant_email,
                "status": item.status,
                "docs_status": item.docs_status,
                "payment_method": item.payment_method,
                "payment_status": item.payment_status,
                "submitted_at": _safe_iso(item.submitted_at),
                "created_at": _safe_iso(item.created_at),
                "can_approve": _can_approve(item),
                "activation_pending": item.pending_org_admin_id is not None,
                "documents_approved": documents_approved.get(item.id, 0),
                "documents_required": len(REQUIRED_DOCUMENT_TYPES),
            }
            for item in items
        ],
        "page": page,
        "page_size": page_size,
        "total": total,
        "total_pages": total_pages,
        "summary": summary,
    }


@super_admin_router.get("/affiliations/{application_id}")
def get_affiliation_detail_admin(
    request: Request,
    application_id: int,
    db: Session = Depends(get_db),
):
    _ensure_super_admin(request, db)
    application = (
        db.query(AffiliationApplication)
        .filter(AffiliationApplication.id == application_id)
        .first()
    )
    if application is None:
        raise HTTPException(status_code=404, detail="Affiliazione non trovata")

    return _serialize_affiliation(
        application,
        include_people=True,
        include_documents=True,
        include_events=True,
        admin_view=True,
    )


@super_admin_router.get("/affiliations/{application_id}/documents/{document_id}")
def download_affiliation_document_admin(
    request: Request,
    application_id: int,
    document_id: int,
    db: Session = Depends(get_db),
):
    _ensure_super_admin(request, db)
    document = (
        db.query(AffiliationDocument)
        .filter(
            AffiliationDocument.id == document_id,
            AffiliationDocument.application_id == application_id,
        )
        .first()
    )
    if document is None:
        raise HTTPException(status_code=404, detail="Documento non trovato")

    full_path = _application_download_path(document)
    filename = document.original_filename or f"{document.doc_type}-{document.id}.pdf"
    return FileResponse(full_path, filename=filename, content_disposition_type="attachment")


@super_admin_router.post("/affiliations/{application_id}/documents/{document_id}/review", dependencies=[Depends(_ensure_recent_super_admin)])
def review_affiliation_document(
    request: Request,
    application_id: int,
    document_id: int,
    body: ReviewAffiliationDocumentBody,
    db: Session = Depends(get_db),
):
    admin = _ensure_super_admin(request, db)
    application = _get_affiliation_for_update(db, application_id)

    if application.status in {
        AffiliationApplicationStatus.APPROVED.value,
        AffiliationApplicationStatus.REJECTED.value,
    }:
        raise HTTPException(
            status_code=409,
            detail="Affiliazione chiusa: review documentale non disponibile.",
        )

    document = (
        db.query(AffiliationDocument)
        .filter(
            AffiliationDocument.id == document_id,
            AffiliationDocument.application_id == application.id,
        )
        .first()
    )
    if document is None:
        raise HTTPException(status_code=404, detail="Documento non trovato")

    normalized_status = (_normalize_text(body.status) or "").lower()
    if normalized_status not in {
        AffiliationDocumentStatus.APPROVED.value,
        AffiliationDocumentStatus.REJECTED.value,
    }:
        raise HTTPException(status_code=400, detail="Status review non valido")

    notes = _normalize_text(body.notes)
    if normalized_status == AffiliationDocumentStatus.REJECTED.value and not notes:
        raise HTTPException(
            status_code=400,
            detail="La nota ? obbligatoria quando un documento viene rifiutato.",
        )

    document.status = normalized_status
    document.review_notes = notes
    document.rejection_note = (
        notes if normalized_status == AffiliationDocumentStatus.REJECTED.value else None
    )
    document.reviewed_at = utcnow_naive()
    document.reviewed_by_admin_id = admin.id

    application.docs_status = _recompute_docs_status(application)
    if application.docs_status == AffiliationDocsStatus.CHANGES_REQUESTED.value:
        application.status = AffiliationApplicationStatus.CHANGES_REQUESTED.value
    elif application.status == AffiliationApplicationStatus.CHANGES_REQUESTED.value:
        application.status = AffiliationApplicationStatus.UNDER_REVIEW.value

    application.reviewed_by_admin_id = admin.id
    application.reviewed_at = utcnow_naive()

    _record_affiliation_event(
        db,
        application_id=application.id,
        event_type="document_reviewed",
        actor_type="super_admin",
        actor_admin_id=admin.id,
        payload={
            "document_id": document.id,
            "doc_type": document.doc_type,
            "status": document.status,
            "notes": notes,
        },
    )
    db.commit()

    return {
        "ok": True,
        "docs_status": application.docs_status,
        "application_status": application.status,
        "document": _serialize_document_admin(application, document),
    }


@super_admin_router.post("/affiliations/{application_id}/payment/verify", dependencies=[Depends(_ensure_recent_super_admin)])
def verify_affiliation_payment(
    request: Request,
    application_id: int,
    body: VerifyAffiliationPaymentBody,
    db: Session = Depends(get_db),
):
    admin = _ensure_super_admin(request, db)
    application = _get_affiliation_for_update(db, application_id)
    if application.status in {
        AffiliationApplicationStatus.DRAFT.value, AffiliationApplicationStatus.REJECTED.value
    }:
        raise HTTPException(status_code=409, detail="Il pagamento non è modificabile in questo stato.")

    payment_method = (application.payment_method or "").strip().lower()
    if payment_method not in MANUAL_PAYMENT_METHODS or application.payment_status == AffiliationPaymentStatus.PAID.value:
        raise HTTPException(
            status_code=400,
            detail="Verifica manuale disponibile solo per bonifico o contanti.",
        )

    payment_status = (
        AffiliationPaymentStatus.VERIFIED.value
        if body.verified
        else AffiliationPaymentStatus.PAYMENT_UNDER_REVIEW.value
    )
    pause_access = (
        not body.verified
        and application.status == AffiliationApplicationStatus.APPROVED.value
        and application.pending_org_admin_id is None
    )
    if pause_access:
        _pause_affiliation_access(db, application)
    elif application.payment_status == payment_status:
        return {
            "ok": True,
            "payment_status": payment_status,
            "can_approve": _can_approve(application),
            "activation_pending": application.pending_org_admin_id is not None,
        }

    notes = _normalize_text(body.notes)
    application.reviewed_by_admin_id = admin.id
    application.reviewed_at = utcnow_naive()
    application.payment_status = payment_status

    if body.verified:
        application.payment_verified_at = utcnow_naive()
        application.payment_verified_by_admin_id = admin.id
    else:
        application.payment_verified_at = None
        application.payment_verified_by_admin_id = None

    _record_affiliation_event(
        db,
        application_id=application.id,
        event_type="payment_reviewed",
        actor_type="super_admin",
        actor_admin_id=admin.id,
        payload={
            "verified": bool(body.verified),
            "payment_status": application.payment_status,
            "notes": notes,
            "access_suspended": pause_access,
        },
    )
    db.commit()

    return {
        "ok": True,
        "payment_status": application.payment_status,
        "can_approve": _can_approve(application),
        "activation_pending": application.pending_org_admin_id is not None,
    }


@super_admin_router.post("/affiliations/{application_id}/request-changes", dependencies=[Depends(_ensure_recent_super_admin)])
def request_affiliation_changes(
    request: Request,
    application_id: int,
    body: AffiliationDecisionBody,
    db: Session = Depends(get_db),
):
    admin = _ensure_super_admin(request, db)
    application = _get_affiliation_for_update(db, application_id)
    if application.status in {
        AffiliationApplicationStatus.APPROVED.value, AffiliationApplicationStatus.REJECTED.value
    }:
        raise HTTPException(status_code=409, detail="Affiliazione chiusa.")

    notes = _normalize_text(body.notes)
    if not notes:
        raise HTTPException(
            status_code=400,
            detail="Inserisci una nota per la richiesta modifiche.",
        )

    application.status = AffiliationApplicationStatus.CHANGES_REQUESTED.value
    application.docs_status = AffiliationDocsStatus.CHANGES_REQUESTED.value
    application.reviewed_at = utcnow_naive()
    application.reviewed_by_admin_id = admin.id
    application.review_notes = notes

    _record_affiliation_event(
        db,
        application_id=application.id,
        event_type="changes_requested",
        actor_type="super_admin",
        actor_admin_id=admin.id,
        payload={"notes": notes},
    )
    db.commit()

    return {
        "ok": True,
        "status": application.status,
        "docs_status": application.docs_status,
    }


@super_admin_router.post("/affiliations/{application_id}/approve", dependencies=[Depends(_ensure_recent_super_admin)])
def approve_affiliation_application(
    request: Request,
    application_id: int,
    body: AffiliationDecisionBody,
    db: Session = Depends(get_db),
):
    admin = _ensure_super_admin(request, db)
    application = _get_affiliation_for_update(db, application_id)

    if application.status == AffiliationApplicationStatus.APPROVED.value:
        return {
            "ok": True,
            "status": application.status,
            "approved_org_id": application.approved_org_id,
            "activation_pending": application.pending_org_admin_id is not None,
        }

    if not _can_approve(application):
        raise HTTPException(
            status_code=409,
            detail="Per approvare serve una pratica in revisione con tutti i documenti verificati.",
        )

    organization, admin_user = _provision_organization_and_admin(
        db,
        application=application,
    )

    notes = _normalize_text(body.notes)
    application.status = AffiliationApplicationStatus.APPROVED.value
    application.approved_at = utcnow_naive()
    application.reviewed_at = utcnow_naive()
    application.reviewed_by_admin_id = admin.id
    application.review_notes = notes
    application.approved_org_id = organization.id
    application.pending_org_admin_id = admin_user.id

    _record_affiliation_event(
        db,
        application_id=application.id,
        event_type="application_approved",
        actor_type="super_admin",
        actor_admin_id=admin.id,
        payload={
            "notes": notes,
            "organization_id": organization.id,
            "org_admin_id": admin_user.id,
            "activation_pending": True,
        },
    )

    audit.log_operation(
        db,
        action="affiliation.approved",
        entity_type="affiliation_application",
        entity_id=application.id,
        actor_admin_id=admin.id,
        actor_role=AdminRole.SUPER_ADMIN.value,
        metadata={
            "organization_id": organization.id,
            "org_admin_id": admin_user.id,
            "activation_pending": True,
        },
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )

    db.commit()

    return {
        "ok": True,
        "status": application.status,
        "approved_org_id": organization.id,
        "org_admin_id": admin_user.id,
        "organization_slug": organization.slug,
        "activation_pending": True,
    }


@super_admin_router.post("/affiliations/{application_id}/activate", dependencies=[Depends(_ensure_recent_super_admin)])
def activate_affiliation_access(
    request: Request,
    application_id: int,
    db: Session = Depends(get_db),
):
    admin = _ensure_super_admin(request, db)
    application = _get_affiliation_for_update(db, application_id)
    if application.status != AffiliationApplicationStatus.APPROVED.value:
        raise HTTPException(status_code=409, detail="La pratica deve essere approvata.")
    if application.pending_org_admin_id is None:
        return {"ok": True, "activation_pending": False}
    if not _payment_is_ok(application):
        raise HTTPException(status_code=409, detail="Verifica il pagamento prima di abilitare l’accesso.")

    organization = (
        db.get(Organization, application.approved_org_id, with_for_update=True)
        if application.approved_org_id is not None
        else None
    )
    org_admin = db.get(AdminUser, application.pending_org_admin_id, with_for_update=True)
    if (
        organization is None
        or organization.deleted_at is not None
        or org_admin is None
        or org_admin.deleted_at is not None
        or org_admin.role != AdminRole.ORG_ADMIN
        or org_admin.org_id != organization.id
    ):
        raise HTTPException(status_code=409, detail="L’associazione o l’account da abilitare non è disponibile.")

    _enable_affiliation_access(db, application, organization, org_admin, admin.id)
    _record_affiliation_event(
        db,
        application_id=application.id,
        event_type="access_activated",
        actor_type="super_admin",
        actor_admin_id=admin.id,
        payload={"organization_id": organization.id, "org_admin_id": org_admin.id},
    )
    audit.log_operation(
        db,
        action="affiliation.access_activated",
        entity_type="affiliation_application",
        entity_id=application.id,
        actor_admin_id=admin.id,
        actor_role=AdminRole.SUPER_ADMIN.value,
        metadata={"organization_id": organization.id, "org_admin_id": org_admin.id},
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()
    return {"ok": True, "activation_pending": False}


@super_admin_router.post("/affiliations/{application_id}/reject", dependencies=[Depends(_ensure_recent_super_admin)])
def reject_affiliation_application(
    request: Request,
    application_id: int,
    body: AffiliationDecisionBody,
    db: Session = Depends(get_db),
):
    admin = _ensure_super_admin(request, db)
    application = _get_affiliation_for_update(db, application_id)
    if application.status == AffiliationApplicationStatus.APPROVED.value:
        raise HTTPException(status_code=409, detail="La pratica è già approvata.")

    notes = _normalize_text(body.notes)
    if not notes:
        raise HTTPException(
            status_code=400,
            detail="Inserisci una nota di rifiuto.",
        )

    application.status = AffiliationApplicationStatus.REJECTED.value
    application.rejected_at = utcnow_naive()
    application.reviewed_at = utcnow_naive()
    application.reviewed_by_admin_id = admin.id
    application.review_notes = notes

    _record_affiliation_event(
        db,
        application_id=application.id,
        event_type="application_rejected",
        actor_type="super_admin",
        actor_admin_id=admin.id,
        payload={"notes": notes},
    )

    audit.log_operation(
        db,
        action="affiliation.rejected",
        entity_type="affiliation_application",
        entity_id=application.id,
        actor_admin_id=admin.id,
        actor_role=AdminRole.SUPER_ADMIN.value,
        metadata={"notes": notes},
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )

    db.commit()

    return {
        "ok": True,
        "status": application.status,
    }


@super_admin_router.delete("/affiliations/{application_id}", dependencies=[Depends(_ensure_recent_super_admin)])
def delete_affiliation_draft(
    request: Request,
    application_id: int,
    db: Session = Depends(get_db),
):
    admin = _ensure_super_admin(request, db)
    application = (
        db.query(AffiliationApplication)
        .filter(AffiliationApplication.id == application_id)
        .first()
    )
    if application is None:
        raise HTTPException(status_code=404, detail="Affiliazione non trovata")

    if application.status != AffiliationApplicationStatus.DRAFT.value:
        raise HTTPException(
            status_code=409,
            detail="Eliminazione consentita solo per pratiche in bozza.",
        )

    if application.submitted_at is not None:
        raise HTTPException(
            status_code=409,
            detail="La pratica risulta già inviata e non può essere eliminata.",
        )

    for document in list(application.documents or []):
        enqueue_file_deletion(db, document.rel_path)
    db.delete(application)

    audit.log_operation(
        db,
        action="affiliation.draft_deleted",
        entity_type="affiliation_application",
        entity_id=application_id,
        actor_admin_id=admin.id,
        actor_role=AdminRole.SUPER_ADMIN.value,
        metadata={},
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()
    return {"ok": True, "deleted_id": application_id}


@super_admin_router.post("/affiliations/video-jobs/run")
def run_affiliation_video_jobs(
    request: Request,
    body: RunAffiliationVideoBody,
    db: Session = Depends(get_db),
):
    _ensure_super_admin(request, db)
    stats = process_video_jobs_once(limit=body.limit)
    return {"ok": True, "stats": stats}


@associations_router.get("/organizations-unified")
def list_organizations_unified(
    request: Request,
    q: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    _ensure_super_admin(request, db)
    normalized_q = _normalize_text(q)

    org_query = db.query(Organization)
    if normalized_q:
        pattern = f"%{normalized_q}%"
        org_query = org_query.filter(
            or_(
                Organization.name.ilike(pattern),
                Organization.slug.ilike(pattern),
                Organization.email.ilike(pattern),
            )
        )
    organizations = org_query.all()

    affiliation_query = db.query(AffiliationApplication).filter(
        AffiliationApplication.status.in_(
            [
                AffiliationApplicationStatus.UNDER_REVIEW.value,
                AffiliationApplicationStatus.CHANGES_REQUESTED.value,
            ]
        )
    )
    if normalized_q:
        pattern = f"%{normalized_q}%"
        affiliation_query = affiliation_query.filter(
            or_(
                AffiliationApplication.organization_name.ilike(pattern),
                AffiliationApplication.organization_legal_name.ilike(pattern),
                AffiliationApplication.applicant_email.ilike(pattern),
            )
        )
    pending_affiliations = affiliation_query.all()

    merged: list[dict[str, Any]] = []
    for org in organizations:
        merged.append(
            {
                "entity_type": "organization",
                "id": org.id,
                "name": org.name,
                "slug": org.slug,
                "email": org.email,
                "city": org.city,
                "status_label": "Attiva" if org.is_active else "Disattivata",
                "created_at": _safe_iso(org.created_at),
                "sort_date": org.created_at or datetime.min,
            }
        )

    for item in pending_affiliations:
        merged.append(
            {
                "entity_type": "affiliation_pending",
                "id": item.id,
                "name": item.organization_name or item.organization_legal_name,
                "slug": None,
                "email": item.applicant_email,
                "city": item.city,
                "status_label": "In revisione",
                "created_at": _safe_iso(item.submitted_at or item.created_at),
                "sort_date": item.submitted_at or item.created_at or datetime.min,
            }
        )

    merged.sort(key=lambda entry: entry["sort_date"], reverse=True)
    total = len(merged)
    total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1
    start = (page - 1) * page_size
    end = start + page_size

    items = []
    for entry in merged[start:end]:
        payload = dict(entry)
        payload.pop("sort_date", None)
        items.append(payload)

    return {
        "items": items,
        "page": page,
        "page_size": page_size,
        "total": total,
        "total_pages": total_pages,
    }
