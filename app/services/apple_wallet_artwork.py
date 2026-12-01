"""Decorative Wallet images in the native poster and generic sizes."""

import io
from functools import lru_cache

from PIL import Image, ImageChops, ImageDraw, ImageOps

WALLET_IMAGE_SCALES = ((1, ""), (2, "@2x"), (3, "@3x"))
_POSTER_SIZE = (358, 448)
_THUMBNAIL_SIZE = (90, 90)
_WHITE = (255, 255, 255)
_ORO_IVORY = (247, 236, 219)
_Color = tuple[int, int, int]


def _mix(a: _Color, b: _Color, amount: float) -> _Color:
    return tuple(round(start + (end - start) * amount) for start, end in zip(a, b))


def _surface(
    size: tuple[int, int],
    background: _Color,
    accent: _Color,
    secondary: _Color,
    *,
    oro: bool,
    pattern: str,
) -> Image.Image:
    width, height = size
    gradient = Image.linear_gradient("L")
    across = gradient.transpose(Image.Transpose.ROTATE_270).resize(size)
    down = gradient.resize(size)
    diagonally = ImageChops.add(across, down, scale=2)
    if oro and background == _ORO_IVORY:
        light, edge = (249, 241, 227), (228, 192, 162)
    else:
        light = _mix(background, _WHITE, 0.07)
        edge = _mix(background, secondary, 0.22)
    image = ImageOps.colorize(diagonally, light, edge, mid=background)

    def points(*coordinates: tuple[float, float]) -> list[tuple[int, int]]:
        return [(round(x * width), round(y * height)) for x, y in coordinates]

    draw = ImageDraw.Draw(image)
    if oro or pattern == "geometric":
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


@lru_cache(maxsize=24)
def poster_image_assets(
    background: _Color,
    accent: _Color,
    secondary: _Color,
    *,
    oro: bool,
    pattern: str,
) -> tuple[tuple[str, bytes], ...]:
    """Cache only palette artwork. Logos and member data are composed separately."""
    assets = []
    for name, dimensions in (("artwork", _POSTER_SIZE), ("thumbnail", _THUMBNAIL_SIZE)):
        for scale, suffix in WALLET_IMAGE_SCALES:
            size = (dimensions[0] * scale, dimensions[1] * scale)
            image = _surface(size, background, accent, secondary, oro=oro, pattern=pattern)
            if name == "thumbnail":
                mask = Image.new("L", size)
                ImageDraw.Draw(mask).rounded_rectangle(
                    (0, 0, size[0] - 1, size[1] - 1), radius=12 * scale, fill=255,
                )
                image.putalpha(mask)
            output = io.BytesIO()
            image.save(output, "PNG")
            assets.append((f"{name}{suffix}.png", output.getvalue()))
    return tuple(assets)
