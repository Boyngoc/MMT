"""
Ghép quyển báo cáo hoàn chỉnh.

Chủ sở hữu: Hoàng (nhiệm vụ "ghép và biên tập toàn quyển" — Tuần 6)

Script chạy 5 bước trên ``docs/BaoCao_TongHop.docx``:

1. Chép mục 2.6 (Hùng viết, kèm 8 hình) từ ``docs/BaoCao_Hung_HoanChinh.docx``
   sang đúng chỗ đang để ``[CHƯA VIẾT]``. Phần khó là hình: sao chép XML
   thuần sẽ làm hỏng ảnh, vì ``r:embed`` trỏ tới quan hệ (relationship) của
   file nguồn — phải mang theo cả phần ảnh và ánh xạ lại id.
1d–1h. Năm bước sửa NỘI DUNG (văn bản của chính báo cáo, khác với phần hình
   thức do ``scripts/chuan_hoa_hinh_thuc.py`` lo): chép mục 2.3 đầy đủ từ bản
   của Hùng để thay bản 4 đoạn đang có, chèn tiểu mục 2.1.5 giải trình ranh
   giới giữa phần tự cài đặt và phần dùng thư viện, chèn tiểu mục 2.3.6 về kết
   quả thực nghiệm hàng mới, thêm caption cho hai bảng ở mục 2.1, và viết lại
   các đoạn còn giọng báo cáo tiến độ nhóm. Văn bản của năm bước này nằm ở
   ``scripts/noi_dung_bo_sung.py``. Cả năm phải chạy TRƯỚC bước 2 và bước 4 để
   caption mới được đánh số và vào được danh mục.
2. Đánh số lại toàn bộ caption hình và bảng theo thứ tự xuất hiện, tách theo
   chương. Trước khi ghép, quyển đang có ba hệ đánh số lẫn nhau (Bảng 1.1,
   Bảng B.1, Bảng 2.3) và phần của Hùng còn trùng số với phần của Hoàng.
3. Gán outline level cho mọi tiêu đề, để Word dựng được Mục lục tự động.
   Dùng ``w:outlineLvl`` thay vì đổi sang style Heading — giữ nguyên định
   dạng chữ mà vẫn vào được mục lục.
4. Chèn MỤC LỤC (field TOC thật, Word tự điền số trang), DANH MỤC HÌNH ẢNH,
   DANH MỤC BẢNG BIỂU và DANH MỤC TỪ VIẾT TẮT — đủ các mục giảng viên yêu
   cầu, mỗi mục ở đầu một trang riêng, tiêu đề căn giữa.
5. Bật ``updateFields`` để Word cập nhật mục lục ngay khi mở file.

Chạy (THỨ TỰ quan trọng — script này ghép bản đã có đủ nội dung):

    python scripts/build_hoang_report.py      # điền mục 2.2 + Kết luận trước
    python scripts/ghep_quyen_bao_cao.py      # rồi mới ghép và đánh số toàn quyển

Script sao lưu ra ``.docx.bak`` trước khi ghi, và chạy lại được nhiều lần:
bước nào đã làm rồi thì bỏ qua.

Sau khi chạy, mở file bằng Word một lần rồi lưu lại: Word sẽ điền số trang
cho Mục lục (script không tính được số trang vì việc đó cần dàn trang thật).
"""

from __future__ import annotations

import copy
import io
import re
import shutil
import sys
from pathlib import Path
from typing import Optional

MMT_ROOT = Path(__file__).resolve().parent.parent
if str(MMT_ROOT) not in sys.path:
    sys.path.insert(0, str(MMT_ROOT))

from docx import Document  # noqa: E402
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT  # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH  # noqa: E402
from docx.oxml import OxmlElement, parse_xml  # noqa: E402
from docx.oxml.ns import nsdecls, qn  # noqa: E402
from docx.shared import Cm, Pt  # noqa: E402
from docx.text.paragraph import Paragraph  # noqa: E402

from experiments.docx_utils import add_table, configure_document  # noqa: E402
from scripts.noi_dung_bo_sung import (  # noqa: E402
    BANG_KET_QUA_23_CAPTION,
    BANG_KET_QUA_23_HEADER,
    BANG_KET_QUA_23_ROWS,
    BANG_KET_QUA_23_WIDTHS,
    BANG_ENDPOINT_HEADER,
    BANG_VI_DU_126_CAPTION,
    BANG_VI_DU_126_HEADER,
    BANG_VI_DU_126_ROWS,
    BANG_VI_DU_126_WIDTHS,
    BANG_ENDPOINT_ROWS,
    CAPTION_BANG,
    KET_QUA_23,
    MUC_244_DAU_NHAN,
    MUC_244_SO_CONG_THUC,
    SUA_GIONG_TIEN_DO,
    SUA_MAU_THUAN,
    SUA_SO_LIEU_SAI,
    TAI_LIEU_BO_SUNG,
    TIEU_MUC_RANH_GIOI,
    VAN_PHONG_C1,
    VI_DU_126,
    VI_DU_126_TIEU_DE,
    dung_muc_244,
)

DOCS = MMT_ROOT / "docs"
GROUP = DOCS / "BaoCao_TongHop.docx"
HUNG = DOCS / "BaoCao_Hung_HoanChinh.docx"

FONT = "Times New Roman"

# Từ viết tắt dùng trong quyển, dạng (viết tắt, tên đầy đủ tiếng Anh, nghĩa
# tiếng Việt) — đúng ba cột của bảng danh mục ở bước 4. Chỉ những từ THỰC SỰ
# xuất hiện mới được đưa vào danh mục: danh mục liệt kê từ không có trong bài
# là lỗi hình thức.
#
# CSDL là từ viết tắt tiếng Việt nên không có tên tiếng Anh — ô đó để trống
# chứ không bịa ra một cụm tiếng Anh không ai dùng.
ABBREVIATIONS = [
    ("AI", "Artificial Intelligence", "Trí tuệ nhân tạo"),
    ("ANN", "Approximate Nearest Neighbors", "Tìm láng giềng gần đúng"),
    ("API", "Application Programming Interface",
     "Giao diện lập trình ứng dụng"),
    ("CF", "Collaborative Filtering", "Lọc cộng tác"),
    ("CLI", "Command Line Interface", "Giao diện dòng lệnh"),
    ("CORS", "Cross-Origin Resource Sharing",
     "Chia sẻ tài nguyên khác nguồn"),
    ("CSDL", "", "Cơ sở dữ liệu"),
    ("EDA", "Exploratory Data Analysis", "Phân tích khám phá dữ liệu"),
    ("IDF", "Inverse Document Frequency", "Tần suất nghịch đảo văn bản"),
    ("JSON", "JavaScript Object Notation", "Định dạng trao đổi dữ liệu"),
    ("KNN", "K-Nearest Neighbors", "K láng giềng gần nhất"),
    ("LSA", "Latent Semantic Analysis", "Phân tích ngữ nghĩa tiềm ẩn"),
    ("MAE", "Mean Absolute Error", "Sai số tuyệt đối trung bình"),
    ("NDCG", "Normalized Discounted Cumulative Gain",
     "Độ đo chất lượng xếp hạng đã chuẩn hóa"),
    ("REST", "Representational State Transfer",
     "Kiểu kiến trúc dịch vụ web"),
    ("RMSE", "Root Mean Squared Error",
     "Căn bậc hai sai số bình phương trung bình"),
    ("SPA", "Single Page Application", "Ứng dụng web một trang"),
    ("SQL", "Structured Query Language", "Ngôn ngữ truy vấn có cấu trúc"),
    ("SVD", "Singular Value Decomposition", "Phân rã giá trị kỳ dị"),
    ("TF-IDF", "Term Frequency – Inverse Document Frequency",
     "Tần suất từ – Tần suất nghịch đảo văn bản"),
]

# Ba cột của bảng danh mục từ viết tắt (cm). Tổng 16,5 cm = đúng khung chữ.
VIET_TAT_HEADER = ["Từ viết tắt", "Tên đầy đủ (tiếng Anh)", "Nghĩa tiếng Việt"]
VIET_TAT_WIDTHS = [2.4, 7.1, 7.0]

# Tiêu đề cấp 1 (mỗi mục ở đầu một trang mới, căn giữa)
MAJOR_TITLES = (
    "MỤC LỤC", "DANH MỤC HÌNH ẢNH", "DANH MỤC BẢNG BIỂU",
    "DANH MỤC TỪ VIẾT TẮT", "MỞ ĐẦU", "KẾT LUẬN", "TÀI LIỆU THAM KHẢO",
)

CAPTION_RE = re.compile(r"^(Hình|Bảng)\s+([A-Z0-9]+(?:\.\d+)*)\.\s*(.*)$", re.DOTALL)


def _dau_than_bai(doc) -> int:
    """
    Chỉ số đoạn MỞ ĐẦU — mốc phân chia front matter và thân quyển.

    Mọi thứ trước MỞ ĐẦU (trang bìa, mục lục, ba danh mục) do bước 4 sinh
    ra. Các dòng trong DANH MỤC HÌNH ẢNH / BẢNG BIỂU có đúng dạng
    "Hình 2.1. ..." nên nếu không chặn thì bước 2 sẽ đếm chúng là caption và
    đánh số lại chính danh mục: chạy script lần thứ hai là 14 hình thành 28.
    Lần chạy đầu không lộ lỗi vì lúc đó hai danh mục chưa tồn tại.
    """
    for i, p in enumerate(doc.paragraphs):
        if p.text.strip() == "MỞ ĐẦU":
            return i
    return 0


# ==========================================================================
# Tiện ích chung
# ==========================================================================
def _para_text(el) -> str:
    return "".join(n.text or "" for n in el.iter(qn("w:t")))


def _set_font(run, size=Pt(13), bold=False, italic=False):
    run.font.name = FONT
    run.font.size = size
    run.bold = bold
    run.italic = italic
    rpr = run._r.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs"):
        rfonts.set(qn(attr), FONT)


