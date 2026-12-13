from datetime import datetime, timezone
from types import SimpleNamespace

from app.email_templates.member_card_email import build_member_card_email
from app.services.member_card_delivery import member_card_email_validity


_BASE = "https://assonam.test"


def _render(**overrides):
    return build_member_card_email(**{
        "member_first_name": "Mario",
        "member_full_name": "Mario Rossi",
        "organization_name": "Circolo Demo",
        "club_display_name": "Circolo Demo",
        "card_number": "027314",
        "card_year": 2027,
        "verification_url": f"{_BASE}/verifica",
        "download_url": f"{_BASE}/tessera.pdf",
        "magic_link_url": f"{_BASE}/area",
        "assonam_logo_url": f"{_BASE}/logo.png",
        "qr_image_url": f"{_BASE}/qr.png",
        **overrides,
    })


def test_member_card_keeps_the_three_primary_actions_and_secondary_links():
    apple = f"{_BASE}/apple"
    google = f"{_BASE}/google"
    text, html = _render(
        card_image_cid="card@assonam",
        qr_image_cid="qr@assonam",
        apple_wallet_add_url=apple,
        apple_wallet_badge_url="cid:apple@assonam",
        google_wallet_add_url=google,
        google_wallet_badge_url="cid:google@assonam",
        pdf_download_icon_url="cid:pdf-icon@assonam",
        card_view_url=f"{_BASE}/tessera",
        statute_url=f"{_BASE}/statuto",
        valid_from_text="02/01/2027",
        valid_until_text="01/01/2028",
    )
    assert "La tua tessera 2027 è pronta" in html
    assert "Ciao Mario, ecco la tua tessera per Circolo Demo." in html
    assert "Valida dal 02/01/2027 al 01/01/2028" in html and "Valida dal 02/01/2027 al 01/01/2028" in text
    assert 'src="cid:card@assonam"' in html
    assert 'src="cid:qr@assonam"' in html
    assert 'src="cid:apple@assonam"' in html
    assert 'src="cid:google@assonam"' in html
    assert 'src="cid:pdf-icon@assonam"' in html
    apple_markup = html.split('<p class="member-apple-badge"', 1)[1].split("</p>", 1)[0]
    assert f'href="{apple}"' in apple_markup and 'alt="Aggiungi a Apple Wallet"' in apple_markup
    assert "text-align:center" in apple_markup and "Apri su iPhone" not in apple_markup
    assert "background" not in apple_markup and "border:1px" not in apple_markup
    google_markup = html.split('<p class="member-google-badge"', 1)[1].split("</p>", 1)[0]
    assert f'href="{google}"' in google_markup and 'alt="Aggiungi a Google Wallet"' in google_markup
    assert "text-align:center" in google_markup
    pdf_markup = html.split('<p class="member-pdf-badge"', 1)[1].split("</p>", 1)[0]
    assert f'href="{_BASE}/tessera.pdf"' in pdf_markup and "Scarica il PDF" in pdf_markup
    assert "text-align:center" in pdf_markup
    primary = (apple, google, f"{_BASE}/tessera.pdf")
    assert sorted(primary, key=lambda url: html.index(f'href="{url}"')) == list(primary)
    for path in ("/apple", "/google", "/tessera.pdf", "/area", "/tessera", "/statuto", "/verifica"):
        assert html.count(f'href="{_BASE}{path}"') == 1
        assert f": {_BASE}{path}\n" in text
    assert "Courier New" not in html and "#1a0009" not in html


def test_card_fallback_exposes_dynamic_fields_and_deduplicates_an_account_link():
    text, html = _render(
        member_full_name="Mario <Rossi>", club_display_name="Club & amici",
        card_view_url=f"{_BASE}/area", apple_wallet_add_url=f"{_BASE}/apple",
    )
    assert "Mario &lt;Rossi&gt;" in html
    assert "Club &amp; amici" in html
    assert "Tessera n. 027314" in html and "Anno: 2027" in text
    assert html.count(f'href="{_BASE}/area"') == 1
    assert f'href="{_BASE}/apple"' in html and "Aggiungi a Apple Wallet" in html
    assert html.count('class="member-apple-badge"') == 1
    assert "Aggiungi a Google Wallet" not in html
    assert 'class="member-pdf-badge"' in html and "Scarica il PDF" in html


def test_member_card_validity_formats_real_temporary_times_in_rome():
    member = SimpleNamespace(
        membership_type="temporary",
        valid_from=datetime(2027, 7, 4, 17, 15, tzinfo=timezone.utc),
        valid_until=datetime(2027, 7, 4, 21, 15, tzinfo=timezone.utc),
        card_year=2027,
    )
    assert member_card_email_validity(member) == ("04/07/2027 19:15", "04/07/2027 23:15")
