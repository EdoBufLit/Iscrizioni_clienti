from io import BytesIO
import json
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlsplit
from uuid import uuid4

from PIL import Image, ImageChops

from app.config import settings
from app.db import SessionLocal
from app.models import Organization
from app.services.card_design import ORO_DIAGONALE_2027
from app.services.google_wallet_artwork import (
    google_wallet_image_urls,
    render_google_wallet_artwork,
)
from app.services.wallet_oro_artwork import render_oro_wallet_artwork


def _org(**attributes):
    return SimpleNamespace(**({"id": 41, "slug": "artwork-test"} | attributes))


def _render(organization, url):
    path = Path(urlsplit(url).path)
    artwork = render_google_wallet_artwork(organization, path.parent.name, path.stem)
    assert artwork is not None
    with Image.open(BytesIO(artwork)) as image:
        return image.copy()


def test_oro_wallet_uses_provider_sizes_palette_and_legacy_fallback(oro_diagonale_clock):
    org = _org()
    legacy = google_wallet_image_urls(org, base_url="")
    assert set(legacy) == {"logo"}
    assert "/legacy-logo/" in legacy["logo"]
    urls = google_wallet_image_urls(org, base_url="https://assonam.test", design_variant=ORO_DIAGONALE_2027)
    assert set(urls) == {"logo", "hero"}
    assert urls["logo"].startswith("https://assonam.test/api/wallet/artwork/41/oro-logo/")
    logo = _render(org, urls["logo"])
    hero = _render(org, urls["hero"])
    assert logo.size == (660, 660)
    assert logo.getpixel((0, 0)) == (247, 236, 219)
    bounds = ImageChops.difference(logo, Image.new("RGB", logo.size, "#F7ECDB")).getbbox()
    assert bounds is not None
    assert max(((x - 330) ** 2 + (y - 330) ** 2) ** .5 for x in bounds[::2] for y in bounds[1::2]) < 330
    assert hero.size == (1032, 812)
    previous_url = urls["hero"].rsplit("/", 1)[0] + "/040ad669d97a5427c2afa504.png"
    assert previous_url != urls["hero"]
    previous = _render(org, previous_url)
    assert previous.getpixel((8, 8)) == (133, 75, 50)
    assert previous.getpixel((1024, 800)) == (43, 23, 17)
    assert ImageChops.difference(hero, previous).getbbox() is not None
    red, green, blue = hero.getpixel((1024, 800))
    assert 38 <= red < 70 and red > green > blue


def test_oro_artwork_embosses_the_full_mark_and_keeps_native_field_space():
    assets = Path(__file__).resolve().parents[1] / "frontend" / "public"
    with Image.open(assets / "logo-transparent.png") as issuer:
        for layout, size in (("poster", (716, 896)), ("hero", (1032, 812)), ("thumbnail", (180, 180))):
            image = render_oro_wallet_artwork(issuer, size, layout=layout)
            no_mark = render_oro_wallet_artwork(None, size, layout=layout)
            bounds = ImageChops.difference(image.convert("RGB"), no_mark.convert("RGB")).getbbox()
            assert bounds is not None
            left, top, right, bottom = bounds
            assert 0 < left < right < size[0] and 0 < top < bottom < size[1]
            assert right - left > size[0] * 0.4
            if layout == "poster":
                assert 0.2 * size[1] < top < bottom < 0.65 * size[1]
                wordmark_start = round(0.6 * size[1])
                wordmark = ImageChops.difference(
                    image.crop((0, wordmark_start, size[0], size[1])).convert("RGB"),
                    no_mark.crop((0, wordmark_start, size[0], size[1])).convert("RGB"),
                )
                text_left, text_top, text_right, text_bottom = wordmark.getbbox()
                assert 0 < text_top < text_bottom
                assert abs(text_left + text_right - size[0]) <= 2
                with Image.open(assets / "card-art" / "oro-diagonale-wallet-poster.png") as preview:
                    difference = ImageChops.difference(image.convert("RGB"), preview.convert("RGB"))
                    difference_bounds = difference.getbbox()
                    if difference_bounds is not None:
                        # FreeType antialiasing can vary slightly across runner
                        # platforms; the mark and background must stay identical.
                        assert difference_bounds[1] >= wordmark_start
                        changed_pixels = sum(
                            count
                            for count, pixel in difference.getcolors(
                                maxcolors=size[0] * size[1]
                            )
                            if pixel != (0, 0, 0)
                        )
                        assert changed_pixels <= round(size[0] * size[1] * 0.01)
            elif layout == "thumbnail":
                assert image.getpixel((0, 0))[3] == 0
                assert image.getpixel((90, 90))[3] == 255


