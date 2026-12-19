"""Characterize the text and HTML generated for each call-to-action source."""
from hashlib import sha256
from types import SimpleNamespace

from app.services.email_templates import RenderedTemplateContent, decorate_rendered_email


def test_email_call_to_action_rendering(monkeypatch):
    monkeypatch.setattr("app.services.email_templates.settings.FRONTEND_URL", "https://forms.example.test")
    association = SimpleNamespace(slug="club", name="A & B")
    form = SimpleNamespace(title="Event", public_slug="event")
    content = RenderedTemplateContent(
        subject="Subject", body_html="<b>Title</b>", body_text="Title",
        context={"link_documento": "https://docs.example.test/a", "link_rinnovo": "https://renew.example.test/"},
    )
    output = []
    for kind in ("none", "form", "document", "renewal", "custom"):
        rendered = decorate_rendered_email(
            content, association=association, linked_form=form if kind == "form" else None,
            design={"cta_kind": kind, "cta_url": "https://example.test/a" if kind == "custom" else ""},
        )
        output.append((rendered.body_text, rendered.body_html))
    assert sha256(repr(output).encode()).hexdigest() == "32af6f29f0faa42197a83c9fe1462d28f081165be426268e3073acf9d1ea1ee3"
