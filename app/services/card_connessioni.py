"""Draw dynamic fields over the approved Connessioni card template."""

from pathlib import Path

from PIL import Image

from app.services.card_oro_diagonale import _asset, _draw_line

_ASSETS = Path(__file__).resolve().parents[1] / "annual_assets"
CONNESSIONI_CARD_PATH = _ASSETS / "connessioni-card-2027.webp"
CONNESSIONI_WALLET_ART_PATH = _ASSETS / "connessioni-wallet-artwork.webp"
CONNESSIONI_CARD_SIZE = (1000, 640)
_INK = "#FFFFFF"
_GOLD = "#F1C177"


def render_connessioni(
    *, member_full_name: str, association_name: str, card_number: int | str, card_year: int,
) -> Image.Image:
    with Image.open(CONNESSIONI_CARD_PATH, formats=("WEBP",)) as artwork:
        if artwork.size != CONNESSIONI_CARD_SIZE:
            raise ValueError("Invalid Connessioni card artwork size")
        image = artwork.convert("RGBA")

    font_path = _asset("geist.ttf")
    number = str(card_number)
    if number.isascii() and number.isdecimal():
        number = number.zfill(6)
    theme_label = Image.new("RGBA", (290, 32))
    _draw_line(theme_label, f"Tema {card_year} · Connessioni", font_path=font_path,
               size=21, min_size=17, width=280, position=(0, 25), color=_INK, weight=750)
    italic_label = theme_label.transform(
        theme_label.size, Image.Transform.AFFINE, (1, 0.176, -4.4, 0, 1, 0),
        resample=Image.Resampling.BICUBIC,
    )
    image.alpha_composite(italic_label.transpose(Image.Transpose.ROTATE_90), (939, 116))
    _draw_line(image, member_full_name, font_path=font_path, size=64, min_size=29,
               width=620, position=(48, 543), color=_INK, weight=800)
    _draw_line(image, association_name, font_path=font_path, size=33, min_size=22,
               width=620, position=(48, 601), color=_INK, weight=600)
    _draw_line(image, "Tessera n.", font_path=font_path, size=28, min_size=22,
               width=275, position=(952, 501), color=_GOLD, right_aligned=True, weight=600)
    _draw_line(image, number, font_path=_asset("ibm-plex-mono-bold.ttf"), size=58, min_size=24,
               width=275, position=(952, 569), color=_INK, right_aligned=True, tracking=4)
    _draw_line(image, f"Anno {card_year}", font_path=font_path, size=28, min_size=21,
               width=275, position=(952, 618), color=_GOLD, right_aligned=True, weight=750)
    return image
