import hashlib
import io
import json
import shutil
import subprocess
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zipfile import ZipFile

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization.pkcs7 import load_der_pkcs7_certificates
from cryptography.x509.oid import NameOID, ObjectIdentifier
from PIL import Image, ImageChops

from app.config import settings
from app.models import AnnualMembershipTerm, Member, Organization
from app.services import apple_wallet
from app.services.card_design import ORO_DIAGONALE_2027
from app.services.card_verification import (
    build_card_verification_token,
    build_wallet_verification_url,
    parse_card_verification_token,
)
from app.services.wallet_oro_artwork import render_oro_wallet_artwork

_PASS_TYPE = "pass.it.assonam.tessere"
_TEAM_ID = "7XP2552ZN7"
_CARD = {"member_id": 45, "org_id": 15, "card_year": 2027, "card_number": 7350}


def _named(name: str) -> x509.Name:
    return x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, name)])


def _make_certificate(
    *,
    subject,
    public_key,
    issuer,
    issuer_key,
    starts_at,
    expires_at,
    ca,
    pass_type=False,
):
    builder = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(public_key)
        .serial_number(x509.random_serial_number())
        .not_valid_before(starts_at)
        .not_valid_after(expires_at)
        .add_extension(x509.BasicConstraints(ca=ca, path_length=None), critical=True)
    )
    if pass_type:
        builder = builder.add_extension(
            x509.UnrecognizedExtension(ObjectIdentifier("1.2.840.113635.100.6.1.16"), b"\x05\x00"),
            critical=False,
        )
    return builder.sign(issuer_key, hashes.SHA256())


@pytest.fixture(scope="module")
def signing_chain():
    now = datetime.now(timezone.utc)
    starts = now - timedelta(days=10)
    expires = now + timedelta(days=10)
    root_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    root_name = _named("Test root")
    root = _make_certificate(
        subject=root_name,
        public_key=root_key.public_key(),
        issuer=root_name,
        issuer_key=root_key,
        starts_at=starts,
        expires_at=expires,
        ca=True,
    )
    intermediate_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    intermediate_name = _named("Test signing intermediate")
    intermediate = _make_certificate(
        subject=intermediate_name,
        public_key=intermediate_key.public_key(),
        issuer=root.subject,
        issuer_key=root_key,
        starts_at=starts,
        expires_at=expires,
        ca=True,
    )
    leaf_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    leaf_name = x509.Name(
        [
            x509.NameAttribute(NameOID.USER_ID, _PASS_TYPE),
            x509.NameAttribute(NameOID.COMMON_NAME, f"Pass Type ID: {_PASS_TYPE}"),
            x509.NameAttribute(NameOID.ORGANIZATIONAL_UNIT_NAME, _TEAM_ID),
        ]
    )

    def leaf(*, expires_at=expires, issuer_key=intermediate_key, pass_type=True):
        return _make_certificate(
            subject=leaf_name,
            public_key=leaf_key.public_key(),
            issuer=intermediate.subject,
            issuer_key=issuer_key,
            starts_at=starts,
            expires_at=expires_at,
            ca=False,
            pass_type=pass_type,
        )

    return root, intermediate, leaf, leaf_key, root_key


@pytest.fixture
def signing_config(tmp_path, monkeypatch, signing_chain):
    root, intermediate, leaf, leaf_key, _ = signing_chain
    pass_cert = tmp_path / "pass.pem"
    pass_key = tmp_path / "private.key"
    intermediate_file = tmp_path / "wwdr.pem"
    root_file = tmp_path / "root.pem"
    pass_cert.write_bytes(leaf().public_bytes(serialization.Encoding.PEM))
    pass_key.write_bytes(
        leaf_key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.TraditionalOpenSSL,
            serialization.NoEncryption(),
        )
    )
    intermediate_file.write_bytes(intermediate.public_bytes(serialization.Encoding.PEM))
    root_file.write_bytes(root.public_bytes(serialization.Encoding.PEM))
    for name, value in {
        "APPLE_WALLET_ENABLED": True,
        "APPLE_PASS_TYPE_ID": _PASS_TYPE,
        "APPLE_TEAM_ID": _TEAM_ID,
        "APPLE_ORGANIZATION_NAME": "ASSO.N.A.M.",
        "APPLE_PASS_CERT_PATH": str(pass_cert),
        "APPLE_PASS_KEY_PATH": str(pass_key),
        "APPLE_WWDR_CERT_PATH": str(intermediate_file),
        "UPLOAD_DIR": str(tmp_path / "uploads"),
    }.items():
        monkeypatch.setattr(settings, name, value)
    monkeypatch.setattr(
        apple_wallet, "_WWDR_G4_FINGERPRINT", intermediate.fingerprint(hashes.SHA256()).hex()
    )
    return root_file


