"""Provider-sized Google Wallet artwork with public, versioned image URLs."""

from dataclasses import dataclass
from functools import lru_cache
import hashlib
import io
import json
from pathlib import Path
from urllib.parse import urlsplit

from PIL import Image, ImageDraw, ImageFont, ImageOps

from app.config import settings
from app.services.card_connessioni import CONNESSIONI_WALLET_ART_PATH
from app.services.card_design import (
    CONNESSIONI_2027,
    DEDICATED_ASSOCIATION,
    ORO_DIAGONALE_2027,
    card_artwork_style,
    organization_card_style,
    supports_connessioni_artwork,
    supports_oro_diagonale_artwork,
)
from app.services.card_image import (
    _card_style,
    _draw_gold_curve,
    _draw_luxury_background,
    _remove_light_background,
)
from app.services.card_oro_diagonale import _asset
from app.services.org_branding import resolve_card_logo_disk_path, resolve_wallet_bg_color
from app.services.wallet_oro_artwork import render_oro_wallet_artwork
from app.services.wallet_connessioni_artwork import CONNESSIONI_WALLET_BACKGROUND, connessioni_wallet_png

ORO_WALLET_BACKGROUND = "#F7ECDB"
_HERO_SIZE = (1032, 812)
_LOGO_SIZE = (660, 660)
_MAX_ASSET_BYTES = 2 * 1024 * 1024
_MAX_PIXELS = 16_000_000
_ARTWORK_REVISION = "1"
_ORO_HERO_REVISION = "2"
_CONNESSIONI_HERO_REVISION = "1"
_APP_DIR = Path(__file__).resolve().parents[1]
_DRAWING_MODES = frozenset({
    "oro-logo", "oro-hero", "custom-logo", "custom-hero",
    "uploaded-logo", "uploaded-hero", "legacy-logo", "dedicated-logo", "dedicated-hero", "connessioni-hero",
})
_PROTECTED_BRANDS = frozenset({"oasi-2", "golden-age-club"})
_RASTER_AND_SVG_SUFFIXES = frozenset({".png", ".jpg", ".jpeg", ".svg"})


@dataclass(frozen=True)
class _Artwork:
    mode: str
    version: str
    source: Path | None
    issuer: Path | None
    style_json: str = "{}"
    background: str = "#FFFFFF"
    previous_version: str | None = None


def _owned_brand_image(root: Path, filename: str) -> Path | None:
    """Keep local source files in their designated public brand directory."""
    if not filename or len(Path(filename).parts) != 1:
        return None
    try:
        path = (root / filename).resolve(strict=True)
        if (
            path.parent == root
            and path.suffix.lower() in _RASTER_AND_SVG_SUFFIXES
            and path.is_file()
            and 0 < path.stat().st_size <= _MAX_ASSET_BYTES
        ):
            return path
    except (OSError, RuntimeError, ValueError):
        return None
    return None


def _issuer_image() -> Path | None:
    if settings.FRONTEND_STATIC_DIR:
        image = _owned_brand_image(Path(settings.FRONTEND_STATIC_DIR).resolve(), "logo-transparent.png")
        if image:
            return image
    return _owned_brand_image(_APP_DIR.parent / "frontend" / "public", "logo-transparent.png")


def _upload_image(organization, url: str) -> Path | None:
    parent = f"/uploads/org/{organization.id}/wallet/"
    if url.startswith(parent):
        root = Path(settings.UPLOAD_DIR).resolve() / "org" / str(organization.id) / "wallet"
        return _owned_brand_image(root, url.removeprefix(parent))
    for folder in ("card-logos", "wallet-heroes"):
        parent = f"/static/{folder}/"
        if url.startswith(parent):
            return _owned_brand_image(_APP_DIR / "static" / folder, url.removeprefix(parent))
    return None


