from datetime import date, datetime, timezone
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.db import SessionLocal
from app.models import AnnualMembershipTerm, Member, MemberStatus, Organization
from app.routes import public
from app.services import apple_wallet_delivery, google_wallet, google_wallet_sync
from app.services.card_verification import build_card_verification_token, build_wallet_verification_url
from app.services.email_campaigns import AUDIENCE_RENEWAL_DUE, _member_matches_audience
from app.services.email_templates import build_template_context
from app.services.numbering_scopes import ensure_assonam_central_scope, ensure_dedicated_scope


class JuneClock(datetime):
    current = datetime(2027, 6, 15, 21, 59, 59, tzinfo=timezone.utc)

    @classmethod
    def now(cls, tz=None):
        return cls.current.astimezone(tz) if tz else cls.current.replace(tzinfo=None)

    @classmethod
    def utcnow(cls):
        return cls.current.replace(tzinfo=None)


def _issued_card(db, *, rolling):
    org = Organization(name="Circolo di collaudo", slug=f"expiry-check-{uuid4().hex}")
    db.add(org)
    db.flush()
    scope = ensure_dedicated_scope(db, org) if rolling else ensure_assonam_central_scope(db)
    org.numbering_scope = scope
    recorded_end = date(2027, 6, 15)
    member = Member(
        org_id=org.id,
        first_name="Tessera",
        last_name="Collaudo",
        status=MemberStatus.ACTIVE,
        membership_type="annual",
        numbering_scope_id=scope.id,
        card_no=8_000_000 + org.id,
        card_year=2026,
        valid_from=datetime(2026, 6, 15),
        annual_rolling_valid_through=recorded_end if rolling else None,
    )
    db.add(member)
    db.flush()
    db.add(AnnualMembershipTerm(
        member_id=member.id,
        org_id=org.id,
        numbering_scope_id=scope.id,
        card_no=member.card_no,
        card_year=2026,
        membership_year=2026,
        starts_on=date(2026, 6, 15),
        # A legacy record with a later date is still bounded by the association year.
        valid_through=recorded_end,
        rolling_validity=rolling,
        status="active",
    ))
    db.commit()
    return member


def _identity(member):
    return dict(member_id=member.id, org_id=member.org_id, card_number=member.card_no, card_year=member.card_year)


def test_legacy_and_compact_verification_with_individual_expiry(client, monkeypatch):
    monkeypatch.setattr(JuneClock, "current", datetime(2027, 6, 15, 21, 59, 59, tzinfo=timezone.utc))
    monkeypatch.setattr(public, "utcnow_naive", JuneClock.utcnow)
    with SessionLocal() as db:
        rolling = _identity(_issued_card(db, rolling=True))
        calendar = _identity(_issued_card(db, rolling=False))

    for identity, valid, date_text in (
        (rolling, True, "2027-06-15"),
        (calendar, False, "2027-01-01"),
    ):
        for path in (
            f"/api/cards/verify/{build_card_verification_token(**identity)}",
            build_wallet_verification_url("", **identity),
        ):
            payload = client.get(path + "?format=json").json()
            assert payload["valid"] is valid
            assert payload["card"]["valid_until"].startswith(date_text)

    JuneClock.current = datetime(2027, 6, 15, 22, tzinfo=timezone.utc)
    expired = client.get(build_wallet_verification_url("", **rolling) + "?format=json").json()
    assert expired["valid"] is False
    assert expired["card"]["valid_until"].startswith("2027-06-15")


def test_rolling_date_reaches_card_downloads_and_wallets(client, monkeypatch):
    monkeypatch.setattr(JuneClock, "current", datetime(2027, 6, 15, 21, tzinfo=timezone.utc))
    monkeypatch.setattr(public, "utcnow_naive", JuneClock.utcnow)
    monkeypatch.setattr(apple_wallet_delivery, "datetime", JuneClock)
    monkeypatch.setattr(apple_wallet_delivery, "apple_wallet_available", lambda: True)
    monkeypatch.setattr(google_wallet, "utcnow_naive", JuneClock.utcnow)
    with SessionLocal() as db:
        member = _issued_card(db, rolling=True)
        token = build_card_verification_token(**_identity(member))
        snapshot = google_wallet_sync.snapshot_wallet_member(db, member)
        calls = {}

        def capture_apple(**kwargs):
            calls["apple"] = kwargs
            return b"signed-test-pass"

        def capture_pdf(**kwargs):
            calls["pdf"] = kwargs
            return b"test-pdf"

        def capture_png(**kwargs):
            calls["png"] = kwargs
            return b"test-png"

        monkeypatch.setattr(apple_wallet_delivery, "build_apple_wallet_pass", capture_apple)
        monkeypatch.setattr(public, "generate_card_pdf_bytes", capture_pdf)
        monkeypatch.setattr(public, "generate_card_image_bytes", capture_png)

        apple = apple_wallet_delivery.apple_wallet_pass_response(
            db, qr_token=token, backend_base_url="https://assonam.test", head=False,
        )
        assert apple.body == b"signed-test-pass"
        assert calls["apple"]["valid_until"].isoformat() == "2027-06-15T23:59:59.999999+02:00"

    google = google_wallet._build_generic_object_payload(
        member=snapshot, class_id="123456.card", object_id="123456.synthetic",
    )
    assert google["state"] == "ACTIVE"
    assert google["validTimeInterval"]["end"]["date"] == "2027-06-15T21:59:59.999999Z"

    assert client.get(f"/api/cards/{token}/download.pdf").content == b"test-pdf"
    assert client.get(f"/api/cards/{token}/image.png").content == b"test-png"
    assert calls["pdf"]["valid_until_text"] == "15/06/2027 23:59"
    assert calls["png"]["valid_until_text"] == "15/06/2027"
    assert "15/06/2027 23:59" in client.get(f"/api/cards/{token}/download").text

    JuneClock.current = datetime(2027, 6, 15, 22, tzinfo=timezone.utc)
    google = google_wallet._build_generic_object_payload(
        member=snapshot, class_id="123456.card", object_id="123456.synthetic",
    )
    assert google["state"] == "INACTIVE"
    with SessionLocal() as db, pytest.raises(HTTPException) as expired:
        apple_wallet_delivery.apple_wallet_pass_response(
            db, qr_token=token, backend_base_url="https://assonam.test", head=False,
        )
    assert expired.value.status_code == 410


def test_renewal_campaign_audience_uses_the_individual_expiry_window():
    with SessionLocal() as db:
        member = _issued_card(db, rolling=True)
        assert not _member_matches_audience(member, audience_type=AUDIENCE_RENEWAL_DUE, now=datetime(2027, 3, 1))
        assert _member_matches_audience(member, audience_type=AUDIENCE_RENEWAL_DUE, now=datetime(2027, 5, 1))
        assert not _member_matches_audience(member, audience_type=AUDIENCE_RENEWAL_DUE, now=datetime(2027, 6, 16))


def test_communications_templates_use_the_issued_expiry_date():
    with SessionLocal() as db:
        rolling = _issued_card(db, rolling=True)
        calendar = _issued_card(db, rolling=False)
        assert build_template_context(member=rolling)["data_scadenza"] == "15/06/2027"
        assert build_template_context(member=calendar)["data_scadenza"] == "01/01/2027"
