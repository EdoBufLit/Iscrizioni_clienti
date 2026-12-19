from app.time_utils import utcnow_naive
import csv
import io
import uuid
from datetime import datetime

from fastapi import Request

from app import audit
from app.db import SessionLocal
from app.models import AdminRole, AdminUser, AttendanceStation, Member, MemberDocument, OperationLog, Organization
from app.routes.ingest_pienissimo import _log_ingest_operation
from app.services.audit_registry import audit_events_csv, list_audit_events
from app.services.org_admin_sessions import ORG_ADMIN_SESSION_COOKIE, create_org_admin_persistent_session
from app.services.super_admin_auth import SUPER_ADMIN_SESSION_COOKIE, create_super_admin_session


def _organization(db, prefix: str) -> Organization:
    # An all-digit UUID fragment would look like a phone number to the audit redactor.
    suffix = f"t{uuid.uuid4().hex[:10]}"
    organization = Organization(
        name=f"{prefix} {suffix}",
        slug=f"{prefix.lower()}-{suffix}",
        is_active=True,
    )
    db.add(organization)
    db.flush()
    return organization


def test_audit_registry_is_tenant_scoped_and_redacted():
    db = SessionLocal()
    try:
        first = _organization(db, "AuditFirst")
        second = _organization(db, "AuditSecond")
        audit.log_operation(
            db,
            action="member.profile_updated",
            category="member",
            entity_type="member",
            entity_id=101,
            org_id=first.id,
            actor_role="org_admin",
            metadata={
                "email": "mario.rossi@example.com",
                "phone": "+39 333 1234567",
                "changed_fields": ["email", "phone"],
            },
        )
        audit.log_operation(
            db,
            action="card.batch_added",
            entity_type="card_batch",
            entity_id=202,
            org_id=second.id,
            actor_role="org_admin",
        )
        db.commit()

        page = list_audit_events(db, org_id=first.id, limit=20)
        assert len(page["items"]) == 1
        item = page["items"][0]
        assert item["organization"]["id"] == first.id
        assert item["category"] == "member"
        assert item["metadata"]["email"] != "mario.rossi@example.com"
        assert item["metadata"]["phone"] != "+39 333 1234567"
        assert "example.com" not in str(item["metadata"])
    finally:
        db.rollback()
        db.close()


def test_audit_endpoints_identify_the_viewer_and_resolve_allowed_names(client):
    with SessionLocal() as db:
        own = _organization(db, "AuditOwn")
        other = _organization(db, "AuditOther")
        org_admin = AdminUser(email=f"{uuid.uuid4().hex}@example.test", role=AdminRole.ORG_ADMIN, org_id=own.id)
        super_admin = AdminUser(email=f"{uuid.uuid4().hex}@example.test", role=AdminRole.SUPER_ADMIN)
        member = Member(org_id=own.id, first_name="Ada", last_name="Rossi", email="private@example.test")
        foreign_member = Member(org_id=other.id, first_name="Carlo", last_name="Riservato")
        db.add_all([org_admin, super_admin, member, foreign_member])
        db.flush()
        document = MemberDocument(member_id=member.id, original_filename="documento-privato.pdf")
        station = AttendanceStation(org_id=own.id, name="Ingresso principale")
        invalid_label = AttendanceStation(org_id=own.id, name="https://[invalido]")
        db.add_all([document, station, invalid_label])
        db.flush()
        db.add_all([
            OperationLog(
                action="test.card.sent", org_id=own.id, entity_type="member", entity_id=member.id,
                actor_role="org_admin", actor_admin_id=org_admin.id,
            ),
            OperationLog(
                action="test.member.document", org_id=own.id, entity_type="member_document", entity_id=document.id,
                actor_role="super_admin", actor_admin_id=super_admin.id,
            ),
            OperationLog(
                action="test.station", org_id=own.id, entity_type="attendance_station", entity_id=station.id,
                actor_role="attendance_station",
            ),
            OperationLog(
                action="test.bad_label", org_id=own.id, entity_type="attendance_station", entity_id=invalid_label.id,
            ),
            OperationLog(
                action="test.foreign_reference", org_id=own.id, entity_type="member", entity_id=foreign_member.id,
                actor_role="member", actor_member_id=foreign_member.id,
            ),
            OperationLog(
                action="test.foreign_row", org_id=other.id, entity_type="member", entity_id=foreign_member.id,
            ),
        ])
        _, org_token = create_org_admin_persistent_session(db, org_admin, mfa_verified=True)
        _, super_token = create_super_admin_session(
            db, super_admin, Request({"type": "http", "headers": []}), mfa_verified=True,
        )
        db.commit()
        org_id, org_name, member_id = own.id, own.name, member.id

    client.cookies.clear()
    try:
        client.cookies.set(ORG_ADMIN_SESSION_COOKIE, org_token)
        response = client.get("/api/org-admin/audit-events")
        assert response.status_code == 200
        rows = {item["action"]: item for item in response.json()["items"]}
        assert "test.foreign_row" not in rows
        assert rows["test.card.sent"]["actor"]["is_self"] is True
        assert rows["test.card.sent"]["entity"]["name"] == "Ada Rossi"
        assert rows["test.member.document"]["actor"]["is_self"] is False
        assert rows["test.member.document"]["member"] == {"id": member_id, "name": "Ada Rossi"}
        assert rows["test.station"]["entity"]["name"] == "Ingresso principale"
        assert rows["test.bad_label"]["entity"]["name"] is None
        assert rows["test.foreign_reference"]["member"] is None
        assert rows["test.foreign_reference"]["actor"]["member_name"] is None
        assert "private@example.test" not in response.text
        assert "documento-privato.pdf" not in response.text
        assert "Carlo Riservato" not in response.text

        client.cookies.clear()
        client.cookies.set(SUPER_ADMIN_SESSION_COOKIE, super_token)
        response = client.get("/api/super-admin/audit-events", params={"org_id": org_id})
        assert response.status_code == 200
        rows = {item["action"]: item for item in response.json()["items"]}
        assert rows["test.member.document"]["actor"]["is_self"] is True
        assert rows["test.card.sent"]["actor"]["is_self"] is False
        assert rows["test.card.sent"]["organization"] == {"id": org_id, "name": org_name}
    finally:
        client.cookies.clear()


