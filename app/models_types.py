import enum
from datetime import datetime, timezone

from sqlalchemy import JSON, String, TypeDecorator
from sqlalchemy.dialects.postgresql import JSONB


def utcnow_aware() -> datetime:
    return datetime.now(timezone.utc)


GENERIC_JSON_TYPE = JSON().with_variant(JSONB, "postgresql")
EMAIL_PAYLOAD_TYPE = GENERIC_JSON_TYPE


class MemberStatus(str, enum.Enum):
    PENDING_VERIFICATION = "pending_verification"
    PENDING_DOCS = "pending_docs"
    PENDING_CARDS = "pending_cards"
    ACTIVE = "active"
    REJECTED = "rejected"
    EXPIRED = "expired"


class PaymentMethod(str, enum.Enum):
    CASH = "CASH"
    BONIFICO = "BONIFICO"


class OrganizationPaymentProvider(str, enum.Enum):
    NONE = "none"
    SUMUP = "sumup"


class MembershipPaymentStatus(str, enum.Enum):
    NOT_REQUIRED = "not_required"
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    EXPIRED = "expired"
    MANUAL_COMPLETED = "manual_completed"


class MembershipPaymentSource(str, enum.Enum):
    SUMUP = "sumup"
    MANUAL = "manual"


class MembershipPaymentKind(str, enum.Enum):
    INITIAL = "initial"
    RENEWAL = "renewal"
    TEMPORARY = "temporary"


class MembershipType(str, enum.Enum):
    ANNUAL = "annual"
    TEMPORARY = "temporary"


class AnnualMembershipTermStatus(str, enum.Enum):
    DUE = "due"
    PAYMENT_PENDING = "payment_pending"
    APPROVED_WAITING_CARD = "approved_waiting_card"
    PAID_WAITING_CARD = "paid_waiting_card"
    SCHEDULED = "scheduled"
    ACTIVE = "active"
    EXPIRED = "expired"
    CANCELLED = "cancelled"


class TemporaryMembershipDurationUnit(str, enum.Enum):
    HOURS = "hours"
    DAYS = "days"


class SafeMemberStatusType(TypeDecorator):
    """Stores MemberStatus as plain strings; normalises legacy uppercase values on read."""

    impl = String
    cache_ok = True

    _LEGACY_MAP = {
        e.name: e.value for e in MemberStatus
    }  # e.g. "PENDING_DOCS" -> "pending_docs"

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if isinstance(value, MemberStatus):
            return value.value
        return str(value)

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        normalized = self._LEGACY_MAP.get(value, value)
        try:
            return MemberStatus(normalized)
        except ValueError:
            return value


class SafePaymentMethodType(TypeDecorator):
    """Stores payment method as strings while normalizing legacy aliases on read/write."""

    impl = String
    cache_ok = True

    _NORMALIZED_MAP = {
        "cash": PaymentMethod.CASH.value,
        "contanti": PaymentMethod.CASH.value,
        "bonifico": PaymentMethod.BONIFICO.value,
        "bank_transfer": PaymentMethod.BONIFICO.value,
    }

    @classmethod
    def _normalize(cls, value):
        if value is None:
            return None
        cleaned = str(value).strip()
        if cleaned == "":
            return None
        upper = cleaned.upper()
        if upper in {PaymentMethod.CASH.value, PaymentMethod.BONIFICO.value}:
            return upper
        return cls._NORMALIZED_MAP.get(cleaned.lower())

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if isinstance(value, PaymentMethod):
            return value.value
        normalized = self._normalize(value)
        if normalized is None:
            raise ValueError(f"Invalid payment method: {value}")
        return normalized

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        normalized = self._normalize(value)
        if normalized is None:
            return value
        try:
            return PaymentMethod(normalized)
        except ValueError:
            return value


class DocStatus(str, enum.Enum):
    UPLOADED = "uploaded"
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class AdminRole(str, enum.Enum):
    SUPER_ADMIN = "super_admin"
    ORG_ADMIN = "org_admin"


class OrgAdminNotificationType(str, enum.Enum):
    DOCUMENT_GENERAL = "document_general"
    DOCUMENT_ACCOUNTING = "document_accounting"
    MEMBER_DOCUMENT = "member_document"
    LOW_CARDS = "low_cards"
    RENEWAL = "renewal"
    CENTRAL_COMMUNICATION = "central_communication"
    CAPACITY_WARNING = "capacity_warning"
    CAPACITY_REACHED = "capacity_reached"


class MemberNotificationType(str, enum.Enum):
    RENEWAL = "renewal"
    DOCUMENT_REJECTED = "document_rejected"


class SignupSource(str, enum.Enum):
    ASSONAM_FORM = "assonam_form"
    PIENISSIMO = "pienissimo"
    ADMIN = "admin"


class NumberingScopeType(str, enum.Enum):
    SHARED = "shared"
    DEDICATED = "dedicated"


class AffiliationApplicationStatus(str, enum.Enum):
    DRAFT = "draft"
    UNDER_REVIEW = "under_review"
    CHANGES_REQUESTED = "changes_requested"
    APPROVED = "approved"
    REJECTED = "rejected"


class AffiliationDocsStatus(str, enum.Enum):
    PENDING = "pending"
    OK = "ok"
    CHANGES_REQUESTED = "changes_requested"


class AffiliationPaymentMethod(str, enum.Enum):
    STRIPE = "stripe"
    BANK_TRANSFER = "bank_transfer"
    CASH = "cash"


class AffiliationPaymentStatus(str, enum.Enum):
    UNPAID = "unpaid"
    CHECKOUT_PENDING = "checkout_pending"
    PAID = "paid"
    PAYMENT_UNDER_REVIEW = "payment_under_review"
    VERIFIED = "verified"
    FAILED = "failed"


class AffiliationDocumentStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class ReferralStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REWARDED = "rewarded"


class VideoJobStatus(str, enum.Enum):
    QUEUED = "queued"
    PROCESSING = "processing"
    DONE = "done"
    FAILED = "failed"


class AffiliationVideoMode(str, enum.Enum):
    REVIEW = "review"
    PAYMENT_PENDING = "payment_pending"
    APPROVED = "approved"


class TokenType(str, enum.Enum):
    SIGNUP_CONTINUE = "signup_continue"
    REGISTRATION_CONTINUATION = "registration_continuation"
    LOGIN_MAGIC_LINK = "login_magic_link"
    PASSWORD_RESET = "password_reset"


class EmailOutboxStatus(str, enum.Enum):
    QUEUED = "queued"
    SENDING = "sending"
    SENT = "sent"
    FAILED = "failed"
    SUPPRESSED = "suppressed"


class WhatsAppWebhookEventStatus(str, enum.Enum):
    QUEUED = "queued"
    PROCESSING = "processing"
    PROCESSED = "processed"
    FAILED = "failed"
    SKIPPED = "skipped"


class BookingStatus(str, enum.Enum):
    NEW = "new"
    PENDING = "pending"
    CONFIRMED = "confirmed"
    SEATED = "seated"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    NO_SHOW = "no_show"
