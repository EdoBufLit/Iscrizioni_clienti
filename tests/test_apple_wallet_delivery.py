from datetime import datetime, timedelta, timezone
from io import BytesIO
import json
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4
from zipfile import ZipFile

import pytest

from app.db import SessionLocal
from app.models import (
    AdminRole, AdminUser, AnnualMembershipTerm, Member, MemberStatus, OrgAdminToken, Organization,
)
from app.security import get_password_hash
from app.services import apple_wallet_delivery
from app.services.annual_memberships import annual_membership_valid_through
from app.services.card_design import ORO_DIAGONALE_2027
from app.services.card_verification import (
    SHORT_CARD_VERIFICATION_PATH,
    extract_card_verification_token,
    parse_card_verification_token,
)
from app.utils import get_captured_emails, hash_token
from tests.test_apple_wallet import signing_chain, signing_config
from tests.test_ingest_pienissimo import _create_integration_key
from tests.test_join_auto_issue import _ensure_org, _join_submit

_MEMBER_PASS_PATH = "/api/me/wallet/apple/pass"
_ORGANIZATION_PATH = "/api/org-admin/organization"
_PASSWORD = "Apple-Wallet-test-pass!"


@pytest.fixture
def db():
    with SessionLocal() as session:
        yield session


@pytest.fixture
def pass_calls(monkeypatch):
    calls = []

    def sign(**kwargs):
        calls.append(kwargs)
        return f"pass for {kwargs['member'].id}".encode()

    monkeypatch.setattr(apple_wallet_delivery, "apple_wallet_available", lambda: True)
    monkeypatch.setattr(apple_wallet_delivery, "build_apple_wallet_pass", sign)
    return calls


def new_member(db):
    suffix = uuid4().hex
    org = Organization(name="Circolo Wallet", slug=f"apple-wallet-{suffix}", is_active=True)
    db.add(org)
    db.flush()
    now = datetime.utcnow()
    member = Member(
        org_id=org.id,
        first_name="Ada",
        last_name="Rossi",
        email=f"apple-wallet-{suffix}@example.test",
        password_hash=get_password_hash(_PASSWORD),
        status=MemberStatus.ACTIVE,
        joined_at=now,
        card_no=17603,
        card_year=now.year,
    )
    db.add(member)
    db.commit()
    return member


def test_member_can_download_only_selected_card_and_qr_cannot_authorize(
    client, db, signing_config, monkeypatch
):
    member, other = new_member(db), new_member(db)
    client.cookies.clear()
    assert client.get(_MEMBER_PASS_PATH).status_code == 401

    login = client.post("/api/auth/login", data={"email": member.email, "password": _PASSWORD})
    assert login.status_code == 200
    profile = client.get("/api/auth/me").json()
    assert profile["id"] == member.id
    assert profile["apple_wallet_available"] is True
    head = client.head(_MEMBER_PASS_PATH)
    assert head.status_code == 200
    assert not head.content

    qr = apple_wallet_delivery.apple_wallet_member_qr_token(other)
    assert client.get(f"/api/cards/{qr}/wallet/apple").status_code == 404
    download = client.get(f"{_MEMBER_PASS_PATH}?member_id={other.id}")
    assert download.status_code == 200
    assert download.headers["Content-Type"] == "application/vnd.apple.pkpass"
    assert download.headers["Content-Disposition"] == 'attachment; filename="tessera-assonam.pkpass"'
    assert download.headers["Cache-Control"] == "no-store"
    assert download.headers["Referrer-Policy"] == "no-referrer"
    with ZipFile(BytesIO(download.content)) as archive:
        data = json.loads(archive.read("pass.json"))
        assert archive.read("signature")
    assert data["serialNumber"].startswith(f"assonam-v1-{member.org_id}-{member.id}-")
    verification_url = data["barcodes"][0]["message"]
    assert urlsplit(verification_url).path.startswith(SHORT_CARD_VERIFICATION_PATH)
    assert len(verification_url) < len(profile["card_verification_url"])
    compact_token = extract_card_verification_token(verification_url)
    assert compact_token
    assert parse_card_verification_token(compact_token) == parse_card_verification_token(
        apple_wallet_delivery.apple_wallet_member_qr_token(member)
    )
    assert client.get(f"/api/cards/{compact_token}/wallet/apple").status_code == 404

    monkeypatch.setattr(apple_wallet_delivery, "apple_wallet_available", lambda: False)
    assert client.get("/api/auth/me").json()["apple_wallet_available"] is False
    assert client.head(_MEMBER_PASS_PATH).status_code == 503


