from __future__ import annotations

import hashlib
import hmac
import json
import logging
import math
import os
import re
import secrets
import time
import unicodedata
from datetime import datetime, timedelta
from typing import Any

import requests
from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import audit
from app.config import settings
from app.db import get_db
from app.middleware import get_client_ip
from app.models import (
    AdminRole,
    AdminUser,
    Organization,
    OrgAdminSession,
    OrgAdminToken,
)
from app.models_affiliation import (
    AffiliationApplication,
    AffiliationApplicationStatus,
    AffiliationDocument,
    AffiliationDocumentStatus,
    AffiliationDocsStatus,
    AffiliationEvent,
    AffiliationPaymentMethod,
    AffiliationPaymentStatus,
    AffiliationPerson,
    AffiliationVideoMode,
    Referral,
    ReferralStatus,
)
from app.services.affiliation_access import require_no_pending_affiliation_access
from app.services.affiliation_telegram import enqueue_affiliation_telegram_notification
from app.services.affiliation_video import (
    enqueue_affiliation_video_job,
    public_welcome_video_url,
    process_video_jobs_once,
    resolve_welcome_video_state,
    serialize_video_job,
)
from app.services.affiliation_capability import (
    AFFILIATION_PUBLIC_TOKEN_TTL_DAYS,
    AffiliationCapabilityIntegrityError,
    affiliation_capability_is_expired,
    affiliation_public_token,
    affiliation_public_token_hash,
    initialize_affiliation_capability,
)
from app.services.affiliation_identity import (
    build_affiliation_idempotency_key,
    normalize_affiliation_email,
    sync_affiliation_identity_fields,
)
from app.services.email_outbox import build_email_payload, enqueue_email
from app.services.file_deletion import enqueue_file_deletion
from app.services.org_admin_welcome_guide import build_org_admin_welcome_email_payload
from app.services.super_admin_auth import require_recent_step_up, resolve_super_admin_session
from app.services.system_email_layout import build_system_email_html
from app.utils import generate_token, hash_token, save_upload_file

logger = logging.getLogger(__name__)

router = APIRouter()
super_admin_router = APIRouter(prefix="/api/super-admin")
associations_router = APIRouter(prefix="/api/admin")


def ensure_public_affiliation_enabled() -> None:
    if settings.AFFILIAZIONE_ENABLED:
        return
    raise HTTPException(status_code=404, detail="Affiliazione non disponibile")

REQUIRED_DOCUMENT_TYPES = [
    "statuto",
    "atto_costitutivo",
    "documento_presidente",
    "codice_fiscale_presidente",
    "documento_vicepresidente",
    "documento_segretario_tesoriere",
]
REQUIRED_PEOPLE_ROLES = ["presidente", "segretario", "tesoriere"]

MANUAL_PAYMENT_METHODS = {
    AffiliationPaymentMethod.BANK_TRANSFER.value,
    AffiliationPaymentMethod.CASH.value,
}

REUSABLE_AFFILIATION_STATUSES = {
    AffiliationApplicationStatus.DRAFT.value,
    AffiliationApplicationStatus.CHANGES_REQUESTED.value,
    AffiliationApplicationStatus.UNDER_REVIEW.value,
    AffiliationApplicationStatus.APPROVED.value,
    AffiliationApplicationStatus.REJECTED.value,
}

ACTIVE_IDEMPOTENT_AFFILIATION_STATUSES = {
    AffiliationApplicationStatus.DRAFT.value,
    AffiliationApplicationStatus.CHANGES_REQUESTED.value,
    AffiliationApplicationStatus.UNDER_REVIEW.value,
}

AFFILIATION_RESUME_LOOKBACK_DAYS = AFFILIATION_PUBLIC_TOKEN_TTL_DAYS

AFFILIATION_RESUME_TOKEN_HEADER = "X-Affiliation-Draft-Token"
AFFILIATION_TERMS_VERSION = "2026-12-04"
AFFILIATION_RESUME_CONFLICT_DETAIL = (
    "Impossibile creare o riprendere la bozza con questi dati. "
    "Usa il link di ripresa già ricevuto."
)

PAYMENT_OK_STATUSES = {
    AffiliationPaymentStatus.PAID.value,
    AffiliationPaymentStatus.VERIFIED.value,
}


class CreateAffiliationDraftBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    applicant_email: EmailStr | None = None
    organization_name: str | None = None
    organization_legal_name: str | None = None
    tax_code: str | None = None
    vat_number: str | None = None
    referral_slug: str | None = None


class PatchAffiliationDraftBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    organization_name: str | None = None
    organization_legal_name: str | None = None
    organization_slug_candidate: str | None = None
    tax_code: str | None = None
    vat_number: str | None = None
    address_line1: str | None = None
    address_line2: str | None = None
    city: str | None = None
    province: str | None = None
    postal_code: str | None = None
    country: str | None = None
    applicant_full_name: str | None = None
    applicant_email: EmailStr | None = None
    applicant_phone: str | None = None
    notes: str | None = None
    payment_method: str | None = None
    manual_preferred_date: str | None = None
    manual_preferred_time: str | None = None
    manual_contact: str | None = None


class SubmitAffiliationDraftBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    terms_version: str
    quoted_fee_cents: int | None = Field(ge=1)


class AffiliationPersonInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: str
    full_name: str | None = None
    email: EmailStr | None = None
    phone: str | None = None
    fiscal_code: str | None = None


class ReplaceAffiliationPeopleBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: list[AffiliationPersonInput] = Field(default_factory=list)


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


def _safe_iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    return value.isoformat()


def _normalize_text(value: str | None) -> str | None:
    if value is None:
        return None
    normalized = value.strip()
    return normalized or None


def _normalize_payment_method(value: str | None) -> str | None:
    normalized = (value or "").strip().lower()
    if not normalized:
        return None
    aliases = {
        "stripe": AffiliationPaymentMethod.STRIPE.value,
        "card": AffiliationPaymentMethod.STRIPE.value,
        "bonifico": AffiliationPaymentMethod.BANK_TRANSFER.value,
        "bank_transfer": AffiliationPaymentMethod.BANK_TRANSFER.value,
        "contanti": AffiliationPaymentMethod.CASH.value,
        "cash": AffiliationPaymentMethod.CASH.value,
    }
    result = aliases.get(normalized)
    if result is None:
        raise HTTPException(
            status_code=400,
            detail="Metodo pagamento non valido. Valori ammessi: stripe, bank_transfer, cash.",
        )
    return result


def _resolve_frontend_base(request: Request) -> str:
    configured = (settings.FRONTEND_URL or "").strip().rstrip("/")
    if configured:
        return configured
    return str(request.base_url).rstrip("/")


def _normalize_optional_email(value: str | None) -> str | None:
    return normalize_affiliation_email(value)


def _sync_application_identity(application: AffiliationApplication) -> None:
    sync_affiliation_identity_fields(application)