# ==========================================================================
# BƯỚC 1 — chép mục 2.6 kèm hình
# ==========================================================================
def _clone_element(el, src_part, dst_part, docpr_counter: list) -> "object":
    """
    Nhân bản một phần tử XML sang tài liệu khác, mang theo cả ảnh.

    Deepcopy thuần sẽ cho ra ảnh hỏng: thẻ ``<a:blip r:embed="rId7">`` trỏ
    tới quan hệ số 7 CỦA FILE NGUỒN, sang file đích số đó là thứ khác hoặc
    không tồn tại. Hàm này tìm từng ảnh, đăng ký phần ảnh đó vào tài liệu
    đích rồi ghi lại id mới.

    Đồng thời đánh lại ``wp:docPr/@id`` cho duy nhất — Word báo lỗi file
    hỏng nếu hai đối tượng vẽ trùng id.
    """
    new = copy.deepcopy(el)

    for blip in new.findall(".//" + qn("a:blip")):
        rid = blip.get(qn("r:embed"))
        if not rid:
            continue
        image_part = src_part.related_parts[rid]
        # KHÔNG dùng dst_part.relate_to(image_part): làm vậy là mượn nguyên
        # đối tượng part của file nguồn, kèm theo cả tên part của nó
        # (/word/media/image1.png). Tên đó đụng với tên mà tài liệu đích tự
        # cấp cho ảnh của chính nó, gói .docx sinh ra có hai entry trùng tên
        # và khi mở lại thì một ảnh ĐÈ LÊN ảnh kia — mất hình mà không báo
        # lỗi gì. Thay vào đó nạp lại từ dữ liệu thô để tài liệu đích tự cấp
        # tên part mới (và tự gộp nếu trùng ảnh thật).
        new_rid, _ = dst_part.get_or_add_image(io.BytesIO(image_part.blob))
        blip.set(qn("r:embed"), new_rid)

    for docpr in new.findall(".//" + qn("wp:docPr")):
        docpr_counter[0] += 1
        docpr.set("id", str(9000 + docpr_counter[0]))

    return new


def buoc1_chep_muc_26(doc: Document) -> str:
    anchor = None
    for p in doc.paragraphs:
        if "[CHƯA VIẾT — viết mục 2.6" in p.text:
            anchor = p
            break
    if anchor is None:
        return "khong thay cho trong (co the da chep truoc do)"

    src = Document(str(HUNG))
    kids = list(src.element.body.iterchildren())

    # Xác định khoảng bằng mốc văn bản, không dùng chỉ số cứng — bản của
    # Hùng còn sửa tiếp thì script vẫn chạy đúng.
    start = end = None
    for i, ch in enumerate(kids):
        if ch.tag != qn("w:p"):
            continue
        t = _para_text(ch).strip()
        if start is None and t.startswith("2.6.1."):
            start = i
        elif start is not None and t.startswith("TÀI LIỆU THAM KHẢO"):
            end = i
            break
    if start is None or end is None:
        raise RuntimeError("Khong tim thay khoang muc 2.6 trong ban cua Hung")

    block = kids[start:end]
    counter = [0]
    cursor = anchor._p
    n_img = 0
    for el in block:
        n_img += len(el.findall(".//" + qn("a:blip")))
        clone = _clone_element(el, src.part, doc.part, counter)
        cursor.addnext(clone)
        cursor = clone
    anchor._p.getparent().remove(anchor._p)

    n_p = sum(1 for e in block if e.tag == qn("w:p"))
    n_t = sum(1 for e in block if e.tag == qn("w:tbl"))
    return f"da chep {len(block)} phan tu ({n_p} doan, {n_t} bang, {n_img} hinh)"


# ==========================================================================
# BƯỚC 1b — chèn ảnh chụp màn hình vào mục 2.5
# ==========================================================================
# Mục 2.5 (Linh viết) để sẵn 4 ô trống kiểu "[HÌNH 2.5.x: ...]" chờ ảnh chụp
# giao diện. Ảnh được chụp từ hệ thống chạy thật (server FastAPI + client
# web), lưu ở docs/figures/. Số hiệu ở đây chỉ là tạm — bước 2 đánh số lại
# toàn quyển theo thứ tự xuất hiện.
SCREENSHOTS = [
    ("[HÌNH 2.5.1",
     "fig_ui_01_tab_phim.png",
     "Giao diện tab Gợi ý xem phim — Top-6 cho User 1 lấy trực tiếp từ server "
     "FastAPI, mỗi thẻ kèm hộp giải thích lý do gợi ý."),
    ("[HÌNH 2.5.2",
     "fig_ui_02_tab_tailieu.png",
     "Giao diện tab Gợi ý tài liệu download (TF-IDF + Cosine KNN) với điểm phù "
     "hợp và độ tương đồng nội dung của từng tài liệu."),
    ("[HÌNH 2.5.3",
     "fig_ui_03_tab_hangmoi.png",
     "Giao diện tab Gợi ý hàng mới ở chế độ Content-based KNN thuần: hai mặt "
     "hàng chưa có lịch sử mua (thẻ #3 và #6) vẫn được xếp hạng nhờ vector "
     "đặc trưng nội dung, điểm dự đoán phân hóa theo độ tương đồng."),
    ("[HÌNH 2.5.4",
     "fig_ui_04_the_ket_qua.png",
     "Cấu trúc một thẻ kết quả: thứ hạng, thể loại, điểm dự đoán và khối giải "
     "thích (Explainable AI) trích đúng con số mô hình đã dùng."),
]


def buoc1b_chen_anh(doc: Document) -> str:
    fig_dir = DOCS / "figures"
    inserted, missing = 0, []

    for marker, filename, caption in SCREENSHOTS:
        target = None
        for tbl in doc.tables:
            text = " ".join(c.text for r in tbl.rows for c in r.cells)
            if marker in text:
                target = tbl
                break
        if target is None:
            continue  # đã chèn ở lần chạy trước

        path = fig_dir / filename
        if not path.exists():
            missing.append(filename)
            continue

        # Tạo ở cuối tài liệu rồi dời lên — python-docx chỉ biết thêm vào
        # cuối, nhưng add_picture lo đúng phần ảnh và quan hệ cho mình.
        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.paragraph_format.first_line_indent = Cm(0)
        p_img.paragraph_format.space_after = Pt(3)
        p_img.add_run().add_picture(str(path), width=Cm(15.0))

        p_cap = doc.add_paragraph()
        p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_cap.paragraph_format.first_line_indent = Cm(0)
        p_cap.paragraph_format.space_after = Pt(10)
        _set_font(p_cap.add_run(f"Hình 2.0. {caption}"), size=Pt(12), italic=True)

        target._tbl.addnext(p_cap._p)
        target._tbl.addnext(p_img._p)
        target._tbl.getparent().remove(target._tbl)
        inserted += 1

    if missing:
        return f"chen {inserted} anh; THIEU file: {', '.join(missing)}"
    if inserted == 0:
        return "khong con o trong nao (da chen truoc do)"
    return f"da thay {inserted} o trong bang anh chup that"


# ==========================================================================
# BƯỚC 1c — thay sơ đồ vẽ bằng ký tự thành ảnh
# ==========================================================================
# Ký tự khung (box-drawing, U+2500–U+257F). Đoạn nào chứa nhiều ký tự loại
# này là một dòng của sơ đồ ASCII, không phải mã nguồn.
_BOX_CHARS = re.compile(r"[─-╿]")


def _la_dong_so_do(text: str) -> bool:
    return len(_BOX_CHARS.findall(text)) >= 3


def _chen_anh_sau(doc: Document, anchor_el, path: Path, caption: str,
                  width_cm: float = 15.5):
    """Chèn ảnh + caption ngay sau một phần tử, trả về phần tử caption."""
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.first_line_indent = Cm(0)
    p_img.paragraph_format.space_before = Pt(6)
    p_img.paragraph_format.space_after = Pt(3)
    p_img.add_run().add_picture(str(path), width=Cm(width_cm))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.first_line_indent = Cm(0)
    p_cap.paragraph_format.space_after = Pt(10)
    _set_font(p_cap.add_run(caption), size=Pt(12), italic=True)

    anchor_el.addnext(p_cap._p)
    anchor_el.addnext(p_img._p)
    return p_cap._p


def buoc1c_thay_so_do(doc: Document) -> str:
    """
    Thay sơ đồ ASCII bằng ảnh vẽ, và bổ sung sơ đồ ERD cho mục 2.1.3.

    Sơ đồ vẽ bằng ký tự buộc phải dùng font Consolas (mọi ký tự rộng bằng
    nhau) nên vi phạm quy định "font Times New Roman" của giảng viên. Đổi
    sang ảnh là cách duy nhất vừa giữ được hình vẽ vừa đúng quy định.
    """
    fig_dir = DOCS / "figures"
    done = []

    # --- a) sơ đồ kiến trúc: gộp các dòng ASCII liền nhau rồi thay 1 ảnh ---
    img = fig_dir / "fig_kientruc_client_server.png"
    if img.exists():
        block: list = []
        for p in doc.paragraphs:
            if _la_dong_so_do(p.text):
                block.append(p)
            elif block:
                break  # chỉ xử lý sơ đồ đầu tiên gặp được
        if block:
            _chen_anh_sau(
                doc, block[-1]._p, img,
                "Hình 2.0. Kiến trúc ba lớp client – server của hệ thống gợi ý.",
            )
            for p in block:
                p._p.getparent().remove(p._p)
            done.append(f"kien truc ({len(block)} dong ASCII -> 1 anh)")

    # --- b) sơ đồ ERD: mục 2.1.3 có tiêu đề "(ERD)" mà chưa có sơ đồ nào ---
    erd = fig_dir / "fig_erd_csdl.png"
    if erd.exists():
        already = any("Sơ đồ quan hệ thực thể" in p.text for p in doc.paragraphs)
        if not already:
            anchor = None
            for p in doc.paragraphs:
                if "docs/schema.sql" in p.text and "8 bảng" in p.text:
                    anchor = p
                    break
            if anchor is not None:
                _chen_anh_sau(
                    doc, anchor._p, erd,
                    "Hình 2.0. Sơ đồ quan hệ thực thể (ERD) của lược đồ "
                    "cơ sở dữ liệu SQLite.",
                )
                done.append("ERD (bo sung cho muc 2.1.3)")

    return "; ".join(done) if done else "khong co gi de thay"


