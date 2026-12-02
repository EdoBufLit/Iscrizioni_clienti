"""Decorative Wallet images in the native poster and generic sizes."""

import io
from functools import lru_cache
import zlib

from PIL import Image, ImageChops, ImageDraw, ImageOps

from app.services.wallet_oro_artwork import render_oro_wallet_artwork

WALLET_IMAGE_SCALES = ((1, ""), (2, "@2x"), (3, "@3x"))
_POSTER_SIZE = (358, 448)
_THUMBNAIL_SIZE = (90, 90)
_WHITE = (255, 255, 255)
_Color = tuple[int, int, int]
_Silhouette = tuple[tuple[int, int], bytes]


def _mix(a: _Color, b: _Color, amount: float) -> _Color:
    return tuple(round(start + (end - start) * amount) for start, end in zip(a, b))


def _surface(
    size: tuple[int, int],
    background: _Color,
    accent: _Color,
    secondary: _Color,
    *,
    pattern: str,
) -> Image.Image:
    width, height = size
    gradient = Image.linear_gradient("L")
    across = gradient.transpose(Image.Transpose.ROTATE_270).resize(size)
    down = gradient.resize(size)
    diagonally = ImageChops.add(across, down, scale=2)
    light = _mix(background, _WHITE, 0.07)
    edge = _mix(background, secondary, 0.22)
    image = ImageOps.colorize(diagonally, light, edge, mid=background)

    def points(*coordinates: tuple[float, float]) -> list[tuple[int, int]]:
        return [(round(x * width), round(y * height)) for x, y in coordinates]

    draw = ImageDraw.Draw(image)
    if pattern == "geometric":
        draw.polygon(points((0, 0), (0.125, 0), (0, 0.10)), fill=accent)
        draw.polygon(points((0, 0), (0.075, 0), (0, 0.06)), fill=secondary)
        draw.polygon(points((0.35, 1), (1, 0.48), (1, 1)), fill=accent)
        lower = points((0.47, 1), (1, 0.575), (1, 1))
        draw.polygon(lower, fill=secondary)
        # A subtle texture stays inside the decorative area at the bottom.
        mask = Image.new("L", size)
        ImageDraw.Draw(mask).polygon(lower, fill=255)
        texture = Image.new("L", size)
        marks = ImageDraw.Draw(texture)
        for offset in range(0, width + height, max(1, round(width * 0.044))):
            marks.line([(offset, 0), (offset - height, height)], fill=28)
        image.paste(accent, (0, 0, width, height), ImageChops.multiply(texture, mask))
    elif pattern == "soft":
        draw.arc(points((0.34, 0.62), (1.24, 1.28)), 181, 286, fill=accent, width=max(1, width // 150))
    return image


def poster_image_assets(
    background: _Color,
    accent: _Color,
    secondary: _Color,
    *,
    pattern: str,
    issuer: Image.Image | None = None,
) -> tuple[tuple[str, bytes], ...]:
    """Render a reusable palette or Oro issuer silhouette, independent of member data."""
    silhouette = None
    if issuer is not None:
        alpha = issuer.getchannel("A")
        silhouette = (alpha.size, zlib.compress(alpha.tobytes(), level=1))
    return _poster_image_assets(background, accent, secondary, pattern, silhouette)


@lru_cache(maxsize=24)
def _poster_image_assets(
    background: _Color,
    accent: _Color,
    secondary: _Color,
    pattern: str,
    silhouette: _Silhouette | None,
) -> tuple[tuple[str, bytes], ...]:
    issuer = None
    if silhouette is not None:
        silhouette_size, compressed_alpha = silhouette
        issuer = Image.new("RGBA", silhouette_size)
        issuer.putalpha(Image.frombytes("L", silhouette_size, zlib.decompress(compressed_alpha)))

    assets = []
    for name, layout, dimensions in (
        ("artwork", "poster", _POSTER_SIZE),
        ("thumbnail", "thumbnail", _THUMBNAIL_SIZE),
    ):
        for scale, suffix in WALLET_IMAGE_SCALES:
            size = (dimensions[0] * scale, dimensions[1] * scale)
            if issuer is not None:
                image = render_oro_wallet_artwork(
                    issuer, size, layout=layout, background=background, accent=accent, secondary=secondary,
                )
            else:
                image = _surface(size, background, accent, secondary, pattern=pattern)
                if layout == "thumbnail":
                    mask = Image.new("L", size)
                    ImageDraw.Draw(mask).rounded_rectangle(
                        (0, 0, size[0] - 1, size[1] - 1), radius=12 * scale, fill=255,
                    )
                    image.putalpha(mask)
            output = io.BytesIO()
            image.save(output, "PNG")
            assets.append((f"{name}{suffix}.png", output.getvalue()))
    return tuple(assets)