def _find_application_by_identity(
    db: Session,
    *,
    applicant_email: str | None,
    organization_name: str | None,
    organization_legal_name: str | None = None,
    tax_code: str | None = None,
    vat_number: str | None = None,
    fallback_idempotency_key: str | None = None,
    exclude_application_id: int | None = None,
) -> AffiliationApplication | None:
    identity_key = build_affiliation_idempotency_key(
        applicant_email=applicant_email,
        organization_name=organization_name,
        organization_legal_name=organization_legal_name,
        tax_code=tax_code,
        vat_number=vat_number,
        fallback_idempotency_key=fallback_idempotency_key,
    )
    if not identity_key:
        return None

    query = db.query(AffiliationApplication).filter(
        AffiliationApplication.idempotency_key == identity_key,
        AffiliationApplication.status.in_(tuple(REUSABLE_AFFILIATION_STATUSES)),
        AffiliationApplication.created_at
        >= datetime.utcnow() - timedelta(days=AFFILIATION_RESUME_LOOKBACK_DAYS),
    )
    if exclude_application_id is not None:
        query = query.filter(AffiliationApplication.id != exclude_application_id)

    return query.order_by(
        AffiliationApplication.updated_at.desc(),
        AffiliationApplication.created_at.desc(),
        AffiliationApplication.id.desc(),
    ).first()


def _attach_referral_if_missing(
    db: Session,
    *,
    application: AffiliationApplication,
    referrer_org: Organization | None,
    normalized_referral_slug: str | None,
) -> None:
    if application.referral is not None:
        return
    if referrer_org is not None:
        db.add(
            Referral(
                referrer_org_id=referrer_org.id,
                application_id=application.id,
                status=ReferralStatus.PENDING.value,
            )
        )
        db.flush()
        _record_affiliation_event(
            db,
            application_id=application.id,
            event_type="referral_attached",
            actor_type="public",
            payload={
                "referrer_org_id": referrer_org.id,
                "referrer_org_slug": referrer_org.slug,
                "referrer_org_name": referrer_org.name,
            },
        )
        return

    if normalized_referral_slug:
        _record_affiliation_event(
            db,
            application_id=application.id,
            event_type="referral_ignored",
            actor_type="public",
            payload={"ref_slug": normalized_referral_slug},
        )


def _find_latest_video_job(application: AffiliationApplication) -> Any | None:
    if not application.video_jobs:
        return None
    return sorted(
        application.video_jobs,
        key=lambda job: (job.requested_at or datetime.min, job.id or 0),
        reverse=True,
    )[0]


def _resolve_video_mode_for_application(application: AffiliationApplication) -> str:
    if application.pending_org_admin_id is not None:
        return AffiliationVideoMode.PAYMENT_PENDING.value
    if (application.status or "").strip().lower() == AffiliationApplicationStatus.APPROVED.value:
        return AffiliationVideoMode.APPROVED.value

    try:
        payment_method = _normalize_payment_method(application.payment_method)
    except HTTPException:
        payment_method = None
    payment_status = (application.payment_status or "").strip().lower()
    if (
        payment_method in MANUAL_PAYMENT_METHODS
        and payment_status not in PAYMENT_OK_STATUSES
    ):
        return AffiliationVideoMode.PAYMENT_PENDING.value

    return AffiliationVideoMode.REVIEW.value


def _build_affiliation_submit_response(
    application: AffiliationApplication,
    *,
    message: str | None = None,
) -> dict[str, Any]:
    latest_video_job = _find_latest_video_job(application)

    if message is None:
        if application.status == AffiliationApplicationStatus.APPROVED.value:
            message = (
                "Affiliazione approvata, accesso in sospeso"
                if application.pending_org_admin_id is not None
                else "Affiliazione approvata"
            )
        elif application.status == AffiliationApplicationStatus.REJECTED.value:
            message = "Richiesta respinta"
        elif application.payment_method in MANUAL_PAYMENT_METHODS:
            message = "Ti contatteremo per conferma"
        elif application.payment_status == AffiliationPaymentStatus.PAID.value:
            message = "Pagamento ricevuto, documenti in revisione"
        else:
            message = "Pagamento in attesa, documenti in revisione"

    return {
        "ok": True,
        "status": application.status,
        "payment_status": application.payment_status,
        "message": message,
        "next_steps": [
            "Richiesta inviata",
            message,
            "Riceverai l’invito dopo l’abilitazione dell’accesso",
        ],
        "latest_video_job": serialize_video_job(latest_video_job),
        "application": _serialize_affiliation(
            application,
            include_people=True,
            include_documents=True,
            include_events=False,
            admin_view=False,
        ),
    }


def _submit_validation_issues(application: AffiliationApplication) -> list[dict[str, Any]]:
    issues: list[dict[str, Any]] = []

    def add_issue(*, field: str, step: int, message: str) -> None:
        issues.append({"field": field, "step": step, "message": message})

    if not _normalize_text(application.organization_name):
        add_issue(
            field="organization_name",
            step=1,
            message="Inserisci il nome dell'associazione.",
        )
    if not _normalize_text(application.applicant_full_name):
        add_issue(
            field="applicant_full_name",
            step=1,
            message="Inserisci il nome del referente.",
        )
    if not _normalize_text(application.applicant_email):
        add_issue(
            field="applicant_email",
            step=1,
            message="Inserisci l'email del referente.",
        )
    if not _normalize_text(application.applicant_phone):
        add_issue(
            field="applicant_phone",
            step=1,
            message="Inserisci il telefono del referente.",
        )

    people_by_role = {
        (item.role or "").strip().lower(): item
        for item in (application.people or [])
    }
    for role in REQUIRED_PEOPLE_ROLES:
        person = people_by_role.get(role)
        if person is None or not _normalize_text(person.full_name):
            add_issue(
                field=f"people.{role}.full_name",
                step=2,
                message=f"Compila il nominativo del ruolo {role}.",
            )
        if person is None or not _normalize_text(person.email):
            add_issue(
                field=f"people.{role}.email",
                step=2,
                message=f"Compila l'email del ruolo {role}.",
            )

    latest_docs = _latest_documents_by_type(list(application.documents or []))
    for doc_type in REQUIRED_DOCUMENT_TYPES:
        if latest_docs.get(doc_type) is not None:
            continue
        add_issue(
            field=f"documents.{doc_type}",
            step=3,
            message=f"Documento obbligatorio mancante: {doc_type}.",
        )

    payment_method_invalid = False
    try:
        normalized_payment_method = _normalize_payment_method(application.payment_method)
    except HTTPException:
        payment_method_invalid = True
        normalized_payment_method = None
        add_issue(
            field="payment_method",
            step=4,
            message="Metodo di pagamento non valido. Seleziona Bonifico o Contanti.",
        )
    if normalized_payment_method is None and not payment_method_invalid:
        add_issue(
            field="payment_method",
            step=4,
            message="Seleziona un metodo di pagamento.",
        )
    else:
        if (
            normalized_payment_method == AffiliationPaymentMethod.STRIPE.value
            and not settings.STRIPE_ENABLED
        ):
            add_issue(
                field="payment_method",
                step=4,
                message="Pagamento con carta non disponibile. Seleziona Bonifico o Contanti.",
            )
        if normalized_payment_method in MANUAL_PAYMENT_METHODS and not _normalize_text(
            application.manual_contact
        ):
            add_issue(
                field="manual_contact",
                step=4,
                message="Inserisci un contatto operativo per il pagamento manuale.",
            )

    return issues


