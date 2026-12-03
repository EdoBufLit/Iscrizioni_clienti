import base64

import pytest
import qrcode

from app.services.card_identity import DIGITAL_CARD_NAMESPACE, PAPER_CARD_NAMESPACE
from app.services.card_verification import (
    build_card_verification_token,
    build_wallet_verification_url,
    extract_card_verification_token,
    parse_card_verification_token,
)

_BASE = "https://assonam.it"
_IDENTITY = {"member_id": 2147480123, "org_id": 2147480120, "card_number": 27314, "card_year": 2027}


@pytest.mark.parametrize("namespace", [DIGITAL_CARD_NAMESPACE, PAPER_CARD_NAMESPACE])
def test_wallet_url_keeps_the_signed_card_identity_and_shortens_the_qr(namespace):
    legacy = build_card_verification_token(**_IDENTITY, card_namespace=namespace)
    compact_url = build_wallet_verification_url(_BASE + "/", **_IDENTITY, card_namespace=namespace)
    compact = compact_url.rsplit("/", 1)[-1]

    assert compact_url.startswith(_BASE + "/q/")
    assert len(compact_url) == 83
    assert len(compact) == 62
    assert parse_card_verification_token(compact) == parse_card_verification_token(legacy)
    assert extract_card_verification_token(compact) == compact
    assert extract_card_verification_token(compact_url + "?format=json") == compact
    assert extract_card_verification_token(f"{_BASE}/api/cards/verify/{legacy}") == legacy

    old_qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M)
    old_qr.add_data(f"{_BASE}/api/cards/verify/{legacy}")
    old_qr.make(fit=True)
    new_qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M)
    new_qr.add_data(compact_url)
    new_qr.make(fit=True)
    assert new_qr.modules_count <= 37 < old_qr.modules_count


def test_compact_wallet_tokens_require_the_original_payload_signature_and_encoding():
    url = build_wallet_verification_url(_BASE, **_IDENTITY)
    token = url.rsplit("/", 1)[-1]
    changed = ("A" if token[0] != "A" else "B") + token[1:]
    assert parse_card_verification_token(changed) is None
    assert extract_card_verification_token(_BASE + "/q/" + changed) is None
    raw = bytearray(base64.urlsafe_b64decode(token + "=="))
    raw[-1] ^= 1
    reencoded = base64.urlsafe_b64encode(raw).decode().rstrip("=")
    assert parse_card_verification_token(reencoded) is None

    # Non-zero unused Base64 bits would decode to the same signed bytes.
    alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"
    same_bytes = token[:-1] + alphabet[alphabet.index(token[-1]) + 1]
    assert base64.urlsafe_b64decode(same_bytes + "==") == base64.urlsafe_b64decode(token + "==")
    assert parse_card_verification_token(same_bytes) is None

    paper = build_wallet_verification_url(_BASE, **_IDENTITY, card_namespace=PAPER_CARD_NAMESPACE)
    assert paper != url
    assert parse_card_verification_token(paper.rsplit("/", 1)[-1])["card_namespace"] == PAPER_CARD_NAMESPACE


def test_wallet_link_preserves_legacy_fallback_for_an_out_of_range_value():
    unusual = {**_IDENTITY, "member_id": 1 << 31}
    expected = build_card_verification_token(**unusual)
    assert build_wallet_verification_url(_BASE, **unusual) == f"{_BASE}/api/cards/verify/{expected}"