# ==========================================================================
# BƯỚC 1c2 — nạp lại ảnh sơ đồ từ docs/figures vào quyển
# ==========================================================================
# Bước 1c chỉ chèn ảnh LẦN ĐẦU: lần chạy sau nó thấy sơ đồ ASCII không còn
# nên bỏ qua. Vậy nên sửa ``scripts/ve_so_do.py`` rồi chạy lại cả hai script
# vẫn ra quyển mang ảnh cũ. Bước này ghi đè thẳng phần ảnh (image part) mà
# đoạn ảnh đang trỏ tới, nên quyển luôn mang đúng bản vẽ mới nhất.
#
# Nhận dạng ảnh qua CHÚ THÍCH ngay dưới nó chứ không qua số hiệu hình: số
# hiệu bị bước 2 đánh lại nên không ổn định, còn phần chữ của chú thích thì
# giữ nguyên.
#
# Phần tử thứ ba là chú thích MỚI (không kèm số hiệu) khi ảnh đổi nội dung
# nên chú thích cũ không còn mô tả đúng ảnh nữa; để None thì giữ nguyên chú
# thích. Phải sửa ở đây chứ không sửa bằng danh sách thay chuỗi, vì chuỗi
# chú thích còn xuất hiện ở DANH MỤC HÌNH ẢNH và sẽ bị thay nhầm chỗ đó.
_ANH_SO_DO: list[tuple[str, str, Optional[str]]] = [
    ("Kiến trúc ba lớp client", "fig_kientruc_client_server.png", None),
    ("Sơ đồ quan hệ thực thể", "fig_erd_csdl.png", None),
    ("Giao diện tab Gợi ý hàng mới", "fig_ui_03_tab_hangmoi.png",
     "Giao diện tab Gợi ý hàng mới ở chế độ Content-based KNN thuần: hai mặt "
     "hàng chưa có lịch sử mua (thẻ #3 và #6) vẫn được xếp hạng nhờ vector "
     "đặc trưng nội dung, điểm dự đoán phân hóa theo độ tương đồng."),
]

# Số hiệu đứng đầu chú thích ("Hình 2.7. ") — giữ lại khi thay phần chữ, vì
# bước 2 mới là nơi đánh số.
_SO_HIEU_HINH = re.compile(r"^(Hình\s+[\d.]+\.\s*)")


def _phan_anh_cua_doan(doc: Document, p_el):
    """Trả về image part mà đoạn ``p_el`` đang nhúng, hoặc None."""
    blips = p_el.findall(".//" + qn("a:blip"))
    if not blips:
        return None
    rid = blips[0].get(qn("r:embed"))
    if not rid:
        return None
    return doc.part.related_parts.get(rid)


def buoc1c2_nap_lai_anh(doc: Document) -> str:
    """Ghi đè ảnh sơ đồ trong quyển bằng tệp PNG mới nhất ở docs/figures."""
    fig_dir = DOCS / "figures"
    ds = []
    for khoa, ten_tep, chu_thich_moi in _ANH_SO_DO:
        tep = fig_dir / ten_tep
        if not tep.exists():
            continue
        # Chuỗi chú thích còn xuất hiện một lần nữa ở DANH MỤC HÌNH ẢNH đầu
        # quyển, và dòng danh mục đó không có ảnh nào đứng trước. Nên phải
        # duyệt mọi đoạn khớp và lấy đoạn đầu tiên THẬT SỰ có ảnh ngay trên.
        part, p_caption = None, None
        for p in doc.paragraphs:
            if khoa not in p.text:
                continue
            truoc, buoc = p._p.getprevious(), 0
            while truoc is not None and buoc < 3:
                part = _phan_anh_cua_doan(doc, truoc)
                if part is not None:
                    break
                truoc, buoc = truoc.getprevious(), buoc + 1
            if part is not None:
                p_caption = p
                break
        if part is None:
            continue

        if chu_thich_moi:
            cu = p_caption.text.strip()
            khop = _SO_HIEU_HINH.match(cu)
            moi_day_du = (khop.group(1) if khop else "") + chu_thich_moi
            if cu != moi_day_du:
                _thay_trong_doan(p_caption, p_caption.text, moi_day_du)
                ds.append(f"{ten_tep} (doi chu thich)")

        moi = tep.read_bytes()
        if part.blob == moi:
            ds.append(f"{ten_tep} (anh da moi)")
            continue
        part._blob = moi
        ds.append(f"{ten_tep} ({len(moi):,} bytes)")
    return "; ".join(ds) if ds else "khong co anh nao de nap lai"


# ==========================================================================
# BƯỚC 1d — chép mục 2.3 đầy đủ từ bản của Hùng
# ==========================================================================
# Quyển đang mang một bản mục 2.3 cũ chỉ gồm 4 đoạn, không một tiểu mục nào,
# trong khi 2.3 là một trong ba bài toán trọng tâm của đề tài (mục 2.2 có 6
# tiểu mục). Bản ĐẦY ĐỦ nằm trong docs/BaoCao_Hung_HoanChinh.docx với 5 tiểu
# mục 2.3.1–2.3.5 kèm 3 công thức OMML, chỉ là chưa được ghép sang. Bản cũ
# còn dẫn số liệu lệch với mục 2.6 (30 sản phẩm / 459 tương tác, trong khi
# thực nghiệm hiện tại là 39 sản phẩm / 711 tương tác), nên thay hẳn chứ
# không vá.

# Ba công thức trong mục 2.3 của bản Hùng đánh số (2.1)–(2.3), nhưng trong
# quyển ghép thì (2.1) đã thuộc mục 2.2.3. Dịch cả ba lên một bậc. Thay theo
# thứ tự GIẢM DẦN để hai lần thay không đụng nhau: nếu thay (2.1)→(2.2)
# trước thì bước sau lại biến chính nó thành (2.3).
_SO_CONG_THUC_23 = [("(2.3)", "(2.4)"), ("(2.2)", "(2.3)"), ("(2.1)", "(2.2)")]


def _doi_so_cong_thuc(el) -> int:
    """Dịch số hiệu công thức trong một phần tử XML đã nhân bản."""
    n = 0
    for node in el.iter(qn("w:t")):
        if not node.text:
            continue
        moi = node.text
        for cu, thay in _SO_CONG_THUC_23:
            moi = moi.replace(cu, thay)
        if moi != node.text:
            node.text = moi
            n += 1
    return n


def buoc1d_chep_muc_23(doc: Document) -> str:
    kids = list(doc.element.body.iterchildren())

    # Đã chép rồi thì bỏ qua — nhận biết bằng tiểu mục 2.3.1 của bản đầy đủ.
    for ch in kids:
        if ch.tag == qn("w:p") and _para_text(ch).strip().startswith("2.3.1."):
            return "muc 2.3 da day du (da chep truoc do)"

    head = ke_tiep = None
    for i, ch in enumerate(kids):
        if ch.tag != qn("w:p"):
            continue
        t = _para_text(ch).strip()
        if head is None and t.startswith("2.3. Module gợi ý hàng mới"):
            head = i
        elif head is not None and t.startswith("2.4."):
            ke_tiep = i
            break
    if head is None or ke_tiep is None:
        return "KHONG THAY muc 2.3 trong quyen — bo qua"

    src = Document(str(HUNG))
    src_kids = list(src.element.body.iterchildren())
    s = e = None
    for i, ch in enumerate(src_kids):
        if ch.tag != qn("w:p"):
            continue
        t = _para_text(ch).strip()
        if s is None and t.startswith("2.3.1."):
            s = i
        elif s is not None and t.startswith("2.6."):
            e = i
            break
    if s is None or e is None:
        raise RuntimeError("Khong tim thay khoang muc 2.3 trong ban cua Hung")

    # bỏ thân mục 2.3 cũ (giữ nguyên dòng tiêu đề 2.3 của quyển)
    bo = 0
    for ch in kids[head + 1:ke_tiep]:
        ch.getparent().remove(ch)
        bo += 1

    block = src_kids[s:e]
    counter = [0]
    cursor = kids[head]
    n_ct = 0
    for el in block:
        clone = _clone_element(el, src.part, doc.part, counter)
        n_ct += _doi_so_cong_thuc(clone)
        cursor.addnext(clone)
        cursor = clone

    n_p = sum(1 for el in block if el.tag == qn("w:p"))
    n_t = sum(1 for el in block if el.tag == qn("w:tbl"))
    return (f"bo {bo} phan tu cua ban cu, chep {len(block)} phan tu "
            f"({n_p} doan, {n_t} bang/cong thuc), doi so {n_ct} cong thuc")


# ==========================================================================
# BƯỚC 1e — chèn các tiểu mục nội dung viết thêm
# ==========================================================================
def _chen_doan(after_el, kind: str, text: str):
    """Chèn một đoạn ngay sau ``after_el``. Trả về phần tử vừa chèn."""
    p = _new_para(after_el, WD_ALIGN_PARAGRAPH.LEFT)
    if kind == "h3":
        _add_text(p, text, size=Pt(13), bold=True)
    else:
        _add_text(p, text, size=Pt(13))
    return p


def _chen_khoi(doc: Document, after_el, khoi, bang=None):
    """
    Chèn một khối ``[(kind, text), ...]`` ngay sau ``after_el``.

    Phần tử ("TABLE", "") trong khối là chỗ đặt bảng: ``bang`` khi đó là
    ``(caption, headers, rows, widths)``. Bảng được dựng ở CUỐI tài liệu
    bằng ``add_table`` dùng chung của nhóm — để viền, nền và cỡ chữ giống
    mọi bảng khác — rồi mới dời cả caption, bảng và dòng đệm lên đúng chỗ.
    """
    cursor = after_el
    for kind, text in khoi:
        if kind != "TABLE":
            cursor = _chen_doan(cursor, kind, text)
            continue
        if bang is None:
            continue
        truoc = list(doc.element.body.iterchildren())
        add_table(doc, bang[0], bang[1], bang[2], bang[3])
        moi = [el for el in doc.element.body.iterchildren() if el not in truoc]
        for el in moi:                       # caption · bảng · dòng đệm
            el.getparent().remove(el)
            cursor.addnext(el)
            cursor = el
    return cursor


def buoc1e_tieu_muc_ranh_gioi(doc: Document) -> str:
    """
    Chèn tiểu mục 2.1.5 giải trình ranh giới tự cài đặt / dùng thư viện.

    Giảng viên yêu cầu "không sử dụng hàm có sẵn cho cả thuật toán của
    mình". Nhân KNN của đồ án đúng yêu cầu đó, nhưng src/rec_document.py có
    dùng TfidfVectorizer và TruncatedSVD của scikit-learn, mà mục 2.4 lại
    trình bày hai thứ này như các bước phương pháp không kèm một câu giải
    trình nào. Thiếu mục này thì người đọc phải tự suy ra ranh giới — chỗ dễ
    mất điểm nhất của cả quyển.
    """
    moc = "2.1.5. Ranh giới"
    anchor = None
    for p in doc.paragraphs:
        if p.text.strip().startswith(moc):
            return "da co tieu muc 2.1.5 (chen truoc do)"
    for p in doc.paragraphs:
        if p.text.strip().startswith("2.2. Module gợi ý xem phim"):
            anchor = p
            break
    if anchor is None:
        return "KHONG THAY moc 2.2 de chen truoc — bo qua"

    # chèn vào TRƯỚC tiêu đề 2.2, tức cuối mục 2.1
    cho = anchor._p.getprevious()
    if cho is None:
        return "KHONG THAY cho chen truoc moc 2.2 — bo qua"
    _chen_khoi(doc, cho, TIEU_MUC_RANH_GIOI)
    n = len(TIEU_MUC_RANH_GIOI)
    return f"da chen tieu muc 2.1.5 ({n} doan, cuoi muc 2.1)"


