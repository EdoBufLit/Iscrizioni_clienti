"""Draw the member-specific fields on the approved 2027 card artwork."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from app.config import settings

_PUBLIC_DIR = Path(__file__).resolve().parents[2] / "frontend" / "public"
_SIZE = (1712, 1080)
_TEXT_COLOR = "#342119"
_NUMBER_COLOR = "#FFF1DC"


def _asset(name: str) -> Path:
    if settings.FRONTEND_STATIC_DIR:
        deployed = Path(settings.FRONTEND_STATIC_DIR) / "card-art" / name
        if deployed.is_file():
            return deployed
    return _PUBLIC_DIR / "card-art" / name


def _draw_line(
    image: Image.Image,
    text: str,
    *,
    font_path: Path,
    size: int,
    min_size: int,
    width: int,
    position: tuple[int, int],
    color: str,
    right_aligned: bool = False,
    tracking: float = 0,
    weight: int | None = None,
) -> None:
    def at_size(value: int) -> ImageFont.FreeTypeFont:
        font = ImageFont.truetype(font_path, value)
        if weight is not None:
            font.set_variation_by_axes([weight])
        return font

    text = " ".join(text.split()) or "—"
    font = at_size(size)
    if font.getlength(text) > width:
        size = max(min_size, int(size * width / font.getlength(text)))
        font = at_size(size)

    left, top, right, bottom = font.getbbox(text, anchor="ls")
    fitted_width = round(right - left + tracking * (len(text) - 1))
    if fitted_width > width:
        # Find the longest prefix that fits with an ellipsis. Very long
        # organization names must stay within the ivory area.
        start, end = 0, len(text)
        while start < end:
            middle = (start + end + 1) // 2
            prefix = text[:middle].rstrip() + "…"
            prefix_left, _, prefix_right, _ = font.getbbox(prefix, anchor="ls")
            if prefix_right - prefix_left + tracking * (len(prefix) - 1) <= width:
                start = middle
            else:
                end = middle - 1
        text = text[:start].rstrip() + "…"
        left, top, right, bottom = font.getbbox(text, anchor="ls")
        fitted_width = round(right - left + tracking * (len(text) - 1))

    if right <= left or bottom <= top:
        return
    # Render the whole string together so the font can shape accented names.
    # The small horizontal adjustment matches the spacing of the artwork.
    layer = Image.new("RGBA", (right - left, bottom - top))
    ImageDraw.Draw(layer).text((-left, -top), text, font=font, anchor="ls", fill=color)
    fitted_width = max(1, fitted_width)
    if fitted_width != layer.width:
        layer = layer.resize((fitted_width, layer.height), Image.Resampling.LANCZOS)
    x, y = position
    image.alpha_composite(layer, (x - layer.width if right_aligned else x + left, y + top))


def render_oro_diagonale(
    *,
    member_full_name: str,
    association_name: str,
    card_number: int | str,
) -> Image.Image:
    with Image.open(_asset("oro-diagonale-2027.png"), formats=("PNG",)) as artwork:
        if artwork.size != _SIZE:
            raise ValueError("Invalid 2027 card artwork size")
        image = artwork.convert("RGBA")

    serif = _asset("cormorant-garamond-bold.ttf")
    sans = _asset("instrument-sans-semibold.ttf")
    _draw_line(
        image, member_full_name,
        font_path=serif, size=145, min_size=44, width=960,
        position=(240, 738), color=_TEXT_COLOR, tracking=-1.71,
    )
    _draw_line(
        image, association_name,
        font_path=sans, size=59, min_size=32, width=825,
        position=(240, 899), color=_TEXT_COLOR,
    )
    _draw_line(
        image, str(card_number),
        font_path=sans, size=90, min_size=36, width=400,
        position=(1632, 1004), color=_NUMBER_COLOR, right_aligned=True, tracking=4.1,
    )
    return image
