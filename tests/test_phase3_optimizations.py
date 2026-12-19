from __future__ import annotations

from app.time_utils import utcnow_naive
import gc
import tracemalloc
import uuid
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace

import pytest
from sqlalchemy import event

from app.db import SessionLocal, engine
from app.models import (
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
from app.models_accounting import AccountingAllocation, AccountingReceipt
from app.routes import org_admin_members as org_admin_routes
from app.services import member_accounting, member_search
from app.services.member_filters import build_org_member_query
from app.utils import hash_token


@contextmanager
def capture_selects():
    statements: list[str] = []

    def before(_conn, _cursor, statement, _parameters, _context, _executemany):
        if statement.lstrip().upper().startswith(("SELECT", "WITH")):
            statements.append(statement)

    event.listen(engine, "before_cursor_execute", before)
    try:
        yield statements
    finally:
        event.remove(engine, "before_cursor_execute", before)


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def phase3_tenant(client):
    client.cookies.clear()
    db = SessionLocal()
    suffix = uuid.uuid4().hex[:10]
    org = Organization(
        name=f"Fase 3 {suffix}",
        slug=f"phase3-{suffix}",
        is_active=True,
        communications_enabled=True,
        membership_fee_amount=Decimal("25.00"),
    )
    db.add(org)
    db.flush()
    admin = AdminUser(
        email=f"phase3-{suffix}@example.com",
        org_id=org.id,
        role=AdminRole.ORG_ADMIN,
        is_active=True,
    )
    db.add(admin)
    db.flush()
    raw = uuid.uuid4().hex
    db.add(
        OrgAdminToken(
            admin_id=admin.id,
            token_hash=hash_token(raw),
            expires_at=utcnow_naive() + timedelta(minutes=15),
        )
    )
    db.commit()
    assert client.get(
        f"/api/org-admin/auth/verify?token={raw}", follow_redirects=False
    ).status_code in (302, 303)
    yield db, org, admin
    client.cookies.clear()
    db.close()


def _member(org: Organization, index: int, **changes):
    data = dict(
        org_id=org.id,
        first_name="Socio",
        last_name=f"Fase3 {index:05}",
        email=f"phase3-{org.id}-{index}@example.com",
        status=MemberStatus.ACTIVE,
        membership_type="annual",
        card_no=500000 + org.id * 1000 + index,
        card_year=date.today().year,
        password_hash="hash",
        joined_at=utcnow_naive() - timedelta(days=index),
    )
    data.update(changes)
    return Member(**data)


def test_d03_campaign_list_projects_lightweight_rows_and_aggregates_recipients(
    client, phase3_tenant
):
    db, org, _ = phase3_tenant
    other = Organization(name="Altra fase3", slug=f"other-{uuid.uuid4().hex[:8]}", is_active=True)
    db.add(other)
    db.flush()
    body = "<p>" + ("x" * 16384) + "</p>"
    campaign = EmailCampaign(
        association_id=org.id,
        name="Campagna grande",
        subject="Oggetto",
        body_html=body,
        body_text=body,
        compiled_html=body,
        template_type="generic_notice",
        audience_type="active_members",
        status="sent",
    )
    other_campaign = EmailCampaign(
        association_id=other.id,
        name="Estranea",
        subject="Estranea",
        body_html=body,
        template_type="generic_notice",
        audience_type="active_members",
        status="sent",
    )
    db.add_all([campaign, other_campaign])
    db.flush()
    db.add_all(
        [
            EmailCampaignRecipient(
                campaign_id=campaign.id,
                association_id=org.id,
                recipient_email=f"r-{index}@example.com",
                delivery_status=("sent" if index % 2 else "queued") if index != 0 else "unknown",
            )
            for index in range(100)
        ]
        + [
            EmailCampaignRecipient(
                campaign_id=other_campaign.id,
                association_id=other.id,
                recipient_email="other@example.com",
                delivery_status="failed",
            )
        ]
    )
    db.commit()

    with capture_selects() as statements:
        response = client.get("/api/org-admin/communications/campaigns")
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["total"] == 1
    assert len(payload["items"]) == 1
    item = payload["items"][0]
    assert item["id"] == campaign.id
    assert item["recipient_count"] == 100
    assert item["recipient_status_counts"] == {
        "queued": 49,
        "processing": 0,
        "sent": 50,
        "failed": 0,
    }
    assert "body_html" not in item and "body_text" not in item
    assert len(statements) <= 5
    campaign_sql = next(
        statement for statement in statements if "FROM email_campaigns" in statement
    )
    assert "body_html" not in campaign_sql
    assert "compiled_html" not in campaign_sql
    assert "mjml_source" not in campaign_sql
    assert "JOIN email_campaign_recipients" not in campaign_sql

    with capture_selects() as paged_statements:
        paged = client.get(
            "/api/org-admin/communications/campaigns?limit=1&offset=0"
        ).json()
    assert paged["total"] == 1 and len(paged["items"]) == 1
    assert len(paged_statements) <= 5

    detail = client.get(f"/api/org-admin/communications/campaigns/{campaign.id}")
    assert detail.status_code == 200
    assert detail.json()["campaign"]["body_html"] == body
    assert detail.json()["campaign"]["body_text"] == body
    assert detail.json()["campaign"]["recipient_count"] == 100
    recipients = client.get(
        f"/api/org-admin/communications/campaigns/{campaign.id}/recipients"
    ).json()
    assert recipients["total"] == 100


def test_d04_accounting_suggestions_batch_queries_and_preserve_cents(db):
    suffix = uuid.uuid4().hex[:10]
    org = Organization(name="Incassi fase3", slug=f"acct-{suffix}", is_active=True)
    db.add(org)
    db.flush()
    receipt = AccountingReceipt(
        org_id=org.id,
        amount_cents=1000,
        method="cash",
        paid_on=date.today(),
        source="manual",
    )
    db.add(receipt)
    db.flush()
    year = date.today().year
    purchases: list[TemporaryMembershipPurchase] = []
    for index in range(25):
        member = Member(
            org_id=org.id,
            first_name="Temp",
            last_name=f"Socio {index:02}",
            email=f"temp-phase3-{suffix}-{index}@example.com",
            status=MemberStatus.ACTIVE,
            membership_type="temporary",
            card_no=800000 + index,
            card_year=year,
        )
        db.add(member)
        db.flush()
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

    # A: no allocation/payment. B: partial allocation + covered payment.
    # C: voided allocation + uncovered payment. D: reversed + active allocation.
    payment_b = MembershipPayment(
        org_id=org.id,
        socio_id=purchases[1].member_id,
        temporary_purchase_id=purchases[1].id,
        payment_kind="temporary",
        source="sumup",
        provider="sumup",
        amount=Decimal("10.00"),
        currency="EUR",
        status="completed",
    )
    payment_c = MembershipPayment(
        org_id=org.id,
        socio_id=purchases[2].member_id,
        temporary_purchase_id=purchases[2].id,
        payment_kind="temporary",
        source="sumup",
        provider="sumup",
        amount=Decimal("6.00"),
        currency="EUR",
        status="completed",
    )
    payment_d = MembershipPayment(
        org_id=org.id,
        socio_id=purchases[3].member_id,
        temporary_purchase_id=purchases[3].id,
        payment_kind="temporary",
        source="sumup",
        provider="sumup",
        amount=Decimal("3.00"),
        currency="EUR",
        status="completed",
    )
    db.add_all([payment_b, payment_c, payment_d])
    db.flush()

    void_receipt = AccountingReceipt(
        org_id=org.id,
        amount_cents=500,
        method="cash",
        paid_on=date.today(),
        source="manual",
        voided=True,
    )
    db.add(void_receipt)
    db.flush()
    db.add_all(
        [
            AccountingAllocation(
                org_id=org.id,
                receipt_id=receipt.id,
                target_key=f"temporary:{purchases[1].id}",
                kind="temporary",
                target_id=purchases[1].id,
                member_id=purchases[1].member_id,
                member_name="Temp Socio 01",
                expected_cents=1000,
                amount_cents=400,
                payment_id=payment_b.id,
            ),
            AccountingAllocation(
                org_id=org.id,
                receipt_id=void_receipt.id,
                target_key=f"temporary:{purchases[2].id}",
                kind="temporary",
                target_id=purchases[2].id,
                member_id=purchases[2].member_id,
                member_name="Temp Socio 02",
                expected_cents=1000,
                amount_cents=500,
            ),
            AccountingAllocation(
                org_id=org.id,
                receipt_id=receipt.id,
                target_key=f"temporary:{purchases[3].id}",
                kind="temporary",
                target_id=purchases[3].id,
                member_id=purchases[3].member_id,
                member_name="Temp Socio 03",
                expected_cents=1000,
                amount_cents=300,
                reversed_at=utcnow_naive(),
            ),
            AccountingAllocation(
                org_id=org.id,
                receipt_id=receipt.id,
                target_key=f"temporary:{purchases[3].id}",
                kind="temporary",
                target_id=purchases[3].id,
                member_id=purchases[3].member_id,
                member_name="Temp Socio 03",
                expected_cents=1000,
                amount_cents=200,
            ),
        ]
    )
    db.commit()
    receipt_id = receipt.id
    db.expire_all()

    with capture_selects() as statements:
        session = SessionLocal()
        try:
            local_receipt = session.get(AccountingReceipt, receipt_id)
            result = member_accounting.suggestions(
                session, receipt=local_receipt, limit=25, offset=0
            )
        finally:
            session.close()
    assert len(statements) <= 10, len(statements)
    assert result["total"] == 25 and len(result["items"]) == 25
    by_key = {item["target_key"]: item for item in result["items"]}
    a = by_key[f"temporary:{purchases[0].id}"]
    b = by_key[f"temporary:{purchases[1].id}"]
    c = by_key[f"temporary:{purchases[2].id}"]
    d = by_key[f"temporary:{purchases[3].id}"]
    assert (a["expected_cents"], a["paid_cents"], a["outstanding_cents"]) == (1000, 0, 1000)
    assert (b["expected_cents"], b["paid_cents"], b["outstanding_cents"]) == (1000, 400, 600)
    assert (c["expected_cents"], c["paid_cents"], c["outstanding_cents"]) == (1000, 600, 400)
    assert (d["expected_cents"], d["paid_cents"], d["outstanding_cents"]) == (1000, 500, 500)


def test_d05_member_list_single_document_aggregate_and_optional_summary(
    client, phase3_tenant, monkeypatch
):
    db, org, _ = phase3_tenant
    members = [_member(org, index) for index in range(25)]
    db.add_all(members)
    db.flush()
    statuses = [
        DocStatus.APPROVED.value,
        DocStatus.PENDING.value,
        DocStatus.UPLOADED.value,
        DocStatus.REJECTED.value,
        None,
    ]
    docs = []
    for index, member in enumerate(members):
        for doc_index in range(5):
            docs.append(
                MemberDocument(
                    member_id=member.id,
                    doc_type=f"doc-{doc_index}",
                    status=statuses[(index + doc_index) % len(statuses)],
                )
            )
    db.add_all(docs)
    db.commit()

    fake_admin = SimpleNamespace(org_id=org.id, organization=org)
    monkeypatch.setattr(
        org_admin_routes, "_get_current_org_admin", lambda _request, _db: fake_admin
    )
    with capture_selects() as default_statements:
        default_payload = org_admin_routes.list_org_members(
            request=None, limit=25, offset=0, include_summary=True, db=db
        )
    assert len(default_statements) <= 6, len(default_statements)
    assert "summary" in default_payload
    assert default_payload["summary"]["issued_members_count"] == 25
    assert default_payload["summary"]["total_theoretical_membership_fees"] == 625.0

    with capture_selects() as lean_statements:
        lean_payload = org_admin_routes.list_org_members(
            request=None, limit=25, offset=0, include_summary=False, db=db
        )
    assert len(lean_statements) <= 5, len(lean_statements)
    assert "summary" not in lean_payload
    assert lean_payload["items"] == default_payload["items"]
    assert all(item["docs_count"] == 5 for item in lean_payload["items"])
    expected_status = {
        0: "rejected",
        1: "rejected",
        2: "rejected",
        3: "rejected",
        4: "rejected",
    }
    assert {
        index: item["document_status"]
        for index, item in enumerate(lean_payload["items"])
        if index in expected_status
    } == expected_status
    assert lean_payload["total"] == 25


def test_d06_metrics_kpi_counts_are_aggregated(client, phase3_tenant):
    db, org, _ = phase3_tenant
    now = utcnow_naive()
    members = []
    for index in range(40):
        if index % 10 == 0:
            members.append(
                _member(
                    org,
                    index,
                    status=MemberStatus.PENDING_DOCS,
                    card_no=None,
                    card_year=None,
                    valid_until=None,
                )
            )
        else:
            members.append(
                _member(
                    org,
                    index,
                    status=MemberStatus.ACTIVE,
                    card_year=now.year + 1,
                    valid_until=now + timedelta(days=10 if index % 2 else 100),
                )
            )
    db.add_all(members)
    db.add(
        _member(
            org,
            99,
            status=MemberStatus.EXPIRED,
            card_year=now.year,
            valid_until=now - timedelta(days=2),
        )
    )
    db.flush()
    db.add_all(
        [
            MemberDocument(
                member_id=members[0].id,
                doc_type="identity",
                status=DocStatus.PENDING.value,
            ),
            MemberDocument(
                member_id=members[1].id,
                doc_type="identity",
                status=DocStatus.REJECTED.value,
            ),
        ]
    )
    db.commit()

    with capture_selects() as statements:
        response = client.get("/api/org-admin/metrics")
    assert response.status_code == 200, response.text
    payload = response.json()
    assert len(statements) <= 5, len(statements)
    assert payload["active_members_count"] == 36
    assert payload["pending_requests_count"] == 4
    assert payload["expiring_members_count"] == 20
    assert payload["expired_members_count"] == 1
    assert payload["members_to_review_count"] == 4
    assert payload["members_pending_documents_review_count"] == 1
    assert payload["documents_pending_review"] == 1
    assert payload["documents_rejected"] == 1
    assert payload["cards_used"] == 0


def test_d07_search_page_streams_suggestions_without_materializing_all_ids(
    db, monkeypatch
):
    suffix = uuid.uuid4().hex[:10]
    org = Organization(name="Ricerca fase3", slug=f"search-{suffix}", is_active=True)
    db.add(org)
    db.flush()
    db.add_all([_member(org, index, last_name="Rossi") for index in range(30)])
    db.commit()

    query = build_org_member_query(db, org_id=org.id, order="last_name_asc")
    members, total, similar = member_search.search_member_page(
        query, "rossa", limit=25, offset=0
    )
    assert len(members) == 25 and total == 30 and len(similar) == 25
    assert all(member.last_name == "Rossi" for member in members)

    original = member_search._iter_similar_member_ids

    def huge_stream(_query, _search):
        for value in range(100_000):
            yield value + 1

    monkeypatch.setattr(member_search, "_iter_similar_member_ids", huge_stream)
    # Directly exercise the bounded-page streaming logic with a controlled page.
    monkeypatch.setattr(member_search, "_exact_match", lambda _search: Member.id == -1)
    gc.collect()
    tracemalloc.start()
    _, total, page_ids = member_search.search_member_page(
        query, "rossa", limit=25, offset=0
    )
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    monkeypatch.setattr(member_search, "_iter_similar_member_ids", original)
    assert total == 100_000 and len(page_ids) == 25
    assert peak < 2_000_000, peak