def buoc1f_ket_qua_23(doc: Document) -> str:
    """
    Chèn tiểu mục 2.3.6 — kết quả thực nghiệm của module gợi ý hàng mới.

    Bản mục 2.3 của Hùng dừng ở kết quả chạy CLI, chưa có số đo nào đối
    chiếu với mốc tham chiếu. Số liệu lấy từ
    experiments/results/experiment_results.json (nhánh newitem_and_docs) —
    cùng nguồn với mục 2.6 nên hai mục khớp nhau.
    """
    for p in doc.paragraphs:
        if p.text.strip().startswith("2.3.6."):
            return "da co tieu muc 2.3.6 (chen truoc do)"

    anchor = None
    for p in doc.paragraphs:
        if p.text.strip().startswith("2.4."):
            anchor = p
            break
    if anchor is None:
        return "KHONG THAY moc 2.4 de chen truoc — bo qua"

    cho = anchor._p.getprevious()
    if cho is None:
        return "KHONG THAY cho chen truoc moc 2.4 — bo qua"
    _chen_khoi(
        doc, cho, KET_QUA_23,
        bang=(BANG_KET_QUA_23_CAPTION, BANG_KET_QUA_23_HEADER,
              BANG_KET_QUA_23_ROWS, BANG_KET_QUA_23_WIDTHS),
    )
    return f"da chen tieu muc 2.3.6 ({len(KET_QUA_23) - 1} doan + 1 bang)"


def buoc1f2_muc_244(doc: Document) -> str:
    """
    Chèn tiểu mục 2.4.4 (phản hồi tiềm ẩn + lớp DocumentRecommender).

    Tiểu mục này đã có trong ``docs/BaoCao_Phan_Linh.docx`` mà chưa được
    ghép sang quyển, nên mục 2.4 đang dừng ở 2.4.3 và không nói gì về cách
    quy đổi hành vi thành trọng số — tức thiếu hẳn phần "cài đặt" của một
    trong ba bài toán trọng tâm. Xem ghi chú ở ``noi_dung_bo_sung.py`` về
    chỗ công thức của bản gốc lệch so với mã nguồn.
    """
    anchor = None
    for p in doc.paragraphs:
        if p.text.strip().startswith("2.5. Giao diện demo"):
            anchor = p
            break
    if anchor is None:
        return "KHONG THAY moc 2.5 de chen truoc — bo qua"

    # Đã có 2.4.4 rồi thì còn phải xem là bản MỚI hay bản cũ. Chỉ kiểm tra
    # "đã có 2.4.4" là không đủ: sửa văn bản trong noi_dung_bo_sung.py xong
    # chạy lại script sẽ không có tác dụng gì, bản cũ nằm trong .docx ở lại
    # mãi. Bản cũ thì xoá cả khoảng 2.4.4 rồi dựng lại.
    bo = 0
    cu = next((p for p in doc.paragraphs
               if p.text.strip().startswith("2.4.4.")), None)
    if cu is not None:
        moi_nhat = any(MUC_244_DAU_NHAN in p.text for p in doc.paragraphs)
        if moi_nhat:
            return "da co tieu muc 2.4.4 ban moi nhat (chen truoc do)"
        el = cu._p
        while el is not None and el is not anchor._p:
            ke = el.getnext()
            el.getparent().remove(el)
            bo += 1
            el = ke

    tmp = configure_document()
    dung_muc_244(tmp)
    block = [
        copy.deepcopy(el) for el in tmp.element.body.iterchildren()
        if not el.tag.endswith("}sectPr")
    ]

    cursor = anchor._p.getprevious()
    if cursor is None:
        return "KHONG THAY cho chen truoc moc 2.5 — bo qua"
    for el in block:
        cursor.addnext(el)
        cursor = el

    n_p = sum(1 for el in block if el.tag == qn("w:p"))
    msg = f"da chen tieu muc 2.4.4 ({n_p} doan + cong thuc {MUC_244_SO_CONG_THUC})"
    if bo:
        msg = f"thay ban cu ({bo} phan tu) · " + msg
    return msg


# ==========================================================================
# BƯỚC 1g2 — bỏ dấu hai chấm cuối tiêu đề
# ==========================================================================
def buoc1g2_bo_dau_hai_cham(doc: Document) -> str:
    """
    Bỏ dấu hai chấm ở cuối các tiêu đề mục 2.4 và 2.5.

    Sáu tiêu đề của hai mục này kết thúc bằng ":" ("2.4.1. Đặc tả bài toán
    và nguồn dữ liệu tài liệu số:") trong khi 50 tiêu đề còn lại của quyển
    thì không — lệch với yêu cầu "các tiêu đề cùng cấp dùng cùng một định
    dạng", và dấu hai chấm còn bị Word lôi nguyên vào Mục lục. Việc này
    thành ra bắt buộc từ lúc chèn 2.4.4: tiểu mục mới không có dấu hai chấm
    nên nếu để nguyên thì ngay trong một mục có hai kiểu tiêu đề.

    Chỉ đụng tới đoạn ĐÃ được nhận là tiêu đề ở bước 3 của lần chạy trước,
    hoặc khớp mẫu x.y.z — không đụng vào đoạn văn thường kết thúc bằng ":".
    """
    mau = re.compile(r"^\d+\.\d+(\.\d+)?\.\s+\S")
    sua = []
    for p in doc.paragraphs:
        text = p.text.strip()
        if not text.endswith(":") or not mau.match(text):
            continue
        runs = [r for r in p.runs if r.text.rstrip()]
        if not runs:
            continue
        cuoi = runs[-1]
        cuoi.text = cuoi.text.rstrip().rstrip(":")
        sua.append(text[:40])
    if not sua:
        return "khong con tieu de nao co dau hai cham"
    return f"da bo dau hai cham o {len(sua)} tieu de"


# ==========================================================================
# BƯỚC 1g — caption cho hai bảng còn thiếu
# ==========================================================================
def buoc1g_caption_bang(doc: Document) -> str:
    """
    Thêm caption cho bảng Use-case và bảng Endpoint ở mục 2.1.

    Hai bảng này không có caption nên không vào được DANH MỤC BẢNG BIỂU, mà
    danh mục thiếu bảng là lỗi hình thức. Số hiệu để tạm "2.0" — bước 2 đánh
    số lại toàn bộ caption theo thứ tự xuất hiện.
    """
    them = []
    for o_dau, caption in CAPTION_BANG:
        target = None
        for tbl in doc.tables:
            if tbl.rows and tbl.rows[0].cells[0].text.strip() == o_dau:
                target = tbl
                break
        if target is None:
            continue

        truoc = target._tbl.getprevious()
        if (truoc is not None and truoc.tag == qn("w:p")
                and CAPTION_RE.match(_para_text(truoc).strip())):
            continue  # đã có caption ngay trên bảng

        p_cap = doc.add_paragraph()
        p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_cap.paragraph_format.first_line_indent = Cm(0)
        p_cap.paragraph_format.space_before = Pt(6)
        p_cap.paragraph_format.space_after = Pt(4)
        p_cap.paragraph_format.keep_with_next = True
        _set_font(p_cap.add_run(caption), size=Pt(12), italic=True)

        target._tbl.addprevious(p_cap._p)
        them.append(o_dau)

    if not them:
        return "hai bang da co caption (them truoc do)"
    return f"da them caption cho {len(them)} bang: {', '.join(them)}"


# ==========================================================================
# BƯỚC 1h — bỏ văn phong báo cáo tiến độ
# ==========================================================================
def _thay_trong_doan(p, cu: str, moi: str) -> bool:
    """
    Thay một cụm chữ trong đoạn, cố giữ nguyên định dạng từng run.

    Ưu tiên thay ở mức run (không mất run in đậm/in nghiêng nào). Chỉ khi
    cụm chữ nằm vắt qua nhiều run mới phải gộp cả đoạn về một run — lúc đó
    giữ định dạng của run đầu.
    """
    for r in p.runs:
        if cu in r.text:
            r.text = r.text.replace(cu, moi)
            return True
    if cu not in p.text:
        return False

    runs = list(p.runs)
    if not runs:
        return False
    keep = runs[0]
    bold, italic = bool(keep.bold), bool(keep.italic)
    size = keep.font.size or Pt(13)
    text = p.text.replace(cu, moi)
    for r in runs:
        r._r.getparent().remove(r._r)
    _set_font(p.add_run(text), size=size, bold=bold, italic=italic)
    return True


def buoc1h_bo_giong_tien_do(doc: Document) -> str:
    """
    Viết lại các đoạn còn giọng báo cáo tiến độ nhóm.

    Quyển nộp cho giảng viên phải mô tả HỆ THỐNG làm gì, không phải ai làm
    gì vào tuần nào ("Theo phân công Tuần 1–2, Hùng đã hoàn thành...", "đã
    hoàn thiện yêu cầu của Mốc M3"). Phần phân công vẫn giữ nguyên ở trang
    bìa và ở README nên không mất thông tin.

    Chạy lại được nhiều lần: thay xong thì cụm chữ cũ không còn khớp nữa.
    Lần chạy sau, mỗi cụm được phân biệt làm hai loại — "đã sửa trước đó"
    (tìm thấy cụm chữ MỚI trong quyển) và "không khớp" (không thấy cả cụ cũ
    lẫn cụm mới, tức văn bản nguồn đã đổi và cần soát lại bằng tay). Không
    phân biệt thì mọi lần chạy lại đều in ra một danh sách dài trông như lỗi.
    """
    return _ap_dung_thay_the(doc, SUA_GIONG_TIEN_DO)


def buoc1h2_sua_so_lieu_sai(doc: Document) -> str:
    """
    Sửa các câu nói SAI SỰ THẬT về hệ thống, phát hiện khi đối chiếu mã nguồn.

    Hiện có một chỗ: mục 2.4.1 mô tả thang trọng số phản hồi ngầm theo hằng
    IMPLICIT_WEIGHTS của src/rec_document.py, nhưng hằng đó chỉ là thang mặc
    định dự phòng mà đường chạy thật không bao giờ tới. Thang thật nằm ở cột
    weight của dữ liệu (view 1 · bookmark 2 · download 3) và đó cũng là thang
    mục 2.6.1 nói tới. Chi tiết trong ghi chú ở noi_dung_bo_sung.py.
    """
    return _ap_dung_thay_the(doc, SUA_SO_LIEU_SAI)


