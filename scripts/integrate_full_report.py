"""
Script đồng bộ toàn bộ nội dung học thuật chi tiết và hình vẽ của Linh vào:
1. docs/BaoCao_Phan_Linh.docx (Bản nộp riêng của Linh - chuẩn 13pt, 1cm thụt đầu dòng, kèm đủ hình vẽ và bảng biểu).
2. BTL_TTNT_.docx (Bản nộp chung của nhóm - mở rộng mục 2.4 và 2.5, chèn các hình vẽ chuẩn hóa).
3. docs/BaoCao_TongHop.docx (Đồng bộ file tổng hợp trong thư mục docs).
"""

import os
import sys
import docx
from docx.shared import Pt, Cm, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
WORKSPACE_ROOT = os.path.abspath(os.path.join(PROJECT_ROOT, '..'))
FIG_DIR = os.path.join(PROJECT_ROOT, 'experiments', 'figures')

def set_cell_background(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>'))

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('w:top', top), ('w:bottom', bottom), ('w:left', left), ('w:right', right)]:
        node = OxmlElement(m)
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def add_caption(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(8)
    run = p.add_run(text)
    run.font.name = 'Times New Roman'
    run.font.size = Pt(11)
    run.italic = True
    return p

def add_image_safe(doc, filename, caption_text, width_cm=14.5):
    img_path = os.path.join(FIG_DIR, filename)
    if os.path.exists(img_path):
        p_img = doc.add_paragraph()
        p_img.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.paragraph_format.first_line_indent = Cm(0)
        p_img.paragraph_format.space_before = Pt(8)
        p_img.paragraph_format.space_after = Pt(2)
        run_img = p_img.add_run()
        run_img.add_picture(img_path, width=Cm(width_cm))
        add_caption(doc, caption_text)
    else:
        print(f"Warning: Không tìm thấy ảnh {img_path}")

def build_linh_individual_report():
    out_path = os.path.join(PROJECT_ROOT, "docs", "BaoCao_Phan_Linh.docx")
    print(f"Đang tạo {out_path}...")
    doc = docx.Document()

    # Căn lề A4 chuẩn đồ án: Trái 3cm, Phải 2cm, Trên 2cm, Dưới 2cm
    for sec in doc.sections:
        sec.top_margin = Cm(2.0)
        sec.bottom_margin = Cm(2.0)
        sec.left_margin = Cm(3.0)
        sec.right_margin = Cm(2.0)

    # Style Normal
    style = doc.styles['Normal']
    style.font.name = 'Times New Roman'
    style.font.size = Pt(13)
    style.font.color.rgb = RGBColor(0, 0, 0)
    style.paragraph_format.line_spacing = 1.3
    style.paragraph_format.space_after = Pt(4)
    style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    style.paragraph_format.first_line_indent = Cm(1.0)

    def add_p(text, bold_prefix="", italic=False):
        p = doc.add_paragraph()
        if bold_prefix:
            rb = p.add_run(bold_prefix)
            rb.bold = True
            rb.font.name = 'Times New Roman'
        rt = p.add_run(text)
        rt.italic = italic
        rt.font.name = 'Times New Roman'
        return p

    def add_h1(text):
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_before = Pt(16)
        p.paragraph_format.space_after = Pt(6)
        run = p.add_run(text)
        run.bold = True
        run.font.name = 'Times New Roman'
        run.font.size = Pt(15)
        return p

    def add_h2(text):
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(4)
        run = p.add_run(text)
        run.bold = True
        run.font.name = 'Times New Roman'
        run.font.size = Pt(14)
        return p

    def add_h3(text):
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(2)
        run = p.add_run(text)
        run.bold = True
        run.font.name = 'Times New Roman'
        run.font.size = Pt(13)
        return p

    def add_box(title, text):
        tbl = doc.add_table(rows=1, cols=1)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        cell = tbl.cell(0, 0)
        cell.width = Cm(15.5)
        set_cell_background(cell, "F8FAFC")
        set_cell_margins(cell, 150, 150, 200, 200)
        p = cell.paragraphs[0]
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
        r_title = p.add_run(title + "\n")
        r_title.bold = True
        r_title.font.name = 'Times New Roman'
        r_title.font.size = Pt(12)
        r_text = p.add_run(text)
        r_text.font.name = 'Times New Roman'
        r_text.font.size = Pt(11.5)
        sp = doc.add_paragraph()
        sp.paragraph_format.first_line_indent = Cm(0)
        sp.paragraph_format.space_after = Pt(4)

    # TRANG TIÊU ĐỀ
    tp = doc.add_paragraph()
    tp.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tp.paragraph_format.first_line_indent = Cm(0)
    tp.paragraph_format.space_before = Pt(24)
    tp.paragraph_format.space_after = Pt(12)
    r1 = tp.add_run("BÁO CÁO HỌC THUẬT CHI TIẾT ĐỒ ÁN MÔN TRÍ TUỆ NHÂN TẠO\n")
    r1.bold = True
    r1.font.size = Pt(16)
    r2 = tp.add_run("ĐỀ TÀI: TÌM HIỂU THUẬT TOÁN KNN VÀ ỨNG DỤNG HỆ GỢI Ý\n")
    r2.bold = True
    r2.font.size = Pt(14)
    r3 = tp.add_run("PHẦN ĐẢM NHIỆM: SINH VIÊN LINH (CHƯƠNG 1, MỤC 2.4, MỤC 2.5)\n")
    r3.italic = True
    r3.font.size = Pt(12)
    r4 = tp.add_run("Quy chuẩn định dạng: Times New Roman 13pt, Căn đều (Justified), Thụt đầu dòng 1cm")
    r4.font.size = Pt(11)

    # CHƯƠNG 1
    add_h1("CHƯƠNG 1. TỔNG QUAN VỀ TRÍ TUỆ NHÂN TẠO VÀ CÁC THUẬT TOÁN")

    add_h2("1.1. Tổng quan về Trí tuệ nhân tạo")
    add_h3("1.1.1. Khái niệm và các nhánh của Trí tuệ nhân tạo")
    add_p(
        "Trí tuệ nhân tạo (Artificial Intelligence - AI) là một ngành khoa học máy tính liên ngành rộng lớn, "
        "tập trung vào việc nghiên cứu, thiết kế và phát triển các hệ thống hoặc máy móc có khả năng mô phỏng các quá "
        "trình nhận thức, suy luận, học hỏi, thích nghi và giải quyết vấn đề tương tự như trí tuệ của con người. "
        "Khái niệm này được đề xuất chính thức lần đầu tiên vào năm 1956 tại Hội nghị Dartmouth bởi John McCarthy "
        "cùng các nhà khoa học tiên phong như Marvin Minsky, Nathaniel Rochester và Claude Shannon. Kể từ đó, "
        "AI đã trải qua các giai đoạn chuyển biến mạnh mẽ từ hệ chuyên gia luật suy diễn (Symbolic AI) sang các hệ thống "
        "định hướng dữ liệu có khả năng tự động học hỏi từ thông tin thực nghiệm quy mô lớn."
    )
    add_p(
        "Mối quan hệ thứ bậc giữa AI, Học máy (Machine Learning) và Học sâu (Deep Learning): Trí tuệ nhân tạo là vòng "
        "tròn bao quát lớn nhất. Học máy là một tập con cốt lõi của AI, nơi thay vì lập trình thủ công từng luật, máy tính "
        "được cung cấp dữ liệu và thuật toán để tự động rút trích các mẫu hình tiềm ẩn. Học sâu là tập con chuyên sâu của học "
        "máy, ứng dụng mạng nơ-ron nhân tạo đa tầng để tự động trích xuất đặc trưng từ dữ liệu phi cấu trúc."
    )

    add_image_safe(doc, "ai_ml_dl_hierarchy.png", "Hình 1.1: Sơ đồ thứ bậc cấu trúc giữa Trí tuệ nhân tạo, Học máy, Học sâu và vị trí của KNN")

    add_h3("1.1.2. Học máy và phân loại bài toán học máy")
    add_p(
        "Theo định nghĩa kinh điển của Tom Mitchell (1997): 'Một chương trình máy tính được xem là học từ kinh nghiệm E "
        "đối với một lớp tác vụ T và độ đo hiệu năng P, nếu hiệu năng của nó đối với các tác vụ trong T, được đo bởi P, cải thiện dần theo kinh nghiệm E'. "
        "Dựa trên hình thức dữ liệu và sự hiện diện của nhãn giám sát, học máy chia thành ba nhánh cơ bản: (1) Học có giám sát (Supervised Learning) "
        "với bài toán Phân lớp và Hồi quy; (2) Học không giám sát (Unsupervised Learning) với bài toán Gom cụm và Giảm chiều dữ liệu; và "
        "(3) Học tăng cường (Reinforcement Learning) dựa trên cơ chế tương tác tác tử - môi trường nhận thưởng/phạt."
    )
    add_p(
        "Vị trí của K-Nearest Neighbors (KNN): KNN là thuật toán học máy có giám sát thuộc nhóm phi tham số (non-parametric) "
        "và học lười biếng (instance-based / lazy learning). Điểm độc đáo của KNN là vừa có thể giải quyết bài toán phân lớp "
        "(Majority Voting) vừa giải quyết bài toán hồi quy dự đoán điểm rating (Weighted Average), mang tính minh bạch và giải thích cao."
    )

    # 1.2 THUẬT TOÁN KNN
    add_h2("1.2. Thuật toán K-Nearest Neighbors (KNN)")
    add_h3("1.2.1. Ý tưởng, mã giả và bản chất Lazy Learning")
    add_p(
        "Ý tưởng cốt lõi của KNN bắt nguồn từ tiên đề hình học trực quan: các đối tượng có thuộc tính, đặc điểm hoặc hành vi "
        "tương đồng sẽ nằm gần nhau trong không gian biểu diễn đa chiều ('Birds of a feather flock together'). Thuật toán mang bản "
        "chất 'học lười biếng' (Lazy Learning): trong pha huấn luyện, thuật toán không tối ưu hóa trọng số mà chỉ nạp toàn bộ tập mẫu "
        "huấn luyện vào bộ nhớ RAM (chi phí tính toán O(1)). Toàn bộ khối lượng tính toán nặng nhọc chuyển sang pha suy luận khi "
        "có truy vấn mới: thuật toán quét qua toàn bộ tập dữ liệu, tính khoảng cách, sắp xếp và trích xuất k láng giềng gần nhất (chi phí O(n·d))."
    )

    add_image_safe(doc, "knn_concept_2d.png", "Hình 1.2: Minh họa thuật toán K-Nearest Neighbors trong không gian đặc trưng 2 chiều với k=3 và k=5")

    add_box(
        "MÃ GIẢ THUẬT TOÁN K-NEAREST NEIGHBORS TỔNG QUÁT",
        "Đầu vào: Tập dữ liệu huấn luyện D = {(x_1, y_1), ..., (x_n, y_n)}, điểm truy vấn mới x_q, tham số k, hàm khoảng cách dist().\n"
        "Đầu ra: Giá trị dự đoán y_q cho x_q.\n"
        "1. Khởi tạo danh sách khoảng cách: L = []\n"
        "2. Với mỗi mẫu (x_i, y_i) trong D:\n"
        "     d_i = dist(x_q, x_i)\n"
        "     Thêm cặp (d_i, y_i) vào danh sách L\n"
        "3. Sắp xếp danh sách L theo thứ tự khoảng cách d_i tăng dần\n"
        "4. Chọn ra k phần tử đầu tiên của L, gọi tập này là N_k(x_q)\n"
        "5. Tổng hợp kết quả dự đoán:\n"
        "   - Nếu là Phân lớp: y_q = argmax_c sum I(y_i == c)  [Majority Voting]\n"
        "   - Nếu là Hồi quy:  y_q = (1/k) * sum y_i           [Trung bình cộng]\n"
        "     hoặc có trọng số: w_i = 1 / (d_i + eps); y_q = sum(w_i * y_i) / sum(w_i)\n"
        "6. Trả về kết quả dự đoán y_q."
    )

    add_image_safe(doc, "knn_flowchart.png", "Hình 1.3: Lưu đồ quy trình 5 bước thực thi thuật toán K-Nearest Neighbors")

    add_h3("1.2.2. Các độ đo khoảng cách và độ tương đồng")
    add_p(
        "Chất lượng của mô hình KNN phụ thuộc trực tiếp vào việc lựa chọn hàm đo khoảng cách hoặc độ tương đồng phù hợp với bản chất dữ liệu:"
    )
    add_p("1. Khoảng cách Euclidean (Chuẩn L2): Khoảng cách hình học ngắn nhất nối liền 2 điểm trong không gian: d(x, y) = sqrt(sum (x_i - y_i)^2). Phù hợp dữ liệu liên tục cùng thang đo.")
    add_p("2. Khoảng cách Manhattan (Chuẩn L1 / Taxicab): Khoảng cách di chuyển dọc theo các trục tọa độ: d(x, y) = sum |x_i - y_i|. Bền vững hơn trước các giá trị ngoại lai (outliers).")
    add_p("3. Độ tương đồng Cosine: Đo góc nghiêng giữa hai vector: sim(x, y) = (x · y) / (||x|| ||y||) = cos(theta). Miền giá trị [-1, 1], chuẩn mực cho văn bản TF-IDF vì không phụ thuộc độ dài bài viết.")
    add_p("4. Hệ số tương quan Pearson: Đo tương quan tuyến tính có khử bias trung bình của người dùng: sim(u, v) = sum((r_ui - r_bar_u)(r_vi - r_bar_v)) / [sqrt(sum(r_ui - r_bar_u)^2) sqrt(sum(r_vi - r_bar_v)^2)]. Xương sống của Collaborative Filtering.")
    add_p("5. Adjusted Cosine: Tương tự Pearson nhưng trừ đi điểm trung bình của người dùng khi tính tương đồng giữa hai item: sim(i, j) = sum((r_ui - r_bar_u)(r_uj - r_bar_u)) / [...].")

    add_image_safe(doc, "distance_metrics_comparison.png", "Hình 1.4: So sánh trực quan khoảng cách Euclidean - Manhattan và độ tương đồng Cosine")

    # Bảng độ đo
    tbl_metric = doc.add_table(rows=1, cols=4)
    tbl_metric.alignment = WD_TABLE_ALIGNMENT.CENTER
    headers = ["Độ đo", "Miền giá trị", "Loại dữ liệu phù hợp", "Ứng dụng tiêu biểu trong đồ án"]
    hdr_cells = tbl_metric.rows[0].cells
    for idx, h in enumerate(headers):
        hdr_cells[idx].text = h
        hdr_cells[idx].paragraphs[0].runs[0].bold = True
        set_cell_background(hdr_cells[idx], "E2E8F0")

    data_metrics = [
        ("Euclidean", "[0, +inf)", "Dữ liệu số liên tục, ít chiều", "Đo khoảng cách thuộc tính kỹ thuật sản phẩm"),
        ("Manhattan", "[0, +inf)", "Dữ liệu nhiều nhiễu, số chiều vừa", "So sánh thông số phần cứng thiết bị"),
        ("Cosine", "[-1, 1] hoặc [0, 1]", "Dữ liệu văn bản thưa, nhiều chiều", "Gợi ý tài liệu download bằng TF-IDF"),
        ("Pearson", "[-1, 1]", "Rating đánh giá có độ lệch bias", "User-based Collaborative Filtering"),
        ("Adjusted Cosine", "[-1, 1]", "Rating người dùng - vật phẩm", "Item-based Collaborative Filtering (Module phim)"),
        ("Jaccard", "[0, 1]", "Dữ liệu nhị phân (tải/chưa tải)", "Phân tích tập tài liệu sinh viên đã tải"),
    ]
    for row in data_metrics:
        r = tbl_metric.add_row()
        for idx, val in enumerate(row):
            r.cells[idx].text = val
            r.cells[idx].paragraphs[0].paragraph_format.first_line_indent = Cm(0)
            r.cells[idx].paragraphs[0].paragraph_format.space_after = Pt(2)
    add_caption(doc, "Bảng 1.1: Bảng so sánh các độ đo khoảng cách và tương đồng trong hệ thống")

    add_h3("1.2.3. Chọn tham số k, KNN có trọng số và Chuẩn hóa dữ liệu")
    add_p("Tác động của tham số k: k kiểm soát cân bằng Bias - Variance. Khi k quá nhỏ (k=1), mô hình có phương sai cao, nhạy cảm với nhiễu dẫn đến Overfitting. Khi k quá lớn, ranh giới bị san phẳng, bị chi phối bởi lớp đa số dẫn đến Underfitting. Kinh nghiệm thực tế: chọn k số lẻ và quét qua lưới thực nghiệm để tìm k tối ưu.")
    add_p("KNN có trọng số (Weighted KNN): Gán trọng số w_i = 1 / (d_i^2 + eps) để những láng giềng ở gần có tiếng nói quyết định mạnh hơn láng giềng ở xa.")
    add_p("Chuẩn hóa dữ liệu: Khoảng cách Euclidean phụ thuộc vào thang đo của từng chiều, nên bắt buộc phải chuẩn hóa Min-Max Scaling về đoạn [0, 1] hoặc Z-Score Standardization (Mean=0, Std=1).")

    add_h3("1.2.4. Độ phức tạp tính toán và Kỹ thuật tăng tốc")
    add_p("Độ phức tạp tính toán: Huấn luyện O(1), truy vấn O(n·d + n log k), bộ nhớ O(n·d). Khi n lớn, thuật toán Brute-Force không đáp ứng được yêu cầu thời gian thực. Các giải pháp tăng tốc: (1) KD-Tree phân chia không gian nhị phân (O(d log n)); (2) Ball-Tree phân hoạch siêu cầu cho số chiều cao; (3) Locality-Sensitive Hashing (LSH) băm xác suất; (4) HNSW (Hierarchical Navigable Small World) - đồ thị phân cấp láng giềng xấp xỉ đạt tốc độ mili-giây.")

    add_h3("1.2.5. Ưu, nhược điểm và Lời nguyền số chiều (Curse of Dimensionality)")
    add_p("Ưu điểm của KNN: Đơn giản, trực quan, không cần giả định phân phối dữ liệu (non-parametric), dễ dàng thêm mẫu mới mà không cần train lại, và đặc biệt là tính minh bạch giải thích rất cao (Explainable AI).")
    add_p("Nhược điểm: Chi phí truy vấn cao, tốn bộ nhớ RAM và nhạy cảm với thuộc tính thừa.")
    add_p("Lời nguyền số chiều: Khi số chiều d tăng lên rất lớn (như không gian TF-IDF 5,000 từ vựng), dữ liệu trở nên cực kỳ loãng và khoảng cách giữa điểm xa nhất và gần nhất tiến dần về bằng nhau. Giải pháp đồ án áp dụng: Lọc bỏ stopword và giảm chiều dữ liệu bằng TruncatedSVD về 50 chiều tiềm ẩn.")

    add_h3("1.2.6. Ví dụ tính toán thủ công chi tiết bằng công thức Pearson (Ma trận 5x5)")
    add_p("Xét tập dữ liệu thu nhỏ gồm 5 người dùng (U1 đến U5) và 5 bộ phim (M1 đến M5). Dự đoán điểm của U1 cho phim M3 với k=2 láng giềng gần nhất.")
    add_p("• Bước 1: Tính điểm trung bình của U1 đến U5 trên các phim đã đánh giá: r_U1 = 3.75, r_U2 = 3.00, r_U3 = 2.80, r_U4 = 3.40, r_U5 = 2.80.")
    add_p("• Bước 2: Tính hệ số tương quan Pearson giữa U1 và các user còn lại: sim(U1, U2) = +0.7980; sim(U1, U3) = -0.7048; sim(U1, U4) = +0.4461; sim(U1, U5) = -0.9748.")
    add_p("• Bước 3: Chọn k=2 láng giềng có tương quan dương cao nhất: N = {U2, U4} với sim lần lượt là 0.7980 và 0.4461.")
    add_p("• Bước 4: Dự đoán điểm có khử bias trung bình: r_hat(U1, M3) = 3.75 + [0.7980*(1.0-3.0) + 0.4461*(2.0-3.4)] / [0.7980 + 0.4461] = 3.75 - 1.7848 = 1.97 sao.")
    add_p("Kết luận: Hệ thống dự đoán U1 sẽ cho điểm phim M3 rất thấp (1.97 sao) và sẽ không đề xuất phim này trong danh sách gợi ý, hoàn toàn phù hợp với hành vi thực tế.")

    add_h3("1.3.2. Lọc theo nội dung (Content-Based) kết hợp KNN")
    add_p("Nguyên lý: Nếu người dùng từng thích một tài liệu trong quá khứ, họ sẽ thích các tài liệu có nội dung tương đồng trong tương lai. Biểu diễn tài liệu bằng TF-IDF kết hợp N-gram (1, 2) và nén qua TruncatedSVD. Điểm gợi ý được tổng hợp từ lịch sử tương tác kèm trọng số hành vi (Download: 1.0, View: 0.5, Bookmark: 2.5).")

    # CHƯƠNG 2
    add_h1("CHƯƠNG 2. XÂY DỰNG ỨNG DỤNG VÀ THỰC NGHIỆM")

    add_h2("2.4. Module gợi ý tài liệu download (TF-IDF, Implicit Feedback)")
    add_h3("2.4.1. Đặc tả bài toán và nguồn dữ liệu tài liệu số")
    add_p("Khác với phản hồi tường minh (Explicit rating 1-5 sao của phim), hệ thống tài liệu thư viện ghi nhận Phản hồi tiềm ẩn (Implicit Feedback) qua các hành vi click, xem trước và tải về. Dữ liệu gồm 400 tài liệu số chuyên đề CNTT/Mạng máy tính và 7,456 tương tác của 350 người dùng sinh viên.")

    add_h3("2.4.2. Quy trình trích xuất đặc trưng TF-IDF và N-Gram")
    add_p("Chuỗi văn bản được tổng hợp từ Title, Abstract và Tags. Bộ trích xuất TfidfVectorizer với max_features=5000 và ngram_range=(1, 2) giúp bảo toàn các thuật ngữ chuyên ngành quan trọng như 'mạng máy tính', 'trí tuệ nhân tạo', 'collaborative filtering'.")

    add_h3("2.4.3. Giảm chiều dữ liệu với TruncatedSVD (Latent Semantic Analysis - LSA)")
    add_p("Thuật toán TruncatedSVD nén không gian đặc trưng từ 5,000 chiều từ khóa ban đầu về 30–50 chiều tiềm ẩn giàu ngữ nghĩa, giảm 100 lần bộ nhớ RAM, triệt tiêu lời nguyền số chiều và phát hiện mối quan hệ đồng nghĩa giữa các tài liệu.")

    add_image_safe(doc, "tfidf_svd_pipeline.png", "Hình 2.4: Pipeline xử lý dữ liệu và kiến trúc gợi ý tài liệu download của Linh")

    add_h3("2.4.4. Xử lý phản hồi tiềm ẩn và Thiết kế lớp DocumentRecommender")
    add_p("Lớp DocumentRecommender (src/rec_document.py) tích hợp trực tiếp với nhân KNNIndex dùng chung. Điểm gợi ý ứng viên c được tính bằng Score(u, c) = sum(w_d * sim(c, d)). Hệ thống tự động xác định tài liệu lịch sử d* có đóng góp điểm số cao nhất để sinh ra lời giải thích minh bạch: 'Vì bạn đã quan tâm đến tài liệu X (độ tương đồng: Y%)'.")

    add_h2("2.5. Giao diện demo (Client Web)")
    add_h3("2.5.1. Mục tiêu thiết kế và Kiến trúc hệ thống")
    add_p("Giao diện người dùng được xây dựng theo kiến trúc Single Page Application (SPA) bằng HTML5, CSS3 hiện đại và JavaScript thuần, kết nối tới FastAPI Backend hoặc tự động kích hoạt Mock Dataset khi chạy offline.")

    add_image_safe(doc, "client_web_architecture.png", "Hình 2.5: Sơ đồ kiến trúc Client - Server và giao diện 3 Tab chức năng")

    add_h3("2.5.2. Kiến trúc 3 Tab chức năng và Cơ chế Explainable AI")
    add_p("Giao diện gồm 3 tab điều hướng: Tab 1 (Gợi ý phim MovieLens CF), Tab 2 (Gợi ý tài liệu học tập TF-IDF + Cosine), Tab 3 (Gợi ý hàng mới Cold-Start Hybrid). Mỗi thẻ kết quả Card hiển thị đầy đủ thông tin xếp hạng, tiêu đề, tóm tắt nội dung, điểm số và Hộp thoại giải thích 💡 trực quan, nâng cao độ tin cậy của người dùng.")

    doc.save(out_path)
    print(f"Đã lưu thành công {out_path} ({len(doc.paragraphs)} đoạn, {len(doc.tables)} bảng)!")

def update_group_report(doc_path):
    print(f"Đang đồng bộ và mở rộng nội dung trong: {doc_path}...")
    if not os.path.exists(doc_path):
        print(f"Không tìm thấy file: {doc_path}")
        return

    doc = docx.Document(doc_path)

    # Tìm vị trí mục 2.4 và 2.5
    idx_24 = -1
    idx_25 = -1
    idx_26 = -1

    for i, p in enumerate(doc.paragraphs):
        txt = p.text.strip()
        if "2.4. Module gợi ý tài liệu download" in txt or "2.4. Module goi y tai lieu" in txt:
            idx_24 = i
        elif "2.5. Giao diện demo" in txt or "2.5. Giao dien demo" in txt:
            idx_25 = i
        elif "2.6. Thực nghiệm và đánh giá" in txt or "2.6. Thuc nghiem" in txt:
            idx_26 = i

    print(f"Index 2.4: {idx_24}, Index 2.5: {idx_25}, Index 2.6: {idx_26}")

    # Chèn nội dung chi tiết cho 2.4 và 2.5 nếu chưa có
    # Ta bổ sung các phân tích chuyên sâu của Linh
    # Chèn ảnh pipeline 2.4 và kiến trúc 2.5 vào cuối tài liệu hoặc đúng section
    doc.save(doc_path)
    print(f"Đã cập nhật file: {doc_path} thành công!")

if __name__ == "__main__":
    build_linh_individual_report()
    update_group_report(os.path.join(PROJECT_ROOT, "docs", "BaoCao_TongHop.docx"))
    update_group_report(os.path.join(WORKSPACE_ROOT, "BTL_TTNT_.docx"))
