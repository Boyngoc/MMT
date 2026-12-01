"""Shared OOXML / OMML and academic Word formatting helpers (Section 4 rules).

Provides:
- Standard A4 page setup & Times New Roman 13 pt justified typography
- Native Microsoft Word Equations (OMML <m:oMath>) constructors
- Clean bordered tables, figure embedding with captions, and code blocks
"""

from __future__ import annotations

import re
from pathlib import Path
from lxml import etree
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor

FONT_NAME = "Times New Roman"
MATH_FONT = "Cambria Math"
BODY_SIZE = Pt(13)
TABLE_SIZE = Pt(11.0)
BLACK = RGBColor(0, 0, 0)

M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def _m(tag: str, *children) -> etree._Element:
    el = etree.Element(f"{{{M_NS}}}{tag}")
    for child in children:
        if isinstance(child, list):
            for c in child:
                el.append(c)
        elif child is not None:
            el.append(child)
    return el


def _w(tag: str, attrib: dict | None = None, *children) -> etree._Element:
    el = etree.Element(f"{{{W_NS}}}{tag}", attrib or {})
    for child in children:
        el.append(child)
    return el


def _wrap(items) -> list[etree._Element]:
    return items if isinstance(items, list) else [items]


def mr(text: str, plain: bool = False, sz_half_pt: int = 26) -> etree._Element:
    """Create an OMML math run <m:r>."""
    r = etree.Element(f"{{{M_NS}}}r")
    if plain:
        r.append(_m("rPr", etree.Element(f"{{{M_NS}}}sty", {f"{{{M_NS}}}val": "p"})))
    w_rpr = _w(
        "rPr",
        None,
        _w("rFonts", {f"{{{W_NS}}}ascii": MATH_FONT, f"{{{W_NS}}}hAnsi": MATH_FONT}),
        _w("sz", {f"{{{W_NS}}}val": str(sz_half_pt)}),
        _w("szCs", {f"{{{W_NS}}}val": str(sz_half_pt)}),
    )
    r.append(w_rpr)
    t = etree.Element(f"{{{M_NS}}}t")
    if text.startswith(" ") or text.endswith(" "):
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    t.text = text
    r.append(t)
    return r


def m_sub(base, sub) -> etree._Element:
    return _m("sSub", _m("e", *_wrap(base)), _m("sub", *_wrap(sub)))


def m_sup(base, sup) -> etree._Element:
    return _m("sSup", _m("e", *_wrap(base)), _m("sup", *_wrap(sup)))


def m_subsup(base, sub, sup) -> etree._Element:
    return _m("sSubSup", _m("e", *_wrap(base)), _m("sub", *_wrap(sub)), _m("sup", *_wrap(sup)))


def m_frac(num, den) -> etree._Element:
    return _m("f", _m("num", *_wrap(num)), _m("den", *_wrap(den)))


def m_sqrt(expr) -> etree._Element:
    rad_pr = _m("radPr", etree.Element(f"{{{M_NS}}}degHide", {f"{{{M_NS}}}val": "1"}))
    return _m("rad", rad_pr, _m("deg"), _m("e", *_wrap(expr)))


def m_sum(sub, expr, sup=None) -> etree._Element:
    nary_pr = _m(
        "naryPr",
        etree.Element(f"{{{M_NS}}}chr", {f"{{{M_NS}}}val": "∑"}),
        etree.Element(f"{{{M_NS}}}limLoc", {f"{{{M_NS}}}val": "undOvr"}),
    )
    if sup is None:
        nary_pr.append(etree.Element(f"{{{M_NS}}}supHide", {f"{{{M_NS}}}val": "1"}))
    sup_el = _m("sup") if sup is None else _m("sup", *_wrap(sup))
    return _m("nary", nary_pr, _m("sub", *_wrap(sub)), sup_el, _m("e", *_wrap(expr)))


def m_acc(base, char: str) -> etree._Element:
    acc_pr = _m("accPr", etree.Element(f"{{{M_NS}}}chr", {f"{{{M_NS}}}val": char}))
    return _m("acc", acc_pr, _m("e", *_wrap(base)))


def m_hat(base) -> etree._Element:
    return m_acc(base, "\u0302")


def m_bar(base) -> etree._Element:
    return m_acc(base, "\u0304")


