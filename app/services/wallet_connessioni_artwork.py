"""Connessioni artwork for the native Wallet image slots."""

from functools import lru_cache
import io
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageOps

from app.config import settings
from app.services.card_connessioni import CONNESSIONI_WALLET_ART_PATH
from app.services.card_oro_diagonale import _asset, _draw_line

CONNESSIONI_WALLET_BACKGROUND = "#102635"
CONNESSIONI_WALLET_FOREGROUND = "#FFF4E0"
APPLE_POSTER_SIZE = (358, 448)
APPLE_THUMBNAIL_SIZE = (90, 90)


def _place_mark(image: Image.Image, mark: Image.Image, bounds: tuple[int, int, int, int]) -> None:
    x, y, width, height = bounds
    ink = mark.getbbox()
    if not ink:
        return
    fitted = ImageOps.contain(mark.crop(ink), (width, height), Image.Resampling.LANCZOS)
    image.alpha_composite(fitted, (x + (width - fitted.width) // 2, y + (height - fitted.height) // 2))


def _issuer_path() -> Path:
    if settings.FRONTEND_STATIC_DIR:
        published = Path(settings.FRONTEND_STATIC_DIR) / "logo-transparent.png"
        if published.is_file():
            return published
    return Path(__file__).resolve().parents[2] / "frontend" / "public" / "logo-transparent.png"


def render_connessioni_wallet_artwork(
    size: tuple[int, int], *, layout: str, background: str = CONNESSIONI_WALLET_BACKGROUND,
) -> Image.Image:
    width, height = size
    with Image.open(CONNESSIONI_WALLET_ART_PATH, formats=("WEBP",)) as original:
        image = ImageOps.fit(original.convert("RGBA"), size, Image.Resampling.LANCZOS, centering=(0.50, 0.39))
    # Native fields and the verification QR remain independent of the artwork.
    poster = layout == "poster"
    if poster:
        stops = ((0.0, 0.94), (0.12, 0.22), (0.36, 0.0), (0.55, 0.40), (0.76, 0.94), (1.0, 1.0))
    else:
        stops = ((0.0, 0.67), (0.27, 0.08), (0.44, 0.0), (1.0, 0.0))
    steps = []
    for (a, opacity_a), (b, opacity_b) in zip(stops, stops[1:]):
        start, end = round(a * height), round(b * height)
        steps.extend(round(255 * (opacity_a + (opacity_b - opacity_a) * (y - start) / max(end - start, 1)))
                     for y in range(start, end))
    mask = Image.new("L", (1, height))
    mask.putdata(steps)
    image = Image.composite(Image.new("RGBA", size, background), image, mask.resize(size))

    top = 0.18 if poster else 0.08
    box_height = max(1, round(width * (0.094 if poster else 0.123)))
    y = round(height * top)
    partner_shade = Image.new("L", size)
    ImageDraw.Draw(partner_shade).ellipse(
        (round(width * 0.60), max(0, y - round(width * 0.045)), round(width * 0.97), y + box_height + round(width * 0.05)),
        fill=142,
    )
    partner_shade = partner_shade.filter(ImageFilter.GaussianBlur(radius=width * 0.038))
    image = Image.composite(Image.new("RGBA", size, "#0D202E"), image, partner_shade)
    with Image.open(_issuer_path(), formats=("PNG",)) as issuer:
        _place_mark(image, issuer.convert("RGBA"), (round(width * 0.075), y, round(width * 0.22), box_height))
    with Image.open(_asset("turisport-europe.png"), formats=("PNG",)) as partner:
        _place_mark(image, partner.convert("RGBA"), (round(width * 0.64), y, round(width * 0.285), box_height))
    if layout == "thumbnail":
        thumbnail_mask = Image.new("L", size)
        ImageDraw.Draw(thumbnail_mask).rounded_rectangle((0, 0, width - 1, height - 1), radius=round(width * 0.13), fill=255)
        image.putalpha(thumbnail_mask)
    else:
        font = _asset("cormorant-garamond-bold.ttf")
        _draw_line(image, "ASSO.N.A.M.", font_path=font, size=max(8, round(width * 0.036)),
                   min_size=8, width=round(width * 0.22), position=(round(width * 0.08), y + box_height + round(width * 0.034)),
                   color=CONNESSIONI_WALLET_FOREGROUND)
    return image


@lru_cache(maxsize=24)
def connessioni_wallet_png(size: tuple[int, int], *, layout: str, background: str = CONNESSIONI_WALLET_BACKGROUND) -> bytes:
    output = io.BytesIO()
    artwork = render_connessioni_wallet_artwork(size, layout=layout, background=background)
    (artwork if layout == "thumbnail" else artwork.convert("RGB")).save(output, "PNG")
    return output.getvalue()