def buoc1h3_sua_mau_thuan(doc: Document) -> str:
    """
    Sửa các chỗ HAI MỤC của quyển nói ngược nhau.

    Khác bước 1h2 (một câu sai so với mã nguồn): ở đây cả hai câu đều đọc
    xuôi khi đứng riêng, chỉ lộ ra khi đặt cạnh nhau — số chiều TruncatedSVD
    (1.3.5c và 2.6.6 nói 100, còn 2.4.3 và mã nguồn nói 50), thang trọng số
    phản hồi ngầm, và trích dẫn [10] gán cho HNSW/FAISS/LSH trong khi [10]
    là bài báo Cover & Hart 1967. Căn cứ từng cặp ghi ở noi_dung_bo_sung.py.
    """
    return _ap_dung_thay_the(doc, SUA_MAU_THUAN)


# ==========================================================================
# BƯỚC 1h4 — viết lại bảng endpoint ở mục 2.1.2 cho khớp api/main.py
# ==========================================================================
def _dat_chu_o(cell, text: str) -> None:
    """
    Ghi lại nội dung một ô bảng, giữ nguyên định dạng sẵn có của ô.

    Ghi đè text của run đầu rồi xóa các run còn lại: cách này giữ được font,
    cỡ chữ và căn lề mà bảng gốc đang dùng, nên ô sửa không lệch so với các
    ô khác trong cùng bảng.
    """
    ps = cell.paragraphs
    for thua in ps[1:]:
        thua._p.getparent().remove(thua._p)
    p = ps[0]
    runs = list(p.runs)
    if runs:
        runs[0].text = text
        for r in runs[1:]:
            r._r.getparent().remove(r._r)
    else:
        _set_font(p.add_run(text), size=Pt(12))


def buoc1h4_bang_endpoint(doc: Document) -> str:
    """
    Viết lại bảng đặc tả endpoint ở mục 2.1.2 cho khớp ``api/main.py``.

    Bảng cũ liệt kê 5 endpoint và đều ghi kèm tiền tố ``/api``, trong khi
    phần diễn giải ở mục 2.2.6 và 2.3.6 gọi tên ở dạng không tiền tố và còn
    nhắc tới những endpoint không có trong bảng. Bảng mới lấy dạng không
    tiền tố làm dạng chính (đúng dạng client gọi thật) và liệt kê đủ cả
    endpoint hàng mới, ba endpoint theo tab lẫn nhóm endpoint trạng thái.

    Chạy lại được nhiều lần: nếu bảng đã đúng thì bỏ qua.
    """
    bang = None
    for t in doc.tables:
        if t.rows and t.rows[0].cells[0].text.strip() == BANG_ENDPOINT_HEADER[0]:
            bang = t
            break
    if bang is None:
        return "khong tim thay bang endpoint — CAN SOAT TAY"

    hien_co = [[c.text.strip() for c in r.cells] for r in bang.rows[1:]]
    if hien_co == BANG_ENDPOINT_ROWS:
        return "bang endpoint da dung tu truoc"

    # Thêm / bớt dòng bằng cách nhân bản dòng cuối: dòng nhân bản mang theo
    # nguyên định dạng (đường viền, nền, chiều rộng cột) của bảng gốc.
    while len(bang.rows) - 1 < len(BANG_ENDPOINT_ROWS):
        bang._tbl.append(copy.deepcopy(bang.rows[-1]._tr))
    while len(bang.rows) - 1 > len(BANG_ENDPOINT_ROWS):
        tr = bang.rows[-1]._tr
        tr.getparent().remove(tr)

    for row, gia_tri in zip(bang.rows[1:], BANG_ENDPOINT_ROWS):
        for cell, text in zip(row.cells, gia_tri):
            _dat_chu_o(cell, text)

    return f"viet lai bang endpoint: {len(hien_co)} dong -> {len(BANG_ENDPOINT_ROWS)} dong"


# ==========================================================================
# BƯỚC 1h5 — bổ sung tài liệu tham khảo cho phần ANN
# ==========================================================================
def buoc1h5_tai_lieu_bo_sung(doc: Document) -> str:
    """
    Thêm hai nguồn ANN thật vào danh mục tài liệu tham khảo.

    Mục 1.3.5c trước đây trích [10] (Cover & Hart, 1967) cho HNSW, FAISS và
    LSH — ba kỹ thuật ra đời sau đó hơn bốn mươi năm. Bước 1h3 đã đổi trích
    dẫn sang [15] và [16]; bước này thêm đúng hai mục đó vào cuối danh mục.

    Chạy lại được nhiều lần: thấy [15] rồi thì bỏ qua.
    """
    moc = None
    for p in doc.paragraphs:
        text = p.text.strip()
        if text.startswith("[15]"):
            return "da co tu truoc"
        if text.startswith("[14]"):
            moc = p
    if moc is None:
        return "khong tim thay muc [14] — CAN SOAT TAY"

    sau = moc._p
    for dong in TAI_LIEU_BO_SUNG:
        el = copy.deepcopy(moc._p)
        p_moi = Paragraph(el, moc._parent)
        runs = list(p_moi.runs)
        if runs:
            runs[0].text = dong
            for r in runs[1:]:
                r._r.getparent().remove(r._r)
        else:
            _set_font(p_moi.add_run(dong), size=Pt(13))
        sau.addnext(el)
        sau = el

    return f"them {len(TAI_LIEU_BO_SUNG)} tai lieu tham khao"


# ==========================================================================
# BƯỚC 1h6 — bỏ ví dụ trùng lặp ở mục 1.2.6
# ==========================================================================
def buoc1h6_vi_du_126(doc: Document) -> str:
    """
    Thay ví dụ ở mục 1.2.6 bằng ví dụ phân lớp dùng khoảng cách Euclidean.

    Mục 1.2.6 và mục 1.3.3c đang kể cùng một ví dụ hai lần: cùng ma trận
    5 × 5, cùng User-based KNN, cùng Pearson khử trung bình, cùng k = 2.
    Giữ bản ở 1.3.3c (đúng chỗ của nó, trong mục lọc cộng tác) và viết lại
    1.2.6 thành ví dụ phân lớp — dạng nguyên bản của KNN, hợp với mục 1.2,
    và minh họa thêm được KNN có trọng số lẫn ảnh hưởng của tham số k.

    Chạy lại được nhiều lần: tiêu đề mới là dấu nhận biết đã sửa.
    """
    h126 = None
    for p in doc.paragraphs:
        text = p.text.strip()
        if text.startswith("1.2.6."):
            if text == VI_DU_126_TIEU_DE:
                return "muc 1.2.6 da la vi du Euclidean (sua truoc do)"
            h126 = p
            break
    if h126 is None:
        return "khong tim thay muc 1.2.6 — CAN SOAT TAY"

    ket = None
    for p in doc.paragraphs:
        if p.text.strip().startswith("1.3. "):
            ket = p._p
            break
    if ket is None:
        return "khong tim thay moc 1.3 de chan — bo qua"

    bo, el = 0, h126._p.getnext()
    while el is not None and el is not ket:
        sau = el.getnext()
        el.getparent().remove(el)
        bo += 1
        el = sau

    _thay_trong_doan(h126, h126.text, VI_DU_126_TIEU_DE)
    _chen_khoi(doc, h126._p, VI_DU_126,
               (BANG_VI_DU_126_CAPTION, BANG_VI_DU_126_HEADER,
                BANG_VI_DU_126_ROWS, BANG_VI_DU_126_WIDTHS))
    return (f"bo {bo} phan tu cua vi du Pearson trung lap, "
            f"chen vi du Euclidean ({len(VI_DU_126)} khoi)")


# ==========================================================================
# BƯỚC 1h7 — biên tập lại văn phong mục 1.1 – 1.2.5
# ==========================================================================
def _nhan_ban_doan(mau_el, text: str, sau_el):
    """
    Chèn một đoạn mới ngay sau ``sau_el``, lấy định dạng đoạn của ``mau_el``.

    Nhân bản cả phần tử rồi xóa sạch run bên trong: cách này giữ nguyên
    thuộc tính đoạn (căn lề, thụt dòng, giãn dòng) mà không mang theo chữ cũ
    — nhân bản xong chỉ sửa run đầu thì những run còn lại sẽ sót lại.
    """
    el = copy.deepcopy(mau_el)
    for r in el.findall(qn("w:r")):
        el.remove(r)
    _add_text(el, text)
    sau_el.addnext(el)
    return el


def buoc1h7_van_phong_c1(doc: Document) -> str:
    """
    Tách đoạn và viết lại mục 1.1 – 1.2.5 cho đồng giọng với Chương 2.

    Phần đầu Chương 1 mỗi tiểu mục gần như chỉ có một đoạn dài, bên trong là
    danh sách khái niệm "(1)... (2)... (3)..." không nói vì sao; từ mục 1.3
    trở đi thì câu ngắn, có số liệu thật và có dẫn về mã nguồn. Bước này
    tách các đoạn dài đó ra và viết lại theo giọng của Chương 2, không thêm
    ý nào không kiểm chứng được (căn cứ ghi ở noi_dung_bo_sung.py).

    Chạy lại được nhiều lần: đoạn cũ thay xong thì không còn khớp nữa.
    """
    toan_van = "\n".join(p.text for p in doc.paragraphs)
    doi, da_sua, con_sot = 0, 0, []

    for cu, cac_doan in VAN_PHONG_C1:
        dich = None
        for p in doc.paragraphs:
            if p.text.strip() == cu:
                dich = p
                break
        if dich is None:
            if cac_doan[0][:60] in toan_van:
                da_sua += 1
            else:
                con_sot.append(cu[:34])
            continue

        _thay_trong_doan(dich, dich.text, cac_doan[0])
        cursor = dich._p
        for them in cac_doan[1:]:
            cursor = _nhan_ban_doan(dich._p, them, cursor)
        doi += 1

    tong = len(VAN_PHONG_C1)
    msg = f"viet lai {doi} doan, {da_sua} doan da sua truoc do (tong {tong})"
    if con_sot:
        msg += f" · CAN SOAT TAY {len(con_sot)} doan: {'; '.join(con_sot)}"
    return msg


