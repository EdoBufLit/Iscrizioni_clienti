from app.time_utils import utcnow_naive
import base64
import json
from datetime import datetime, timedelta
from io import BytesIO
import uuid

from PIL import Image
import pytest

from app.db import SessionLocal
from app.models import Member, MemberStatus, Organization
from app.models_wallet import GoogleWalletPass
from app.security import get_password_hash
from app.config import settings
from app.services.google_wallet import (
    GoogleWalletSaveLinkResult,
    _build_generic_object_payload,
    ensure_google_wallet_generic_object,
    load_google_wallet_service_account_info,
)
from app.services.google_wallet_artwork import render_google_wallet_artwork
from app.services import apple_wallet_delivery, google_wallet_delivery


def _create_advanced_initial_wallet_member(db):
    from app.models import AdminUser, CardBatch
    from app.services.annual_memberships import as_rome_datetime, sync_annual_membership_term
    from app.services.card_allocation import allocate_next_card
    from app.services.card_year_settings import update_card_year_settings
    from app.services.member_membership import apply_membership_defaults

    suffix = uuid.uuid4().hex
    source_year = as_rome_datetime().year
    org = Organization(name="Synthetic Golden Age annuality", slug=f"wallet-advanced-{suffix}", is_active=True)
    db.add(org)
    db.flush()
    batch = CardBatch(org_id=org.id, year=source_year, start_no=32129, end_no=32428,
                      next_no=32129, is_enabled=True)
    db.add(batch)
    db.flush()
    actor = db.query(AdminUser).filter_by(email="admin@assonam.it").one()
    update_card_year_settings(db, org_id=org.id, actor_admin_id=actor.id,
                             changes={"batch_id": batch.id, "batch_next_year": True})
    allocation = allocate_next_card(db, org.id, source_year)
    member = Member(org_id=org.id, first_name="Annualita", last_name="Anticipata",
                    email=f"wallet-advanced-{suffix}@example.test", status=MemberStatus.ACTIVE,
                    card_no=allocation.card_no, card_year=allocation.year, batch_id=allocation.batch_id,
                    numbering_scope_id=allocation.numbering_scope_id, joined_at=utcnow_naive())
    apply_membership_defaults(member=member, org=org, membership_type="annual", reference_time=member.joined_at)
    db.add(member)
    db.flush()
    term = sync_annual_membership_term(db, member, source="membership_payment")
    db.commit()
    assert batch.year == source_year and member.card_year == source_year + 1
    assert term.status == "active"
    return member


def _assert_advanced_wallet_payload(payload, member):
    from app.services.annual_memberships import annual_membership_expiry_datetime
    from app.services.card_verification import parse_card_verification_token

    year = member.card_year
    modules = {item["id"]: item for item in payload["textModulesData"]}
    assert modules["membership"]["body"] == f"N. {member.card_no} · {year} · Annuale"
    assert f"01/01/{year + 1}" in modules["validity"]["body"]
    assert payload["state"] == "ACTIVE"
    end = datetime.fromisoformat(payload["validTimeInterval"]["end"]["date"].replace("Z", "+00:00"))
    assert end == annual_membership_expiry_datetime(year)
    proof = parse_card_verification_token(payload["barcode"]["value"].rsplit("/", 1)[-1])
    assert proof["card_year"] == year and proof["card_number"] == member.card_no


@pytest.fixture
def db():
    session = SessionLocal()
    yield session
    session.close()


def _create_active_member(db, *, slug_prefix: str = "wallet-test") -> Member:
    suffix = uuid.uuid4().hex[:8]
    org = Organization(
        name=f"Wallet Test Org {suffix}",
        slug=f"{slug_prefix}-{suffix}",
        is_active=True,
        privacy_version="v1",
    )
    db.add(org)
    db.commit()
    db.refresh(org)

    member = Member(
        org_id=org.id,
        first_name="Wallet",
        last_name="Member",
        email=f"wallet.member.{suffix}@example.com",
        password_hash=get_password_hash("TestPass123!"),
        status=MemberStatus.ACTIVE,
        card_no=8100 + int(suffix[:2], 16),
        card_year=utcnow_naive().year,
        joined_at=utcnow_naive(),
        signup_ip="127.0.0.1",
        signup_user_agent="pytest",
    )
    db.add(member)
    db.commit()
    db.refresh(member)
    return member