@pytest.fixture
def member():
    return Member(
        id=_CARD["member_id"],
        org_id=_CARD["org_id"],
        organization=Organization(
            id=_CARD["org_id"],
            slug="circolo-delle-arti",
            name="Circolo delle Arti",
            apple_wallet_title="Tessera del Circolo",
            apple_wallet_background_color="#F5E9DC",
            apple_wallet_foreground_color="#123456",
        ),
        first_name="Nicolò",
        last_name="D'Amico",
        email="private@example.test",
        card_no=_CARD["card_number"],
        card_year=_CARD["card_year"],
    )


def _pass(member, **changes) -> bytes:
    payload = changes.get("payload", _CARD)
    token = build_card_verification_token(
        member_id=payload["member_id"],
        org_id=payload["org_id"],
        card_number=payload["card_number"],
        card_year=payload["card_year"],
        card_namespace=payload.get("card_namespace", "digital"),
    )
    options = {
        "member": member,
        "payload": payload,
        "verification_url": f"https://cards.example.test/api/cards/verify/{token}",
        "issued_at": date(2026, 12, 12),
        "valid_until": datetime(2028, 1, 1, 22, 59, 59, tzinfo=timezone.utc),
        "membership_type": "annual",
    }
    return apple_wallet.build_apple_wallet_pass(**{**options, **changes})


def test_pass_has_current_metadata_artwork_manifest_and_verifiable_qr(signing_config, member):
    logo_file = Path(settings.UPLOAD_DIR) / "org" / str(member.org_id) / "wallet" / "club.png"
    logo_file.parent.mkdir(parents=True)
    Image.new("RGB", (95, 31), (191, 8, 27)).save(logo_file)
    member.organization.logo_path = f"org/{member.org_id}/wallet/club.png"

    assert apple_wallet.apple_wallet_available()
    with ZipFile(io.BytesIO(_pass(member))) as archive:
        assert archive.testzip() is None
        assets = {
            f"{asset}{suffix}.png"
            for asset in ("logo", "icon")
            for suffix in ("", "@2x", "@3x")
        }
        assert set(archive.namelist()) == assets | {"pass.json", "manifest.json", "signature"}
        manifest = json.loads(archive.read("manifest.json"))
        for filename, digest in manifest.items():
            assert digest == hashlib.sha1(archive.read(filename), usedforsecurity=False).hexdigest()
        assert manifest.keys() == assets | {"pass.json"}
        for scale, suffix in enumerate(("", "@2x", "@3x"), start=1):
            with Image.open(io.BytesIO(archive.read(f"icon{suffix}.png"))) as icon:
                assert icon.size == (38 * scale, 38 * scale)
            with Image.open(io.BytesIO(archive.read(f"logo{suffix}.png"))) as logo:
                assert logo.size == (116 * scale, 50 * scale)
                assert logo.getpixel((84 * scale, 24 * scale)) == (191, 8, 27, 255)
        data = json.loads(archive.read("pass.json"))

    assert data["formatVersion"] == 1
    assert data["passTypeIdentifier"] == _PASS_TYPE
    assert data["teamIdentifier"] == _TEAM_ID
    assert data["serialNumber"] == apple_wallet.apple_wallet_serial(_CARD)
    assert data["organizationName"] == "ASSO.N.A.M."
    assert data["description"] == "Tessera del Circolo · Circolo delle Arti"
    assert data["logoText"] == "Tessera del Circolo"
    assert data["backgroundColor"] == "rgb(245, 233, 220)"
    assert data["foregroundColor"] == "rgb(18, 52, 86)"
    assert data["labelColor"] == "rgb(0, 0, 0)"
    assert data["expirationDate"] == "2028-01-01T23:59:59+01:00"
    assert data["sharingProhibited"] is True
    assert "posterGeneric" not in data
    assert "private@example.test" not in json.dumps(data)
    assert "voided" not in data and "webServiceURL" not in data and "authenticationToken" not in data
    assert data["generic"]["headerFields"][0]["value"] == "2027"
    assert data["generic"]["primaryFields"][0]["value"] == "Nicolò D'Amico"
    assert data["generic"]["secondaryFields"][0]["value"] == "Circolo delle Arti"
    auxiliary = {field["key"]: field["value"] for field in data["generic"]["auxiliaryFields"]}
    assert auxiliary == {"cardNumber": "7350", "expiration": "01/01/2028", "validity": "Attiva"}
    back = {field["key"]: field["value"] for field in data["generic"]["backFields"]}
    assert back["issuedAt"] == "12/12/2026"
    assert back["membershipType"] == "Annuale"
    barcode = data["barcodes"][0]
    assert barcode["format"] == "PKBarcodeFormatQR"
    assert parse_card_verification_token(barcode["message"].rsplit("/", 1)[-1]) == _CARD
    assert back["verification"] == barcode["message"]


