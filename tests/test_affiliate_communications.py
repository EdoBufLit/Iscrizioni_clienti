from app.time_utils import utcnow_naive
import uuid
from datetime import datetime, timedelta

import pytest
from fastapi import Request

from app.config import settings
from app.db import SessionLocal
from app.models import (
    AdminRole, AdminUser, AffiliateCommunication, AffiliateCommunicationDraft,
    AffiliateCommunicationRead, AffiliateCommunicationRecipient, AffiliateCommunicationWhatsApp,
    EmailOutbox, OrgAdminNotification, OrgAdminToken, Organization,
)
from app.services import affiliate_communications as service
from app.services.communication_content import CommunicationDocument, STORAGE_PREFIX, document_text
from app.services.super_admin_auth import SUPER_ADMIN_SESSION_COOKIE, create_super_admin_session
from app.utils import get_captured_emails, hash_token


@pytest.fixture
def db():
    session = SessionLocal()
    yield session
    session.close()


@pytest.fixture(autouse=True)
def email_test_mode(client):
    previous = settings.EMAIL_MODE
    settings.EMAIL_MODE = "test"
    client.cookies.clear()
    yield
    client.cookies.clear()
    settings.EMAIL_MODE = previous


def super_login(client):
    client.cookies.clear()
    response = client.post("/api/super-admin/auth/login", json={"email": "admin@assonam.it", "password": "admin"})
    assert response.status_code == 200, response.text


def org_login(client, db, admin):
    client.cookies.clear()
    token = uuid.uuid4().hex
    db.add(OrgAdminToken(admin_id=admin.id, token_hash=hash_token(token), expires_at=utcnow_naive() + timedelta(minutes=15)))
    db.commit()
    response = client.get(f"/api/org-admin/auth/verify?token={token}", follow_redirects=False)
    assert response.status_code == 302, response.text


def make_org(db, *, active=True, deleted=False, admins=1):
    suffix = uuid.uuid4().hex[:10]
    org = Organization(name=f"Circolari {suffix}", slug=f"circolari-{suffix}",
                       is_active=active, deleted_at=utcnow_naive() if deleted else None,
                       communications_enabled=False)
    db.add(org)
    db.flush()
    accounts = [AdminUser(email=f"circolari-{suffix}-{index}@example.com", role=AdminRole.ORG_ADMIN,
                          org_id=org.id, is_active=True) for index in range(admins)]
    db.add_all(accounts)
    db.commit()
    return org, accounts


def draft(*orgs, **overrides):
    return {"subject": "Aggiornamento affiliazioni", "body": "Gentile associazione,\n\nLa comunicazione completa è qui.",
            "audience": "selected", "organization_ids": [org.id for org in orgs],
            "idempotency_key": uuid.uuid4().hex, **overrides}


def post_message(client, *orgs, **overrides):
    response = client.post("/api/super-admin/communications", json=draft(*orgs, **overrides))
    assert response.status_code == 200, response.text
    return response.json()["item"]


def test_draft_roundtrip_revisions_and_deletion_do_not_deliver(client, db):
    org, _ = make_org(db, active=False)
    super_login(client)
    url = f"/api/super-admin/communications/drafts/{uuid.uuid4()}"
    document = {"version": 1, "style": "news", "blocks": [
        {"type": "bullet", "spans": [{"text": "Prima novità", "bold": True}]},
        {"type": "bullet", "spans": [{"text": "Seconda novità"}]},
    ]}
    payload = {
        "subject": "", "body": document_text(CommunicationDocument.model_validate(document)), "document": document,
        "audience": "selected", "organization_ids": [org.id, org.id],
    }
    delivery_tables = (
        AffiliateCommunication, AffiliateCommunicationRecipient, AffiliateCommunicationWhatsApp, OrgAdminNotification, EmailOutbox,
    )
    before_delivery = [db.query(model).count() for model in delivery_tables]
    response = client.put(url, json=payload)
    assert response.status_code == 200, response.text
    original = response.json()["item"]
    assert original["revision"] == 1 and original["organization_ids"] == [org.id]
    assert original["document"] == document
    assert client.put(url, json=payload).json()["item"] == original

    update = {**payload, "subject": "Novità per le affiliate", "audience": "all", "revision": 1}
    response = client.put(url, json=update)
    assert response.status_code == 200, response.text
    changed = response.json()["item"]
    assert changed["revision"] == 2 and changed["organization_ids"] == [org.id]
    assert client.put(url, json=update).json()["item"] == changed
    assert client.put(url, json={**update, "subject": "Modifiche superate"}).status_code == 409
    assert client.delete(url, params={"revision": 1}).status_code == 409

    page = client.get("/api/super-admin/communications/drafts", params={"page_size": 1}).json()
    assert page["items"][0] == {
        "id": changed["id"], "subject": changed["subject"], "excerpt": "Prima novità Seconda novità",
        "updated_at": changed["updated_at"], "revision": 2,
    }
    assert client.get(url).json()["item"] == changed
    assert client.delete(url, params={"revision": 2}).json() == {"ok": True}
    assert client.get(url).status_code == 404
    assert client.put(url, json={**update, "revision": 2}).status_code == 404
    assert [db.query(model).count() for model in delivery_tables] == before_delivery


