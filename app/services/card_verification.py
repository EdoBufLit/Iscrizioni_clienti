import base64
import hashlib
import hmac
import json
import re
import struct
from datetime import datetime, time, timezone
from types import SimpleNamespace
from typing import Optional, TypedDict, NotRequired
from urllib.parse import parse_qs, unquote, urlparse

from sqlalchemy.orm import Session

from app.config import settings
from app.models import (
    AnnualMembershipTerm,
    AnnualMembershipTermStatus,
    Member,
    MembershipType,
    Organization,
    TemporaryMembershipPurchase,
)
from app.services.annual_memberships import ROME_TIMEZONE, annual_term_valid_through, as_rome_datetime
from app.services.member_activity import (
    MEMBER_INACTIVE_REASON_ASSOCIATION,
    MEMBER_INACTIVE_REASON_DELETED,
    MEMBER_INACTIVE_REASON_EXPIRED,
    MEMBER_INACTIVE_REASON_NOT_APPROVED,
    get_member_inactive_reason,
    is_card_active,
)
from app.services.member_membership import resolve_member_membership_type, resolve_member_valid_until
from app.services.card_identity import DIGITAL_CARD_NAMESPACE, PAPER_CARD_NAMESPACE, card_namespace as resolve_card_namespace

# HMAC domain separator/version string; not a secret.
_TOKEN_PREFIX = "card-verify-v1"  # nosec hardcoded_secret_name
_VERIFY_PATH_RE = re.compile(r"/api/cards/verify/([^/?#]+)")
SHORT_CARD_VERIFICATION_PATH = "/q/"
_SHORT_VERIFY_PATH_RE = re.compile(rf"{re.escape(SHORT_CARD_VERIFICATION_PATH)}([^/?#]+)/?$")
_COMPACT_SIGNING_CONTEXT = b"card-verify-compact-v1\x00"
_COMPACT_RECORD = struct.Struct(">IIIH")
_COMPACT_PAPER_FLAG = 1 << 15
_MAX_INT32 = (1 << 31) - 1
_COMPACT_TOKEN_BYTES = _COMPACT_RECORD.size + hashlib.sha256().digest_size
_COMPACT_TOKEN_CHARS = (_COMPACT_TOKEN_BYTES * 8 + 5) // 6
_COMPACT_TOKEN_RE = re.compile(rf"[A-Za-z0-9_-]{{{_COMPACT_TOKEN_CHARS}}}")


class CardVerificationPayload(TypedDict):
    member_id: int
    org_id: int
    card_number: int
    card_year: int
    card_namespace: NotRequired[str]


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _b64url_decode(value: str) -> bytes:
    padded = value + "=" * (-len(value) % 4)
    return base64.urlsafe_b64decode(padded.encode("ascii"))


def _sign(encoded_payload: str) -> str:
    return hmac.new(
        settings.SECRET_KEY.encode("utf-8"),
        f"{_TOKEN_PREFIX}.{encoded_payload}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def build_card_verification_token(
    member_id: int,
    org_id: int,
    card_number: int,
    card_year: int,
    card_namespace: str = DIGITAL_CARD_NAMESPACE,
) -> str:
    if card_namespace not in {DIGITAL_CARD_NAMESPACE, PAPER_CARD_NAMESPACE}:
        raise ValueError("Unsupported card namespace")
    payload = {
        "v": 1,
        "member_id": member_id,
        "org_id": org_id,
        "card_number": card_number,
        "card_year": card_year,
    }
    if card_namespace == PAPER_CARD_NAMESPACE:
        payload["v"] = 2
        payload["card_namespace"] = PAPER_CARD_NAMESPACE
    encoded_payload = _b64url_encode(
        json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    )
    signature = _sign(encoded_payload)
    return f"{encoded_payload}.{signature}"


def _sign_compact(record: bytes) -> bytes:
    return hmac.digest(settings.SECRET_KEY.encode("utf-8"), _COMPACT_SIGNING_CONTEXT + record, "sha256")


def build_wallet_verification_url(
    backend_base_url: str,
    *,
    member_id: int,
    org_id: int,
    card_number: int,
    card_year: int,
    card_namespace: str = DIGITAL_CARD_NAMESPACE,
) -> str:
    """Keep the original verification identity and fit a Wallet QR into fewer modules."""
    if card_namespace not in {DIGITAL_CARD_NAMESPACE, PAPER_CARD_NAMESPACE}:
        raise ValueError("Unsupported card namespace")
    base = backend_base_url.rstrip("/")
    if (
        all(1 <= value <= _MAX_INT32 for value in (member_id, org_id, card_number))
        and 1 <= card_year < _COMPACT_PAPER_FLAG
    ):
        # The top bit of the year separates imported paper and digital numbers.
        year_and_namespace = card_year | (_COMPACT_PAPER_FLAG if card_namespace == PAPER_CARD_NAMESPACE else 0)
        record = _COMPACT_RECORD.pack(member_id, org_id, card_number, year_and_namespace)
        return base + SHORT_CARD_VERIFICATION_PATH + _b64url_encode(record + _sign_compact(record))
    token = build_card_verification_token(member_id, org_id, card_number, card_year, card_namespace)
    return f"{base}/api/cards/verify/{token}"


