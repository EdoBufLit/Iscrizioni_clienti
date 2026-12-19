"""Document wire payloads without applying FastAPI response coercion or filtering."""
from typing import Any, Literal

from typing_extensions import NotRequired, TypedDict


class MemberRow(TypedDict):
    id: int
    name: str
    email: str | None
    search_match: NotRequired[Literal["exact", "similar"]]
    status: str | None
    workflow_status: str | None
    is_active: bool
    deleted_at: str | None
    card_no: int | None
    card_number: int | None
    card_namespace: str | None
    card_number_label: str | None
    card_year: int | None
    membership_type: Literal["annual", "temporary"] | None
    membership_type_label: str | None
    valid_from: str | None
    valid_until: str | None
    membership_fee_snapshot: float | None
    joined_at: str | None
    created_at: str | None
    docs_count: int
    document_status: str | None
    is_paid: bool
    last_payment_at: str | None
    has_access: bool
    is_manual: bool
    signup_source: str | None
    external_customer_id: str | None


class MemberTotals(TypedDict):
    total_theoretical_membership_fees: float
    issued_members_count: int


class MembersPage(TypedDict):
    items: list[MemberRow]
    total: int
    summary: NotRequired[MemberTotals]


class DashboardMetrics(TypedDict):
    members_count: int
    active_members_count: int | None
    cards_total: int | None
    cards_used: int | None
    cards_remaining: int | None
    pending_requests_count: int | None
    documents_pending_review: int | None
    members_pending_documents_review_count: int | None
    documents_rejected: int | None
    expiring_members_count: int
    members_to_review_count: int
    expired_members_count: int


class BookingDaySummary(TypedDict):
    date: str
    total: int
    pending: int
    confirmed: int
    completed: int
    party_size: int
    request_pending: int


class AgendaSummary(TypedDict):
    days: list[BookingDaySummary]


class SenderDetails(TypedDict):
    from_name: str | None
    from_email: str
    from_header: str
    reply_to: str | None
    fallback_used: bool


class SystemSender(SenderDetails):
    selected_mode: Literal["system"]


class AssociationSender(SenderDetails):
    selected_mode: Literal["system", "association"]


class CommunicationSettings(TypedDict):
    communications_enabled: bool
    whatsapp_enabled: bool
    whatsapp_provider: str | None
    whatsapp_evolution_enabled: bool
    sender_email_local_part: str | None
    email_from_name_override: str | None
    reply_to_email: str | None
    booking_whatsapp_reminder_enabled: bool
    booking_whatsapp_reminder_hours_before: int
    booking_whatsapp_reminder_template: str | None
    mail_from_domain: str | None
    system_email_sender: SystemSender
    association_email_sender: AssociationSender


class CommunicationUsage(TypedDict):
    period_start: str
    period_end: str
    period_label: str
    included_limit: int
    used: int
    extra: int
    extra_cost_cents: int
    extra_cost_eur: float
    unit_extra_cost_cents: int


class ApiError(TypedDict):
    detail: Any
    message: str
    request_id: str
    body: NotRequired[str]


def read_responses(payload: type, *error_statuses: int) -> dict:
    return {200: {"model": payload}, **{code: {"model": ApiError} for code in error_statuses}}
