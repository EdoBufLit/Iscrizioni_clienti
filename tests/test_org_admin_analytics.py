from __future__ import annotations

from datetime import date, datetime, time
from uuid import uuid4

import pytest

from app.db import SessionLocal
from app.models import (
    AdminRole,
    AdminUser,
    AnnualMembershipTerm,
    AttendanceStation,
    CardBatch,
    Member,
    MemberAttendance,
    MemberStatus,
    Organization,
    TemporaryMembershipPurchase,
)
from app.services import org_admin_analytics
from app.services.annual_memberships import as_rome_datetime, sync_annual_membership_term
from app.services.org_admin_sessions import ORG_ADMIN_SESSION_COOKIE, create_org_admin_persistent_session


URL = "/api/org-admin/analytics"


@pytest.fixture
def db():
    with SessionLocal() as db:
        yield db


@pytest.fixture
def orgs(db):
    orgs = [
        Organization(name=name, slug=f"{name.lower()}-{uuid4().hex}", is_active=True)
        for name in ("Circolo", "Altro")
    ]
    db.add_all(orgs)
    db.commit()
    return orgs


@pytest.fixture
def signed_in_org_admin(client, db, orgs):
    client.cookies.clear()
    admin = AdminUser(
        email=f"analytics-{uuid4().hex}@example.test",
        role=AdminRole.ORG_ADMIN,
        org_id=orgs[0].id,
        is_active=True,
    )
    db.add(admin)
    db.flush()
    _, token = create_org_admin_persistent_session(db, admin, mfa_verified=True)
    db.commit()
    client.cookies.set(ORG_ADMIN_SESSION_COOKIE, token)
    yield client
    client.cookies.clear()


def _member(db, org_id, *, name="Giulia", surname="Rossi", card_no=None, valid_from=None, deleted_at=None):
    member = Member(
        org_id=org_id,
        first_name=name,
        last_name=surname,
        email=f"analytics-{uuid4().hex}@example.test",
        status=MemberStatus.ACTIVE if card_no is not None else MemberStatus.PENDING_DOCS,
        card_no=card_no,
        card_year=2026 if card_no is not None else None,
        valid_from=datetime.fromisoformat(valid_from) if valid_from else None,
        deleted_at=deleted_at,
    )
    db.add(member)
    db.flush()
    return member


def _annual_term(db, member, *, year=2026, card_no=None, when=None, status="active"):
    db.add(AnnualMembershipTerm(
        member_id=member.id,
        org_id=member.org_id,
        membership_year=year,
        starts_on=date(year, 1, 1),
        valid_through=date(year + 1, 1, 1),
        status=status,
        card_no=card_no,
        card_year=year if card_no is not None else None,
        issued_at=datetime.fromisoformat(when) if when else None,
    ))


def _check_in(db, member, day, *, source="qr", org_id=None):
    db.add(MemberAttendance(
        org_id=member.org_id if org_id is None else org_id,
        member_id=member.id,
        card_no=member.card_no,
        card_year=member.card_year,
        attendance_date=day,
        checked_in_at=datetime.combine(day, time(hour=11)),
        membership_type="annual",
        source=source,
    ))


def test_analytics_require_an_org_admin_session(client):
    client.cookies.clear()
    assert client.get(f"{URL}/membership").status_code == 401
    assert client.get(f"{URL}/attendance").status_code == 401
    assert client.get(f"{URL}/attendance/members/1").status_code == 401


