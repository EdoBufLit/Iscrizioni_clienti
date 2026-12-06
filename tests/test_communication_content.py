import json

import pytest
from pydantic import ValidationError

from app.services.communication_content import (
    CommunicationDocument, STORAGE_PREFIX, decode_communication_body, document_email_html,
    document_email_text, document_text, encode_communication_body, safe_content_url,
)
from app.services.system_email_layout import build_system_email_html


def rich_document(**changes):
    return {"version": 1, "style": "notice", "blocks": [
        {"type": "heading", "spans": [{"text": "Un aggiornamento ✨", "bold": True}]},
        {"type": "paragraph", "spans": [{"text": "<script>alert(1)</script>", "italic": True},
            {"text": " Leggi qui", "href": "https://assonam.it/servizi"}]},
        {"type": "bullet", "spans": [{"text": "Primo punto", "highlight": True}]},
        {"type": "bullet", "spans": [{"text": "Secondo punto"}]},
        {"type": "image", "src": "https://assonam.it/static/example.png", "alt": "Novità & servizi"},
    ], **changes}


def test_rich_round_trip_is_bounded_and_keeps_plain_text_fallback():
    document = CommunicationDocument.model_validate(rich_document())
    body = document_text(document)
    stored = encode_communication_body(body, document)
    assert stored.startswith(STORAGE_PREFIX)
    assert json.loads(stored[len(STORAGE_PREFIX):])["version"] == 1
    decoded_body, decoded_document = decode_communication_body(stored)
    assert decoded_body == body and decoded_document == document
    assert "Primo punto\n\nSecondo punto" in body
    assert "Novità & servizi (https://assonam.it/static/example.png)" in body


def test_email_uses_only_allowlisted_nodes_and_escaped_text():
    document = CommunicationDocument.model_validate(rich_document())
    html = document_email_html(document)
    assert "<strong>Un aggiornamento ✨</strong>" in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html and "<script>" not in html
    assert '<a href="https://assonam.it/servizi"' in html
    assert 'alt="Novità &amp; servizi"' in html
    assert ">Novità &amp; servizi</span>" in html
    assert html.count("<ul ") == html.count("</ul>") == 1 and html.count("<li ") == 2
    assert "Avviso" in html and "<mark " in html


def test_generated_email_preserves_paragraphs_list_items_formatting_and_links():
    document = CommunicationDocument.model_validate(rich_document(style="standard", blocks=[
        {"type": "paragraph", "spans": [{"text": "Gentili associazioni,"}]},
        {"type": "bullet", "spans": [{"text": "Apple Wallet", "bold": True}]},
        {"type": "bullet", "spans": [
            {"text": "Rinnovi", "href": "https://assonam.it/rinnovi"},
            {"text": " online", "bold": True, "href": "https://assonam.it/rinnovi"},
        ]},
        {"type": "ordered", "spans": [{"text": "Apri l'area riservata", "italic": True}]},
        {"type": "ordered", "spans": [{"text": "Scarica la tessera"}]},
        {"type": "paragraph", "spans": [{"text": "Buone feste!\nIl team ASSONAM"}]},
    ]))
    html = build_system_email_html(
        title="Stagione associativa 2027", body=document_text(document),
        eyebrow="Comunicazioni", organization_name="Circolo di prova", content_document=document,
    )
    assert html.count("<ul ") == html.count("</ul>") == 1
    assert html.count("<ol ") == html.count("</ol>") == 1
    assert html.count("<li ") == html.count("</li>") == 4
    assert "list-style-type:disc" in html and "list-style-type:decimal" in html
    assert "<strong>Apple Wallet</strong></li>" in html
    assert '<a href="https://assonam.it/rinnovi"' in html and ">Rinnovi</a>" in html
    assert "<strong> online</strong></a></li>" in html
    assert "<em>Apri l&#x27;area riservata</em></li>" in html
    assert "Buone feste!<br>Il team ASSONAM</p>" in html
    assert html.index("Gentili associazioni,") < html.index("<ul ") < html.index("<ol ") < html.index("Buone feste!")
    assert document_email_text(document) == (
        "Gentili associazioni,\n\n• Apple Wallet\n• Rinnovi online (https://assonam.it/rinnovi)\n\n"
        "1. Apri l'area riservata\n2. Scarica la tessera\n\nBuone feste!\nIl team ASSONAM"
    )


@pytest.mark.parametrize("value,image", [
    ("javascript:alert(1)", False), ("data:text/html,test", False),
    ("http://example.com/a.png", True), ("//example.com/a.png", True),
    ("https://example.com/a.svg", True), ("https://example.com/a.%73vg", True),
    ("data:image/png;base64,abcd", True), ("https://user:pass@example.com/a.png", True),
    ("https://example.com/a.png\nonerror=1", True),
    ("mailto:a@example.com?bcc=other@example.com", False), ("https://[broken/a.png", True),
])
def test_urls_reject_scripts_svg_credentials_and_unsafe_schemes(value, image):
    with pytest.raises(ValueError):
        safe_content_url(value, image=image)


@pytest.mark.parametrize("patch", [
    {"version": True}, {"version": "1"}, {"version": 2}, {"style": "custom"},
    {"css": "color:red"}, {"blocks": []},
    {"blocks": [{"type": "paragraph", "spans": [{"text": "test", "bold": "true"}]}]},
    {"blocks": [{"type": "paragraph", "spans": [{"text": "test", "onclick": "alert(1)"}]}]},
    {"blocks": [{"type": "html", "html": "<script>test</script>"}]},
    {"blocks": [{"type": "image", "src": "https://example.com/a.png", "alt": " "}]},
    {"blocks": [{"type": "image", "src": "https://example.com/a.svg", "alt": "Test"}]},
    {"blocks": [{"type": "paragraph", "spans": [{"text": "test", "href": "javascript:alert(1)"}]}]},
])
def test_schema_rejects_extra_fields_invalid_marks_and_unsupported_nodes(patch):
    with pytest.raises(ValidationError):
        CommunicationDocument.model_validate(rich_document(**patch))


def test_document_limits_and_plain_body_consistency():
    paragraph = {"type": "paragraph", "spans": [{"text": "Test"}]}
    image = {"type": "image", "src": "https://example.com/a.png", "alt": "Test"}
    for blocks in [[paragraph] * 81, [image] * 7,
                   [{"type": "paragraph", "spans": [{"text": "x" * 20000}]}, paragraph],
                   [{"type": "paragraph", "spans": [{"text": "x"}] * 100}] * 11]:
        with pytest.raises(ValidationError):
            CommunicationDocument.model_validate(rich_document(blocks=blocks))
    with pytest.raises(ValueError, match="non corrisponde"):
        encode_communication_body("Testo differente", rich_document())
    with pytest.raises(ValueError, match="Formato"):
        encode_communication_body(STORAGE_PREFIX + "{}")


def test_legacy_plain_messages_remain_plain_and_corrupt_stored_content_is_not_executed():
    text = "Prima riga <b>non HTML</b>\n\nSeconda riga"
    assert encode_communication_body(text) == text
    assert decode_communication_body(text) == (text, None)
    corrupted = STORAGE_PREFIX + '{"blocks":[{"type":"html","body":"<script>"}]}'
    assert decode_communication_body(corrupted) == (corrupted, None)
