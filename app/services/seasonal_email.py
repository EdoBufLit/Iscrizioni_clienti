"""Apply the holiday background and footer at the time of delivery."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime, timezone
from html import escape
from zoneinfo import ZoneInfo

from app.config import settings
from app.services.system_email_layout import build_system_email_html

_ROME = ZoneInfo("Europe/Rome")
_NOTE_ATTRIBUTE = "data-assonam-seasonal-note"
_FOOTER_SLOT = "<!-- assonam:seasonal-greeting -->"
_SURFACE = re.compile(r'<td\b[^>]*\bdata-assonam-email-surface(?=\s|>)[^>]*>', re.IGNORECASE)
_BODY = re.compile(r"<body\b[^>]*>", re.IGNORECASE)
_BODY_END = re.compile(r"</body\s*>", re.IGNORECASE)
_HIDDEN_PREHEADER = re.compile(r"\s*<div\b[^>]*\bdisplay\s*:\s*none\b[^>]*>.*?</div\s*>", re.IGNORECASE | re.DOTALL)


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


def _greeting(theme: _Theme, artwork_base: str) -> str:
    def ornament(side: str) -> str:
        url = f"{artwork_base}/{theme.motif}-footer-{side}.png?v=20261213"
        return f'<img src="{url}" alt="" width="36" height="36" style="display:block;width:36px;height:36px;border:0;">'

    # This row still shows the festive artwork when a client ignores background images.
    return f"""<table role="presentation" data-assonam-seasonal-greeting align="center" border="0" cellpadding="0" cellspacing="0"
        style="max-width:100%;margin:16px auto 0;">
      <tr>
        <td valign="middle" width="36">{ornament("sinistra")}</td>
        <td class="email-muted member-muted" align="center" valign="middle"
            style="padding:0 6px;color:#526174;font:700 13px/20px Arial,Helvetica,sans-serif;">{theme.greeting}</td>
        <td valign="middle" width="36">{ornament("destra")}</td>
      </tr>
    </table>"""


def _decorate(html_body: str, theme: _Theme) -> str:
    artwork_base = escape(f"{settings.BASE_URL.rstrip('/')}/static/email-seasonal", quote=True)
    image = f"{artwork_base}/{theme.motif}-sfondo.png?v=20261213"
    attributes = f'{_NOTE_ATTRIBUTE}="{theme.id}" background="{image}"'
    background = (
        f"background-image:url('{image}');background-position:center top;"
        "background-repeat:repeat-y;background-size:100% auto;"
    )
    greeting = _greeting(theme, artwork_base)

    surface = _SURFACE.search(html_body)
    if surface and _FOOTER_SLOT in html_body:
        decorated_surface = surface[0].replace('style="', f'{attributes} style="{background}', 1)
        decorated = html_body[:surface.start()] + decorated_surface + html_body[surface.end():]
        return decorated.replace(_FOOTER_SLOT, greeting, 1)

    # Older queued templates and custom HTML still get the greeting and a full-width background.
    # Keep any inbox preheader outside the background table.
    body = _BODY.search(html_body)
    start = body.end() if body else 0
    preheader = _HIDDEN_PREHEADER.match(html_body, pos=start)
    if preheader:
        start = preheader.end()
    closing_body = _BODY_END.search(html_body, pos=start) if body else None
    end = closing_body.start() if closing_body else len(html_body)
    return (
        html_body[:start]
        + '<table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0">'
        + f'<tr><td {attributes} style="{background}">'
        + html_body[start:end] + greeting + '</td></tr></table>'
        + html_body[end:]
    )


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

    return _decorate(html_body, theme), inline_images
