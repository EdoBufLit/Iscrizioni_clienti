"""Shared UTC helpers and WhatsApp timestamp parsing.

Storage contract:
- Application ``DateTime`` columns are naive and represent UTC.
- Aware datetimes and ISO-8601 strings with offsets are converted to UTC before
  the timezone is removed.
- ISO-8601 strings without an offset, and naive ``datetime`` values, are
  interpreted as UTC (legacy convention already used by the application).
- Numeric Unix timestamps are converted from seconds, or milliseconds when
  greater than 10_000_000_000, to naive UTC.
- Europe/Rome is applied only at calendar/display boundaries, for example via
  ``app.services.annual_memberships.as_rome_datetime``.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def utcnow_aware() -> datetime:
    return datetime.now(timezone.utc)


def utcnow_naive() -> datetime:
    return utcnow_aware().replace(tzinfo=None)


def as_naive_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value
    return value.astimezone(timezone.utc).replace(tzinfo=None)


def parse_iso_datetime_utc(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        return as_naive_utc(value)
    if not isinstance(value, str):
        return None
    raw = value.strip()
    if not raw:
        return None
    if raw.endswith(("Z", "z")):
        raw = f"{raw[:-1]}+00:00"
    try:
        parsed = datetime.fromisoformat(raw)
    except ValueError:
        return None
    return as_naive_utc(parsed)


def parse_timestamp_utc(value: Any) -> datetime | None:
    parsed = parse_iso_datetime_utc(value)
    if parsed is not None:
        return parsed
    if isinstance(value, str):
        stripped = value.strip()
        if not stripped:
            return None
        if stripped.isdigit():
            value = int(stripped)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    timestamp = float(value)
    if timestamp > 10_000_000_000:
        timestamp = timestamp / 1000.0
    try:
        return datetime.fromtimestamp(timestamp, tz=timezone.utc).replace(tzinfo=None)
    except (OverflowError, OSError, ValueError):
        return None
