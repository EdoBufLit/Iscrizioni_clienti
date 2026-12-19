"""Membership payment status and organization configuration checks."""
from __future__ import annotations

from app.models import MembershipPaymentStatus, Organization, OrganizationPaymentProvider

PAID_MEMBERSHIP_STATUSES = {
    MembershipPaymentStatus.COMPLETED.value,
    MembershipPaymentStatus.MANUAL_COMPLETED.value,
}


RETRYABLE_MEMBERSHIP_STATUSES = {
    MembershipPaymentStatus.FAILED.value,
    MembershipPaymentStatus.CANCELLED.value,
    MembershipPaymentStatus.EXPIRED.value,
}


TERMINAL_MEMBERSHIP_STATUSES = PAID_MEMBERSHIP_STATUSES | RETRYABLE_MEMBERSHIP_STATUSES


def payment_status_is_paid(status: str | None) -> bool:
    normalized = (status or "").strip().lower()
    return normalized in PAID_MEMBERSHIP_STATUSES


def organization_requires_membership_payment(org: Organization | None) -> bool:
    if org is None:
        return False
    provider = (getattr(org, "payment_provider", None) or "").strip().lower()
    return (
        bool(getattr(org, "payment_required_before_card", False))
        and bool(getattr(org, "sumup_enabled", False))
        and provider == OrganizationPaymentProvider.SUMUP.value
    )


def organization_has_sumup_config(org: Organization | None) -> bool:
    if org is None:
        return False
    provider = (getattr(org, "payment_provider", None) or "").strip().lower()
    return (
        provider == OrganizationPaymentProvider.SUMUP.value
        and bool(getattr(org, "sumup_enabled", False))
        and bool(getattr(org, "membership_payment_label", None))
        and getattr(org, "membership_fee_amount", None) is not None
        and bool(getattr(org, "membership_fee_currency", None))
        and bool(getattr(org, "payment_button_label", None))
        and bool(getattr(org, "sumup_api_key_encrypted", None))
    )
