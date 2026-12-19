from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.config import settings
from app.models import AdminUser, Member, Organization
from app.models_modulistica import Document, Job, Template
from app.services.modulistica import archive, jobs, publications
from app.services.modulistica.schemas import Generate
from app.time_utils import utcnow_naive
from tests import test_card_reservations_postgres

stock_db = test_card_reservations_postgres.stock_db


def test_duplicate_submissions_workers_and_scope(stock_db, tmp_path, monkeypatch):
    sessions, org_id, _ = stock_db
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path))
    monkeypatch.setattr(settings, "DOCUMENT_BATCH", 2)
    with sessions() as db:
        other = Organization(name="Altro", slug=uuid4().hex)
        admin = AdminUser(org_id=org_id, email="prova@example.org")
        people = [
            Member(
                org_id=org_id,
                first_name="Nome",
                last_name=str(i),
                joined_at=utcnow_naive(),
                card_no=i + 1,
            )
            for i in range(7)
        ]
        db.add_all([other, admin, *people])
        db.commit()
        assert db.query(Template).count() == 24
        body = Generate(
            template_id=2,
            revision=1,
            member_ids=[m.id for m in people],
            request_key=uuid4().hex,
        )
    barrier = Barrier(3)

    def submit(_):
        with sessions() as db:
            author = db.get(AdminUser, admin.id)
            barrier.wait(timeout=10)
            return jobs.submit(db, author, body)["id"]

    with ThreadPoolExecutor(3) as pool:
        keys = list(pool.map(submit, range(3)))
        assert len(set(keys)) == 1
        for _ in range(4):
            assert any(list(pool.map(lambda _: jobs.run_batch(sessions), range(3))))
    with sessions() as db:
        assert db.query(Job).one().state == "done"
        docs = db.query(Document).all()
        assert len(docs) == len(list(tmp_path.rglob("*.pdf"))) == 7
        from app.models_modulistica import Publication, PublicationBatch
        query, pairs, _ = publications.roster(db, db.get(Job, keys[0]))
        assert len(pairs) == 7 and query.count() == 7
        db.add(PublicationBatch(job_id=keys[0], author_id=admin.id, pending=pairs, required=True))
        db.commit()
        with ThreadPoolExecutor(3) as pool:
            for _ in range(4):
                assert any(pool.map(lambda _: jobs.run_batch(sessions), range(3)))
        assert db.query(Publication).count() == 7
        from app.routes.document_publications import mine
        first = db.get(Member, pairs[0][1])
        result = mine(q="", category="", pending=True, offset=0, user=(first, first.organization), db=db)
        assert result["total"] == 1 and result["items"][0]["category"] in result["categories"]
        assert not publications.recipients(db, other.id).count()
        for lookup, key in [(jobs.find, keys[0]), (archive.get, docs[0].id)]:
            with pytest.raises(HTTPException) as exc:
                lookup(db, other.id, key)
            assert exc.value.status_code == 404


def test_cancel_concurrently(stock_db):
    from datetime import timedelta
    from app.models import Booking, BookingEvent
    from app.services.booking_customer_actions import cancel_member_booking

    sessions, org_id, _ = stock_db
    with sessions() as db:
        member = Member(org_id=org_id, first_name="Giulia", last_name="Test", joined_at=utcnow_naive())
        db.add(member)
        db.flush()
        booking = Booking(association_id=org_id, member_id=member.id, customer_name="Giulia",
                          booking_date=utcnow_naive().date()+timedelta(days=1), booking_time="20:00")
        db.add(booking)
        db.commit()
        args = booking.id, member.id, org_id, booking.updated_at.isoformat()
    barrier = Barrier(3)

    def cancel(_):
        with sessions() as db:
            barrier.wait(timeout=10)
            result = cancel_member_booking(db, *args)
            db.commit()
            return result.status

    with ThreadPoolExecutor(3) as pool:
        assert list(pool.map(cancel, range(3))) == ["cancelled"] * 3
    with sessions() as db:
        assert db.query(BookingEvent).filter_by(booking_id=args[0], event_type="customer_cancelled_from_member_area").count() == 1