def _club_image(organization) -> Path | None:
    explicit = (getattr(organization, "card_logo_url", None) or "").strip()
    if explicit and (image := _upload_image(organization, explicit)):
        return image
    # Institutional logos uploaded in Super Admin predate tenant directories.
    # Only the organization's stored filename may be read from the upload root.
    if logo_path := getattr(organization, "logo_path", None):
        if image := _owned_brand_image(Path(settings.UPLOAD_DIR).resolve(), logo_path):
            return image
    # Some older cards use a packaged per-slug logo.
    if packaged := resolve_card_logo_disk_path(organization):
        image = Path(packaged)
        if image.parent.resolve() == _APP_DIR / "static" / "card-logos":
            return _owned_brand_image(_APP_DIR / "static" / "card-logos", image.name)
    return None


def _external_image_url(url: str) -> str | None:
    try:
        parsed = urlsplit(url)
        if parsed.scheme in {"http", "https"} and parsed.hostname and not parsed.username:
            return url
    except ValueError:
        pass
    return None


@lru_cache(maxsize=256)
def _asset_digest(path: Path, size: int, modified_ns: int) -> str:
    # Stat arguments invalidate the cache; only the bytes affect the URL so
    # a deployment that copies identical assets keeps existing passes valid.
    with path.open("rb") as file:
        return hashlib.sha256(file.read(_MAX_ASSET_BYTES + 1)).hexdigest()


def _fingerprint(path: Path | None) -> str:
    if path is None:
        return ""
    try:
        stat = path.stat()
        return _asset_digest(path, stat.st_size, stat.st_mtime_ns)
    except OSError:
        return ""


def _artwork_version(version_info: list[str]) -> str:
    return hashlib.sha256(json.dumps(version_info).encode()).hexdigest()[:24]


def _artwork_for_org(organization, mode: str) -> _Artwork | None:
    if not organization or mode not in _DRAWING_MODES:
        return None
    preset, field = mode.split("-")
    custom_style = organization_card_style(organization)
    issuer = _issuer_image()
    source = None
    background = "#FFFFFF"
    style_json = "{}"
    if preset == "oro":
        if not supports_oro_diagonale_artwork(organization):
            return None
        background = ORO_WALLET_BACKGROUND
    elif preset == "connessioni":
        if not supports_connessioni_artwork(organization):
            return None
        background = CONNESSIONI_WALLET_BACKGROUND
    elif preset == "dedicated":
        issuer = None
        source = _club_image(organization)
        style = _card_style(card_artwork_style(custom_style, DEDICATED_ASSOCIATION))
        if field == "logo" and (source is None or style["logo_mode"] == "none"):
            return None
        style_json = json.dumps(style, sort_keys=True, separators=(",", ":"))
    elif preset == "custom":
        slug = (getattr(organization, "slug", None) or "").strip().lower()
        if slug in _PROTECTED_BRANDS or not (custom_style or getattr(organization, "card_logo_url", None)):
            return None
        source = _club_image(organization)
        style_json = json.dumps(_card_style(custom_style), sort_keys=True, separators=(",", ":"))
    elif preset == "uploaded":
        key = "wallet_logo_url" if field == "logo" else "wallet_hero_image_url"
        if not (source := _upload_image(organization, (getattr(organization, key, None) or "").strip())):
            return None
        if field == "hero":
            background = resolve_wallet_bg_color(organization)
    else:
        source = _club_image(organization)
    version_info = [_ARTWORK_REVISION, mode, style_json, background, _fingerprint(source), _fingerprint(issuer)]
    previous_version = None
    if mode == "oro-hero":
        version_info.append(_fingerprint(_asset("cormorant-garamond-bold.ttf")))
        previous_version = _artwork_version(version_info)
        version_info[0] = _ORO_HERO_REVISION
    elif mode == "connessioni-hero":
        version_info.append(_CONNESSIONI_HERO_REVISION)
        version_info.extend(_fingerprint(path) for path in (
            CONNESSIONI_WALLET_ART_PATH, _asset("turisport-europe.png"), _asset("cormorant-garamond-bold.ttf"),
        ))
    return _Artwork(mode, _artwork_version(version_info), source, issuer, style_json, background, previous_version)


