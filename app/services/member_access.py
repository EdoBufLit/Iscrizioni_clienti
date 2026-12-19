"""Account eligibility for current and former cardholders."""
from __future__ import annotations

from app.models import Member, MemberStatus


def _status_value(value: object) -> str:
    if isinstance(value, MemberStatus):
        return value.value
    return str(value or "").strip().lower()


def can_access_member_account(member: Member | None) -> bool:
    """Keep approved former cardholders able to purchase/renew after expiry."""

    if member is None or member.deleted_at is not None:
        return False
    if _status_value(member.status) == MemberStatus.ACTIVE.value:
        return True
    return (
        _status_value(member.status) == MemberStatus.EXPIRED.value
        and member.card_no is not None
        and member.card_year is not None
    )