def _latest_documents_by_type(
    documents: list[AffiliationDocument],
) -> dict[str, AffiliationDocument]:
    latest: dict[str, AffiliationDocument] = {}
    for doc in sorted(
        documents,
        key=lambda item: (item.uploaded_at or datetime.min, item.id or 0),
    ):
        latest[doc.doc_type] = doc
    return latest


def _recompute_docs_status(application: AffiliationApplication) -> str:
    latest_docs = _latest_documents_by_type(list(application.documents or []))
    statuses: list[str | None] = [
        latest_docs.get(doc_type).status if latest_docs.get(doc_type) else None
        for doc_type in REQUIRED_DOCUMENT_TYPES
    ]

    if any(status == AffiliationDocumentStatus.REJECTED.value for status in statuses):
        return AffiliationDocsStatus.CHANGES_REQUESTED.value

    if all(status == AffiliationDocumentStatus.APPROVED.value for status in statuses):
        return AffiliationDocsStatus.OK.value

    return AffiliationDocsStatus.PENDING.value


def _payment_is_ok(application: AffiliationApplication) -> bool:
    return (application.payment_status or "").strip().lower() in PAYMENT_OK_STATUSES


def _affiliation_fee_cents(application: AffiliationApplication) -> int:
    if (
        application.status == AffiliationApplicationStatus.DRAFT.value
        and application.submitted_at is None
        and not application.stripe_checkout_session_id
        and not _payment_is_ok(application)
    ):
        return int(settings.STRIPE_AFFILIATION_PRICE_CENTS)
    return int(application.payment_amount_cents or 0)


def _can_approve(application: AffiliationApplication) -> bool:
    return (
        application.status == AffiliationApplicationStatus.UNDER_REVIEW.value
        and application.docs_status == AffiliationDocsStatus.OK.value
    )


def _ensure_super_admin(request: Request, db: Session) -> AdminUser:
    return resolve_super_admin_session(request, db).admin


def _ensure_recent_super_admin(
    request: Request,
    db: Session = Depends(get_db),
) -> AdminUser:
    return require_recent_step_up(request, db).admin


def _find_application_by_token(
    db: Session, public_token: str, *, for_update: bool = False
) -> AffiliationApplication:
    token_hash = affiliation_public_token_hash(public_token)
    query = db.query(AffiliationApplication).filter(
        or_(
            AffiliationApplication.public_token_hash == token_hash,
            (
                AffiliationApplication.public_token_hash.is_(None)
                & (AffiliationApplication.public_token == public_token)
            ),
        )
    )
    if for_update:
        query = query.with_for_update()
    application = query.first()
    if application is None:
        raise HTTPException(status_code=404, detail="Bozza affiliazione non trovata")
    try:
        expected_token = affiliation_public_token(application)
    except AffiliationCapabilityIntegrityError:
        logger.exception(
            "affiliation_capability_integrity_error application_id=%s",
            application.id,
        )
        raise HTTPException(status_code=404, detail="Bozza affiliazione non trovata")
    if not hmac.compare_digest(expected_token, public_token):
        raise HTTPException(status_code=404, detail="Bozza affiliazione non trovata")
    if affiliation_capability_is_expired(application):
        raise HTTPException(
            status_code=410,
            detail="Il link della bozza di affiliazione è scaduto.",
        )
    return application


def _require_reusable_application_capability(
    application: AffiliationApplication,
    presented_token: str | None,
) -> str:
    """Return the bearer only when the caller already possesses it.

    Affiliation identity fields are an idempotency aid, not an authentication
    factor: they are often public or easy to guess.  Keep every failure
    deliberately identical so the endpoint cannot expose another applicant's
    draft or reconstruct its capability from identity data alone.
    """

    candidate = (presented_token or "").strip()
    if not candidate or len(candidate) > 128:
        raise HTTPException(status_code=409, detail=AFFILIATION_RESUME_CONFLICT_DETAIL)

    try:
        expected_token = affiliation_public_token(application)
    except AffiliationCapabilityIntegrityError:
        logger.error(
            "affiliation_reuse_capability_integrity_error application_id=%s",
            application.id,
        )
        raise HTTPException(status_code=409, detail=AFFILIATION_RESUME_CONFLICT_DETAIL)

    if affiliation_capability_is_expired(application) or not hmac.compare_digest(
        expected_token,
        candidate,
    ):
        raise HTTPException(status_code=409, detail=AFFILIATION_RESUME_CONFLICT_DETAIL)
    return expected_token


def _record_affiliation_event(
    db: Session,
    *,
    application_id: int,
    event_type: str,
    actor_type: str,
    actor_admin_id: int | None = None,
    payload: dict[str, Any] | None = None,
) -> AffiliationEvent:
    event = AffiliationEvent(
        application_id=application_id,
        event_type=event_type,
        actor_type=actor_type,
        actor_admin_id=actor_admin_id,
        payload_json=payload or {},
    )
    db.add(event)
    db.flush()
    return event


def _serialize_person(item: AffiliationPerson) -> dict[str, Any]:
    return {
        "id": item.id,
        "role": item.role,
        "full_name": item.full_name,
        "email": item.email,
        "phone": item.phone,
        "fiscal_code": item.fiscal_code,
        "created_at": _safe_iso(item.created_at),
        "updated_at": _safe_iso(item.updated_at),
    }


def _serialize_document_public(
    application: AffiliationApplication,
    document: AffiliationDocument,
) -> dict[str, Any]:
    public_token = affiliation_public_token(application)
    return {
        "id": document.id,
        "doc_type": document.doc_type,
        "filename": document.original_filename,
        "mime_type": document.mime_type,
        "size_bytes": document.size_bytes,
        "status": document.status,
        "review_notes": document.review_notes,
        "rejection_note": document.rejection_note,
        "uploaded_at": _safe_iso(document.uploaded_at),
        "reviewed_at": _safe_iso(document.reviewed_at),
        "download_url": f"/api/affiliazione/draft/{public_token}/documents/{document.id}",
    }


def _serialize_document_admin(
    application: AffiliationApplication,
    document: AffiliationDocument,
) -> dict[str, Any]:
    payload = _serialize_document_public(application, document)
    payload["download_url"] = (
        f"/api/super-admin/affiliations/{application.id}/documents/{document.id}"
    )
    return payload


def _serialize_event(item: AffiliationEvent) -> dict[str, Any]:
    return {
        "id": item.id,
        "event_type": item.event_type,
        "actor_type": item.actor_type,
        "actor_admin_id": item.actor_admin_id,
        "payload": item.payload_json or {},
        "created_at": _safe_iso(item.created_at),
    }


