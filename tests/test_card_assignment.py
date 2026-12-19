"""Integration tests for multi-batch annual card allocation."""

from __future__ import annotations

from app.time_utils import utcnow_naive
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import threading
import uuid

import pytest
from fastapi import HTTPException

from app.db import SessionLocal
from app.models import CardBatch, Member, Organization
from app.services.card_allocation import allocate_next_card, release_card_number
from app.services.sqlite_card_allocation_guard import (
    serialize_sqlite_card_allocation_requests,
)


def _issue_card(db, org_id: int, year: int):
    allocation = allocate_next_card(db, org_id, year)
    db.add(Member(
        org_id=org_id, card_no=allocation.card_no, card_year=allocation.year,
        batch_id=allocation.batch_id, numbering_scope_id=allocation.numbering_scope_id,
        email=f"allocated-{uuid.uuid4().hex}@example.com", status="active",
    ))
    db.flush()
    return allocation


@pytest.fixture
def db():
    session = SessionLocal()
    yield session
    session.close()


def _create_org(db, slug_prefix: str) -> Organization:
    suffix = uuid.uuid4().hex[:8]
    org = Organization(
        name=f"Card Alloc {suffix}",
        slug=f"{slug_prefix}-{suffix}",
        is_active=True,
        privacy_version="v1",
    )
    db.add(org)
    db.commit()
    db.refresh(org)
    return org


def _create_batch(
    db,
    *,
    org_id: int,
    year: int,
    start_no: int,
    end_no: int,
    next_no: int | None = None,
) -> CardBatch:
    batch = CardBatch(
        org_id=org_id,
        year=year,
        start_no=start_no,
        end_no=end_no,
        next_no=start_no if next_no is None else next_no,
    )
    db.add(batch)
    db.commit()
    db.refresh(batch)
    return batch


def test_allocate_falls_back_to_next_available_batch_in_same_year(db):
    current_year = utcnow_naive().year
    org = _create_org(db, "card-alloc-fallback")
    _create_batch(db, org_id=org.id, year=current_year, start_no=100, end_no=101, next_no=100)
    _create_batch(db, org_id=org.id, year=current_year, start_no=200, end_no=205, next_no=200)

    first = _issue_card(db, org.id, current_year)
    db.commit()
    second = _issue_card(db, org.id, current_year)
    db.commit()
    third = _issue_card(db, org.id, current_year)
    db.commit()

    assert [first.card_no, second.card_no, third.card_no] == [100, 101, 200]


def test_exhausted_first_batch_uses_second_without_409(db):
    current_year = utcnow_naive().year
    org = _create_org(db, "card-alloc-no-409")
    _create_batch(db, org_id=org.id, year=current_year, start_no=100, end_no=101, next_no=102)
    _create_batch(db, org_id=org.id, year=current_year, start_no=200, end_no=205, next_no=200)

    db.add_all([Member(org_id=org.id, card_no=n, card_year=current_year) for n in (100, 101)])
    db.commit()
    allocation = _issue_card(db, org.id, current_year)
    db.commit()

    assert allocation.card_no == 200


def test_released_cards_are_reused_before_advancing_progressive(db):
    current_year = utcnow_naive().year
    org = _create_org(db, "card-alloc-reuse")
    batch = _create_batch(
        db,
        org_id=org.id,
        year=current_year,
        start_no=3801,
        end_no=3810,
        next_no=3801,
    )

    first = _issue_card(db, org.id, current_year)
    db.commit()
    second = _issue_card(db, org.id, current_year)
    db.commit()
    assert [first.card_no, second.card_no] == [3801, 3802]

    release_card_number(
        db,
        org_id=org.id,
        year=current_year,
        card_no=3801,
        batch_id=batch.id,
    )
    release_card_number(
        db,
        org_id=org.id,
        year=current_year,
        card_no=3802,
        batch_id=batch.id,
    )
    for member in db.query(Member).filter(Member.org_id == org.id).all():
        member.card_no = None
        member.batch_id = None
    db.commit()

    reused_first = _issue_card(db, org.id, current_year)
    db.commit()
    reused_second = _issue_card(db, org.id, current_year)
    db.commit()

    assert [reused_first.card_no, reused_second.card_no] == [3801, 3802]


def test_allocate_returns_409_when_all_batches_exhausted(db):
    current_year = utcnow_naive().year
    org = _create_org(db, "card-alloc-exhausted")
    _create_batch(db, org_id=org.id, year=current_year, start_no=100, end_no=101, next_no=102)
    _create_batch(db, org_id=org.id, year=current_year, start_no=200, end_no=205, next_no=206)

    db.add_all([Member(org_id=org.id, card_no=n, card_year=current_year) for n in (100, 101, *range(200, 206))])
    db.commit()
    with pytest.raises(HTTPException) as exc_info:
        allocate_next_card(db, org.id, current_year)

    assert exc_info.value.status_code == 409
    assert "card_range_exhausted" in str(exc_info.value.detail)


@pytest.mark.parametrize("fill_holes", [False, True])
def test_allocate_is_concurrency_safe_for_10_parallel_requests(db, fill_holes):
    current_year = utcnow_naive().year
    org = _create_org(db, "card-alloc-concurrency")
    org_id = org.id
    start_no = 30000
    _create_batch(
        db,
        org_id=org_id,
        year=current_year,
        start_no=start_no,
        end_no=start_no + 20,
        next_no=start_no + 21 if fill_holes else start_no,
    )
    if fill_holes:
        db.add_all([
            Member(org_id=org_id, card_no=number, card_year=current_year)
            for number in range(start_no + 1, start_no + 20, 2)
        ])
        db.commit()

    barrier = threading.Barrier(10)

    def _worker() -> int:
        session = SessionLocal()
        try:
            barrier.wait(timeout=10)
            allocation = _issue_card(session, org_id, current_year)
            session.commit()
            return allocation.card_no
        finally:
            session.close()

    with ThreadPoolExecutor(max_workers=10) as executor:
        assigned_numbers = list(executor.map(lambda _idx: _worker(), range(10)))

    assert len(assigned_numbers) == 10
    assert len(set(assigned_numbers)) == 10
    step = 2 if fill_holes else 1
    assert sorted(assigned_numbers) == [start_no + step * index for index in range(10)]


def test_request_guard_serializes_allocation_after_realistic_prequery(db):
    current_year = utcnow_naive().year
    org = _create_org(db, "card-alloc-prequery-concurrency")
    org_id = org.id
    start_no = 31000
    _create_batch(
        db,
        org_id=org_id,
        year=current_year,
        start_no=start_no,
        end_no=start_no + 20,
        next_no=start_no,
    )

    barrier = threading.Barrier(10)

    def _worker() -> int:
        session = SessionLocal()
        try:
            barrier.wait(timeout=10)
            with serialize_sqlite_card_allocation_requests():
                # Real issue flows resolve the member/organization before they
                # reach allocate_next_card(). The request guard must therefore
                # be held before that first ORM read, not only inside allocation.
                assert session.query(Organization.id).filter_by(id=org_id).scalar()
                allocation = _issue_card(session, org_id, current_year)
                session.commit()
                return allocation.card_no
        finally:
            session.close()

    with ThreadPoolExecutor(max_workers=10) as executor:
        assigned_numbers = list(executor.map(lambda _idx: _worker(), range(10)))

    assert len(set(assigned_numbers)) == 10
    assert sorted(assigned_numbers) == list(range(start_no, start_no + 10))