def test_upload_precedence_keeps_entire_wide_logo_and_tall_hero(tmp_path, monkeypatch, oro_diagonale_clock):
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path))
    owned = tmp_path / "org" / "41" / "wallet"
    owned.mkdir(parents=True)
    Image.new("RGB", (800, 200), "#F30050").save(owned / "long-logo.png")
    Image.new("RGB", (200, 1500), "#810CFA").save(owned / "tall-hero.png")
    org = _org(
        wallet_logo_url="/uploads/org/41/wallet/long-logo.png",
        wallet_hero_image_url="/uploads/org/41/wallet/tall-hero.png",
        wallet_bg_color="#203040",
    )
    urls = google_wallet_image_urls(org, base_url="", design_variant=ORO_DIAGONALE_2027)
    assert "/uploaded-logo/" in urls["logo"]
    assert "/uploaded-hero/" in urls["hero"]
    logo = _render(org, urls["logo"])
    hero = _render(org, urls["hero"])
    assert ImageChops.difference(logo, Image.new("RGB", logo.size, "white")).getbbox() == (115, 276, 545, 384)
    assert ImageChops.difference(hero, Image.new("RGB", hero.size, "#203040")).getbbox() == (470, 60, 562, 752)
    preview = google_wallet_image_urls(org, base_url="", design_variant=ORO_DIAGONALE_2027, include_overrides=False)
    assert "/oro-logo/" in preview["logo"]
    assert "/oro-hero/" in preview["hero"]


def test_custom_design_and_local_club_brand_follow_saved_card(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path))
    Image.new("RGB", (600, 41), "#0BCC78").save(tmp_path / "club.png")
    legacy = _org(logo_path="club.png")
    assert "/legacy-logo/" in google_wallet_image_urls(legacy, base_url="")["logo"]
    org = _org(
        logo_path="club.png",
        card_style_json=json.dumps({
            "primary_color": "#184862",
            "secondary_color": "#103245",
            "accent_color": "#E47B44",
            "surface_pattern": "none",
            "logo_mode": "visible",
            "logo_position": "bottom-right",
        }),
    )
    urls = google_wallet_image_urls(org, base_url="")
    logo = _render(org, urls["logo"])
    hero = _render(org, urls["hero"])
    assert "/custom-logo/" in urls["logo"]
    assert "/custom-hero/" in urls["hero"]
    assert logo.getpixel((330, 330)) == (11, 204, 120)
    assert hero.getpixel((0, 0)) == (16, 50, 69)
    pixels = hero.get_flattened_data()
    assert (11, 204, 120) in pixels  # Club logo.
    assert any(g < 170 and b > 110 and b > r + 30 for r, g, b in pixels)  # ASSONAM's blue emblem.


def test_uploaded_svg_is_padded_after_proportional_rasterization(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path))
    owned = tmp_path / "org" / "41" / "wallet"
    owned.mkdir(parents=True)
    (owned / "wide.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="360" height="60" viewBox="0 0 360 60">'
        '<rect width="360" height="60" fill="#061F63"/>'
        '<rect width="35" height="60" fill="#CB3311"/>'
        '<rect x="325" width="35" height="60" fill="#117933"/>'
        '</svg>',
        encoding="utf-8",
    )
    org = _org(wallet_logo_url="/uploads/org/41/wallet/wide.svg")
    artwork = _render(org, google_wallet_image_urls(org, base_url="")["logo"])
    bounds = ImageChops.difference(artwork, Image.new("RGB", artwork.size, "white")).getbbox()
    assert bounds is not None
    left, top, right, bottom = bounds
    assert right - left == 430
    assert 68 <= bottom - top <= 76
    assert artwork.getpixel((left + 10, 330)) == (203, 51, 17)
    assert artwork.getpixel((right - 10, 330)) == (17, 121, 51)


