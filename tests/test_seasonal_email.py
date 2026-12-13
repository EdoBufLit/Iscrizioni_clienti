from datetime import datetime

import pytest

from app import utils
from app.config import settings
from app.services import seasonal_email
from app.services.system_email_layout import build_system_email_html


@pytest.mark.parametrize(("instant", "expected"), [
    ("2026-12-12T22:59:59+00:00", None),
    ("2026-12-12T23:00:00+00:00", "natale-2026"),
    ("2026-12-26T22:59:59+00:00", "natale-2026"),
    ("2026-12-26T23:00:00+00:00", None),
    ("2026-12-30T22:59:59+00:00", None),
    ("2026-12-30T23:00:00+00:00", "anno-nuovo-2027"),
    ("2027-01-06T22:59:59+00:00", "anno-nuovo-2027"),
    ("2027-01-06T23:00:00+00:00", None),
])
def test_email_note_uses_the_inclusive_rome_dates(instant, expected):
    original = build_system_email_html(title="Codice di accesso", body="Usa 054889", metric_value="054889")
    decorated, images = seasonal_email.apply_seasonal_email_note(
        subject="Accesso", text_body="Usa 054889", html_body=original, sent_at=datetime.fromisoformat(instant),
    )
    if expected is None:
        assert decorated == original
        assert images is None
    else:
        assert f'data-assonam-seasonal-note="{expected}"' in decorated
        assert decorated.count("data-assonam-seasonal-greeting") == 1
        assert decorated.index("<h1") < decorated.index("data-assonam-seasonal-greeting") < decorated.index("</body>")
        asset = "natale" if expected == "natale-2026" else "anno-nuovo"
        assert f"/static/email-seasonal/{asset}-sfondo.png" in decorated
        assert 'data-assonam-email-surface' in decorated
        body, greeting = decorated.split("data-assonam-seasonal-greeting")
        assert body.count("<td ") == original.count("<td ")
        assert greeting.count("<img ") == 2
        assert f'src="{settings.BASE_URL.rstrip("/")}/static/email-seasonal/{asset}-footer-sinistra.png?v=20261213"' in greeting
        assert f'src="{settings.BASE_URL.rstrip("/")}/static/email-seasonal/{asset}-footer-destra.png?v=20261213"' in greeting
        assert greeting.count('alt=""') == 2
        assert "054889" in decorated
        assert images is None


def test_saved_html_keeps_preheader_links_and_exactly_one_note():
    instant = datetime.fromisoformat("2026-12-20T09:00:00+01:00")
    original = '<html><body><div style="display: none">Prima la notizia</div><a href="https://assonam.test/area">Apri</a></body></html>'
    args = dict(subject="Comunicazione", text_body="Apri", sent_at=instant)
    decorated, images = seasonal_email.apply_seasonal_email_note(**args, html_body=original)
    assert decorated.index("Prima la notizia") < decorated.index("data-assonam-seasonal-note") < decorated.index("<a href=")
    assert decorated.index("<a href=") < decorated.index("Buone feste da ASSO.N.A.M.!")
    assert '<a href="https://assonam.test/area">Apri</a>' in decorated
    assert seasonal_email.apply_seasonal_email_note(**args, html_body=decorated, inline_images=images) == (decorated, images)


@pytest.mark.parametrize("filename", [
    "natale-sfondo.png", "anno-nuovo-sfondo.png",
    "natale-footer-sinistra.png", "natale-footer-destra.png",
    "anno-nuovo-footer-sinistra.png", "anno-nuovo-footer-destra.png",
])
def test_artwork_can_be_loaded_by_email_clients_without_a_session(client, filename):
    response = client.get(f"/static/email-seasonal/{filename}")
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    assert response.headers["cross-origin-resource-policy"] == "cross-origin"


@pytest.mark.parametrize("transport", ["smtp", "cloudflare_rest"])
def test_transport_adds_theme_to_text_only_mail_and_preserves_attachments(monkeypatch, transport):
    monkeypatch.setattr(settings, "EMAIL_TRANSPORT", transport)
    monkeypatch.setattr(settings, "EMAIL_MODE", "test")
    theme_at = seasonal_email._theme_at
    monkeypatch.setattr(seasonal_email, "_theme_at", lambda _: theme_at(datetime.fromisoformat("2027-01-03T08:00:00+01:00")))
    pdf = b"%PDF-1.4"
    attachment = {"filename": "tessera.pdf", "data": pdf, "content_type": "application/pdf"}
    card_face = {"cid": "tessera-fronte", "data": b"card", "content_type": "image/png"}
    utils.clear_captured_emails()
    utils.send_email_via_transport_low_level(
        to_email="persona@example.test", subject="Tessere disponibili", text_body="Rimangono 0 tessere.",
        attachments=[attachment], inline_images=[card_face], idempotency_key="seasonal-test",
    )
    [message] = utils.get_captured_emails()
    assert message["subject"] == "Tessere disponibili"
    assert message["text_body"] == "Rimangono 0 tessere."
    assert message["attachments"] == [{"filename": "tessera.pdf", "content_type": "application/pdf", "size": len(pdf)}]
    assert message["html_body"].count('data-assonam-seasonal-note="anno-nuovo-2027"') == 1
    assert "Rimangono 0 tessere." in message["html_body"]
    assert message["html_body"].index("Rimangono 0 tessere.") < message["html_body"].index("Buon 2027 da ASSO.N.A.M.!")
    assert [image["cid"] for image in message["inline_images"]] == ["tessera-fronte"]
