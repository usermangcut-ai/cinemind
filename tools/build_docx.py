"""Chuyển 1 file Markdown (tiêu đề, đoạn, danh sách, bảng, trích dẫn) -> .docx.
Chạy:  python tools/build_docx.py docs/BAO-CAO-DANH-GIA.md docs/BAO-CAO-DANH-GIA.docx   (cần: pip install python-docx)
"""
import re
import sys

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

FONT, SIZE = "Times New Roman", 13
INLINE = re.compile(r"(\*\*[^*]+\*\*|\*[^*\s][^*]*\*|`[^`]+`)")
LINK = re.compile(r"\[([^\]]+)\]\([^)]+\)")


def run_font(run, size=SIZE, bold=None, italic=None, mono=False, color=None):
    run.font.name = "Consolas" if mono else FONT
    run._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), run.font.name)
    run.font.size = Pt(size - 2 if mono else size)
    run.bold, run.italic = bold, italic
    if color:
        run.font.color.rgb = RGBColor.from_string(color)


def add_inline(par, text, size=SIZE, bold=False, italic=False, color=None):
    text = LINK.sub(r"\1", text).replace("\\*", "*")
    for part in INLINE.split(text):
        if not part:
            continue
        if part.startswith("**"):
            run_font(par.add_run(part[2:-2]), size, True, italic, color=color)
        elif part.startswith("`"):
            run_font(par.add_run(part[1:-1]), size, bold, italic, mono=True, color=color)
        elif part.startswith("*") and len(part) > 2:
            run_font(par.add_run(part[1:-1]), size, bold, True, color=color)
        else:
            run_font(par.add_run(part), size, bold, italic, color=color)


def spacing(par, before=0, after=6, line=1.3, align=WD_ALIGN_PARAGRAPH.LEFT):
    pf = par.paragraph_format
    pf.space_before, pf.space_after, pf.line_spacing, pf.alignment = Pt(before), Pt(after), line, align


def shade(cell, hex_fill):
    sh = OxmlElement("w:shd")
    sh.set(qn("w:val"), "clear")
    sh.set(qn("w:color"), "auto")
    sh.set(qn("w:fill"), hex_fill)
    cell._tc.get_or_add_tcPr().append(sh)


def borders(table):
    el = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        b = OxmlElement(f"w:{edge}")
        b.set(qn("w:val"), "single")
        b.set(qn("w:sz"), "4")
        b.set(qn("w:color"), "999999")
        el.append(b)
    table._tbl.tblPr.append(el)


def add_table(doc, rows):
    cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
    cells = [r for r in cells if not all(re.fullmatch(r":?-{3,}:?", c) for c in r)]
    ncol = max(len(r) for r in cells)
    t = doc.add_table(rows=len(cells), cols=ncol)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    borders(t)
    for i, r in enumerate(cells):
        for j in range(ncol):
            cell = t.cell(i, j)
            par = cell.paragraphs[0]
            spacing(par, after=0, line=1.1)
            add_inline(par, r[j] if j < len(r) else "", size=10.5, bold=(i == 0))
            if i == 0:
                shade(cell, "DCE6F1")
    hdr = t.rows[0]._tr.get_or_add_trPr()  # lặp hàng tiêu đề khi bảng sang trang
    rep = OxmlElement("w:tblHeader")
    rep.set(qn("w:val"), "true")
    hdr.append(rep)
    spacing(doc.add_paragraph(), after=2)


def page_number(section):
    par = section.footer.paragraphs[0]
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = par.add_run()
    for tag, text in (("begin", None), (None, "PAGE"), ("end", None)):
        el = OxmlElement("w:fldChar" if tag else "w:instrText")
        if tag:
            el.set(qn("w:fldCharType"), tag)
        else:
            el.set(qn("xml:space"), "preserve")
            el.text = text
        run._r.append(el)
    run_font(run, 11)


def build(src, dst):
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    sec.top_margin = sec.bottom_margin = Cm(2.0)
    sec.left_margin, sec.right_margin = Cm(2.5), Cm(2.0)
    page_number(sec)
    normal = doc.styles["Normal"]
    normal.font.name, normal.font.size = FONT, Pt(SIZE)
    normal.element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), FONT)

    lines = open(src, encoding="utf-8").read().splitlines()
    i = 0
    while i < len(lines):
        s = lines[i].strip()
        if not s:
            i += 1
            continue
        if s.startswith("|"):
            block = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                block.append(lines[i])
                i += 1
            add_table(doc, block)
            continue
        if s.startswith(">"):
            quote = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                quote.append(lines[i].strip().lstrip(">").strip())
                i += 1
            par = doc.add_paragraph()
            spacing(par, after=8)
            par.paragraph_format.left_indent = Cm(0.6)
            add_inline(par, " ".join(quote), size=12, italic=True, color="444444")
            continue
        m = re.match(r"^(#{1,4}) (.+)$", s)
        if m:
            level, text = len(m.group(1)), m.group(2)
            par = doc.add_paragraph()
            size = {1: 20, 2: 15, 3: 13.5, 4: 13}[level]
            spacing(par, before={1: 0, 2: 14, 3: 10, 4: 8}[level], after=6,
                    align=WD_ALIGN_PARAGRAPH.CENTER if level == 1 else WD_ALIGN_PARAGRAPH.LEFT)
            add_inline(par, text, size=size, bold=True, color="1F3864")
            par.paragraph_format.keep_with_next = True
            i += 1
            continue
        mb = re.match(r"^(- |\d+\. )(.+)$", s)
        if mb:
            par = doc.add_paragraph()
            spacing(par, after=3)
            par.paragraph_format.left_indent = Cm(0.9)
            par.paragraph_format.first_line_indent = Cm(-0.5)
            mark = "•" if mb.group(1) == "- " else mb.group(1).strip()
            run_font(par.add_run(mark + "  "))
            add_inline(par, mb.group(2))
            i += 1
            continue
        bold_line = s.startswith("**") and s.endswith("**") and s.count("**") == 2  # dòng tiêu đề nhỏ (câu hỏi)
        while not bold_line and i + 1 < len(lines) and lines[i + 1].strip() \
                and not re.match(r"^(\||>|#|- |\d+\. )", lines[i + 1].strip()):
            i += 1  # dòng viết tiếp của cùng một đoạn
            s += " " + lines[i].strip()
        par = doc.add_paragraph()
        spacing(par, before=6 if bold_line else 0, after=2 if bold_line else 6, align=WD_ALIGN_PARAGRAPH.JUSTIFY)
        if bold_line:
            par.paragraph_format.keep_with_next = True
        add_inline(par, s)
        i += 1
    doc.save(dst)
    print("saved", dst)


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2])
