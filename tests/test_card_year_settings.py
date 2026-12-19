from app.time_utils import utcnow_naive
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.db import SessionLocal
from app.models import AdminUser, AnnualMembershipTerm, CardBatch, Member, MembershipPayment, OperationLog, Organization, RechargeRequest
from app.services.annual_memberships import as_rome_datetime, reactivate_current_annual_membership_term, sync_annual_membership_term
from app.services.card_allocation import allocate_next_card
from app.services.card_availability import card_batch_availability, eligible_card_batches
from app.services.card_inventory import compute_org_card_stock
from app.services.card_lot_lifecycle import close_due_card_lots
from app.services.card_lot_registry import create_automatic_card_lot, ensure_recharge_request_batch
from app.services.numbering_scopes import ensure_assonam_central_scope, ensure_dedicated_scope
from app.services.card_reservations import reserve_payment_card, reserved_payment_allocation
from app.services.card_verification import resolve_card_verification_membership
from app.services.card_year_settings import new_batch_issuance_year, serialize_card_year_settings, update_card_year_settings
from tests.test_super_admin_card_lot_management import _login_super_admin


YEAR = as_rome_datetime().year


@pytest.fixture
def db(client):
    with SessionLocal() as session:
        yield session


def org(db):
    owner = Organization(name="Year exception", slug=f"year-exception-{uuid4().hex}", is_active=True)
    db.add(owner)
    db.flush()
    return owner


def lot(db, owner, start=1000, size=300, year=YEAR):
    batch = CardBatch(org_id=owner.id, year=year, start_no=start, end_no=start+size-1, next_no=start, is_enabled=True)
    db.add(batch)
    db.flush()
    return batch


def member(db, owner, **kwargs):
    item = Member(org_id=owner.id, first_name="Synthetic", last_name="Card", email=f"year-{uuid4().hex}@example.test",
                  membership_type="annual", status="active", joined_at=utcnow_naive(), **kwargs)
    db.add(item)
    db.flush()
    return item


def payment(db, owner, holder=None, **kwargs):
    item = MembershipPayment(org_id=owner.id, socio_id=holder.id if holder else None,
        membership_year=kwargs.pop("membership_year", YEAR), payment_kind=kwargs.pop("payment_kind", "initial"),
        amount=Decimal("10.00"), status=kwargs.pop("status", "pending"), source="sumup", provider="sumup", **kwargs)
    db.add(item)
    db.flush()
    return item


def set_flags(db, owner, **kwargs):
    actor = db.query(AdminUser).filter_by(email="admin@assonam.it").one()
    return update_card_year_settings(db, org_id=owner.id, actor_admin_id=actor.id, changes=kwargs)


def snapshot(row):
    return {column.name: getattr(row, column.name) for column in row.__table__.columns}


def test_partial_lot_preserves_assigned_and_reserved_cards_and_other_tenants(db):
    owner, other = org(db), org(db)
    selected, untouched = lot(db, owner), lot(db, other)
    existing = member(db, owner, card_no=selected.start_no, card_year=YEAR, batch_id=selected.id)
    term = sync_annual_membership_term(db, existing)
    held = payment(db, owner, member(db, owner))
    reserve_payment_card(db, held)
    db.flush()
    before = [snapshot(row) for row in (existing, term, held, untouched)]
    result = set_flags(db, owner, batch_id=selected.id, batch_next_year=True)
    assert [snapshot(row) for row in (existing, term, held, untouched)] == before
    assert selected.year == YEAR and selected.issuance_year == YEAR+1
    assert result["future_requests_next_year"] is False
    batch = result["batches"][0]
    assert (batch["total"], batch["assigned"], batch["reserved"], batch["remaining"]) == (300, 1, 1, 298)
    assert compute_org_card_stock(db, owner.id)["remaining"] == 298
    assert allocate_next_card(db, owner.id, YEAR).year == YEAR+1
    assert allocate_next_card(db, other.id, YEAR).year == YEAR


def test_oldest_untouched_lot_is_used_before_selected_advanced_lot(db):
    owner = org(db)
    first, selected = lot(db, owner, start=1, size=1), lot(db, owner)
    set_flags(db, owner, batch_id=selected.id, batch_next_year=True)
    allocation = allocate_next_card(db, owner.id, YEAR)
    assert allocation.batch_id == first.id and allocation.year == YEAR
    member(db, owner, card_no=allocation.card_no, card_year=allocation.year, batch_id=first.id)
    next_allocation = allocate_next_card(db, owner.id, YEAR)
    assert next_allocation.batch_id == selected.id and next_allocation.year == YEAR+1