def _ap_dung_thay_the(doc: Document, danh_sach: list) -> str:
    """Áp dụng một danh sách (cụm cũ, cụm mới) lên cả đoạn văn và ô bảng."""
    toan_van = "\n".join(
        [p.text for p in doc.paragraphs]
        + [c.text for t in doc.tables for row in t.rows for c in row.cells]
    )
    doi, da_sua, con_sot, lap = 0, 0, [], []
    for cu, moi in danh_sach:
        # Cụm cũ nằm trong cụm mới thì mỗi lần chạy lại sẽ thay thêm một
        # lần nữa — lỗi chỉ lộ ra sau vài lần chạy, nên chặn ngay ở đây.
        if cu in moi:
            lap.append(cu[:34])
            continue
        xong = False
        for p in doc.paragraphs:
            if cu in p.text and _thay_trong_doan(p, cu, moi):
                doi += 1
                xong = True
                break
        if xong:
            continue
        for t in doc.tables:
            for row in t.rows:
                for c in row.cells:
                    for p in c.paragraphs:
                        if cu in p.text and _thay_trong_doan(p, cu, moi):
                            doi += 1
                            xong = True
                            break
                    if xong:
                        break
                if xong:
                    break
            if xong:
                break
        if xong:
            continue
        # So bằng ĐOẠN ĐẦU của cụm mới chứ không bằng cả cụm: có những cụm
        # được một danh sách sau đó sửa tiếp (bước 1h3 viết lại một câu mà
        # bước 1h2 vừa tạo ra), nên so cả cụm sẽ báo nhầm "cần soát tay".
        if moi[:60] in toan_van:
            da_sua += 1          # lần chạy trước đã thay rồi
        else:
            con_sot.append(cu[:34])

    tong = len(danh_sach)
    msg = f"viet lai {doi} cum, {da_sua} cum da sua truoc do (tong {tong})"
    if con_sot:
        msg += f" · CAN SOAT TAY {len(con_sot)} cum: {'; '.join(con_sot)}"
    if lap:
        msg += (f" · BO QUA {len(lap)} cum tu lap (cum cu nam trong cum moi): "
                f"{'; '.join(lap)}")
    return msg


# ==========================================================================
# BƯỚC 2 — đánh số lại hình và bảng
# ==========================================================================
def _tinh_so_moi(doc: Document) -> list[tuple[int, str, str, str]]:
    """
    Tính trước số mới cho từng caption mà CHƯA sửa gì.

    Trả về [(vi_tri_doan, "Hình"/"Bảng", so_cu, so_moi), ...]. Cần biết
    trước bản đồ số cũ → số mới thì mới sửa được các câu dẫn trong bài
    ("xem Hình 2.5") cho khớp.
    """
    chapter = 0
    counters = {"Hình": 0, "Bảng": 0}
    out: list[tuple[int, str, str, str]] = []
    start = _dau_than_bai(doc)
    for i, p in enumerate(doc.paragraphs):
        if i < start:
            continue  # front matter: danh mục, không phải caption thật
        text = p.text.strip()
        if not text:
            continue
        m_chap = re.match(r"^CHƯƠNG\s+(\d+)", text)
        if m_chap:
            chapter = int(m_chap.group(1))
            counters = {"Hình": 0, "Bảng": 0}
            continue
        m = CAPTION_RE.match(text)
        if not m:
            continue
        kind, old = m.group(1), m.group(2)
        counters[kind] += 1
        chap = chapter if chapter else 1
        out.append((i, kind, old, f"{chap}.{counters[kind]}"))
    return out


def buoc2a_sua_tham_chieu(doc: Document, mapping: list) -> str:
    """
    Cập nhật các câu dẫn trong bài theo số hiệu mới.

    Chỗ khó: số cũ bị trùng. "Bảng 2.3" vừa là bảng của mục 2.2 (Hoàng) vừa
    là bảng của mục 2.6 (Hùng), vì trước khi ghép hai người đánh số độc lập.
    Nên không tra được bằng bản đồ phẳng — phải chọn caption có cùng số cũ
    mà GẦN câu dẫn nhất trong tài liệu. Câu dẫn luôn nằm cạnh bảng/hình nó
    nói tới, nên cách này cho kết quả đúng.
    """
    by_old: dict[tuple[str, str], list[tuple[int, str]]] = {}
    for pos, kind, old, new in mapping:
        by_old.setdefault((kind, old), []).append((pos, new))

    pattern = re.compile(
        r"(Hình|Bảng)\s+(\d+\.\d+)(\s*[–—-]\s*(\d+\.\d+))?"
    )
    caption_positions = {pos for pos, _, _, _ in mapping}
    changed = 0
    start = _dau_than_bai(doc)

    for i, p in enumerate(doc.paragraphs):
        if i < start or i in caption_positions:
            continue  # front matter, hoặc caption do bước 2b lo
        text = p.text
        if not text or ("Hình" not in text and "Bảng" not in text):
            continue

        def _lookup(kind: str, old: str) -> str | None:
            cands = by_old.get((kind, old))
            if not cands:
                return None
            return min(cands, key=lambda c: abs(c[0] - i))[1]

        def _sub(m: re.Match) -> str:
            kind, first, rng, second = m.group(1), m.group(2), m.group(3), m.group(4)
            new_first = _lookup(kind, first)
            if new_first is None:
                return m.group(0)
            out = f"{kind} {new_first}"
            if rng:
                new_second = _lookup(kind, second) or second
                sep = rng.strip()[0]
                out += f" {sep} {new_second}"
            return out

        new_text = pattern.sub(_sub, text)
        if new_text == text:
            continue

        runs = list(p.runs)
        if not runs:
            continue
        keep = runs[0]
        bold, italic = bool(keep.bold), bool(keep.italic)
        size = keep.font.size or Pt(13)
        for r in runs:
            r._r.getparent().remove(r._r)
        _set_font(p.add_run(new_text), size=size, bold=bold, italic=italic)
        changed += 1

    return f"cap nhat {changed} doan co cau dan toi hinh/bang"


def buoc2_danh_so_lai(doc: Document) -> str:
    chapter = 0
    counters = {"Hình": 0, "Bảng": 0}
    changed = 0
    figures: list[str] = []
    tables: list[str] = []
    start = _dau_than_bai(doc)

    for i, p in enumerate(doc.paragraphs):
        if i < start:
            continue  # front matter: danh mục, không phải caption thật
        text = p.text.strip()
        if not text:
            continue

        m_chap = re.match(r"^CHƯƠNG\s+(\d+)", text)
        if m_chap:
            chapter = int(m_chap.group(1))
            counters = {"Hình": 0, "Bảng": 0}
            continue

        m = CAPTION_RE.match(text)
        if not m:
            continue
        kind, _old, title = m.group(1), m.group(2), m.group(3)
        counters[kind] += 1
        chap = chapter if chapter else 1
        new_text = f"{kind} {chap}.{counters[kind]}. {title}"

        if new_text != text:
            changed += 1
        # gộp về một run, giữ định dạng của run đầu tiên
        runs = list(p.runs)
        if runs:
            keep = runs[0]
            bold, italic = bool(keep.bold), bool(keep.italic)
            size = keep.font.size or Pt(12)
            for r in runs:
                r._r.getparent().remove(r._r)
            run = p.add_run(new_text)
            _set_font(run, size=size, bold=bold, italic=italic)
        else:
            run = p.add_run(new_text)
            _set_font(run, size=Pt(12), italic=True)

        (figures if kind == "Hình" else tables).append(new_text)

    buoc2_danh_so_lai.figures = figures   # type: ignore[attr-defined]
    buoc2_danh_so_lai.tables = tables     # type: ignore[attr-defined]
    return (f"{len(figures)} hinh, {len(tables)} bang "
            f"(doi so {changed} caption)")


# ==========================================================================
# BƯỚC 3 — gán outline level cho tiêu đề
# ==========================================================================
def _set_outline_el(p_el, level: int) -> None:
    """Gán outline level trực tiếp trên phần tử <w:p>."""
    ppr = p_el.find(qn("w:pPr"))
    if ppr is None:
        ppr = OxmlElement("w:pPr")
        p_el.insert(0, ppr)
    for old in ppr.findall(qn("w:outlineLvl")):
        ppr.remove(old)
    el = OxmlElement("w:outlineLvl")
    el.set(qn("w:val"), str(level))
    ppr.append(el)


def _clear_outline_el(p_el) -> None:
    ppr = p_el.find(qn("w:pPr"))
    if ppr is None:
        return
    for old in ppr.findall(qn("w:outlineLvl")):
        ppr.remove(old)


def _set_outline(p, level: int) -> None:
    _set_outline_el(p._p, level)


def _la_tieu_de_mo_dau(trong_mo_dau: bool, text: str) -> bool:
    """
    Nhận ra tiêu đề con của MỞ ĐẦU: "1. Lý do chọn đề tài", "2. Mục tiêu"...

    Chúng đánh số MỘT cấp nên không khớp mẫu x.y / x.y.z của hai chương, vì
    vậy trước đây bị bỏ sót: không được gán outline level, kéo theo bước
    chuẩn hóa hình thức cũng bỏ qua và cả năm tiêu đề nằm lại dưới dạng văn
    bản thường, không in đậm — sai yêu cầu "các mục tiêu đề in đậm".

    Chỉ nhận trong phạm vi MỞ ĐẦU, và chỉ dòng ngắn không kết thúc bằng dấu
    chấm, để không nhầm với đoạn văn mở đầu bằng số thứ tự.
    """
    if not trong_mo_dau or len(text) > 60 or text.endswith("."):
        return False
    return bool(re.match(r"^\d+\.\s+\S", text))


def buoc3_outline(doc: Document) -> str:
    counts = {0: 0, 1: 0, 2: 0}
    trong_mo_dau = False
    for p in doc.paragraphs:
        text = p.text.strip()
        if not text or CAPTION_RE.match(text):
            continue  # caption không phải tiêu đề

        level = None
        if text == "MỤC LỤC":
            # mục lục không tự liệt kê chính nó
            _clear_outline_el(p._p)
            continue
        if text in MAJOR_TITLES or re.match(r"^CHƯƠNG\s+\d+", text):
            # MỞ ĐẦU đánh số tiêu đề con một cấp ("1. Lý do chọn đề tài"),
            # khác hẳn hai chương (x.y.z) nên cần biết đang ở trong mục nào.
            trong_mo_dau = text == "MỞ ĐẦU"
            level = 0
        else:
            m = re.match(r"^(\d+)\.(\d+)\.(\d+)\.\s+\S", text)
            if m:
                level = 2
            else:
                m = re.match(r"^(\d+)\.(\d+)\.\s+\S", text)
                if m:
                    level = 1
                elif _la_tieu_de_mo_dau(trong_mo_dau, text):
                    level = 2
        if level is None:
            continue
        _set_outline(p, level)
        counts[level] += 1
    return f"cap 1: {counts[0]}, cap 2: {counts[1]}, cap 3: {counts[2]}"


