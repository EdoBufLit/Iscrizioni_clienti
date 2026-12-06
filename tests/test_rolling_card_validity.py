from datetime import date, datetime, timezone
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.db import SessionLocal
from app.models import AnnualMembershipTerm, CardBatch, Member, NumberingScope, Organization
from app.services.annual_memberships import (
    annual_term_valid_through,
    build_annual_deactivation_preview,
    rolling_annual_valid_through,
    sync_annual_membership_term,
)
from app.services.member_activity import is_member_active, member_active_filters, member_expired_filters
from app.services.member_maintenance import deactivate_due_annual_memberships
from app.services.member_membership import resolve_member_valid_until
from app.services.renewals import (
    activate_due_renewal_terms,
    ensure_renewal_term,
    request_renewal,
    serialize_member_membership,
)


@pytest.fixture
def db():
    with SessionLocal() as session:
        yield session


def _organization(db, *, scope_type="dedicated"):
    organization = Organization(
        name="Club collaudo", slug=f"validity-{uuid4().hex}", is_active=True,
        annual_card_rolling_validity=True, auto_approve_signup=True,
    )
    db.add(organization)
    db.flush()
    scope = NumberingScope(
        name=f"validity-{uuid4().hex}", scope_type=scope_type, owner_org_id=organization.id,
    )
    db.add(scope)
    db.flush()
    organization.numbering_scope = scope
    db.flush()
    return organization


def _member(db, org, *, number, year, scope=None):
    member = Member(
        organization=org, first_name="Socio", last_name="Collaudo",
        email=f"validity-{uuid4().hex}@example.com", status="active",
        membership_type="annual", card_no=number, card_year=year,
        numbering_scope_id=scope, joined_at=datetime(year, 1, 5),
    )
    db.add(member)
    db.flush()
    return member


def test_rolling_validity_uses_actual_dedicated_allocation_and_preserves_issued_terms(db):
    dedicated = _organization(db)
    central = _organization(db, scope_type="shared")
    now = datetime(2026, 5, 31, 22, 30, tzinfo=timezone.utc)  # 1 June in Rome
    rolling = _member(db, dedicated, number=10, year=2026, scope=dedicated.numbering_scope_id)
    legacy = _member(db, dedicated, number=11, year=2026)
    historical = _member(db, dedicated, number=12, year=2026, scope=dedicated.numbering_scope_id)
    shared = _member(db, central, number=13, year=2026, scope=central.numbering_scope_id)
    term = sync_annual_membership_term(db, rolling, now=now, issued_now=True)
    for member, issued_now in [(legacy, True), (historical, False), (shared, True)]:
        calendar_term = sync_annual_membership_term(db, member, now=now, issued_now=issued_now)
        assert calendar_term.rolling_validity is False
        assert member.annual_rolling_valid_through is None
        assert annual_term_valid_through(calendar_term) == date(2027, 1, 1)

    assert term.rolling_validity is True
    assert term.starts_on == date(2026, 6, 1)
    assert term.valid_through == rolling.annual_rolling_valid_through == date(2027, 6, 1)
    assert rolling.valid_from == now.replace(tzinfo=None)
    assert resolve_member_valid_until(rolling).date() == date(2027, 6, 1)
    dedicated.annual_card_rolling_validity = False
    db.flush()
    retry = sync_annual_membership_term(db, rolling, now=datetime(2027, 2, 1), issued_now=True)
    assert retry.id == term.id and retry.valid_through == date(2027, 6, 1)


def test_calendar_closure_ignores_rolling_cards_until_their_expiry(db):
    org = _organization(db)
    rolling = _member(db, org, number=20, year=2026, scope=org.numbering_scope_id)
    fixed = _member(db, org, number=21, year=2026, scope=org.numbering_scope_id)
    issue = datetime(2026, 6, 1, 12, tzinfo=timezone.utc)
    rolling_term = sync_annual_membership_term(db, rolling, now=issue, issued_now=True)
    fixed_term = sync_annual_membership_term(db, fixed, now=issue)
    db.flush()
    db.expire_all()
    january = datetime(2027, 1, 2, 12, tzinfo=timezone.utc)
    preview = build_annual_deactivation_preview(db, membership_year=2026, now=january)
    assert fixed_term.id in preview["term_ids"] and rolling_term.id not in preview["term_ids"]
    deactivate_due_annual_memberships(db=db, now=january)
    assert fixed_term.status == "expired" and rolling_term.status == "active"
    anniversary_end = datetime(2027, 6, 1, 21, 59, tzinfo=timezone.utc)
    assert is_member_active(rolling, now=anniversary_end)
    assert db.query(Member).filter(Member.id == rolling.id, *member_active_filters(now=anniversary_end)).count() == 1
    assert db.query(Member).filter(Member.id == rolling.id, *member_expired_filters(now=anniversary_end)).count() == 0
    next_day = datetime(2027, 6, 1, 22, 0, tzinfo=timezone.utc)
    expired = deactivate_due_annual_memberships(db=db, now=next_day)
    assert rolling_term.id in expired["term_ids"]
    assert rolling_term.status == "expired" and not is_member_active(rolling, now=next_day)
    assert db.query(Member).filter(Member.id == rolling.id, *member_active_filters(now=next_day)).count() == 0
    assert db.query(Member).filter(Member.id == rolling.id, *member_expired_filters(now=next_day)).count() == 1
    assert rolling_term.id not in deactivate_due_annual_memberships(db=db, now=next_day)["term_ids"]