def test_member_apple_download_uses_connessioni_on_the_authoritative_annual_term_from_launch(
    client, db, signing_config, monkeypatch, oro_diagonale_clock,
):
    class WalletClock(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2027, 5, 1, 12, tzinfo=timezone.utc).astimezone(tz)

    monkeypatch.setattr(apple_wallet_delivery, "datetime", WalletClock)
    member = new_member(db)
    member.card_year = 2027
    member.card_design_variant = ORO_DIAGONALE_2027
    term = AnnualMembershipTerm(
        member_id=member.id,
        org_id=member.org_id,
        membership_year=member.card_year,
        starts_on=datetime(2027, 1, 1).date(),
        valid_through=annual_membership_valid_through(member.card_year),
        status="active",
        card_no=member.card_no,
        card_year=member.card_year,
    )
    db.add(term)
    db.commit()
    client.cookies.clear()
    assert client.post("/api/auth/login", data={"email": member.email, "password": _PASSWORD}).status_code == 200

    oro_diagonale_clock("2026-12-31T22:59:59+00:00")
    before = client.get(_MEMBER_PASS_PATH)
    assert before.status_code == 200
    with ZipFile(BytesIO(before.content)) as archive:
        original = json.loads(archive.read("pass.json"))
        assert "posterGeneric" not in original

    term.card_design_variant = ORO_DIAGONALE_2027
    member.card_design_variant = None
    db.commit()
    oro_diagonale_clock("2026-12-31T23:00:00+00:00")
    after = client.get(_MEMBER_PASS_PATH)
    assert after.status_code == 200
    with ZipFile(BytesIO(after.content)) as archive:
        updated = json.loads(archive.read("pass.json"))
        assert "posterGeneric" in updated
        assert "artwork@3x.png" in archive.namelist()
    assert updated["serialNumber"] == original["serialNumber"]
    assert updated["barcodes"] == original["barcodes"]


def test_public_apple_wallet_capability_expires_and_cannot_follow_reissued_card(
    client, db, pass_calls, monkeypatch
):
    member = new_member(db)
    client.cookies.clear()
    completion = apple_wallet_delivery.apple_wallet_download_url(member)
    email = apple_wallet_delivery.apple_wallet_download_url(member, for_email=True)
    assert completion and email and completion != email
    assert client.head(completion).status_code == 200
    assert client.get(completion.replace("/wallet/apple", "x/wallet/apple")).status_code == 404
    assert client.get(completion.replace("/api/cards/c", "/api/cards/e", 1)).status_code == 404
    assert client.get(completion).status_code == 200
    assert urlsplit(pass_calls[-1]["verification_url"]).path.startswith(SHORT_CARD_VERIFICATION_PATH)

    monkeypatch.setattr(apple_wallet_delivery, "_HANDOFF_MAX_AGE", -1)
    assert client.get(completion).status_code == 410
    assert client.get(email).status_code == 200
    member.status = MemberStatus.EXPIRED
    db.commit()
    assert client.get(email).status_code == 410
    member.status = MemberStatus.ACTIVE
    member.card_no += 1
    db.commit()
    assert client.get(email).status_code == 404
    assert len(pass_calls) == 2