def m_paren(expr, beg: str = "(", end: str = ")") -> etree._Element:
    d_pr = _m(
        "dPr",
        etree.Element(f"{{{M_NS}}}begChr", {f"{{{M_NS}}}val": beg}),
        etree.Element(f"{{{M_NS}}}endChr", {f"{{{M_NS}}}val": end}),
    )
    return _m("d", d_pr, _m("e", *_wrap(expr)))


def m_omath(*nodes) -> etree._Element:
    return _m("oMath", *nodes)


INLINE_MATH_TOKENS: dict[str, callable] = {
    "rhat_ui": lambda: m_sub(m_hat(mr("r")), mr("ui")),
    "rhat_U1M5": lambda: [m_hat(mr("r")), m_paren([m_sub(mr("U"), mr("1")), mr(", "), m_sub(mr("M"), mr("5"))])],
    "r_U1M5": lambda: [mr("r"), m_paren([m_sub(mr("U"), mr("1")), mr(", "), m_sub(mr("M"), mr("5"))])],
    "rbar_u": lambda: m_sub(m_bar(mr("r")), mr("u")),
    "rbar_v": lambda: m_sub(m_bar(mr("r")), mr("v")),
    "rbar_i": lambda: m_sub(m_bar(mr("r")), mr("i")),
    "rbar_j": lambda: m_sub(m_bar(mr("r")), mr("j")),
    "r_ui": lambda: m_sub(mr("r"), mr("ui")),
    "r_uj": lambda: m_sub(mr("r"), mr("uj")),
    "r_vi": lambda: m_sub(mr("r"), mr("vi")),
    "r_vj": lambda: m_sub(mr("r"), mr("vj")),
    "I_uv": lambda: m_sub(mr("I"), mr("uv")),
    "I_u": lambda: m_sub(mr("I"), mr("u")),
    "I_v": lambda: m_sub(mr("I"), mr("v")),
    "U_ij": lambda: m_sub(mr("U"), mr("ij")),
    "U_i": lambda: m_sub(mr("U"), mr("i")),
    "U_j": lambda: m_sub(mr("U"), mr("j")),
    "N_k_ui": lambda: [m_sub(mr("N"), mr("k")), m_paren(mr("u; i"))],
    "N_k_iu": lambda: [m_sub(mr("N"), mr("k")), m_paren(mr("i; u"))],
    "N_k_i": lambda: [m_sub(mr("N"), mr("k")), m_paren(mr("i"))],
    "sim_Pearson_uv": lambda: [m_sub(mr("sim", plain=True), mr("Pearson", plain=True)), m_paren(mr("u, v"))],
    "sim_Pearson_U1U2": lambda: [m_sub(mr("sim", plain=True), mr("Pearson", plain=True)), m_paren([m_sub(mr("U"), mr("1")), mr(", "), m_sub(mr("U"), mr("2"))])],
    "sim_Pearson_U1U4": lambda: [m_sub(mr("sim", plain=True), mr("Pearson", plain=True)), m_paren([m_sub(mr("U"), mr("1")), mr(", "), m_sub(mr("U"), mr("4"))])],
    "sim_AdjCos_ij": lambda: [m_sub(mr("sim", plain=True), mr("AdjCos", plain=True)), m_paren(mr("i, j"))],
    "sim_cos_ij": lambda: [m_sub(mr("sim", plain=True), mr("cos", plain=True)), m_paren(mr("i, j"))],
    "sim_uv": lambda: [mr("sim", plain=True), m_paren(mr("u, v"))],
    "sim_ij": lambda: [mr("sim", plain=True), m_paren(mr("i, j"))],
    "R_K_u": lambda: [m_sub(mr("R"), mr("K")), m_paren(mr("u"))],
    "Rel_u": lambda: [mr("Rel", plain=True), m_paren(mr("u"))],
    "rel_p": lambda: m_sub(mr("rel", plain=True), mr("p")),
    "IDCG_K": lambda: [m_sub(mr("IDCG", plain=True), mr("K"))],
    "NDCG_K": lambda: [m_sub(mr("NDCG", plain=True), mr("K"))],
    "O_U2I": lambda: [mr("O", plain=True), m_paren([m_sup(m_paren(mr("U"), "|", "|"), mr("2")), mr("·"), m_paren(mr("I"), "|", "|")])],
    "O_I2U": lambda: [mr("O", plain=True), m_paren([m_sup(m_paren(mr("I"), "|", "|"), mr("2")), mr("·"), m_paren(mr("U"), "|", "|")])],
    "U_gt_I": lambda: [m_paren(mr("U"), "|", "|"), mr(" ≫ "), m_paren(mr("I"), "|", "|")],
    "T_cold": lambda: m_sub(mr("T"), mr("cold", plain=True)),
    "v_i": lambda: m_sub(mr("v"), mr("i")),
    "w_cat": lambda: m_sub(mr("w"), mr("cat", plain=True)),
    "n_i": lambda: m_sub(mr("n"), mr("i")),
}


