"""The Oro diagonale finish adapted to each Wallet artwork slot."""

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from app.services.card_oro_diagonale import _asset

_Color = tuple[int, int, int]
_Box = tuple[float, float, float, float]
_WHITE = (255, 255, 255)
_INK = (38, 21, 17)
_WORDMARK = "ASSO.N.A.M."

# In a poster, keep the upper and lower areas available for Wallet fields.
_EDGE_COORDINATES = {
    "poster": (0.145, 0.119, 0.088, 0.069, 0.33, 0.51, 0.455, 0.61),
    "hero": (0.407, 0.620, 0.349, 0.539, 0.326, 0.241, 0.418, 0.345),
    "thumbnail": (0.37, 0.40, 0.27, 0.27, 0.37, 0.36, 0.51, 0.51),
}
_EMBLEM_BOX = {
    "poster": (0.158, 0.273, 0.684, 0.309),
    "hero": (0.29, 0.171, 0.42, 0.404),
    "thumbnail": (0.133, 0.192, 0.734, 0.616),
}


def _mix(a: _Color, b: _Color, amount: float) -> _Color:
    return tuple(round(first + (second - first) * amount) for first, second in zip(a, b))


def _tonal_ramp(gradient: Image.Image, stops: tuple[tuple[int, _Color], ...]) -> Image.Image:
    palette = []
    for (start, first), (end, last) in zip(stops, stops[1:]):
        palette.extend(_mix(first, last, (level - start) / (end - start)) for level in range(start, end))
    palette.append(stops[-1][1])
    return Image.merge("RGB", tuple(gradient.point(channel) for channel in zip(*palette)))


def _diagonal_mask(
    size: tuple[int, int], top_width: float, top_height: float, bottom_left: float, bottom_top: float
) -> Image.Image:
    width, height = size
    corners = Image.new("L", size)
    draw = ImageDraw.Draw(corners)
    draw.polygon(((0, 0), (round(width * top_width), 0), (0, round(height * top_height))), fill=255)
    draw.polygon(
        ((round(width * bottom_left), height), (width, round(height * bottom_top)), (width, height)),
        fill=255,
    )
    return corners