@pytest.mark.parametrize("design_variant", [None, ORO_DIAGONALE_2027])
def test_detached_signature_verifies_with_openssl(
    signing_config, signing_chain, member, tmp_path, design_variant,
):
    openssl = shutil.which("openssl")
    if openssl is None:
        pytest.skip("OpenSSL command not installed")
    _, intermediate, leaf, _, _ = signing_chain
    member.card_design_variant = design_variant
    with ZipFile(io.BytesIO(_pass(member))) as archive:
        signature = archive.read("signature")
        manifest = archive.read("manifest.json")
    certificates = load_der_pkcs7_certificates(signature)
    assert intermediate in certificates
    assert len(certificates) == 2
    assert next(cert for cert in certificates if cert != intermediate).subject == leaf().subject

    signature_file = tmp_path / "signature"
    manifest_file = tmp_path / "manifest.json"
    signature_file.write_bytes(signature)
    manifest_file.write_bytes(manifest)
    verify = [
        openssl, "cms", "-verify", "-binary", "-inform", "DER",
        "-in", str(signature_file), "-content", str(manifest_file),
        "-CAfile", str(signing_config), "-purpose", "any",
    ]
    checked = subprocess.run(verify, capture_output=True, check=True, timeout=10)
    assert checked.stdout == manifest
    details = subprocess.run(
        [openssl, "cms", "-cmsout", "-print", "-inform", "DER", "-in", str(signature_file)],
        capture_output=True, check=True, timeout=10,
    )
    assert b"signingTime" in details.stdout
    manifest_file.write_bytes(manifest + b"\n")
    assert subprocess.run(verify, capture_output=True, timeout=10).returncode != 0


def _clear_apple_branding(organization):
    organization.apple_wallet_title = None
    organization.apple_wallet_background_color = None
    organization.apple_wallet_foreground_color = None
    organization.apple_wallet_label_color = None


