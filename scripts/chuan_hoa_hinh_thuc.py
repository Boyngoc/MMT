"""
Chuẩn hóa hình thức quyển báo cáo theo đúng yêu cầu của giảng viên.

Chủ sở hữu: Hoàng (biên tập toàn quyển)

Yêu cầu áp dụng
---------------
1. Đủ các mục, MỖI MỤC Ở ĐẦU MỘT TRANG MỚI, tiêu đề CĂN GIỮA:
   Mục lục · Danh mục hình ảnh · Danh mục bảng biểu · Danh mục từ viết tắt ·
   Chương 1 · Chương 2 · Kết luận · Tài liệu tham khảo.
2. Font Times New Roman, cỡ 13, căn đều hai bên, thụt đầu dòng 1 cm.
3. Tiêu đề in đậm; các tiêu đề CÙNG CẤP dùng CÙNG MỘT định dạng.
4. Đánh số trang ở footer (căn giữa), trang bìa không đánh số.

Quy ước định dạng tiêu đề sau khi chuẩn hóa
-------------------------------------------
    cấp 1 (mục lớn, Chương)   15 pt · in đậm · căn giữa · ngắt trang trước
    cấp 2 (x.y)               14 pt · in đậm · căn trái
    cấp 3 (x.y.z)             13 pt · in đậm · căn trái

Những chỗ CỐ Ý không đụng tới
-----------------------------
* Khối mã nguồn và sơ đồ ASCII (font Consolas): sơ đồ kiến trúc và sơ đồ ERD
  vẽ bằng ký tự, đổi sang Times New Roman là chữ co giãn khác nhau, khung sẽ
  vỡ hết. Đây là ngoại lệ duy nhất với quy định font, và là ngoại lệ thông
  thường trong báo cáo kỹ thuật.
* Công thức toán (Cambria Math): Word bắt buộc dùng font này cho OMML.
* Chữ trong bảng: 11 pt, nhỏ hơn thân bài, cho vừa khổ giấy — thông lệ chung.
  Nhóm đã cân nhắc và CHỐT giữ 11 pt (07/12/2026), không nâng lên 13 pt:
  Bảng 2.10, 2.11 và 2.12 có 8–9 cột, cột hẹp nhất chỉ 1,5 cm trong khung chữ
  16,5 cm; ở 13 pt riêng tiêu đề cột "NDCG@10" đã cần khoảng 1,65 cm nên bảng
  vỡ trang. Muốn đúng 13 pt thì phải xoay ngang trang (cần section riêng, phá
  mạch số trang và phá luôn yêu cầu "mỗi mục ở đầu một trang" hiện đang đạt)
  hoặc tách mỗi bảng thành hai. Cả hai cách đều đắt hơn phần điểm đổi được.
* Caption hình/bảng: căn giữa, in nghiêng, cỡ 12 — tách khỏi thân bài 13 pt
  cho dễ phân biệt, cũng là thông lệ chung của báo cáo khoa học.
* Danh sách ở các Danh mục đầu quyển: căn trái, không thụt dòng.
* Bảng DANH MỤC TỪ VIẾT TẮT (bảng duy nhất ở front matter): giữ 13 pt như
  thân bài, KHÔNG thu về 11 pt — nó là một mục của quyển chứ không phải bảng
  biểu minh họa, và 3 cột rộng rãi nên 13 pt vừa thừa chỗ.

Chạy (sau scripts/ghep_quyen_bao_cao.py):

    python scripts/chuan_hoa_hinh_thuc.py

Script sao lưu ra .docx.bak trước khi ghi và chạy lại được nhiều lần.
"""

from __future__ import annotations

import re
import shutil
import sys
from pathlib import Path

MMT_ROOT = Path(__file__).resolve().parent.parent
if str(MMT_ROOT) not in sys.path:
    sys.path.insert(0, str(MMT_ROOT))

from docx import Document  # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH  # noqa: E402
from docx.oxml import OxmlElement  # noqa: E402
from docx.oxml.ns import qn  # noqa: E402
from docx.shared import Cm, Pt, RGBColor  # noqa: E402

GROUP = MMT_ROOT / "docs" / "BaoCao_TongHop.docx"

FONT = "Times New Roman"
BLACK = RGBColor(0, 0, 0)

# Các mục lớn bắt buộc, theo đúng thứ tự giảng viên yêu cầu.
# "MỞ ĐẦU" không nằm trong danh sách của giảng viên; nhóm thống nhất GIỮ lại
# và đặt ở trang riêng như các mục khác (xem mục 4 kế hoạch phân công).
MAJOR = [
    "MỤC LỤC",
    "DANH MỤC HÌNH ẢNH",
    "DANH MỤC BẢNG BIỂU",
    "DANH MỤC TỪ VIẾT TẮT",
    "MỞ ĐẦU",
    "CHƯƠNG 1",
    "CHƯƠNG 2",
    "KẾT LUẬN",
    "TÀI LIỆU THAM KHẢO",
]

