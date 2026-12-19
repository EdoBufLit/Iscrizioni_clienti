"""Shared presentation for service emails; callers retain delivery and text fallbacks."""

from __future__ import annotations

import re
from html import escape
from typing import Iterable
from urllib.parse import urlsplit
from app.services.communication_content import CommunicationDocument, document_email_html
from app.services.brand_palette import (
    BG as BRAND_BG,
    BORDER as BRAND_BORDER,
    DARK_BG,
    DARK_BORDER,
    DARK_ON_PRIMARY,
    DARK_PRIMARY,
    DARK_SURFACE,
    DARK_TEXT,
    DARK_TEXT_MUTED,
    LOGO_BLUE,
    TEXT,
    TEXT_MUTED,
)


def plain_text_to_html(value: str) -> str:
    normalized = value.replace("\r\n", "\n")
    blocks = [block.strip() for block in normalized.split("\n\n")]
    paragraphs = [block for block in blocks if block]
    if not paragraphs:
        return ""
    return "".join(
        f"<p>{escape(paragraph).replace(chr(10), '<br />')}</p>"
        for paragraph in paragraphs
    )


def _text(value: object) -> str:
    return escape(str(value or ""), quote=True)


def _lines(value: object) -> str:
    return _text(value).replace("\r\n", "\n").replace("\r", "\n").replace("\n", "<br>")


