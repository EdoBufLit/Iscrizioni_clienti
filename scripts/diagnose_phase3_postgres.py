"""PostgreSQL diagnostics for Phase 3 D08 on an isolated synthetic database.

Refuses to run unless APP_ENV=test and DATABASE_URL points to an isolated
database named assonam_phase3_test or stock_tests.
"""

from __future__ import annotations

from app.time_utils import utcnow_naive
import argparse
from contextlib import ExitStack
import json
import os
import sys
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from sqlalchemy import event, insert, text
from sqlalchemy.engine import make_url

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import settings  # noqa: E402
from app.db import SQLALCHEMY_DATABASE_URL, SessionLocal, engine  # noqa: E402
from app.models import (  # noqa: E402
    Booking,
    BookingEvent,
    EmailCampaign,
    EmailCampaignRecipient,
    Member,
    MemberDocument,
    Organization,
    TemporaryMembershipPurchase,
    MembershipPayment,
    DocStatus,
    MemberStatus,
)
from app.models_accounting import AccountingAllocation, AccountingReceipt  # noqa: E402
from app.routes import org_admin  # noqa: E402
from app.services import member_accounting, member_search  # noqa: E402
from app.services.member_filters import build_org_member_query  # noqa: E402


def _chunks(rows, size=1000):
    for start in range(0, len(rows), size):
        yield rows[start:start + size]


def _insert(session, model, rows):
    if not rows:
        return
    table = model.__table__
    for chunk in _chunks(rows):
        session.execute(insert(table), chunk)


def _guard_database():
    url = make_url(os.environ.get("DATABASE_URL") or SQLALCHEMY_DATABASE_URL)
    if (
        settings.APP_ENV.lower() != "test"
        or url.get_backend_name() != "postgresql"
        or url.database not in {"assonam_phase3_test", "stock_tests"}
    ):
        raise SystemExit(
            "Refusing: APP_ENV=test and an isolated PostgreSQL database "
            "(assonam_phase3_test or stock_tests) are required."
        )
    return url