def test_legacy_integration_context_is_resolved_without_changing_the_tenant_boundary():
    with SessionLocal() as db:
        organization = _organization(db, "AuditLegacy")
        archived_member = Member(
            first_name="Da non mostrare", org_id=organization.id, deleted_at=utcnow_naive()
        )
        db.add(archived_member)
        db.flush()
        log = OperationLog(
            action="integration_ingest_member", entity_type="member", entity_id=archived_member.id,
            metadata_json={"org_slug": organization.slug, "outcome": "already_issued"},
        )
        blocked = OperationLog(
            action="integration_ingest_member", entity_type="member",
            metadata_json={"org_slug": organization.slug, "outcome": "rate_limited"},
        )
        db.add_all([log, blocked])
        db.flush()
        items = {event["id"]: event for event in list_audit_events(db, limit=2)["items"]}
        for row in (log, blocked):
            assert items[row.id]["organization"] == {"id": organization.id, "name": organization.name}
            assert items[row.id]["actor"]["role"] == "integration"
        assert items[log.id]["member"] == {"id": archived_member.id, "name": None}
        assert items[blocked.id]["member"] is None
        assert list_audit_events(db, org_id=organization.id)["items"] == []


def test_new_ingest_audit_records_the_association_and_actual_outcome():
    with SessionLocal() as db:
        organization = _organization(db, "AuditNewIngest")
        _log_ingest_operation(
            db, request=Request({"type": "http", "headers": []}), org=organization,
            external_customer_id=None, member_id=None, outcome="rate_limited",
        )
        [event] = list_audit_events(db, org_id=organization.id)["items"]
        assert event["actor"]["role"] == "integration"
        assert event["outcome"] == "blocked"
        assert event["organization"]["name"] == organization.name
        assert event["request_id"]


def test_ingest_audit_hides_phone_like_organization_names_without_losing_the_id():
    with SessionLocal() as db:
        organization = _organization(db, "AuditRedaction")
        organization.name = "AuditRedaction 0123456789"
        db.flush()
        _log_ingest_operation(
            db, request=Request({"type": "http", "headers": []}), org=organization,
            external_customer_id=None, member_id=None, outcome="rate_limited",
        )
        [event] = list_audit_events(db, org_id=organization.id)["items"]
        assert event["organization"] == {"id": organization.id, "name": None}


def test_audit_registry_uses_cursor_and_safe_csv():
    db = SessionLocal()
    try:
        organization = _organization(db, "AuditCursor")
        for index in range(3):
            db.add(
                OperationLog(
                    org_id=organization.id,
                    category="document",
                    outcome="success",
                    action=f"document.action_{index}",
                    entity_type="member_document",
                    entity_id=index + 1,
                    actor_role="org_admin",
                )
            )
        db.commit()

        first_page = list_audit_events(db, org_id=organization.id, limit=2)
        assert len(first_page["items"]) == 2
        assert first_page["has_more"] is True
        second_page = list_audit_events(
            db,
            org_id=organization.id,
            cursor=first_page["next_cursor"],
            limit=2,
        )
        assert len(second_page["items"]) == 1
        assert second_page["items"][0]["id"] < first_page["items"][-1]["id"]

        exported = audit_events_csv(db, org_id=organization.id).getvalue()
        assert exported.startswith("\ufeff")
        assert "document.action_" in exported
        assert "AuditSecond" not in exported
    finally:
        db.rollback()
        db.close()


def test_audit_registry_csv_neutralizes_all_formula_prefixes():
    db = SessionLocal()
    try:
        organization = Organization(
            name="=HYPERLINK(\"https://example.invalid\")",
            slug=f"audit-formula-{uuid.uuid4().hex[:10]}",
            is_active=True,
        )
        db.add(organization)
        db.flush()
        db.add(
            OperationLog(
                org_id=organization.id,
                category="+categoria",
                outcome="-esito",
                action="@azione",
                entity_type="\t=entita",
                entity_id=1,
                actor_role="  +attore",
                request_id="@request",
            )
        )
        db.commit()

        exported = audit_events_csv(db, org_id=organization.id).getvalue()
        rows = list(csv.reader(io.StringIO(exported.lstrip("\ufeff"))))
        values = rows[1]

        assert values[1] == "'+categoria"
        assert values[2] == "'@azione"
        assert values[3] == "'-esito"
        assert values[4] == "'  +attore"
        assert values[5].startswith("'=HYPERLINK")
        assert values[6] == "'\t=entita"
        assert values[8] == "'@request"
    finally:
        db.rollback()
        db.close()
