"""Reproducible SQLite microbenchmarks for Phase 3 (D03-D07).

Run with an isolated temporary database:
    .venv\\Scripts\\python.exe scripts\\bench_phase3.py --sizes 100,1000,5000
"""

from __future__ import annotations

from app.time_utils import utcnow_naive
import argparse
import gc
import json
import os
import shutil
import statistics
import tempfile
import time
import tracemalloc
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import sys  # noqa: E402

TMP_DIR = Path(tempfile.mkdtemp(prefix="assonam-phase3-bench-"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ["APP_ENV"] = "test"
os.environ["DATABASE_URL"] = f"sqlite:///{(TMP_DIR / 'bench.db').as_posix()}"
os.environ.setdefault("SECRET_KEY", "phase3-benchmark-secret")
os.environ.setdefault("BASE_URL", "http://testserver")
os.environ.setdefault("UPLOAD_DIR", str(TMP_DIR / "uploads"))
os.environ.setdefault("SUMUP_CREDENTIALS_ENCRYPTION_KEY", "phase3-benchmark-key-32-bytes")
os.environ.setdefault("AFFILIAZIONE_ENABLED", "true")
os.environ.setdefault("ENABLE_STRIPE_CONNECT_DEMO", "true")

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import event  # noqa: E402

from app.db import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import (  # noqa: E402
    AdminRole,
    AdminUser,
    DocStatus,
    EmailCampaign,
    EmailCampaignRecipient,
    Member,
    MemberDocument,
    MemberStatus,
    MembershipPayment,
    OrgAdminToken,
    Organization,
    TemporaryMembershipPurchase,
)
from app.models_accounting import AccountingAllocation, AccountingReceipt  # noqa: E402
from app.services import member_accounting  # noqa: E402
from app.services.member_filters import build_org_member_query  # noqa: E402
from app.services.member_search import normalize_member_search, search_member_page  # noqa: E402
from app.utils import hash_token  # noqa: E402
from init_db import init_db  # noqa: E402
from unittest.mock import patch  # noqa: E402

init_db()
client: TestClient | None = None


@contextmanager
def capture_sql():
    statements: list[str] = []

    def before(_conn, _cursor, statement, _parameters, _context, _executemany):
        if statement.lstrip().upper().startswith(("SELECT", "WITH")):
            statements.append(statement)

    event.listen(engine, "before_cursor_execute", before)
    try:
        yield statements
    finally:
        event.remove(engine, "before_cursor_execute", before)


def timed(callable_, repeats: int = 3):
    timings = []
    result = None
    queries = 0
    gc.collect()
    for index in range(repeats + 1):
        with capture_sql() as statements:
            start = time.perf_counter()
            result = callable_()
            elapsed = (time.perf_counter() - start) * 1000
        queries = len(statements)
        if index:
            timings.append(elapsed)
    return result, queries, statistics.median(timings)


def memory_bytes(callable_):
    gc.collect()
    tracemalloc.start()
    callable_()
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return peak


def new_org(db, kind: str, size: int, *, login: bool = False):
    suffix = uuid4().hex[:8]
    org = Organization(
        name=f"Bench {kind} {size} {suffix}",
        slug=f"bench-{kind}-{size}-{suffix}",
        is_active=True,
        communications_enabled=True,
        membership_fee_amount=Decimal("25.00"),
    )
    db.add(org)
    db.flush()
    if login:
        admin = AdminUser(
            email=f"admin-{suffix}@example.test",
            org_id=org.id,
            role=AdminRole.ORG_ADMIN,
            is_active=True,
        )
        db.add(admin)
        db.flush()
        raw = f"bench-{suffix}"
        db.add(
            OrgAdminToken(
                admin_id=admin.id,
                token_hash=hash_token(raw),
                expires_at=utcnow_naive() + timedelta(minutes=15),
            )
        )
        db.commit()
        response = client.get(
            f"/api/org-admin/auth/verify?token={raw}", follow_redirects=False
        )
        if response.status_code not in {302, 303, 307, 308}:
            raise RuntimeError(f"login failed: {response.status_code} {response.text}")
    return org


def bench_d03(size: int):
    db = SessionLocal()
    try:
        org = new_org(db, "d03", size, login=True)
        campaign = EmailCampaign(
            association_id=org.id,
            name=f"Campaign {size}",
            subject="Subject",
            body_html="<p>" + ("x" * 16384) + "</p>",
            body_text="x" * 16384,
            compiled_html="<p>" + ("x" * 16384) + "</p>",
            template_type="generic_notice",
            audience_type="active_members",
            status="sent",
        )
        db.add(campaign)
        db.flush()
        db.add_all(
            [
                EmailCampaignRecipient(
                    campaign_id=campaign.id,
                    association_id=org.id,
                    recipient_email=f"recipient-{index}@example.test",
                    delivery_status="sent" if index % 2 else "queued",
                )
                for index in range(size)
            ]
        )
        db.commit()

        def call():
            response = client.get("/api/org-admin/communications/campaigns")
            response.raise_for_status()
            return response

        response, queries, elapsed = timed(call)
        payload = response.json()
        item = payload["items"][0]
        return {
            "case": "D03",
            "size": size,
            "selects": queries,
            "median_ms": round(elapsed, 3),
            "response_bytes": len(response.content),
            "peak_memory_bytes": memory_bytes(call),
            "recipient_count": item["recipient_count"],
            "status_counts": item["recipient_status_counts"],
            "total": payload["total"],
        }
    finally:
        db.close()


def bench_d04(size: int):
    db = SessionLocal()
    try:
        org = new_org(db, "d04", size)
        year = date.today().year
        receipt = AccountingReceipt(
            org_id=org.id,
            amount_cents=100000 + size,
            method="cash",
            paid_on=date.today(),
            source="manual",
        )
        db.add(receipt)
        members = []
        purchases = []
        for index in range(size):
            member = Member(
                org_id=org.id,
                first_name="Temporaneo",
                last_name=f"Test {index:05}",
                email=f"temp-{size}-{index}@example.test",
                status=MemberStatus.ACTIVE,
                membership_type="temporary",
                card_no=700000 + index,
                card_year=year,
            )
            db.add(member)
            db.flush()
            members.append(member)
            purchase = TemporaryMembershipPurchase(
                org_id=org.id,
                member_id=member.id,
                status="active",
                method="cash",
                amount=Decimal("10.00"),
                currency="EUR",
                card_no=member.card_no,
                card_year=year,
            )
            db.add(purchase)
            purchases.append(purchase)
        db.flush()
        db.commit()
        receipt_id = receipt.id

        def call():
            session = SessionLocal()
            try:
                local_receipt = session.get(AccountingReceipt, receipt_id)
                return member_accounting.suggestions(
                    session, receipt=local_receipt, limit=min(size, 25)
                )
            finally:
                session.close()

        result, queries, elapsed = timed(call, repeats=2)
        return {
            "case": "D04",
            "size": size,
            "selects": queries,
            "median_ms": round(elapsed, 3),
            "items": len(result["items"]),
            "total": result["total"],
            "first_paid_cents": result["items"][0]["paid_cents"] if result["items"] else None,
            "peak_memory_bytes": memory_bytes(call),
        }
    finally:
        db.close()


def bench_d05(size: int):
    db = SessionLocal()
    try:
        org = new_org(db, "d05", size, login=True)
        members = []
        for index in range(size):
            member = Member(
                org_id=org.id,
                first_name="Socio",
                last_name=f"Bench {index:05}",
                email=f"member-{size}-{index}@example.test",
                status=MemberStatus.ACTIVE,
                membership_type="annual",
                card_no=100000 + index,
                card_year=date.today().year,
                password_hash="hash",
                joined_at=utcnow_naive() - timedelta(days=index),
            )
            members.append(member)
        db.add_all(members)
        db.flush()
        statuses = [
            DocStatus.APPROVED.value,
            DocStatus.PENDING.value,
            DocStatus.UPLOADED.value,
            DocStatus.REJECTED.value,
        ]
        documents = []
        for index, member in enumerate(members[: min(size, 25)]):
            for doc_index in range(5):
                documents.append(
                    MemberDocument(
                        member_id=member.id,
                        doc_type=f"doc-{doc_index}",
                        status=statuses[(index + doc_index) % len(statuses)],
                    )
                )
        db.add_all(documents)
        db.commit()

        def call_default():
            response = client.get("/api/org-admin/members?limit=25")
            response.raise_for_status()
            return response

        def call_without_summary():
            response = client.get("/api/org-admin/members?limit=25&include_summary=false")
            response.raise_for_status()
            return response

        response, queries, elapsed = timed(call_default)
        payload = response.json()
        _, queries_without, elapsed_without = timed(call_without_summary)
        return {
            "case": "D05",
            "size": size,
            "selects_default": queries,
            "median_ms_default": round(elapsed, 3),
            "selects_without_summary": queries_without,
            "median_ms_without_summary": round(elapsed_without, 3),
            "response_bytes": len(response.content),
            "items": len(payload["items"]),
            "total": payload["total"],
            "first_document_status": payload["items"][0]["document_status"] if payload["items"] else None,
            "peak_memory_bytes": memory_bytes(call_default),
        }
    finally:
        db.close()


def bench_d06(size: int):
    db = SessionLocal()
    try:
        org = new_org(db, "d06", size, login=True)
        now = utcnow_naive()
        members = []
        for index in range(size):
            status = MemberStatus.PENDING_DOCS if index % 10 == 0 else MemberStatus.ACTIVE
            members.append(
                Member(
                    org_id=org.id,
                    first_name="Socio",
                    last_name=f"Metrics {index:05}",
                    email=f"metrics-{size}-{index}@example.test",
                    status=status,
                    membership_type="annual",
                    card_no=200000 + index,
                    card_year=now.year,
                    valid_until=now + timedelta(days=10 if index % 5 == 0 else 100),
                )
            )
        db.add_all(members)
        db.flush()
        documents = []
        for index, member in enumerate(members[: min(size, 50)]):
            documents.append(
                MemberDocument(
                    member_id=member.id,
                    doc_type="identity",
                    status=DocStatus.PENDING.value if index % 2 else DocStatus.APPROVED.value,
                )
            )
        db.add_all(documents)
        db.commit()

        def call():
            response = client.get("/api/org-admin/metrics")
            response.raise_for_status()
            return response

        response, queries, elapsed = timed(call)
        payload = response.json()
        return {
            "case": "D06",
            "size": size,
            "selects": queries,
            "median_ms": round(elapsed, 3),
            "response_bytes": len(response.content),
            "active_members_count": payload["active_members_count"],
            "expiring_members_count": payload["expiring_members_count"],
            "pending_requests_count": payload["pending_requests_count"],
            "peak_memory_bytes": memory_bytes(call),
        }
    finally:
        db.close()


def bench_d07(size: int):
    db = SessionLocal()
    try:
        org = new_org(db, "d07", size)
        db.add_all(
            [
                Member(
                    org_id=org.id,
                    first_name="Nome",
                    last_name="Rossi",
                    email=f"rossi-{size}-{index}@example.test",
                    status=MemberStatus.ACTIVE,
                    card_no=300000 + index,
                    card_year=date.today().year,
                )
                for index in range(size)
            ]
        )
        db.commit()

        def call():
            session = SessionLocal()
            try:
                query = build_org_member_query(
                    session, org_id=org.id, order="last_name_asc", now=utcnow_naive()
                )
                return search_member_page(
                    query, normalize_member_search("rossa"), limit=25, offset=0
                )
            finally:
                session.close()

        result, queries, elapsed = timed(call, repeats=2)
        members, total, similar = result
        return {
            "case": "D07",
            "size": size,
            "selects": queries,
            "median_ms": round(elapsed, 3),
            "items": len(members),
            "total": total,
            "similar_page_ids": len(similar),
            "peak_memory_bytes": memory_bytes(call),
        }
    finally:
        db.close()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sizes", default="100,1000,5000")
    parser.add_argument("--cases", default="D03,D04,D05,D06,D07")
    args = parser.parse_args()
    sizes = [int(value) for value in args.sizes.split(",") if value.strip()]
    cases = {value.strip().upper() for value in args.cases.split(",")}
    runners = {
        "D03": bench_d03,
        "D04": bench_d04,
        "D05": bench_d05,
        "D06": bench_d06,
        "D07": bench_d07,
    }
    global client
    try:
        with patch("app.middleware.RateLimiter.check"), patch(
            "app.services.security_rate_limits.enforce_db_rate_limit"
        ):
            with TestClient(app) as active_client:
                client = active_client
                for case_name, runner in runners.items():
                    if case_name not in cases:
                        continue
                    for size in sizes:
                        print(json.dumps(runner(size), ensure_ascii=False), flush=True)
    finally:
        try:
            engine.dispose()
        finally:
            shutil.rmtree(TMP_DIR, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