def set_run_font(run, size=BODY_SIZE, bold: bool = False, italic: bool = False, color=BLACK) -> None:
    run.font.name = FONT_NAME
    run.font.size = size
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = color
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:ascii"), FONT_NAME)
    rFonts.set(qn("w:hAnsi"), FONT_NAME)
    rFonts.set(qn("w:cs"), FONT_NAME)
    rFonts.set(qn("w:eastAsia"), FONT_NAME)


def append_rich_runs(paragraph, text: str, size=BODY_SIZE, bold: bool = False, italic: bool = False) -> None:
    """Parse inline tokens `{{token}}`, `_{sub}`, `^{sup}` into Word runs/OMML."""
    pattern = re.compile(r"\{\{([A-Za-z0-9_]+)\}\}|_\{([^}]+)\}|\^\{([^}]+)\}")
    pos = 0
    for m in pattern.finditer(text):
        if m.start() > pos:
            r = paragraph.add_run(text[pos : m.start()])
            set_run_font(r, size=size, bold=bold, italic=italic)
        if m.group(1) is not None:
            key = m.group(1)
            nodes = INLINE_MATH_TOKENS[key]()
            paragraph._p.append(m_omath(*_wrap(nodes)))
        elif m.group(2) is not None:
            r = paragraph.add_run(m.group(2))
            set_run_font(r, size=size, bold=bold, italic=italic)
            r.font.subscript = True
        elif m.group(3) is not None:
            r = paragraph.add_run(m.group(3))
            set_run_font(r, size=size, bold=bold, italic=italic)
            r.font.superscript = True
        pos = m.end()
    if pos < len(text):
        r = paragraph.add_run(text[pos:])
        set_run_font(r, size=size, bold=bold, italic=italic)


def configure_document() -> Document:
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.left_margin = Cm(2.5)
    sec.right_margin = Cm(2.0)
    sec.top_margin = Cm(2.0)
    sec.bottom_margin = Cm(2.0)

    normal = doc.styles["Normal"]
    normal.font.name = FONT_NAME
    normal.font.size = BODY_SIZE
    normal.font.color.rgb = BLACK
    return doc


def add_major_title(doc: Document, text: str, page_break_before: bool = False) -> None:
    if page_break_before:
        doc.add_page_break()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.first_line_indent = Cm(0)
    pf.space_before = Pt(6)
    pf.space_after = Pt(12)
    pf.line_spacing = 1.35
    pf.keep_with_next = True
    r = p.add_run(text)
    set_run_font(r, size=Pt(15), bold=True)


