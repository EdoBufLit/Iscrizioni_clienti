from datetime import datetime
from io import BytesIO
from types import SimpleNamespace
from uuid import uuid4

from PIL import Image
import pytest
from starlette.requests import Request

from app.db import SessionLocal
from app.models import AnnualMembershipTerm, CardBatch, Member, Organization
from app.routes.member import _serialize_member_profile
from app.services.card_connessioni import CONNESSIONI_CARD_SIZE
from app.services.card_design import CONNESSIONI_2027, ORO_DIAGONALE_2027, resolve_card_design_variant, standard_card_design_variant
from app.services.card_verification import build_card_verification_token
from app.services import integration_issuer


@pytest.mark.parametrize(
    "customization",
    [
        {"card_style_json": '{"primary_color":"#104040"}'},
        {"card_logo_url": "/uploads/org/1/wallet/logo.png"},
        {"slug": "golden-age-club"},
        {"slug": "oasi-2"},
    ],
)
def test_customized_organizations_keep_their_design(customization, oro_diagonale_clock):
    org = SimpleNamespace(**({"slug": "test", "card_style_json": None, "card_logo_url": None} | customization))
    assert standard_card_design_variant(org, 2027) is None
    stamped_card = SimpleNamespace(card_year=2027, card_design_variant=ORO_DIAGONALE_2027)
    assert resolve_card_design_variant(stamped_card, org) is None


def test_existing_and_new_2027_cards_use_the_approved_design_from_launch(client, monkeypatch, oro_diagonale_clock):
    class IssuanceClock(datetime):
        @classmethod
        def utcnow(cls):
            return datetime(2027, 1, 6, 12)


    monkeypatch.setattr(integration_issuer, "utcnow_naive", IssuanceClock.utcnow)
    with SessionLocal() as db:
        suffix = uuid4().hex
        organization = Organization(name="Circolo Culturale San Lorenzo", slug=f"standard-card-{suffix}", is_active=True)
        db.add(organization)
        db.flush()
        db.add(CardBatch(
            org_id=organization.id, year=2027, start_no=27314, end_no=27325, next_no=27315, is_enabled=True,
        ))
        existing = Member(
            org_id=organization.id, email=f"existing-{suffix}@example.test",
            first_name="Socio", last_name="Storico", card_no=27314, card_year=2027,
            status="active", membership_type="annual", joined_at=datetime(2026, 11, 25),
        )
        db.add(existing)
        db.commit()
        historical_token = build_card_verification_token(existing.id, organization.id, 27314, 2027)

        oro_diagonale_clock("2026-12-31T22:59:59+00:00")
        result = integration_issuer.issue_member_from_integration(db, integration_issuer.IssueMemberCommand(
            org_id=organization.id, external_customer_id=f"new-{suffix}", email=f"new-{suffix}@example.test",
            first_name="Giulia", last_name="Bianchi", send_email=False,
        ))
        issued = db.get(Member, result.member_id)
        term = db.query(AnnualMembershipTerm).filter_by(member_id=issued.id, membership_year=2027).one()
        assert issued.card_year == term.card_year == 2027
        assert issued.card_design_variant == term.card_design_variant == CONNESSIONI_2027
        assert db.get(Member, existing.id).card_design_variant is None

        request = Request({"type": "http", "scheme": "https", "server": ("example.test", 443), "headers": []})
        new_path = f"/api/cards/{result.card_verification_token}"
        assert standard_card_design_variant(organization, 2027) is None
        assert _serialize_member_profile(request, issued)["card_design_variant"] is None
        before_launch = client.get(new_path + "/image.png")
        with Image.open(BytesIO(before_launch.content)) as image:
            assert image.size == (856, 540)
        assert new_path + "/image.png" not in client.get(new_path + "/download").text

        oro_diagonale_clock("2026-12-31T23:00:00+00:00")
        assert standard_card_design_variant(organization, 2027) == CONNESSIONI_2027
        profile = _serialize_member_profile(request, issued)
        assert profile["card_design_variant"] == profile["card"]["card_design_variant"] == CONNESSIONI_2027
        assert _serialize_member_profile(request, existing)["card_design_variant"] == CONNESSIONI_2027
        assert resolve_card_design_variant(SimpleNamespace(card_year=2026, card_design_variant=ORO_DIAGONALE_2027), organization) is None

        old_path = f"/api/cards/{historical_token}"
        new_front = client.get(new_path + "/image.png")
        old_front = client.get(old_path + "/image.png")
        assert new_front.status_code == old_front.status_code == 200
        with Image.open(BytesIO(new_front.content)) as image:
            assert image.size == CONNESSIONI_CARD_SIZE
        with Image.open(BytesIO(old_front.content)) as image:
            assert image.size == CONNESSIONI_CARD_SIZE
        assert new_path + "/image.png" in client.get(new_path + "/download").text
        assert old_path + "/image.png" in client.get(old_path + "/download").text

        organization.card_style_json = '{"primary_color":"#104040"}'
        db.commit()
        assert _serialize_member_profile(request, issued)["card_design_variant"] is None
        custom_front = client.get(new_path + "/image.png")
        with Image.open(BytesIO(custom_front.content)) as image:
            assert image.size == (856, 540)
