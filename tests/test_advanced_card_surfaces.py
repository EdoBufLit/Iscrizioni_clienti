"""An issued card's year must agree across actual delivery and display paths."""
from app.time_utils import utcnow_naive
from datetime import date, datetime
from urllib.parse import urlsplit
from uuid import uuid4

import pytest
from fastapi import Request

from app.db import SessionLocal
from app.models import AdminUser, CardBatch, Member, Organization
from app.routes import public
from app.security import get_password_hash
from app.services.annual_memberships import as_rome_datetime, sync_annual_membership_term
from app.services.card_allocation import allocate_next_card
from app.services.card_verification import build_card_verification_token
from app.services.card_year_settings import update_card_year_settings
from app.services import member_card_delivery
from tests.test_org_admin_card_lot_movements import _create_org_admin, _login_org_admin
from tests.test_super_admin_card_lot_management import _login_super_admin


YEAR = as_rome_datetime().year


@pytest.fixture
def issued_cards(client):
    with SessionLocal() as db:
        suffix = uuid4().hex
        org = Organization(name="Synthetic annuality surfaces", slug=f"year-surfaces-{suffix}", is_active=True)
        db.add(org)
        db.flush()
        batch = CardBatch(org_id=org.id, year=YEAR, start_no=800001, end_no=800300, next_no=800001, is_enabled=True)
        db.add(batch)
        db.flush()
        cards = []
        for advanced in (False, True):
            if advanced:
                actor = db.query(AdminUser).filter_by(email="admin@assonam.it").one()
                update_card_year_settings(db, org_id=org.id, actor_admin_id=actor.id,
                                          changes={"batch_id": batch.id, "batch_next_year": True})
            allocation = allocate_next_card(db, org.id, YEAR)
            member = Member(org_id=org.id, first_name="Synthetic", last_name="Advanced" if advanced else "Existing",
                email=f"surface-{advanced}-{suffix}@example.test", password_hash=get_password_hash("SurfaceTest123!"),
                status="active", membership_type="annual", card_no=allocation.card_no, card_year=allocation.year,
                batch_id=allocation.batch_id, joined_at=utcnow_naive(), valid_from=utcnow_naive(),
                card_is_paid=True, card_payment_status="manual_completed", payment_status="manual_completed")
            db.add(member)
            db.flush()
            term = sync_annual_membership_term(db, member)
            assert term.status == "active"
            cards.append(member)
        db.commit()
        yield db, org, batch, cards


def test_member_public_pdf_and_png_use_issued_year_and_preserve_existing_card(client, issued_cards, monkeypatch):
    db, org, batch, cards = issued_cards
    rendered = {"pdf": [], "png": []}
    original_pdf, original_png = public.generate_card_pdf_bytes, public.generate_card_image_bytes

    def pdf(**values):
        rendered["pdf"].append(values)
        return original_pdf(**values)

    def png(**values):
        rendered["png"].append(values)
        return original_png(**values)

    monkeypatch.setattr(public, "generate_card_pdf_bytes", pdf)
    monkeypatch.setattr(public, "generate_card_image_bytes", png)
    for member in cards:
        expected = member.card_year
        expires = date(expected + 1, 1, 1).isoformat()
        login = client.post("/api/auth/login", data={"email": member.email, "password": "SurfaceTest123!"})
        assert login.status_code == 200, login.text
        profile = client.get("/api/auth/me").json()
        assert profile["card_year"] == profile["card"]["year"] == expected
        assert profile["valid_until"].startswith(expires)
        token = build_card_verification_token(member_id=member.id, org_id=org.id,
                                              card_number=member.card_no, card_year=expected)
        verified = client.get(f"/api/cards/verify/{token}").json()
        assert verified["valid"] is True
        assert verified["card"]["year"] == expected
        assert verified["card"]["valid_until"].startswith(expires)
        html = client.get(f"/api/cards/{token}/download")
        assert html.status_code == 200 and f">{expected}</p>" in html.text
        result = client.get(f"/api/cards/{token}/download.pdf")
        assert result.status_code == 200 and result.content.startswith(b"%PDF-")
        assert f"_{expected}_{member.card_no}.pdf" in result.headers["content-disposition"]
        assert rendered["pdf"][-1]["card_year"] == expected
        assert rendered["pdf"][-1]["valid_until_text"].startswith(f"01/01/{expected+1}")
        image = client.get(f"/api/cards/{token}/image.png")
        assert image.status_code == 200 and image.content.startswith(b"\x89PNG")
        assert rendered["png"][-1]["card_year"] == expected
    db.refresh(batch)
    assert batch.year == YEAR and batch.issuance_year == YEAR + 1
    assert [member.card_year for member in cards] == [YEAR, YEAR+1]


def test_admin_details_use_issued_year_and_email_uses_same_card_identity(client, issued_cards, monkeypatch):
    db, org, batch, cards = issued_cards
    admin = _create_org_admin(db, org.id)
    _login_org_admin(client, db, admin.id)
    for member in cards:
        response = client.get(f"/api/org-admin/members/{member.id}")
        assert response.status_code == 200, response.text
        detail = response.json()
        assert detail["card_year"] == member.card_year
        assert detail["valid_until"].startswith(f"{member.card_year+1}-01-01")
    _login_super_admin(client)
    for member in cards:
        detail = client.get(f"/api/super-admin/members/{member.id}")
        assert detail.status_code == 200, detail.text
        assert detail.json()["card_year"] == member.card_year

    from app.email_templates.member_card_email import build_member_card_email
    capture = []
    image_years = []
    original_image = public.generate_card_image_bytes

    def record_image(**values):
        image_years.append((values["card_year"], values["email_preview"]))
        return original_image(**values)

    def record_email(**values):
        result = build_member_card_email(**values)
        capture.append((values, result))
        return result

    monkeypatch.setattr(public, "generate_card_image_bytes", record_image)
    monkeypatch.setattr(member_card_delivery, "build_member_card_email", record_email)
    request = Request({"type": "http", "method": "GET", "path": "/", "headers": [],
                       "scheme": "http", "server": ("testserver", 80), "client": ("127.0.0.1", 1234)})
    client.cookies.clear()
    for member in cards:
        result = member_card_delivery.queue_member_card_email(db, request, member.id)
        assert result["queued"] is True, result
        values, (text, html) = capture[-1]
        assert values["card_year"] == member.card_year
        assert f"Anno: {member.card_year}" in text
        source = urlsplit(values["card_image_url"])
        assert "src=" in html and values["card_image_url"] in html
        assert "cid:" not in html
        preview = client.get(f"{source.path}?{source.query}")
        assert preview.status_code == 200 and preview.content.startswith(b"\x89PNG")
        assert preview.headers["cross-origin-resource-policy"] == "cross-origin"
        assert preview.headers["cache-control"] == "no-store"
        assert image_years[-1] == (member.card_year, True)
        head = client.head(f"{source.path}?{source.query}")
        assert head.status_code == 200 and head.headers["content-type"] == "image/png"
        assert "content-length" not in head.headers
        assert not head.content
        assert client.get("/api/cards/invalid/image.png?email=1").headers["cross-origin-resource-policy"] == "same-origin"
        fallback = build_member_card_email(**{**values, "card_image_url": None})[1]
        assert f"Tessera n. {values['card_number']} · {member.card_year}</p>" in fallback
    db.rollback()