CAPTION_RE = re.compile(r"^(Hình|Bảng)\s+\d+\.\d+\.")
KEEP_FONTS = {"Consolas", "Cambria Math"}


# --------------------------------------------------------------------------
def _is_major(text: str) -> str | None:
    t = text.strip()
    for m in MAJOR:
        if t == m or (m.startswith("CHƯƠNG") and t.startswith(m)):
            return m
    return None


def _outline_level(p) -> int | None:
    ppr = p._p.find(qn("w:pPr"))
    if ppr is None:
        return None
    e = ppr.find(qn("w:outlineLvl"))
    return int(e.get(qn("w:val"))) if e is not None else None


def _in_front_matter(idx: int, start_body: int) -> bool:
    return idx < start_body


def _style_run(run, size: Pt, bold: bool, italic: bool | None = None) -> None:
    """Đặt font/cỡ ở mức run, ghi đè mọi thứ style đang áp."""
    if (run.font.name or "") in KEEP_FONTS:
        return
    run.font.name = FONT
    run.font.size = size
    run.bold = bold
    if italic is not None:
        run.italic = italic
    run.font.color.rgb = BLACK
    rpr = run._r.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(attr), FONT)


def _page_break_before(p, on: bool = True) -> None:
    ppr = p._p.get_or_add_pPr()
    for old in ppr.findall(qn("w:pageBreakBefore")):
        ppr.remove(old)
    if on:
        ppr.append(OxmlElement("w:pageBreakBefore"))


def _strip_manual_page_breaks(p) -> int:
    """
    Bỏ ngắt trang thủ công (<w:br w:type="page"/>) trong đoạn.

    Dùng thuộc tính pageBreakBefore thay cho ngắt thủ công: sửa về sau dễ
    hơn, và không để lại dòng trống đầu trang.
    """
    n = 0
    for br in list(p._p.findall(".//" + qn("w:br"))):
        if br.get(qn("w:type")) == "page":
            br.getparent().remove(br)
            n += 1
    return n


def _has_code(p) -> bool:
    return any((r.font.name or "") in KEEP_FONTS for r in p.runs)


def _run_field(p, instr: str) -> None:
    """
    Chèn một field Word vào đoạn, ví dụ ``instr=" PAGE "``.

    Số trang không thể ghi thành chữ sẵn: nó phụ thuộc cách Word dàn trang.
    Phải chèn field để Word tự tính khi mở và khi in.
    """
    def _add(child):
        r = OxmlElement("w:r")
        rpr = OxmlElement("w:rPr")
        rfonts = OxmlElement("w:rFonts")
        for a in ("w:ascii", "w:hAnsi", "w:cs"):
            rfonts.set(qn(a), FONT)
        rpr.append(rfonts)
        sz = OxmlElement("w:sz")
        sz.set(qn("w:val"), "26")          # 13 pt
        rpr.append(sz)
        r.append(rpr)
        r.append(child)
        p._p.append(r)

    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    _add(begin)

    it = OxmlElement("w:instrText")
    it.set(qn("xml:space"), "preserve")
    it.text = instr
    _add(it)

    sep = OxmlElement("w:fldChar")
    sep.set(qn("w:fldCharType"), "separate")
    _add(sep)

    t = OxmlElement("w:t")
    t.text = "1"                            # giá trị tạm, Word tính lại
    _add(t)

    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    _add(end)


def _bang_front_matter(doc: Document) -> set:
    """
    Các phần tử ``<w:tbl>`` nằm TRƯỚC đoạn MỞ ĐẦU.

    Phải đi theo thứ tự thật của thân tài liệu, không dùng ``doc.tables``:
    danh sách đó chỉ cho biết có những bảng nào, không cho biết bảng nào
    đứng trước mốc MỞ ĐẦU.
    """
    out = set()
    for el in doc.element.body.iterchildren():
        if el.tag == qn("w:p"):
            txt = "".join(n.text or "" for n in el.iter(qn("w:t"))).strip()
            if txt == "MỞ ĐẦU":
                break
        elif el.tag == qn("w:tbl"):
            out.add(el)
    return out


def _don_doan(p) -> None:
    """Xoá hết run trong đoạn — để chạy lại script không nhân đôi số trang."""
    for r in list(p._p.findall(qn("w:r"))):
        p._p.remove(r)


