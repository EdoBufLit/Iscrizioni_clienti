from __future__ import annotations

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest

from app.services import whatsapp_sync
from app.services.annual_memberships import annual_membership_expiry_datetime, as_rome_datetime
from app.time_utils import (
    as_naive_utc,
    parse_iso_datetime_utc,
    parse_timestamp_utc,
    utcnow_naive,
)

ROME = ZoneInfo("Europe/Rome")


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("2026-03-18T18:12:00Z", datetime(2026, 3, 18, 18, 12)),
        ("2026-03-18T18:12:00+00:00", datetime(2026, 3, 18, 18, 12)),
        ("2026-03-18T20:12:00+02:00", datetime(2026, 3, 18, 18, 12)),
        ("2026-03-18T13:12:00-05:00", datetime(2026, 3, 18, 18, 12)),
        ("2026-03-18T18:12:00", datetime(2026, 3, 18, 18, 12)),
        (datetime(2026, 3, 18, 20, 12, tzinfo=timezone(timedelta(hours=2))), datetime(2026, 3, 18, 18, 12)),
        (datetime(2026, 3, 18, 18, 12), datetime(2026, 3, 18, 18, 12)),
    ],
)
def test_parse_iso_datetime_normalizes_instants_to_naive_utc(value, expected):
    assert parse_iso_datetime_utc(value) == expected


def test_parse_datetime_invalid_and_blank_values_return_none():
    assert parse_iso_datetime_utc(None) is None
    assert parse_iso_datetime_utc("") is None
    assert parse_iso_datetime_utc("   ") is None
    assert parse_iso_datetime_utc("not-a-date") is None
    assert parse_iso_datetime_utc(123) is None


def test_parse_timestamp_accepts_epoch_seconds_and_milliseconds():
    seconds = datetime(2026, 3, 18, 18, 12, tzinfo=timezone.utc).timestamp()
    expected = datetime(2026, 3, 18, 18, 12)
    assert parse_timestamp_utc(int(seconds)) == expected
    assert parse_timestamp_utc(str(int(seconds))) == expected
    assert parse_timestamp_utc(int(seconds * 1000)) == expected
    assert parse_timestamp_utc("2026-03-18T20:12:00+02:00") == expected
    assert parse_timestamp_utc(True) is None
    assert parse_timestamp_utc("not-a-timestamp") is None


def test_parse_timestamp_converts_offsets_across_spring_dst_boundary():
    before = parse_timestamp_utc("2026-03-29T00:59:00+01:00")
    after = parse_timestamp_utc("2026-03-29T03:00:00+02:00")

    assert before == datetime(2026, 3, 28, 23, 59)
    assert after == datetime(2026, 3, 29, 1, 0)
    assert as_rome_datetime(before).isoformat() == "2026-03-29T00:59:00+01:00"
    assert as_rome_datetime(after).isoformat() == "2026-03-29T03:00:00+02:00"


def test_parse_timestamp_keeps_both_fall_dst_occurrences_distinct():
    first = parse_timestamp_utc("2026-10-25T02:30:00+02:00")
    second = parse_timestamp_utc("2026-10-25T02:30:00+01:00")

    assert first == datetime(2026, 10, 25, 0, 30)
    assert second == datetime(2026, 10, 25, 1, 30)
    assert as_rome_datetime(first).isoformat() == "2026-10-25T02:30:00+02:00"
    assert as_rome_datetime(second).isoformat() == "2026-10-25T02:30:00+01:00"
    assert as_rome_datetime(first).utcoffset() == timedelta(hours=2)
    assert as_rome_datetime(second).utcoffset() == timedelta(hours=1)


def test_parse_timestamp_handles_rome_year_boundary_and_naive_storage():
    utc_instant = parse_timestamp_utc("2026-12-31T23:30:00Z")
    offset_instant = parse_timestamp_utc("2027-01-01T00:30:00+01:00")

    assert utc_instant == offset_instant == datetime(2026, 12, 31, 23, 30)
    assert as_rome_datetime(utc_instant).isoformat() == "2027-01-01T00:30:00+01:00"
    assert as_rome_datetime(utc_instant).year == 2027
    expiry = annual_membership_expiry_datetime(2026)
    assert expiry.isoformat() == "2027-01-01T23:59:59.999999+01:00"
    assert as_rome_datetime(expiry.astimezone(timezone.utc).replace(tzinfo=None)) == expiry


def test_outbound_retry_deadline_is_naive_utc_and_compares_across_offset(monkeypatch):
    monkeypatch.setattr(whatsapp_sync.settings, "WHATSAPP_OUTBOUND_MAX_ATTEMPTS", 3)
    monkeypatch.setattr(whatsapp_sync.settings, "WHATSAPP_OUTBOUND_RETRY_BASE_SECONDS", 60)
    current = parse_timestamp_utc("2026-10-25T02:30:00+02:00")
    message = SimpleNamespace(
        send_attempts=0,
        status="queued",
        failed_at=None,
        last_error=None,
        next_retry_at=None,
        text_body="promemoria",
    )

    fallback = whatsapp_sync._fail_or_fallback_outbound_message(
        None,
        message,
        error_message="timeout",
        current=current,
        retryable=True,
    )

    assert fallback is False
    assert message.next_retry_at == datetime(2026, 10, 25, 0, 31)
    assert parse_timestamp_utc("2026-10-25T01:30:00+01:00") < message.next_retry_at
    assert parse_timestamp_utc("2026-10-25T01:31:00+01:00") >= message.next_retry_at


def test_shared_utc_helpers_return_naive_utc_values():
    now = utcnow_naive()
    assert now.tzinfo is None
    aware = datetime(2026, 3, 18, 20, 12, tzinfo=timezone(timedelta(hours=2)))
    assert as_naive_utc(aware) == datetime(2026, 3, 18, 18, 12)
    assert as_naive_utc(now) == now