def test_membership_counts_issue_history_and_renewals_on_rome_calendar(
    signed_in_org_admin, db, orgs, monkeypatch
):
    org_id, other_org_id = (org.id for org in orgs)
    now = datetime.fromisoformat("2026-12-07T23:00:00+00:00")
    monkeypatch.setattr(
        org_admin_analytics, "as_rome_datetime", lambda value=None: as_rome_datetime(now if value is None else value)
    )
    renewed = _member(db, org_id, card_no=3010, valid_from="2026-12-07T18:00:00")
    _annual_term(db, renewed, year=2026, card_no=3010, when="2026-11-30T23:15:00+00:00")
    _annual_term(db, renewed, year=2025, card_no=3009, when="2026-11-01T22:59:00+00:00", status="expired")

    converted = _member(db, org_id, card_no=3011, valid_from="2026-12-06T22:00:00")
    _annual_term(db, converted, card_no=3011, when="2026-12-06T20:00:00+00:00")
    db.add(TemporaryMembershipPurchase(
        member_id=converted.id,
        org_id=org_id,
        source="member_area",
        method="cash",
        status="expired",
        card_no=3011,
        card_year=2026,
        issued_at=datetime.fromisoformat("2026-12-06T23:00:00+00:00"),
    ))
    _member(db, org_id, card_no=3012, valid_from="2026-12-07T22:59:59")
    _member(db, org_id, card_no=3013, valid_from="2026-12-06T22:59:59")
    _member(db, org_id, card_no=3014, valid_from="2026-12-07T23:00:00")
    _member(db, other_org_id, card_no=3012, valid_from="2026-12-07T10:00:00")
    unissued = _member(db, org_id)
    _annual_term(db, unissued, when="2026-12-07T20:00:00+00:00", status="paid_waiting_card")
    db.add(CardBatch(org_id=org_id, start_no=81000, end_no=81099, year=2026, next_no=81000))
    db.commit()

    response = signed_in_org_admin.get(f"{URL}/membership")
    assert response.status_code == 200, response.text
    periods = response.json()["periods"]
    assert (periods["day"]["start"], periods["day"]["end"]) == ("2026-12-07", "2026-12-07")
    assert [point["count"] for point in periods["day"]["points"]] == [1, 0, 0, 0, 0, 1]
    assert (periods["week"]["start"], periods["week"]["end"]) == ("2026-11-30", "2026-12-06")
    assert [point["count"] for point in periods["week"]["points"]] == [0, 1, 0, 0, 0, 0, 1]
    assert (periods["month"]["start"], periods["month"]["end"]) == ("2026-11-01", "2026-11-30")
    assert [point["count"] for point in periods["month"]["points"]] == [1] + [0] * 29


def test_membership_yesterday_remains_one_local_day_when_dst_starts(db, orgs):
    org_id = orgs[0].id
    _member(db, org_id, card_no=5011, valid_from="2026-03-28T22:59:59")
    _member(db, org_id, card_no=5012, valid_from="2026-03-28T23:00:00")
    _member(db, org_id, card_no=5013, valid_from="2026-03-29T04:30:00")
    _member(db, org_id, card_no=5014, valid_from="2026-03-29T21:59:59")
    _member(db, org_id, card_no=5015, valid_from="2026-03-29T22:00:00")
    db.commit()

    now = datetime.fromisoformat("2026-03-29T22:00:00+00:00")
    day = org_admin_analytics.membership_trend(db, org_id, now=now)["periods"]["day"]
    assert (day["start"], day["end"]) == ("2026-03-29", "2026-03-29")
    assert [point["count"] for point in day["points"]] == [1, 1, 0, 0, 0, 1]


@pytest.mark.parametrize("has_waiting_term", (False, True))
def test_new_issue_is_reported_at_fulfillment_and_preserves_effective_dates(db, orgs, has_waiting_term):
    org_id = orgs[0].id
    member = _member(db, org_id, card_no=5021, valid_from="2026-01-15T10:00:00")
    member.joined_at = datetime(2026, 1, 15, 10)
    member.card_email_sent_at = datetime(2026, 2, 1, 10)
    if has_waiting_term:
        db.add(AnnualMembershipTerm(
            org_id=org_id, member_id=member.id, membership_year=2026,
            starts_on=date(2026, 1, 15), valid_through=date(2027, 1, 1),
            status="paid_waiting_card",
        ))
        db.flush()

    issue = datetime.fromisoformat("2026-12-06T23:00:00+00:00")
    term = sync_annual_membership_term(db, member, source="membership_payment", now=issue, issued_now=True)
    assert term is not None
    assert term.issued_at == issue
    assert term.starts_on == date(2026, 1, 15)
    assert member.valid_from == datetime(2026, 1, 15, 10)
    assert term.valid_through == date(2027, 1, 1)
    db.flush()

    today = datetime.fromisoformat("2026-12-07T23:00:00+00:00")
    sync_annual_membership_term(db, member, source="accounting", now=today)
    sync_annual_membership_term(db, member, source="membership_payment", now=today, issued_now=True)
    assert term.issued_at == issue
    db.commit()
    day = org_admin_analytics.membership_trend(db, org_id, now=today)["periods"]["day"]
    assert [point["count"] for point in day["points"]] == [1, 0, 0, 0, 0, 0]


