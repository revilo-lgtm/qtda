"""Render thanh-toan-dien-tu-so-sanh.md into a Word document.

Shares the markdown subset parser conventions with build_pdf.py so the two
outputs stay in sync. Body text is Times New Roman 13pt, headings are bold.
"""

import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

BASE_DIR = Path(__file__).resolve().parent
SOURCE = BASE_DIR / "thanh-toan-dien-tu-so-sanh.md"
OUTPUT = BASE_DIR / "thanh-toan-dien-tu-so-sanh.docx"

FONT = "Times New Roman"
BODY_SIZE = Pt(13)
TABLE_SIZE = Pt(10.5)
ACCENT = RGBColor(0x1F, 0x38, 0x64)
HEADER_FILL = "DCE6F1"
STRIPE_FILL = "F4F7FB"


def set_run_font(run, size=BODY_SIZE, bold=False, italic=False, color=None):
    run.font.name = FONT
    run.font.size = size
    run.bold = bold
    run.italic = italic
    if color is not None:
        run.font.color.rgb = color
    # Word needs the complex script and east asian slots set explicitly,
    # otherwise Vietnamese diacritics can fall back to another face.
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(attr), FONT)


def shade(cell, fill):
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    cell._tc.get_or_add_tcPr().append(shd)


def add_page_numbers(section):
    paragraph = section.footer.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER

    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")

    run = paragraph.add_run()
    set_run_font(run, size=Pt(10.5))
    run._element.append(begin)
    run._element.append(instr)
    run._element.append(end)


SEGMENT = re.compile(r"(\*\*.+?\*\*|(?<!\*)\*[^*]+?\*(?!\*))")


def add_rich_text(paragraph, text, size=BODY_SIZE, bold=False, color=None):
    """Write text into a paragraph, honouring **bold** and *italic* spans."""
    for part in SEGMENT.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            run = paragraph.add_run(part[2:-2])
            set_run_font(run, size=size, bold=True, color=color)
        elif part.startswith("*") and part.endswith("*"):
            run = paragraph.add_run(part[1:-1])
            set_run_font(run, size=size, bold=bold, italic=True, color=color)
        else:
            run = paragraph.add_run(part)
            set_run_font(run, size=size, bold=bold, color=color)


def split_row(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def is_separator(line):
    return bool(re.fullmatch(r"\|[\s:|-]+\|", line.strip())) and "-" in line


def add_paragraph(doc, text, *, size=BODY_SIZE, bold=False, color=None,
                  align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent=None,
                  space_before=0, space_after=6, line_spacing=1.5):
    paragraph = doc.add_paragraph()
    fmt = paragraph.paragraph_format
    fmt.alignment = align
    fmt.space_before = Pt(space_before)
    fmt.space_after = Pt(space_after)
    fmt.line_spacing = line_spacing
    if indent is not None:
        fmt.first_line_indent = indent
    add_rich_text(paragraph, text, size=size, bold=bold, color=color)
    return paragraph


def add_table(doc, rows):
    header, body = rows[0], rows[1:]
    table = doc.add_table(rows=1, cols=len(header))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True

    for cell, text in zip(table.rows[0].cells, header):
        shade(cell, HEADER_FILL)
        paragraph = cell.paragraphs[0]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.space_after = Pt(2)
        add_rich_text(paragraph, text, size=TABLE_SIZE, bold=True, color=ACCENT)

    # Repeat the header when a long table spans several pages.
    tr_pr = table.rows[0]._tr.get_or_add_trPr()
    tr_pr.append(OxmlElement("w:tblHeader"))

    for index, row in enumerate(body):
        row = row + [""] * (len(header) - len(row))
        cells = table.add_row().cells
        for cell, text in zip(cells, row[: len(header)]):
            if index % 2 == 1:
                shade(cell, STRIPE_FILL)
            paragraph = cell.paragraphs[0]
            paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
            paragraph.paragraph_format.space_after = Pt(2)
            add_rich_text(paragraph, text, size=TABLE_SIZE)
    return table


def configure(doc):
    normal = doc.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = BODY_SIZE
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    normal.element.rPr.rFonts.set(qn("w:cs"), FONT)

    section = doc.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.left_margin = Cm(3)
    section.right_margin = Cm(2)
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.5)
    add_page_numbers(section)
    return section


def build():
    doc = Document()
    configure(doc)

    lines = SOURCE.read_text(encoding="utf-8").split("\n")
    in_title_block = True
    seen_first_section = False
    i = 0

    while i < len(lines):
        line = lines[i].strip()

        if not line:
            i += 1
            continue

        if line.startswith("|") and i + 1 < len(lines) and is_separator(lines[i + 1]):
            rows = [split_row(line)]
            i += 2
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(split_row(lines[i]))
                i += 1
            add_table(doc, rows)
            continue

        if line.startswith("---"):
            if in_title_block:
                in_title_block = False
            i += 1
            continue

        if line.startswith("### "):
            add_paragraph(
                doc, line[4:], bold=True, align=WD_ALIGN_PARAGRAPH.LEFT,
                space_before=11, space_after=6, line_spacing=1.15,
            )
            i += 1
            continue

        if line.startswith("## "):
            text = line[3:]
            if in_title_block:
                add_paragraph(
                    doc, text, size=Pt(13.5), bold=True, color=ACCENT,
                    align=WD_ALIGN_PARAGRAPH.CENTER, line_spacing=1.15,
                )
            else:
                if re.match(r"^\d+\.\s", text):
                    if seen_first_section:
                        doc.add_page_break()
                    seen_first_section = True
                add_paragraph(
                    doc, text, size=Pt(14.5), bold=True, color=ACCENT,
                    align=WD_ALIGN_PARAGRAPH.LEFT, space_before=14,
                    space_after=9, line_spacing=1.15,
                )
            i += 1
            continue

        if line.startswith("# "):
            add_paragraph(
                doc, line[2:], size=Pt(17), bold=True, color=ACCENT,
                align=WD_ALIGN_PARAGRAPH.CENTER, space_before=24,
                space_after=8, line_spacing=1.15,
            )
            i += 1
            continue

        if line.startswith("*") and line.endswith("*") and not line.startswith("**"):
            add_paragraph(
                doc, line, size=Pt(12), align=WD_ALIGN_PARAGRAPH.CENTER,
                space_before=5, space_after=12, line_spacing=1.15,
            )
            i += 1
            continue

        numbered = re.match(r"^(\d+)\.\s+(.*)", line)
        if numbered:
            add_paragraph(
                doc, f"{numbered.group(1)}. {numbered.group(2)}",
                indent=Cm(1), space_after=4, line_spacing=1.4,
            )
            i += 1
            continue

        if line.startswith("- "):
            add_paragraph(
                doc, f"\u2022 {line[2:]}", indent=Cm(1),
                space_after=4, line_spacing=1.4,
            )
            i += 1
            continue

        if in_title_block:
            add_paragraph(doc, line, align=WD_ALIGN_PARAGRAPH.CENTER, line_spacing=1.15)
        elif line.startswith("**") and line.endswith("**"):
            add_paragraph(doc, line)
        else:
            add_paragraph(doc, line, indent=Cm(1))
        i += 1

    doc.save(OUTPUT)
    print(f"Wrote {OUTPUT} ({OUTPUT.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    build()