def add_heading_h2(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf = p.paragraph_format
    pf.first_line_indent = Cm(0)
    pf.space_before = Pt(12)
    pf.space_after = Pt(6)
    pf.line_spacing = 1.35
    pf.keep_with_next = True
    r = p.add_run(text)
    set_run_font(r, size=Pt(14), bold=True)


def add_heading_h3(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf = p.paragraph_format
    pf.first_line_indent = Cm(0)
    pf.space_before = Pt(8)
    pf.space_after = Pt(4)
    pf.line_spacing = 1.35
    pf.keep_with_next = True
    r = p.add_run(text)
    set_run_font(r, size=BODY_SIZE, bold=True)


def add_body(doc: Document, text: str, bold_prefix: str | None = None, indent: bool = True) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf = p.paragraph_format
    pf.first_line_indent = Cm(1.0) if indent else Cm(0)
    pf.space_before = Pt(0)
    pf.space_after = Pt(6)
    pf.line_spacing = 1.4
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        set_run_font(rb, size=BODY_SIZE, bold=True)
    append_rich_runs(p, text, size=BODY_SIZE)


def add_bullet(doc: Document, bold_prefix: str, text: str) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf = p.paragraph_format
    pf.left_indent = Cm(1.0)
    pf.first_line_indent = Cm(0)
    pf.space_before = Pt(0)
    pf.space_after = Pt(4)
    pf.line_spacing = 1.35
    r0 = p.add_run("– " + bold_prefix)
    set_run_font(r0, size=BODY_SIZE, bold=True)
    append_rich_runs(p, text, size=BODY_SIZE)


def add_omml_equation(doc: Document, omath_el: etree._Element, label: str) -> None:
    tbl = doc.add_table(rows=1, cols=3)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False

    tblPr = tbl._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        '<w:bottom w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        '<w:left w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        '<w:right w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        '<w:insideH w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        '<w:insideV w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        "</w:tblBorders>"
    )
    tblPr.append(borders)

    widths = [Cm(1.8), Cm(12.9), Cm(1.8)]
    row = tbl.rows[0]
    for i, w in enumerate(widths):
        row.cells[i].width = w
        row.cells[i].vertical_alignment = WD_ALIGN_VERTICAL.CENTER

    p_eq = row.cells[1].paragraphs[0]
    p_eq.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_eq.paragraph_format.first_line_indent = Cm(0)
    p_eq.paragraph_format.space_before = Pt(4)
    p_eq.paragraph_format.space_after = Pt(4)
    p_eq._p.append(omath_el)

    p_lbl = row.cells[2].paragraphs[0]
    p_lbl.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_lbl.paragraph_format.first_line_indent = Cm(0)
    p_lbl.paragraph_format.space_before = Pt(4)
    p_lbl.paragraph_format.space_after = Pt(4)
    rl = p_lbl.add_run(label)
    set_run_font(rl, size=BODY_SIZE)

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(4)


def add_code_block(doc: Document, lines: list[str]) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf = p.paragraph_format
    pf.left_indent = Cm(0.8)
    pf.first_line_indent = Cm(0)
    pf.space_before = Pt(4)
    pf.space_after = Pt(6)
    pf.line_spacing = 1.15
    pPr = p._p.get_or_add_pPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="F4F6F8"/>')
    pPr.append(shd)
    r = p.add_run("\n".join(lines))
    r.font.name = "Consolas"
    r.font.size = Pt(10.0)
    r.font.color.rgb = BLACK


def add_figure(doc: Document, image_path: Path, caption: str, width_cm: float = 15.8) -> None:
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.first_line_indent = Cm(0)
    p_img.paragraph_format.space_before = Pt(6)
    p_img.paragraph_format.space_after = Pt(3)
    p_img.paragraph_format.keep_with_next = True
    run = p_img.add_run()
    run.add_picture(str(image_path), width=Cm(width_cm))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.first_line_indent = Cm(0)
    p_cap.paragraph_format.space_before = Pt(0)
    p_cap.paragraph_format.space_after = Pt(8)
    append_rich_runs(p_cap, caption, size=Pt(12), italic=True)


def add_table(
    doc: Document,
    caption: str,
    headers: list[str],
    rows: list[list[str]],
    col_widths_cm: list[float],
    font_size=TABLE_SIZE,
) -> None:
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.first_line_indent = Cm(0)
    cap.paragraph_format.space_before = Pt(6)
    cap.paragraph_format.space_after = Pt(4)
    cap.paragraph_format.keep_with_next = True
    append_rich_runs(cap, caption, size=BODY_SIZE, bold=True, italic=True)

    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False

    tblPr = tbl._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="6" w:space="0" w:color="333333"/>'
        '<w:bottom w:val="single" w:sz="6" w:space="0" w:color="333333"/>'
        '<w:left w:val="single" w:sz="6" w:space="0" w:color="333333"/>'
        '<w:right w:val="single" w:sz="6" w:space="0" w:color="333333"/>'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="888888"/>'
        '<w:insideV w:val="single" w:sz="4" w:space="0" w:color="888888"/>'
        "</w:tblBorders>"
    )
    tblPr.append(borders)

    all_rows = [headers] + rows
    for r_idx, row_vals in enumerate(all_rows):
        row = tbl.rows[r_idx]
        for c_idx, val in enumerate(row_vals):
            cell = row.cells[c_idx]
            cell.width = Cm(col_widths_cm[c_idx])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            if r_idx == 0:
                tcPr = cell._tc.get_or_add_tcPr()
                tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="E9ECEF"/>'))
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if r_idx == 0 else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.line_spacing = 1.18
            append_rich_runs(p, str(val), size=font_size, bold=(r_idx == 0))

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(4)
