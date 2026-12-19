from __future__ import annotations

import logging
from datetime import date, datetime, time, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.config import settings
from app.models import Booking

logger = logging.getLogger(__name__)


def booking_start_utc(booking: Booking) -> datetime | None:
    booking_date = getattr(booking, "booking_date", None)
    if not isinstance(booking_date, date):
        return None
    raw_time = str(getattr(booking, "booking_time", "") or "").strip()
    parsed_time = time(9, 0)
    if raw_time:
        try:
            parsed_time = time.fromisoformat(raw_time[:5])
        except Exception:
            parsed_time = time(9, 0)
    local_event_at = datetime.combine(booking_date, parsed_time, tzinfo=_booking_timezone())
    return local_event_at.astimezone(timezone.utc)


def _booking_timezone() -> ZoneInfo:
    try:
        return ZoneInfo((settings.APP_TIMEZONE or "Europe/Rome").strip() or "Europe/Rome")
    except ZoneInfoNotFoundError:
        logger.warning("booking_reminder_invalid_timezone value=%s fallback=Europe/Rome", settings.APP_TIMEZONE)
        return ZoneInfo("Europe/Rome")
