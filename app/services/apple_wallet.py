"""Build an Apple Wallet pass from a verified ASSONAM card identity."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timezone
from functools import lru_cache
import hashlib
import io
import json
from pathlib import Path
import re
import stat
from urllib.parse import urlsplit
from zipfile import ZIP_DEFLATED, ZipFile

from cryptography import x509
from cryptography.exceptions import InvalidSignature, UnsupportedAlgorithm
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPrivateKey, RSAPublicKey
from cryptography.hazmat.primitives.serialization import pkcs7
from cryptography.x509.oid import NameOID, ObjectIdentifier
from PIL import Image, ImageOps

from app.config import settings
from app.models import Member, Organization
from app.services.annual_memberships import as_rome_datetime
from app.services.card_identity import (
    CARD_NAMESPACES,
    DIGITAL_CARD_NAMESPACE,
    format_card_number_label,
)
from app.services.card_verification import CardVerificationPayload, build_card_verification_token
from app.services.member_activity import member_inactive_reason_label
from app.services.member_membership import MEMBERSHIP_TYPE_TEMPORARY, membership_type_label
from app.services.org_branding import resolve_card_logo_disk_path, resolve_club_display_name

APPLE_WALLET_MIME_TYPE = "application/vnd.apple.pkpass"
_DEFAULT_BACKGROUND = "#0B3C75"
_APP_DIR = Path(__file__).resolve().parents[1]
_PASS_CERTIFICATE_OID = ObjectIdentifier("1.2.840.113635.100.6.1.16")
# Apple's public WWDR G4 certificate, as published at apple.com/certificateauthority/.
_WWDR_G4_FINGERPRINT = "ea4757885538dd8cb59ff4556f676087d83c85e70902c122e42c0808b5bce14c"
_MAX_CREDENTIAL_BYTES = 64 * 1024
_MAX_LOGO_BYTES = 2 * 1024 * 1024
_MAX_LOGO_PIXELS = 16_000_000
_CONTROL_CHARACTERS = re.compile(r"[\x00-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]")
_CredentialVersion = tuple[Path, int, int, int, int, int]


class AppleWalletConfigError(RuntimeError):
    """Wallet is disabled or its signing configuration is unusable."""


class AppleWalletCardDataError(ValueError):
    """The supplied card does not identify a real membership snapshot."""


@dataclass(frozen=True)
class _SigningMaterial:
    certificate: x509.Certificate
    private_key: RSAPrivateKey
    intermediate: x509.Certificate


def _credential_file_version(value: str) -> _CredentialVersion:
    if not value:
        raise AppleWalletConfigError("Credenziali Apple Wallet mancanti.")
    path = Path(value)
    info = path.stat()
    if not stat.S_ISREG(info.st_mode) or info.st_size > _MAX_CREDENTIAL_BYTES:
        raise AppleWalletConfigError("Credenziali Apple Wallet non valide.")
    return path, info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def _read_credential(path: Path) -> bytes:
    with path.open("rb") as file:
        data = file.read(_MAX_CREDENTIAL_BYTES + 1)
    if len(data) > _MAX_CREDENTIAL_BYTES:
        raise AppleWalletConfigError("Credenziali Apple Wallet non valide.")
    return data


@lru_cache(maxsize=2)
def _read_signing_material(
    certificate_file: _CredentialVersion,
    key_file: _CredentialVersion,
    intermediate_file: _CredentialVersion,
) -> _SigningMaterial:
    certificate = x509.load_pem_x509_certificate(_read_credential(certificate_file[0]))
    private_key = serialization.load_pem_private_key(_read_credential(key_file[0]), password=None)
    intermediate = x509.load_pem_x509_certificate(_read_credential(intermediate_file[0]))
    public_key = certificate.public_key()
    if not isinstance(private_key, RSAPrivateKey) or not isinstance(public_key, RSAPublicKey):
        raise AppleWalletConfigError("Chiave di firma Apple Wallet non valida.")
    if private_key.public_key().public_numbers() != public_key.public_numbers():
        raise AppleWalletConfigError("Chiave e certificato Apple Wallet non corrispondono.")
    certificate.verify_directly_issued_by(intermediate)
    certificate.extensions.get_extension_for_oid(_PASS_CERTIFICATE_OID)
    return _SigningMaterial(certificate, private_key, intermediate)


def _signing_material() -> _SigningMaterial:
    if not settings.APPLE_WALLET_ENABLED:
        raise AppleWalletConfigError("Apple Wallet disabilitato.")
    if not all((settings.APPLE_PASS_TYPE_ID, settings.APPLE_TEAM_ID, settings.APPLE_ORGANIZATION_NAME)):
        raise AppleWalletConfigError("Configurazione Apple Wallet incompleta.")
    try:
        material = _read_signing_material(
            _credential_file_version(settings.APPLE_PASS_CERT_PATH),
            _credential_file_version(settings.APPLE_PASS_KEY_PATH),
            _credential_file_version(settings.APPLE_WWDR_CERT_PATH),
        )
    except FileNotFoundError:
        raise AppleWalletConfigError("Credenziali Apple Wallet mancanti.") from None
    except (
        OSError, ValueError, TypeError, InvalidSignature, UnsupportedAlgorithm,
        x509.ExtensionNotFound, x509.DuplicateExtension,
    ):
        raise AppleWalletConfigError("Credenziali Apple Wallet non valide.") from None

    now = datetime.now(timezone.utc)
    for certificate in (material.certificate, material.intermediate):
        if not certificate.not_valid_before_utc <= now < certificate.not_valid_after_utc:
            raise AppleWalletConfigError("Certificato Apple Wallet scaduto o non ancora valido.")
    if material.intermediate.fingerprint(hashes.SHA256()).hex() != _WWDR_G4_FINGERPRINT:
        raise AppleWalletConfigError("Certificato intermedio Apple WWDR G4 non valido.")

    pass_type = material.certificate.subject.get_attributes_for_oid(NameOID.USER_ID)
    team = material.certificate.subject.get_attributes_for_oid(NameOID.ORGANIZATIONAL_UNIT_NAME)
    if [attribute.value for attribute in pass_type] != [settings.APPLE_PASS_TYPE_ID]:
        raise AppleWalletConfigError("Il Pass Type ID non corrisponde al certificato Apple Wallet.")
    if [attribute.value for attribute in team] != [settings.APPLE_TEAM_ID]:
        raise AppleWalletConfigError("Il Team ID non corrisponde al certificato Apple Wallet.")
    return material


def apple_wallet_available() -> bool:
    try:
        _signing_material()
    except AppleWalletConfigError:
        return False
    return True


def apple_wallet_serial(payload: CardVerificationPayload) -> str:
    """Use the same persisted identifiers as the public card verifier."""
    namespace = payload.get("card_namespace", DIGITAL_CARD_NAMESPACE)
    org_id = payload["org_id"]
    member_id = payload["member_id"]
    card_year = payload["card_year"]
    card_number = payload["card_number"]
    if namespace not in CARD_NAMESPACES or min(org_id, member_id, card_year, card_number) <= 0:
        raise AppleWalletCardDataError("Identificativo tessera non valido.")
    return f"assonam-v1-{org_id}-{member_id}-{namespace}-{card_year}-{card_number}"


def _read_logo(path: Path) -> Image.Image | None:
    try:
        info = path.stat()
        if not stat.S_ISREG(info.st_mode) or info.st_size > _MAX_LOGO_BYTES:
            return None
        with path.open("rb") as file:
            raw = file.read(_MAX_LOGO_BYTES + 1)
        if len(raw) > _MAX_LOGO_BYTES:
            return None
        with Image.open(io.BytesIO(raw), formats=("PNG", "JPEG")) as source:
            if source.width * source.height > _MAX_LOGO_PIXELS:
                return None
            image = ImageOps.exif_transpose(source).convert("RGBA")
            bounds = image.getbbox(alpha_only=True)
            return image.crop(bounds) if bounds else None
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        return None


def _club_logo(organization: Organization) -> Image.Image | None:
    """Accept packaged card logos or images belonging to this association."""
    try:
        uploads = Path(settings.UPLOAD_DIR).resolve()
        static_logos = (_APP_DIR / "static" / "card-logos").resolve()
        org_uploads = uploads / "org" / str(organization.id)
        # Older organization-logo uploads use a unique filename in the uploads root.
        original_logo = (uploads / (organization.logo_path or "")).resolve()
        candidate = resolve_card_logo_disk_path(organization)
        if candidate:
            path = Path(candidate).resolve()
            if path.is_relative_to(static_logos) or path.is_relative_to(org_uploads):
                logo = _read_logo(path)
                if logo is not None:
                    return logo
        if original_logo.parent == uploads or original_logo.is_relative_to(org_uploads):
            return _read_logo(original_logo)
    except (OSError, RuntimeError, ValueError):
        return None
    return None


def _issuer_logo(name: str) -> Image.Image:
    if settings.FRONTEND_STATIC_DIR:
        image = _read_logo(Path(settings.FRONTEND_STATIC_DIR) / name)
        if image is not None:
            return image
    image = _read_logo(_APP_DIR.parent / "frontend" / "public" / name)
    if image is None:
        raise AppleWalletConfigError("Immagine dell'emittente Apple Wallet non disponibile.")
    return image


def _place_logo(
    canvas: Image.Image,
    logo: Image.Image,
    *,
    x: int,
    y: int,
    width: int,
    height: int,
) -> None:
    ratio = min(width / logo.width, height / logo.height)
    fitted = logo.resize(
        (max(1, round(logo.width * ratio)), max(1, round(logo.height * ratio))),
        Image.Resampling.LANCZOS,
    )
    canvas.alpha_composite(
        fitted, (x + (width - fitted.width) // 2, y + (height - fitted.height) // 2)
    )


def _as_png(image: Image.Image) -> bytes:
    output = io.BytesIO()
    image.save(output, "PNG", optimize=True)
    return output.getvalue()


def _artwork(organization: Organization) -> dict[str, bytes]:
    icon = _issuer_logo("assonam-pwa-512.png")
    issuer = _issuer_logo("logo-transparent.png")
    club = _club_logo(organization)
    assets = {}
    for scale, suffix in ((1, ""), (2, "@2x"), (3, "@3x")):
        icon_size = 38 * scale
        square = Image.new("RGBA", (icon_size, icon_size))
        _place_logo(square, icon, x=0, y=0, width=icon_size, height=icon_size)
        assets[f"icon{suffix}.png"] = _as_png(square)

        logo = Image.new("RGBA", ((116 if club else 50) * scale, 50 * scale))
        # A compact white plate keeps the official multicolor mark legible on
        # the association's selected background without recoloring the logo.
        logo.paste((255, 255, 255, 255), (3 * scale, 3 * scale, 47 * scale, 47 * scale))
        _place_logo(logo, issuer, x=5 * scale, y=5 * scale, width=40 * scale, height=40 * scale)
        if club is not None:
            _place_logo(logo, club, x=54 * scale, y=3 * scale, width=60 * scale, height=44 * scale)
        assets[f"logo{suffix}.png"] = _as_png(logo)
    return assets


def _text(value: object, max_length: int) -> str:
    return " ".join(_CONTROL_CHARACTERS.sub(" ", str(value or "")).split())[:max_length]


def _color(value: str | None, fallback: str) -> tuple[int, int, int]:
    selected = value if value and re.fullmatch(r"#[0-9A-Fa-f]{6}", value) else fallback
    return int(selected[1:3], 16), int(selected[3:5], 16), int(selected[5:7], 16)


def _contrast_color(background: tuple[int, int, int]) -> str:
    channels = [component / 255 for component in background]
    linear = [
        channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4
        for channel in channels
    ]
    luminance = sum(component * weight for component, weight in zip(linear, (0.2126, 0.7152, 0.0722)))
    return "#000000" if luminance > 0.179 else "#FFFFFF"


def _rgb(color: tuple[int, int, int]) -> str:
    return f"rgb({color[0]}, {color[1]}, {color[2]})"


def _field(key: str, label: str, value: str) -> dict[str, str]:
    return {"key": key, "label": label, "value": value}


def _pass_json(
    *,
    member: Member,
    organization: Organization,
    payload: CardVerificationPayload,
    verification_url: str,
    issued_at: date | datetime | None,
    valid_until: datetime | None,
    membership_type: str,
    inactive_reason: str,
) -> dict:
    issuer = _text(settings.APPLE_ORGANIZATION_NAME, 100)
    club = _text(resolve_club_display_name(organization), 120) or issuer
    title = _text(organization.apple_wallet_title, 40) or "Tessera socio"
    member_name = _text(f"{member.first_name or ''} {member.last_name or ''}", 120) or "Socio"
    card_number = format_card_number_label(
        payload["card_number"], payload.get("card_namespace", DIGITAL_CARD_NAMESPACE)
    )
    background = _color(organization.apple_wallet_background_color, _DEFAULT_BACKGROUND)
    default_text_color = _contrast_color(background)
    foreground = _color(organization.apple_wallet_foreground_color, default_text_color)
    label = _color(organization.apple_wallet_label_color, default_text_color)
    status = member_inactive_reason_label(inactive_reason) if inactive_reason else "Attiva"
    local_expiry = as_rome_datetime(valid_until) if valid_until is not None else None
    expiry_format = (
        "%d/%m/%Y %H:%M" if membership_type == MEMBERSHIP_TYPE_TEMPORARY else "%d/%m/%Y"
    )
    expiry_label = local_expiry.strftime(expiry_format) if local_expiry is not None else "—"
    back_fields = [
        _field("organization", "Associazione affiliata", club),
        _field("issuer", "Emittente", issuer),
        _field("membershipType", "Tipo di iscrizione", membership_type_label(membership_type)),
        _field("status", "Stato della tessera", status),
        _field("verification", "Verifica tessera", verification_url),
    ]
    if issued_at is not None:
        issued_date = (
            as_rome_datetime(issued_at).date() if isinstance(issued_at, datetime) else issued_at
        )
        back_fields.append(_field("issuedAt", "Emessa il", issued_date.strftime("%d/%m/%Y")))

    result = {
        "formatVersion": 1,
        "passTypeIdentifier": settings.APPLE_PASS_TYPE_ID,
        "teamIdentifier": settings.APPLE_TEAM_ID,
        "serialNumber": apple_wallet_serial(payload),
        "organizationName": issuer,
        "description": f"{title} · {club}",
        "logoText": title,
        "backgroundColor": _rgb(background),
        "foregroundColor": _rgb(foreground),
        "labelColor": _rgb(label),
        "sharingProhibited": True,
        "barcodes": [
            {
                "format": "PKBarcodeFormatQR",
                "message": verification_url,
                "messageEncoding": "utf-8",
                "altText": f"Tessera n. {card_number}",
            }
        ],
        "generic": {
            "headerFields": [_field("membershipYear", "ANNO", str(payload["card_year"]))],
            "primaryFields": [_field("holder", "SOCIO", member_name)],
            "secondaryFields": [_field("club", "ASSOCIAZIONE", club)],
            "auxiliaryFields": [
                _field("cardNumber", "TESSERA", card_number),
                _field("expiration", "SCADENZA", expiry_label),
                _field("validity", "STATO", status),
            ],
            "backFields": back_fields,
        },
    }
    if local_expiry is not None:
        result["expirationDate"] = local_expiry.isoformat(timespec="seconds")
    if inactive_reason:
        result["voided"] = True
    return result


def _json_bytes(value: dict) -> bytes:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode("utf-8")


def _validate_verification_url(verification_url: str, payload: CardVerificationPayload) -> None:
    token = build_card_verification_token(
        member_id=payload["member_id"],
        org_id=payload["org_id"],
        card_number=payload["card_number"],
        card_year=payload["card_year"],
        card_namespace=payload.get("card_namespace", DIGITAL_CARD_NAMESPACE),
    )
    try:
        url = urlsplit(verification_url)
    except ValueError:
        raise AppleWalletCardDataError("Link di verifica della tessera non valido.") from None
    if (
        url.scheme not in {"https", "http"}
        or not url.netloc
        or url.username is not None
        or url.query
        or url.fragment
        or not url.path.endswith(f"/api/cards/verify/{token}")
    ):
        raise AppleWalletCardDataError("Link di verifica della tessera non valido.")


def build_apple_wallet_pass(
    *,
    member: Member,
    payload: CardVerificationPayload,
    verification_url: str,
    issued_at: date | datetime | None,
    valid_until: datetime | None,
    membership_type: str,
    inactive_reason: str = "",
    web_service_url: str | None = None,
    authentication_token: str | None = None,
) -> bytes:
    organization = member.organization
    if (
        organization is None
        or organization.id != payload["org_id"]
        or member.org_id != payload["org_id"]
        or member.id != payload["member_id"]
    ):
        raise AppleWalletCardDataError("Tessera non disponibile.")
    _validate_verification_url(verification_url, payload)
    data = _pass_json(
        member=member,
        organization=organization,
        payload=payload,
        verification_url=verification_url,
        issued_at=issued_at,
        valid_until=valid_until,
        membership_type=membership_type,
        inactive_reason=inactive_reason,
    )
    if web_service_url is not None or authentication_token is not None:
        try:
            url = urlsplit(web_service_url or "")
        except ValueError:
            raise AppleWalletConfigError("Configurazione aggiornamenti Apple Wallet non valida.") from None
        if (
            url.scheme != "https"
            or not url.netloc
            or url.username is not None
            or url.query
            or url.fragment
            or len(authentication_token or "") < 16
        ):
            raise AppleWalletConfigError("Configurazione aggiornamenti Apple Wallet non valida.")
        data["webServiceURL"] = web_service_url
        data["authenticationToken"] = authentication_token

    material = _signing_material()
    entries = {"pass.json": _json_bytes(data), **_artwork(organization)}
    # PassKit requires SHA-1 for these file checksums. The manifest itself is
    # authenticated by the detached CMS signature using SHA-256.
    manifest = _json_bytes(
        {
            filename: hashlib.sha1(content, usedforsecurity=False).hexdigest()
            for filename, content in entries.items()
        }
    )
    try:
        signature = (
            pkcs7.PKCS7SignatureBuilder()
            .set_data(manifest)
            .add_signer(material.certificate, material.private_key, hashes.SHA256())
            .add_certificate(material.intermediate)
            .sign(
                serialization.Encoding.DER,
                [pkcs7.PKCS7Options.Binary, pkcs7.PKCS7Options.DetachedSignature],
            )
        )
    except (ValueError, TypeError, UnsupportedAlgorithm):
        raise AppleWalletConfigError("Firma Apple Wallet non disponibile.") from None

    output = io.BytesIO()
    with ZipFile(output, "w", compression=ZIP_DEFLATED) as archive:
        for filename, content in entries.items():
            archive.writestr(filename, content)
        archive.writestr("manifest.json", manifest)
        archive.writestr("signature", signature)
    return output.getvalue()
