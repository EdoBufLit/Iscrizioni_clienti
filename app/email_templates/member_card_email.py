import html
from pathlib import Path

from app.services.card_design import DEDICATED_ASSOCIATION, DEDICATED_CARD_PALETTE

_APPLE_WALLET_BADGE_FILENAME = "apple-wallet-badge-it.png"
_GOOGLE_WALLET_BADGE_FILENAME = "google-wallet-badge-it.png"
_PDF_DOWNLOAD_ICON_FILENAME = "pdf-download-icon.png"
_PUBLIC_DIR = Path(__file__).resolve().parents[2] / "frontend" / "public"


def _inline_image_source(
    filename: str,
    cid: str,
    add_url: str | None,
    *,
    frontend_base_url: str,
    inline_images: list[dict],
) -> str | None:
    if not add_url:
        return None
    try:
        data = (_PUBLIC_DIR / filename).read_bytes()
    except OSError:
        return f"{frontend_base_url.rstrip('/')}/{filename}"
    inline_images.append({
        "cid": cid,
        "content_type": "image/png",
        "data": data,
        "filename": filename,
    })
    return f"cid:{cid}"


def apple_wallet_email_badge_source(
    add_url: str | None,
    *,
    frontend_base_url: str,
    inline_images: list[dict],
) -> str | None:
    return _inline_image_source(
        _APPLE_WALLET_BADGE_FILENAME,
        "apple_wallet_badge@assonam",
        add_url,
        frontend_base_url=frontend_base_url,
        inline_images=inline_images,
    )


def google_wallet_email_badge_source(
    add_url: str | None,
    *,
    frontend_base_url: str,
    inline_images: list[dict],
) -> str | None:
    return _inline_image_source(
        _GOOGLE_WALLET_BADGE_FILENAME,
        "google_wallet_badge@assonam",
        add_url,
        frontend_base_url=frontend_base_url,
        inline_images=inline_images,
    )


def pdf_download_icon_source(
    download_url: str | None,
    *,
    frontend_base_url: str,
    inline_images: list[dict],
) -> str | None:
    return _inline_image_source(
        _PDF_DOWNLOAD_ICON_FILENAME,
        "pdf_download_icon@assonam",
        download_url,
        frontend_base_url=frontend_base_url,
        inline_images=inline_images,
    )


def _escaped(value: object) -> str:
    return html.escape(str(value or "").strip())


def _badge_action(url: str, badge_url: str, alt: str, width: int, height: int, css_class: str) -> str:
    if not url:
        return ""
    content = f'<span style="text-decoration:underline;">{_escaped(alt)}</span>'
    if badge_url:
        content = f"""<img src="{badge_url}" alt="{_escaped(alt)}" width="{width}" height="{height}"
             style="display:inline-block;vertical-align:middle;width:{width}px;height:{height}px;max-width:100%;border:0;">"""
    return f"""<p class="{css_class}" style="margin:5px 0 0;text-align:center;">
      <a class="member-link" href="{url}"
         style="display:inline-block;color:#174d9d;font-size:12px;line-height:17px;text-decoration:none;">{content}</a>
    </p>"""


def _apple_wallet_action(url: str, badge_url: str) -> str:
    return _badge_action(url, badge_url, "Aggiungi a Apple Wallet", 139, 44, "member-apple-badge")


def _google_wallet_action(url: str, badge_url: str) -> str:
    return _badge_action(url, badge_url, "Aggiungi a Google Wallet", 280, 44, "member-google-badge")


def _pdf_download_action(url: str, icon_url: str) -> str:
    if not url:
        return ""
    icon = ""
    if icon_url:
        icon = f"""<img src="{icon_url}" alt="" width="22" height="22"
             style="display:inline-block;vertical-align:middle;width:22px;height:22px;border:0;"> """
    return f"""<p class="member-pdf-badge" style="margin:5px 0 0;text-align:center;">
      <a class="member-link" href="{url}"
         style="display:inline-block;min-width:245px;background-color:#111827;color:#ffffff;
                border:1px solid #111827;border-radius:8px;padding:9px 18px;
                font-size:15px;line-height:22px;font-weight:700;text-decoration:none;">{icon}Scarica il PDF</a>
    </p>"""