def seed_database(session, *, members: int, documents: int, bookings: int, campaigns: int, recipients: int) -> Organization:
    existing = session.query(Organization).filter_by(slug="phase3-d08-main").first()
    if existing is not None:
        return existing
    now = utcnow_naive()
    suffix = utcnow_naive().strftime("%H%M%S")
    _insert(session, Organization, [
        {"name": "Phase3 D08 Main", "slug": "phase3-d08-main", "is_active": True, "communications_enabled": True, "membership_fee_amount": Decimal("25.00"), "membership_fee_currency": "EUR"},
        {"name": "Phase3 D08 Other A", "slug": f"phase3-d08-other-a-{suffix}", "is_active": True, "communications_enabled": False, "membership_fee_amount": Decimal("25.00"), "membership_fee_currency": "EUR"},
        {"name": "Phase3 D08 Other B", "slug": f"phase3-d08-other-b-{suffix}", "is_active": True, "communications_enabled": False, "membership_fee_amount": Decimal("25.00"), "membership_fee_currency": "EUR"},
    ])
    session.flush()
    org = session.query(Organization).filter_by(slug="phase3-d08-main").one()
    others = session.query(Organization).filter(Organization.slug.like("phase3-d08-other-%")).all()
    org_id = org.id
    other_ids = [item.id for item in others]

    member_rows = []
    for index in range(members):
        status = (
            MemberStatus.PENDING_DOCS if index % 17 == 0
            else MemberStatus.EXPIRED if index % 29 == 0
            else MemberStatus.ACTIVE
        )
        member_rows.append({
            "org_id": org_id,
            "first_name": "Nome",
            "last_name": "Rossi" if index % 5 == 0 else f"Cognome {index % 997:03d}",
            "email": f"phase3-d08-{index}@example.test",
            "status": status,
            "membership_type": "temporary" if index % 11 == 0 else "annual",
            "card_no": 100000 + index,
            "card_year": now.year,
            "card_namespace": "digital",
            "joined_at": now - timedelta(days=index % 900),
            "valid_until": now + timedelta(days=10 if index % 8 == 0 else 180),
            "deleted_at": now if index % 53 == 0 else None,
            "password_hash": "hash",
            "payment_status": "completed" if index % 3 == 0 else "not_required",
            "payment_required": False,
        })
    _insert(session, Member, member_rows)
    other_member_rows = []
    for index in range(5000):
        other_member_rows.append({
            "org_id": other_ids[index % len(other_ids)],
            "first_name": "Altro",
            "last_name": f"Socio {index % 500:03d}",
            "email": f"phase3-d08-other-{index}@example.test",
            "status": MemberStatus.ACTIVE,
            "membership_type": "annual",
            "card_no": 900000 + index,
            "card_year": now.year,
            "card_namespace": "digital",
            "joined_at": now - timedelta(days=index % 300),
            "valid_until": now + timedelta(days=90),
        })
    _insert(session, Member, other_member_rows)
    session.flush()
    member_ids = [row[0] for row in session.query(Member.id).filter(Member.org_id == org_id).order_by(Member.id).all()]
    if len(member_ids) > 5000:
        member_ids = member_ids[:5000] + member_ids[-5000:]
    doc_rows = []
    doc_statuses = ["approved", "approved", "pending", "uploaded", "rejected"]
    for index in range(documents):
        doc_rows.append({
            "member_id": member_ids[index % len(member_ids)],
            "doc_type": f"doc-{index % 3}",
            "status": doc_statuses[index % len(doc_statuses)],
            "uploaded_at": now - timedelta(days=index % 300),
        })
    _insert(session, MemberDocument, doc_rows)

    booking_rows = []
    start = date(2026, 10, 1)
    for index in range(bookings):
        booking_rows.append({
            "association_id": org_id if index % 4 else other_ids[index % len(other_ids)],
            "customer_name": f"Cliente {index % 500:03d}",
            "booking_date": start + timedelta(days=index % 120),
            "party_size": 2 + index % 6,
            "status": "confirmed" if index % 5 else "pending",
            "created_at": now - timedelta(hours=index % 500),
        })
    _insert(session, Booking, booking_rows)
    session.flush()
    booking_ids = [row[0] for row in session.query(Booking.id).filter(Booking.association_id == org_id).limit(20000).all()]
    _insert(session, BookingEvent, [
        {"booking_id": booking_ids[index % len(booking_ids)], "event_type": "created", "created_at": now}
        for index in range(min(20000, len(booking_ids)))
    ])

    campaign_rows = []
    body = "<p>" + ("x" * 16384) + "</p>"
    for index in range(campaigns):
        campaign_rows.append({
            "association_id": org_id,
            "name": f"Campagna {index:04d}",
            "subject": f"Oggetto {index}",
            "body_html": body,
            "body_text": body,
            "compiled_html": body,
            "template_type": "generic_notice",
            "audience_type": "active_members",
            "recipient_mode": "all_members",
            "status": "sent",
            "created_at": now - timedelta(hours=index),
            "sent_at": now - timedelta(hours=index),
            "editor_status": "ready",
        })
    _insert(session, EmailCampaign, campaign_rows)
    session.flush()
    campaign_ids = [row[0] for row in session.query(EmailCampaign.id).filter(EmailCampaign.association_id == org_id).all()]
    recipient_rows = []
    for index in range(recipients):
        campaign_id = campaign_ids[index % len(campaign_ids)]
        recipient_rows.append({
            "campaign_id": campaign_id,
            "association_id": org_id,
            "recipient_email": f"rcpt-{index}@example.test",
            "delivery_status": ("sent", "queued", "failed", "processing")[index % 4],
            "created_at": now,
        })
    _insert(session, EmailCampaignRecipient, recipient_rows)

    temp_rows = []
    for index in range(3000):
        member_id = member_ids[index % len(member_ids)]
        temp_rows.append({
            "org_id": org_id,
            "member_id": member_id,
            "status": "active",
            "method": "cash",
            "amount": Decimal("10.00"),
            "currency": "EUR",
            "card_no": 700000 + index,
            "card_year": now.year,
        })
    _insert(session, TemporaryMembershipPurchase, temp_rows)
    session.flush()
    purchase_ids = [row[0] for row in session.query(TemporaryMembershipPurchase.id).filter(TemporaryMembershipPurchase.org_id == org_id).all()]
    receipt_rows = []
    for index in range(3000):
        receipt_rows.append({
            "org_id": org_id,
            "amount_cents": 1000,
            "currency": "EUR",
            "method": "cash",
            "paid_on": date.today(),
            "payer": "Synthetic",
            "reference": f"phase3-{index}",
            "source": "manual",
            "voided": index % 13 == 0,
        })
    _insert(session, AccountingReceipt, receipt_rows)
    session.flush()
    receipt_ids = [row[0] for row in session.query(AccountingReceipt.id).filter(AccountingReceipt.org_id == org_id).all()]
    alloc_rows = []
    for index, purchase_id in enumerate(purchase_ids):
        member_id = member_ids[index % len(member_ids)]
        alloc_rows.append({
            "org_id": org_id,
            "receipt_id": receipt_ids[index % len(receipt_ids)],
            "target_key": f"temporary:{purchase_id}",
            "kind": "temporary",
            "target_id": purchase_id,
            "member_id": member_id,
            "member_name": f"Nome Cognome {index % 997:03d}",
            "expected_cents": 1000,
            "amount_cents": 1000 if index % 2 else 400,
            "reversed_at": now if index % 23 == 0 else None,
        })
    _insert(session, AccountingAllocation, alloc_rows)
    payment_rows = []
    for index in range(min(3000, len(purchase_ids))):
        payment_rows.append({
            "org_id": org_id,
            "socio_id": member_ids[index % len(member_ids)],
            "temporary_purchase_id": purchase_ids[index],
            "payment_kind": "temporary",
            "provider": "sumup",
            "amount": Decimal("10.00"),
            "currency": "EUR",
            "status": "completed" if index % 2 else "pending",
            "source": "sumup",
            "confirmed_at": now if index % 2 else None,
        })
    _insert(session, MembershipPayment, payment_rows)
    session.commit()
    return org