def test_new_advanced_initial_card_is_usable_now_and_keeps_expiry_after_flag_off(db):
    owner = org(db)
    selected = lot(db, owner)
    set_flags(db, owner, batch_id=selected.id, batch_next_year=True)
    allocation = allocate_next_card(db, owner.id, YEAR)
    issued = member(db, owner, card_no=allocation.card_no, card_year=allocation.year, batch_id=allocation.batch_id)
    term = sync_annual_membership_term(db, issued, source="membership_payment")
    db.flush()
    assert term.membership_year == YEAR+1 and term.card_year == YEAR+1
    assert term.valid_through == date(YEAR+2, 1, 1)
    assert term.starts_on == as_rome_datetime().date() and term.status == "active"
    payload = dict(member_id=issued.id, org_id=owner.id, card_number=issued.card_no, card_year=YEAR+1)
    assert resolve_card_verification_membership(db, payload=payload, checked_at=utcnow_naive())[2] == ""
    before = snapshot(term)
    set_flags(db, owner, batch_id=selected.id, batch_next_year=False)
    sync_annual_membership_term(db, issued, source="membership_payment")
    assert snapshot(term) == before
    assert resolve_card_verification_membership(db, payload=payload, checked_at=utcnow_naive())[2] == ""
    assert allocate_next_card(db, owner.id, YEAR).year == YEAR
    term.status = "cancelled"
    assert reactivate_current_annual_membership_term(db, issued).status == "active"


def test_preexisting_future_renewal_is_not_activated_or_relabelled(db):
    owner = org(db)
    selected = lot(db, owner)
    set_flags(db, owner, batch_id=selected.id, batch_next_year=True)
    issued = member(db, owner, card_no=selected.start_no, card_year=YEAR+1, batch_id=selected.id)
    scheduled = AnnualMembershipTerm(member_id=issued.id, org_id=owner.id, membership_year=YEAR+1,
        starts_on=date(YEAR+1, 1, 1), valid_through=date(YEAR+2, 1, 1), status="scheduled",
        card_no=issued.card_no, card_year=YEAR+1, batch_id=selected.id, source="renewal")
    db.add(scheduled)
    db.flush()
    sync_annual_membership_term(db, issued)
    assert scheduled.status == "scheduled" and scheduled.starts_on == date(YEAR+1, 1, 1)
    with pytest.raises(HTTPException):
        allocate_next_card(db, owner.id, YEAR, allow_year_override=False)
    renewal_payment = payment(db, owner, issued, payment_kind="renewal", membership_year=YEAR)
    with pytest.raises(HTTPException):
        reserve_payment_card(db, renewal_payment)


def test_old_and_new_checkout_holds_keep_reserved_year_when_toggle_changes(db):
    owner = org(db)
    selected = lot(db, owner)
    old_hold = payment(db, owner, member(db, owner))
    old_allocation = reserve_payment_card(db, old_hold)
    set_flags(db, owner, batch_id=selected.id, batch_next_year=True)
    new_hold = payment(db, owner, member(db, owner))
    new_allocation = reserve_payment_card(db, new_hold)
    assert old_allocation.year == YEAR and new_allocation.year == YEAR+1
    with pytest.raises(HTTPException) as locked:
        set_flags(db, owner, batch_id=selected.id, batch_next_year=False)
    assert locked.value.status_code == 409 and selected.issuance_year == YEAR+1
    new_hold.status = "completed"
    assert reserved_payment_allocation(db, new_hold).year == YEAR+1
    set_flags(db, owner, batch_id=selected.id, batch_next_year=False)
    old_hold.status = "completed"
    assert reserved_payment_allocation(db, old_hold).year == YEAR