def test_other_tenant_and_private_upload_paths_cannot_be_rendition_sources(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path))
    other_wallet = tmp_path / "org" / "42" / "wallet"
    other_wallet.mkdir(parents=True)
    Image.new("RGB", (300, 300), "#29FB7E").save(other_wallet / "restricted.png")
    org = _org(
        card_logo_url="/uploads/org/41/wallet/../../42/wallet/restricted.png",
        wallet_logo_url="/uploads/org/42/wallet/restricted.png",
        wallet_hero_image_url="/uploads/org/42/wallet/restricted.png",
        logo_path="org/42/wallet/restricted.png",
    )
    urls = google_wallet_image_urls(org, base_url="")
    assert "/custom-logo/" in urls["logo"]
    assert "/custom-hero/" in urls["hero"]
    assert (41, 251, 126) not in _render(org, urls["logo"]).get_flattened_data()
    assert (41, 251, 126) not in _render(org, urls["hero"]).get_flattened_data()


def test_protected_brand_and_external_overrides_preserve_existing_google_urls():
    org = _org(slug="golden-age-club", card_style_json='{"primary_color":"#408020"}')
    assert google_wallet_image_urls(org, base_url="https://assonam.test") == {}
    org.wallet_logo_url = "https://cdn.example.test/logo.png"
    org.wallet_hero_image_url = "https://cdn.example.test/hero.png"
    assert google_wallet_image_urls(org, base_url="https://assonam.test") == {
        "logo": org.wallet_logo_url, "hero": org.wallet_hero_image_url,
    }


def test_public_wallet_rendition_rejects_stale_urls_and_returns_png_etag(client, oro_diagonale_clock):
    with SessionLocal() as db:
        org = Organization(name="Wallet artwork", slug=f"wallet-artwork-{uuid4().hex}", is_active=True)
        db.add(org)
        db.commit()
        standard = google_wallet_image_urls(org, base_url="", design_variant=ORO_DIAGONALE_2027)["hero"]
        oro_diagonale_clock("2026-12-31T22:59:59+00:00")
        before_launch = client.get(standard)
        assert before_launch.status_code == 404
        assert before_launch.headers["cache-control"] == "no-store"

        oro_diagonale_clock("2026-12-31T23:00:00+00:00")
        response = client.get(standard)
        assert response.status_code == 200
        assert response.headers["content-type"] == "image/png"
        assert response.headers["cache-control"].startswith("public")
        assert response.headers["cross-origin-resource-policy"] == "cross-origin"
        head = client.head(standard)
        assert head.status_code == 200 and head.content == b""
        assert int(head.headers["content-length"]) == len(response.content)
        matching = client.get(standard, headers={"If-None-Match": response.headers["etag"]})
        assert matching.status_code == 304
        assert matching.headers["cache-control"].startswith("public")
        assert matching.headers["cross-origin-resource-policy"] == "cross-origin"
        invalid = client.get(str(Path(standard).parent.as_posix()) + "/bad.png")
        assert invalid.status_code == 404
        assert invalid.headers["cache-control"] == "no-store"
        assert invalid.headers["cross-origin-resource-policy"] == "same-origin"

        org.card_style_json = '{"primary_color":"#334422"}'
        db.commit()
        custom = google_wallet_image_urls(org, base_url="")["hero"]
        assert client.get(standard).status_code == 404
        assert client.get(custom).status_code == 200
        org.is_active = False
        db.commit()
        assert client.get(custom).status_code == 404