def test_saved_draft_is_private_to_the_author(client, db):
    org, org_admins = make_org(db)
    super_login(client)
    url = f"/api/super-admin/communications/drafts/{uuid.uuid4()}"
    payload = {"subject": "Aggiornamento riservato", "body": "", "audience": "selected"}
    initial = client.put(url, json=payload)
    assert initial.status_code == 200, initial.text

    org_login(client, db, org_admins[0])
    assert client.get(url).status_code == 401
    assert client.get("/api/org-admin/communications/inbox").json()["total"] == 0

    other_admin = AdminUser(email=f"draft-{uuid.uuid4().hex}@example.com", role=AdminRole.SUPER_ADMIN, is_active=True)
    db.add(other_admin)
    db.flush()
    _, token = create_super_admin_session(db, other_admin, Request({"type": "http", "headers": []}), mfa_verified=True)
    db.commit()
    client.cookies.clear()
    client.cookies.set(SUPER_ADMIN_SESSION_COOKIE, token)

    assert client.get("/api/super-admin/communications/drafts").json()["items"] == []
    assert client.get(url).status_code == 404
    assert client.put(url, json={**payload, "revision": 1}).status_code == 404
    assert client.put(url, json=payload).status_code == 404
    assert client.delete(url, params={"revision": 1}).status_code == 404
    assert client.post("/api/super-admin/communications", json=draft(
        org, draft_id=initial.json()["item"]["id"], draft_revision=1,
    )).status_code == 404

    super_login(client)
    assert client.get(url).json() == initial.json()
    assert client.delete(url, params={"revision": 1}).status_code == 200


def test_publishing_current_draft_consumes_it_and_replays_the_same_send(client, db):
    org, _ = make_org(db)
    super_login(client)
    draft_id = str(uuid.uuid4())
    url = f"/api/super-admin/communications/drafts/{draft_id}"
    document = {"version": 1, "style": "news", "blocks": [
        {"type": "bullet", "spans": [{"text": "Rinnovi online", "bold": True}]},
        {"type": "bullet", "spans": [{"text": "Nuovo Wallet"}]},
        {"type": "ordered", "spans": [{"text": "Accedi alla piattaforma"}]},
        {"type": "ordered", "spans": [{"text": "Controlla la tessera"}]},
    ]}
    original = draft(org, body=document_text(CommunicationDocument.model_validate(document)), document=document)
    assert client.put(url, json=original).status_code == 200
    payload = {**original, "subject": "Oggetto aggiornato"}
    assert client.put(url, json={**payload, "revision": 1}).json()["item"]["revision"] == 2
    assert client.post("/api/super-admin/communications", json={**payload, "draft_id": draft_id}).status_code == 422
    assert client.post("/api/super-admin/communications", json={**payload, "draft_id": draft_id, "draft_revision": 1}).status_code == 409
    assert client.get(url).json()["item"]["revision"] == 2
    assert db.query(EmailOutbox).count() == 0

    send_payload = {**payload, "draft_id": draft_id, "draft_revision": 2}
    sent = client.post("/api/super-admin/communications", json=send_payload)
    assert sent.status_code == 200, sent.text
    assert sent.json()["item"]["subject"] == payload["subject"] and sent.json()["replayed"] is False
    assert client.get(url).status_code == 404
    assert db.get(AffiliateCommunicationDraft, draft_id) is None
    replay = client.post("/api/super-admin/communications", json=send_payload)
    assert replay.status_code == 200 and replay.json()["replayed"] is True
    assert replay.json()["item"]["id"] == sent.json()["item"]["id"]
    queued = db.query(EmailOutbox).one().payload_json
    assert "• Rinnovi online\n• Nuovo Wallet" in queued["text_body"]
    assert "1. Accedi alla piattaforma\n2. Controlla la tessera" in queued["text_body"]
    assert "<ul " in queued["html_body"] and "<ol " in queued["html_body"]
    assert queued["html_body"].count("<li") == 4 and "<strong>Rinnovi online</strong>" in queued["html_body"]


