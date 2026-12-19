from __future__ import annotations

import hashlib
import hmac
import json
import logging
import secrets
import time
from datetime import timedelta
from typing import Any

import requests
from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.middleware import get_client_ip
from app.models import Organization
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
    AffiliationVideoMode,
    Referral,
    ReferralStatus,
)
from app.routes.affiliation_shared import (
    MANUAL_PAYMENT_METHODS,
    PAYMENT_OK_STATUSES,
    REQUIRED_DOCUMENT_TYPES,
    _affiliation_fee_cents,
    _application_download_path,
    _can_approve,
    _find_latest_video_job,
    _latest_documents_by_type,
    _normalize_optional_email,
    _normalize_text,
    _payment_is_ok,
    _payment_reference_code,
    _recompute_docs_status,
    _record_affiliation_event,
    _safe_iso,
    _serialize_affiliation,
    _serialize_document_admin,
    _serialize_document_public,
    _serialize_event,
    _serialize_person,
    _serialize_referral,
)
from app.routes.super_admin_affiliations import (
    AffiliationDecisionBody,
    ReviewAffiliationDocumentBody,
    RunAffiliationVideoBody,
    VerifyAffiliationPaymentBody,
    _enable_affiliation_access,
    _ensure_recent_super_admin,
    _ensure_super_admin,
    _get_affiliation_for_update,
    _invite_org_admin,
    _pause_affiliation_access,
    _provision_organization_and_admin,
    _slugify,
    _unique_organization_slug,
    activate_affiliation_access,
    approve_affiliation_application,
    associations_router,
    delete_affiliation_draft,
    download_affiliation_document_admin,
    get_affiliation_detail_admin,
    list_affiliations,
    list_organizations_unified,
    reject_affiliation_application,
    request_affiliation_changes,
    review_affiliation_document,
    run_affiliation_video_jobs,
    super_admin_router,
    verify_affiliation_payment,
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
    sync_affiliation_identity_fields,
)
from app.services.affiliation_telegram import enqueue_affiliation_telegram_notification
from app.services.affiliation_video import (
    enqueue_affiliation_video_job,
    public_welcome_video_url,
    resolve_welcome_video_state,
    serialize_video_job,
)
from app.services.email_outbox import build_email_payload, enqueue_email
from app.services.file_deletion import enqueue_file_deletion
from app.services.system_email_layout import build_system_email_html
from app.time_utils import utcnow_naive
from app.utils import save_upload_file

logger = logging.getLogger(__name__)


router = APIRouter()


def ensure_public_affiliation_enabled() -> None:
    if settings.AFFILIAZIONE_ENABLED:
        return
    raise HTTPException(status_code=404, detail="Affiliazione non disponibile")


REQUIRED_PEOPLE_ROLES = ["presidente", "segretario", "tesoriere"]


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
        >= utcnow_naive() - timedelta(days=AFFILIATION_RESUME_LOOKBACK_DAYS),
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
    application.submitted_at = utcnow_naive()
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
