"""Append a booking event within the caller's transaction."""
from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.models import Booking, BookingEvent


def add_booking_event(
    db: Session,
    *,
    booking: Booking,
    event_type: str,
    payload_json: dict[str, Any] | None = None,
    created_by_user_id: int | None = None,
) -> BookingEvent:
    event = BookingEvent(
        booking_id=booking.id,
        event_type=event_type,
        payload_json=payload_json or {},
        created_by_user_id=created_by_user_id,
    )
    db.add(event)
    db.flush()
    return event