def _parse_compact_card_verification_token(token: str) -> Optional[CardVerificationPayload]:
    data = _b64url_decode(token)
    if len(data) != _COMPACT_TOKEN_BYTES or _b64url_encode(data) != token:
        return None
    record, signature = data[:_COMPACT_RECORD.size], data[_COMPACT_RECORD.size:]
    if not hmac.compare_digest(signature, _sign_compact(record)):
        return None
    member_id, org_id, card_number, year_and_namespace = _COMPACT_RECORD.unpack(record)
    card_year = year_and_namespace & (_COMPACT_PAPER_FLAG - 1)
    if not card_year or not all(1 <= value <= _MAX_INT32 for value in (member_id, org_id, card_number)):
        return None
    payload: CardVerificationPayload = {
        "member_id": member_id,
        "org_id": org_id,
        "card_number": card_number,
        "card_year": card_year,
    }
    if year_and_namespace & _COMPACT_PAPER_FLAG:
        payload["card_namespace"] = PAPER_CARD_NAMESPACE
    return payload


def parse_card_verification_token(token: str) -> Optional[CardVerificationPayload]:
    if _COMPACT_TOKEN_RE.fullmatch(token):
        return _parse_compact_card_verification_token(token)
    try:
        encoded_payload, signature = token.split(".", 1)
    except ValueError:
        return None

    expected = _sign(encoded_payload)
    if not hmac.compare_digest(signature, expected):
        return None

    try:
        payload = json.loads(_b64url_decode(encoded_payload).decode("utf-8"))
    except Exception:
        return None

    if not isinstance(payload, dict) or payload.get("v") not in (1, 2):
        return None
    namespace = DIGITAL_CARD_NAMESPACE
    if payload.get("v") == 2:
        if payload.get("card_namespace") != PAPER_CARD_NAMESPACE:
            return None
        namespace = PAPER_CARD_NAMESPACE

    try:
        member_id = int(payload["member_id"])
        org_id = int(payload["org_id"])
        card_number = int(payload["card_number"])
        card_year = int(payload["card_year"])
    except (KeyError, TypeError, ValueError):
        return None

    if min(member_id, org_id, card_number, card_year) <= 0:
        return None

    result = {
        "member_id": member_id,
        "org_id": org_id,
        "card_number": card_number,
        "card_year": card_year,
    }
    if namespace == PAPER_CARD_NAMESPACE:
        result["card_namespace"] = namespace
    return result


def extract_card_verification_token(raw_value: str | None) -> str | None:
    """Extract a signed token from a raw token or one of the existing card URLs."""

    value = (raw_value or "").strip()
    if not value:
        return None
    if parse_card_verification_token(value):
        return value

    parsed = urlparse(value)
    query_token = parse_qs(parsed.query).get("card_token", [None])[0]
    candidates = [query_token]
    path = parsed.path or value
    path_match = _VERIFY_PATH_RE.search(path) or _SHORT_VERIFY_PATH_RE.search(path)
    if path_match:
        candidates.append(path_match.group(1))

    for candidate in candidates:
        normalized = unquote((candidate or "").strip())
        if normalized and parse_card_verification_token(normalized):
            return normalized
    return None