# ==========================================================================
# BƯỚC 3b — tách tiêu đề khỏi nội dung dính liền
# ==========================================================================
def _tach_tieu_de(p_el) -> bool:
    """
    Tách một đoạn kiểu "2.4.1. Tiêu đề:<ngắt dòng>Nội dung…" thành hai đoạn.

    Vài mục trong bản ghép cũ gộp tiêu đề và đoạn văn vào chung một đoạn,
    ngăn nhau bằng ngắt dòng mềm (``<w:br/>``) chứ không phải hai đoạn riêng.
    Nhìn trên Word thì giống nhau, nhưng mục lục sẽ lôi nguyên cả đoạn văn
    vào làm tên mục — dài cả chục dòng. Hàm này cắt tại ngắt dòng đầu tiên,
    giữ nguyên từng chữ của nội dung.
    """
    host = br = None
    for r in p_el.findall(qn("w:r")):
        found = r.find(qn("w:br"))
        if found is not None:
            host, br = r, found
            break
    if br is None:
        return False

    new_p = OxmlElement("w:p")
    ppr = p_el.find(qn("w:pPr"))
    if ppr is not None:
        new_ppr = copy.deepcopy(ppr)
        for o in new_ppr.findall(qn("w:outlineLvl")):
            new_ppr.remove(o)  # phần thân không phải tiêu đề
        new_p.append(new_ppr)

    children = list(host)
    tail = children[children.index(br) + 1:]
    host.remove(br)
    if tail:
        new_r = OxmlElement("w:r")
        rpr = host.find(qn("w:rPr"))
        if rpr is not None:
            new_r.append(copy.deepcopy(rpr))
        for child in tail:
            host.remove(child)
            new_r.append(child)
        new_p.append(new_r)

    sib = host.getnext()
    while sib is not None:
        nxt = sib.getnext()
        p_el.remove(sib)
        new_p.append(sib)
        sib = nxt

    if len(new_p.findall(qn("w:r"))) == 0:
        return False  # không có gì phía sau, chỉ cần bỏ ngắt dòng
    p_el.addnext(new_p)
    return True


def buoc3b_tach_tieu_de(doc: Document) -> str:
    """Chỉ đụng tới đoạn ĐÃ được nhận là tiêu đề ở bước 3."""
    done = []
    for p in list(doc.paragraphs):
        ppr = p._p.find(qn("w:pPr"))
        if ppr is None or ppr.find(qn("w:outlineLvl")) is None:
            continue
        if p._p.find(qn("w:r")) is None:
            continue
        if not p._p.findall(".//" + qn("w:br")):
            continue
        title = p.text.strip().split("\n")[0]
        if _tach_tieu_de(p._p):
            done.append(title[:52])
    if not done:
        return "khong co tieu de nao bi dinh noi dung"
    return f"da tach {len(done)} tieu de: " + "; ".join(done[:3]) + (" ..." if len(done) > 3 else "")


# ==========================================================================
# BƯỚC 4 — dựng các danh mục đầu quyển
# ==========================================================================
def _new_para(after_el, alignment=WD_ALIGN_PARAGRAPH.LEFT, page_break=False):
    p = OxmlElement("w:p")
    after_el.addnext(p)
    ppr = OxmlElement("w:pPr")
    p.append(ppr)
    if page_break:
        r = OxmlElement("w:r")
        br = OxmlElement("w:br")
        br.set(qn("w:type"), "page")
        r.append(br)
        p.append(r)
    jc = OxmlElement("w:jc")
    jc.set(qn("w:val"), {WD_ALIGN_PARAGRAPH.CENTER: "center",
                         WD_ALIGN_PARAGRAPH.LEFT: "left"}[alignment])
    ppr.append(jc)
    return p


def _add_text(p_el, text, size=Pt(13), bold=False, italic=False):
    r = OxmlElement("w:r")
    rpr = OxmlElement("w:rPr")
    rfonts = OxmlElement("w:rFonts")
    for a in ("w:ascii", "w:hAnsi", "w:cs"):
        rfonts.set(qn(a), FONT)
    rpr.append(rfonts)
    if bold:
        rpr.append(OxmlElement("w:b"))
    if italic:
        rpr.append(OxmlElement("w:i"))
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), str(int(size.pt * 2)))
    rpr.append(sz)
    r.append(rpr)
    t = OxmlElement("w:t")
    t.set(qn("xml:space"), "preserve")
    t.text = text
    r.append(t)
    p_el.append(r)
    return r


def _add_toc_field(p_el) -> None:
    """Chèn field TOC thật — Word tự dựng mục lục kèm số trang."""
    def _run(child):
        r = OxmlElement("w:r")
        r.append(child)
        p_el.append(r)

    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    begin.set(qn("w:dirty"), "true")
    _run(begin)

    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = r' TOC \o "1-3" \h \z \u '
    _run(instr)

    sep = OxmlElement("w:fldChar")
    sep.set(qn("w:fldCharType"), "separate")
    _run(sep)

    _add_text(p_el, "Mở file bằng Word rồi bấm Ctrl+A, F9 để điền mục lục.",
              italic=True)

    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    _run(end)


def _bang_viet_tat(doc: Document, after_el, header: list[str],
                   rows: list[tuple], widths: list[float]):
    """
    Dựng bảng danh mục từ viết tắt rồi dời lên ngay sau ``after_el``.

    Không dùng ``add_table`` dùng chung vì hàm đó luôn kèm một caption
    "Bảng x.y" — danh mục từ viết tắt là một mục đầu quyển, không phải bảng
    biểu của thân bài, nên KHÔNG được có caption (có caption là nó lọt vào
    DANH MỤC BẢNG BIỂU, thành ra danh mục lại liệt kê chính một danh mục).

    Viền và nền đầu bảng đặt giống mọi bảng khác trong quyển cho đồng bộ.
    python-docx chỉ biết thêm bảng vào cuối tài liệu, nên dựng ở cuối rồi
    dời lên.
    """
    tbl = doc.add_table(rows=1 + len(rows), cols=len(header))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    tbl._tbl.tblPr.append(parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="6" w:space="0" w:color="333333"/>'
        '<w:bottom w:val="single" w:sz="6" w:space="0" w:color="333333"/>'
        '<w:left w:val="single" w:sz="6" w:space="0" w:color="333333"/>'
        '<w:right w:val="single" w:sz="6" w:space="0" w:color="333333"/>'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="888888"/>'
        '<w:insideV w:val="single" w:sz="4" w:space="0" w:color="888888"/>'
        "</w:tblBorders>"
    ))

    for r_idx, vals in enumerate([header] + [list(r) for r in rows]):
        for c_idx, val in enumerate(vals):
            cell = tbl.rows[r_idx].cells[c_idx]
            cell.width = Cm(widths[c_idx])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            if r_idx == 0:
                cell._tc.get_or_add_tcPr().append(
                    parse_xml(f'<w:shd {nsdecls("w")} w:fill="E9ECEF"/>'))
            p = cell.paragraphs[0]
            # Cột "Từ viết tắt" căn giữa và in đậm cho dễ tra; hai cột còn
            # lại căn trái. Hàng đầu căn giữa cả ba cột.
            giua = r_idx == 0 or c_idx == 0
            p.alignment = (WD_ALIGN_PARAGRAPH.CENTER if giua
                           else WD_ALIGN_PARAGRAPH.LEFT)
            pf = p.paragraph_format
            pf.first_line_indent = Cm(0)
            pf.space_before = Pt(2)
            pf.space_after = Pt(2)
            pf.line_spacing = 1.2
            _set_font(p.add_run(str(val)), size=Pt(13),
                      bold=(r_idx == 0 or c_idx == 0))

    tbl._tbl.getparent().remove(tbl._tbl)
    after_el.addnext(tbl._tbl)
    return tbl._tbl


def buoc4_danh_muc(doc: Document, figures: list[str], tables: list[str]) -> str:
    # tìm đoạn "MỤC LỤC" đã có sẵn; các danh mục chèn ngay sau nó
    muc_luc = None
    for p in doc.paragraphs:
        if p.text.strip() == "MỤC LỤC":
            muc_luc = p
            break
    if muc_luc is None:
        return "khong thay tieu de MUC LUC"

    # Dọn phần đã chèn ở lần chạy trước (để chạy lại không nhân đôi).
    #
    # Cả khoảng giữa tiêu đề MỤC LỤC và MỞ ĐẦU đều do chính bước này sinh
    # ra: field mục lục, ba danh mục và các dòng liệt kê của chúng. Nên xoá
    # sạch cả khoảng rồi dựng lại, thay vì nhận diện từng loại dòng — cách
    # nhận diện cũ bỏ sót các dòng từ viết tắt ("AI<tab>Artificial
    # Intelligence…"), nên chạy script lần thứ hai là danh mục từ viết tắt
    # bị nhân đôi.
    removed = 0
    nxt = muc_luc._p.getnext()
    while nxt is not None:
        if nxt.tag == qn("w:p") and _para_text(nxt).strip().startswith("MỞ ĐẦU"):
            break
        following = nxt.getnext()
        nxt.getparent().remove(nxt)
        removed += 1
        nxt = following

    cursor = muc_luc._p

    # --- field mục lục ---
    p = _new_para(cursor)
    _add_toc_field(p)
    cursor = p

    # --- danh mục hình ---
    cursor = _new_para(cursor, WD_ALIGN_PARAGRAPH.CENTER, page_break=True)
    _add_text(cursor, "DANH MỤC HÌNH ẢNH", size=Pt(15), bold=True)
    _set_outline_el(cursor, 0)
    if figures:
        for cap in figures:
            cursor = _new_para(cursor)
            _add_text(cursor, cap, size=Pt(13))
    else:
        cursor = _new_para(cursor)
        _add_text(cursor, "(chưa có hình)", italic=True)

    # --- danh mục bảng ---
    cursor = _new_para(cursor, WD_ALIGN_PARAGRAPH.CENTER, page_break=True)
    _add_text(cursor, "DANH MỤC BẢNG BIỂU", size=Pt(15), bold=True)
    _set_outline_el(cursor, 0)
    for cap in tables:
        cursor = _new_para(cursor)
        _add_text(cursor, cap, size=Pt(13))

    # --- danh mục từ viết tắt (dạng bảng ba cột) ---
    # Trước đây mỗi từ là một đoạn "AI<tab>Artificial Intelligence — Trí tuệ
    # nhân tạo". Tab không phải cột thật: độ rộng phụ thuộc điểm dừng tab của
    # Word nên từ dài như TF-IDF đẩy lệch hẳn cột nghĩa, và dòng nào dài quá
    # một dòng thì phần xuống dòng tụt về sát lề trái, đọc rất khó. Bảng ba
    # cột cho thẳng cột và tách rõ tên tiếng Anh với nghĩa tiếng Việt.
    full_text = "\n".join(p.text for p in doc.paragraphs)
    # Sắp theo thứ tự chữ cái ngay ở đây, không tin vào thứ tự người gõ
    # trong ABBREVIATIONS: thêm một từ mới vào cuối danh sách là bảng lệch
    # thứ tự mà không ai để ý.
    used = sorted(
        (row for row in ABBREVIATIONS
         if re.search(r"\b" + re.escape(row[0]) + r"\b", full_text)),
        key=lambda row: row[0].upper(),
    )
    cursor = _new_para(cursor, WD_ALIGN_PARAGRAPH.CENTER, page_break=True)
    _add_text(cursor, "DANH MỤC TỪ VIẾT TẮT", size=Pt(15), bold=True)
    _set_outline_el(cursor, 0)
    if used:
        cursor = _bang_viet_tat(doc, cursor, VIET_TAT_HEADER, used,
                                VIET_TAT_WIDTHS)

    return (f"muc luc (field TOC) · {len(figures)} hinh · {len(tables)} bang · "
            f"bang {len(used)} tu viet tat"
            + (f" · don {removed} phan tu cu" if removed else ""))