def _force_public_wallet_urls(monkeypatch):
    import app.services.google_wallet as wallet_service

    monkeypatch.setattr(wallet_service, "_build_backend_base_url", lambda: "https://assonam.test")
    monkeypatch.setattr(wallet_service, "_build_frontend_base_url", lambda: "https://assonam.test")


def test_google_wallet_loader_prefers_file_over_b64(monkeypatch, tmp_path):
    file_info = {
        "type": "service_account",
        "client_email": "file@example.iam.gserviceaccount.com",
        "private_key": "-----BEGIN PRIVATE KEY-----\\nFILE\\n-----END PRIVATE KEY-----\\n",
        "token_uri": "https://oauth2.googleapis.com/token",
    }
    b64_info = {
        "type": "service_account",
        "client_email": "b64@example.iam.gserviceaccount.com",
        "private_key": "-----BEGIN PRIVATE KEY-----\\nB64\\n-----END PRIVATE KEY-----\\n",
        "token_uri": "https://oauth2.googleapis.com/token",
    }
    json_path = tmp_path / "google-wallet-sa.json"
    json_path.write_text(json.dumps(file_info), encoding="utf-8")

    monkeypatch.setenv("GOOGLE_APPLICATION_CREDENTIALS", str(json_path))
    monkeypatch.setenv(
        "GOOGLE_WALLET_SA_B64",
        base64.b64encode(json.dumps(b64_info).encode("utf-8")).decode("ascii"),
    )
    monkeypatch.setattr(settings, "GOOGLE_APPLICATION_CREDENTIALS", "", raising=False)
    monkeypatch.setattr(settings, "GOOGLE_WALLET_SA_B64", "", raising=False)

    loaded = load_google_wallet_service_account_info()
    assert loaded["client_email"] == file_info["client_email"]


def test_google_wallet_loader_uses_b64_fallback(monkeypatch):
    info = {
        "type": "service_account",
        "client_email": "fallback@example.iam.gserviceaccount.com",
        "private_key": "-----BEGIN PRIVATE KEY-----\\nB64\\n-----END PRIVATE KEY-----\\n",
        "token_uri": "https://oauth2.googleapis.com/token",
    }
    monkeypatch.delenv("GOOGLE_APPLICATION_CREDENTIALS", raising=False)
    monkeypatch.setenv(
        "GOOGLE_WALLET_SA_B64",
        base64.b64encode(json.dumps(info).encode("utf-8")).decode("ascii"),
    )
    monkeypatch.setattr(settings, "GOOGLE_APPLICATION_CREDENTIALS", "", raising=False)
    monkeypatch.setattr(settings, "GOOGLE_WALLET_SA_B64", "", raising=False)

    loaded = load_google_wallet_service_account_info()
    assert loaded["client_email"] == info["client_email"]


def test_member_wallet_google_save_link_without_credentials_returns_500(client, db, monkeypatch):
    member = _create_active_member(db, slug_prefix="wallet-no-creds")

    monkeypatch.setenv("GOOGLE_WALLET_ISSUER_ID", "1234567890")
    monkeypatch.delenv("GOOGLE_APPLICATION_CREDENTIALS", raising=False)
    monkeypatch.delenv("GOOGLE_WALLET_SA_B64", raising=False)
    monkeypatch.setattr(settings, "GOOGLE_WALLET_ISSUER_ID", "", raising=False)
    monkeypatch.setattr(settings, "GOOGLE_APPLICATION_CREDENTIALS", "", raising=False)
    monkeypatch.setattr(settings, "GOOGLE_WALLET_SA_B64", "", raising=False)

    login_res = client.post("/api/auth/login", data={"email": member.email, "password": "TestPass123!"})
    assert login_res.status_code == 200

    res = client.post("/api/me/wallet/google/save-link")
    assert res.status_code == 500, res.text
    assert "Google Wallet al momento non è disponibile" in res.json()["detail"]

    db.refresh(member)
    assert member.google_wallet_last_error is not None


