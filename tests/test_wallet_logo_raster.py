import base64
import struct
import zlib

from app.services.wallet_logo_raster import load_wallet_logo_svg


def test_wallet_svg_logo_preserves_the_wide_viewbox(tmp_path):
    svg = tmp_path / "wide.svg"
    svg.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 100">'
        '<rect width="400" height="100" fill="#744F30"/></svg>',
        encoding="utf-8",
    )
    logo = load_wallet_logo_svg(svg, max_bytes=1024)
    assert logo is not None
    assert logo.mode == "RGBA" and logo.size == (1024, 256)
    assert logo.getpixel((0, 0)) == logo.getpixel((1023, 255)) == (116, 79, 48, 255)
    assert load_wallet_logo_svg(svg, max_bytes=32) is None


def test_wallet_svg_logo_cannot_load_external_images(tmp_path):
    svg = tmp_path / "remote.svg"
    svg.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">'
        '<image href="https://invalid.example/logo.png" width="100" height="100"/></svg>',
        encoding="utf-8",
    )
    assert load_wallet_logo_svg(svg, max_bytes=1024) is None


def test_wallet_svg_logo_rejects_an_oversized_embedded_bitmap(tmp_path):
    def png_chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    header = struct.pack(">IIBBBBB", 8000, 8000, 8, 2, 0, 0, 0)
    bitmap = b"\x89PNG\r\n\x1a\n" + png_chunk(b"IHDR", header) + png_chunk(b"IDAT", b"")
    svg = tmp_path / "oversized.svg"
    svg.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">'
        f'<image href="data:image/png;base64,{base64.b64encode(bitmap).decode()}" width="100" height="100"/>'
        '</svg>',
        encoding="utf-8",
    )
    assert load_wallet_logo_svg(svg, max_bytes=1024) is None