def _serialize_referral(item: Referral | None) -> dict[str, Any] | None:
    if item is None:
        return None
    referrer = item.referrer_organization
    wheel_spun_at = item.wheel_spun_at or item.rewarded_at
    wheel_result = item.wheel_result
    if wheel_result is None and item.reward_title:
        wheel_result = {
            "code": item.reward_code,
            "title": item.reward_title,
            "description": item.reward_description,
            "delivery_timing": item.reward_delivery_timing,
        }
    application_status = (item.application.status or "").strip().lower() if item.application else ""
    wheel_enabled = (
        application_status == AffiliationApplicationStatus.APPROVED.value
        and (item.status or "").strip().lower() == ReferralStatus.APPROVED.value
    )
    return {
        "id": item.id,
        "referrer_org_id": item.referrer_org_id,
        "referrer_org_slug": referrer.slug if referrer else None,
        "referrer_org_name": referrer.name if referrer else None,
        "status": item.status,
        "wheel_enabled": wheel_enabled,
        "created_at": _safe_iso(item.created_at),
        "approved_at": _safe_iso(item.approved_at),
        "rewarded_at": _safe_iso(item.rewarded_at),
        "wheel_spun_at": _safe_iso(wheel_spun_at),
        "wheel_spun_by_org_admin_id": item.wheel_spun_by_org_admin_id,
        "reward_code": item.reward_code,
        "reward_title": item.reward_title,
        "reward_description": item.reward_description,
        "reward_delivery_timing": item.reward_delivery_timing,
        "wheel_result": wheel_result,
    }


def _payment_reference_code(application: AffiliationApplication) -> str:
    return f"AFF-{application.id:06d}"


def _queue_affiliation_submission_notification(
    db: Session, application: AffiliationApplication, *, event_id: int
) -> None:
    reference = _payment_reference_code(application)
    title = "Richiesta di affiliazione da esaminare"
    payment_label = "Confermato" if _payment_is_ok(application) else "Non confermato"
    frontend_base = (settings.FRONTEND_URL or settings.BASE_URL or "").strip().rstrip("/")
    review_url = f"{frontend_base}/super-admin/affiliazioni?applicationId={application.id}"
    enqueue_affiliation_telegram_notification(
        db,
        event_id=event_id,
        application_id=application.id,
        organization_name=application.organization_name,
        payment_label=payment_label,
        review_url=review_url,
    )

    recipient = (settings.SUPER_ADMIN_EMAIL or "").strip()
    if not recipient:
        logger.warning(
            "affiliation_notification_skipped application_id=%s reason=missing_super_admin_email",
            application.id,
        )
        return

    enqueue_email(
        db,
        email_type="affiliation_application_submitted",
        to_email=recipient,
        subject=f"{title} · {reference}",
        payload=build_email_payload(
            text_body=(
                f"{title} · {reference}\n\n"
                f"Associazione: {application.organization_name}\n"
                f"Pagamento: {payment_label}\n\n"
                f"Apri Affiliazioni: {review_url}"
            ),
            html_body=build_system_email_html(
                title=title,
                eyebrow=reference,
                organization_name=application.organization_name,
                body="La richiesta è pronta per la revisione della segreteria.",
                details=[("Pagamento", payment_label)],
                cta_url=review_url,
                cta_label="Apri Affiliazioni",
            ),
            meta={"application_id": application.id},
        ),
        priority=3,
        dedupe_key=f"affiliation_application_submitted:{event_id}",
    )


def _serialize_affiliation(
    application: AffiliationApplication,
    *,
    include_people: bool,
    include_documents: bool,
    include_events: bool,
    admin_view: bool,
) -> dict[str, Any]:
    public_token = None if admin_view else affiliation_public_token(application)
    fee_cents = _affiliation_fee_cents(application)
    latest_docs_map = _latest_documents_by_type(list(application.documents or []))
    latest_docs = list(latest_docs_map.values())
    latest_video_job = _find_latest_video_job(application)
    welcome_video_state = resolve_welcome_video_state(
        application_id=application.id,
        latest_job=latest_video_job,
    )

    payload: dict[str, Any] = {
        "id": application.id,
        "public_token": public_token,
        "status": application.status,
        "docs_status": application.docs_status,
        "payment_method": application.payment_method,
        "payment_status": application.payment_status,
        "payment_amount_cents": fee_cents,
        "organization_name": application.organization_name,
        "organization_legal_name": application.organization_legal_name,
        "organization_slug_candidate": application.organization_slug_candidate,
        "tax_code": application.tax_code,
        "vat_number": application.vat_number,
        "address_line1": application.address_line1,
        "address_line2": application.address_line2,
        "city": application.city,
        "province": application.province,
        "postal_code": application.postal_code,
        "country": application.country,
        "applicant_full_name": application.applicant_full_name,
        "applicant_email": application.applicant_email,
        "applicant_phone": application.applicant_phone,
        "notes": application.notes,
        "manual_preferred_date": application.manual_preferred_date,
        "manual_preferred_time": application.manual_preferred_time,
        "manual_contact": application.manual_contact,
        "submitted_at": _safe_iso(application.submitted_at),
        "reviewed_at": _safe_iso(application.reviewed_at),
        "review_notes": application.review_notes,
        "approved_at": _safe_iso(application.approved_at),
        "rejected_at": _safe_iso(application.rejected_at),
        "approved_org_id": application.approved_org_id,
        "activation_pending": application.pending_org_admin_id is not None,
        "created_at": _safe_iso(application.created_at),
        "updated_at": _safe_iso(application.updated_at),
        "required_document_types": REQUIRED_DOCUMENT_TYPES,
        "resume_url": (
            None
            if admin_view
            else f"/affiliazione?token={public_token}"
        ),
        "payment_config": {
            "stripe_enabled": bool(settings.STRIPE_ENABLED),
            "fee_amount": fee_cents / 100 if fee_cents > 0 else None,
            "fee_amount_cents": fee_cents if fee_cents > 0 else None,
            "fee_currency": settings.AFFILIATION_FEE_CURRENCY or "EUR",
            "payment_enabled": fee_cents > 0,
            "bank_iban": settings.AFFILIATION_BANK_IBAN,
            "bank_causale_prefix": settings.AFFILIATION_BANK_CAUSALE_PREFIX,
            "cash_location": settings.AFFILIATION_CASH_LOCATION,
            "reference_code": _payment_reference_code(application),
        },
        "can_approve": _can_approve(application),
        "latest_video_job": serialize_video_job(latest_video_job),
        "welcome_video_url": welcome_video_state["welcome_video_url"],
        "welcome_video_ready": welcome_video_state["welcome_video_ready"],
        "welcome_video_error": welcome_video_state["welcome_video_error"],
        "referral": _serialize_referral(application.referral),
    }

    if include_people:
        payload["people"] = [_serialize_person(item) for item in (application.people or [])]

    if include_documents:
        serializer = _serialize_document_admin if admin_view else _serialize_document_public
        payload["documents"] = [
            serializer(application, item)
            for item in sorted(latest_docs, key=lambda document: document.doc_type)
        ]

    if include_events:
        payload["events"] = [
            _serialize_event(item)
            for item in sorted(
                application.events or [],
                key=lambda event: (event.created_at or datetime.min, event.id or 0),
                reverse=True,
            )
        ]
        payload["video_jobs"] = [
            serialize_video_job(item)
            for item in sorted(
                application.video_jobs or [],
                key=lambda job: (job.requested_at or datetime.min, job.id or 0),
                reverse=True,
            )
        ]

    return payload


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


