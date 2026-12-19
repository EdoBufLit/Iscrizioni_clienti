from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.config import settings
from app.models import AdminUser, Member, Organization
from app.models_modulistica import Document, Job, Template
from app.services.modulistica import archive, jobs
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
        for lookup, key in [(jobs.find, keys[0]), (archive.get, docs[0].id)]:
            with pytest.raises(HTTPException) as exc:
                lookup(db, other.id, key)
            assert exc.value.status_code == 404
