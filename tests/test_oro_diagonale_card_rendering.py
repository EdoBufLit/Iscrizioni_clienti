import io

import pytest
from PIL import Image, ImageChops

from app.services import card_image, card_oro_diagonale, card_pdf
from app.services.card_design import ORO_DIAGONALE_2027

_FRONT_FIELDS = {
    "member_full_name": "Giulia Bianchi",
    "organization_name": "Circolo Culturale San Lorenzo",
    "club_display_name": "Circolo Culturale San Lorenzo",
    "organization_slug": "circolo-san-lorenzo",
    "card_number": 27314,
    "card_year": 2027,
    "card_status": "attiva",
    "org_logo_path": None,
    "assonam_logo_path": None,
}


def _front(**changes):
    return card_image.generate_card_image_bytes(**{**_FRONT_FIELDS, **changes})


def _pixel_difference(before: Image.Image, after: Image.Image, box):
    return ImageChops.difference(
        before.crop(box).convert("RGB"), after.crop(box).convert("RGB")
    ).getbbox()


def test_oro_diagonale_draws_each_field_on_the_approved_artwork():
    asset = card_oro_diagonale._asset("oro-diagonale-2027.png")
    with Image.open(asset) as artwork, Image.open(io.BytesIO(_front(
        design_variant=ORO_DIAGONALE_2027
    ))) as front:
        assert artwork.size == front.size == (1712, 1080)
        assert _pixel_difference(artwork, front, (0, 0, 1712, 600)) is None
        assert _pixel_difference(artwork, front, (239, 610, 1200, 777))
        assert _pixel_difference(artwork, front, (239, 835, 1070, 935))
        assert _pixel_difference(artwork, front, (1220, 920, 1640, 1020))
        assert artwork.convert("RGBA").getpixel((0, 0)) == front.getpixel((0, 0))


def test_long_member_and_association_names_stay_in_their_fields():
    short_front = _front(design_variant=ORO_DIAGONALE_2027)
    long_front = _front(
        design_variant=ORO_DIAGONALE_2027,
        member_full_name="Élisabeth  García D'Annunzio-Montefalcone " * 12,
        club_display_name="Associazione ricreativa culturale internazionale Valle del Sole " * 12,
    )
    with Image.open(io.BytesIO(short_front)) as before, Image.open(io.BytesIO(long_front)) as after:
        assert _pixel_difference(before, after, (0, 0, 1712, 600)) is None
        assert _pixel_difference(before, after, (239, 610, 1200, 779))
        assert _pixel_difference(before, after, (239, 833, 1070, 936))
        assert _pixel_difference(before, after, (0, 610, 230, 936)) is None
        assert _pixel_difference(before, after, (1070, 833, 1712, 1080)) is None


def test_email_uses_compact_asset_at_previous_inline_card_size():
    variant = ORO_DIAGONALE_2027
    front = _front(design_variant=variant)
    email_front = _front(design_variant=variant, email_preview=True)
    with Image.open(io.BytesIO(email_front)) as image:
        assert image.size == (856, 540)
    assert len(email_front) < len(front) / 2
    assert _front(email_preview=True) == _front()


@pytest.mark.parametrize(
    "restriction",
    [
        {"card_year": 2026},
        {"organization_slug": "golden-age-club"},
        {"organization_slug": "oasi-2"},
        {"card_style": {"primary_color": "#102030"}},
    ],
)
def test_2027_artwork_leaves_other_designs_unchanged(restriction):
    assert _front(design_variant=ORO_DIAGONALE_2027, **restriction) == _front(**restriction)


def test_missing_new_artwork_falls_back_to_standard_card(monkeypatch):
    def missing_artwork(**kwargs):
        raise FileNotFoundError

    monkeypatch.setattr(card_image, "render_oro_diagonale", missing_artwork)
    assert _front(design_variant=ORO_DIAGONALE_2027) == _front()


def test_pdf_uses_approved_front_and_existing_qr_back(monkeypatch):
    variant = ORO_DIAGONALE_2027
    url = "https://cards.example.test/api/cards/verify/synthetic"
    expected_front = _front(design_variant=variant, card_status="non_attiva")
    expected_back = card_image.generate_card_back_image_bytes(
        **{
            key: value
            for key, value in _FRONT_FIELDS.items()
            if key not in {"club_display_name", "card_status"}
        },
        verification_url=url,
        card_status="non_attiva",
        valid_until_text="01/01/2028",
    )
    pages = []
    image_reader = card_pdf.ImageReader

    def capture_page(source):
        pages.append(source.getvalue())
        return image_reader(source)

    monkeypatch.setattr(card_pdf, "ImageReader", capture_page)
    result = card_pdf.generate_card_pdf_bytes(
        **{**_FRONT_FIELDS, "card_status": "non_attiva"},
        verification_url=url,
        valid_until_text="01/01/2028",
        design_variant=variant,
    )
    assert result.startswith(b"%PDF-")
    assert pages == [expected_front, expected_back]
