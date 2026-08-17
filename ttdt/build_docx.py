"""Render thanh-toan-dien-tu.md into a plain Word document.

Deliberately plain: black text, Times New Roman 13pt, bold headings, simple
grid tables, no colours and no per section page breaks.
"""

import re
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt
from docx.text.run import Run

BASE_DIR = Path(__file__).resolve().parent
SOURCE = BASE_DIR / "thanh-toan-dien-tu.md"
OUTPUT = BASE_DIR / "thanh-toan-dien-tu.docx"

FONT = "Times New Roman"
BODY = Pt(13)
CELL = Pt(11)


def set_font(run, size=BODY, bold=False, italic=False):
    run.font.name = FONT
    run.font.size = size
    run.bold = bold
    run.italic = italic
    # Word needs every font slot set, otherwise Vietnamese diacritics can
    # fall back to a different face.
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for slot in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(slot), FONT)


SEGMENT = re.compile(r"(\*\*.+?\*\*|(?<!\*)\*[^*]+?\*(?!\*))")
URL = re.compile(r"https?://[^\s]+")


def add_link(paragraph, url, size):
    """Underlined, still-black run that Word opens as an external link."""
    node = OxmlElement("w:hyperlink")
    node.set(qn("r:id"), paragraph.part.relate_to(url, RT.HYPERLINK, is_external=True))
    element = OxmlElement("w:r")
    node.append(element)
    paragraph._p.append(node)
    run = Run(element, paragraph)
    run.text = url
    set_font(run, size)
    run.font.underline = True


def write_plain(paragraph, text, size, bold, italic):
    position = 0
    for match in URL.finditer(text):
        url = match.group().rstrip(".,;:)")
        if position < match.start():
            set_font(paragraph.add_run(text[position:match.start()]), size, bold, italic)
        add_link(paragraph, url, size)
        position = match.start() + len(url)
    if position < len(text):
        set_font(paragraph.add_run(text[position:]), size, bold, italic)


def write(paragraph, text, size=BODY, bold=False):
    for part in SEGMENT.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            write_plain(paragraph, part[2:-2], size, True, False)
        elif part.startswith("*") and part.endswith("*"):
            write_plain(paragraph, part[1:-1], size, bold, True)
        else:
            write_plain(paragraph, part, size, bold, False)


def para(doc, text, *, size=BODY, bold=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
         indent=None, hanging=None, before=0, after=6, spacing=1.4,
         keep_with_next=False):
    paragraph = doc.add_paragraph()
    fmt = paragraph.paragraph_format
    fmt.alignment = align
    fmt.space_before = Pt(before)
    fmt.space_after = Pt(after)
    fmt.line_spacing = spacing
    fmt.keep_with_next = keep_with_next
    if hanging:
        # Wrapped lines line up under the text, not under the marker, which
        # needs a wider gutter once the reference numbers reach two digits.
        fmt.left_indent = Cm(0.5 + hanging)
        fmt.first_line_indent = Cm(-hanging)
    elif indent is not None:
        fmt.first_line_indent = indent
    write(paragraph, text, size=size, bold=bold)
    return paragraph


def split_row(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def is_separator(line):
    return bool(re.fullmatch(r"\|[\s:|-]+\|", line.strip())) and "-" in line


def add_table(doc, rows):
    header, body = rows[0], rows[1:]
    table = doc.add_table(rows=1, cols=len(header))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    for cell, text in zip(table.rows[0].cells, header):
        paragraph = cell.paragraphs[0]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.space_after = Pt(2)
        write(paragraph, text, size=CELL, bold=True)

    # Repeat the header row when the table runs onto the next page.
    table.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))

    for row in body:
        row = row + [""] * (len(header) - len(row))
        for cell, text in zip(table.add_row().cells, row[: len(header)]):
            paragraph = cell.paragraphs[0]
            paragraph.paragraph_format.space_after = Pt(2)
            write(paragraph, text, size=CELL)

    doc.add_paragraph().paragraph_format.space_after = Pt(4)
    return table


def page_numbers(section):
    paragraph = section.footer.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run()
    set_font(run, Pt(11))
    for tag, attr, value in (
        ("w:fldChar", "w:fldCharType", "begin"),
        ("w:instrText", None, "PAGE"),
        ("w:fldChar", "w:fldCharType", "end"),
    ):
        element = OxmlElement(tag)
        if attr:
            element.set(qn(attr), value)
        else:
            element.set(qn("xml:space"), "preserve")
            element.text = value
        run._element.append(element)


def configure(doc):
    normal = doc.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = BODY
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    normal.element.rPr.rFonts.set(qn("w:cs"), FONT)

    section = doc.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.left_margin = Cm(3)
    section.right_margin = Cm(2)
    section.top_margin = Cm(2)
    section.bottom_margin = Cm(2)
    page_numbers(section)


def build():
    doc = Document()
    configure(doc)

    lines = SOURCE.read_text(encoding="utf-8").split("\n")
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

        if line.startswith("### "):
            para(doc, line[4:], bold=True, align=WD_ALIGN_PARAGRAPH.LEFT,
                 before=8, after=4, spacing=1.15, keep_with_next=True)
        elif line.startswith("## "):
            para(doc, line[3:], size=Pt(13.5), bold=True,
                 align=WD_ALIGN_PARAGRAPH.LEFT, before=12, after=6, spacing=1.15,
                 keep_with_next=True)
        elif line.startswith("# "):
            para(doc, line[2:], size=Pt(15), bold=True,
                 align=WD_ALIGN_PARAGRAPH.CENTER, after=4, spacing=1.15)
        elif re.fullmatch(r"\*\*.+\*\*", line):
            para(doc, line, align=WD_ALIGN_PARAGRAPH.LEFT, before=8, after=3,
                 spacing=1.15, keep_with_next=True)
        elif re.match(r"^\d+\.\s", line):
            # Reference entries: left aligned so the long URLs are not stretched.
            para(doc, line, align=WD_ALIGN_PARAGRAPH.LEFT, hanging=0.9, after=4)
        elif line.startswith("- "):
            para(doc, f"\u2022 {line[2:]}", hanging=0.5, after=3)
        elif i > 0 and lines[i - 1].strip().startswith("# "):
            para(doc, line, align=WD_ALIGN_PARAGRAPH.CENTER, after=12, spacing=1.15)
        else:
            para(doc, line, indent=Cm(1))
        i += 1

    doc.save(OUTPUT)
    print(f"Wrote {OUTPUT} ({OUTPUT.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    build()
