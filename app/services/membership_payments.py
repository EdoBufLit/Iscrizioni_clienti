from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from fastapi import HTTPException, Request
from sqlalchemy.orm import Session

from app import audit
from app.config import settings
from app.models import (
    Member,
    MemberPayment,
    MembershipPayment,
    MembershipPaymentSource,
    MembershipPaymentStatus,
    MemberStatus,
    OperationLog,
    Organization,
    OrganizationPaymentProvider,
)
from app.services.annual_memberships import sync_annual_membership_term
from app.services.card_allocation import lock_card_allocation
from app.services.member_card_delivery import build_member_card_access_payload
from app.services.member_membership import (
    membership_amount_to_float,
    organization_allows_custom_membership_types,
    resolve_temporary_duration,
)
from app.services.payment_fulfillment import (
    FulfillmentResult,
    _lock_member_for_fulfillment,
    _workflow_ready_for_fulfillment,
    apply_membership_payment_completion,
    map_sumup_checkout_status,
    maybe_fulfill_member_card,
    sync_member_card_payment_flags,
    update_payment_state_from_sumup,
)
from app.services.payment_policy import (
    PAID_MEMBERSHIP_STATUSES,
    RETRYABLE_MEMBERSHIP_STATUSES,
    TERMINAL_MEMBERSHIP_STATUSES,
    organization_has_sumup_config,
    organization_requires_membership_payment,
    payment_status_is_paid,
)
from app.services.sumup_gateway import (
    _sumup_headers,
    _sumup_request,
    _sumup_url,
    decrypt_sumup_api_key,
    encrypt_sumup_api_key,
    fetch_sumup_merchant_profile,
    verify_sumup_api_key,
    verify_sumup_checkout,
)
from app.time_utils import utcnow_naive

logger = logging.getLogger(__name__)