# ==========================================================================
# BƯỚC 5 — bật cập nhật field khi mở file
# ==========================================================================
def buoc4b_don_ghi_chu(doc: Document) -> str:
    """
    Bỏ các dòng "[Ghi chú biên tập: ...]" khỏi bản nộp.

    Đây là ghi chú nội bộ trong lúc ghép ("nội dung lấy từ phần B.2 của
    Hùng", "mục này chưa viết"...). Người chấm không cần đọc, và để lại thì
    thành lỗi hình thức. Lịch sử Git vẫn giữ đủ xuất xứ từng phần nên không
    mất thông tin gì.
    """
    removed = []
    for p in list(doc.paragraphs):
        t = p.text.strip()
        if t.startswith("[Ghi chú biên tập"):
            removed.append(t[:60])
            p._p.getparent().remove(p._p)
    if not removed:
        return "khong con ghi chu noi bo"
    return f"da bo {len(removed)} ghi chu bien tap noi bo"


def _la_doan_chi_co_ngat_trang(el) -> bool:
    """Đoạn rỗng chỉ chứa một ngắt trang thủ công, không một chữ nào."""
    if el is None or el.tag != qn("w:p"):
        return False
    if _para_text(el).strip():
        return False
    return any(b.get(qn("w:type")) == "page" for b in el.iter(qn("w:br")))


def buoc4c_don_dong_sot(doc: Document) -> str:
    """
    Bỏ tiêu đề phụ lục còn sót của bản ghép.

    Bản của Hùng gộp phần việc Tuần 1–3 dưới một tiêu đề "PHỤ LỤC KỸ
    THUẬT: KẾT QUẢ TRIỂN KHAI CỦA HÙNG...". Bước 1 chỉ chép khoảng mục 2.6
    nên tiêu đề này không thuộc mục nào, nhưng một bản ghép trước đó đã để
    nó lại: nó nằm một mình trên một trang riêng ngay trước CHƯƠNG 2. Xoá cả
    ngắt trang đứng trước để không để lại trang trắng.
    """
    removed = 0
    for p in list(doc.paragraphs):
        if not p.text.strip().startswith("PHỤ LỤC KỸ THUẬT"):
            continue
        el = p._p
        prev = el.getprevious()
        el.getparent().remove(el)
        removed += 1
        if _la_doan_chi_co_ngat_trang(prev):
            prev.getparent().remove(prev)
    if not removed:
        return "khong con dong sot"
    return f"da xoa {removed} dong sot (ke ca ngat trang truoc no)"


def buoc4d_bo_trang_trang(doc: Document) -> str:
    """
    Bỏ trang trắng do ngắt trang thủ công cộng dồn với ``pageBreakBefore``.

    Trang bìa và phần cuối MỞ ĐẦU kết thúc bằng một đoạn rỗng chỉ chứa
    ``<w:br w:type="page"/>``, trong khi mục ngay sau (MỤC LỤC, KẾT LUẬN)
    lại tự sang trang bằng thuộc tính ``pageBreakBefore``. Hai cái cộng lại
    sinh ra một trang trắng. Chỉ bỏ đúng trường hợp cộng dồn này — ngắt
    trang thủ công đứng trước đoạn KHÔNG có ``pageBreakBefore`` (ví dụ ngắt
    trang trước mục 2.4) là cố ý, giữ nguyên.
    """
    removed = 0
    for p in list(doc.paragraphs):
        ppr = p._p.find(qn("w:pPr"))
        if ppr is None or ppr.find(qn("w:pageBreakBefore")) is None:
            continue
        prev = p._p.getprevious()
        if _la_doan_chi_co_ngat_trang(prev):
            prev.getparent().remove(prev)
            removed += 1
    if not removed:
        return "khong co trang trang nao"
    return f"da bo {removed} ngat trang gay trang trang"


def buoc5_update_fields(doc: Document) -> str:
    settings = doc.settings.element
    for old in settings.findall(qn("w:updateFields")):
        settings.remove(old)
    el = OxmlElement("w:updateFields")
    el.set(qn("w:val"), "true")
    settings.append(el)
    return "da bat (Word se hoi cap nhat muc luc khi mo file)"


# ==========================================================================
def main() -> None:
    # Console Windows mac dinh dung cp1252, in tieng Viet se vo. Doi sang
    # utf-8 de bao cao tien trinh doc duoc.
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, OSError):
        pass

    print("=" * 72)
    print("GHEP QUYEN BAO CAO HOAN CHINH")
    print("=" * 72)

    if not GROUP.exists():
        raise FileNotFoundError(GROUP)
    backup = GROUP.with_suffix(".docx.bak")
    shutil.copy2(GROUP, backup)
    print(f"\nSao luu: {backup.name}")

    doc = Document(str(GROUP))

    print("\n[1] Chep muc 2.6 tu ban cua Hung")
    print("    " + buoc1_chep_muc_26(doc))

    print("\n[1b] Chen anh chup giao dien vao muc 2.5")
    print("    " + buoc1b_chen_anh(doc))

    print("\n[1c] Thay so do ASCII bang anh ve")
    print("    " + buoc1c_thay_so_do(doc))

    print("\n[1c2] Nap lai anh so do tu docs/figures")
    print("    " + buoc1c2_nap_lai_anh(doc))

    print("\n[1d] Chep muc 2.3 day du tu ban cua Hung")
    print("    " + buoc1d_chep_muc_23(doc))

    print("\n[1e] Chen tieu muc 2.1.5 (ranh gioi tu cai dat / thu vien)")
    print("    " + buoc1e_tieu_muc_ranh_gioi(doc))

    print("\n[1f] Chen tieu muc 2.3.6 (ket qua thuc nghiem hang moi)")
    print("    " + buoc1f_ket_qua_23(doc))

    print("\n[1f2] Chen tieu muc 2.4.4 tu ban cua Linh")
    print("    " + buoc1f2_muc_244(doc))

    print("\n[1g2] Bo dau hai cham cuoi tieu de muc 2.4 / 2.5")
    print("    " + buoc1g2_bo_dau_hai_cham(doc))

    print("\n[1g] Them caption cho hai bang con thieu")
    print("    " + buoc1g_caption_bang(doc))

    print("\n[1h] Bo van phong bao cao tien do")
    print("    " + buoc1h_bo_giong_tien_do(doc))

    print("\n[1h2] Sua so lieu sai so voi ma nguon")
    print("    " + buoc1h2_sua_so_lieu_sai(doc))

    print("\n[1h3] Sua cac diem hai muc noi nguoc nhau")
    print("    " + buoc1h3_sua_mau_thuan(doc))

    print("\n[1h4] Viet lai bang endpoint cho khop api/main.py")
    print("    " + buoc1h4_bang_endpoint(doc))

    print("\n[1h5] Bo sung tai lieu tham khao cho phan ANN")
    print("    " + buoc1h5_tai_lieu_bo_sung(doc))

    print("\n[1h6] Bo vi du trung lap o muc 1.2.6")
    print("    " + buoc1h6_vi_du_126(doc))

    print("\n[1h7] Bien tap van phong muc 1.1 - 1.2.5")
    print("    " + buoc1h7_van_phong_c1(doc))

    print("\n[2a] Sua cau dan toi hinh/bang theo so moi")
    print("    " + buoc2a_sua_tham_chieu(doc, _tinh_so_moi(doc)))

    print("\n[2b] Danh so lai hinh va bang")
    print("    " + buoc2_danh_so_lai(doc))
    figures = buoc2_danh_so_lai.figures   # type: ignore[attr-defined]
    tables = buoc2_danh_so_lai.tables     # type: ignore[attr-defined]

    print("\n[3] Gan outline level cho tieu de")
    print("    " + buoc3_outline(doc))

    print("\n[3b] Tach tieu de khoi noi dung dinh lien")
    print("    " + buoc3b_tach_tieu_de(doc))

    print("\n[4] Dung cac danh muc dau quyen")
    print("    " + buoc4_danh_muc(doc, figures, tables))

    print("\n[4b] Don ghi chu bien tap noi bo")
    print("    " + buoc4b_don_ghi_chu(doc))

    print("\n[4c] Don dong sot cua ban ghep")
    print("    " + buoc4c_don_dong_sot(doc))

    print("\n[4d] Bo trang trang do ngat trang cong don")
    print("    " + buoc4d_bo_trang_trang(doc))

    print("\n[5] Bat cap nhat field")
    print("    " + buoc5_update_fields(doc))

    doc.save(str(GROUP))
    size = GROUP.stat().st_size
    print(f"\nDa ghi: {GROUP.relative_to(MMT_ROOT)}  ({size:,} bytes)")
    print("=" * 72)
    print("XONG — mo bang Word mot lan de dien so trang cho Muc luc.")
    print("=" * 72)


if __name__ == "__main__":
    main()
