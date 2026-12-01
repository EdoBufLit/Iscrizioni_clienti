"""Rasterize public SVG branding for Wallet while preserving its proportions."""

import base64
from io import BytesIO
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from PIL import Image
from resvg_py import svg_to_bytes

from app.services.card_oro_diagonale import _asset
from app.services.svg_sanitizer import sanitize_svg_bytes

_RENDER_SIZE = 1024
_MAX_EMBEDDED_PIXELS = 16_000_000
_IMAGE_FORMATS = ("PNG", "JPEG", "WEBP")


def load_wallet_logo_svg(path: Path, *, max_bytes: int) -> Image.Image | None:
    """Load a verified local SVG and return a bounded transparent image."""
    try:
        with path.open("rb") as source:
            raw = source.read(max_bytes + 1)
        if len(raw) > max_bytes:
            return None
        svg = sanitize_svg_bytes(raw)
        remaining_pixels = _MAX_EMBEDDED_PIXELS
        for element in ET.fromstring(svg).iter():
            if element.tag.rsplit("}", 1)[-1].lower() != "image":
                continue
            href = element.get("href") or element.get("{http://www.w3.org/1999/xlink}href")
            if href is None:
                continue
            encoded = re.sub(r"\s+", "", href.split(",", 1)[1])
            with Image.open(BytesIO(base64.b64decode(encoded, validate=True)), formats=_IMAGE_FORMATS) as bitmap:
                remaining_pixels -= bitmap.width * bitmap.height
                if remaining_pixels < 0:
                    return None
        png = svg_to_bytes(
            svg_string=svg.decode("utf-8"),
            width=_RENDER_SIZE,
            height=_RENDER_SIZE,
            font_files=[
                str(_asset("instrument-sans-semibold.ttf")),
                str(_asset("cormorant-garamond-bold.ttf")),
            ],
            font_family="Instrument Sans",
            sans_serif_family="Instrument Sans",
            serif_family="Cormorant Garamond",
        )
        with Image.open(BytesIO(bytes(png)), formats=("PNG",)) as raster:
            rgba = raster.convert("RGBA")
            bounds = rgba.getbbox(alpha_only=True)
            return rgba.crop(bounds) if bounds else None
    except (OSError, ValueError, SyntaxError, OverflowError, Image.DecompressionBombError):
        return None