def test_future_rule_is_independent_scoped_to_activation_year_and_request_time(db):
    owner = org(db)
    owner.numbering_scope_id = ensure_dedicated_scope(db, owner).id
    db.flush()
    selected = lot(db, owner)
    result = set_flags(db, owner, future_requests_next_year=True)
    assert result["future_requests_next_year"] is True and selected.issuance_year is None
    enabled_at = owner.next_year_card_requests_enabled_at
    assert new_batch_issuance_year(owner, YEAR, requested_at=enabled_at) == YEAR+1
    assert new_batch_issuance_year(owner, YEAR, requested_at=enabled_at-timedelta(seconds=1)) is None
    assert new_batch_issuance_year(owner, YEAR+1, requested_at=enabled_at) is None
    assert new_batch_issuance_year(owner, YEAR, now=datetime(YEAR+1, 1, 2, tzinfo=timezone.utc)) is None
    assert new_batch_issuance_year(org(db), YEAR) is None
    actor = db.query(AdminUser).filter_by(email="admin@assonam.it").one()
    created, _ = create_automatic_card_lot(db, organization_id=owner.id, quantity=3, year=YEAR,
        idempotency_key=uuid4().hex, actor_admin_id=actor.id)
    assert created.year == YEAR and created.issuance_year == YEAR+1
    set_flags(db, owner, future_requests_next_year=False)
    assert created.issuance_year == YEAR+1 and selected.issuance_year is None


def test_advanced_residual_stock_survives_new_year_and_closes_following_year(db):
    owner = org(db)
    old, advanced = lot(db, owner, start=1), lot(db, owner)
    set_flags(db, owner, batch_id=advanced.id, batch_next_year=True)
    next_year = datetime(YEAR+1, 1, 2, tzinfo=timezone.utc)
    result = close_due_card_lots(db, org_id=owner.id, now=next_year)
    assert result["batch_ids"] == [old.id]
    assert advanced.is_enabled is True and advanced.year == YEAR
    assert eligible_card_batches(db, org_ids=[owner.id], year=YEAR+1, now=next_year) == [advanced]
    assert serialize_card_year_settings(db, owner, now=next_year)["future_requests_next_year"] is False
    result = close_due_card_lots(db, org_id=owner.id, now=datetime(YEAR+2, 1, 1, tzinfo=timezone.utc))
    assert result["batch_ids"] == [advanced.id]


def test_api_two_flags_independent_idempotent_and_foreign_batch_rejected(client, db):
    _login_super_admin(client)
    owner, other = org(db), org(db)
    selected, foreign = lot(db, owner), lot(db, other)
    db.commit()
    url = f"/api/super-admin/organizations/{owner.id}/card-year-settings"
    response = client.get(url)
    assert response.status_code == 200 and response.json()["batches"][0]["id"] == selected.id
    assert response.json()["next_year_expires_on"] == date(YEAR+2, 1, 1).isoformat()
    changes = dict(batch_id=selected.id, batch_next_year=True, future_requests_next_year=True)
    first = client.patch(url, json=changes)
    assert first.status_code == 200, first.text
    assert first.json()["future_requests_next_year"] and first.json()["batches"][0]["next_year_enabled"]
    assert client.patch(url, json=changes).status_code == 200
    db.expire_all()
    assert db.query(OperationLog).filter_by(entity_id=owner.id, action="org.cards.year_settings_updated").count() == 1
    invalid = client.patch(url, json=dict(batch_id=foreign.id, batch_next_year=True, future_requests_next_year=False))
    assert invalid.status_code == 404
    assert client.get(url).json()["future_requests_next_year"] is True
    for changes in ({}, {"batch_id": selected.id}, {"batch_next_year": True}, {"future_requests_next_year": None}, {"unexpected": True}):
        assert client.patch(url, json=changes).status_code == 422
    assert client.patch(url, json={"future_requests_next_year": False}).json()["batches"][0]["next_year_enabled"]
    client.post("/api/super-admin/auth/logout")
    assert client.get(url).status_code in {401, 403}
    assert client.patch(url, json={"future_requests_next_year": True}).status_code in {401, 403}


def test_rolling_validity_is_optional_for_dedicated_numbering(client, db):
    _login_super_admin(client)
    central, dedicated = org(db), org(db)
    central.numbering_scope_id = ensure_assonam_central_scope(db).id
    dedicated.numbering_scope_id = ensure_dedicated_scope(db, dedicated).id
    lot(db, dedicated)
    original = member(db, dedicated, card_no=20, card_year=YEAR, numbering_scope_id=dedicated.numbering_scope_id)
    term = sync_annual_membership_term(db, original)
    db.commit()
    before = (term.rolling_validity, term.valid_through)

    def url(association):
        return f"/api/super-admin/organizations/{association.id}/card-year-settings"

    assert client.get(url(central)).json()["rolling_validity_eligible"] is False
    assert client.patch(url(central), json={"annual_card_rolling_validity": True}).status_code == 409
    initial = client.get(url(dedicated)).json()
    assert initial["rolling_validity_eligible"] is True
    assert initial["annual_card_rolling_validity"] is False

    assert client.patch(url(dedicated), json={"future_requests_next_year": True}).status_code == 200
    assert client.patch(url(dedicated), json={"annual_card_rolling_validity": True}).status_code == 409
    changed = client.patch(url(dedicated), json={
        "annual_card_rolling_validity": True, "future_requests_next_year": False,
    })
    assert changed.status_code == 200, changed.text
    assert changed.json()["annual_card_rolling_validity"] is True
    batch = initial["batches"][0]
    assert client.patch(url(dedicated), json={"batch_id": batch["id"], "batch_next_year": True}).status_code == 409
    db.expire_all()
    assert (term.rolling_validity, term.valid_through) == before == (False, date(YEAR + 1, 1, 1))


