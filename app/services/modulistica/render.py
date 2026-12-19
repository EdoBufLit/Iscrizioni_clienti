"""A4 renderer. One ReportLab font subset per PDF, serialized within a process."""

from io import BytesIO
from itertools import groupby
from pathlib import Path
from threading import Lock
from unicodedata import normalize
from xml.sax.saxutils import escape

import reportlab
from fastapi import HTTPException
from PIL import Image as Bitmap
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    HRFlowable,
    Image,
    KeepTogether,
    LongTable,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    TableStyle,
)
from reportlab.platypus.doctemplate import LayoutError

from app.config import settings
from app.services.file_deletion import UPLOADS_ROOT, resolve_storage_target
from app.services.svg_sanitizer import sanitize_svg_bytes

from .registry import COLUMNS
from .schemas import TOKEN

_lock = Lock()
INK = colors.HexColor("#17293c")
ACCENT = colors.HexColor("#145f59")
RULE = colors.HexColor("#c9d6df")
for face in ("Vera", "VeraBd", "VeraIt", "VeraBI"):
    pdfmetrics.registerFont(
        TTFont(
            "Doc" + face,
            str(Path(reportlab.__file__).parent / "fonts" / (face + ".ttf")),
        )
    )


_fallbacks = []
for filename in ("geist", "cormorant-garamond-bold"):
    for folder in ("dist", "public"):
        candidate = (
            Path(settings.BASE_DIR)
            / "frontend"
            / folder
            / "card-art"
            / (filename + ".ttf")
        )
        if candidate.is_file():
            font = TTFont("Doc" + filename, str(candidate))
            pdfmetrics.registerFont(font)
            _fallbacks.append(font)
            break


def markup_for(text, primary):
    main = pdfmetrics.getFont(primary)

    def face(char):
        if char in "\t\n" or ord(char) in main.face.charWidths:
            return primary
        for fallback in _fallbacks:
            if ord(char) in fallback.face.charWidths:
                return fallback.fontName
        raise HTTPException(
            422, f"Carattere U+{ord(char):04X} non disponibile nei font del PDF"
        )

    parts = []
    for font, chars in groupby(normalize("NFC", text), face):
        value = escape("".join(chars)).replace("\n", "<br/>")
        parts.append(
            value if font == primary else f'<font name="{font}">{value}</font>'
        )
    return "".join(parts)


def logo_bytes(relative):
    if not relative:
        return None
    try:
        path = resolve_storage_target(storage_root=UPLOADS_ROOT, relative_path=relative)
        if path.stat().st_size > 2097152:
            return None
        raw = path.read_bytes()
        if path.suffix.lower() == ".svg":
            import resvg_py

            raw = resvg_py.svg_to_bytes(
                svg_string=sanitize_svg_bytes(raw).decode(),
                width=480,
                height=240,
                skip_system_fonts=True,
            )
        with Bitmap.open(BytesIO(raw), formats=("PNG", "JPEG")) as img:
            if img.width * img.height > 12000000:
                return None
            img.thumbnail((480, 240))
            output = BytesIO()
            img.convert("RGBA").save(output, "PNG", optimize=True)
            return output.getvalue()
    except (OSError, ValueError, Bitmap.DecompressionBombError):
        return None


def para(value, size=11, block=None, *, strong=False, color=INK, gap=0):
    bold = strong or (block and block.bold)
    italic = block and block.italic
    face = ("BI" if bold else "It") if italic else ("Bd" if bold else "")
    style = ParagraphStyle(
        "body",
        fontName="DocVera" + face,
        fontSize=size,
        leading=size * 1.45,
        textColor=color,
        spaceAfter=gap,
        splitLongWords=True,
        alignment=["left", "center", "right", "justify"].index(block.align)
        if block
        else 0,
    )
    markup = markup_for(value, style.fontName)
    if block and block.underline:
        markup = "<u>" + markup + "</u>"
    return Paragraph(markup, style)


def table(rows, width, block):
    widths = [
        0.46
        if key == "progressivo"
        else 1.55
        if key in ("nome_completo", "email", "firma")
        else 1
        for key in block.columns
    ] or [1] * len(rows[0])
    data = [
        [para(cell, 9, block, strong=i == 0) for cell in row]
        for i, row in enumerate(rows)
    ]
    style = TableStyle(
        [
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e4efed")),
            ("GRID", (0, 0), (-1, -1), 0.45, RULE),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]
    )
    return LongTable(
        data,
        colWidths=[width * w / sum(widths) for w in widths],
        repeatRows=1,
        splitInRow=1,
        style=style,
        spaceAfter=12,
    )