def test_marked_oro_card_uses_native_poster_and_generic_with_clean_artwork(signing_config, member, oro_diagonale_clock):
    _clear_apple_branding(member.organization)
    member.card_design_variant = ORO_DIAGONALE_2027
    logo_file = Path(settings.UPLOAD_DIR) / "org" / str(member.org_id) / "club.svg"
    logo_file.parent.mkdir(parents=True)
    logo_file.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="160" height="32" viewBox="0 0 160 32">'
        '<rect width="160" height="32" fill="#1467B8"/><rect width="10" height="32" fill="#DA3120"/>'
        '<rect x="150" width="10" height="32" fill="#E0A211"/></svg>',
        encoding="utf-8",
    )
    member.organization.logo_path = f"org/{member.org_id}/club.svg"

    with ZipFile(io.BytesIO(_pass(member))) as archive:
        manifest = json.loads(archive.read("manifest.json"))
        assert len(manifest) == 16
        assert set(manifest) == set(archive.namelist()) - {"manifest.json", "signature"}
        for scale, suffix in enumerate(("", "@2x", "@3x"), start=1):
            with Image.open(io.BytesIO(archive.read(f"artwork{suffix}.png"))) as artwork:
                assert artwork.size == (358 * scale, 448 * scale)
            with Image.open(io.BytesIO(archive.read(f"thumbnail{suffix}.png"))) as thumbnail:
                assert thumbnail.size == (90 * scale, 90 * scale)
                assert thumbnail.getpixel((0, 0))[3] == 0
            for name, width, height in (("logo", 116, 50), ("primaryLogo", 126, 30)):
                with Image.open(io.BytesIO(archive.read(f"{name}{suffix}.png"))) as logo:
                    assert logo.size == (width * scale, height * scale)
                    left, top, right, bottom = logo.getbbox(alpha_only=True)
                    assert 0 < left < right < logo.width
                    assert 0 < top < bottom < logo.height
                    assert (right - left) / (bottom - top) == pytest.approx(5, rel=0.1)
                    colors = set(logo.getdata())
                    # Preserve detail at both sides of the very wide club logo.
                    assert (218, 49, 32, 255) in colors
                    assert (224, 162, 17, 255) in colors
        data = json.loads(archive.read("pass.json"))
        original_artwork = archive.read("artwork@3x.png")

    assert "logoText" not in data
    title = {"key": "passTitle", "label": "ANNO 2027", "value": "Tessera associativa"}
    assert data["generic"]["headerFields"] == [title]
    assert data["backgroundColor"] == "rgb(247, 236, 219)"
    assert data["foregroundColor"] == "rgb(52, 33, 25)"
    assert data["labelColor"] == "rgb(114, 67, 40)"
    assert data["generic"]["primaryFields"][0]["value"] == "Nicolò D'Amico"
    poster = data["posterGeneric"]
    assert poster["headerFields"] == [title]
    assert [field["value"] for field in poster["primaryFields"]] == ["Nicolò D'Amico", "Circolo delle Arti"]
    assert poster["footerFields"][0]["value"] == "7350"
    assert any(field["key"] == "membershipYear" and field["value"] == "2027" for field in poster["backFields"])
    assert any(field["key"] == "expiration" and field["value"] == "01/01/2028" for field in poster["backFields"])
    assert parse_card_verification_token(data["barcodes"][0]["message"].rsplit("/", 1)[-1]) == _CARD

    member.first_name = "Un altro nome"
    with ZipFile(io.BytesIO(_pass(member))) as archive:
        # A member profile change updates native fields while keeping the decorative asset identical.
        assert archive.read("artwork@3x.png") == original_artwork
        assert json.loads(archive.read("pass.json"))["posterGeneric"]["primaryFields"][0]["value"] == (
            "Un altro nome D'Amico"
        )


def test_verified_snapshot_controls_oro_eligibility(signing_config, member, oro_diagonale_clock):
    member.card_design_variant = ORO_DIAGONALE_2027
    snapshot = AnnualMembershipTerm(card_year=2027, card_namespace="digital")
    with ZipFile(io.BytesIO(_pass(member, snapshot=snapshot))) as archive:
        assert "posterGeneric" not in json.loads(archive.read("pass.json"))

    member.card_design_variant = None
    snapshot.card_design_variant = ORO_DIAGONALE_2027
    oro_diagonale_clock("2026-12-31T22:59:59+00:00")
    with ZipFile(io.BytesIO(_pass(member, snapshot=snapshot))) as archive:
        before_launch = json.loads(archive.read("pass.json"))
        assert "posterGeneric" not in before_launch
        assert "artwork.png" not in archive.namelist()

    oro_diagonale_clock("2026-12-31T23:00:00+00:00")
    with ZipFile(io.BytesIO(_pass(member, snapshot=snapshot))) as archive:
        released = json.loads(archive.read("pass.json"))
        assert "posterGeneric" in released
        assert released["serialNumber"] == before_launch["serialNumber"]
        assert released["barcodes"] == before_launch["barcodes"]


@pytest.mark.parametrize(
    "changes", [{"card_year": 2026}, {"card_namespace": "paper_exception"}],
)
def test_oro_requires_verified_2027_digital_identity(signing_config, member, changes, oro_diagonale_clock):
    member.card_design_variant = ORO_DIAGONALE_2027
    with ZipFile(io.BytesIO(_pass(member, payload={**_CARD, **changes}))) as archive:
        assert "posterGeneric" not in json.loads(archive.read("pass.json"))
        assert "artwork.png" not in archive.namelist()


