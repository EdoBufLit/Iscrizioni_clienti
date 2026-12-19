from app.time_utils import utcnow_naive
from datetime import datetime

import pytest
from fastapi import HTTPException

from app.config import settings
from app.db import SessionLocal
from app.models import AdminRole, AdminUser, EmailCampaign, EmailOutbox, Member, Organization
from app.services.email_campaigns import process_scheduled_campaigns, send_test_email_now
from app.services.email_outbox import build_email_payload, enqueue_email, process_outbox_once
from app.services.email_sender import build_sender_payload
from app.utils import get_captured_emails


def test_outbox_rechecks_association_before_delivery(monkeypatch):
    monkeypatch.setattr(settings, "EMAIL_MODE", "test")
    with SessionLocal() as db:
        paused_org = Organization(name="Pause outbox", slug="pause-email-outbox", is_active=True)
        active_org = Organization(name="Active outbox", slug="active-email-outbox", is_active=True)
        db.add_all([paused_org, active_org])
        db.flush()
        admin = AdminUser(
            email="paused-admin@example.com",
            org_id=paused_org.id,
            role=AdminRole.ORG_ADMIN,
            password_hash="",
        )
        member = Member(email="paused-member@example.com", org_id=paused_org.id)
        db.add_all([admin, member])
        db.flush()

        payloads = {
            "booking_confirmation": build_email_payload(
                text_body="Conferma",
                meta={"association_id": paused_org.id},
            ),
            "org_admin_magic_link": build_email_payload(
                text_body="Invito",
                meta={"admin_id": admin.id},
            ),
            "member_cancelled": build_email_payload(
                text_body="Avviso al socio",
                meta={"member_id": member.id},
            ),
            "association_scoped_email": build_email_payload(
                text_body="Avviso alla segreteria",
                sender=build_sender_payload(mode="association", association=paused_org),
            ),
            "active_org_notification": build_email_payload(
                text_body="Avviso operativo",
                meta={"org_id": active_org.id},
            ),
            "affiliation_approved_pending_activation": build_email_payload(
                text_body="Avviso precedente alla modifica del flusso",
                meta={"org_id": active_org.id},
            ),
            "affiliation_application_submitted": build_email_payload(
                text_body="Domanda ricevuta",
                meta={"application_id": 1},
            ),
            "card_replenishment_requested": build_email_payload(
                text_body="Ordine in attesa",
                meta={"org_id": paused_org.id},
            ),
        }
        outbox_ids = {
            email_type: enqueue_email(
                db,
                email_type=email_type,
                to_email=f"{email_type}@example.com",
                subject=email_type,
                payload=payload,
                priority=1,
                dedupe_key=f"inactive-email-test:{email_type}",
            )
            for email_type, payload in payloads.items()
        }
        db.commit()
        paused_org.is_active = False
        db.commit()

    outcome = process_outbox_once(limit=len(outbox_ids))
    assert outcome["suppressed"] == 5
    assert outcome["sent"] == 3
    assert {item["subject"] for item in get_captured_emails()} == {
        "active_org_notification",
        "affiliation_application_submitted",
        "card_replenishment_requested",
    }

    with SessionLocal() as db:
        for email_type in (
            "booking_confirmation",
            "org_admin_magic_link",
            "member_cancelled",
            "association_scoped_email",
        ):
            row = db.get(EmailOutbox, outbox_ids[email_type])
            assert row.status == "suppressed"
            assert row.last_error == "inactive_association"
            assert row.payload_json == {"redacted": True, "delivery_finalized": True}

        pending_approval = db.get(EmailOutbox, outbox_ids["affiliation_approved_pending_activation"])
        assert pending_approval.status == "suppressed"
        assert pending_approval.last_error == "affiliation_pending_activation"

        organization = db.query(Organization).filter_by(slug="pause-email-outbox").one()
        organization.is_active = True
        enqueue_email(
            db,
            email_type="booking_confirmation",
            to_email="booking_confirmation@example.com",
            subject="Duplicate",
            payload=payloads["booking_confirmation"],
            priority=1,
            dedupe_key="inactive-email-test:booking_confirmation",
        )
        db.commit()
    assert process_outbox_once()["claimed"] == 0


def test_direct_email_test_and_scheduled_campaign_stop_for_inactive_org(monkeypatch):
    monkeypatch.setattr(settings, "EMAIL_MODE", "test")
    now = utcnow_naive()
    with SessionLocal() as db:
        organization = Organization(
            name="Inactive campaigns",
            slug="inactive-email-campaigns",
            is_active=False,
            communications_enabled=True,
        )
        db.add(organization)
        db.flush()
        campaign = EmailCampaign(
            association_id=organization.id,
            subject="Invito programmato",
            audience_type="active_members",
            status="scheduled",
            scheduled_at=now,
        )
        db.add(campaign)
        db.commit()

        with pytest.raises(HTTPException) as blocked:
            send_test_email_now(organization=organization, to_email="direct-test@example.com")
        assert blocked.value.status_code == 409

        outcome = process_scheduled_campaigns(db, now=now)
        assert outcome["failed"] >= 1
        assert campaign.status == "failed"
        assert campaign.recipients == []
        assert get_captured_emails() == []