def resolve_card_verification_membership(
    db: Session,
    *,
    payload: CardVerificationPayload,
    checked_at: datetime,
) -> tuple[Member | None, AnnualMembershipTerm | TemporaryMembershipPurchase | None, str]:
    """Resolve the signed card snapshot using the public verifier semantics."""
    namespace = payload.get("card_namespace", DIGITAL_CARD_NAMESPACE)

    member = (
        db.query(Member)
        .filter(
            Member.id == payload["member_id"],
            Member.org_id == payload["org_id"],
        )
        .first()
    )
    term = (
        db.query(AnnualMembershipTerm)
        .filter(
            AnnualMembershipTerm.member_id == payload["member_id"],
            AnnualMembershipTerm.org_id == payload["org_id"],
            AnnualMembershipTerm.card_no == payload["card_number"],
            AnnualMembershipTerm.card_year == payload["card_year"],
            AnnualMembershipTerm.card_namespace == namespace,
        )
        .first()
    )
    if member is None or member.deleted_at is not None:
        return member, term, MEMBER_INACTIVE_REASON_DELETED

    temporary = db.query(TemporaryMembershipPurchase).filter(
        TemporaryMembershipPurchase.member_id == payload["member_id"],
        TemporaryMembershipPurchase.org_id == payload["org_id"],
        TemporaryMembershipPurchase.card_no == payload["card_number"],
        TemporaryMembershipPurchase.card_year == payload["card_year"],
    ).order_by(TemporaryMembershipPurchase.id.desc()).first() if namespace == DIGITAL_CARD_NAMESPACE else None
    # An administrative correction retains the signed card identity. Its
    # current annual term is authoritative; the old temporary purchase remains
    # an immutable historical record with its original expiration.
    current_annual_identity = bool(
        term is not None
        and resolve_member_membership_type(member) == MembershipType.ANNUAL.value
        and member.card_no == payload["card_number"]
        and member.card_year == payload["card_year"]
        and resolve_card_namespace(member) == namespace
    )
    org_active = db.query(Organization.id).filter(
        Organization.id == payload["org_id"],
        Organization.is_active.is_(True),
        Organization.deleted_at.is_(None),
    ).first()
    if org_active is None:
        snapshot = temporary if temporary is not None and not current_annual_identity else term
        return member, snapshot, MEMBER_INACTIVE_REASON_ASSOCIATION
    if temporary is not None and not current_annual_identity:
        checked_utc = checked_at.replace(tzinfo=timezone.utc) if checked_at.tzinfo is None else checked_at.astimezone(timezone.utc)
        expires = temporary.valid_until
        if expires is not None:
            expires = expires.replace(tzinfo=timezone.utc) if expires.tzinfo is None else expires.astimezone(timezone.utc)
        if temporary.status == "expired" or (expires is not None and expires <= checked_utc):
            return member, temporary, MEMBER_INACTIVE_REASON_EXPIRED
        if temporary.status != "active" or (
            member.card_no != temporary.card_no or member.card_year != temporary.card_year
        ):
            return member, temporary, MEMBER_INACTIVE_REASON_NOT_APPROVED
        return member, temporary, get_member_inactive_reason(member, now=checked_at)

    member_inactive_reason = get_member_inactive_reason(member, now=checked_at)
    current_membership_type = resolve_member_membership_type(member)
    if current_membership_type != MembershipType.ANNUAL.value:
        # Legacy explicit type conversions reused their card number. Before a
        # purchase ledger exists the current identity remains authoritative.
        if member.card_no == payload["card_number"] and member.card_year == payload["card_year"] and resolve_card_namespace(member) == namespace:
            return member, None, member_inactive_reason
        if term is not None:
            if (
                term.status == AnnualMembershipTermStatus.EXPIRED.value
                or as_rome_datetime(checked_at).date() > annual_term_valid_through(term)
            ):
                return member, term, MEMBER_INACTIVE_REASON_EXPIRED
            return member, term, MEMBER_INACTIVE_REASON_NOT_APPROVED
        if member_inactive_reason == "" and (
            member.card_no != payload["card_number"]
            or member.card_year != payload["card_year"]
            or resolve_card_namespace(member) != namespace
        ):
            member_inactive_reason = MEMBER_INACTIVE_REASON_NOT_APPROVED
        return member, None, member_inactive_reason
    if member_inactive_reason:
        return member, term, member_inactive_reason

    if term is None:
        inactive_reason = member_inactive_reason
        if inactive_reason == "" and (
            member.card_no != payload["card_number"]
            or member.card_year != payload["card_year"]
            or resolve_card_namespace(member) != namespace
        ):
            inactive_reason = MEMBER_INACTIVE_REASON_NOT_APPROVED
        return member, None, inactive_reason

    local_today = as_rome_datetime(checked_at).date()
    if (
        term.status == AnnualMembershipTermStatus.EXPIRED.value
        or local_today > annual_term_valid_through(term)
    ):
        return member, term, MEMBER_INACTIVE_REASON_EXPIRED
    if (
        term.status
        not in {
            AnnualMembershipTermStatus.ACTIVE.value,
            AnnualMembershipTermStatus.SCHEDULED.value,
        }
        or local_today < term.starts_on
    ):
        return member, term, MEMBER_INACTIVE_REASON_NOT_APPROVED
    return member, term, ""


def card_snapshot_membership_type(snapshot, member: Member | None) -> str:
    if isinstance(snapshot, TemporaryMembershipPurchase):
        return MembershipType.TEMPORARY.value
    if snapshot is not None:
        return MembershipType.ANNUAL.value
    return resolve_member_membership_type(member)


def card_snapshot_valid_until(
    snapshot: AnnualMembershipTerm | TemporaryMembershipPurchase | None,
    member: Member | None,
) -> datetime | None:
    if isinstance(snapshot, TemporaryMembershipPurchase):
        return as_rome_datetime(snapshot.valid_until) if snapshot.valid_until else None
    if snapshot is None:
        return resolve_member_valid_until(member)

    term_expiry = datetime.combine(
        annual_term_valid_through(snapshot),
        time.max,
        tzinfo=ROME_TIMEZONE,
    )
    if (
        member is not None
        and snapshot.card_no is not None
        and snapshot.card_no == member.card_no
        and snapshot.card_year == member.card_year
    ):
        current_expiry = (
            member.valid_until if snapshot.rolling_validity
            else resolve_member_valid_until(member)
        )
        if current_expiry is not None:
            return min(term_expiry, as_rome_datetime(current_expiry))
    return term_expiry


def to_card_status(
    status: object,
    card_number: Optional[int],
    card_year: Optional[int] = None,
    deleted_at: object | None = None,
    now: datetime | None = None,
) -> str:
    stub_member = SimpleNamespace(
        status=status,
        card_no=card_number,
        card_year=card_year,
        deleted_at=deleted_at,
    )
    return "attiva" if is_card_active(stub_member, now=now) else "non_attiva"