def test_rich_publication_preserves_content_in_inbox_email_and_replay(client, db):
    org, admins = make_org(db)
    document = {"version": 1, "style": "news", "blocks": [
        {"type": "heading", "spans": [{"text": "Novità ✨", "bold": True}]},
        {"type": "paragraph", "spans": [{"text": "<script>solo testo</script>", "highlight": True},
            {"text": " Scopri i servizi", "href": "https://assonam.it/servizi"}]},
        {"type": "image", "src": "https://assonam.it/static/example.png", "alt": "Anteprima servizi"},
    ]}
    plain = document_text(CommunicationDocument.model_validate(document))
    super_login(client)
    payload = draft(org, body=plain, document=document)
    assert client.post("/api/super-admin/communications/preview", json=payload).status_code == 200
    assert db.query(EmailOutbox).count() == 0
    response = client.post("/api/super-admin/communications", json=payload)
    assert response.status_code == 200, response.text
    item = response.json()["item"]
    assert item["body"] == plain and item["document"]["style"] == "news"
    assert "spans" not in item["excerpt"] and "Novità" in item["excerpt"]
    assert db.get(AffiliateCommunication, item["id"]).body.startswith(STORAGE_PREFIX)
    queued = db.query(EmailOutbox).one()
    assert "<strong>Novità ✨</strong>" in queued.payload_json["html_body"]
    assert "&lt;script&gt;solo testo&lt;/script&gt;" in queued.payload_json["html_body"]
    assert "<script>" not in queued.payload_json["html_body"]
    assert '<img src="https://assonam.it/static/example.png"' in queued.payload_json["html_body"]
    assert ">Anteprima servizi</span>" in queued.payload_json["html_body"]
    assert plain.replace("Scopri i servizi", "Scopri i servizi (https://assonam.it/servizi)") in queued.payload_json["text_body"]
    assert STORAGE_PREFIX not in queued.payload_json["text_body"]
    assert client.post("/api/super-admin/communications", json=payload).json()["replayed"] is True
    assert db.query(EmailOutbox).count() == 1
    changed = {**document, "style": "notice"}
    assert client.post("/api/super-admin/communications", json={**payload, "document": changed}).status_code == 409
    org_login(client, db, admins[0])
    detail = client.get(f"/api/org-admin/communications/inbox/{item['id']}").json()["item"]
    assert detail["body"] == plain and detail["document"]["blocks"] == item["document"]["blocks"]
    assert "created_by_email" not in detail


@pytest.mark.parametrize("document", [
    {"version": 1, "style": "notice", "blocks": [{"type": "image", "src": "javascript:alert(1)", "alt": "Test"}]},
    {"version": 1, "style": "notice", "blocks": [{"type": "paragraph", "spans": [{"text": "Test", "onclick": "alert(1)"}]}]},
    {"version": 1, "style": "notice", "blocks": [{"type": "paragraph", "spans": [{"text": "Testo diverso"}]}]},
])
def test_invalid_rich_content_cannot_preview_or_publish(client, db, document):
    org, _ = make_org(db)
    super_login(client)
    payload = draft(org, body="Test", document=document)
    before = (db.query(EmailOutbox).count(), db.query(OrgAdminNotification).count())
    for endpoint in ("/api/super-admin/communications/preview", "/api/super-admin/communications"):
        assert client.post(endpoint, json=payload).status_code == 422
    assert db.query(AffiliateCommunication).filter_by(idempotency_key=payload["idempotency_key"]).count() == 0
    assert (db.query(EmailOutbox).count(), db.query(OrgAdminNotification).count()) == before


