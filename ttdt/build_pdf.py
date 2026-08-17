"""Render thanh-toan-dien-tu-so-sanh.md into a print ready PDF.

Liberation Serif is used because it is metric compatible with Times New Roman
and ships complete Vietnamese diacritic coverage.
"""

import re
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    KeepTogether,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

BASE_DIR = Path(__file__).resolve().parent
SOURCE = BASE_DIR / "thanh-toan-dien-tu-so-sanh.md"
OUTPUT = BASE_DIR / "thanh-toan-dien-tu-so-sanh.pdf"

FONT_DIR = Path("/usr/share/fonts/truetype/liberation")
FONT_FILES = {
    "Times": "LiberationSerif-Regular.ttf",
    "Times-Bold": "LiberationSerif-Bold.ttf",
    "Times-Italic": "LiberationSerif-Italic.ttf",
    "Times-BoldItalic": "LiberationSerif-BoldItalic.ttf",
}

LEFT_MARGIN = 3 * cm
RIGHT_MARGIN = 2 * cm
TOP_MARGIN = 2.5 * cm
BOTTOM_MARGIN = 2.5 * cm
CONTENT_WIDTH = A4[0] - LEFT_MARGIN - RIGHT_MARGIN

ACCENT = colors.HexColor("#1F3864")
HEADER_BG = colors.HexColor("#DCE6F1")
GRID = colors.HexColor("#9BA6B5")


def register_fonts():
    for name, filename in FONT_FILES.items():
        pdfmetrics.registerFont(TTFont(name, str(FONT_DIR / filename)))
    pdfmetrics.registerFontFamily(
        "Times",
        normal="Times",
        bold="Times-Bold",
        italic="Times-Italic",
        boldItalic="Times-BoldItalic",
    )


def build_styles():
    common = dict(fontName="Times", spaceAfter=6)
    return {
        "title": ParagraphStyle(
            "title", **common, fontSize=17, alignment=TA_CENTER,
            textColor=ACCENT, spaceBefore=0, leading=23,
        ),
        "subtitle": ParagraphStyle(
            "subtitle", **common, fontSize=13.5, alignment=TA_CENTER,
            textColor=ACCENT, leading=19,
        ),
        "titlemeta": ParagraphStyle(
            "titlemeta", **common, fontSize=13, alignment=TA_CENTER, leading=19.5,
        ),
        "h1": ParagraphStyle(
            "h1", fontName="Times-Bold", fontSize=14.5, leading=20,
            spaceBefore=14, spaceAfter=9, textColor=ACCENT,
        ),
        "h2": ParagraphStyle(
            "h2", fontName="Times-Bold", fontSize=13, leading=18,
            spaceBefore=11, spaceAfter=6,
        ),
        "body": ParagraphStyle(
            "body", **common, fontSize=13, alignment=TA_JUSTIFY,
            firstLineIndent=1 * cm, leading=19.5,
        ),
        "flush": ParagraphStyle(
            "flush", **common, fontSize=13, alignment=TA_JUSTIFY, leading=19.5,
        ),
        "listitem": ParagraphStyle(
            "listitem", fontName="Times", fontSize=13, leading=19,
            alignment=TA_JUSTIFY, leftIndent=1 * cm, spaceAfter=4,
        ),
        "caption": ParagraphStyle(
            "caption", fontName="Times-Italic", fontSize=12, leading=16,
            alignment=TA_CENTER, spaceBefore=5, spaceAfter=12,
        ),
        "cell": ParagraphStyle(
            "cell", fontName="Times", fontSize=10.5, leading=14,
            alignment=TA_JUSTIFY,
        ),
        "cellhead": ParagraphStyle(
            "cellhead", fontName="Times-Bold", fontSize=10.5, leading=14,
            alignment=TA_CENTER, textColor=ACCENT,
        ),
    }


def inline(text):
    """Escape XML then convert the markdown emphasis subset to reportlab tags."""
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"(?<!\*)\*([^*]+?)\*(?!\*)", r"<i>\1</i>", text)
    return text