@pytest.mark.parametrize(
    ("renewal", "starts_on", "status"),
    [
        (datetime(2027, 11, 20, 12), date(2027, 12, 16), "scheduled"),
        (datetime(2028, 1, 15, 12), date(2028, 1, 15), "active"),
    ],
)
def test_rolling_renewals_start_after_coverage_or_on_late_issuance(db, renewal, starts_on, status):
    org = _organization(db)
    member = _member(db, org, number=30, year=2026, scope=org.numbering_scope_id)
    previous = sync_annual_membership_term(
        db, member, now=datetime(2026, 12, 15, 12), issued_now=True
    )
    db.add(CardBatch(
        org_id=org.id, numbering_scope_id=org.numbering_scope_id,
        year=renewal.year, start_no=31, end_no=40, next_no=31,
    ))
    db.flush()
    renewed = request_renewal(db, member=member, now=renewal).term
    db.flush()
    assert renewed.status == status
    assert renewed.rolling_validity is True
    assert renewed.starts_on == starts_on
    assert renewed.valid_through == starts_on.replace(year=starts_on.year + 1)
    assert previous.valid_through == date(2027, 12, 15)
    if renewal.date() < starts_on:
        assert member.card_no == previous.card_no
        activate_due_renewal_terms(
            db, now=datetime.combine(starts_on, datetime.min.time(), tzinfo=timezone.utc)
        )
        assert renewed.status == "active"
    assert member.card_no == renewed.card_no
    assert member.annual_rolling_valid_through == renewed.valid_through
    assert db.query(AnnualMembershipTerm).filter_by(member_id=member.id).count() == 2


def test_calendar_renewal_after_rolling_january_grace_uses_the_coverage_year(db):
    org = _organization(db)
    member = _member(db, org, number=40, year=2026, scope=org.numbering_scope_id)
    sync_annual_membership_term(db, member, now=datetime(2026, 12, 31, 12), issued_now=True)
    for year, start_no in [(2027, 41), (2029, 51)]:
        db.add(CardBatch(
            org_id=org.id, numbering_scope_id=org.numbering_scope_id, year=year,
            start_no=start_no, end_no=start_no + 9, next_no=start_no,
        ))
    db.flush()
    previous = request_renewal(db, member=member, now=datetime(2027, 12, 31, 12)).term
    assert previous.starts_on == date(2028, 1, 1)
    assert previous.valid_through == date(2029, 1, 1)
    activate_due_renewal_terms(db, now=datetime(2028, 1, 1, 12))
    assert previous.status == "active"
    org.annual_card_rolling_validity = False
    db.flush()

    next_renewal_date = datetime(2028, 12, 15, 12)
    assert serialize_member_membership(db, member=member, now=next_renewal_date)["renewal_year"] == 2029
    with pytest.raises(HTTPException, match="prima che possa iniziare"):
        ensure_renewal_term(db, member=member, membership_year=2028, now=next_renewal_date)

    renewed = request_renewal(db, member=member, now=next_renewal_date).term
    assert renewed.card_year == 2029
    assert renewed.starts_on == date(2029, 1, 2)
    assert renewed.valid_through == date(2030, 1, 1)
    assert renewed.rolling_validity is False
    assert member.annual_rolling_valid_through == date(2029, 1, 1)
    activate_due_renewal_terms(db, now=datetime(2029, 1, 2, 12))
    assert renewed.status == "active"
    assert member.annual_rolling_valid_through is None


def test_rolling_expiry_clamps_a_leap_day_to_the_next_february_28():
    assert rolling_annual_valid_through(date(2028, 2, 29)) == date(2029, 2, 28)