def test_preview_and_selected_send_deliver_only_to_active_admins(client, db, drain_email_outbox):
    org, admins = make_org(db, admins=2)
    other, _ = make_org(db)
    inactive = AdminUser(email=f"inactive-{uuid.uuid4().hex}@example.com", org_id=org.id,
                         role=AdminRole.ORG_ADMIN, is_active=False)
    deleted = AdminUser(email=f"deleted-{uuid.uuid4().hex}@example.com", org_id=org.id,
                        role=AdminRole.ORG_ADMIN, is_active=True, deleted_at=utcnow_naive())
    db.add_all([inactive, deleted])
    db.commit()
    super_login(client)
    payload = draft(org, subject="Circolare <script>alert(1)</script>", body="Prima riga <b>testo</b>\n\nSecondo paragrafo & dettagli")
    preview = client.post("/api/super-admin/communications/preview", json=payload)
    assert preview.status_code == 200, preview.text
    assert preview.json()["organization_count"] == 1
    assert preview.json()["admin_count"] == preview.json()["email_count"] == 2
    assert db.query(EmailOutbox).count() == 0
    response = client.post("/api/super-admin/communications", json=payload)
    assert response.status_code == 200, response.text
    item = response.json()["item"]
    assert item["recipient_count"] == 1 and item["email_count"] == item["notification_count"] == 2
    notifications = db.query(OrgAdminNotification).filter_by(communication_id=item["id"]).all()
    assert {row.admin_user_id for row in notifications} == {admin.id for admin in admins}
    assert all(row.href == f"/org-admin/comunicazioni-assonam?message={item['id']}" for row in notifications)
    outbox = db.query(EmailOutbox).all()
    assert {row.to_email for row in outbox} == {admin.email for admin in admins}
    for email in outbox:
        html = email.payload_json["html_body"]
        assert "<script>" not in html and "<b>testo</b>" not in html
        assert "&lt;script&gt;" in html and "&lt;b&gt;testo&lt;/b&gt;" in html
        assert "&lt;b&gt;testo&lt;/b&gt;</p><p " in html
        assert "Questa comunicazione è disponibile" not in html
        assert "Messaggio automatico di servizio" not in html
        assert payload["body"] in email.payload_json["text_body"]
        assert email.status == "queued"
    detail = client.get(f"/api/super-admin/communications/{item['id']}").json()["item"]
    assert [row["organization_id"] for row in detail["recipients"]] == [org.id]
    assert other.id != detail["recipients"][0]["organization_id"]
    drain_email_outbox()
    assert {email["to"] for email in get_captured_emails()} == {admin.email for admin in admins}


def test_all_audience_excludes_inactive_deleted_and_snapshots_names(client, db):
    active, _ = make_org(db)
    inactive, _ = make_org(db, active=False)
    deleted, _ = make_org(db, deleted=True)
    no_admin, _ = make_org(db, admins=0)
    super_login(client)
    recipients = client.get("/api/super-admin/communications/recipients").json()["items"]
    ids = {row["id"] for row in recipients}
    assert {active.id, no_admin.id}.issubset(ids)
    assert inactive.id not in ids and deleted.id not in ids
    item = post_message(client, audience="all", expected_organization_ids=sorted(ids))
    audience = db.query(AffiliateCommunicationRecipient).filter_by(communication_id=item["id"]).all()
    assert {row.organization_id for row in audience} == ids
    old_name = active.name
    active.name = "Nome modificato dopo invio"
    db.commit()
    detail = client.get(f"/api/super-admin/communications/{item['id']}").json()["item"]
    assert next(row for row in detail["recipients"] if row["organization_id"] == active.id)["organization_name"] == old_name