def test_empty_and_closed_lots_cannot_be_advanced(db):
    owner = org(db)
    empty = lot(db, owner, size=1)
    member(db, owner, card_no=empty.start_no, card_year=YEAR, batch_id=empty.id)
    with pytest.raises(HTTPException) as exhausted:
        set_flags(db, owner, batch_id=empty.id, batch_next_year=True)
    assert exhausted.value.status_code == 409
    closed = lot(db, owner, start=2000, year=YEAR-1)
    with pytest.raises(HTTPException) as old:
        set_flags(db, owner, batch_id=closed.id, batch_next_year=True)
    assert old.value.status_code == 409


@pytest.mark.parametrize("source", ["whatsapp", "org_admin_portal"])
def test_new_requested_lots_follow_rule_but_old_delayed_requests_keep_year(db, source):
    owner = org(db)
    central = ensure_assonam_central_scope(db)
    owner.numbering_scope_id = central.id
    db.flush()
    set_flags(db, owner, future_requests_next_year=True)
    enabled_at = owner.next_year_card_requests_enabled_at
    for requested_at, expected in ((enabled_at-timedelta(days=1), None), (enabled_at+timedelta(seconds=1), YEAR+1)):
        request = RechargeRequest(association_id=owner.id, association_name=owner.name,
            requester_whatsapp="synthetic", requested_cards=3, requested_year=YEAR,
            source=source, created_at=requested_at)
        db.add(request)
        db.flush()
        created = ensure_recharge_request_batch(db, request.id)
        assert created.year == YEAR and created.issuance_year == expected
        assert ensure_recharge_request_batch(db, request.id).id == created.id


def test_unchanged_old_hold_does_not_extend_into_next_year(db):
    owner = org(db)
    selected = lot(db, owner)
    held = payment(db, owner, member(db, owner))
    reserve_payment_card(db, held)
    set_flags(db, owner, batch_id=selected.id, batch_next_year=True)
    held.status = "completed"
    db.flush()
    db.refresh(held)
    before = snapshot(held)
    with pytest.raises(HTTPException) as closed:
        reserved_payment_allocation(db, held, now=datetime(YEAR+1, 1, 2, tzinfo=timezone.utc))
    assert closed.value.status_code == 409
    assert snapshot(held) == before and held.reservation_state == "held"


def test_advanced_lot_is_visible_in_both_admin_stock_views_after_rollover(client, db, monkeypatch):
    from app.services import annual_memberships
    from tests.test_org_admin_card_lot_movements import _create_org_admin, _login_org_admin

    owner = org(db)
    old, advanced = lot(db, owner, start=1), lot(db, owner)
    set_flags(db, owner, batch_id=advanced.id, batch_next_year=True)
    db.commit()
    administrator = _create_org_admin(db, owner.id)
    _login_super_admin(client)
    _login_org_admin(client, db, administrator.id)
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            instant = datetime(YEAR+1, 1, 2, tzinfo=timezone.utc)
            return instant.astimezone(tz) if tz else instant.replace(tzinfo=None)
    monkeypatch.setattr(annual_memberships, "datetime", Clock)
    response = client.get(f"/api/super-admin/organizations/{owner.id}/batches")
    assert response.status_code == 200, response.text
    assert response.json()["summary"]["remaining"] == 300
    assert [row["id"] for row in response.json()["batches"]] == [advanced.id]
    for status, expected in (("active", [advanced.id]), ("closed", [])):
        movements = client.get("/api/org-admin/cards/movements", params={"status": status})
        assert movements.status_code == 200, movements.text
        assert [row["id"] for row in movements.json()["items"]] == expected
    all_closed = client.get("/api/org-admin/cards/movements", params={"status": "closed", "all_years": True})
    assert [row["id"] for row in all_closed.json()["items"]] == [old.id]