def them_so_trang(doc: Document) -> str:
    """
    Đánh số trang ở footer, căn giữa, Times New Roman 13.

    Giảng viên yêu cầu "mỗi mục nằm ở đầu của 1 trang mới" và có Mục lục —
    cả hai chỉ kiểm tra được khi quyển có số trang. Bản dựng trước không có
    footer nào nên cả quyển không đánh số.

    Trang bìa không đánh số: bật ``titlePg`` rồi để footer trang đầu trống.
    Số trang vẫn tính từ bìa là 1, nên MỤC LỤC là trang 2 — đúng thông lệ.
    """
    done = 0
    for sec in doc.sections:
        sec.different_first_page_header_footer = True

        footer = sec.footer
        footer.is_linked_to_previous = False
        p = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
        _don_doan(p)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pf = p.paragraph_format
        pf.first_line_indent = Cm(0)
        pf.space_before = Pt(0)
        pf.space_after = Pt(0)
        _run_field(p, " PAGE ")

        # footer riêng cho trang bìa: để trống
        first = sec.first_page_footer
        first.is_linked_to_previous = False
        fp = first.paragraphs[0] if first.paragraphs else first.add_paragraph()
        _don_doan(fp)
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER

        done += 1
    return f"{done} section: footer giua, TNR 13, bia khong so"