def google_wallet_image_urls(
    organization, *, base_url: str, design_variant: str | None = None, include_overrides: bool = True
) -> dict[str, str]:
    """Return adapted assets where available; callers supply the legacy fallbacks."""
    if not organization or not getattr(organization, "id", None):
        return {}
    slug = (getattr(organization, "slug", None) or "").strip().lower()
    presets = []
    if include_overrides:
        presets.append("uploaded")
    if design_variant == DEDICATED_ASSOCIATION:
        presets.append("dedicated")
    elif slug not in _PROTECTED_BRANDS:
        if design_variant == CONNESSIONI_2027:
            presets.append("connessioni")
        elif design_variant == ORO_DIAGONALE_2027:
            presets.append("oro")
        else:
            presets.extend(("custom", "legacy"))
    result = {}
    for field, url_key in (("logo", "wallet_logo_url"), ("hero", "wallet_hero_image_url")):
        if include_overrides:
            url = (getattr(organization, url_key, None) or "").strip()
            if external := _external_image_url(url):
                result[field] = external
                continue
        for preset in presets:
            artwork = _artwork_for_org(organization, f"{preset}-{field}")
            if artwork:
                root = base_url.rstrip("/")
                result[field] = f"{root}/api/wallet/artwork/{organization.id}/{artwork.mode}/{artwork.version}.png"
                break
    return result


def _load_image(path: Path | None) -> Image.Image | None:
    if path is None:
        return None
    if path.suffix.lower() == ".svg":
        from app.services.wallet_logo_raster import load_wallet_logo_svg

        return load_wallet_logo_svg(path, max_bytes=_MAX_ASSET_BYTES)
    try:
        with path.open("rb") as file:
            raw = file.read(_MAX_ASSET_BYTES + 1)
        if len(raw) > _MAX_ASSET_BYTES:
            return None
        with Image.open(io.BytesIO(raw), formats=("PNG", "JPEG")) as image:
            if image.width * image.height <= _MAX_PIXELS:
                return ImageOps.exif_transpose(image).convert("RGBA")
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError):
        return None
    return None