def render(spec, data, logo=None):
    with _lock:
        try:
            return _build(spec, data, logo)
        except LayoutError:
            raise HTTPException(
                422,
                "Contenuto troppo esteso per l’impaginazione. Riduci le celle o l’intestazione.",
            )


def _build(spec, data, logo):
    values = data["values"]

    def fill(source):
        return TOKEN.sub(lambda m: values.get(m[1], ""), source)

    expanded = [fill(b.text) for b in spec.blocks]
    if (
        sum(map(len, expanded)) > 70000
        or sum(t.count("\n") for t in expanded) > 1000
        or sum(len(c) for r in data["rows"] for c in r) > 400000
    ):
        raise HTTPException(422, "Documento troppo lungo")
    margin = spec.margin * mm
    width = A4[0] - 2 * margin
    brand = ImageReader(BytesIO(logo)) if logo else None
    offset = 80 if brand and spec.logo else 0
    header = para(fill(spec.header), 12, strong=True, color=ACCENT)
    footer = para(fill(spec.footer), 8)
    hh = max(40, header.wrap(width - offset, 200)[1])
    fh = max(14, footer.wrap(width - 62, 200)[1])
    if hh + fh > 200:
        raise HTTPException(422, "Riduci la lunghezza di intestazione e piè di pagina")

    def frame(canvas, doc):
        canvas.saveState()
        y = A4[1] - margin
        if offset:
            canvas.drawImage(
                brand, margin, y - hh, 70, hh, mask="auto", preserveAspectRatio=True
            )
        header.drawOn(canvas, margin + offset, y - hh + (hh - header.height) / 2)
        canvas.setStrokeColor(RULE)
        canvas.line(margin, y - hh - 8, A4[0] - margin, y - hh - 8)
        canvas.line(margin, margin + fh + 8, A4[0] - margin, margin + fh + 8)
        footer.drawOn(canvas, margin, margin)
        if spec.numbering:
            canvas.setFillColor(ACCENT)
            canvas.setFont("DocVera", 8)
            canvas.drawRightString(
                A4[0] - margin, margin, "Pag. " + str(canvas.getPageNumber())
            )
        canvas.restoreState()

    output = BytesIO()
    pdf = SimpleDocTemplate(
        output,
        pagesize=A4,
        leftMargin=margin,
        rightMargin=margin,
        topMargin=margin + hh + 22,
        bottomMargin=margin + fh + 22,
        pageCompression=1,
        title=spec.name,
    )
    story = []
    for b in spec.blocks:
        if b.condition and not values.get(b.condition):
            continue
        text = fill(b.text)
        if b.kind == "break":
            if story and not isinstance(story[-1], PageBreak):
                story.append(PageBreak())
        elif b.kind == "line":
            story.append(HRFlowable(width="100%", color=RULE, spaceAfter=12))
        elif b.kind == "logo":
            if not logo:
                raise HTTPException(
                    422, "Logo non disponibile. Controlla il profilo dell’associazione."
                )
            story.append(
                Image(
                    BytesIO(logo),
                    width=125,
                    height=60,
                    kind="proportional",
                    hAlign=b.align.upper() if b.align != "justify" else "LEFT",
                )
            )
        elif b.kind == "members":
            story.append(
                table([[COLUMNS[k] for k in b.columns], *data["rows"]], width - 12, b)
            )
        elif b.kind == "table":
            story.append(
                table(
                    [[fill(c) for c in row.split("|")] for row in b.text.splitlines()],
                    width - 12,
                    b,
                )
            )
        elif b.kind == "signature":
            story.append(
                KeepTogether(
                    [
                        Spacer(1, 22),
                        para(text, 10, b),
                        Spacer(1, 34),
                        para("_______________________", 10, b, gap=10),
                    ]
                )
            )
        elif b.kind in ("list", "numbered"):
            for i, item in enumerate(b.text.splitlines(), 1):
                story.append(
                    para(
                        ("•  " if b.kind == "list" else f"{i}.  ") + fill(item),
                        11,
                        b,
                        gap=5,
                    )
                )
        elif text.strip():
            title = b.kind == "title"
            story.append(para(text, 18 if title else 11, b, strong=title, gap=16))
    if story and isinstance(story[-1], PageBreak):
        story.pop()
    if not story:
        raise HTTPException(422, "Documento vuoto")
    pdf.build(story, onFirstPage=frame, onLaterPages=frame)
    return output.getvalue()
