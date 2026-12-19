from __future__ import annotations

from app.time_utils import utcnow_naive
import argparse
import logging
import time
import uuid
from datetime import datetime, timedelta
from decimal import Decimal

from PIL import Image, ImageChops
from sqlalchemy import event

from app.config import settings
from app.db import SessionLocal, engine
from app.models import (
    AdminRole,
    AdminUser,
    CardBatch,
    Member,
    MemberStatus,
    MembershipPayment,
    MembershipPaymentStatus,
    Organization,
    OrgAdminToken,
)
from app.routes import org_admin
from app.security import get_password_hash
from app.services.membership_payments import encrypt_sumup_api_key
from app.utils import hash_token
from app.workers import email_sender


def _build_webhook_payment(client):
    db = SessionLocal()
    try:
        suffix = uuid.uuid4().hex[:8]
        org = org_admin.Organization(
            name=f"Phase3 webhook {suffix}",
            slug=f"phase3-webhook-{suffix}",
            is_active=True,
            payment_provider="sumup",
            payment_required_before_card=True,
            membership_payment_label="Quota associativa annuale",
            membership_fee_amount=Decimal("25.00"),
            membership_fee_currency="EUR",
            payment_button_label="Paga con carta",
            sumup_enabled=True,
            sumup_api_key_encrypted=encrypt_sumup_api_key("sumup-db-key-1234"),
            sumup_api_key_last4="1234",
            sumup_api_key_configured_at=utcnow_naive(),
        )
        db.add(org)
        db.flush()
        db.add(CardBatch(org_id=org.id, start_no=800, end_no=810, next_no=800))
        member = Member(
            org_id=org.id,
            first_name="Webhook",
            last_name="Member",
            email=f"webhook-{suffix}@example.com",
            password_hash=get_password_hash("Pass1234!"),
            status=MemberStatus.PENDING_CARDS,
            decision_at=utcnow_naive(),
            decision_by_admin_id=1,
            payment_required=True,
            payment_status=MembershipPaymentStatus.PENDING.value,
            signup_ip="127.0.0.1",
            signup_user_agent="pytest",
        )
        db.add(member)
        db.flush()
        checkout_id = f"phase3-webhook-{suffix}"
        payment = MembershipPayment(
            org_id=org.id,
            socio_id=member.id,
            provider="sumup",
            amount=Decimal("25.00"),
            currency="EUR",
            status=MembershipPaymentStatus.PENDING.value,
            source="sumup",
            checkout_reference=f"phase3-ref-{suffix}",
            sumup_checkout_id=checkout_id,
        )
        db.add(payment)
        db.commit()
        return checkout_id, payment.id
    finally:
        db.close()


def test_d10_sumup_webhook_releases_db_connection_before_provider_io(client, monkeypatch):
    checkout_id, payment_id = _build_webhook_payment(client)
    connection_state = {"active": 0, "during_verify": None}

    def checkout(_dbapi, _record, _proxy):
        connection_state["active"] += 1

    def checkin(_dbapi, _record):
        connection_state["active"] -= 1

    def fake_verify(org, payment):
        connection_state["during_verify"] = connection_state["active"]
        time.sleep(0.03)
        return {"status": "PAID", "id": payment.sumup_checkout_id}

    event.listen(engine, "checkout", checkout)
    event.listen(engine, "checkin", checkin)
    monkeypatch.setattr(
        "app.routes.membership_payments.verify_sumup_checkout", fake_verify
    )
    try:
        first = client.post("/api/webhooks/sumup", json={"id": checkout_id})
        second = client.post("/api/webhooks/sumup", json={"id": checkout_id})
    finally:
        event.remove(engine, "checkout", checkout)
        event.remove(engine, "checkin", checkin)

    assert first.status_code == 200, first.text
    assert second.status_code == 200, second.text
    assert first.json()["payment_status"] == MembershipPaymentStatus.COMPLETED.value
    assert first.json()["fulfilled"] is True
    assert connection_state["during_verify"] == 0
    db = SessionLocal()
    try:
        payment = db.get(MembershipPayment, payment_id)
        assert payment is not None and payment.status == "completed"
    finally:
        db.close()


def _legacy_remove_light_background(path: str) -> None:
    with Image.open(path) as image:
        rgba = image.convert("RGBA")
        pixels = []
        for r, g, b, a in rgba.get_flattened_data():
            if a and r > 232 and g > 232 and b > 232:
                pixels.append((r, g, b, 0))
            else:
                pixels.append((r, g, b, a))
        cleaned = Image.new("RGBA", rgba.size)
        cleaned.putdata(pixels)
        cleaned.save(path, format="PNG")