def test_member_cannot_save_card_from_inactive_association_to_google_wallet(client, db, monkeypatch):
    member = _create_active_member(db, slug_prefix="wallet-inactive")
    assert client.post(
        "/api/auth/login", data={"email": member.email, "password": "TestPass123!"}
    ).status_code == 200
    member.organization.is_active = False
    db.commit()
    monkeypatch.setattr(
        "app.services.google_wallet_delivery.generate_google_wallet_save_link_for_member",
        lambda candidate: pytest.fail("Inactive cards must not be sent to Google Wallet"),
    )

    response = client.post("/api/me/wallet/google/save-link")
    assert response.status_code == 409
    assert "inattiva" in response.json()["detail"].lower()
    cards = client.get("/api/member/cards").json()["items"]
    inactive_card = next(card for card in cards if card["id"] == member.id)
    assert inactive_card["card_status"] == "non_attiva"
    assert inactive_card["can_select"] is False


def test_member_wallet_google_save_link_returns_url_with_mock(client, db, monkeypatch):
    member = _create_active_member(db, slug_prefix="wallet-mock")

    def _fake_generate(_member):
        return GoogleWalletSaveLinkResult(
            url="https://pay.google.com/gp/v/save/mock-token",
            class_id="issuer.assonam_membership_generic_v1",
            object_id=f"issuer.{_member.id}.{_member.card_year}",
        )

    monkeypatch.setattr(google_wallet_delivery, "generate_google_wallet_save_link_for_member", _fake_generate)

    login_res = client.post("/api/auth/login", data={"email": member.email, "password": "TestPass123!"})
    assert login_res.status_code == 200

    res = client.post("/api/me/wallet/google/save-link")
    assert res.status_code == 200, res.text
    payload = res.json()

    assert payload["url"].startswith("https://pay.google.com/gp/v/save/")
    assert payload["classId"] == "issuer.assonam_membership_generic_v1"
    assert "objectId" in payload

    db.refresh(member)
    assert member.google_wallet_class_id == payload["classId"]
    assert member.google_wallet_object_id == payload["objectId"]
    assert member.google_wallet_last_error is None
    assert member.google_wallet_last_synced_at is not None
    assert member.google_wallet_added_at is not None