MIGRATION_ONLY_INDEXES = (
    "CREATE INDEX IF NOT EXISTS ix_form_submissions_form_date_id ON form_submissions (form_id, submitted_at, id)",
    "CREATE INDEX IF NOT EXISTS ix_bookings_org_date_id ON bookings (association_id, booking_date, id)",
    "CREATE INDEX IF NOT EXISTS ix_membership_payments_term_created_id ON membership_payments (annual_term_id, created_at, id)",
    "CREATE INDEX IF NOT EXISTS ix_members_org_status ON members (org_id, status)",
    "CREATE INDEX IF NOT EXISTS ix_members_org_deleted ON members (org_id, deleted_at)",
    "CREATE INDEX IF NOT EXISTS ix_member_documents_member_status ON member_documents (member_id, status)",
    "CREATE INDEX IF NOT EXISTS ix_card_batches_org ON card_batches (org_id)",
    "CREATE INDEX IF NOT EXISTS ix_accounting_receipt_org_date ON accounting_receipts (org_id, paid_on, id)",
    "CREATE INDEX IF NOT EXISTS ix_accounting_allocation_target_active ON accounting_allocations (org_id, target_key, reversed_at)",
)


def ensure_migration_indexes(session):
    """Metadata create_all omits several migration-only performance indexes."""
    for statement in MIGRATION_ONLY_INDEXES:
        session.execute(text(statement))
    session.commit()
    session.execute(text("ANALYZE"))
    session.commit()


class QueryCapture:
    def __init__(self):
        self.statements = []

    def __enter__(self):
        def after(_conn, cursor, statement, _parameters, _context, _executemany):
            if statement.lstrip().upper().startswith(("SELECT", "WITH")):
                query = getattr(cursor, "query", None)
                if isinstance(query, bytes):
                    query = query.decode("utf-8", "replace")
                self.statements.append(query or statement)
        event.listen(engine, "after_cursor_execute", after)
        self._after = after
        return self

    def __exit__(self, *_exc):
        event.remove(engine, "after_cursor_execute", self._after)


