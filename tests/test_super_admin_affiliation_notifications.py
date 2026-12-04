from contextlib import closing
from uuid import uuid4

from fastapi import Request
from fastapi.testclient import TestClient

from app.db import SessionLocal
from app.main import app
from app.models import AdminRole, AdminUser
from app.models_affiliation import AffiliationApplication, AffiliationEvent
from app.services.super_admin_auth import SUPER_ADMIN_SESSION_COOKIE, create_super_admin_session

ENDPOINT = "/api/super-admin/affiliation-notifications"


def _session_for(db, role):
    admin = AdminUser(email=f"notice-{uuid4().hex}@example.com", role=role, is_active=True)
    db.add(admin)
    db.flush()
    _, token = create_super_admin_session(
        db, admin, Request({"type": "http", "headers": []}), mfa_verified=True
    )
    return token


def test_affiliation_notifications_follow_submissions_and_persist_per_admin(client):
    with SessionLocal() as db:
        application = AffiliationApplication(
            public_token=uuid4().hex, organization_name="Associazione di prova"
        )
        db.add(application)
        db.flush()
        application_id = application.id
        unrelated_event = AffiliationEvent(
            application_id=application_id,
            event_type="stripe_payment_completed",
            payload_json={"notify_super_admin": True},
        )
        legacy_event = AffiliationEvent(
            application_id=application_id,
            event_type="application_submitted",
            payload_json={"payment_status": "payment_under_review"},
        )
        first_submission = AffiliationEvent(
            application_id=application_id,
            event_type="application_submitted",
            payload_json={
                "notify_super_admin": True,
                "payment_status": "payment_under_review",
                "ip": "192.0.2.1",
            },
        )
        resubmission = AffiliationEvent(
            application_id=application_id,
            event_type="application_submitted",
            payload_json={"notify_super_admin": True, "payment_status": "paid"},
        )
        db.add_all([unrelated_event, legacy_event, first_submission, resubmission])
        db.flush()
        unrelated_id, legacy_id, unpaid_id, resubmission_id = (
            unrelated_event.id,
            legacy_event.id,
            first_submission.id,
            resubmission.id,
        )
        first_admin = _session_for(db, AdminRole.SUPER_ADMIN)
        second_admin = _session_for(db, AdminRole.SUPER_ADMIN)
        org_admin = _session_for(db, AdminRole.ORG_ADMIN)
        db.commit()

    with closing(TestClient(app)) as notifications:
        assert notifications.get(ENDPOINT).status_code == 401
        notifications.cookies.set(SUPER_ADMIN_SESSION_COOKIE, org_admin)
        assert notifications.get(ENDPOINT).status_code == 403
        notifications.cookies.set(SUPER_ADMIN_SESSION_COOKIE, first_admin)

        response = notifications.get(ENDPOINT)
        assert response.status_code == 200
        initial = response.json()
        new_items = [item for item in initial["items"] if item["application_id"] == application_id]
        assert [(item["id"], item["payment_status"], item["is_read"]) for item in new_items] == [
            (resubmission_id, "paid", False),
            (unpaid_id, "payment_under_review", False),
        ]
        assert "ip" not in new_items[1]
        assert notifications.post(f"{ENDPOINT}/{unrelated_id}/read").status_code == 404
        assert notifications.post(f"{ENDPOINT}/{legacy_id}/read").status_code == 404
        for _ in range(2):
            assert notifications.post(f"{ENDPOINT}/{unpaid_id}/read").status_code == 200

        refreshed = notifications.get(ENDPOINT).json()
        assert refreshed["unread_count"] == initial["unread_count"] - 1
        assert next(item for item in refreshed["items"] if item["id"] == unpaid_id)["is_read"]

        notifications.cookies.set(SUPER_ADMIN_SESSION_COOKIE, second_admin)
        independent = notifications.get(ENDPOINT).json()
        assert not next(item for item in independent["items"] if item["id"] == unpaid_id)["is_read"]