def test_email_handoff_redirects_without_login_and_rejects_non_wallet_tokens(client, db, monkeypatch):
    member = _create_active_member(db, slug_prefix="wallet-email")
    client.cookies.clear()
    generated = []
    provider_url = "https://pay.google.com/gp/v/save/mock-token"

    def generate(snapshot):
        generated.append(snapshot.id)
        return GoogleWalletSaveLinkResult(provider_url, "issuer.class", f"issuer.member.{snapshot.id}")

    monkeypatch.setattr(google_wallet_delivery, "generate_google_wallet_save_link_for_member", generate)
    monkeypatch.setattr(apple_wallet_delivery, "apple_wallet_available", lambda: True)
    email_path = google_wallet_delivery.google_wallet_email_url(member)
    qr_token = apple_wallet_delivery.apple_wallet_member_qr_token(member)
    apple_path = apple_wallet_delivery.apple_wallet_download_url(member, for_email=True)
    assert email_path and apple_path
    head = client.head(email_path, follow_redirects=False)
    assert head.status_code == 200 and not head.content
    assert client.get(f"/api/cards/{qr_token}/wallet/google", follow_redirects=False).status_code == 404
    assert client.get(apple_path.replace("/wallet/apple", "/wallet/google"), follow_redirects=False).status_code == 404
    assert client.get(email_path.replace("/wallet/google", "x/wallet/google"), follow_redirects=False).status_code == 404
    assert generated == []

    response = client.get(email_path, follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == provider_url
    assert response.headers["Cache-Control"] == "no-store"
    assert response.headers["Referrer-Policy"] == "no-referrer"
    assert "set-cookie" not in response.headers
    assert generated == [member.id]

    with monkeypatch.context() as expired:
        expired.setattr(google_wallet_delivery, "_EMAIL_MAX_AGE", -1)
        assert client.get(email_path, follow_redirects=False).status_code == 410
    member.card_no += 1
    db.commit()
    assert client.get(email_path, follow_redirects=False).status_code == 404


@pytest.mark.parametrize("confirmation", [None, datetime(2026, 1, 1)])
def test_email_handoff_only_signs_locally_when_provider_pass_is_current(client, db, monkeypatch, confirmation):
    from app.services.google_wallet_sync import snapshot_wallet_member

    member = _create_active_member(db, slug_prefix="wallet-email-current")
    monkeypatch.setenv("GOOGLE_WALLET_ISSUER_ID", "1234567890")
    snapshot = snapshot_wallet_member(db, member)
    class_id, object_id = snapshot._prepared_wallet_identity
    payload = _build_generic_object_payload(member=snapshot, class_id=class_id, object_id=object_id)
    record = GoogleWalletPass(
        member_id=member.id, org_id=member.org_id, class_id=class_id, object_id=object_id,
        desired_revision=2, synced_revision=2, payload_json=payload, last_synced_at=utcnow_naive(),
        next_check_at=utcnow_naive() + timedelta(days=1),
    )
    db.add(record)
    db.commit()
    monkeypatch.setattr(google_wallet_delivery, "load_google_wallet_service_account_info", lambda: {"synthetic": True})
    provider_url = "https://pay.google.com/gp/v/save/mock-token"
    monkeypatch.setattr(google_wallet_delivery, "build_google_wallet_save_link", lambda **kwargs: provider_url)
    provisions = []

    def provision(candidate):
        provisions.append(candidate.id)
        return GoogleWalletSaveLinkResult(provider_url, class_id, object_id)

    monkeypatch.setattr(google_wallet_delivery, "generate_google_wallet_save_link_for_member", provision)
    client.cookies.clear()
    email_path = google_wallet_delivery.google_wallet_email_url(member)
    response = client.get(email_path, follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == provider_url
    assert provisions == []

    # A provider 404 or a stale object must follow the regular provisioning path.
    record.last_synced_at = confirmation
    db.commit()
    assert client.get(email_path, follow_redirects=False).status_code == 303
    assert provisions == [member.id]


def test_google_wallet_object_create_409_is_handled_idempotently(db, monkeypatch):
    member = _create_active_member(db, slug_prefix="wallet-409")

    class _Resp:
        def __init__(self, status_code: int, text: str = ""):
            self.status_code = status_code
            self.text = text

    calls: list[tuple[str, str]] = []
    responses = iter(
        [
            _Resp(404, "not found"),   # GET object
            _Resp(409, "already exists"),  # POST create (race)
            _Resp(200, "{}"),  # PATCH after conflict
        ]
    )

    import app.services.google_wallet as wallet_service

    def _fake_wallet_request(*, method, path, access_token, payload=None):
        calls.append((method, path))
        return next(responses)

    monkeypatch.setattr(wallet_service, "_wallet_request", _fake_wallet_request)
    monkeypatch.setattr(
        wallet_service,
        "_build_generic_object_payload",
        lambda **kwargs: {"id": kwargs["object_id"], "classId": kwargs["class_id"]},
    )

    payload = ensure_google_wallet_generic_object(
        member=member,
        class_id="issuer.assonam_membership_v1",
        object_id=f"issuer.test.{member.id}.{member.card_year}",
        access_token="fake-token",
    )

    assert payload["classId"] == "issuer.assonam_membership_v1"
    assert any(method == "PATCH" for method, _ in calls)


def test_google_wallet_object_payload_applies_org_branding(db, monkeypatch):
    member = _create_active_member(db, slug_prefix="wallet-branding-custom")
    org = member.organization
    assert org is not None
    org.wallet_bg_color = "#123ABC"
    org.wallet_logo_url = "https://cdn.example.com/wallet/logo.png"
    org.wallet_hero_image_url = "https://cdn.example.com/wallet/hero.png"
    org.wallet_title_override = "Golden Age Club"
    org.wallet_is_test_prefix = False
    db.commit()

    _force_public_wallet_urls(monkeypatch)
    monkeypatch.setattr(settings, "WALLET_DEMO_MODE", False, raising=False)

    payload = _build_generic_object_payload(
        member=member,
        class_id="issuer.assonam_membership_v1",
        object_id=f"issuer.branding.{member.id}.{member.card_year}",
    )

    assert payload["hexBackgroundColor"] == "#123ABC"
    assert payload["cardTitle"]["defaultValue"]["value"] == "Golden Age Club"
    assert payload["genericType"] == "GENERIC_OTHER"
    assert payload["subheader"]["defaultValue"]["value"] == org.name
    assert payload["logo"]["sourceUri"]["uri"] == "https://cdn.example.com/wallet/logo.png"
    assert payload["heroImage"]["sourceUri"]["uri"] == "https://cdn.example.com/wallet/hero.png"
    assert [item["id"] for item in payload["textModulesData"]] == ["membership", "validity"]
    assert any(item["id"] == "validity" for item in payload["textModulesData"])


def test_google_wallet_object_payload_uses_assonam_fallback_without_org_branding(db, monkeypatch):
    member = _create_active_member(db, slug_prefix="wallet-branding-fallback")
    _force_public_wallet_urls(monkeypatch)
    monkeypatch.setattr(settings, "WALLET_DEMO_MODE", False, raising=False)

    payload = _build_generic_object_payload(
        member=member,
        class_id="issuer.assonam_membership_v1",
        object_id=f"issuer.fallback.{member.id}.{member.card_year}",
    )

    assert payload["hexBackgroundColor"] == "#0B3C75"
    assert payload["cardTitle"]["defaultValue"]["value"] == member.organization.name
    assert "/legacy-logo/" in payload["logo"]["sourceUri"]["uri"]
    assert payload["heroImage"]["sourceUri"]["uri"].endswith(
        "/static/wallet-heroes/assonam-default-hero.png"
    )


@pytest.mark.parametrize("namespace", ["digital", "paper_exception"])
def test_google_wallet_barcode_and_verify_action_share_a_compact_card_url(db, monkeypatch, namespace):
    from app.services.card_verification import build_card_verification_token, parse_card_verification_token

    _force_public_wallet_urls(monkeypatch)
    member = _create_active_member(db)
    member.card_namespace = namespace
    fields = {
        "member_id": member.id,
        "org_id": member.org_id,
        "card_number": member.card_no,
        "card_year": member.card_year,
        "card_namespace": namespace,
    }
    payload = _build_generic_object_payload(member=member, class_id="issuer.members", object_id="issuer.demo")
    barcode = payload["barcode"]
    assert barcode["type"] == "QR_CODE"
    assert barcode["value"].startswith("https://assonam.test/q/")
    assert payload["linksModuleData"]["uris"][0]["uri"] == barcode["value"]
    proof = parse_card_verification_token(barcode["value"].rsplit("/", 1)[-1])
    assert proof is not None
    assert {"card_namespace": "digital", **proof} == fields
    legacy_url = f"https://assonam.test/api/cards/verify/{build_card_verification_token(**fields)}"
    assert len(barcode["value"]) < len(legacy_url)


def test_google_wallet_uses_issued_2027_design_and_reacts_to_club_design(db, monkeypatch, oro_diagonale_clock):
    from app.services.card_design import ORO_DIAGONALE_2027
    from app.services.card_verification import parse_card_verification_token
    from app.services.google_wallet_sync import snapshot_wallet_member

    _force_public_wallet_urls(monkeypatch)
    member = _create_active_member(db)
    member.card_year = 2027
    member.card_design_variant = ORO_DIAGONALE_2027
    db.commit()
    options = dict(class_id="issuer.members", object_id="issuer.demo")
    oro_diagonale_clock("2026-12-31T22:59:59+00:00")
    before_launch = _build_generic_object_payload(member=snapshot_wallet_member(db, member), **options)
    assert before_launch["hexBackgroundColor"] == "#0B3C75"
    assert "/legacy-logo/" in before_launch["logo"]["sourceUri"]["uri"]

    oro_diagonale_clock("2026-12-31T23:00:00+00:00")
    standard = _build_generic_object_payload(member=snapshot_wallet_member(db, member), **options)
    assert standard["barcode"] == before_launch["barcode"]
    assert standard["hexBackgroundColor"] == "#102635"
    assert standard["logo"] is None
    hero_uri = standard["heroImage"]["sourceUri"]["uri"]
    assert "/connessioni-hero/" in hero_uri
    version = hero_uri.rsplit("/", 1)[-1].removesuffix(".png")
    with Image.open(BytesIO(render_google_wallet_artwork(member.organization, "connessioni-hero", version))) as artwork:
        assert artwork.size == (1032, 812)
    assert standard["header"]["defaultValue"]["value"] == "Wallet Member"
    assert standard["cardTitle"]["defaultValue"]["value"] == member.organization.name
    assert standard["barcode"]["alternateText"] == f"Tessera n. {member.card_no} · 2027"
    proof = parse_card_verification_token(standard["barcode"]["value"].rsplit("/", 1)[-1])
    assert (proof["card_year"], proof["card_number"]) == (2027, member.card_no)

    member.organization.wallet_hero_image_url = "https://assets.example.test/custom-opening.png"
    dedicated_hero = _build_generic_object_payload(member=member, **options)
    assert dedicated_hero["logo"]["sourceUri"]["uri"].endswith("/logo-transparent.png")
    assert dedicated_hero["heroImage"]["sourceUri"]["uri"] == member.organization.wallet_hero_image_url
    member.organization.wallet_hero_image_url = None

    member.card_design_variant = None
    historical_2027 = _build_generic_object_payload(member=member, **options)
    assert historical_2027["hexBackgroundColor"] == standard["hexBackgroundColor"]
    assert historical_2027["heroImage"] == standard["heroImage"]

    member.card_design_variant = ORO_DIAGONALE_2027
    member.organization.card_style_json = '{"primary_color":"#245A74","surface_pattern":"none"}'
    db.commit()
    custom = _build_generic_object_payload(member=snapshot_wallet_member(db, member), **options)
    assert custom["hexBackgroundColor"] == "#245A74"
    assert "/custom-hero/" in custom["heroImage"]["sourceUri"]["uri"]
    assert custom["barcode"] == standard["barcode"]


def test_wallet_admin_preview_and_google_asset_reset_use_the_inherited_design(client, db, oro_diagonale_clock):
    from datetime import timedelta

    from app.models import AdminRole, AdminUser, OrgAdminToken
    from app.utils import hash_token

    member = _create_active_member(db)
    org = member.organization
    org.wallet_bg_color = "#123456"
    org.wallet_logo_url = "https://cdn.example.com/wallet/logo.png"
    org.wallet_hero_image_url = "https://cdn.example.com/wallet/hero.png"
    admin = AdminUser(email=f"wallet-admin-{uuid.uuid4().hex}@example.test",
                      role=AdminRole.ORG_ADMIN, org_id=org.id)
    db.add(admin)
    db.flush()
    token = uuid.uuid4().hex
    db.add(OrgAdminToken(
        admin_id=admin.id, token_hash=hash_token(token),
        expires_at=utcnow_naive() + timedelta(minutes=5),
    ))
    db.commit()
    response = client.get("/api/org-admin/auth/verify", params={"token": token}, follow_redirects=False)
    assert response.status_code == 302
    route = "/api/org-admin/organization"
    details = client.get(route).json()
    preview = details["wallet_branding_preview"]
    assert preview["source"] == "connessioni-2027"
    assert preview["google"]["background_color"] == preview["apple"]["background_color"] == "#102635"
    assert preview["google"]["logo_url"] is None
    assert details["wallet_effective_bg_color"] == "#123456"
    assert details["wallet_effective_logo_url"] == org.wallet_logo_url

    response = client.patch(route, json={"clear_wallet_logo": True, "clear_wallet_hero_image": True})
    assert response.status_code == 200
    details = response.json()["organization"]
    assert details["wallet_logo_url"] is None and details["wallet_hero_image_url"] is None
    assert details["wallet_effective_logo_url"] == preview["google"]["logo_url"]
    assert details["wallet_effective_hero_image_url"] == preview["google"]["hero_image_url"]


@pytest.mark.parametrize("slug", ["oasi-2", "golden-age-club"])
def test_google_wallet_object_payload_uses_oasi2_branding_fallback(db, monkeypatch, slug):
    member = _create_active_member(db, slug_prefix="wallet-branding-oasi2")
    org = member.organization
    assert org is not None
    org.slug = slug
    org.wallet_bg_color = None
    org.wallet_logo_url = None
    org.wallet_hero_image_url = None
    org.wallet_title_override = None

    _force_public_wallet_urls(monkeypatch)
    monkeypatch.setattr(settings, "WALLET_DEMO_MODE", False, raising=False)

    payload = _build_generic_object_payload(
        member=member,
        class_id="issuer.assonam_membership_v1",
        object_id=f"issuer.oasi2.{member.id}.{member.card_year}",
    )

    assert payload["hexBackgroundColor"] == "#3A0015"
    assert payload["cardTitle"]["defaultValue"]["value"] == "Golden Age Club - Speakeasy"
    assert payload["logo"]["sourceUri"]["uri"].endswith("/static/card-logos/golden-age-wallet-20260921.png")
    assert payload["heroImage"]["sourceUri"]["uri"].endswith("/static/wallet-heroes/golden-age-20260921.png")


@pytest.mark.parametrize("remote_exists", [False, True])
def test_advanced_initial_card_save_link_and_create_or_update_use_issued_year(client, db, monkeypatch, remote_exists):
    import app.services.google_wallet as wallet_service
    from app.services.google_wallet_sync import snapshot_wallet_member

    monkeypatch.setenv("GOOGLE_WALLET_ISSUER_ID", "1234567890")
    _force_public_wallet_urls(monkeypatch)
    member = _create_advanced_initial_wallet_member(db)
    snapshot = snapshot_wallet_member(db, member)
    calls = []
    signed_payloads = []
    monkeypatch.setattr(wallet_service, "load_google_wallet_service_account_info", lambda: {"synthetic": True})
    monkeypatch.setattr(wallet_service, "_get_google_wallet_access_token", lambda _: "synthetic-token")
    monkeypatch.setattr(wallet_service, "ensure_google_wallet_generic_class", lambda **_: None)

    class Response:
        status_code = 200 if remote_exists else 404
        text = "synthetic"

    def provider(**values):
        calls.append(values)
        response = Response()
        if values["method"] != "GET":
            response.status_code = 200 if remote_exists else 201
        return response

    def sign(**values):
        signed_payloads.append((values["object_id"], values["class_id"]))
        return "https://pay.google.com/gp/v/save/synthetic"

    monkeypatch.setattr(wallet_service, "_wallet_request", provider)
    monkeypatch.setattr(wallet_service, "build_google_wallet_save_link", sign)
    result = wallet_service.generate_google_wallet_save_link_for_member(snapshot)
    assert result.object_id.endswith(f".{member.card_year}")
    assert result.url.endswith("/synthetic")
    assert [call["method"] for call in calls] == ["GET", "PATCH" if remote_exists else "POST"]
    provisioned = calls[-1]["payload"]
    assert signed_payloads == [(provisioned["id"], provisioned["classId"])]
    _assert_advanced_wallet_payload(calls[-1]["payload"], member)


def test_google_wallet_save_jwt_only_references_the_provisioned_object(monkeypatch):
    import jwt
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from app.services.google_wallet import build_google_wallet_save_link

    _force_public_wallet_urls(monkeypatch)
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    key_pem = key.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
    ).decode()
    service_account = {
        "client_email": "wallet@example.test",
        "private_key": key_pem,
        "private_key_id": "sample-key",
    }
    object_id = "1234567890.org.1234.2027"
    class_id = "1234567890.assonam_membership_v1"
    link = build_google_wallet_save_link(
        service_account_info=service_account, object_id=object_id, class_id=class_id,
    )
    assert link.startswith("https://pay.google.com/gp/v/save/")
    token = link.rsplit("/", 1)[-1]
    assert len(token) < 1800
    claims = jwt.decode(token, key.public_key(), algorithms=["RS256"], audience="google")
    assert claims["payload"] == {"genericObjects": [{"id": object_id, "classId": class_id}]}
    assert claims["typ"] == "savetowallet"
