"""Apply verified payment state and fulfill cards in the caller transaction."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

from fastapi import HTTPException, Request
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Member, MembershipPayment, MembershipPaymentStatus, MemberStatus, Organization
from app.services.annual_memberships import as_rome_datetime, sync_annual_membership_term
from app.services.card_allocation import allocate_next_card, lock_card_allocation
from app.services.card_design import allocated_card_design_variant
from app.services.member_card_delivery import (
    build_member_card_access_payload,
    queue_member_card_email,
)
from app.services.member_membership import MEMBERSHIP_TYPE_ANNUAL, apply_membership_defaults
from app.services.payment_policy import (
    organization_requires_membership_payment,
    payment_status_is_paid,
)
from app.time_utils import utcnow_naive

logger = logging.getLogger("app.services.membership_payments")


@dataclass
class FulfillmentResult:
    issued_card: bool
    reason: str


def map_sumup_checkout_status(raw_status: str | None) -> str:
    normalized = (raw_status or "").strip().upper()
    if normalized == "PAID":
        return MembershipPaymentStatus.COMPLETED.value
    if normalized == "FAILED":
        return MembershipPaymentStatus.FAILED.value
    if normalized == "CANCELLED":
        return MembershipPaymentStatus.CANCELLED.value
    if normalized == "EXPIRED":
        return MembershipPaymentStatus.EXPIRED.value
    return MembershipPaymentStatus.PENDING.value


def sync_member_card_payment_flags(member: Member, org: Organization) -> None:
    is_paid = payment_status_is_paid(member.payment_status)
    if not organization_requires_membership_payment(org) and not is_paid:
        member.card_is_paid = False
        member.card_paid_at = None
        member.card_payment_status = None
        return
    member.card_is_paid = is_paid
    member.card_paid_at = member.payment_completed_at if is_paid else None
    member.card_payment_status = member.payment_status if member.payment_status else None


def _workflow_ready_for_fulfillment(member: Member, org: Organization) -> bool:
    if member.status == MemberStatus.REJECTED:
        return False
    if bool(getattr(org, "auto_approve_signup", False)):
        return True
    return member.decision_at is not None


def _lock_member_for_fulfillment(db: Session, member: Member) -> Member:
    member_id = getattr(member, "id", None)
    if member_id is None:
        db.flush()
        member_id = getattr(member, "id", None)
    if member_id is None:
        return member

    db.flush()
    query = db.query(Member).filter(Member.id == member_id)
    try:
        query = query.with_for_update()
    except Exception as exc:
        logger.debug("Member fulfillment lock unavailable: %s", exc)

    locked_member = query.first()
    if locked_member is None:
        return member

    db.refresh(locked_member)
    return locked_member


def maybe_fulfill_member_card(
    *,
    db: Session,
    member: Member,
    org: Organization,
    request: Request | None = None,
    payment: MembershipPayment | None = None,
) -> FulfillmentResult:
    from app.services.card_holds import (
        find_member_paid_reservation,
        reserved_payment_allocation,
        settle_paid_reservation_for_existing_card,
    )

    payment = payment or find_member_paid_reservation(db, member.id)
    allocation_year = (
        getattr(payment, "reserved_card_year", None)
        or getattr(payment, "membership_year", None)
        or as_rome_datetime().year
    )
    org = lock_card_allocation(db, org_id=org.id, year=int(allocation_year))
    if not org.is_active or org.deleted_at is not None:
        return FulfillmentResult(issued_card=False, reason="organization_inactive")
    if payment is not None and payment.id is not None:
        db.query(MembershipPayment).filter(MembershipPayment.id == payment.id).with_for_update().first()
    member = _lock_member_for_fulfillment(db, member)
    if member.deleted_at is not None:
        return FulfillmentResult(issued_card=False, reason="member_deleted")

    if organization_requires_membership_payment(org) and not payment_status_is_paid(
        member.payment_status
    ):
        if member.status != MemberStatus.REJECTED:
            member.status = MemberStatus.PENDING_CARDS
        return FulfillmentResult(issued_card=False, reason="payment_pending")

    if not _workflow_ready_for_fulfillment(member, org):
        return FulfillmentResult(issued_card=False, reason="workflow_not_ready")

    issued_new_card = False
    if member.card_no is None:
        try:
            allocation = reserved_payment_allocation(db, payment) if payment is not None else None
            if allocation is None:
                allocation = allocate_next_card(db, org_id=member.org_id, year=int(allocation_year))
            member.card_no = allocation.card_no
            member.card_namespace = "digital"
            member.batch_id = allocation.batch_id
            member.card_year = allocation.year
            member.card_design_variant = allocated_card_design_variant(db, org, allocation)
            member.numbering_scope_id = allocation.numbering_scope_id
            issued_new_card = True
        except HTTPException as exc:
            if exc.status_code == 409:
                member.status = MemberStatus.PENDING_CARDS
                return FulfillmentResult(issued_card=False, reason="card_stock_exhausted")
            raise

    elif payment is not None:
        settle_paid_reservation_for_existing_card(db, payment, member)

    if member.card_year is None:
        member.card_year = as_rome_datetime().year
    if not member.joined_at:
        member.joined_at = utcnow_naive()
    if not getattr(member, "membership_type", None):
        apply_membership_defaults(
            member=member,
            org=org,
            membership_type=MEMBERSHIP_TYPE_ANNUAL,
            reference_time=member.joined_at,
            membership_fee_snapshot=getattr(member, "membership_fee_snapshot", None),
        )
    elif getattr(member, "membership_fee_snapshot", None) is None or (
        getattr(member, "membership_type", None) == "temporary"
        and getattr(member, "valid_until", None) is None
    ):
        apply_membership_defaults(
            member=member,
            org=org,
            membership_type=getattr(member, "membership_type", None),
            reference_time=getattr(member, "valid_from", None) or member.joined_at,
            membership_fee_snapshot=getattr(member, "membership_fee_snapshot", None),
        )
    if getattr(member, "valid_from", None) is None:
        member.valid_from = member.joined_at
    # A temporary duration starts when the card is actually released, not
    # at a date-only manual signup or an earlier pending payment.
    if issued_new_card and getattr(member, "membership_type", None) == "temporary":
        apply_membership_defaults(
            member=member, org=org, membership_type="temporary",
            reference_time=utcnow_naive(),
            membership_fee_snapshot=member.membership_fee_snapshot,
        )
    member.status = MemberStatus.ACTIVE
    sync_annual_membership_term(db, member, source="membership_payment", issued_now=issued_new_card)
    from app.services.member_deferred_access import queue_deferred_access
    queue_deferred_access(db, member, request=request)

    if request is not None:
        try:
            backend_base_url = (settings.BASE_URL or str(request.base_url)).rstrip("/")
            frontend_base_url = (settings.FRONTEND_URL or backend_base_url).rstrip("/")
            access_payload = build_member_card_access_payload(
                member=member,
                org=org,
                backend_base_url=backend_base_url,
                frontend_base_url=frontend_base_url,
            )
            queue_member_card_email(
                db,
                request,
                member.id,
                require_active=True,
                require_approved_document=False,
                email_type="member_card_active",
                dedupe_key_prefix="member_card_active",
                card_view_url_override=access_payload["active_card_page_url"],
            )
        except Exception:
            logger.exception(
                "membership_payment_card_email_failed member_id=%s org_id=%s",
                member.id,
                member.org_id,
            )
    return FulfillmentResult(
        issued_card=issued_new_card,
        reason="fulfilled" if issued_new_card else "already_fulfilled",
    )


def apply_membership_payment_completion(
    *,
    db: Session,
    payment: MembershipPayment,
    member: Member | None,
    org: Organization,
    verified_payload: dict[str, Any],
    request: Request | None = None,
) -> FulfillmentResult:
    lock_card_allocation(
        db,
        org_id=org.id,
        year=int(getattr(payment, "reserved_card_year", None) or payment.membership_year or utcnow_naive().year),
    )
    if payment.id is not None:
        db.query(MembershipPayment).filter(MembershipPayment.id == payment.id).with_for_update().first()
    payment.status = MembershipPaymentStatus.COMPLETED.value
    payment.raw_last_status_response = verified_payload
    if payment.confirmed_at is None:
        payment.confirmed_at = utcnow_naive()

    if member is None:
        return FulfillmentResult(issued_card=False, reason="member_missing")

    if payment.payment_kind == "temporary" and payment.temporary_purchase_id is not None:
        from app.services.temporary_issuance import fulfill_purchase
        issued = fulfill_purchase(db, purchase=payment.temporary_purchase, payment=payment)
        return FulfillmentResult(issued_card=issued, reason="fulfilled" if issued else "already_fulfilled_or_waiting")

    if (
        getattr(payment, "payment_kind", None) == "renewal"
        and getattr(payment, "annual_term_id", None) is not None
    ):
        from app.services.renewal_issuance import complete_renewal_payment

        issued = complete_renewal_payment(db, payment=payment)
        term = payment.annual_term
        return FulfillmentResult(
            issued_card=issued,
            reason=(
                "fulfilled"
                if issued
                else "already_fulfilled"
                if term is not None and term.card_no is not None
                else "card_stock_exhausted"
            ),
        )

    member.payment_required = organization_requires_membership_payment(org)
    member.payment_status = MembershipPaymentStatus.COMPLETED.value
    if member.payment_completed_at is None:
        member.payment_completed_at = utcnow_naive()
    sync_member_card_payment_flags(member, org)
    fulfillment = maybe_fulfill_member_card(db=db, member=member, org=org, request=request, payment=payment)
    if member.card_year is not None:
        payment.membership_year = int(member.card_year)
        db.flush()
        term = sync_annual_membership_term(db, member, source="membership_payment")
        if term is not None:
            payment.annual_term_id = term.id
    return fulfillment


def update_payment_state_from_sumup(
    *,
    db: Session,
    payment: MembershipPayment,
    org: Organization,
    verified_payload: dict[str, Any],
    request: Request | None = None,
) -> FulfillmentResult:
    from app.services.card_holds import _lock_payment

    payment = _lock_payment(db, payment)
    mapped_status = map_sumup_checkout_status(verified_payload.get("status"))
    payment.raw_last_status_response = verified_payload
    member = payment.member

    # Delayed provider events must never turn an acknowledged payment back
    # into a retryable checkout or release its reserved card.
    if payment_status_is_paid(payment.status) and mapped_status != MembershipPaymentStatus.COMPLETED.value:
        return FulfillmentResult(issued_card=False, reason="already_completed")

    if mapped_status == MembershipPaymentStatus.COMPLETED.value:
        return apply_membership_payment_completion(
            db=db,
            payment=payment,
            member=member,
            org=org,
            verified_payload=verified_payload,
            request=request,
        )

    payment.status = mapped_status
    if mapped_status == MembershipPaymentStatus.EXPIRED.value:
        from app.services.card_holds import release_payment_reservation

        release_payment_reservation(db, payment, verified_payload=verified_payload)
    if (
        member is not None
        and getattr(payment, "payment_kind", None) != "renewal"
        and not payment_status_is_paid(member.payment_status)
        and mapped_status in {
            MembershipPaymentStatus.FAILED.value,
            MembershipPaymentStatus.CANCELLED.value,
            MembershipPaymentStatus.EXPIRED.value,
        }
    ):
        member.payment_required = organization_requires_membership_payment(org)
        member.payment_status = mapped_status
        sync_member_card_payment_flags(member, org)
    return FulfillmentResult(issued_card=False, reason=mapped_status)