def _application_download_path(document: AffiliationDocument) -> str:
    full_path = os.path.join(settings.UPLOAD_DIR, document.rel_path)
    if not os.path.exists(full_path):
        raise HTTPException(status_code=404, detail="File documento non trovato")
    return full_path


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
        expires_at=datetime.utcnow() + timedelta(minutes=settings.LOGIN_TOKEN_EXPIRE_MINUTES),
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

    now = datetime.utcnow()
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
        referral.approved_at = datetime.utcnow()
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


def _verify_stripe_webhook_signature(raw_payload: bytes, signature_header: str) -> None:
    webhook_secret = (settings.STRIPE_WEBHOOK_SECRET or "").strip()
    if not webhook_secret:
        raise HTTPException(status_code=503, detail="Stripe non configurato. Usa Bonifico o Contanti.")

    if not signature_header:
        raise HTTPException(status_code=400, detail="Stripe-Signature mancante")

    parts = [part.strip() for part in signature_header.split(",") if "=" in part]
    timestamp: str | None = None
    signatures: list[str] = []
    for part in parts:
        key, value = part.split("=", 1)
        if key == "t":
            timestamp = value
        elif key == "v1":
            signatures.append(value)

    if not timestamp or not signatures:
        raise HTTPException(status_code=400, detail="Firma Stripe non valida")

    try:
        timestamp_value = int(timestamp)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Timestamp Stripe non valido") from exc

    if abs(int(time.time()) - timestamp_value) > 300:
        raise HTTPException(status_code=400, detail="Webhook Stripe scaduto")

    signed_payload = f"{timestamp}.{raw_payload.decode('utf-8')}".encode("utf-8")
    expected_signature = hmac.new(
        webhook_secret.encode("utf-8"),
        signed_payload,
        hashlib.sha256,
    ).hexdigest()

    if not any(hmac.compare_digest(expected_signature, value) for value in signatures):
        raise HTTPException(status_code=400, detail="Firma Stripe non valida")


def _require_stripe_enabled_for_public() -> None:
    if settings.STRIPE_ENABLED:
        return
    raise HTTPException(
        status_code=503,
        detail="Stripe non configurato. Usa Bonifico o Contanti.",
    )


def _create_stripe_checkout_session(
    *,
    application: AffiliationApplication,
    request: Request,
    idempotency_key: str | None = None,
) -> dict[str, Any]:
    _require_stripe_enabled_for_public()
    stripe_secret_key = (settings.STRIPE_SECRET_KEY or "").strip()
    stripe_price_id = (settings.STRIPE_PRICE_ID or "").strip()

    frontend_base = _resolve_frontend_base(request)
    public_token = affiliation_public_token(application)
    success_url = (
        f"{frontend_base}/affiliazione?token={public_token}&stripe=success"
    )
    cancel_url = (
        f"{frontend_base}/affiliazione?token={public_token}&stripe=cancel"
    )

    body = {
        "mode": "payment",
        "success_url": success_url,
        "cancel_url": cancel_url,
        "payment_method_types[0]": "card",
        "line_items[0][price]": stripe_price_id,
        "line_items[0][quantity]": "1",
        "metadata[application_id]": str(application.id),
        "metadata[public_token]": public_token,
    }

    headers = {"Authorization": f"Bearer {stripe_secret_key}"}
    if (idempotency_key or "").strip():
        headers["Idempotency-Key"] = idempotency_key.strip()

    response = requests.post(
        "https://api.stripe.com/v1/checkout/sessions",
        headers=headers,
        data=body,
        timeout=20,
    )

    payload = response.json().copy() if response.content else {}
    if not response.ok:
        message = payload.get("error", {}).get("message") if isinstance(payload, dict) else None
        raise HTTPException(
            status_code=502,
            detail=message or "Errore durante la creazione della sessione Stripe.",
        )

    if not isinstance(payload, dict) or not payload.get("id") or not payload.get("url"):
        raise HTTPException(
            status_code=502,
            detail="Risposta Stripe non valida durante la creazione checkout.",
        )

    expected_amount = application.payment_amount_cents
    expected_currency = (settings.AFFILIATION_FEE_CURRENCY or "EUR").lower()
    if (
        not expected_amount
        or payload.get("amount_total") != expected_amount
        or payload.get("currency") != expected_currency
    ):
        logger.warning("affiliation_stripe_checkout_amount_mismatch application_id=%s", application.id)
        raise HTTPException(
            status_code=503,
            detail="L’importo del pagamento con carta non corrisponde alla quota. Usa bonifico o contanti.",
        )

    return payload


def _apply_patch_to_application(
    application: AffiliationApplication,
    body: PatchAffiliationDraftBody,
) -> dict[str, Any]:
    payload = body.model_dump(exclude_unset=True)
    changed: dict[str, Any] = {}

    for key, value in payload.items():
        if key == "payment_method":
            normalized_payment_method = _normalize_payment_method(value)
            if (
                normalized_payment_method == AffiliationPaymentMethod.STRIPE.value
                and not settings.STRIPE_ENABLED
            ):
                raise HTTPException(
                    status_code=400,
                    detail=(
                        "Pagamento con carta non disponibile. "
                        "Seleziona Bonifico o Contanti."
                    ),
                )
            setattr(application, key, normalized_payment_method)
            changed[key] = normalized_payment_method
            continue
        normalized_value = _normalize_text(value)
        setattr(application, key, normalized_value)
        changed[key] = normalized_value

    _sync_application_identity(application)
    return changed