def explain(session, sql, label):
    rows = session.execute(
        text("EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT) " + sql)
    ).all()
    lines = [row[0] for row in rows]
    execution = next((line for line in lines if line.startswith("Execution Time:")), "")
    return {
        "label": label,
        "execution": execution.strip(),
        "lines": len(lines),
        "plan": lines[:18],
        "sql_prefix": sql[:240].replace("\n", " "),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--members", type=int, default=50000)
    parser.add_argument("--documents", type=int, default=100000)
    parser.add_argument("--bookings", type=int, default=50000)
    parser.add_argument("--campaigns", type=int, default=100)
    parser.add_argument("--recipients", type=int, default=50000)
    parser.add_argument("--output", default="")
    args = parser.parse_args()
    url = _guard_database()
    session = SessionLocal()
    try:
        org = seed_database(
            session, members=args.members, documents=args.documents,
            bookings=args.bookings, campaigns=args.campaigns, recipients=args.recipients,
        )
        ensure_migration_indexes(session)
        org_id = org.id
        fake_admin = SimpleNamespace(org_id=org_id, organization=org, id=1)
        # Phase 5 moved the handlers into separate modules. Patch their local
        # bindings only in this isolated benchmark, restoring each on exit.
        with ExitStack() as overrides:
            for handler in (org_admin.list_communications_campaigns,
                            org_admin.list_org_members, org_admin.org_metrics):
                overrides.enter_context(patch(
                    f"{handler.__module__}._get_current_org_admin",
                    new=lambda _request, _db: fake_admin,
                ))
            reports = []
            queries = []
            with QueryCapture() as capture:
                org_admin.list_communications_campaigns(
                    request=None, limit=10, offset=0, db=session
                )
            for index, sql in enumerate(capture.statements):
                queries.append(("D03_list", sql))
                reports.append(explain(session, sql, f"D03_list_{index}"))
            capture.statements.clear()
            with QueryCapture() as capture:
                org_admin.list_org_members(
                    request=None, limit=25, offset=0, include_summary=False, db=session
                )
            for index, sql in enumerate(capture.statements):
                reports.append(explain(session, sql, f"D05_list_{index}"))
            capture.statements.clear()
            with QueryCapture() as capture:
                org_admin.org_metrics(request=None, db=session)
            for index, sql in enumerate(capture.statements):
                reports.append(explain(session, sql, f"D06_metrics_{index}"))
            capture.statements.clear()
            with QueryCapture() as capture:
                query = build_org_member_query(session, org_id=org_id, order="last_name_asc", now=utcnow_naive())
                member_search.search_member_page(query, "rossa", limit=25, offset=0)
            for index, sql in enumerate(capture.statements):
                reports.append(explain(session, sql, f"D07_search_{index}"))
            capture.statements.clear()
            from app.services.annual_memberships import as_rome_datetime
            session.commit()
            year = as_rome_datetime().date().year
            receipt = AccountingReceipt(
                org_id=org_id,
                amount_cents=100000,
                method="cash",
                paid_on=date.today(),
                source="manual",
            )
            session.add(receipt)
            session.commit()
            session.refresh(receipt)
            with QueryCapture() as capture:
                member_accounting.suggestions(
                    session, receipt=receipt, year=year, limit=25, offset=0
                )
            for index, sql in enumerate(capture.statements):
                reports.append(explain(session, sql, f"D04_suggestions_{index}"))
            # Existing index catalogue for the tables touched by D03-D07.
            tables = [
                "members", "member_documents", "booking_events", "bookings",
                "email_campaigns", "email_campaign_recipients",
                "temporary_membership_purchases", "membership_payments",
                "accounting_receipts", "accounting_allocations",
            ]
            index_rows = session.execute(
                text(
                    "SELECT tablename, indexname, indexdef FROM pg_indexes "
                    "WHERE schemaname='public' AND tablename = ANY(:tables) "
                    "ORDER BY tablename, indexname"
                ),
                {"tables": tables},
            ).all()
            duplicate_rows = session.execute(
                text(
                    "SELECT indrelid::regclass AS table_name, indkey::text AS columns, "
                    "count(*) AS copies, array_agg(c.relname ORDER BY c.relname) AS names "
                    "FROM pg_index i JOIN pg_class c ON c.oid = i.indexrelid "
                    "WHERE i.indrelid::regclass::text = ANY(:tables) "
                    "GROUP BY indrelid, indkey HAVING count(*) > 1"
                ),
                {"tables": tables},
            ).all()
            summary = {
                "database": url.database,
                "counts": {
                    "organizations": session.query(Organization).count(),
                    "members": session.query(Member).count(),
                    "member_documents": session.query(MemberDocument).count(),
                    "bookings": session.query(Booking).count(),
                    "booking_events": session.query(BookingEvent).count(),
                    "email_campaigns": session.query(EmailCampaign).count(),
                    "email_campaign_recipients": session.query(EmailCampaignRecipient).count(),
                    "temporary_membership_purchases": session.query(TemporaryMembershipPurchase).count(),
                    "membership_payments": session.query(MembershipPayment).count(),
                    "accounting_receipts": session.query(AccountingReceipt).count(),
                    "accounting_allocations": session.query(AccountingAllocation).count(),
                },
                "index_count": len(index_rows),
                "duplicate_index_groups": [
                    {"table": row[0], "columns": row[1], "copies": row[2], "names": list(row[3])}
                    for row in duplicate_rows
                ],
                "indexes": [
                    {"table": row[0], "name": row[1], "definition": row[2]}
                    for row in index_rows
                ],
                "plans": reports,
            }
            payload = json.dumps(summary, ensure_ascii=False, indent=2)
            if args.output:
                Path(args.output).write_text(payload, encoding="utf-8")
            print(payload)
    finally:
        session.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
