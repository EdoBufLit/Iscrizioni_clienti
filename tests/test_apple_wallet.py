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
from PIL import Image

from app.config import settings
from app.models import Member, Organization
from app.services import apple_wallet
from app.services.card_verification import build_card_verification_token, parse_card_verification_token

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
    member.organization.card_logo_url = f"/uploads/org/{member.org_id}/wallet/club.png"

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


def test_detached_signature_verifies_with_openssl(signing_config, signing_chain, member, tmp_path):
    openssl = shutil.which("openssl")
    if openssl is None:
        pytest.skip("OpenSSL command not installed")
    _, intermediate, leaf, _, _ = signing_chain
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