def test_attendance_ranking_and_profile_are_tenant_scoped_and_monthly(signed_in_org_admin, db, orgs):
    org_id, other_org_id = (org.id for org in orgs)
    first = _member(db, org_id, surname="Alfa", card_no=4011)
    second = _member(db, org_id, surname="Beta", card_no=4012)
    archived = _member(db, org_id, surname="Eliminato", card_no=4013, deleted_at=datetime(2026, 12, 4))
    external = _member(db, other_org_id, surname="Altro circolo", card_no=4011)
    without_check_ins = _member(db, org_id, card_no=4014)
    _check_in(db, first, date(2026, 11, 30))
    _check_in(db, first, date(2026, 12, 1), source="manual")
    _check_in(db, second, date(2026, 11, 30))
    _check_in(db, second, date(2026, 12, 1), source="station")
    _check_in(db, archived, date(2026, 10, 4))
    _check_in(db, external, date(2026, 10, 4))
    _check_in(db, external, date(2026, 10, 5), org_id=org_id)
    for i in range(5):
        extra = _member(db, org_id, name=f"Socio {i}", surname="Zeta", card_no=4110 + i)
        _check_in(db, extra, date(2026, 12, 2))
    db.commit()

    ranking = signed_in_org_admin.get(f"{URL}/attendance")
    assert ranking.status_code == 200, ranking.text
    assert ranking.json()["enabled"] is True
    assert ranking.json()["available_months"] == ["2026-12", "2026-11"]
    assert ranking.json()["entries"][:2] == [
        {"member_id": first.id, "name": "Giulia Alfa", "total": 2},
        {"member_id": second.id, "name": "Giulia Beta", "total": 2},
    ]
    assert len(ranking.json()["entries"]) == 5

    november = signed_in_org_admin.get(f"{URL}/attendance", params={"month": "2026-11"}).json()
    assert november["available_months"] == ["2026-12", "2026-11"]
    assert [entry["total"] for entry in november["entries"]] == [1, 1]
    assert signed_in_org_admin.get(f"{URL}/attendance", params={"month": "2026-07"}).json()["entries"] == []
    assert signed_in_org_admin.get(f"{URL}/attendance", params={"month": "2026-13"}).status_code == 422
    assert signed_in_org_admin.get(f"{URL}/attendance", params={"month": "0000-01"}).status_code == 422

    profile = signed_in_org_admin.get(f"{URL}/attendance/members/{first.id}")
    assert profile.status_code == 200, profile.text
    assert profile.json() == {
        "enabled": True,
        "total": 2,
        "months": [{"month": "2026-12", "total": 1}, {"month": "2026-11", "total": 1}],
    }
    no_check_ins = signed_in_org_admin.get(f"{URL}/attendance/members/{without_check_ins.id}").json()
    assert no_check_ins == {"enabled": True, "total": 0, "months": []}
    for member in (archived, external):
        assert signed_in_org_admin.get(f"{URL}/attendance/members/{member.id}").status_code == 404


def test_attendance_is_hidden_until_the_org_uses_presenze(signed_in_org_admin, db, orgs):
    org_id, other_org_id = (org.id for org in orgs)
    own_member = _member(db, org_id, card_no=4301)
    external = _member(db, other_org_id, card_no=4302)
    _check_in(db, external, date(2026, 12, 5))
    db.add(AttendanceStation(org_id=org_id, name="In attesa"))
    db.add(AttendanceStation(
        org_id=org_id, name="Revocata", paired_at=datetime(2026, 11, 5), revoked_at=datetime(2026, 12, 1)
    ))
    db.commit()
    assert signed_in_org_admin.get(f"{URL}/attendance").json() == {
        "enabled": False, "available_months": [], "entries": []
    }
    assert signed_in_org_admin.get(f"{URL}/attendance/members/{own_member.id}").json() == {
        "enabled": False, "total": 0, "months": []
    }

    db.add(AttendanceStation(org_id=org_id, name="Ingresso", paired_at=datetime(2026, 12, 2)))
    db.commit()
    assert signed_in_org_admin.get(f"{URL}/attendance").json() == {
        "enabled": True, "available_months": [], "entries": []
    }