# --------------------------------------------------------------------------
def chuan_hoa(doc: Document) -> dict:
    paras = doc.paragraphs
    report: dict[str, object] = {}

    # vị trí "MỞ ĐẦU" — trước đó là trang bìa + các danh mục
    start_body = next((i for i, p in enumerate(paras)
                       if p.text.strip() == "MỞ ĐẦU"), 0)

    # ---- 1. Mục lớn: ngắt trang + căn giữa + in đậm, cùng một định dạng ----
    done_major, breaks_added, breaks_cleaned = [], 0, 0
    seen = set()
    for p in paras:
        name = _is_major(p.text)
        if name is None or name in seen:
            continue
        seen.add(name)

        breaks_cleaned += _strip_manual_page_breaks(p)
        # Mục lục là mục đầu tiên sau trang bìa nên vẫn cần sang trang mới
        _page_break_before(p, True)
        breaks_added += 1

        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pf = p.paragraph_format
        pf.first_line_indent = Cm(0)
        pf.space_before = Pt(0)
        pf.space_after = Pt(14)
        pf.line_spacing = 1.35
        for r in p.runs:
            _style_run(r, Pt(15), bold=True, italic=False)
        done_major.append(name)

    report["muc_lon"] = f"{len(done_major)}/{len(MAJOR)} muc: ngat trang + can giua + 15pt dam"
    report["thieu_muc"] = [m for m in MAJOR if m not in seen] or "khong thieu"
    report["ngat_trang_thu_cong_da_bo"] = breaks_cleaned

    # ---- 2. Tiêu đề cấp 2 và cấp 3: cùng cấp cùng định dạng --------------
    lv2 = lv3 = 0
    for p in paras:
        if _is_major(p.text):
            continue
        lv = _outline_level(p)
        if lv is None or lv == 0:
            continue
        size = Pt(14) if lv == 1 else Pt(13)
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        pf = p.paragraph_format
        pf.first_line_indent = Cm(0)
        pf.space_before = Pt(10 if lv == 1 else 8)
        pf.space_after = Pt(5)
        pf.line_spacing = 1.35
        for r in p.runs:
            _style_run(r, size, bold=True, italic=False)
        if lv == 1:
            lv2 += 1
        else:
            lv3 += 1
    report["tieu_de_cap2"] = f"{lv2} doan -> 14pt dam, can trai"
    report["tieu_de_cap3"] = f"{lv3} doan -> 13pt dam, can trai"

    # ---- 3. Thân bài: Times New Roman 13, căn đều, thụt 1 cm -------------
    body, captions, skipped_code, front = 0, 0, 0, 0
    for i, p in enumerate(paras):
        text = p.text.strip()
        if not text:
            continue
        if _is_major(text) or _outline_level(p) is not None:
            continue

        # Front matter PHẢI xét trước caption: các dòng trong Danh mục hình
        # ảnh và Danh mục bảng biểu cũng có dạng "Hình 2.1. ..." nên khớp
        # CAPTION_RE. Nếu để nhánh caption xét trước thì nó cướp mất và cả
        # hai danh mục bị căn giữa + in nghiêng + 12pt như caption, trong
        # khi danh mục phải căn trái, đứng, 13pt.
        if _in_front_matter(i, start_body):  # danh sách ở các Danh mục
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.first_line_indent = Cm(0)
            for r in p.runs:
                _style_run(r, Pt(13), bold=bool(r.bold), italic=False)
            front += 1
            continue

        if CAPTION_RE.match(text):          # caption: căn giữa, nghiêng, 12
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.first_line_indent = Cm(0)
            for r in p.runs:
                _style_run(r, Pt(12), bold=False, italic=True)
            captions += 1
            continue

        if _has_code(p):                    # khối mã / sơ đồ ASCII
            skipped_code += 1
            continue

        pf = p.paragraph_format
        # đoạn gạch đầu dòng giữ nguyên thụt lề trái, không thụt dòng đầu
        is_bullet = text.startswith(("–", "-", "•", "+"))
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pf.first_line_indent = Cm(0) if is_bullet else Cm(1.0)
        if is_bullet and (pf.left_indent is None or pf.left_indent < Cm(0.5)):
            pf.left_indent = Cm(1.0)
        pf.line_spacing = 1.4
        pf.space_after = Pt(6)
        for r in p.runs:
            _style_run(r, Pt(13), bold=bool(r.bold), italic=bool(r.italic))
        body += 1

    report["than_bai"] = f"{body} doan -> TNR 13, can deu 2 ben, thut 1cm"
    report["caption"] = f"{captions} caption -> can giua, nghieng, 12pt"
    report["dong_danh_muc"] = f"{front} dong -> can trai, dung, 13pt"
    report["khoi_ma_giu_nguyen"] = f"{skipped_code} doan (Consolas - so do ASCII)"

    # ---- 4. Bảng: thống nhất Times New Roman, cỡ 11 ----------------------
    # Ngoại lệ: bảng nằm trong front matter (hiện chỉ có bảng DANH MỤC TỪ
    # VIẾT TẮT) giữ đúng 13 pt như thân bài. Bảng đó chỉ có 3 cột rộng rãi
    # nên 13 pt vừa thừa chỗ, mà nó là MỘT MỤC của quyển chứ không phải bảng
    # biểu minh họa — thu nhỏ chữ ở đây là tự tạo ra lỗi "không đúng cỡ 13".
    front_tbls = _bang_front_matter(doc)
    cells, cells_front = 0, 0
    for t in doc.tables:
        la_front = t._tbl in front_tbls
        size = Pt(13) if la_front else Pt(11)
        for row in t.rows:
            for c in row.cells:
                for p in c.paragraphs:
                    if _has_code(p):
                        continue
                    for r in p.runs:
                        if not r.text.strip():
                            continue
                        _style_run(r, size, bold=bool(r.bold), italic=bool(r.italic))
                        if la_front:
                            cells_front += 1
                        else:
                            cells += 1
    report["bang"] = f"{cells} run trong bang -> TNR 11 (dong nhat)"
    report["bang_front_matter"] = (
        f"{cells_front} run (bang tu viet tat) -> TNR 13"
        if cells_front else "khong co bang nao o front matter")

    # ---- 4b. Khối mã / sơ đồ ASCII: thống nhất một cỡ chữ ---------------
    # Đang lẫn 9 / 10 / 10,5 pt. Chọn 9 pt cho cả loạt: dòng dài nhất của sơ
    # đồ ASCII là 76 ký tự, ở 9 pt chiếm ~13,3 cm nên vừa khung chữ 16,5 cm —
    # khung vẽ không bị gãy. Vài dòng kết quả CLI dài hơn sẽ tự xuống dòng,
    # chấp nhận được vì đó là văn bản thường chứ không phải hình vẽ.
    code_runs = 0
    for p in doc.paragraphs:
        for r in p.runs:
            if (r.font.name or "") == "Consolas" and r.text.strip():
                r.font.size = Pt(9)
                code_runs += 1
        if code_runs and _has_code(p):
            p.paragraph_format.left_indent = Cm(0.5)
    report["khoi_ma"] = f"{code_runs} run Consolas -> 9pt (dong nhat)"

    # ---- 4c. Số trang ở footer ------------------------------------------
    report["so_trang"] = them_so_trang(doc)

    # ---- 5. Style Normal làm nền --------------------------------------
    normal = doc.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = Pt(13)
    report["style_normal"] = "Times New Roman 13"

    return report


def main() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, OSError):
        pass

    print("=" * 72)
    print("CHUAN HOA HINH THUC QUYEN BAO CAO")
    print("=" * 72)

    backup = GROUP.with_suffix(".docx.bak")
    shutil.copy2(GROUP, backup)
    print(f"\nSao luu: {backup.name}\n")

    doc = Document(str(GROUP))
    for key, val in chuan_hoa(doc).items():
        print(f"  {key:26} {val}")
    doc.save(str(GROUP))

    print(f"\nDa ghi: {GROUP.name}  ({GROUP.stat().st_size:,} bytes)")
    print("=" * 72)


if __name__ == "__main__":
    main()