def test_signup_returns_distinct_apple_handoff_and_email_retains_google(
    client, db, pass_calls, drain_email_outbox, monkeypatch
):
    monkeypatch.setattr(apple_wallet_delivery.settings, "EMAIL_MODE", "test")
    client.cookies.clear()
    org = _ensure_org(db, "t-a-g-culture", with_batch=True)
    result = _join_submit(client, org.slug, f"apple-join-{uuid4().hex}@example.test")
    assert result.status_code == 200, result.text
    payload = result.json()
    assert payload["status"] == "issued"
    completion = urlsplit(payload["active_card_page_url"])
    handoff = parse_qs(completion.fragment)["apple_wallet_token"][0]
    assert "apple_wallet_token" not in completion.query
    assert handoff != payload["card_verification_token"]
    assert urlsplit(payload["card_wallet_apple_url"]).path == f"/api/cards/{handoff}/wallet/apple"
    assert client.get(urlsplit(payload["card_wallet_apple_url"]).path).status_code == 200

    drain_email_outbox()
    message = get_captured_emails()[0]
    assert "/wallet/google" in message["text_body"]
    assert "next=/wallet/google/add" not in message["text_body"]
    assert 'src="cid:apple_wallet_badge@assonam"' in message["html_body"]
    assert 'alt="Aggiungi a Apple Wallet" width="139" height="44"' in message["html_body"]
    assert "Apri su iPhone" not in message["html_body"]
    assert any(
        image["cid"] == "apple_wallet_badge@assonam"
        and image["content_type"] == "image/png"
        and image["size"] > 0
        for image in message["inline_images"]
    )
    line = next(line for line in message["text_body"].splitlines() if line.startswith("Aggiungi a Apple Wallet: "))
    email_link = line.removeprefix("Aggiungi a Apple Wallet: ")
    assert email_link != payload["card_wallet_apple_url"]
    assert client.get(urlsplit(email_link).path).status_code == 200


def test_pienissimo_email_lookup_requires_member_session_to_return_download(client, db, pass_calls):
    member, other = new_member(db), new_member(db)
    _create_integration_key(db, org_id=member.org_id, active=True)
    path = f"/api/ingest/pienissimo/{member.organization.slug}"

    client.cookies.clear()
    anonymous = client.post(path, json={"email": member.email})
    assert anonymous.status_code == 200, anonymous.text
    assert anonymous.json()["card_wallet_apple_url"] is None

    login = client.post("/api/auth/login", data={"email": other.email, "password": _PASSWORD})
    assert login.status_code == 200
    different_account = client.post(path, json={"email": member.email})
    assert different_account.json()["card_wallet_apple_url"] is None

    login = client.post("/api/auth/login", data={"email": member.email, "password": _PASSWORD})
    assert login.status_code == 200
    owner = client.post(path, json={"email": member.email})
    assert owner.status_code == 200
    assert client.get(owner.json()["card_wallet_apple_url"]).status_code == 200


def test_org_admin_apple_branding_is_scoped_and_validated(client, db):
    member, other = new_member(db), new_member(db)
    org, other_org = member.organization, other.organization
    org.wallet_bg_color = "#884422"
    admin = AdminUser(email=f"wallet-admin-{uuid4().hex}@example.test", role=AdminRole.ORG_ADMIN, org_id=org.id)
    db.add(admin)
    db.flush()
    token = uuid4().hex
    db.add(OrgAdminToken(
        admin_id=admin.id, token_hash=hash_token(token), expires_at=datetime.utcnow() + timedelta(minutes=5)
    ))
    db.commit()
    client.cookies.clear()
    assert client.patch(_ORGANIZATION_PATH, json={"apple_wallet_title": "Circolo"}).status_code == 401
    assert client.get("/api/org-admin/auth/verify", params={"token": token}, follow_redirects=False).status_code == 302
    response = client.patch(_ORGANIZATION_PATH, json={
        "org_id": other_org.id,
        "apple_wallet_background_color": " #113baa ",
        "apple_wallet_foreground_color": "#ffffff",
        "apple_wallet_label_color": "#e0e0e0",
        "apple_wallet_title": "  Socio Circolo  ",
    })
    assert response.status_code == 200, response.text
    details = client.get(_ORGANIZATION_PATH).json()
    assert details["id"] == org.id
    assert details["wallet_bg_color"] == "#884422"
    assert details["apple_wallet_background_color"] == "#113BAA"
    assert details["apple_wallet_foreground_color"] == "#FFFFFF"
    assert details["apple_wallet_label_color"] == "#E0E0E0"
    assert details["apple_wallet_title"] == "Socio Circolo"
    db.refresh(other_org)
    assert other_org.apple_wallet_background_color is None
    assert client.patch(_ORGANIZATION_PATH, json={"apple_wallet_label_color": "red"}).status_code == 422
    reset = client.patch(_ORGANIZATION_PATH, json={"apple_wallet_title": None, "apple_wallet_label_color": None})
    assert reset.status_code == 200
    assert reset.json()["organization"]["apple_wallet_title"] is None
    assert reset.json()["organization"]["apple_wallet_label_color"] is None