def test_d11_card_logo_background_removal_matches_legacy_pixels(tmp_path):
    image = Image.new("RGBA", (320, 240))
    pixels = []
    for y in range(240):
        for x in range(320):
            r = 232 if (x + y) % 5 else 233
            g = 233 if x % 7 else 232
            b = 233 if y % 11 else 231
            a = 0 if x % 3 == 0 else (255 if y % 2 else 17)
            pixels.append((r, g, b, a))
    image.putdata(pixels)
    legacy_path = tmp_path / "legacy.png"
    current_path = tmp_path / "current.png"
    image.save(legacy_path, format="PNG")
    image.save(current_path, format="PNG")

    started = time.perf_counter()
    _legacy_remove_light_background(str(legacy_path))
    legacy_elapsed = time.perf_counter() - started
    started = time.perf_counter()
    org_admin._remove_light_logo_background_from_disk(str(current_path))
    current_elapsed = time.perf_counter() - started

    with Image.open(legacy_path) as legacy, Image.open(current_path) as current:
        assert legacy.mode == "RGBA" and current.mode == "RGBA"
        assert ImageChops.difference(legacy, current).getbbox() is None
    # The Pillow mask path should not be slower than the historical per-pixel loop.
    assert current_elapsed <= legacy_elapsed + 0.05


def test_d11_card_asset_route_removes_background_in_worker_thread(
    client, tmp_path, monkeypatch
):
    db = SessionLocal()
    suffix = uuid.uuid4().hex[:8]
    try:
        org = Organization(name=f"Card asset {suffix}", slug=f"card-asset-{suffix}", is_active=True)
        db.add(org)
        db.flush()
        admin = AdminUser(
            email=f"card-asset-{suffix}@example.com",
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
        ).status_code == 302
        monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path))
        image = Image.new("RGBA", (8, 8), (255, 255, 255, 255))
        import io

        raw_image = io.BytesIO()
        image.save(raw_image, format="PNG")
        response = client.post(
            "/api/org-admin/organization/card-assets",
            files={"logo": ("logo.png", raw_image.getvalue(), "image/png")},
            data={"remove_background": "true"},
        )
        assert response.status_code == 200, response.text
        db.refresh(org)
        stored = tmp_path / org.card_logo_url.removeprefix("/uploads/")
        with Image.open(stored) as saved:
            assert saved.convert("RGBA").getpixel((0, 0))[3] == 0
    finally:
        client.cookies.clear()
        db.close()


def test_d12_worker_cycle_measures_phase_durations_and_keeps_order(monkeypatch, caplog):
    calls: list[str] = []
    email_started = {"value": None}
    booking_finished = {"value": None}

    def phase(name, result):
        def run(*_args, **_kwargs):
            calls.append(name)
            if name == "booking_communications":
                time.sleep(0.03)
                booking_finished["value"] = time.perf_counter()
            elif name == "email":
                email_started["value"] = time.perf_counter()
            return result

        return run

    monkeypatch.setattr(email_sender, "_parse_args", lambda: argparse.Namespace(once=True, limit=7))
    monkeypatch.setattr(email_sender, "process_booking_communications_once", phase("booking_communications", {"booking_whatsapp_reminders": {}}))
    monkeypatch.setattr(email_sender, "process_scheduled_campaigns_once", phase("scheduled_campaigns", {"sent": 0}))
    monkeypatch.setattr(email_sender, "process_monthly_communications_overage_report_once", phase("monthly_communications_overage", {"created": 0}))
    monkeypatch.setattr(email_sender, "process_queued_outbound_messages_once", phase("whatsapp_outbound", {"sent": 0}))
    monkeypatch.setattr(email_sender, "process_outbox_once", phase("email", {"claimed": 0, "sent": 0, "retry_scheduled": 0, "permanent_failed": 0}))
    monkeypatch.setattr(email_sender, "process_affiliation_telegram_once", phase("affiliation_telegram", {"sent": 0}))
    caplog.set_level(logging.INFO, logger=email_sender.logger.name)

    assert email_sender.main() == 0
    assert calls == [
        "booking_communications",
        "scheduled_campaigns",
        "monthly_communications_overage",
        "whatsapp_outbound",
        "email",
        "affiliation_telegram",
    ]
    assert email_started["value"] >= booking_finished["value"]
    timing_lines = [record.getMessage() for record in caplog.records if "email_worker_phase_timings" in record.getMessage()]
    assert timing_lines, "worker must log per-phase durations"
    assert "booking_communications" in timing_lines[-1] and "email" in timing_lines[-1]