def decimal_to_str(value: Decimal | float | int | str | None) -> str | None:
    if value is None:
        return None
    return str(Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def serialize_public_membership_payment(org: Organization | None) -> dict[str, Any]:
    if org is None:
        return {
            "enabled": False,
            "required": False,
            "label": None,
            "amount": None,
            "currency": None,
            "button_label": None,
            "custom_types_enabled": False,
            "temporary_amount": None,
            "temporary_duration_value": 1,
            "temporary_duration_unit": "days",
        }
    amount = getattr(org, "membership_fee_amount", None)
    temporary_duration_value, temporary_duration_unit = resolve_temporary_duration(org)
    return {
        "enabled": organization_has_sumup_config(org),
        "required": organization_requires_membership_payment(org),
        "label": getattr(org, "membership_payment_label", None),
        "amount": float(amount) if amount is not None else None,
        "currency": getattr(org, "membership_fee_currency", None),
        "button_label": getattr(org, "payment_button_label", None),
        "custom_types_enabled": organization_allows_custom_membership_types(org),
        "temporary_amount": membership_amount_to_float(
            getattr(org, "temporary_membership_fee_amount", None)
        ),
        "temporary_duration_value": temporary_duration_value,
        "temporary_duration_unit": temporary_duration_unit,
    }


def serialize_super_admin_membership_payment_settings(org: Organization) -> dict[str, Any]:
    amount = getattr(org, "membership_fee_amount", None)
    return {
        "payment_provider": getattr(org, "payment_provider", None)
        or OrganizationPaymentProvider.NONE.value,
        "payment_required_before_card": bool(
            getattr(org, "payment_required_before_card", False)
        ),
        "membership_payment_label": getattr(org, "membership_payment_label", None),
        "membership_fee_amount": float(amount) if amount is not None else None,
        "membership_fee_currency": getattr(org, "membership_fee_currency", "EUR"),
        "payment_button_label": getattr(org, "payment_button_label", "Paga con carta"),
        "cash_only_signup_payment": bool(
            getattr(org, "cash_only_signup_payment", False)
        ),
        "temporary_membership_fee_amount": membership_amount_to_float(
            getattr(org, "temporary_membership_fee_amount", None)
        ),
        "custom_membership_types_enabled": bool(
            getattr(org, "custom_membership_types_enabled", False)
        ),
        "temporary_membership_duration_value": resolve_temporary_duration(org)[0],
        "temporary_membership_duration_unit": resolve_temporary_duration(org)[1],
        "sumup_enabled": bool(getattr(org, "sumup_enabled", False)),
        "sumup_api_key_configured": bool(getattr(org, "sumup_api_key_encrypted", None)),
        "sumup_api_key_last4": getattr(org, "sumup_api_key_last4", None),
        "sumup_api_key_configured_at": (
            org.sumup_api_key_configured_at.isoformat()
            if getattr(org, "sumup_api_key_configured_at", None)
            else None
        ),
    }


def create_checkout_reference(org: Organization, member: Member) -> str:
    return f"org{org.id}-member{member.id}-{uuid.uuid4().hex[:12]}"


def _build_sumup_description(org: Organization) -> str:
    payment_label = (org.membership_payment_label or "").strip()
    org_name = (org.club_display_name or org.name or "").strip()
    if payment_label and org_name:
        return f"{payment_label} - {org_name}"[:255]
    return (payment_label or org_name or "Quota associativa")[:255]


def create_sumup_hosted_checkout(
    *,
    org: Organization,
    member: Member,
    payment: MembershipPayment,
    redirect_url: str,
    return_url: str,
) -> dict[str, Any]:
    api_key = decrypt_sumup_api_key(org.sumup_api_key_encrypted)
    profile = fetch_sumup_merchant_profile(api_key)
    merchant_profile = profile.get("merchant_profile") or profile
    merchant_code = (
        merchant_profile.get("merchant_code")
        or profile.get("merchant_code")
        or profile.get("id")
    )
    if not merchant_code:
        raise HTTPException(status_code=400, detail="Merchant code SumUp non disponibile.")

    # The payment row is the immutable financial snapshot. This matters for
    # renewals created before an association changes the following year's fee.
    amount = Decimal(payment.amount).quantize(Decimal("0.01"))
    payload = {
        "checkout_reference": payment.checkout_reference,
        "amount": float(amount),
        "currency": payment.currency,
        "merchant_code": merchant_code,
        "description": _build_sumup_description(org),
        "pay_to_email": getattr(member, "email", None),
        "redirect_url": redirect_url,
        "return_url": return_url,
        "hosted_checkout": {"enabled": True},
    }
    expires_at = getattr(payment, "reservation_expires_at", None)
    if expires_at is not None:
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        payload["valid_until"] = expires_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    create_payload = _sumup_request(
        method="POST",
        path="checkouts",
        api_key=api_key,
        json_payload=payload,
    )
    return create_payload


def persist_sumup_checkout_creation(
    db: Session,
    payment: MembershipPayment,
    *,
    payload: dict[str, Any] | None = None,
    error: Exception | None = None,
) -> None:
    """Retain provider results after the durable reservation transaction.

    A webhook can complete while the create request is in flight. Reload the
    payment under the same lock order without overwriting its payment status.
    """
    lock_card_allocation(db, org_id=payment.org_id, year=int(payment.membership_year))
    db.query(MembershipPayment).filter(MembershipPayment.id == payment.id).with_for_update().populate_existing().one()
    if payload is not None:
        payment.raw_create_response = payload
        hosted = payload.get("hosted_checkout") or {}
        hosted_url = (
            payload.get("hosted_checkout_url")
            or hosted.get("checkout_url")
            or hosted.get("hosted_checkout_url")
            or payload.get("checkout_url")
        )
        checkout_id = payload.get("id") or payload.get("checkout_id")
        if checkout_id:
            payment.sumup_checkout_id = str(checkout_id)
        if hosted_url:
            payment.hosted_checkout_url = str(hosted_url)
    elif error is not None:
        payment.raw_create_response = {
            "creation_error": {
                "type": type(error).__name__,
                "status_code": getattr(error, "status_code", None),
            }
        }
    db.commit()


def reuse_existing_sumup_checkout(
    db: Session,
    payment: MembershipPayment,
    org: Organization,
    *,
    request: Request | None = None,
    verify_checkout=None,
) -> bool:
    """Return whether the existing checkout can be presented again safely.

    Uncertain creation or expiry keeps its reservation and blocks another
    provider POST until reconciliation proves the old checkout cannot charge.
    """
    from app.services.card_reservations import (
        _definitively_unpaid_expired,
        _lock_payment,
        ensure_checkout_reference_recovered,
        reconcile_payment_reservation,
        reserve_payment_card,
    )

    if payment_status_is_paid(payment.status):
        raise HTTPException(status_code=409, detail="La quota associativa risulta già pagata.")
    if payment.reservation_state == "held" and not payment.sumup_checkout_id:
        ensure_checkout_reference_recovered(db, payment, org)

    if payment.sumup_checkout_id and payment.reservation_state != "released":
        checkout_id = payment.sumup_checkout_id
        db.commit()
        verified = (verify_checkout or verify_sumup_checkout)(org, payment)
        payment = _lock_payment(db, payment)
        if payment.sumup_checkout_id != checkout_id:
            raise HTTPException(status_code=409, detail="Il pagamento è cambiato. Riprova tra poco.")
        update_payment_state_from_sumup(
            db=db, payment=payment, org=org, verified_payload=verified, request=request
        )
        if payment.reservation_state is None and _definitively_unpaid_expired(verified):
            payment.reservation_state = "released"

    expires_at = payment.reservation_expires_at
    if expires_at is not None and expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    reservation_expired = expires_at is not None and expires_at <= datetime.now(timezone.utc)
    if payment.reservation_state == "held" and (
        reservation_expired or payment.status in RETRYABLE_MEMBERSHIP_STATUSES
    ):
        reconcile_payment_reservation(db, payment, org, request=request)

    if payment_status_is_paid(payment.status):
        db.commit()
        raise HTTPException(status_code=409, detail="La quota associativa risulta già pagata.")
    if payment.reservation_state == "released":
        _require_latest_checkout_attempt(db, payment)
        return False
    if payment.reservation_state == "held":
        if (
            payment.status in {MembershipPaymentStatus.PENDING.value, MembershipPaymentStatus.FAILED.value}
            and payment.sumup_checkout_id
            and payment.hosted_checkout_url
            and not reservation_expired
        ):
            reserve_payment_card(db, payment)
            return True
        db.commit()
        raise HTTPException(
            status_code=409,
            detail="Verifica del pagamento in corso. Riprova tra poco senza effettuare un altro pagamento.",
        )
    if payment.sumup_checkout_id and payment.hosted_checkout_url:
        # Legacy pending checkouts get a reservation before being presented
        # again; they retain their provider identity and cannot double-charge.
        reserve_payment_card(db, payment)
        db.commit()
        expires_at = payment.reservation_expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        _sumup_request(
            method="PATCH", path=f"checkouts/{payment.sumup_checkout_id}",
            api_key=decrypt_sumup_api_key(org.sumup_api_key_encrypted),
            json_payload={"valid_until": expires_at.astimezone(timezone.utc).isoformat()},
        )
        if payment.status not in {MembershipPaymentStatus.PENDING.value, MembershipPaymentStatus.FAILED.value}:
            raise HTTPException(status_code=409, detail="Verifica del pagamento in corso. Riprova tra poco.")
        return True
    _require_latest_checkout_attempt(db, payment)
    return False


def _require_latest_checkout_attempt(db: Session, payment: MembershipPayment) -> None:
    """Hold the domain through creation and reject a concurrently replaced attempt."""
    from app.services.card_reservations import _lock_payment

    payment = _lock_payment(db, payment)
    query = db.query(MembershipPayment).filter(
        MembershipPayment.org_id == payment.org_id,
        MembershipPayment.socio_id == payment.socio_id,
        MembershipPayment.payment_kind == payment.payment_kind,
    )
    if payment.payment_kind == "renewal":
        query = query.filter(MembershipPayment.annual_term_id == payment.annual_term_id)
    elif payment.payment_kind == "temporary":
        query = query.filter(MembershipPayment.temporary_purchase_id == payment.temporary_purchase_id)
    latest = query.order_by(MembershipPayment.created_at.desc(), MembershipPayment.id.desc()).first()
    if latest.id != payment.id or payment_status_is_paid(payment.status):
        raise HTTPException(status_code=409, detail="Il pagamento è stato aggiornato. Riprova tra poco.")


def latest_membership_payment(member: Member | None) -> MembershipPayment | None:
    if member is None:
        return None
    payments = sorted(
        member.membership_payments or [],
        key=lambda item: (item.created_at or datetime.min, item.id or 0),
        reverse=True,
    )
    return payments[0] if payments else None


def apply_manual_membership_payment(
    *,
    db: Session,
    member: Member,
    org: Organization,
    admin_id: int,
    amount: Decimal,
    currency: str,
    reason: str | None,
    notes: str | None,
    request: Request | None = None,
    paid_at: datetime | None = None,
) -> tuple[MembershipPayment, FulfillmentResult, bool]:
    from app.services.membership_balances import guard_partial_manual_payment
    guard_partial_manual_payment(db, member=member, year=int(member.card_year or utcnow_naive().year))
    existing_paid_payment = (
        db.query(MembershipPayment)
        .filter(
            MembershipPayment.socio_id == member.id,
            MembershipPayment.org_id == org.id,
            MembershipPayment.payment_kind == "initial",
            MembershipPayment.status.in_(list(PAID_MEMBERSHIP_STATUSES)),
        )
        .order_by(MembershipPayment.confirmed_at.desc(), MembershipPayment.id.desc())
        .first()
    )
    if existing_paid_payment:
        member.payment_required = organization_requires_membership_payment(org)
        member.payment_status = existing_paid_payment.status
        member.payment_completed_at = member.payment_completed_at or existing_paid_payment.confirmed_at
        sync_member_card_payment_flags(member, org)
        fulfillment = maybe_fulfill_member_card(
            db=db, member=member, org=org, request=request
        )
        return existing_paid_payment, fulfillment, False

    payment = MembershipPayment(
        org_id=org.id,
        socio_id=member.id,
        membership_year=int(member.card_year) if member.card_year else utcnow_naive().year,
        payment_kind="initial",
        provider=OrganizationPaymentProvider.SUMUP.value,
        payment_reason=reason,
        amount=amount,
        currency=currency,
        status=MembershipPaymentStatus.MANUAL_COMPLETED.value,
        source=MembershipPaymentSource.MANUAL.value,
        confirmed_at=paid_at or utcnow_naive(),
        manual_marked_paid_by_user_id=admin_id,
        notes=notes,
    )
    db.add(payment)

    member.payment_required = organization_requires_membership_payment(org)
    member.payment_status = MembershipPaymentStatus.MANUAL_COMPLETED.value
    member.payment_completed_at = payment.confirmed_at
    sync_member_card_payment_flags(member, org)

    fulfillment = maybe_fulfill_member_card(db=db, member=member, org=org, request=request)
    if member.card_year is not None:
        payment.membership_year = int(member.card_year)
        db.flush()
        term = sync_annual_membership_term(db, member, source="membership_payment")
        if term is not None:
            payment.annual_term_id = term.id
    return payment, fulfillment, True


def build_membership_payment_status_payload(
    payment: MembershipPayment,
    *,
    request: Request | None = None,
) -> dict[str, Any]:
    member = payment.member
    is_paid = payment_status_is_paid(payment.status)
    card_status = "pending"
    if member is not None:
        if member.status == MemberStatus.ACTIVE and member.card_no is not None:
            card_status = "issued"
        elif member.decision_at is not None:
            card_status = "awaiting_payment_confirmation" if not is_paid else "queued"

    if payment.status == MembershipPaymentStatus.COMPLETED.value:
        message = "Pagamento confermato."
    elif payment.status == MembershipPaymentStatus.MANUAL_COMPLETED.value:
        message = "Pagamento registrato manualmente."
    elif payment.status == MembershipPaymentStatus.EXPIRED.value:
        message = "Checkout scaduto. Crea un nuovo pagamento."
    elif payment.status == MembershipPaymentStatus.CANCELLED.value:
        message = "Pagamento annullato."
    elif payment.status == MembershipPaymentStatus.FAILED.value:
        message = "Pagamento non riuscito."
    else:
        message = "Pagamento in verifica."

    payload = {
        "payment_status": payment.status,
        "is_paid": is_paid,
        "card_status": card_status,
        "message": message,
        "can_retry": payment.status in RETRYABLE_MEMBERSHIP_STATUSES,
    }
    if request is not None and member is not None and member.card_no is not None and member.card_year is not None:
        backend_base_url = (settings.BASE_URL or str(request.base_url)).rstrip("/")
        frontend_base_url = (settings.FRONTEND_URL or backend_base_url).rstrip("/")
        payload.update(
            build_member_card_access_payload(
                member=member,
                org=member.organization,
                backend_base_url=backend_base_url,
                frontend_base_url=frontend_base_url,
                include_apple_wallet=card_status == "issued" and is_paid,
            )
        )
    return payload


def log_sumup_webhook_event(
    *,
    db: Session,
    payment: MembershipPayment | None,
    payload: dict[str, Any],
    request: Request,
) -> None:
    audit.log_operation(
        db,
        action="membership_payment.sumup_webhook",
        entity_type="membership_payment",
        entity_id=payment.id if payment else None,
        metadata={"payload": payload},
        ip=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )


def build_redirect_and_return_urls(
    *,
    request: Request,
    payment_id: int,
) -> tuple[str, str]:
    frontend_base = (settings.FRONTEND_URL or "").strip().rstrip("/") or str(
        request.base_url
    ).rstrip("/")
    backend_base = (settings.BASE_URL or "").strip().rstrip("/") or str(
        request.base_url
    ).rstrip("/")
    redirect_url = (
        f"{frontend_base}/iscrizione/pagamento/esito?payment_id={payment_id}"
    )
    return_url = f"{backend_base}/api/webhooks/sumup"
    return redirect_url, return_url


def normalize_membership_payment_reason(org: Organization) -> str:
    return (org.membership_payment_label or "Quota associativa").strip()


def create_legacy_manual_member_payment(
    *,
    db: Session,
    member: Member,
    org: Organization,
    admin_id: int,
    amount: Decimal,
    method: str,
    notes: str | None,
    paid_at: datetime | None = None,
    membership_payment: MembershipPayment | None = None,
) -> MemberPayment:
    if membership_payment is not None:
        existing = db.query(MemberPayment).filter(
            MemberPayment.membership_payment_id == membership_payment.id,
        ).first()
        if existing is not None:
            return existing
        # Link a pre-migration receipt only when its audit entry identifies
        # this exact authoritative payment; never infer a financial link from
        # a similar amount or a nearby timestamp.
        receipt = db.query(MemberPayment).join(
            OperationLog, OperationLog.entity_id == MemberPayment.id,
        ).filter(
            MemberPayment.member_id == member.id, MemberPayment.org_id == org.id,
            MemberPayment.membership_payment_id.is_(None),
            OperationLog.action == "member.payment.manual",
            OperationLog.entity_type == "member_payment",
            OperationLog.metadata_json["membership_payment_id"].as_integer() == membership_payment.id,
        ).order_by(MemberPayment.id).first()
        if receipt is not None:
            receipt.membership_payment_id = membership_payment.id
            return receipt
    amount_cents = int((amount * Decimal("100")).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    legacy_payment = MemberPayment(
        member_id=member.id,
        org_id=org.id,
        admin_id=admin_id,
        amount_cents=amount_cents,
        method=method,
        paid_at=paid_at or utcnow_naive(),
        membership_payment_id=membership_payment.id if membership_payment is not None else None,
        notes=notes,
    )
    db.add(legacy_payment)
    return legacy_payment