def test_custom_design_and_apple_overrides_apply_to_both_styles(signing_config, member):
    org = member.organization
    _clear_apple_branding(org)
    org.card_style_json = json.dumps({
        "primary_color": "#224E54",
        "secondary_color": "#112233",
        "accent_color": "#56ABCD",
        "text_color": "#FAF1EE",
        "muted_text_color": "#DCE6E0",
        "surface_pattern": "none",
    })
    old_card = {**_CARD, "card_year": 2026}
    member.card_year = 2026
    defaults = {
        "background_color": "#224E54",
        "foreground_color": "#FAF1EE",
        "label_color": "#DCE6E0",
        "title": "Tessera socio",
        "poster": True,
    }
    assert apple_wallet.apple_wallet_branding_defaults(org) == defaults
    with ZipFile(io.BytesIO(_pass(member, payload=old_card))) as archive:
        data = json.loads(archive.read("pass.json"))
        original_artwork = archive.read("artwork.png")
        assert {"generic", "posterGeneric"} <= data.keys()
        assert data["backgroundColor"] == "rgb(34, 78, 84)"
        assert data["foregroundColor"] == "rgb(250, 241, 238)"
        assert data["labelColor"] == "rgb(220, 230, 224)"

    org.apple_wallet_title = "Tessera Apple personalizzata"
    org.apple_wallet_background_color = "#F8F3DE"
    org.apple_wallet_foreground_color = "#541F31"
    org.apple_wallet_label_color = "#685524"
    assert apple_wallet.apple_wallet_branding_defaults(org) == defaults
    with ZipFile(io.BytesIO(_pass(member, payload=old_card))) as archive:
        data = json.loads(archive.read("pass.json"))
        assert archive.read("artwork.png") != original_artwork
        with Image.open(io.BytesIO(archive.read("artwork.png"))) as image:
            assert image.getpixel((179, 224)) == (248, 243, 222)
    assert "logoText" not in data
    assert data["generic"]["headerFields"][0]["value"] == "Tessera Apple personalizzata"
    assert data["posterGeneric"]["headerFields"][0]["value"] == "Tessera Apple personalizzata"
    assert data["backgroundColor"] == "rgb(248, 243, 222)"
    assert data["foregroundColor"] == "rgb(84, 31, 49)"
    assert data["labelColor"] == "rgb(104, 85, 36)"


def test_golden_age_retains_bordeaux_as_apple_branding_base(signing_config, member):
    _clear_apple_branding(member.organization)
    member.organization.slug = "golden-age-club"
    member.card_design_variant = ORO_DIAGONALE_2027
    with ZipFile(io.BytesIO(_pass(member))) as archive:
        data = json.loads(archive.read("pass.json"))
        assert data["backgroundColor"] == "rgb(58, 0, 21)"
        assert data["labelColor"] == "rgb(212, 180, 92)"
        assert "posterGeneric" in data


def test_wallet_logo_lockups_preserve_tall_issuer_and_wide_club_edges(signing_config, member, monkeypatch):
    issuer = Image.new("RGBA", (30, 120), "#135B9A")
    issuer.paste("#48B14A", (0, 0, 30, 25))
    issuer.paste("#DA4E19", (0, 95, 30, 120))
    club = Image.new("RGBA", (160, 32), "#5C347F")
    club.paste("#E8A76C", (0, 0, 26, 32))
    club.paste("#AD2448", (134, 0, 160, 32))
    monkeypatch.setattr(apple_wallet, "_issuer_logo", lambda name: issuer)
    monkeypatch.setattr(apple_wallet, "_club_logo", lambda organization: club)
    member.organization.card_style_json = '{"surface_pattern":"none"}'

    with ZipFile(io.BytesIO(_pass(member))) as archive:
        for filename, issuer_region, club_region in (
            ("logo@3x.png", (0, 0, 50, 50), (50, 0, 116, 50)),
            ("primaryLogo@3x.png", (0, 0, 48, 30), (48, 0, 126, 30)),
        ):
            with Image.open(io.BytesIO(archive.read(filename))) as image:
                issuer_pixels = set(image.crop(tuple(3 * v for v in issuer_region)).getdata())
                club_pixels = set(image.crop(tuple(3 * v for v in club_region)).getdata())
                assert {(72, 177, 74, 255), (218, 78, 25, 255)} <= issuer_pixels
                assert {(232, 167, 108, 255), (173, 36, 72, 255)} <= club_pixels