def _secondary_link(url: str, label: str) -> str:
    return f"""<a class="member-link" href="{url}" style="display:inline-block;margin:0 16px 5px 0;
                   color:#174d9d;font-size:14px;line-height:22px;text-decoration:underline;">{label}</a>"""


def build_member_card_email(
    *,
    member_full_name: str,
    organization_name: str,
    club_display_name: str,
    organization_slug: str | None = None,
    card_number: int | str,
    card_year: int,
    verification_url: str,
    download_url: str,
    magic_link_url: str,
    assonam_logo_url: str,
    qr_image_url: str,
    organization_logo_url: str | None = None,
    card_image_cid: str | None = None,
    qr_image_cid: str | None = None,
    header_title: str | None = None,
    header_subtitle: str | None = None,
    access_email_hint: str | None = None,
    google_wallet_add_url: str | None = None,
    apple_wallet_add_url: str | None = None,
    apple_wallet_badge_url: str | None = None,
    google_wallet_badge_url: str | None = None,
    pdf_download_icon_url: str | None = None,
    card_view_url: str | None = None,
    statute_url: str | None = None,
    design_variant: str | None = None,
    valid_until_text: str | None = None,
    valid_from_text: str | None = None,
    member_first_name: str | None = None,
) -> tuple[str, str]:
    """Render the member card with the original links and a plain-text alternative."""
    association = club_display_name or organization_name or "la tua associazione"
    title = (header_title or "").strip() or f"La tua tessera {card_year} è pronta"
    subtitle = (header_subtitle or "").strip()
    greeting_name = (member_first_name or "").strip()
    greeting = f"Ciao {greeting_name}, ecco la tua tessera per {association}." if greeting_name else f"Ciao, ecco la tua tessera per {association}."
    valid_from = (valid_from_text or "").strip()
    valid_until = (valid_until_text or "").strip()
    if valid_from and valid_until:
        validity = f"Valida dal {valid_from} al {valid_until}"
    elif valid_until:
        validity = f"Valida fino al {valid_until}"
    else:
        validity = f"Valida dal {valid_from}" if valid_from else ""

    secondary = [
        (magic_link_url, "Area riservata"),
        (card_view_url, "Apri tessera"),
        (statute_url, "Scarica lo statuto"),
    ]
    primary = [
        (apple_wallet_add_url, "Aggiungi a Apple Wallet"),
        (google_wallet_add_url, "Aggiungi a Google Wallet (Android)"),
        (download_url, "Scarica tessera (PDF)"),
        (verification_url, "Verifica tessera"),
    ]
    used_urls = set()
    action_lines = []
    for raw_url, label in (*primary, *secondary):
        url = (raw_url or "").strip()
        if url and url not in used_urls:
            action_lines.append(f"{label}: {url}")
            used_urls.add(url)
    access_hint = f"Per accedere, usa l’indirizzo {access_email_hint}." if access_email_hint else ""
    text_body = "\n\n".join(
        paragraph for paragraph in (
            "\n".join(filter(None, (title, greeting, subtitle))),
            "\n".join(filter(None, (f"Socio: {member_full_name}", f"Associazione: {association}",
                                     f"Tessera n.: {card_number}", f"Anno: {card_year}", validity))),
            "\n".join(action_lines),
            access_hint,
        ) if paragraph
    ) + "\n"

    logo_url = organization_logo_url or assonam_logo_url
    card_alt = _escaped(f"Tessera {card_year} di {member_full_name}, n. {card_number}, {association}")
    if card_image_cid:
        card_visual = f"""<img src="cid:{_escaped(card_image_cid)}" alt="{card_alt}" width="542"
           style="display:block;width:100%;max-width:542px;height:auto;border:0;border-radius:10px;">"""
    else:
        dedicated = design_variant == DEDICATED_ASSOCIATION
        palette = DEDICATED_CARD_PALETTE if dedicated else {
            "primary_color": "#eaf2ff", "text_color": "#1b2b40", "accent_color": "#1853a6",
        }
        ink_class = "" if dedicated else "member-ink"
        card_logo = f"""<img src="{_escaped(logo_url)}" alt="" width="96"
                          style="display:block;max-width:96px;height:auto;max-height:48px;border:0;">""" if logo_url else ""
        card_visual = f"""<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">
          <tr><td class="{'' if dedicated else 'member-panel'}" bgcolor="{palette['primary_color']}"
                  style="background-color:{palette['primary_color']};border-radius:10px;padding:17px 19px;">
            <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">
              <tr><td valign="middle">{card_logo}</td>
                <td valign="middle" align="right" width="82"><p class="{'' if dedicated else 'member-link'}"
                    style="margin:0;color:{palette['accent_color']};font-size:27px;font-weight:700;line-height:34px;">{_escaped(card_year)}</p></td></tr>
            </table>
            <p class="{ink_class}" style="margin:15px 0 0;color:{palette['text_color']};font-size:23px;font-weight:700;line-height:29px;">{_escaped(member_full_name)}</p>
            <p class="{ink_class}" style="margin:4px 0 0;color:{palette['text_color']};font-size:14px;line-height:20px;">{_escaped(association)}<br>Tessera n. {_escaped(card_number)}</p>
          </td></tr>
        </table>"""
    validity_note = f"""<p class="member-muted" style="margin:9px 0 0;color:#526174;font-size:13px;
                         line-height:20px;">{_escaped(validity)}</p>""" if validity else ""

    wallet_and_download = (
        _apple_wallet_action(_escaped(apple_wallet_add_url), _escaped(apple_wallet_badge_url))
        + _google_wallet_action(_escaped(google_wallet_add_url), _escaped(google_wallet_badge_url))
        + _pdf_download_action(_escaped(download_url), _escaped(pdf_download_icon_url))
    )
    qr_src = f"cid:{_escaped(qr_image_cid)}" if qr_image_cid else _escaped(qr_image_url)
    qr_image = ""
    if qr_src:
        qr_full_size = _escaped(qr_image_url)
        qr_picture = f"""<img src="{qr_src}" width="128" height="128" alt="QR di verifica della tessera" class="member-qr-img"
             style="display:block;width:128px;height:128px;border:4px solid #ffffff;border-radius:5px;background-color:#ffffff;">"""
        if qr_full_size:
            qr_picture = f'<a href="{qr_full_size}" style="display:block;text-decoration:none;" title="Apri il QR a dimensione intera">{qr_picture}</a>'
        qr_image = f'<td width="136" valign="middle" class="member-qr-cell" style="padding:0 12px 0 0;">{qr_picture}</td>'
    qr_help = (
        "Mostra questo QR all’ingresso per verificare la tessera."
        if qr_src else "Apri la verifica per consultare lo stato della tessera."
    )
    verification_link = _secondary_link(_escaped(verification_url), "Verifica tessera") if verification_url else ""
    secondary_links = []
    used_urls = {_escaped(url) for url, _ in primary if url}
    for url, label in secondary:
        escaped_url = _escaped(url)
        if escaped_url and escaped_url not in used_urls:
            secondary_links.append(_secondary_link(escaped_url, label))
            used_urls.add(escaped_url)
    footer = ""
    if secondary_links or access_hint:
        footer = f"""<tr><td class="member-footer member-rule" style="padding:15px 28px 20px;border-top:1px solid #dfe7ef;">
            {"".join(secondary_links)}
            {f'<p class="member-muted" style="margin:4px 0 0;font-size:12px;line-height:18px;color:#526174;overflow-wrap:anywhere;word-break:break-word;">{_escaped(access_hint)}</p>' if access_hint else ""}
          </td></tr>"""
    subtitle_note = f"""<p class="member-muted" style="margin:6px 0 0;color:#526174;font-size:14px;line-height:21px;">{_escaped(subtitle)}</p>""" if subtitle else ""

    html_body = f"""<!doctype html>
<html lang="it">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light dark">
  <meta name="supported-color-schemes" content="light dark">
  <title>{_escaped(title)}</title>
  <style>
    :root {{ color-scheme:light dark; supported-color-schemes:light dark; }}
    body, table, td, p, a, h1 {{ font-family:Arial, Helvetica, sans-serif !important; }}
    @media only screen and (max-width: 470px) {{
      .member-outer {{ padding:12px 6px !important; }}
      .member-content, .member-footer {{ padding-left:14px !important; padding-right:14px !important; }}
      .member-title {{ font-size:24px !important; line-height:29px !important; }}
      .member-qr-cell {{ width:112px !important; padding-right:10px !important; }}
      .member-qr-img {{ width:104px !important; height:104px !important; }}
    }}
    @media (prefers-color-scheme: dark) {{
      .member-canvas {{ background-color:#101a2b !important; }}
      .member-surface {{ background-color:#19263a !important; border-color:#35435b !important; }}
      .member-panel {{ background-color:#223753 !important; }}
      .member-ink {{ color:#f1f5fb !important; }}
      .member-muted {{ color:#bdcadc !important; }}
      .member-link {{ color:#a5c4ff !important; }}
      .member-rule {{ border-color:#35435b !important; }}
    }}
  </style>
</head>
<body class="member-canvas" style="margin:0;background-color:#f1f5fa;color:#172b4d;font-family:Arial,Helvetica,sans-serif;-webkit-text-size-adjust:100%;-ms-text-size-adjust:100%;">
  <div style="display:none;font-size:1px;color:#f1f5fa;max-height:0;max-width:0;opacity:0;overflow:hidden;mso-hide:all;">{_escaped(title)}</div>
  <table role="presentation" class="member-canvas" width="100%" cellpadding="0" cellspacing="0" border="0" bgcolor="#f1f5fa" style="background-color:#f1f5fa;">
    <tr><td class="member-outer" align="center" style="padding:26px 14px;">
      <!--[if mso]><table role="presentation" width="600" cellpadding="0" cellspacing="0" border="0"><tr><td><![endif]-->
      <table role="presentation" class="member-surface" width="100%" cellpadding="0" cellspacing="0" border="0" bgcolor="#ffffff"
             style="width:100%;max-width:600px;table-layout:fixed;background-color:#ffffff;border:1px solid #dfe7ef;border-radius:16px;">
        <tr><td class="member-content" style="padding:23px 28px 18px;overflow-wrap:anywhere;word-break:break-word;">
          <h1 class="member-title member-ink" style="margin:0;color:#172b4d;font-size:29px;line-height:35px;font-weight:700;">{_escaped(title)}</h1>
          <p class="member-ink" style="margin:8px 0 0;color:#172b4d;font-size:16px;line-height:23px;">{_escaped(greeting)}</p>
          {subtitle_note}
          <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin-top:17px;">
            <tr><td>{card_visual}{validity_note}</td></tr>
          </table>
          <div style="padding:8px 0 0;">{wallet_and_download}</div>
          <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin-top:19px;">
            <tr>{qr_image}<td valign="middle" style="overflow-wrap:normal;word-break:normal;">
              <p class="member-muted" style="margin:0 0 3px;color:#526174;font-size:14px;line-height:21px;">{qr_help}</p>
              {verification_link}
            </td></tr>
          </table>
        </td></tr>
        {footer}
      </table>
      <!--[if mso]></td></tr></table><![endif]-->
    </td></tr>
  </table>
</body>
</html>"""
    return text_body, html_body