@pytest.mark.parametrize("overrides", [
    {"organization_ids": []}, {"organization_ids": [987654321]},
    {"subject": " "}, {"body": "\n\n"}, {"subject": "Test\nBcc: other@example.com"},
    {"audience": "all", "organization_ids": [1]},
])
def test_validation_rejects_invalid_selection_or_content(client, db, overrides):
    org, _ = make_org(db)
    super_login(client)
    payload = draft(org, **overrides)
    response = client.post("/api/super-admin/communications", json=payload)
    assert response.status_code == 422, response.text
    assert db.query(AffiliateCommunication).filter_by(idempotency_key=payload["idempotency_key"]).count() == 0


def test_selected_inactive_org_is_rejected_and_preview_staleness_fails(client, db):
    org, _ = make_org(db, active=False)
    super_login(client)
    assert client.post("/api/super-admin/communications", json=draft(org)).status_code == 422
    org.is_active = True
    db.commit()
    response = client.post("/api/super-admin/communications", json=draft(org, expected_organization_ids=[]))
    assert response.status_code == 409
    assert db.query(EmailOutbox).count() == 0


def test_send_idempotency_and_payload_conflict(client, db):
    org, _ = make_org(db)
    super_login(client)
    payload = draft(org)
    first = client.post("/api/super-admin/communications", json=payload)
    assert first.status_code == 200, first.text
    second = client.post("/api/super-admin/communications", json=payload)
    assert second.status_code == 200, second.text
    assert second.json()["replayed"] is True
    assert first.json()["item"]["id"] == second.json()["item"]["id"]
    assert db.query(EmailOutbox).count() == 1
    assert db.query(OrgAdminNotification).filter_by(communication_id=first.json()["item"]["id"]).count() == 1
    changed = client.post("/api/super-admin/communications", json={**payload, "body": "Altro messaggio"})
    assert changed.status_code == 409


def test_authentication_tenant_isolation_and_individual_read_state(client, db):
    org, admins = make_org(db, admins=2)
    other, other_admins = make_org(db)
    assert client.get("/api/super-admin/communications").status_code == 401
    assert client.get("/api/org-admin/communications/inbox").status_code == 401
    super_login(client)
    item = post_message(client, org)
    org_login(client, db, other_admins[0])
    assert client.post("/api/super-admin/communications", json=draft(org)).status_code == 401
    assert client.get(f"/api/org-admin/communications/inbox/{item['id']}").status_code == 404
    assert client.post(f"/api/org-admin/communications/inbox/{item['id']}/read").status_code == 404
    org_login(client, db, admins[0])
    inbox = client.get("/api/org-admin/communications/inbox").json()
    assert inbox["total"] == inbox["unread_count"] == 1
    assert "recipients" not in inbox["items"][0] and "created_by_email" not in inbox["items"][0]
    assert not any(key.startswith("whatsapp_") for key in inbox["items"][0])
    response = client.post(f"/api/org-admin/communications/inbox/{item['id']}/read")
    assert response.status_code == 200, response.text
    assert response.json()["item"]["is_read"] is True
    assert client.get("/api/org-admin/notifications/unread-count").json()["unread_count"] == 0
    assert client.get("/api/org-admin/communications/inbox?unread_only=true").json()["total"] == 0
    org_login(client, db, admins[1])
    assert client.get("/api/org-admin/communications/inbox").json()["unread_count"] == 1
    org.is_active = False
    db.commit()
    assert client.get("/api/org-admin/communications/inbox").status_code == 401


def test_bell_read_all_and_delete_preserve_inbox_history(client, db):
    org, admins = make_org(db)
    super_login(client)
    first = post_message(client, org)
    second = post_message(client, org)
    org_login(client, db, admins[0])
    notification = db.query(OrgAdminNotification).filter_by(communication_id=first["id"], admin_user_id=admins[0].id).one()
    assert client.post(f"/api/org-admin/notifications/{notification.id}/read").status_code == 200
    assert client.delete(f"/api/org-admin/notifications/{notification.id}").status_code == 200
    assert client.get(f"/api/org-admin/communications/inbox/{first['id']}").json()["item"]["is_read"] is True
    assert client.post("/api/org-admin/notifications/read-all").status_code == 200
    assert client.get(f"/api/org-admin/communications/inbox/{second['id']}").json()["item"]["is_read"] is True
    assert client.get("/api/org-admin/communications/inbox").json()["total"] == 2
    assert db.query(AffiliateCommunicationRead).filter_by(admin_user_id=admins[0].id).count() == 2