def _fit(image: Image.Image, logo: Image.Image | None, box: tuple[int, int, int, int]) -> None:
    if logo is None:
        return
    bounds = logo.getbbox(alpha_only=True)
    if not bounds:
        return
    x, y, width, height = box
    cropped = logo.crop(bounds)
    scale = min(width / cropped.width, height / cropped.height)
    fitted = cropped.resize(
        (max(1, round(cropped.width * scale)), max(1, round(cropped.height * scale))),
        Image.Resampling.LANCZOS,
    )
    image.alpha_composite(fitted, (x + (width - fitted.width) // 2, y + (height - fitted.height) // 2))


def _previous_oro_hero(issuer: Image.Image | None) -> Image.Image:
    """Keep the former artwork available to passes with its exact URL."""
    width, height = _HERO_SIZE
    base = Image.new("RGBA", _HERO_SIZE)
    draw = ImageDraw.Draw(base)
    for y in range(height):
        t = y / (height - 1)
        draw.line((0, y, width, y), fill=(247 - round(17 * t), 236 - round(40 * t), 219 - round(55 * t)))
    draw.polygon(((0, 0), (417, 0), (0, 500)), fill="#DBAC6D")
    draw.polygon(((0, 0), (362, 0), (0, 439)), fill="#62321F")
    draw.polygon(((0, 0), (241, 0), (0, 303)), fill="#854B32")
    draw.polygon(((340, height), (width, 205), (width, height)), fill="#D6A263")
    draw.polygon(((431, height), (width, 281), (width, height)), fill="#402119")
    draw.polygon(((622, height), (width, 450), (width, height)), fill="#2B1711")
    draw.line(((0, 505), (422, 0)), fill="#F9DCA6", width=4)
    draw.line(((333, height), (width, 199)), fill="#F9DCA6", width=4)
    _fit(base, issuer, (304, 156, 422, 292))
    font = ImageFont.truetype(_asset("cormorant-garamond-bold.ttf"), 54)
    draw.text((509, 512), "ASSO.N.A.M.", font=font, fill="#38241B", anchor="ms")
    draw.line(((382, 532), (636, 532)), fill="#B78855", width=2)
    return base


def _custom_hero(
    issuer: Image.Image | None, club: Image.Image | None, style: dict[str, object], *, dedicated: bool = False
) -> Image.Image:
    base = Image.new("RGBA", _HERO_SIZE, str(style["secondary_color"]))
    face = Image.new("RGBA", (856, 540))
    draw = ImageDraw.Draw(face)
    _draw_luxury_background(face, draw, style)
    if not dedicated:
        _draw_gold_curve(draw, style)
    logo_mode = str(style["logo_mode"])
    if club is not None and logo_mode in {"watermark", "both"}:
        opacity = max(0.05, min(float(style["logo_opacity"]), 0.34))
        watermark = club.copy()
        watermark.putalpha(watermark.getchannel("A").point(lambda value: round(value * opacity)))
        _fit(face, watermark, (241, 90, 374, 360))
    if club is not None and logo_mode in {"visible", "both"}:
        slots = {
            "top-left": (64, 56, 240, 132), "top-right": (552, 56, 240, 132),
            "bottom-left": (64, 347, 240, 132), "bottom-right": (552, 347, 240, 132),
            "center": (318, 321, 220, 132),
        }
        _fit(face, club, slots.get(str(style["logo_position"]), slots["top-right"]))
    _fit(face, issuer, (318, 123, 220, 180))
    # Keep the association's entire frame and both logo areas within the hero.
    _fit(base, face, (48, 48, 936, 716))
    return base


@lru_cache(maxsize=12)
def _render(artwork: _Artwork, *, previous_oro_hero: bool = False) -> bytes:
    preset, field = artwork.mode.split("-")
    if preset == "connessioni":
        return connessioni_wallet_png(_HERO_SIZE, layout="hero")
    issuer = _load_image(artwork.issuer)
    source = _load_image(artwork.source)
    style = json.loads(artwork.style_json)
    if preset in {"custom", "dedicated"} and style.get("logo_mode") == "none":
        source = None
    if source and style.get("remove_logo_background"):
        source = _remove_light_background(source)
    if field == "logo":
        image = Image.new("RGBA", _LOGO_SIZE, artwork.background)
        # A centered 430 px square remains within even the diagonal of the
        # 660 px circular mask, including logos whose marks fill all corners.
        _fit(image, source or issuer, (115, 115, 430, 430))
    elif preset == "oro":
        image = (
            _previous_oro_hero(issuer) if previous_oro_hero
            else render_oro_wallet_artwork(issuer, _HERO_SIZE, layout="hero")
        )
    elif preset in {"custom", "dedicated"}:
        image = _custom_hero(issuer, source, style, dedicated=preset == "dedicated")
    else:
        image = Image.new("RGBA", _HERO_SIZE, artwork.background)
        _fit(image, source or issuer, (46, 60, 940, 692))
    result = io.BytesIO()
    image.convert("RGB").save(result, format="PNG", optimize=True)
    return result.getvalue()


def render_google_wallet_artwork(organization, mode: str, version: str) -> bytes | None:
    artwork = _artwork_for_org(organization, mode)
    if artwork is None:
        return None
    if version == artwork.version:
        return _render(artwork)
    if artwork.previous_version is not None and version == artwork.previous_version:
        return _render(artwork, previous_oro_hero=True)
    return None