@pytest.mark.parametrize("repeat_issuer_as_club_logo", [False, True])
def test_oro_centers_the_relief_without_an_issuer_header(
    signing_config, member, monkeypatch, repeat_issuer_as_club_logo, oro_diagonale_clock,
):
    _clear_apple_branding(member.organization)
    member.card_design_variant = ORO_DIAGONALE_2027
    if repeat_issuer_as_club_logo:
        issuer = apple_wallet._issuer_logo("logo-transparent.png")
        monkeypatch.setattr(apple_wallet, "_club_logo", lambda organization: issuer)
    with ZipFile(io.BytesIO(_pass(member))) as archive:
        assert len(json.loads(archive.read("manifest.json"))) == 10
        for scale, suffix in enumerate(("", "@2x", "@3x"), start=1):
            assert f"primaryLogo{suffix}.png" not in archive.namelist()
            assert f"logo{suffix}.png" not in archive.namelist()
            with Image.open(io.BytesIO(archive.read(f"icon{suffix}.png"))) as icon:
                assert icon.size == (38 * scale, 38 * scale)

        for name, layout in (("artwork", "poster"), ("thumbnail", "thumbnail")):
            with Image.open(io.BytesIO(archive.read(f"{name}.png"))) as artwork:
                plain = render_oro_wallet_artwork(None, artwork.size, layout=layout)
                difference = ImageChops.difference(artwork.convert("RGB"), plain.convert("RGB"))
                left, top, right, bottom = difference.getbbox()
                assert 0 < left < artwork.width // 2 < right < artwork.width
                assert 0 < top < bottom < artwork.height


def test_serial_uses_existing_identity_and_is_stable_across_downloads(signing_config, member):
    payload = {**_CARD, "card_namespace": "digital"}
    expected = apple_wallet.apple_wallet_serial(_CARD)
    assert apple_wallet.apple_wallet_serial(payload) == expected

    with ZipFile(io.BytesIO(_pass(member))) as first, ZipFile(io.BytesIO(_pass(member))) as second:
        assert json.loads(first.read("pass.json"))["serialNumber"] == expected
        assert first.read("pass.json") == second.read("pass.json")

    combinations = (
        {**_CARD, "member_id": 46},
        {**_CARD, "org_id": 16},
        {**_CARD, "card_year": 2028},
        {**_CARD, "card_number": 7351},
        {**_CARD, "card_namespace": "paper_exception"},
    )
    assert len({expected, *(apple_wallet.apple_wallet_serial(card) for card in combinations)}) == 6
    with pytest.raises(apple_wallet.AppleWalletCardDataError):
        apple_wallet.apple_wallet_serial({**_CARD, "card_number": -1})


def test_pass_rejects_mismatched_member_org_and_verification_url(signing_config, member):
    with pytest.raises(apple_wallet.AppleWalletCardDataError):
        _pass(member, payload={**_CARD, "org_id": 999})
    with pytest.raises(apple_wallet.AppleWalletCardDataError):
        _pass(member, payload={**_CARD, "member_id": 999})
    with pytest.raises(apple_wallet.AppleWalletCardDataError):
        _pass(member, verification_url="https://example.test/other")


def test_pass_accepts_compact_qr_for_same_card_with_base_path(signing_config, member):
    verification_url = build_wallet_verification_url("https://cards.example.test/app", **_CARD)
    assert verification_url.startswith("https://cards.example.test/app/q/")
    with ZipFile(io.BytesIO(_pass(member, verification_url=verification_url))) as archive:
        data = json.loads(archive.read("pass.json"))
    assert data["serialNumber"] == apple_wallet.apple_wallet_serial(_CARD)
    assert data["barcodes"][0]["message"] == verification_url
    fields = {field["key"]: field["value"] for field in data["generic"]["backFields"]}
    assert fields["verification"] == verification_url


def test_pass_rejects_compact_qr_for_another_card_and_impure_urls(signing_config, member):
    verification_url = build_wallet_verification_url("https://cards.example.test", **_CARD)
    other_card = {**_CARD, "card_number": _CARD["card_number"] + 1}
    for rejected in (
        build_wallet_verification_url("https://cards.example.test", **other_card),
        build_wallet_verification_url(
            "https://cards.example.test", **_CARD, card_namespace="paper_exception",
        ),
        verification_url.replace("https://", "https://user@"),
        verification_url.replace("https://", "ftp://"),
        verification_url + "/extra",
        verification_url + "?foo=bar",
        verification_url + "#",
    ):
        with pytest.raises(apple_wallet.AppleWalletCardDataError):
            _pass(member, verification_url=rejected)