def test_send_failure_rolls_back_message_audience_bell_and_email(client, db, monkeypatch):
    org, _ = make_org(db, admins=2)
    super_login(client)
    enqueue = service.enqueue_email
    calls = 0

    def fail_second(*args, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise RuntimeError("test outbox failure")
        return enqueue(*args, **kwargs)

    monkeypatch.setattr(service, "enqueue_email", fail_second)
    draft_id = str(uuid.uuid4())
    url = f"/api/super-admin/communications/drafts/{draft_id}"
    payload = draft(org)
    assert client.put(url, json=payload).status_code == 200
    send_payload = {**payload, "draft_id": draft_id, "draft_revision": 1}
    with pytest.raises(RuntimeError, match="test outbox failure"):
        client.post("/api/super-admin/communications", json=send_payload)
    assert db.query(AffiliateCommunication).filter_by(idempotency_key=payload["idempotency_key"]).count() == 0
    assert db.query(AffiliateCommunicationRecipient).filter_by(organization_id=org.id).count() == 0
    assert db.query(OrgAdminNotification).filter_by(org_id=org.id).count() == 0
    assert db.query(EmailOutbox).count() == 0
    assert client.get(url).json()["item"]["revision"] == 1
    assert client.post("/api/super-admin/communications", json=send_payload).status_code == 200
    assert client.get(url).status_code == 404
    assert db.query(EmailOutbox).count() == 2


def test_purge_preserves_message_and_recipient_snapshot(client, db):
    org, admins = make_org(db)
    org_id, org_name, admin_id = org.id, org.name, admins[0].id
    super_login(client)
    item = post_message(client, org)
    org_login(client, db, admins[0])
    assert client.post(f"/api/org-admin/communications/inbox/{item['id']}/read").status_code == 200
    super_login(client)
    response = client.delete(f"/api/admin/associations/{org_id}?mode=purge&force=true")
    assert response.status_code == 200, response.text
    detail = client.get(f"/api/super-admin/communications/{item['id']}").json()["item"]
    assert detail["recipient_count"] == 1
    assert len(detail["recipients"]) == 1
    snapshot = detail["recipients"][0]
    assert snapshot["organization_id"] is None
    assert snapshot["organization_name"] == org_name
    assert snapshot["id"] > 0
    assert db.query(Organization).filter_by(id=org_id).count() == 0
    assert db.query(OrgAdminNotification).filter_by(org_id=org_id).count() == 0
    assert db.query(AffiliateCommunicationRead).filter_by(admin_user_id=admin_id).count() == 0


def test_reassigned_admin_cannot_access_previous_tenant_bell_or_inbox(client, db):
    org, admins = make_org(db)
    other, _ = make_org(db)
    super_login(client)
    item = post_message(client, org)
    notification = db.query(OrgAdminNotification).filter_by(
        communication_id=item["id"], admin_user_id=admins[0].id,
    ).one()
    admins[0].org_id = other.id
    db.commit()
    org_login(client, db, admins[0])
    assert client.get("/api/org-admin/communications/inbox").json()["total"] == 0
    assert client.get("/api/org-admin/notifications").json()["items"] == []
    assert client.get("/api/org-admin/notifications/unread-count").json()["unread_count"] == 0
    assert client.post(f"/api/org-admin/notifications/{notification.id}/read").status_code == 404
    assert client.delete(f"/api/org-admin/notifications/{notification.id}").status_code == 404
    assert client.post("/api/org-admin/notifications/read-all").json()["updated"] == 0
    assert db.query(AffiliateCommunicationRead).filter_by(
        communication_id=item["id"], admin_user_id=admins[0].id,
    ).count() == 0