def split_row(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def is_separator(line):
    return bool(re.fullmatch(r"\|[\s:|-]+\|", line.strip())) and "-" in line


def column_widths(rows):
    """Weight columns by the longest word and the mean cell length."""
    ncols = len(rows[0])
    weights = []
    for i in range(ncols):
        cells = [r[i] for r in rows if i < len(r)]
        longest_word = max((len(w) for c in cells for w in c.split()), default=4)
        mean_len = sum(len(c) for c in cells) / max(len(cells), 1)
        weights.append(max(longest_word, mean_len * 0.7, 6))
    total = sum(weights)
    widths = [CONTENT_WIDTH * w / total for w in weights]

    floor = 1.7 * cm
    deficit = sum(floor - w for w in widths if w < floor)
    if deficit > 0:
        donors = [i for i, w in enumerate(widths) if w > floor]
        pool = sum(widths[i] - floor for i in donors)
        for i in donors:
            widths[i] -= deficit * (widths[i] - floor) / pool
        widths = [max(w, floor) for w in widths]
    return widths


def make_table(rows, styles):
    header, body = rows[0], rows[1:]
    data = [[Paragraph(inline(c), styles["cellhead"]) for c in header]]
    for row in body:
        row = row + [""] * (len(header) - len(row))
        data.append([Paragraph(inline(c), styles["cell"]) for c in row[: len(header)]])

    table = Table(data, colWidths=column_widths(rows), repeatRows=1, hAlign="CENTER")
    table.setStyle(
        TableStyle(
            [
                ("GRID", (0, 0), (-1, -1), 0.5, GRID),
                ("BACKGROUND", (0, 0), (-1, 0), HEADER_BG),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F4F7FB")]),
            ]
        )
    )
    return table


def parse(md_text, styles):
    lines = md_text.split("\n")
    story = []
    in_title_block = True
    seen_first_section = False
    i = 0

    while i < len(lines):
        raw = lines[i]
        line = raw.strip()

        if not line:
            i += 1
            continue

        if line.startswith("|") and i + 1 < len(lines) and is_separator(lines[i + 1]):
            rows = [split_row(line)]
            i += 2
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(split_row(lines[i]))
                i += 1
            story.append(Spacer(1, 4))
            story.append(make_table(rows, styles))
            continue

        if line.startswith("---"):
            if in_title_block:
                in_title_block = False
                story.append(Spacer(1, 10))
            i += 1
            continue

        if line.startswith("### "):
            story.append(Paragraph(inline(line[4:]), styles["h2"]))
            i += 1
            continue

        if line.startswith("## "):
            text = line[3:]
            if in_title_block:
                story.append(Paragraph(inline(text), styles["subtitle"]))
            else:
                if re.match(r"^\d+\.\s", text):
                    if seen_first_section:
                        story.append(PageBreak())
                    seen_first_section = True
                story.append(Paragraph(inline(text), styles["h1"]))
            i += 1
            continue

        if line.startswith("# "):
            story.append(Spacer(1, 1.5 * cm))
            story.append(Paragraph(inline(line[2:]), styles["title"]))
            i += 1
            continue

        # Standalone italic line renders as a figure or table caption.
        if line.startswith("*") and line.endswith("*") and not line.startswith("**"):
            story.append(Paragraph(inline(line), styles["caption"]))
            i += 1
            continue

        numbered = re.match(r"^(\d+)\.\s+(.*)", line)
        if numbered:
            story.append(
                Paragraph(f"{numbered.group(1)}. {inline(numbered.group(2))}", styles["listitem"])
            )
            i += 1
            continue

        if line.startswith("- "):
            story.append(Paragraph(f"\u2022 {inline(line[2:])}", styles["listitem"]))
            i += 1
            continue

        style = styles["titlemeta"] if in_title_block else styles["body"]
        if not in_title_block and line.startswith("**") and line.endswith("**"):
            style = styles["flush"]
        story.append(Paragraph(inline(line), style))
        i += 1

    return story


def glue_captions(story, frame_height):
    """Bind a caption to the table above it, unless that would strand a page.

    A table taller than roughly half the frame is left free to split, otherwise
    KeepTogether pushes it to a fresh page and leaves a large blank gap behind.
    """
    limit = frame_height * 0.55
    out = []
    for flowable in story:
        pairable = (
            isinstance(flowable, Paragraph)
            and flowable.style.name == "caption"
            and out
            and isinstance(out[-1], Table)
        )
        if pairable:
            table = out[-1]
            _, height = table.wrap(CONTENT_WIDTH, frame_height)
            if height <= limit:
                out[-1] = KeepTogether([out.pop(), flowable])
                continue
        out.append(flowable)
    return out


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Times", 10.5)
    canvas.setFillColor(colors.HexColor("#555555"))
    canvas.drawCentredString(A4[0] / 2, 1.4 * cm, str(canvas.getPageNumber()))
    canvas.restoreState()


def main():
    register_fonts()
    styles = build_styles()

    doc = BaseDocTemplate(
        str(OUTPUT),
        pagesize=A4,
        leftMargin=LEFT_MARGIN,
        rightMargin=RIGHT_MARGIN,
        topMargin=TOP_MARGIN,
        bottomMargin=BOTTOM_MARGIN,
        title="So sanh he thong thanh toan cua mot so doanh nghiep lon tai Viet Nam",
        author="Bao cao mon Thanh toan dien tu",
    )
    frame = Frame(
        doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="body"
    )
    doc.addPageTemplates([PageTemplate(id="main", frames=[frame], onPage=footer)])

    story = parse(SOURCE.read_text(encoding="utf-8"), styles)

    doc.build(glue_captions(story, doc.height))
    print(f"Wrote {OUTPUT} ({OUTPUT.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