@router.post("/api/affiliazione/draft")
def create_affiliation_draft(
    request: Request,
    body: CreateAffiliationDraftBody,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    resume_token: str | None = Header(
        default=None,
        alias=AFFILIATION_RESUME_TOKEN_HEADER,
    ),
    db: Session = Depends(get_db),
):
    applicant_email = _normalize_optional_email(body.applicant_email)
    organization_name = _normalize_text(body.organization_name)
    organization_legal_name = _normalize_text(body.organization_legal_name)
    tax_code = _normalize_text(body.tax_code)
    vat_number = _normalize_text(body.vat_number)
    referral_slug = (
        (_normalize_text(body.referral_slug) or _normalize_text(request.query_params.get("ref")))
        or None
    )
    normalized_referral_slug = referral_slug.lower() if referral_slug else None
    referrer_org = None
    if normalized_referral_slug:
        referrer_org = (
            db.query(Organization)
            .filter(
                Organization.slug == normalized_referral_slug,
                Organization.is_active.is_(True),
                Organization.deleted_at.is_(None),
            )
            .first()
        )

    reusable_application = _find_application_by_identity(
        db,
        applicant_email=applicant_email,
        organization_name=organization_name,
        organization_legal_name=organization_legal_name,
        tax_code=tax_code,
        vat_number=vat_number,
        fallback_idempotency_key=idempotency_key,
    )
    if reusable_application is not None:
        reusable_public_token = _require_reusable_application_capability(
            reusable_application,
            resume_token,
        )
        _attach_referral_if_missing(
            db,
            application=reusable_application,
            referrer_org=referrer_org,
            normalized_referral_slug=normalized_referral_slug,
        )
        db.commit()
        db.refresh(reusable_application)
        payload = _serialize_affiliation(
            reusable_application,
            include_people=True,
            include_documents=True,
            include_events=False,
            admin_view=False,
        )
        payload["resume_url_absolute"] = (
            f"{_resolve_frontend_base(request)}/affiliazione?token={reusable_public_token}"
        )
        return payload

    for _ in range(5):
        # Temporary uniqueness value only; it is never returned as a bearer.
        public_token_placeholder = f"pending:{secrets.token_hex(16)}"
        exists = (
            db.query(AffiliationApplication.id)
            .filter(AffiliationApplication.public_token == public_token_placeholder)
            .first()
        )
        if exists is None:
            break
    else:
        raise HTTPException(status_code=500, detail="Impossibile generare token bozza")

    application = AffiliationApplication(
        public_token=public_token_placeholder,
        status=AffiliationApplicationStatus.DRAFT.value,
        docs_status=AffiliationDocsStatus.PENDING.value,
        payment_status=AffiliationPaymentStatus.UNPAID.value,
        payment_amount_cents=int(settings.STRIPE_AFFILIATION_PRICE_CENTS),
        applicant_email=applicant_email,
        organization_name=organization_name,
        organization_legal_name=organization_legal_name,
        tax_code=tax_code,
        vat_number=vat_number,
    )
    application.idempotency_key = (idempotency_key or "").strip() or None
    _sync_application_identity(application)
    db.add(application)
    db.flush()
    initialize_affiliation_capability(application)

    _attach_referral_if_missing(
        db,
        application=application,
        referrer_org=referrer_org,
        normalized_referral_slug=normalized_referral_slug,
    )

    _record_affiliation_event(
        db,
        application_id=application.id,
        event_type="draft_created",
        actor_type="public",
            payload={"ip": get_client_ip(request)},
        )
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        reusable_application = _find_application_by_identity(
            db,
            applicant_email=applicant_email,
            organization_name=organization_name,
            organization_legal_name=organization_legal_name,
            tax_code=tax_code,
            vat_number=vat_number,
            fallback_idempotency_key=idempotency_key,
        )
        if reusable_application is None:
            raise
        reusable_public_token = _require_reusable_application_capability(
            reusable_application,
            resume_token,
        )
        payload = _serialize_affiliation(
            reusable_application,
            include_people=True,
            include_documents=True,
            include_events=False,
            admin_view=False,
        )
        payload["resume_url_absolute"] = (
            f"{_resolve_frontend_base(request)}/affiliazione?token={reusable_public_token}"
        )
        return payload

    db.refresh(application)

    payload = _serialize_affiliation(
        application,
        include_people=True,
        include_documents=True,
        include_events=False,
        admin_view=False,
    )
    payload["resume_url_absolute"] = (
        f"{_resolve_frontend_base(request)}/affiliazione?token={affiliation_public_token(application)}"
    )
    return payload


@router.get("/api/affiliazione/draft/{public_token}")
def get_affiliation_draft(public_token: str, db: Session = Depends(get_db)):
    application = _find_application_by_token(db, public_token)
    return _serialize_affiliation(
        application,
        include_people=True,
        include_documents=True,
        include_events=False,
        admin_view=False,
    )


@router.patch("/api/affiliazione/draft/{public_token}")
def patch_affiliation_draft(
    request: Request,
    public_token: str,
    body: PatchAffiliationDraftBody,
    db: Session = Depends(get_db),
):
    application = _find_application_by_token(db, public_token, for_update=True)

    if application.status not in {
        AffiliationApplicationStatus.DRAFT.value,
        AffiliationApplicationStatus.CHANGES_REQUESTED.value,
    }:
        raise HTTPException(
            status_code=409,
            detail="La bozza non ? modificabile nello stato corrente.",
        )

    changed_fields = _apply_patch_to_application(application, body)
    attempted_identity = {
        "applicant_email": application.applicant_email,
        "organization_name": application.organization_name,
        "organization_legal_name": application.organization_legal_name,
        "tax_code": application.tax_code,
        "vat_number": application.vat_number,
    }
    try:
        if changed_fields:
            _record_affiliation_event(
                db,
                application_id=application.id,
                event_type="draft_autosaved",
                actor_type="public",
                payload={"fields": sorted(changed_fields.keys()), "ip": get_client_ip(request)},
            )
        db.commit()
    except IntegrityError:
        db.rollback()
        existing_application = _find_application_by_identity(
            db,
            applicant_email=attempted_identity["applicant_email"],
            organization_name=attempted_identity["organization_name"],
            organization_legal_name=attempted_identity["organization_legal_name"],
            tax_code=attempted_identity["tax_code"],
            vat_number=attempted_identity["vat_number"],
            exclude_application_id=application.id,
        )
        if existing_application is not None:
            raise HTTPException(
                status_code=409,
                detail=AFFILIATION_RESUME_CONFLICT_DETAIL,
            )
        raise
    db.refresh(application)
    return _serialize_affiliation(
        application,
        include_people=True,
        include_documents=True,
        include_events=False,
        admin_view=False,
    )


@router.put("/api/affiliazione/draft/{public_token}/people")
def replace_affiliation_people(
    request: Request,
    public_token: str,
    body: ReplaceAffiliationPeopleBody,
    db: Session = Depends(get_db),
):
    application = _find_application_by_token(db, public_token, for_update=True)

    if application.status not in {
        AffiliationApplicationStatus.DRAFT.value,
        AffiliationApplicationStatus.CHANGES_REQUESTED.value,
    }:
        raise HTTPException(
            status_code=409,
            detail="Le cariche non sono modificabili nello stato corrente.",
        )

    seen_roles: set[str] = set()
    normalized_items: list[AffiliationPersonInput] = []
    for item in body.items:
        role = (_normalize_text(item.role) or "").lower()
        if not role:
            raise HTTPException(status_code=400, detail="Role obbligatorio per ogni carica.")
        if role in seen_roles:
            raise HTTPException(
                status_code=400,
                detail=f"Ruolo duplicato non consentito: {role}",
            )
        seen_roles.add(role)
        normalized_items.append(
            AffiliationPersonInput(
                role=role,
                full_name=_normalize_text(item.full_name),
                email=_normalize_optional_email(item.email),
                phone=_normalize_text(item.phone),
                fiscal_code=_normalize_text(item.fiscal_code),
            )
        )

    existing_by_role = {
        (existing.role or "").strip().lower(): existing for existing in list(application.people or [])
    }

    for item in normalized_items:
        existing = existing_by_role.pop(item.role, None)
        if existing is None:
            db.add(
                AffiliationPerson(
                    application_id=application.id,
                    role=item.role,
                    full_name=item.full_name,
                    email=item.email,
                    phone=item.phone,
                    fiscal_code=item.fiscal_code,
                )
            )
            continue
        existing.full_name = item.full_name
        existing.email = item.email
        existing.phone = item.phone
        existing.fiscal_code = item.fiscal_code

    for orphan_role, existing in existing_by_role.items():
        if orphan_role in REQUIRED_PEOPLE_ROLES:
            continue
        db.delete(existing)

    _record_affiliation_event(
        db,
        application_id=application.id,
        event_type="people_updated",
        actor_type="public",
        payload={"count": len(normalized_items), "ip": get_client_ip(request)},
    )
    db.commit()
    db.refresh(application)

    return _serialize_affiliation(
        application,
        include_people=True,
        include_documents=True,
        include_events=False,
        admin_view=False,
    )


