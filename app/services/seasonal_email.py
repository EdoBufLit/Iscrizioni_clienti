"""Decorate the sides and footer of delivered HTML during the holidays."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime, timezone
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

from app.services.system_email_layout import build_system_email_html

_ROME = ZoneInfo("Europe/Rome")
_NOTE_ATTRIBUTE = "data-assonam-seasonal-note"
_BODY = re.compile(r"<body\b[^>]*>", re.IGNORECASE)
_BODY_END = re.compile(r"</body\s*>", re.IGNORECASE)
_HIDDEN_PREHEADER = re.compile(r"\s*<div\b[^>]*\bdisplay\s*:\s*none\b[^>]*>.*?</div\s*>", re.IGNORECASE | re.DOTALL)
_ARTWORK = Path(__file__).resolve().parents[1] / "static" / "email-seasonal"


@dataclass(frozen=True)
class _Theme:
    id: str
    starts: date
    ends: date
    greeting: str
    motif: str


_THEMES = (
    _Theme("natale-2026", date(2026, 12, 13), date(2026, 12, 26), "Buone feste da ASSO.N.A.M.!", "natale"),
    _Theme("anno-nuovo-2027", date(2026, 12, 31), date(2027, 1, 6), "Buon 2027 da ASSO.N.A.M.!", "anno-nuovo"),
)


def _theme_at(sent_at: datetime | None) -> _Theme | None:
    now = sent_at or datetime.now(_ROME)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    today = now.astimezone(_ROME).date()
    return next((theme for theme in _THEMES if theme.starts <= today <= theme.ends), None)


@lru_cache(maxsize=4)
def _read_motif(filename: str) -> bytes:
    return (_ARTWORK / filename).read_bytes()


def _motif_cell(theme: _Theme, side: str, images: list[dict]) -> str:
    filename = f"{theme.motif}-{side}.png"
    cid = f"assonam-seasonal-{theme.id}-{side}@assonam.it"
    try:
        data = _read_motif(filename)
    except OSError:
        return ""
    images.append({"cid": cid, "filename": filename, "content_type": "image/png", "data": data})
    return f"""<td width="11%" valign="top" aria-hidden="true" data-assonam-seasonal-side="{side}"
        style="width:11%;vertical-align:top;background-image:url('cid:{cid}');background-position:center top;background-repeat:repeat-y;background-size:100% auto;">
      <img src="cid:{cid}" width="100%" alt="" style="display:block;width:100%;height:auto;border:0;">
    </td>"""


def _surround(content: str, theme: _Theme, images: list[dict]) -> str:
    left = _motif_cell(theme, "sinistra", images)
    right = _motif_cell(theme, "destra", images)
    return f"""<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">
      <tr><td align="center">
        <table role="presentation" {_NOTE_ATTRIBUTE}="{theme.id}" width="100%" cellpadding="0" cellspacing="0" border="0"
               style="width:100%;max-width:796px;table-layout:fixed;">
          <tr>{left}<td valign="top">
            {content}
            <p data-assonam-seasonal-greeting class="email-muted member-muted" align="center"
               style="margin:0;padding:0 12px 24px;color:#526174;font:700 14px/20px Arial,Helvetica,sans-serif;letter-spacing:0.2px;text-align:center;">{theme.greeting}</p>
          </td>{right}</tr>
        </table>
      </td></tr>
    </table>"""


def apply_seasonal_email_note(
    *, subject: str, text_body: str, html_body: str | None, inline_images: list[dict] | None = None,
    sent_at: datetime | None = None,
) -> tuple[str | None, list[dict] | None]:
    """Keep the normal template, personalization and attachments intact."""
    theme = _theme_at(sent_at)
    if theme is None or (html_body and _NOTE_ATTRIBUTE in html_body):
        return html_body, inline_images
    if not html_body or not html_body.strip():
        html_body = build_system_email_html(title=subject, body=text_body)

    # Leave the hidden inbox preview ahead of the visible content.
    body = _BODY.search(html_body)
    offset = body.end() if body else 0
    preheader = _HIDDEN_PREHEADER.match(html_body, pos=offset)
    if preheader:
        offset = preheader.end()
    closing_body = _BODY_END.search(html_body, pos=offset) if body else None
    end = closing_body.start() if closing_body else len(html_body)
    images = list(inline_images or ())
    container = _surround(html_body[offset:end], theme, images)
    return html_body[:offset] + container + html_body[end:], images or None