def test_disallowed_or_missing_logo_falls_back_to_issuer(signing_config, member):
    path = Path(settings.UPLOAD_DIR) / "org/30/wallet/foreign.png"
    path.parent.mkdir(parents=True)
    Image.new("RGB", (20, 20)).save(path)
    member.organization.card_logo_url = "/uploads/org/30/wallet/foreign.png"
    with ZipFile(io.BytesIO(_pass(member))) as archive:
        with Image.open(io.BytesIO(archive.read("logo.png"))) as logo:
            assert logo.size == (50, 50)


def test_expired_temporary_card_uses_voided_and_preserves_expiration(signing_config, member):
    with ZipFile(io.BytesIO(_pass(
        member,
        membership_type="temporary",
        inactive_reason="expired",
        valid_until=datetime(2027, 7, 1, 17, 5),
        web_service_url="https://cards.example.test/passkit",
        authentication_token="an-example-update-token",
    ))) as archive:
        data = json.loads(archive.read("pass.json"))
    assert data["voided"] is True
    assert data["expirationDate"] == "2027-07-01T19:05:00+02:00"
    assert data["webServiceURL"] == "https://cards.example.test/passkit"
    assert data["authenticationToken"] == "an-example-update-token"
    fields = {field["key"]: field["value"] for field in data["generic"]["auxiliaryFields"]}
    assert fields["validity"] == "Scaduta"
    assert fields["expiration"] == "01/07/2027 19:05"


@pytest.mark.parametrize(
    ("name", "value", "error"),
    [
        ("APPLE_WALLET_ENABLED", False, "disabilitato"),
        ("APPLE_PASS_TYPE_ID", "pass.it.other.card", "Pass Type ID"),
        ("APPLE_TEAM_ID", "ANOTHERTEAM", "Team ID"),
        ("APPLE_ORGANIZATION_NAME", "", "incompleta"),
        ("APPLE_WWDR_CERT_PATH", "", "mancanti"),
    ],
)
def test_disabled_and_invalid_config_are_not_available(signing_config, member, monkeypatch, name, value, error):
    monkeypatch.setattr(settings, name, value)
    assert not apple_wallet.apple_wallet_available()
    with pytest.raises(apple_wallet.AppleWalletConfigError, match=error):
        _pass(member)


@pytest.mark.parametrize("failure", ["expired", "invalid_chain", "invalid_type", "invalid_key", "invalid_wwdr"])
def test_invalid_signing_material_is_not_available(signing_config, signing_chain, member, monkeypatch, failure):
    _, _, leaf, _, root_key = signing_chain
    pass_cert = Path(settings.APPLE_PASS_CERT_PATH)
    assert apple_wallet.apple_wallet_available()
    if failure == "expired":
        replacement = leaf(expires_at=datetime.now(timezone.utc) - timedelta(seconds=1))
        pass_cert.write_bytes(replacement.public_bytes(serialization.Encoding.PEM))
    elif failure == "invalid_chain":
        pass_cert.write_bytes(leaf(issuer_key=root_key).public_bytes(serialization.Encoding.PEM))
    elif failure == "invalid_type":
        pass_cert.write_bytes(leaf(pass_type=False).public_bytes(serialization.Encoding.PEM))
    elif failure == "invalid_key":
        Path(settings.APPLE_PASS_KEY_PATH).write_bytes(root_key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        ))
    elif failure == "invalid_wwdr":
        monkeypatch.setattr(apple_wallet, "_WWDR_G4_FINGERPRINT", "untrusted-intermediate")

    assert not apple_wallet.apple_wallet_available()
    with pytest.raises(apple_wallet.AppleWalletConfigError) as error:
        _pass(member)
    assert str(pass_cert) not in str(error.value)


@pytest.mark.parametrize(
    ("service_url", "token"),
    [
        ("http://example.test/updates", "long-enough-update-token"),
        ("https://example.test/updates", "short"),
        (None, "long-enough-update-token"),
        ("https://[example.test/updates", "long-enough-update-token"),
    ],
)
def test_pass_rejects_incomplete_or_unsafe_web_service_configuration(signing_config, member, service_url, token):
    with pytest.raises(apple_wallet.AppleWalletConfigError, match="aggiornamenti"):
        _pass(member, web_service_url=service_url, authentication_token=token)