@router.post("/api/affiliazione/draft/{public_token}/documents")
async def upload_affiliation_document(
    request: Request,
    public_token: str,
    doc_type: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    application = _find_application_by_token(db, public_token, for_update=True)

    if application.status not in {
        AffiliationApplicationStatus.DRAFT.value,
        AffiliationApplicationStatus.CHANGES_REQUESTED.value,
    }:
        raise HTTPException(
            status_code=409,
            detail="I documenti non sono modificabili nello stato corrente.",
        )

    normalized_doc_type = (_normalize_text(doc_type) or "").lower()
    if normalized_doc_type not in REQUIRED_DOCUMENT_TYPES:
        raise HTTPException(
            status_code=400,
            detail=(
                "Tipo documento non valido. Valori ammessi: "
                + ", ".join(REQUIRED_DOCUMENT_TYPES)
            ),
        )

    rel_path, size_bytes, sha256 = await save_upload_file(
        file,
        sub_directory=f"affiliations/{application.id}",
    )
    latest_same_type = _latest_documents_by_type(list(application.documents or [])).get(
        normalized_doc_type
    )
    if (
        latest_same_type is not None
        and latest_same_type.sha256 == sha256
        and latest_same_type.size_bytes == size_bytes
    ):
        enqueue_file_deletion(db, rel_path)
        db.commit()
        return {
            "ok": True,
            "document": _serialize_document_public(application, latest_same_type),
            "docs_status": application.docs_status,
        }

    document = AffiliationDocument(
        application_id=application.id,
        doc_type=normalized_doc_type,
        rel_path=rel_path,
        original_filename=file.filename,
        mime_type=file.content_type,
        size_bytes=size_bytes,
        sha256=sha256,
        status=AffiliationDocumentStatus.PENDING.value,
        replaces_document_id=latest_same_type.id if latest_same_type else None,
    )
    db.add(document)
    application.docs_status = _recompute_docs_status(application)

    _record_affiliation_event(
        db,
        application_id=application.id,
        event_type="document_uploaded",
        actor_type="public",
        payload={
            "doc_type": normalized_doc_type,
            "filename": file.filename,
            "size": size_bytes,
            "ip": get_client_ip(request),
        },
    )
    db.commit()
    db.refresh(application)

    return {
        "ok": True,
        "document": _serialize_document_public(application, document),
        "docs_status": application.docs_status,
    }


@router.get("/api/affiliazione/draft/{public_token}/documents/{document_id}")
def download_affiliation_document_public(
    public_token: str,
    document_id: int,
    db: Session = Depends(get_db),
):
    application = _find_application_by_token(db, public_token)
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

    full_path = _application_download_path(document)
    filename = document.original_filename or f"{document.doc_type}-{document.id}.pdf"
    return FileResponse(full_path, filename=filename, content_disposition_type="attachment")


@router.post("/api/affiliazione/draft/{public_token}/stripe/checkout")
def create_affiliation_checkout(
    request: Request,
    public_token: str,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    db: Session = Depends(get_db),
):
    application = _find_application_by_token(db, public_token, for_update=True)
    _require_stripe_enabled_for_public()

    editable = application.status in {
        AffiliationApplicationStatus.DRAFT.value,
        AffiliationApplicationStatus.CHANGES_REQUESTED.value,
    }
    submitted_card_payment = (
        application.payment_method == AffiliationPaymentMethod.STRIPE.value
        and (
            application.status == AffiliationApplicationStatus.UNDER_REVIEW.value
            or application.pending_org_admin_id is not None
        )
    )
    if _payment_is_ok(application) or not (editable or submitted_card_payment):
        raise HTTPException(
            status_code=409,
            detail="Checkout Stripe non disponibile nello stato corrente.",
        )

    application.payment_amount_cents = _affiliation_fee_cents(application)
    application.payment_method = AffiliationPaymentMethod.STRIPE.value
    session_payload = _create_stripe_checkout_session(
        application=application,
        request=request,
        idempotency_key=idempotency_key,
    )
    application.payment_status = AffiliationPaymentStatus.CHECKOUT_PENDING.value
    application.stripe_checkout_session_id = session_payload.get("id")

    _record_affiliation_event(
        db,
        application_id=application.id,
        event_type="stripe_checkout_created",
        actor_type="public",
        payload={
            "stripe_session_id": application.stripe_checkout_session_id,
            "ip": get_client_ip(request),
        },
    )
    db.commit()

    return {
        "ok": True,
        "checkout_url": session_payload.get("url"),
        "session_id": session_payload.get("id"),
        "payment_status": application.payment_status,
    }


@router.post("/api/affiliazione/draft/{public_token}/submit")
def submit_affiliation_draft(
    request: Request,
    public_token: str,
    body: SubmitAffiliationDraftBody | None = None,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    db: Session = Depends(get_db),
):
    application = _find_application_by_token(db, public_token, for_update=True)

    if application.status not in {
        AffiliationApplicationStatus.DRAFT.value,
        AffiliationApplicationStatus.CHANGES_REQUESTED.value,
    }:
        if application.submitted_at is not None:
            return _build_affiliation_submit_response(application)
        raise HTTPException(
            status_code=409,
            detail="La richiesta non può essere inviata nello stato corrente.",
        )

    fee_cents = _affiliation_fee_cents(application)
    if body is not None:
        if body.terms_version != AFFILIATION_TERMS_VERSION:
            raise HTTPException(
                status_code=409,
                detail="Le Condizioni di utilizzo sono cambiate. Ricarica la pagina per consultarle.",
            )
        if body.quoted_fee_cents != (fee_cents if fee_cents > 0 else None):
            raise HTTPException(
                status_code=409,
                detail="La quota annuale è cambiata. Ricarica la pagina per controllare l’importo.",
            )

    validation_issues = _submit_validation_issues(application)
    if validation_issues:
        raise HTTPException(
            status_code=422,
            detail={
                "message": "Completa i campi obbligatori prima di inviare la richiesta.",
                "issues": validation_issues,
            },
        )

    normalized_payment_method = _normalize_payment_method(application.payment_method)
    if normalized_payment_method is None:
        raise HTTPException(
            status_code=422,
            detail={
                "message": "Completa i campi obbligatori prima di inviare la richiesta.",
                "issues": [
                    {
                        "field": "payment_method",
                        "step": 4,
                        "message": "Seleziona un metodo di pagamento.",
                    }
                ],
            },
        )

    application.payment_amount_cents = fee_cents
    application.payment_method = normalized_payment_method
    application.docs_status = AffiliationDocsStatus.PENDING.value
    application.status = AffiliationApplicationStatus.UNDER_REVIEW.value
    application.submitted_at = datetime.utcnow()
    if (idempotency_key or "").strip():
        application.idempotency_key = idempotency_key.strip()
    _sync_application_identity(application)

    video_mode = AffiliationVideoMode.REVIEW.value
    if normalized_payment_method in MANUAL_PAYMENT_METHODS:
        application.payment_status = AffiliationPaymentStatus.PAYMENT_UNDER_REVIEW.value
        video_mode = AffiliationVideoMode.PAYMENT_PENDING.value
    elif application.payment_status != AffiliationPaymentStatus.PAID.value:
        application.payment_status = AffiliationPaymentStatus.CHECKOUT_PENDING.value

    submission_event = _record_affiliation_event(
        db,
        application_id=application.id,
        event_type="application_submitted",
        actor_type="public",
        payload={
            "notify_super_admin": True,
            "payment_method": application.payment_method,
            "payment_status": application.payment_status,
            "ip": get_client_ip(request),
            "user_agent": request.headers.get("user-agent"),
            **(body.model_dump() if body is not None else {}),
        },
    )
    _queue_affiliation_submission_notification(db, application, event_id=submission_event.id)

    enqueue_affiliation_video_job(
        db,
        application_id=application.id,
        mode=video_mode,
        payload={
            "trigger": "submit",
            "organization_name": application.organization_name,
        },
    )

    db.commit()
    db.refresh(application)
    return _build_affiliation_submit_response(
        application,
        message=(
            "Ti contatteremo per conferma"
            if application.payment_method in MANUAL_PAYMENT_METHODS
            else (
                "Pagamento ricevuto, documenti in revisione"
                if application.payment_status == AffiliationPaymentStatus.PAID.value
                else "Pagamento in attesa, documenti in revisione"
            )
        ),
    )


@router.post("/api/affiliazione/draft/{public_token}/video/retry")
def retry_affiliation_welcome_video(
    request: Request,
    public_token: str,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    db: Session = Depends(get_db),
):
    application = _find_application_by_token(db, public_token)
    if not settings.AFFILIATION_VIDEO_ENABLED:
        raise HTTPException(
            status_code=409,
            detail="Generazione video non disponibile in questa installazione.",
        )

    latest_video_job = _find_latest_video_job(application)
    welcome_video_state = resolve_welcome_video_state(
        application_id=application.id,
        latest_job=latest_video_job,
    )
    if welcome_video_state["welcome_video_ready"]:
        return {
            "ok": True,
            "status": "ready",
            "welcome_video_url": public_welcome_video_url(application.id),
            "latest_video_job": serialize_video_job(latest_video_job),
            "application": _serialize_affiliation(
                application,
                include_people=True,
                include_documents=True,
                include_events=False,
                admin_view=False,
            ),
        }

    video_job = enqueue_affiliation_video_job(
        db,
        application_id=application.id,
        mode=_resolve_video_mode_for_application(application),
        payload={
            "trigger": "public_retry",
            "idempotency_key": (idempotency_key or "").strip() or None,
            "request_ip": get_client_ip(request),
        },
    )

    _record_affiliation_event(
        db,
        application_id=application.id,
        event_type="video_retry_requested",
        actor_type="public",
        payload={
            "job_id": video_job.id if video_job else None,
            "ip": get_client_ip(request),
            "user_agent": request.headers.get("user-agent"),
        },
    )
    db.commit()
    db.refresh(application)

    return {
        "ok": True,
        "status": "queued" if video_job and video_job.status != "done" else "ready",
        "welcome_video_url": public_welcome_video_url(application.id)
        if video_job and video_job.status == "done"
        else None,
        "latest_video_job": serialize_video_job(video_job),
        "application": _serialize_affiliation(
            application,
            include_people=True,
            include_documents=True,
            include_events=False,
            admin_view=False,
        ),
    }


@router.post("/api/affiliazione/stripe/webhook")
async def stripe_webhook(request: Request, db: Session = Depends(get_db)):
    if not settings.STRIPE_ENABLED:
        return {"received": True, "stripe_enabled": False}

    raw_payload = await request.body()
    signature_header = request.headers.get("Stripe-Signature", "")
    _verify_stripe_webhook_signature(raw_payload, signature_header)

    try:
        payload = json.loads(raw_payload.decode("utf-8"))
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail="Payload Stripe non valido") from exc

    event_type = str(payload.get("type") or "").strip()
    event_id = str(payload.get("id") or "").strip()
    event_data = payload.get("data") if isinstance(payload, dict) else None
    event_object = event_data.get("object") if isinstance(event_data, dict) else None

    if (
        event_type == "checkout.session.completed"
        and isinstance(event_object, dict)
        and event_object.get("payment_status") == "paid"
    ):
        session_id = str(event_object.get("id") or "").strip()
        if not session_id:
            return {"received": True}
        known_sessions = db.query(AffiliationEvent.application_id).filter(
            AffiliationEvent.event_type == "stripe_checkout_created",
            AffiliationEvent.payload_json["stripe_session_id"].as_string() == session_id,
        )
        application = (
            db.query(AffiliationApplication)
            .filter(
                or_(
                    AffiliationApplication.stripe_checkout_session_id == session_id,
                    AffiliationApplication.id.in_(known_sessions),
                )
            )
            .with_for_update()
            .first()
        )
        if application is not None and not _payment_is_ok(application):
            expected_amount = application.payment_amount_cents or 0
            expected_currency = (settings.AFFILIATION_FEE_CURRENCY or "EUR").lower()
            if expected_amount > 0 and (
                event_object.get("amount_total") != expected_amount
                or event_object.get("currency") != expected_currency
            ):
                logger.warning("affiliation_stripe_amount_mismatch application_id=%s", application.id)
                return {"received": True}

            application.payment_method = AffiliationPaymentMethod.STRIPE.value
            application.payment_status = AffiliationPaymentStatus.PAID.value
            application.stripe_payment_intent_id = event_object.get("payment_intent")
            application.stripe_last_event_id = event_id or application.stripe_last_event_id

            _record_affiliation_event(
                db,
                application_id=application.id,
                event_type="stripe_payment_completed",
                actor_type="webhook",
                payload={
                    "event_id": event_id,
                    "session_id": session_id,
                    "payment_intent": application.stripe_payment_intent_id,
                },
            )
            db.commit()

    return {"received": True}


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
    document.reviewed_at = datetime.utcnow()
    document.reviewed_by_admin_id = admin.id

    application.docs_status = _recompute_docs_status(application)
    if application.docs_status == AffiliationDocsStatus.CHANGES_REQUESTED.value:
        application.status = AffiliationApplicationStatus.CHANGES_REQUESTED.value
    elif application.status == AffiliationApplicationStatus.CHANGES_REQUESTED.value:
        application.status = AffiliationApplicationStatus.UNDER_REVIEW.value

    application.reviewed_by_admin_id = admin.id
    application.reviewed_at = datetime.utcnow()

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
    application.reviewed_at = datetime.utcnow()
    application.payment_status = payment_status

    if body.verified:
        application.payment_verified_at = datetime.utcnow()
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
    application.reviewed_at = datetime.utcnow()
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
    application.approved_at = datetime.utcnow()
    application.reviewed_at = datetime.utcnow()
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
    application.rejected_at = datetime.utcnow()
    application.reviewed_at = datetime.utcnow()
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
