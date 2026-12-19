"""Shared affiliation document, payment and response helpers."""
from __future__ import annotations

import os
from datetime import datetime
from typing import Any

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.config import settings
from app.models_affiliation import (
    AffiliationApplication,
    AffiliationApplicationStatus,
    AffiliationDocsStatus,
    AffiliationDocument,
    AffiliationDocumentStatus,
    AffiliationEvent,
    AffiliationPaymentMethod,
    AffiliationPaymentStatus,
    AffiliationPerson,
    Referral,
    ReferralStatus,
)
from app.services.affiliation_capability import affiliation_public_token
from app.services.affiliation_identity import normalize_affiliation_email
from app.services.affiliation_video import resolve_welcome_video_state, serialize_video_job

REQUIRED_DOCUMENT_TYPES = [
    "statuto",
    "atto_costitutivo",
    "documento_presidente",
    "codice_fiscale_presidente",
    "documento_vicepresidente",
    "documento_segretario_tesoriere",
]


MANUAL_PAYMENT_METHODS = {
    AffiliationPaymentMethod.BANK_TRANSFER.value,
    AffiliationPaymentMethod.CASH.value,
}


PAYMENT_OK_STATUSES = {
    AffiliationPaymentStatus.PAID.value,
    AffiliationPaymentStatus.VERIFIED.value,
}


def _safe_iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    return value.isoformat()


def _normalize_text(value: str | None) -> str | None:
    if value is None:
        return None
    normalized = value.strip()
    return normalized or None


def _normalize_optional_email(value: str | None) -> str | None:
    return normalize_affiliation_email(value)


def _find_latest_video_job(application: AffiliationApplication) -> Any | None:
    if not application.video_jobs:
        return None
    return sorted(
        application.video_jobs,
        key=lambda job: (job.requested_at or datetime.min, job.id or 0),
        reverse=True,
    )[0]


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


def _application_download_path(document: AffiliationDocument) -> str:
    full_path = os.path.join(settings.UPLOAD_DIR, document.rel_path)
    if not os.path.exists(full_path):
        raise HTTPException(status_code=404, detail="File documento non trovato")
    return full_path