def build_system_email_html(
    *,
    title: str,
    body: str,
    preheader: str = "",
    eyebrow: str = "",
    organization_name: str = "",
    cta_url: str = "",
    cta_label: str = "",
    metric_value: str | None = None,
    metric_label: str = "",
    details: Iterable[tuple[str, str]] = (),
    footer: str | None = None,
    content_document: CommunicationDocument | None = None,
) -> str:
    """Render escaped plain text in a responsive, Outlook-compatible table layout.

    No user-authored HTML is accepted. Optional structured content is validated
    and rendered through the communication node allowlist. The primary URL may be HTTP(S) or a
    root-relative application route; other schemes are not rendered as links.
    """
    if content_document is not None:
        body_markup = document_email_html(content_document)
    else:
        normalized_body = body.strip().replace("\r\n", "\n").replace("\r", "\n")
        paragraphs = re.split(r"\n(?:[ \t]*\n)+", normalized_body)
        body_markup = "".join(
            f'<p style="margin:0 0 13px;">{_lines(paragraph)}</p>' for paragraph in paragraphs if paragraph
        )
    url = (cta_url or "").strip()
    try:
        parsed_url = urlsplit(url)
        safe_url = _text(url) if (
            (parsed_url.scheme in {"http", "https"} and parsed_url.netloc)
            or (url.startswith("/") and not url.startswith("//"))
        ) else ""
    except ValueError:
        safe_url = ""
    category = (
        f'<p class="email-accent" style="margin:0 0 12px;color:{LOGO_BLUE};font-size:14px;'
        f'line-height:20px;font-weight:700;">{_text(eyebrow)}</p>'
        if eyebrow else ""
    )
    organization = (
        f'<p class="email-muted" style="margin:12px 0 0;color:{TEXT_MUTED};font-size:14px;line-height:22px;">{_text(organization_name)}</p>'
        if organization_name else ""
    )
    metric = ""
    if metric_value is not None:
        metric = f"""
        <p class="email-accent" style="margin:15px 0 0;color:{LOGO_BLUE};font-size:34px;line-height:40px;font-weight:700;letter-spacing:1px;">{_text(str(metric_value))}</p>
        <p class="email-ink" style="margin:3px 0 0;color:{TEXT};font-size:14px;line-height:21px;font-weight:700;">{_text(metric_label)}</p>"""
    detail_rows = "".join(
        f'<tr><td class="email-rule" style="padding:14px 0;border-bottom:1px solid {BRAND_BORDER};">'
        f'<p class="email-muted" style="margin:0 0 4px;font-size:12px;line-height:18px;color:{TEXT_MUTED};">{_text(label)}</p>'
        f'<p class="email-ink" style="margin:0;font-size:15px;line-height:23px;color:{TEXT};">{_lines(value)}</p>'
        '</td></tr>'
        for label, value in details
    )
    detail_table = (
        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin-top:8px;">{detail_rows}</table>'
        if detail_rows else ""
    )
    cta = ""
    if safe_url and cta_label:
        cta = f"""
        <table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin-top:28px;max-width:100%;">
          <tr><td class="email-button" align="center" bgcolor="{LOGO_BLUE}" style="background-color:{LOGO_BLUE};border-radius:8px;mso-padding-alt:15px 24px;">
            <a class="email-button" href="{safe_url}" style="display:inline-block;padding:15px 24px;border:1px solid {LOGO_BLUE};border-radius:8px;background-color:{LOGO_BLUE};color:#ffffff;font-size:15px;line-height:22px;font-weight:700;text-decoration:none;text-align:center;mso-padding-alt:0;">{_text(cta_label)}</a>
          </td></tr>
        </table>
        <p class="email-muted" style="margin:18px 0 0;color:{TEXT_MUTED};font-size:12px;line-height:19px;">Se il pulsante non funziona, <a class="email-accent" href="{safe_url}" style="color:{LOGO_BLUE};text-decoration:underline;">apri questo link</a>.</p>"""
    footer_text = "Messaggio automatico di servizio da ASSO.N.A.M." if footer is None else footer
    footer_markup = (
        f'<p class="email-muted email-rule" style="margin:18px 0 0;padding-top:12px;border-top:1px solid {BRAND_BORDER};'
        f'color:{TEXT_MUTED};font-size:12px;line-height:20px;">{_lines(footer_text)}</p>'
        if footer_text else ""
    )
    return f"""<!doctype html>
<html lang="it">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light dark">
  <meta name="supported-color-schemes" content="light dark">
  <title>{_text(title)}</title>
  <style>
    :root {{ color-scheme: light dark; supported-color-schemes: light dark; }}
    body, table, td, p, a, h1 {{ font-family: Arial, Helvetica, sans-serif !important; }}
    table {{ border-spacing:0; }}
    @media only screen and (min-width: 620px) {{
      .email-content {{ padding:28px 30px !important; }}
    }}
    @media (prefers-color-scheme: dark) {{
      .email-canvas {{ background-color:{DARK_BG} !important; }}
      .email-card {{ background-color:{DARK_SURFACE} !important; }}
      .email-ink {{ color:{DARK_TEXT} !important; }}
      .email-muted {{ color:{DARK_TEXT_MUTED} !important; }}
      .email-accent {{ color:{DARK_PRIMARY} !important; }}
      .email-rule {{ border-color:{DARK_BORDER} !important; }}
      .email-button {{ background-color:{DARK_PRIMARY} !important; border-color:{DARK_PRIMARY} !important; color:{DARK_ON_PRIMARY} !important; }}
    }}
  </style>
</head>
<body class="email-canvas" style="margin:0;padding:0;width:100%;background-color:{BRAND_BG};color:{TEXT};font-family:Arial,Helvetica,sans-serif;-webkit-text-size-adjust:100%;-ms-text-size-adjust:100%;">
  <div style="display:none;font-size:1px;line-height:1px;color:{BRAND_BG};max-height:0;max-width:0;opacity:0;overflow:hidden;mso-hide:all;">{_text(preheader or title)}</div>
  <table role="presentation" class="email-canvas" width="100%" cellpadding="0" cellspacing="0" border="0" bgcolor="{BRAND_BG}" style="background-color:{BRAND_BG};">
    <tr><td align="center" style="padding:10px 4px;">
      <!--[if mso]><table role="presentation" width="600" cellpadding="0" cellspacing="0" border="0"><tr><td><![endif]-->
      <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="max-width:600px;width:100%;table-layout:fixed;">
        <tr><td class="email-card email-content" data-assonam-email-surface bgcolor="#ffffff"
                style="background-color:#ffffff;border-radius:12px;padding:23px 24px 24px;overflow-wrap:anywhere;word-break:break-word;">
          <p class="email-accent" style="margin:0 0 21px;color:{LOGO_BLUE};font-size:14px;line-height:20px;letter-spacing:1.5px;font-weight:700;">ASSO.N.A.M.</p>
          {category}
          <h1 class="email-ink" style="margin:0;color:{TEXT};font-size:25px;line-height:34px;letter-spacing:-0.4px;font-weight:700;">{_text(title)}</h1>
          {organization}
          {metric}
          <div class="email-ink" style="margin:22px 0 0;color:{TEXT};font-size:16px;line-height:28px;">{body_markup}</div>
          {detail_table}
          {cta}
          {footer_markup}
          <!-- assonam:seasonal-greeting -->
        </td></tr>
      </table>
      <!--[if mso]></td></tr></table><![endif]-->
    </td></tr>
  </table>
</body>
</html>"""
