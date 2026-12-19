"""Both scanner endpoints explain rejected cards without exposing other tenants."""

from app.time_utils import utcnow_naive
from datetime import datetime, timedelta
from urllib.parse import urlparse
import uuid

import pytest
from fastapi import HTTPException

from app.db import SessionLocal
from app.models import AdminRole, AdminUser, Member, MemberAttendance, MemberStatus, OrgAdminToken, Organization
from app.services.attendance import check_in_member_from_qr
from app.services.card_verification import build_card_verification_token, build_wallet_verification_url
from app.utils import hash_token


@pytest.fixture(params=["org_admin", "station"])
def scanner_case(client, request):
    client.cookies.clear()
    db = SessionLocal()
    suffix = uuid.uuid4().hex
    org = Organization(name="Scanner QA", slug=f"scanner-qa-{suffix}", is_active=True)
    foreign_org = Organization(name="Private Foreign Club", slug=f"scanner-foreign-{suffix}", is_active=True)
    db.add_all([org, foreign_org])
    db.flush()
    admin = AdminUser(email=f"scanner-{suffix}@example.test", role=AdminRole.ORG_ADMIN, org_id=org.id, is_active=True)
    db.add(admin)
    db.flush()
    raw_token = f"scanner-{suffix}"
    db.add(OrgAdminToken(admin_id=admin.id, token_hash=hash_token(raw_token), expires_at=utcnow_naive() + timedelta(minutes=15)))
    db.commit()
    assert client.get(f"/api/org-admin/auth/verify?token={raw_token}", follow_redirects=False).status_code == 302
    endpoint = "/api/org-admin/attendances/check-in"
    if request.param == "station":
        station = client.post("/api/org-admin/attendance-stations", json={"name": "QA scanner"})
        assert station.status_code == 200, station.text
        client.cookies.clear()
        assert client.get(urlparse(station.json()["pairing_url"]).path, follow_redirects=False).status_code == 303
        endpoint = "/api/attendance-stations/check-in"
    try:
        yield client, db, org, foreign_org, endpoint
    finally:
        client.cookies.clear()
        db.close()


@pytest.mark.parametrize("scenario,expected_status,expected_message", [
    ("external", 404, "QR non valido o non emesso da ASSONAM"),
    ("invalid_signature", 404, "QR non valido o non emesso da ASSONAM"),
    ("foreign", 404, "Tessera di un’altra associazione"),
    ("missing_member", 404, "Tessera non trovata"),
    ("missing_card", 409, "Tessera non trovata"),
    ("deleted", 409, "Tessera non trovata"),
    ("expired_by_date", 409, "Tessera scaduta"),
    ("expired_by_status", 409, "Tessera scaduta"),
    ("not_approved", 409, "Tessera non ancora attiva o non approvata"),
])
def test_scanner_rejections_have_distinct_safe_messages(scanner_case, scenario, expected_status, expected_message):
    client, db, org, foreign_org, endpoint = scanner_case
    now = utcnow_naive()
    member = Member(
        org_id=foreign_org.id if scenario == "foreign" else org.id,
        first_name="Private", last_name="Member", email=f"private-member-{org.id}@example.test",
        status=MemberStatus.ACTIVE, card_no=900_000_000 + org.id,
        card_year=now.year, membership_type="temporary",
        valid_from=now - timedelta(days=1), valid_until=now + timedelta(days=1),
    )
    if scenario == "deleted":
        member.deleted_at = now
    elif scenario == "expired_by_date":
        member.valid_until = now - timedelta(hours=1)
    elif scenario == "expired_by_status":
        member.status = MemberStatus.EXPIRED
    elif scenario == "not_approved":
        member.status = MemberStatus.PENDING_VERIFICATION
    db.add(member)
    db.commit()
    token = build_card_verification_token(
        member.id + 1_000_000 if scenario == "missing_member" else member.id,
        member.org_id,
        member.card_no + 1 if scenario == "missing_card" else member.card_no,
        member.card_year,
    )
    if scenario == "invalid_signature":
        # Keep the recognizable URL and payload but invalidate its signature.
        token = token.rsplit(".", 1)[0] + ".invalid"
    value = "https://example.test/menu" if scenario == "external" else f"https://assonam.it/api/cards/verify/{token}"
    response = client.post(endpoint, json={"qr_value": value})
    assert response.status_code == expected_status, response.text
    assert response.json()["detail"] == expected_message
    assert response.json()["message"] == expected_message
    assert "Private" not in response.text
    assert member.email not in response.text
    assert db.query(MemberAttendance).filter(MemberAttendance.org_id.in_([org.id, foreign_org.id])).count() == 0


def test_legacy_and_wallet_qr_reject_cards_while_their_association_is_inactive(client):
    with SessionLocal() as db:
        suffix = uuid.uuid4().hex
        org = Organization(name="Club QR", slug=f"club-qr-{suffix}", is_active=True)
        db.add(org)
        db.flush()
        admin = AdminUser(email=f"qr-{suffix}@example.test", role=AdminRole.ORG_ADMIN, org_id=org.id, is_active=True)
        now = utcnow_naive()
        member = Member(
            org_id=org.id, first_name="Socio", last_name="QR", email=f"member-{suffix}@example.test",
            status=MemberStatus.ACTIVE, card_no=900_000_000 + org.id, card_year=now.year,
            membership_type="temporary", valid_from=now - timedelta(days=1), valid_until=now + timedelta(days=1),
        )
        db.add_all([admin, member])
        db.commit()
        fields = dict(member_id=member.id, org_id=org.id, card_number=member.card_no, card_year=member.card_year)
        legacy = f"/api/cards/verify/{build_card_verification_token(**fields)}"
        compact = urlparse(build_wallet_verification_url("https://assonam.it", **fields)).path

        assert client.get(legacy).json()["valid"] is True
        assert client.get(compact).json()["valid"] is True
        org.is_active = False
        db.commit()

        for path in (legacy, compact):
            verification = client.get(path).json()
            assert verification["valid"] is False
            assert verification["reason"] == "inactive_association"
            assert verification["card"]["status"] == "non_attiva"
        with pytest.raises(HTTPException) as rejected_check_in:
            check_in_member_from_qr(
                db, org_id=org.id, qr_value=compact, source="manual",
                checked_in_by_admin_id=admin.id,
            )
        assert rejected_check_in.value.status_code == 409
        assert rejected_check_in.value.detail == "Associazione inattiva"
        assert db.query(MemberAttendance).filter_by(org_id=org.id).count() == 0

        org.is_active = True
        db.commit()
        assert client.get(compact).json()["valid"] is True