def _surface(
    size: tuple[int, int], layout: str, background: _Color, accent: _Color, secondary: _Color
) -> tuple[Image.Image, Image.Image]:
    width, height = size
    vertical = Image.linear_gradient("L")
    across = vertical.transpose(Image.Transpose.ROTATE_270).resize(size)
    down = vertical.resize(size)
    angled = ImageChops.add(across, down, scale=2)
    image = _tonal_ramp(angled, (
        (0, _mix(background, _WHITE, 0.37)),
        (118, background),
        (255, _mix(background, accent, 0.28)),
    ))

    top_width, top_height, brown_width, brown_height, lower_x, lower_y, brown_x, brown_y = _EDGE_COORDINATES[layout]
    gold_mask = _diagonal_mask(size, top_width, top_height, lower_x, lower_y)
    brown_mask = _diagonal_mask(size, brown_width, brown_height, brown_x, brown_y)
    gold_shadow = _mix(accent, secondary, 0.44)
    gold_light = _mix(accent, _WHITE, 0.58)
    gold = _tonal_ramp(angled, (
        (0, gold_shadow), (32, accent), (71, gold_light), (105, accent),
        (144, gold_shadow), (186, gold_light), (216, accent), (255, gold_shadow),
    ))
    image.paste(gold, (0, 0), gold_mask)

    leather_light = ImageChops.add(across.transpose(Image.Transpose.FLIP_LEFT_RIGHT), down, scale=2)
    leather = _tonal_ramp(leather_light, (
        (0, _mix(secondary, accent, 0.34)),
        (83, secondary),
        (143, _mix(secondary, accent, 0.12)),
        (255, _mix(secondary, _INK, 0.76)),
    ))
    # Fine detail is limited to the leather surface, away from Wallet text.
    grain = Image.new("L", size)
    marks = ImageDraw.Draw(grain)
    for offset in range(-height, width, max(3, width // 57)):
        marks.line(((offset, height), (offset + height, 0)), fill=17)
    leather.paste(accent, (0, 0, width, height), grain)
    image.paste(leather, (0, 0), brown_mask)
    return image, angled


def _position_mark(issuer: Image.Image, size: tuple[int, int], box: _Box) -> Image.Image:
    full_mask = Image.new("L", size)
    alpha = issuer.convert("RGBA").getchannel("A")
    bounds = alpha.getbbox()
    if bounds is None:
        return full_mask
    cropped = alpha.crop(bounds)
    canvas_width, canvas_height = size
    left, top, relative_width, relative_height = box
    x, y = round(left * canvas_width), round(top * canvas_height)
    width, height = round(relative_width * canvas_width), round(relative_height * canvas_height)
    scale = min(width / cropped.width, height / cropped.height)
    resized = cropped.resize(
        (max(1, round(cropped.width * scale)), max(1, round(cropped.height * scale))),
        Image.Resampling.LANCZOS,
    )
    full_mask.paste(resized, (x + (width - resized.width) // 2, y + (height - resized.height) // 2))
    return full_mask


def _shift(mask: Image.Image, amount: int) -> Image.Image:
    shifted = Image.new("L", mask.size)
    shifted.paste(mask, (amount, amount))
    return shifted


def _emboss(
    image: Image.Image,
    lighting: Image.Image,
    mask: Image.Image,
    layout: str,
    background: _Color,
    accent: _Color,
    secondary: _Color,
) -> None:
    strengths = {"poster": (0.42, 0.22, 0.26), "hero": (0.86, 0.46, 0.52), "thumbnail": (0.73, 0.38, 0.48)}
    fill_strength, shadow_strength, highlight_strength = strengths[layout]
    edge = max(1, round(min(image.size) * 0.003))
    bright_edge = ImageChops.subtract(_shift(mask, -edge), mask)
    dark_edge = ImageChops.subtract(_shift(mask, edge), mask)
    shadow = _shift(mask, edge * 2).filter(ImageFilter.GaussianBlur(max(0.65, edge * 1.65)))
    bounds = (0, 0, *image.size)

    image.paste(secondary, bounds, shadow.point(lambda value: round(value * shadow_strength * 0.75)))
    gold = _tonal_ramp(lighting, (
        (0, _mix(background, accent, fill_strength * 0.52)),
        (77, _mix(background, accent, fill_strength)),
        (122, _mix(background, _mix(accent, _WHITE, 0.49), fill_strength)),
        (177, _mix(background, _mix(accent, secondary, 0.32), fill_strength)),
        (255, _mix(background, accent, fill_strength)),
    ))
    image.paste(gold, (0, 0), mask)
    image.paste(_WHITE, bounds, bright_edge.point(lambda value: round(value * highlight_strength)))
    image.paste(secondary, bounds, dark_edge.point(lambda value: round(value * shadow_strength)))


def render_oro_wallet_artwork(
    issuer: Image.Image | None,
    size: tuple[int, int],
    *,
    layout: str,
    background: _Color = (247, 236, 219),
    accent: _Color = (210, 157, 88),
    secondary: _Color = (98, 56, 32),
) -> Image.Image:
    """Render the issuer's whole silhouette as an embossed gold mark."""
    image, lighting = _surface(size, layout, background, accent, secondary)
    if issuer is not None:
        emblem = _position_mark(issuer, size, _EMBLEM_BOX[layout])
        _emboss(image, lighting, emblem, layout, background, accent, secondary)

    width, height = size
    if layout == "poster" and issuer is not None:
        draw = ImageDraw.Draw(image)
        font = ImageFont.truetype(_asset("cormorant-garamond-bold.ttf"), max(1, round(width * 0.05)))
        left, _, right, _ = font.getbbox(_WORDMARK, anchor="ls")
        background_lightness = sum(channel * weight for channel, weight in zip(background, (299, 587, 114)))
        foreground = (
            _mix(secondary, _INK, 0.68) if background_lightness >= 145_000 else _mix(accent, _WHITE, 0.77)
        )
        draw.text(
            ((width - left - right) // 2, round(height * 0.636)),
            _WORDMARK,
            font=font,
            fill=foreground,
            anchor="ls",
        )
    elif layout == "hero":
        draw = ImageDraw.Draw(image)
        font = ImageFont.truetype(_asset("cormorant-garamond-bold.ttf"), max(1, round(width * 0.053)))
        draw.text(
            (round(width * 0.493), round(height * 0.638)),
            _WORDMARK,
            font=font,
            fill=_mix(secondary, _INK, 0.68),
            anchor="ms",
        )
        draw.line(
            ((round(width * 0.373), round(height * 0.658)), (round(width * 0.617), round(height * 0.658))),
            fill=_mix(accent, secondary, 0.28), width=max(1, width // 510),
        )
    result = image.convert("RGBA")
    if layout == "thumbnail":
        mask = Image.new("L", size)
        ImageDraw.Draw(mask).rounded_rectangle(
            (0, 0, width - 1, height - 1), radius=max(1, round(width * 0.133)), fill=255
        )
        result.putalpha(mask)
    return result
