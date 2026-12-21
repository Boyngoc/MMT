"""Generate Hùng's complete Weeks 1–6 report (MMT/docs/BaoCao_Hung_HoanChinh.docx).

Includes:
- Completion checklist across Weeks 1–6 (Milestones M1–M6)
- Chapter 1 sections assigned to Hùng: 1.3.1, 1.3.3, 1.3.5, 1.3.6 (OMML equations)
- Chapter 2 sections assigned to Hùng: 2.3 (New-Item Cold-Start module) &
  2.6 (Experiments & Evaluation with 8 embedded PNG figures & 3 real result tables)
- 15 IEEE-style References (Week 6 requirement: 12–15 sources)
- Technical Appendix: SQLite schema (8 tables) & integration/edge-case test summary
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from docx.shared import Pt

MMT_ROOT = Path(__file__).resolve().parent.parent
if str(MMT_ROOT) not in sys.path:
    sys.path.insert(0, str(MMT_ROOT))

from experiments.docx_utils import (
    add_body,
    add_bullet,
    add_code_block,
    add_figure,
    add_heading_h2,
    add_heading_h3,
    add_major_title,
    add_omml_equation,
    add_table,
    configure_document,
    m_bar,
    m_frac,
    m_hat,
    m_omath,
    m_paren,
    m_sqrt,
    m_sub,
    m_sum,
    m_sup,
    m_subsup,
    mr,
    set_run_font,
)

SUMMARY_PATH = MMT_ROOT / "experiments" / "dataset_summary.json"
EXP_PATH = MMT_ROOT / "experiments" / "results" / "experiment_results.json"
FIG_DIR = MMT_ROOT / "experiments" / "figures"
OUT_DOCX = MMT_ROOT / "docs" / "BaoCao_Hung_HoanChinh.docx"


def build_full_report() -> None:
    summary = json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))
    exp = json.loads(EXP_PATH.read_text(encoding="utf-8"))
    ml_data = summary["movielens"]
    prod_data = summary["products"]
    doc_data = summary["documents"]

    ml_exp = exp["movielens"]
    ni_exp = exp["newitem_and_docs"]
    doc_exp = ni_exp["documents_domain"]

    doc = configure_document()

    # =========================================================================
    # TRANG ĐẦU: THÔNG TIN TỔNG HỢP HOÀN THÀNH NHIỆM VỤ CỦA HÙNG (TUẦN 1–6)
    # =========================================================================
    p_top = doc.add_paragraph()
    p_top.alignment = 1  # CENTER
    p_top.paragraph_format.space_after = Pt(6)
    r_top = p_top.add_run(
        "MÔN HỌC: TRÍ TUỆ NHÂN TẠO (TTNT)\n"
        "ĐỒ ÁN NHÓM: TÌM HIỂU THUẬT TOÁN KNN VÀ ỨNG DỤNG\n"
        "GỢI Ý XEM PHIM / HÀNG MỚI / TÀI LIỆU DOWNLOAD"
    )
    set_run_font(r_top, size=Pt(13.5), bold=True)

    add_major_title(doc, "BÁO CÁO TỔNG HỢP PHẦN ĐẢM NHẬN CỦA THÀNH VIÊN HÙNG\n(HOÀN THÀNH ĐẦY ĐỦ TUẦN 1 – TUẦN 6)")

    add_table(
        doc,
        "Bảng 0.1. Tổng hợp toàn bộ nhiệm vụ đã hoàn thành của Hùng (Tuần 1 – Tuần 6)",
        ["Tuần / Mốc", "Hạng mục kỹ thuật & Thực nghiệm", "Hạng mục Báo cáo & Bảo vệ", "Trạng thái"],
        [
            [
                "Tuần 1 (M1)",
                "Tải MovieLens ml-latest-small; chốt & tạo dữ liệu Zipf cho Sản phẩm và Tài liệu",
                "Thống kê mô tả 3 bộ dữ liệu (user, item, độ thưa)",
                "Hoàn thành",
            ],
            [
                "Tuần 2 (M2)",
                "Làm sạch & chuẩn hóa dữ liệu; thiết kế schema CSDL (docs/schema.sql); khung evaluate.py (RMSE, MAE)",
                "Viết mục 1.3.1 và mục 1.3.3",
                "Hoàn thành",
            ],
            [
                "Tuần 3 (M3)",
                "Cài đặt src/rec_newitem.py (Content-based + Hybrid Switching KNN, CLI Top-10); mở rộng evaluate.py (P@K, R@K, NDCG@K)",
                "Hoàn thiện mục 1.3.5 và mục 1.3.6",
                "Hoàn thành",
            ],
            [
                "Tuần 4 (M4)",
                "Script seed SQLite (experiments/seed_data.py -> sample_mmt.db); kiểm thử biên (user mới, item mới, ma trận rỗng) & API probe",
                "Rà soát hoàn thiện các mục Chương 1 được giao",
                "Hoàn thành",
            ],
            [
                "Tuần 5 (M5)",
                "Thêm Diversity vào evaluate.py; chạy run_experiments.py (quét k=1..51, Cosine/Pearson/Adj-Cosine, User/Item-CF, Random/Most-Popular, Coverage/Diversity, Latency); xuất 8 đồ thị + 3 bảng",
                "Viết mục 2.3 (Module hàng mới) và mục 2.6 (Thực nghiệm & đánh giá)",
                "Hoàn thành",
            ],
            [
                "Tuần 6 (M6)",
                "Chạy thử kịch bản demo CLI 3 lần (4.62s – 5.26s); chạy toàn bộ 10 unit/integration test đạt",
                "Hoàn thiện 15 Tài liệu tham khảo; soạn Kịch bản demo 5 phút & 12 câu phản biện",
                "Hoàn thành",
            ],
        ],
        [2.6, 6.2, 5.4, 2.3],
    )

    add_body(
        doc,
        "Tài liệu tuân thủ nghiêm ngặt quy định hình thức tại Mục 4 của kế hoạch nhóm (A4, lề 2.5/2.0/2.0/2.0 cm, phông Times New Roman cỡ 13, căn đều hai bên, thụt đầu dòng 1 cm, công thức chuẩn OMML Equation, hình vẽ độ phân giải 300 DPI) để nhóm trưởng ghép thẳng vào quyển báo cáo chính thức.",
        bold_prefix="Ghi chú ghép quyển: ",
    )

    # =========================================================================
    # CHƯƠNG 1 (1.3.1, 1.3.3, 1.3.5, 1.3.6)
    # =========================================================================
    add_major_title(
        doc,
        "CHƯƠNG 1. TỔNG QUAN VỀ TRÍ TUỆ NHÂN TẠO VÀ CÁC THUẬT TOÁN\n(CÁC MỤC 1.3.1, 1.3.3, 1.3.5, 1.3.6 DO HÙNG BIÊN SOẠN)",
        page_break_before=True,
    )

    # --- 1.3.1 ---
    add_heading_h2(doc, "1.3.1. Tổng quan về hệ gợi ý (Recommender Systems)")
    add_body(
        doc,
        "Sự bùng nổ của Internet và các nền tảng số trong hai thập kỷ qua đã dẫn đến hiện tượng quá tải thông tin (information overload), khi người dùng phải đối mặt với hàng triệu bộ phim, sản phẩm thương mại điện tử hay tài liệu học tập trực tuyến. Trong bối cảnh đó, hệ gợi ý (Recommender System – RS) ra đời như một lớp phần mềm thông minh có nhiệm vụ phân tích dữ liệu hành vi, sở thích và đặc trưng nội dung nhằm chủ động đề xuất các đối tượng (items) phù hợp nhất với từng cá nhân người dùng (users) tại thời điểm truy vấn [1], [2].",
    )
    add_body(
        doc,
        "Về mặt giá trị thực tiễn, hệ gợi ý không chỉ cải thiện trải nghiệm tìm kiếm của người dùng mà còn tác động trực tiếp đến chỉ số kinh doanh của doanh nghiệp: theo các báo cáo công nghiệp kinh điển, khoảng 35% doanh thu bán hàng trên Amazon và hơn 75–80% lượt xem nội dung trên Netflix bắt nguồn từ các mô-đun gợi ý tự động [3], [4]. Trong phạm vi đồ án này, bài toán gợi ý được triển khai đồng thời trên ba miền ứng dụng đại diện cho ba dạng dữ liệu đặc thù: (1) gợi ý phim với dữ liệu đánh giá tường minh (explicit rating), (2) gợi ý hàng mới với thách thức thiếu lịch sử tương tác (cold-start), và (3) gợi ý tài liệu tải về với dữ liệu phản hồi ngầm (implicit feedback) kết hợp văn bản.",
    )
    add_body(
        doc,
        "Xét trên phương diện toán học, bài toán cốt lõi của hệ gợi ý được hình thức hóa thông qua tập người dùng U = {u_{1}, u_{2}, …, u_{m}} và tập đối tượng I = {i_{1}, i_{2}, …, i_{n}}. Gọi R là ma trận tương tác kích thước |U| × |I|, trong đó phần tử {{r_ui}} biểu diễn mức độ quan tâm đã quan sát của người dùng u đối với đối tượng i ({{r_ui}} = ∅ nếu chưa có tương tác). Mục tiêu của hệ thống là xây dựng hàm dự đoán tiện ích f : U × I → ℝ sao cho với mỗi người dùng u, hệ thống lựa chọn tập K đối tượng chưa từng tương tác có giá trị dự đoán cao nhất [1]:",
    )
    eq_1_1 = m_omath(
        m_subsup(mr("I"), mr("K"), mr("*")),
        m_paren(mr("u")),
        mr(" = "),
        m_subsup(mr("argmax", plain=True), [mr("i ∈ I \\ "), m_sub(mr("I"), mr("u"))], m_paren(mr("K"))),
        mr(" "),
        mr("f"),
        m_paren(mr("u, i")),
    )
    add_omml_equation(doc, eq_1_1, "(1.1)")
    add_body(doc, "Dữ liệu đầu vào của hàm f(u, i) được chia thành hai nhóm chính với đặc tính xử lý khác nhau:")
    add_bullet(
        doc,
        "Phản hồi tường minh (Explicit Feedback): ",
        "Người dùng chủ động biểu thị mức độ yêu thích thông qua thang điểm số (ví dụ thang 0.5–5.0 sao trong bộ dữ liệu MovieLens), lượt thích/không thích hoặc nhận xét văn bản. Ưu điểm là phản ánh trực tiếp thái độ tích cực lẫn tiêu cực, nhưng nhược điểm là tỷ lệ thu thập thấp vì đòi hỏi người dùng bỏ công sức thao tác.",
    )
    add_bullet(
        doc,
        "Phản hồi ngầm (Implicit Feedback): ",
        "Hệ thống tự động ghi nhận hành vi tự nhiên của người dùng như lượt xem (view), lưu trang (bookmark), thêm vào giỏ hàng (cart), tải tài liệu (download) hoặc mua hàng (purchase) [5]. Dữ liệu ngầm có khối lượng rất lớn nhưng thiếu vắng phản hồi tiêu cực rõ ràng và thường chứa nhiều nhiễu, đòi hỏi cơ chế gán trọng số tin cậy phù hợp.",
    )
    add_body(
        doc,
        "Dựa trên nguồn tri thức khai thác, các kỹ thuật gợi ý được phân thành ba hướng tiếp cận chính: (i) Lọc theo nội dung (Content-based Filtering); (ii) Lọc cộng tác (Collaborative Filtering – CF); và (iii) Hệ gợi ý lai (Hybrid Recommender System) kết hợp hai hướng trên nhằm tận dụng ưu điểm và bù đắp nhược điểm như khởi đầu nguội hay thưa thớt dữ liệu [6]. Thuật toán K-Nearest Neighbors (KNN) đóng vai trò nền tảng trong cả ba hướng tiếp cận này nhờ tính trực quan, dễ giải thích và không đòi hỏi quá trình huấn luyện tham số phức tạp.",
    )

    # --- 1.3.3 ---
    add_heading_h2(doc, "1.3.3. Lọc cộng tác: User-based KNN và Item-based KNN")
    add_body(
        doc,
        "Lọc cộng tác (Collaborative Filtering – CF) dựa trên giả thuyết cốt lõi rằng những người dùng có xu hướng đánh giá tương đồng trong quá khứ sẽ tiếp tục có sở thích gần nhau trong tương lai [2], [7]. Khác với lọc theo nội dung vốn phụ thuộc vào siêu dữ liệu (thể loại, từ khóa, thương hiệu), lọc cộng tác chỉ cần ma trận tương tác R kích thước |U| × |I| nên có khả năng phát hiện các mối liên hệ tiềm ẩn mang tính bất ngờ (serendipity).",
    )
    add_heading_h3(doc, "a) Lọc cộng tác dựa trên người dùng (User-based KNN)")
    add_body(
        doc,
        "Ý tưởng của User-based KNN là để dự đoán điểm đánh giá của người dùng mục tiêu u cho đối tượng i chưa xem, hệ thống tìm tập {{N_k_ui}} gồm k người dùng láng giềng có độ tương đồng cao nhất với u trong số những người đã từng đánh giá đối tượng i [7]. Độ tương đồng {{sim_uv}} giữa hai người dùng u và v thường được đo bằng hệ số tương quan Pearson (Pearson Correlation) hoặc Cosine trên tập đối tượng cùng đánh giá {{I_uv}} = {{I_u}} ∩ {{I_v}}:",
    )
    eq_1_2 = m_omath(
        m_sub(mr("sim", plain=True), mr("Pearson", plain=True)),
        m_paren(mr("u, v")),
        mr(" = "),
        m_frac(
            m_sum(
                [mr("j ∈ "), m_sub(mr("I"), mr("uv"))],
                [
                    m_paren([m_sub(mr("r"), mr("uj")), mr(" − "), m_sub(m_bar(mr("r")), mr("u"))]),
                    m_paren([m_sub(mr("r"), mr("vj")), mr(" − "), m_sub(m_bar(mr("r")), mr("v"))]),
                ],
            ),
            [
                m_sqrt(
                    m_sum(
                        [mr("j ∈ "), m_sub(mr("I"), mr("uv"))],
                        m_sup(m_paren([m_sub(mr("r"), mr("uj")), mr(" − "), m_sub(m_bar(mr("r")), mr("u"))]), mr("2")),
                    )
                ),
                mr(" · "),
                m_sqrt(
                    m_sum(
                        [mr("j ∈ "), m_sub(mr("I"), mr("uv"))],
                        m_sup(m_paren([m_sub(mr("r"), mr("vj")), mr(" − "), m_sub(m_bar(mr("r")), mr("v"))]), mr("2")),
                    )
                ),
            ],
        ),
    )
    add_omml_equation(doc, eq_1_2, "(1.2)")
    add_body(
        doc,
        "Trong thực tế, mỗi người dùng có thang chấm điểm chủ quan khác nhau: có người khó tính chỉ chấm trung bình 2.5 sao, trong khi người dễ tính thường chấm quanh 4.2 sao. Nếu lấy trung bình trực tiếp từ điểm thô {{r_vj}}, kết quả dự đoán sẽ bị lệch. Do đó, công thức chuẩn áp dụng kỹ thuật trừ trung bình (mean-centering) [2]:",
    )
    eq_1_3 = m_omath(
        m_sub(m_hat(mr("r")), mr("ui")),
        mr(" = "),
        m_sub(m_bar(mr("r")), mr("u")),
        mr(" + "),
        m_frac(
            m_sum(
                [mr("v ∈ "), m_sub(mr("N"), mr("k")), m_paren(mr("u; i"))],
                [
                    mr("sim", plain=True),
                    m_paren(mr("u, v")),
                    mr(" · "),
                    m_paren([m_sub(mr("r"), mr("vi")), mr(" − "), m_sub(m_bar(mr("r")), mr("v"))]),
                ],
            ),
            m_sum(
                [mr("v ∈ "), m_sub(mr("N"), mr("k")), m_paren(mr("u; i"))],
                m_paren([mr("sim", plain=True), m_paren(mr("u, v"))], "|", "|"),
            ),
        ),
    )
    add_omml_equation(doc, eq_1_3, "(1.3)")
    add_body(
        doc,
        "trong đó {{rbar_u}} và {{rbar_v}} lần lượt là điểm đánh giá trung bình của người dùng u và láng giềng v. Nhờ trừ đi {{rbar_v}}, phần tử ({{r_vi}} − {{rbar_v}}) chỉ phản ánh việc v đánh giá đối tượng i cao hơn hay thấp hơn mức bình thường của chính v.",
    )

    add_heading_h3(doc, "b) Lọc cộng tác dựa trên đối tượng (Item-based KNN)")
    add_body(
        doc,
        "Khi số lượng người dùng |U| lớn, việc tính tương đồng giữa các người dùng theo thời gian thực trở nên tốn kém và kém ổn định. Sarwar và cộng sự (2001) đề xuất Item-based KNN dựa trên độ tương đồng Adjusted Cosine giữa hai đối tượng i và j trên tập người dùng cùng đánh giá {{U_ij}} = {{U_i}} ∩ {{U_j}} [8]:",
    )
    eq_1_4 = m_omath(
        m_sub(mr("sim", plain=True), mr("AdjCos", plain=True)),
        m_paren(mr("i, j")),
        mr(" = "),
        m_frac(
            m_sum(
                [mr("u ∈ "), m_sub(mr("U"), mr("ij"))],
                [
                    m_paren([m_sub(mr("r"), mr("ui")), mr(" − "), m_sub(m_bar(mr("r")), mr("u"))]),
                    m_paren([m_sub(mr("r"), mr("uj")), mr(" − "), m_sub(m_bar(mr("r")), mr("u"))]),
                ],
            ),
            [
                m_sqrt(
                    m_sum(
                        [mr("u ∈ "), m_sub(mr("U"), mr("i"))],
                        m_sup(m_paren([m_sub(mr("r"), mr("ui")), mr(" − "), m_sub(m_bar(mr("r")), mr("u"))]), mr("2")),
                    )
                ),
                mr(" · "),
                m_sqrt(
                    m_sum(
                        [mr("u ∈ "), m_sub(mr("U"), mr("j"))],
                        m_sup(m_paren([m_sub(mr("r"), mr("uj")), mr(" − "), m_sub(m_bar(mr("r")), mr("u"))]), mr("2")),
                    )
                ),
            ],
        ),
    )
    add_omml_equation(doc, eq_1_4, "(1.4)")
    add_body(
        doc,
        "Từ tập k đối tượng tương đồng nhất với i mà người dùng u đã đánh giá, ký hiệu là {{N_k_iu}}, điểm dự đoán {{rhat_ui}} được tính theo công thức bình quân gia quyền có mean-centering theo đối tượng:",
    )
    eq_1_5 = m_omath(
        m_sub(m_hat(mr("r")), mr("ui")),
        mr(" = "),
        m_sub(m_bar(mr("r")), mr("i")),
        mr(" + "),
        m_frac(
            m_sum(
                [mr("j ∈ "), m_sub(mr("N"), mr("k")), m_paren(mr("i; u"))],
                [
                    mr("sim", plain=True),
                    m_paren(mr("i, j")),
                    mr(" · "),
                    m_paren([m_sub(mr("r"), mr("uj")), mr(" − "), m_sub(m_bar(mr("r")), mr("j"))]),
                ],
            ),
            m_sum(
                [mr("j ∈ "), m_sub(mr("N"), mr("k")), m_paren(mr("i; u"))],
                m_paren([mr("sim", plain=True), m_paren(mr("i, j"))], "|", "|"),
            ),
        ),
    )
    add_omml_equation(doc, eq_1_5, "(1.5)")
    add_body(
        doc,
        "Ưu điểm vượt trội của Item-based KNN là ma trận tương đồng |I| × |I| ổn định theo thời gian nên có thể tính trước (precompute) và lưu đệm (cache) dạng ma trận thưa ngoại tuyến, giảm độ trễ truy vấn trực tuyến xuống dưới 1 ms.",
    )
    add_table(
        doc,
        "Bảng 1.1. So sánh User-based KNN và Item-based KNN trong lọc cộng tác",
        ["Tiêu chí so sánh", "User-based KNN", "Item-based KNN"],
        [
            ["Đối tượng láng giềng", "Tìm k người dùng tương đồng với u", "Tìm k đối tượng tương đồng với i"],
            ["Độ phức tạp tính tương đồng", "{{O_U2I}} — rất lớn khi {{U_gt_I}}", "{{O_I2U}} — tối ưu hơn khi {{U_gt_I}}"],
            ["Tính ổn định & khả năng cache", "Thấp hơn do hồ sơ người dùng thay đổi nhanh", "Cao; dễ tính trước và cache ma trận item-item"],
            ["Khả năng giải thích", "Khó giải thích trực tiếp", "Rất trực quan: 'Vì bạn đã thích sản phẩm X'"],
            ["Phạm vi áp dụng trong đồ án", "Module gợi ý phim (so sánh với Item-based)", "Module gợi ý phim & nhánh warm-item của hàng mới"],
        ],
        [3.8, 6.2, 6.5],
    )

    add_heading_h3(doc, "c) Ví dụ minh họa tính tay trên ma trận 5 × 5")
    add_body(
        doc,
        "Xét ma trận đánh giá 5 người dùng (U_{1}–U_{5}) và 5 bộ phim (M_{1}–M_{5}) với thang điểm 1–5. Cần dự đoán điểm của U_{1} cho phim M_{5} bằng User-based KNN (k = 2, độ đo Pearson):",
    )
    add_table(
        doc,
        "Bảng 1.2. Ma trận đánh giá minh họa 5 × 5 cho bài toán dự đoán {{r_U1M5}}",
        ["Người dùng \\ Phim", "M_{1}", "M_{2}", "M_{3}", "M_{4}", "M_{5}", "Trung bình {{rbar_u}}"],
        [
            ["U_{1} (mục tiêu)", "5", "3", "4", "–", "?", "4.00"],
            ["U_{2}", "5", "3", "4", "2", "5", "3.80"],
            ["U_{3}", "1", "5", "2", "4", "2", "2.80"],
            ["U_{4}", "4", "2", "3", "–", "4", "3.25"],
            ["U_{5}", "2", "4", "1", "5", "1", "2.60"],
        ],
        [3.3, 1.5, 1.5, 1.5, 1.5, 1.5, 2.7],
    )
    add_body(
        doc,
        "Trên tập phim cùng đánh giá {M_{1}, M_{2}, M_{3}}, tính độ tương đồng Pearson cho {{sim_Pearson_U1U4}} = +1.000 và {{sim_Pearson_U1U2}} ≈ +0.982 (trong khi U_{3}, U_{5} tương quan âm). Áp dụng công thức (1.3) với k = 2 láng giềng U_{4}, U_{2}: {{rhat_U1M5}} = 4.00 + [1.000×(4 − 3.25) + 0.982×(5 − 3.80)] / (1.000 + 0.982) ≈ 4.97.",
    )

    # --- 1.3.5 ---
    add_heading_h2(doc, "1.3.5. Thách thức của hệ gợi ý: Cold-start, Sparsity và Scalability")
    add_body(
        doc,
        "Khi triển khai hệ gợi ý KNN trong môi trường thực tế, hệ thống phải giải quyết ba thách thức kinh điển ảnh hưởng trực tiếp tới chất lượng gợi ý và hiệu năng phục vụ qua mạng [1], [6], [9].",
    )
    add_heading_h3(doc, "a) Vấn đề khởi đầu nguội (Cold-Start Problem)")
    add_body(
        doc,
        "Cold-start xảy ra khi hệ thống thiếu dữ liệu tương tác lịch sử, gồm 3 kịch bản: Người dùng mới (New User), Đối tượng mới (New Item) và Hệ thống mới (New System) [9]. Trong bài toán gợi ý hàng mới, một sản phẩm vừa lên sàn có 0 tương tác sẽ có vector cột toàn số 0 khiến {{sim_AdjCos_ij}} = 0 với mọi sản phẩm khác. Hướng khắc phục trong đồ án là sử dụng Hybrid Switching kết hợp Content-based KNN để tìm k sản phẩm cũ tương đồng nhất về đặc trưng nội dung, sau đó chuyển sang Item-CF khi sản phẩm tích lũy đủ ngưỡng tương tác.",
    )
    add_heading_h3(doc, "b) Vấn đề thưa thớt dữ liệu (Data Sparsity)")
    add_body(
        doc,
        f"Ma trận tương tác thực tế có tỷ lệ ô trống rất cao: bộ dữ liệu MovieLens ml-latest-small gồm {ml_data['n_users']} người dùng và {ml_data['n_items_total']:,} bộ phim nhưng chỉ có {ml_data['n_ratings']:,} lượt đánh giá, tương ứng độ thưa {ml_data['sparsity_total_pct']:.2f}%; tập Sản phẩm và Tài liệu mô phỏng theo phân phối Zipf có độ thưa lần lượt là {prod_data['sparsity_pct']:.2f}% và {doc_data['sparsity_pct']:.2f}%. Độ thưa cao khiến cặp giao {{I_uv}} hoặc {{U_ij}} quá nhỏ làm tương đồng Pearson/Cosine dễ bị nhiễu. Đồ án khắc phục bằng cách: (i) lọc ngưỡng tối thiểu 5 tương tác; (ii) áp dụng hệ số suy giảm tin cậy (significance shrinkage) theo số phần tử chung [7]; và (iii) giảm chiều bằng TruncatedSVD [5].",
    )
    add_heading_h3(doc, "c) Vấn đề khả năng mở rộng (Scalability)")
    add_body(
        doc,
        "Do KNN là thuật toán học lười (lazy learning), chi phí tính toán toàn cặp tăng bậc hai theo {{O_U2I}} hoặc {{O_I2U}} [8], [10]. Để giữ độ trễ API Web dưới ngưỡng 3 giây (mục tiêu < 200 ms), đồ án kết hợp cache ma trận thưa CSR item-item tiền tính toán ngoại tuyến, tính toán vector hóa bằng NumPy/SciPy và giảm chiều TruncatedSVD (100 chiều) đối với không gian từ vựng lớn [10].",
    )

    # --- 1.3.6 ---
    add_heading_h2(doc, "1.3.6. Các độ đo đánh giá hệ gợi ý")
    add_body(
        doc,
        "Khung đánh giá src/evaluate.py của đồ án tích hợp ba nhóm độ đo chuẩn mực nhằm đo lường toàn diện cả sai số điểm dự đoán, chất lượng xếp hạng Top-K và tính đa dạng của hệ thống [11], [12].",
    )
    add_heading_h3(doc, "a) Nhóm độ đo sai số dự đoán điểm: MAE và RMSE")
    eq_1_6 = m_omath(
        mr("MAE", plain=True),
        mr(" = "),
        m_frac(mr("1"), m_paren(mr("T"), "|", "|")),
        mr(" · "),
        m_sum(mr("(u,i) ∈ T"), m_paren([m_sub(mr("r"), mr("ui")), mr(" − "), m_sub(m_hat(mr("r")), mr("ui"))], "|", "|")),
    )
    add_omml_equation(doc, eq_1_6, "(1.6)")
    eq_1_7 = m_omath(
        mr("RMSE", plain=True),
        mr(" = "),
        m_sqrt(
            [
                m_frac(mr("1"), m_paren(mr("T"), "|", "|")),
                mr(" · "),
                m_sum(mr("(u,i) ∈ T"), m_sup(m_paren([m_sub(mr("r"), mr("ui")), mr(" − "), m_sub(m_hat(mr("r")), mr("ui"))]), mr("2"))),
            ]
        ),
    )
    add_omml_equation(doc, eq_1_7, "(1.7)")
    add_body(
        doc,
        "Do bình phương sai số trước khi lấy trung bình, RMSE phạt nặng hơn đối với các sai lệch lớn (outliers) so với MAE [11]. Trong kế hoạch đồ án, ngưỡng kiểm soát rủi ro chất lượng được đặt là RMSE < 1.1.",
    )

    add_heading_h3(doc, "b) Nhóm độ đo xếp hạng Top-K: Precision@K, Recall@K và NDCG@K")
    eq_1_8 = m_omath(
        mr("Precision@K", plain=True),
        m_paren(mr("u")),
        mr(" = "),
        m_frac(m_paren([m_sub(mr("R"), mr("K")), m_paren(mr("u")), mr(" ∩ "), mr("Rel", plain=True), m_paren(mr("u"))], "|", "|"), mr("K")),
    )
    add_omml_equation(doc, eq_1_8, "(1.8)")
    eq_1_9 = m_omath(
        mr("Recall@K", plain=True),
        m_paren(mr("u")),
        mr(" = "),
        m_frac(
            m_paren([m_sub(mr("R"), mr("K")), m_paren(mr("u")), mr(" ∩ "), mr("Rel", plain=True), m_paren(mr("u"))], "|", "|"),
            m_paren([mr("Rel", plain=True), m_paren(mr("u"))], "|", "|"),
        ),
    )
    add_omml_equation(doc, eq_1_9, "(1.9)")
    eq_1_10 = m_omath(
        mr("DCG@K", plain=True),
        m_paren(mr("u")),
        mr(" = "),
        m_sum(
            mr("p=1"),
            m_frac(m_sub(mr("rel", plain=True), mr("p")), [m_sub(mr("log", plain=True), mr("2")), m_paren(mr("p + 1"))]),
            sup=mr("K"),
        ),
        mr(" ,    "),
        mr("NDCG@K", plain=True),
        m_paren(mr("u")),
        mr(" = "),
        m_frac([mr("DCG@K", plain=True), m_paren(mr("u"))], [mr("IDCG@K", plain=True), m_paren(mr("u"))]),
    )
    add_omml_equation(doc, eq_1_10, "(1.10)")
    add_body(
        doc,
        "trong đó {{R_K_u}} là danh sách Top-K gợi ý, {{Rel_u}} là tập đối tượng phù hợp thực tế, {{rel_p}} ∈ {0, 1} là nhãn phù hợp ở vị trí p và {{IDCG_K}}(u) là giá trị DCG lý tưởng [12].",
    )

    add_heading_h3(doc, "c) Nhóm độ đo bao phủ và đa dạng: Coverage@K, Diversity@K và Latency")
    add_body(
        doc,
        "Để tránh thiên lệch phổ biến (chỉ gợi ý vài sản phẩm bán chạy), hệ thống đo thêm Độ bao phủ danh mục (Catalog Coverage@K) và Độ đa dạng nội danh sách (Intra-List Diversity@K = 1 trừ độ tương đồng Cosine trung bình giữa các cặp đối tượng trong Top-K), cùng thời gian phản hồi trung bình trên mỗi truy vấn (Latency) [11], [15].",
    )
    add_table(
        doc,
        "Bảng 1.3. Tổng hợp các độ đo đánh giá cài đặt trong src/evaluate.py",
        ["Độ đo", "Loại dữ liệu", "Mục tiêu tối ưu", "Miền áp dụng trong đồ án"],
        [
            ["RMSE, MAE", "Explicit rating", "Càng nhỏ càng tốt (RMSE < 1.1)", "Phim (CF), Hàng mới (Hybrid)"],
            ["Precision@K, Recall@K", "Explicit / Implicit", "Càng lớn càng tốt (0 → 1)", "Cả 3 bài toán (Top-10)"],
            ["NDCG@K", "Ranked Top-K", "Càng lớn càng tốt (0 → 1)", "Cả 3 bài toán (xếp hạng ưu tiên đầu danh sách)"],
            ["Coverage@K, Diversity@K", "Catalog / List", "Cân bằng chính xác & khám phá đuôi dài", "So sánh KNN với baseline Most-Popular"],
            ["Latency (ms)", "Hệ thống mạng", "< 3.000 ms (mục tiêu thực tế < 10 ms)", "Truy vấn trực tuyến & FastAPI"],
        ],
        [3.8, 3.0, 4.5, 5.2],
    )

    # =========================================================================
    # CHƯƠNG 2 (MỤC 2.3 VÀ MỤC 2.6 DO HÙNG BIÊN SOẠN)
    # =========================================================================
    add_major_title(
        doc,
        "CHƯƠNG 2. XÂY DỰNG ỨNG DỤNG\n(CÁC MỤC 2.3 VÀ 2.6 DO HÙNG BIÊN SOẠN)",
        page_break_before=True,
    )

    # --- 2.3 ---
    add_heading_h2(doc, "2.3. Module gợi ý hàng mới (Content-based + Hybrid, giải quyết cold-start)")

    add_heading_h3(doc, "2.3.1. Bài toán hàng mới và kiến trúc module src/rec_newitem.py")
    add_body(
        doc,
        "Trong thương mại điện tử, hàng mới nhập kho (new items) thường có 0 hoặc chỉ 1–2 lượt tương tác ban đầu. Nếu áp dụng trực tiếp Lọc cộng tác (Collaborative Filtering), các sản phẩm này rơi vào trạng thái bị cô lập hoàn toàn vì ma trận đồng đánh giá trống. Module src/rec_newitem.py (lớp NewItemRecommender) được thiết kế để giải quyết đồng thời hai bài toán nghiệp vụ thực tế: (1) tìm Top-N khách hàng tiềm năng nhất để quảng bá khi có sản phẩm mới ra mắt (chiều Item → Users); và (2) gợi ý Top-N sản phẩm cá nhân hóa cho từng người dùng thông qua cơ chế Hybrid Switching tự động chuyển đổi giữa Content-based KNN và Item-based CF theo ngưỡng tương tác.",
    )
    add_body(
        doc,
        "Kiến trúc của NewItemRecommender được thiết kế theo hướng tách rời rõ ràng giữa lớp biểu diễn đặc trưng nội dung, lớp tính độ tương đồng KNN (hỗ trợ tự động import nhân dùng chung knn_core của nhóm trưởng nếu có, đồng thời có bộ tính Cosine/Top-K vector hóa dự phòng độc lập) và lớp ra quyết định lai. Thiết kế này đảm bảo module luôn chạy độc lập qua CLI đạt mốc M3 và dễ dàng tích hợp vào FastAPI ở Tuần 4.",
    )

    add_heading_h3(doc, "2.3.2. Biểu diễn vector đặc trưng sản phẩm")
    add_body(
        doc,
        "Mỗi sản phẩm i trong bảng products_clean.csv được mã hóa thành một vector đặc trưng số thực {{v_i}} bằng cách ghép nối 5 khối thuộc tính có trọng số cân bằng miền (tránh việc khối văn bản nhiều chiều lấn át thuộc tính phân loại quan trọng như danh mục):",
    )
    add_bullet(
        doc,
        "Danh mục sản phẩm (One-hot Category, trọng số 2.0): ",
        "Mã hóa 8 nhóm hàng (Laptop, Điện thoại, Tai nghe, Bàn phím, Chuột máy tính, Màn hình, Sách công nghệ, Phụ kiện) với trọng số cao nhất để đảm bảo các láng giềng ưu tiên cùng chủng loại công năng.",
    )
    add_bullet(
        doc,
        "Thương hiệu (One-hot Brand, trọng số 1.0): ",
        "Phản ánh phân khúc chất lượng và hệ sinh thái thương hiệu quen thuộc của người dùng (Apple, Dell, Logitech, Sony, Keychron,…).",
    )
    add_bullet(
        doc,
        "Từ khóa mô tả (Multi-hot IDF Tags, trọng số 1.2): ",
        "Mỗi từ khóa đặc trưng (ví dụ: bluetooth, chong-on-anc, 4k-uhd, hot-swap) được gán trọng số tỷ lệ nghịch tần suất tài liệu IDF = log((1 + N)/(1 + df_{t})) + 1 để nhấn mạnh đặc tính phân biệt hiếm gặp.",
    )
    add_bullet(
        doc,
        "Giá bán và Năm phát hành chuẩn hóa (trọng số 0.8 và 0.4): ",
        "Đưa giá bán VNĐ và năm ra mắt về đoạn [0, 1] bằng phép chuẩn hóa Min-Max nhằm phân biệt phân khúc giá rẻ – tầm trung – cao cấp.",
    )

    # Công thức (2.1): Vector chuẩn hóa L2 và Cosine content similarity
    eq_2_1 = m_omath(
        m_sub(mr("sim", plain=True), mr("content", plain=True)),
        m_paren(mr("i, j")),
        mr(" = "),
        m_frac(
            [m_sub(mr("v"), mr("i")), mr(" · "), m_sub(mr("v"), mr("j"))],
            [m_paren(m_sub(mr("v"), mr("i")), "‖", "‖"), mr(" · "), m_paren(m_sub(mr("v"), mr("j")), "‖", "‖")],
        ),
    )
    add_omml_equation(doc, eq_2_1, "(2.1)")

    add_body(
        doc,
        "Sau khi ghép nối, toàn bộ ma trận đặc trưng được chuẩn hóa L2 theo từng hàng, giúp phép tính độ tương đồng Cosine giữa mọi cặp sản phẩm (2.1) rút gọn thành một phép nhân ma trận duy nhất có tốc độ tính toán dưới 10 ms cho 500 sản phẩm.",
    )

    add_heading_h3(doc, "2.3.3. Thuật toán suy diễn khách hàng tiềm năng (Item-to-User Cold-Start)")
    add_body(
        doc,
        "Khi doanh nghiệp tung ra sản phẩm mới i* (có 0 tương tác), thuật toán thực hiện qua 3 bước: (1) Dùng độ đo (2.1) tìm tập {{N_k_i}} gồm k sản phẩm cũ (warm items, có ≥ 5 tương tác) giống i* nhất; (2) Duyệt tất cả người dùng u đã đánh giá tích cực (r_{u,j} ≥ 3.5) trên các láng giềng j ∈ {{N_k_i}}; và (3) Tổng hợp điểm tiềm năng của khách hàng u bằng tổng tích tương đồng và điểm đánh giá có chuẩn hóa căn bậc hai tổng trọng số láng giềng nhằm thưởng cho người dùng trùng khớp trên nhiều sản phẩm tương đồng:",
    )
    eq_2_2 = m_omath(
        mr("Score", plain=True),
        m_paren([mr("u | "), m_sup(mr("i"), mr("*"))]),
        mr(" = "),
        m_frac(
            m_sum(
                [mr("j ∈ "), m_sub(mr("N"), mr("k")), m_paren(m_sup(mr("i"), mr("*")))],
                [m_sub(mr("sim", plain=True), mr("content", plain=True)), m_paren([m_sup(mr("i"), mr("*")), mr(", j")]), mr(" · "), m_sub(mr("r"), mr("uj"))],
            ),
            m_sqrt(
                m_sum(
                    [mr("j ∈ "), m_sub(mr("N"), mr("k")), m_paren(m_sup(mr("i"), mr("*")))],
                    [m_sub(mr("sim", plain=True), mr("content", plain=True)), m_paren([m_sup(mr("i"), mr("*")), mr(", j")])],
                )
            ),
        ),
    )
    add_omml_equation(doc, eq_2_2, "(2.2)")

    add_heading_h3(doc, "2.3.4. Cơ chế chuyển đổi lai (Hybrid Switching)")
    add_body(
        doc,
        "Đối với bài toán gợi ý sản phẩm cho người dùng u, hệ thống kiểm tra số lượng tương tác hiện có {{n_i}} của sản phẩm ứng viên i so với ngưỡng lạnh {{T_cold}} = 5 [6]:",
    )
    eq_2_3 = m_omath(
        m_sub(m_hat(mr("r")), mr("ui")),
        mr(" = "),
        m_paren(
            [
                mr("ContentKNN(u, i)   nếu "),
                m_sub(mr("n"), mr("i")),
                mr(" < "),
                m_sub(mr("T"), mr("cold", plain=True)),
                mr(" ;    ItemCF(u, i)   nếu "),
                m_sub(mr("n"), mr("i")),
                mr(" ≥ "),
                m_sub(mr("T"), mr("cold", plain=True)),
            ],
            "{",
            "",
        ),
    )
    add_omml_equation(doc, eq_2_3, "(2.3)")
    add_body(
        doc,
        "Nhờ cơ chế Hybrid Switching (2.3), hàng mới ({{n_i}} < 5) vẫn nhận được điểm dự đoán chính xác dựa trên tương đồng nội dung với các sản phẩm người dùng u đã yêu thích, kèm câu giải thích trực quan ('Hàng mới tương đồng ...'). Khi hàng mới tích lũy đủ ≥ 5 tương tác, mô hình tự động chuyển sang nhánh Item-CF có mean-centering (1.5); nếu một sản phẩm ấm tình cờ không có giao tập đánh giá với lịch sử của riêng u, hệ thống còn trang bị tầng fallback mượt về Content-KNN.",
    )

    add_heading_h3(doc, "2.3.5. Kết quả chạy CLI Top-10 và kiểm thử trường hợp biên")
    add_body(
        doc,
        "Module đã hỗ trợ đầy đủ 3 chế độ CLI (--mode recommend_users, recommend_items, evaluate) và vượt qua 10/10 bài kiểm thử đơn vị + kiểm thử biên (Tuần 4): xử lý an toàn người dùng mới chưa có lịch sử (trả về fallback_global_mean = 3.5), sản phẩm mới 0 tương tác, ma trận tương tác rỗng hoàn toàn, và kịch bản seed dữ liệu SQLite (experiments/seed_data.py) nạp đầy đủ 1.363 users, 9.742 phim, 100.836 movie_ratings, 500 sản phẩm và 400 tài liệu vào CSDL.",
    )
    add_code_block(
        doc,
        [
            "$ python -m src.rec_newitem --mode recommend_users --item-id 461 --top-k 10",
            "=== TOP-10 KHÁCH HÀNG TIỀM NĂNG CHO HÀNG MỚI #461: Chuot may tinh Pulsar Model-461 ===",
            " 1. User #237 | score=9.2538 | Thich SP tuong dong 'Chuot may tinh Corsair Model-069' (cos_sim=0.680)",
            " 2. User #213 | score=8.7149 | Thich SP tuong dong 'Chuot may tinh Logitech Model-077' (cos_sim=0.730)",
            " 3. User #366 | score=7.8667 | Thich SP tuong dong 'Chuot may tinh Razer Model-149' (cos_sim=0.639)",
            "$ python -m src.rec_newitem --mode recommend_items --user-id 1 --top-k 10 --new-only",
            " 1. [#498] Dien thoai Vivo Model-498 | score=4.6328 | content_knn_cold_start | cos_sim=0.674",
            " 2. [#458] Dien thoai Samsung Model-458 | score=4.5824 | content_knn_cold_start | cos_sim=0.852",
        ],
    )

    # --- 2.6 ---
    add_heading_h2(doc, "2.6. Thực nghiệm & đánh giá kết quả")

    add_heading_h3(doc, "2.6.1. Thiết lập môi trường, dữ liệu và kịch bản thực nghiệm")
    add_body(
        doc,
        "Toàn bộ thực nghiệm được tự động hóa và tái lập hoàn toàn thông qua kịch bản experiments/run_experiments.py trên môi trường Python 3.13 (NumPy, SciPy, Pandas, Matplotlib). Trên miền gợi ý phim MovieLens ml-latest-small, sau khi lọc các bộ phim có ít nhất 5 lượt đánh giá (tương đồng bước tiền xử lý của hệ thống), tập dữ liệu đánh giá gồm "
        f"{ml_exp['n_filtered_users']} người dùng và {ml_exp['n_filtered_items']:,} bộ phim, được chia theo từng người dùng theo tỷ lệ 80% huấn luyện ({ml_exp['n_train']:,} ratings) / 20% kiểm thử ({ml_exp['n_test']:,} ratings), lấy các phim có điểm ≥ 3.5 sao làm nhãn phù hợp cho xếp hạng Top-10.",
    )
    add_body(
        doc,
        f"Trên miền hàng mới (Cold-Start), hệ thống ẩn toàn bộ tương tác của {ni_exp['holdout_items']} sản phẩm ấm (tổng cộng {ni_exp['test_interactions']} tương tác kiểm thử) để mô phỏng chính xác tình huống sản phẩm mới ra mắt có 0 tương tác. Trên miền tài liệu tải về ({doc_exp['n_docs']} tài liệu, {doc_exp['tfidf_features']:,} đặc trưng TF-IDF 1–2 gram), dữ liệu phản hồi ngầm được trọng số hóa theo log(1 + weight) với weight ∈ {{1, 2, 3}} tương ứng hành vi view, bookmark và download.",
    )
    add_figure(
        doc,
        FIG_DIR / "fig1_data_distributions.png",
        "Hình 2.1. Phân bố mức điểm đánh giá trên MovieLens ml-latest-small (trái) và phân phối đuôi dài Zipf của tương tác sản phẩm (phải).",
    )

    add_heading_h3(doc, "2.6.2. Ảnh hưởng của siêu tham số số láng giềng k ∈ {1, 3, …, 51}")
    add_body(
        doc,
        "Nhằm xác định vùng giá trị k tối ưu, thực nghiệm tiến hành quét 26 giá trị k lẻ liên tiếp từ 1 đến 51 trên cả hai biến thể User-based KNN (Pearson) và Item-based KNN (Adjusted-Cosine). Kết quả tóm tắt tại Bảng 2.1 và trực quan hóa ở Hình 2.2 – Hình 2.3.",
    )
    add_figure(
        doc,
        FIG_DIR / "fig2_k_sweep_rmse_mae.png",
        "Hình 2.2. Biến thiên sai số RMSE và MAE theo k ∈ [1, 51] trên tập dữ liệu MovieLens.",
    )
    add_figure(
        doc,
        FIG_DIR / "fig3_k_sweep_ranking.png",
        "Hình 2.3. Biến thiên Precision@10, Recall@10 và NDCG@10 theo k ∈ [1, 51] trên MovieLens.",
    )

    k_map = {r["k"]: r for r in ml_exp["k_sweep"]}
    ni_map = {r["k"]: r for r in ni_exp["k_sweep"]}
    t3_rows = []
    for k_val in [1, 5, 11, 15, 21, 31, 41, 51]:
        r = k_map[k_val]
        n = ni_map[k_val]
        t3_rows.append(
            [
                str(k_val),
                f"{r['user_rmse']:.4f}",
                f"{r['user_ndcg10']:.4f}",
                f"{r['item_rmse']:.4f}",
                f"{r['item_ndcg10']:.4f}",
                f"{n['RMSE']:.4f}",
                f"{n['Precision@10']:.4f}",
                f"{n['NDCG@10']:.4f}",
            ]
        )
    add_table(
        doc,
        "Bảng 2.1. Tổng hợp kết quả quét tham số k tại các mốc tiêu biểu (từ k = 1 đến 51)",
        ["k", "User-KNN RMSE", "User-KNN NDCG@10", "Item-KNN RMSE", "Item-KNN NDCG@10", "Hàng mới RMSE", "Hàng mới P@10", "Hàng mới NDCG@10"],
        t3_rows,
        [1.1, 2.2, 2.3, 2.2, 2.3, 2.1, 2.1, 2.2],
        font_size=Pt(10.5),
    )

    add_body(
        doc,
        "Từ Hình 2.2 và Bảng 2.1 rút ra hai quy luật quan trọng: (1) Tại k = 1, mô hình bị quá khớp cục bộ theo một láng giềng nhiễu nên RMSE vượt ngưỡng 1.13; khi tăng k từ 1 lên 15–21, RMSE giảm mạnh gần 25% xuống ~0.855–0.857 và MAE xuống ~0.653, thấp hơn nhiều so với ngưỡng rủi ro 1.1; (2) Với k > 21, sai số dự đoán gần như bão hòa (Item-KNN giảm nhẹ tới 0.848 ở k = 51 nhưng tiêu tốn gấp đôi số phép cộng), còn chất lượng xếp hạng của User-KNN đạt vùng đỉnh quanh k = 21–39 (NDCG@10 ≈ 0.208–0.219). Do đó, k = 21 là điểm cân bằng tốt nhất giữa độ chính xác và chi phí tính toán cho MovieLens.",
    )

    add_heading_h3(doc, "2.6.3. So sánh độ đo tương đồng (Cosine, Pearson, Adjusted-Cosine) và User vs. Item KNN")
    add_body(
        doc,
        "Tại k = 21, thực nghiệm đối chiếu trực tiếp 3 độ đo tương đồng kinh điển trên cả hai kiến trúc User-based KNN và Item-based KNN. Để hạn chế nhiễu cặp giao nhỏ, hệ thống áp dụng hiệu chỉnh suy giảm tin cậy theo số phần tử đồng đánh giá (significance shrinkage) cho bài toán xếp hạng Top-10.",
    )
    add_figure(
        doc,
        FIG_DIR / "fig4_similarity_comparison.png",
        "Hình 2.4. So sánh RMSE (trái) và NDCG@10 (phải) giữa Cosine, Pearson và Adjusted-Cosine tại k = 21.",
    )

    t1_rows = []
    for r in ml_exp["similarity_comparison"]:
        t1_rows.append(
            [
                r["Architecture"],
                r["Similarity"],
                f"{r['RMSE']:.4f}",
                f"{r['MAE']:.4f}",
                f"{r['Precision@10']:.4f}",
                f"{r['Recall@10']:.4f}",
                f"{r['NDCG@10']:.4f}",
                f"{r['Coverage@10']:.4f}",
                f"{r['Diversity@10']:.4f}",
            ]
        )
    add_table(
        doc,
        "Bảng 2.2. Kết quả so sánh các độ đo tương đồng và hai kiến trúc KNN trên MovieLens (k = 21)",
        ["Kiến trúc", "Độ đo", "RMSE", "MAE", "P@10", "R@10", "NDCG@10", "Cov@10", "Div@10"],
        t1_rows,
        [2.7, 2.4, 1.5, 1.5, 1.6, 1.6, 1.8, 1.7, 1.7],
        font_size=Pt(10.0),
    )

    add_body(
        doc,
        "Kết quả từ Bảng 2.2 và Hình 2.4 cho thấy một phát hiện thực nghiệm rất đáng chú ý: ở bài toán dự đoán điểm tuyệt đối (RMSE), Item-based Cosine đạt 0.8307 và Item-based Adjusted-Cosine đạt 0.8551 (tốt hơn Pearson là 0.8682 và User-based Adjusted-Cosine là 0.8831), khẳng định việc khử thiên lệch chấm điểm từng người dùng rất hiệu quả cho Item-CF. Trong khi đó, ở bài toán xếp hạng Top-10, độ đo Cosine đạt NDCG@10 cao nhất (0.2900 ở Item-KNN và 0.2655 ở User-KNN) vì phép nhân chuẩn hóa Cosine bảo toàn cường độ đồng xuất hiện dương và ưu tiên các ứng viên có nhiều bằng chứng ủng hộ đồng thời; ngược lại, Pearson và Adjusted-Cosine ở Item-KNN tuy có NDCG@10 thấp hơn (0.095–0.128) nhưng lại mở rộng độ bao phủ danh mục lên rất cao (Coverage@10 đạt 24.7%–34.1%) và độ đa dạng đạt 0.76–0.81.",
    )

    add_heading_h3(doc, "2.6.4. So sánh với Baseline Random, Most-Popular và phân tích Coverage / Diversity")
    add_body(
        doc,
        "Nhằm chứng minh tính hiệu quả thực chất của thuật toán KNN, các mô hình tốt nhất trên cả 3 bài toán được đặt cạnh hai mô hình cơ sở (baselines) là Random (gợi ý ngẫu nhiên) và Most-Popular (gợi ý các đối tượng phổ biến nhất toàn hệ thống).",
    )
    add_figure(
        doc,
        FIG_DIR / "fig5_baseline_comparison.png",
        "Hình 2.5. So sánh hiệu năng xếp hạng NDCG@10 giữa mô hình KNN đề xuất với Random và Most-Popular trên 3 miền.",
    )
    add_figure(
        doc,
        FIG_DIR / "fig6_coverage_diversity.png",
        "Hình 2.6. Đánh giá Độ bao phủ (Coverage@10) và Độ đa dạng (Diversity@10) giữa các mô hình.",
    )

    best_u = max(ml_exp["k_sweep"], key=lambda r: r["user_ndcg10"])
    best_i_adj = max(ml_exp["k_sweep"], key=lambda r: r["item_ndcg10"])
    best_i_cos = next(r for r in ml_exp["similarity_comparison"] if r["Architecture"] == "Item-based KNN" and r["Similarity"] == "Cosine")
    best_ni = max(ni_exp["k_sweep"], key=lambda r: r["NDCG@10"])

    def _fmt(val) -> str:
        return f"{val:.4f}" if isinstance(val, (int, float)) else str(val)

    t2_rows = [
        ["Phim", "Random Baseline", _fmt(ml_exp["baselines"]["Random"]["RMSE"]), _fmt(ml_exp["baselines"]["Random"]["MAE"]), _fmt(ml_exp["baselines"]["Random"]["Precision@10"]), _fmt(ml_exp["baselines"]["Random"]["NDCG@10"]), _fmt(ml_exp["baselines"]["Random"]["Coverage@10"]), _fmt(ml_exp["baselines"]["Random"]["Diversity@10"])],
        ["Phim", "Most-Popular Baseline", _fmt(ml_exp["baselines"]["Most-Popular"]["RMSE"]), _fmt(ml_exp["baselines"]["Most-Popular"]["MAE"]), _fmt(ml_exp["baselines"]["Most-Popular"]["Precision@10"]), _fmt(ml_exp["baselines"]["Most-Popular"]["NDCG@10"]), _fmt(ml_exp["baselines"]["Most-Popular"]["Coverage@10"]), _fmt(ml_exp["baselines"]["Most-Popular"]["Diversity@10"])],
        ["Phim", f"User-KNN (Pearson, k={best_u['k']})", _fmt(best_u["user_rmse"]), _fmt(best_u["user_mae"]), _fmt(best_u["user_p10"]), _fmt(best_u["user_ndcg10"]), _fmt(best_u["user_cov10"]), _fmt(best_u["user_div10"])],
        ["Phim", "Item-KNN (Cosine, k=21)", _fmt(best_i_cos["RMSE"]), _fmt(best_i_cos["MAE"]), _fmt(best_i_cos["Precision@10"]), _fmt(best_i_cos["NDCG@10"]), _fmt(best_i_cos["Coverage@10"]), _fmt(best_i_cos["Diversity@10"])],
        ["Hàng mới", "Random Baseline", _fmt(ni_exp["baselines"]["Random"]["RMSE"]), _fmt(ni_exp["baselines"]["Random"]["MAE"]), _fmt(ni_exp["baselines"]["Random"]["Precision@10"]), _fmt(ni_exp["baselines"]["Random"]["NDCG@10"]), _fmt(ni_exp["baselines"]["Random"]["Coverage@10"]), _fmt(ni_exp["baselines"]["Random"]["Diversity@10"])],
        ["Hàng mới", "Most-Popular Baseline", _fmt(ni_exp["baselines"]["Most-Popular"]["RMSE"]), _fmt(ni_exp["baselines"]["Most-Popular"]["MAE"]), _fmt(ni_exp["baselines"]["Most-Popular"]["Precision@10"]), _fmt(ni_exp["baselines"]["Most-Popular"]["NDCG@10"]), _fmt(ni_exp["baselines"]["Most-Popular"]["Coverage@10"]), _fmt(ni_exp["baselines"]["Most-Popular"]["Diversity@10"])],
        ["Hàng mới", f"Content-KNN Hybrid (k={best_ni['k']})", _fmt(best_ni["RMSE"]), _fmt(best_ni["MAE"]), _fmt(best_ni["Precision@10"]), _fmt(best_ni["NDCG@10"]), _fmt(best_ni["Coverage@10"]), _fmt(best_ni["Diversity@10"])],
        ["Tài liệu", "Random Baseline", "–", "–", _fmt(doc_exp["Random"]["Precision@10"]), _fmt(doc_exp["Random"]["NDCG@10"]), _fmt(doc_exp["Random"]["Coverage@10"]), _fmt(doc_exp["Random"]["Diversity@10"])],
        ["Tài liệu", "Most-Popular Baseline", "–", "–", _fmt(doc_exp["Most-Popular"]["Precision@10"]), _fmt(doc_exp["Most-Popular"]["NDCG@10"]), _fmt(doc_exp["Most-Popular"]["Coverage@10"]), _fmt(doc_exp["Most-Popular"]["Diversity@10"])],
        ["Tài liệu", "TF-IDF Cosine KNN", "–", "–", _fmt(doc_exp["TF-IDF Cosine KNN"]["Precision@10"]), _fmt(doc_exp["TF-IDF Cosine KNN"]["NDCG@10"]), _fmt(doc_exp["TF-IDF Cosine KNN"]["Coverage@10"]), _fmt(doc_exp["TF-IDF Cosine KNN"]["Diversity@10"])],
        ["Tài liệu", "TF-IDF + SVD(100) KNN", "–", "–", _fmt(doc_exp["TF-IDF + SVD(100) KNN"]["Precision@10"]), _fmt(doc_exp["TF-IDF + SVD(100) KNN"]["NDCG@10"]), _fmt(doc_exp["TF-IDF + SVD(100) KNN"]["Coverage@10"]), _fmt(doc_exp["TF-IDF + SVD(100) KNN"]["Diversity@10"])],
        ["Tài liệu", "Implicit-CF + TF-IDF Hybrid", "–", "–", _fmt(doc_exp["Implicit-CF + TF-IDF Hybrid KNN"]["Precision@10"]), _fmt(doc_exp["Implicit-CF + TF-IDF Hybrid KNN"]["NDCG@10"]), _fmt(doc_exp["Implicit-CF + TF-IDF Hybrid KNN"]["Coverage@10"]), _fmt(doc_exp["Implicit-CF + TF-IDF Hybrid KNN"]["Diversity@10"])],
    ]
    add_table(
        doc,
        "Bảng 2.3. So sánh toàn diện các mô hình KNN với Baseline Random và Most-Popular trên cả 3 miền",
        ["Miền", "Mô hình", "RMSE", "MAE", "P@10", "NDCG@10", "Cov@10", "Div@10"],
        t2_rows,
        [1.7, 4.3, 1.5, 1.5, 1.6, 2.0, 1.9, 2.0],
        font_size=Pt(9.5),
    )

    add_body(
        doc,
        "Phân tích Bảng 2.3 và Hình 2.5 – 2.6 làm rõ giá trị của KNN so với hai baseline: (1) Random có Coverage (81.7%–99.8%) và Diversity (~0.87–0.91) rất cao nhưng chất lượng gợi ý gần như bằng 0 (NDCG@10 chỉ 0.006–0.050); (2) Most-Popular đạt NDCG@10 khá cao trên dữ liệu lệch phổ biến Zipf (0.171 ở Phim và 0.360 ở Tài liệu) nhưng bị bệnh 'bong bóng phổ biến' nghiêm trọng khi Coverage@10 chỉ đạt vỏn vẹn 1.5% ở Phim và 5.75% ở Tài liệu; (3) Trong khi đó, Item-KNN (Cosine) vượt trội hoàn toàn cả về độ chính xác (NDCG@10 = 0.2900, cao hơn Most-Popular 70%) lẫn độ bao phủ (16.16% — gấp 10.7 lần Most-Popular). Ở miền Tài liệu, việc kết hợp phản hồi ngầm log(1 + weight) với TF-IDF SVD(100) giúp mô hình Hybrid đạt NDCG@10 = 0.3638 (vượt Most-Popular) đồng thời tăng độ bao phủ danh mục từ 5.75% lên tới 47.75% (gấp 8.3 lần).",
    )

    add_heading_h3(doc, "2.6.5. Đánh giá chuyên sâu bài toán Cold-Start Hàng mới (src/rec_newitem.py)")
    add_figure(
        doc,
        FIG_DIR / "fig7_cold_start_k_sweep.png",
        "Hình 2.7. Hiệu năng tìm khách hàng tiềm năng (trái) và sai số dự đoán (phải) trên tập kiểm thử Cold-Start Hàng mới theo k.",
    )
    add_body(
        doc,
        "Trên bài toán Hàng mới (0 tương tác lúc kiểm thử), baseline Most-Popular thất bại nặng nề (NDCG@10 chỉ đạt 0.0111, RMSE = 1.1604 vượt ngưỡng rủi ro) do danh sách khách hàng tích cực nhất không trùng khớp với phân khúc sản phẩm mới. Ngược lại, Content-KNN trong rec_newitem.py khai thác vector đặc trưng để bắc cầu qua các sản phẩm cũ tương đồng đã giúp NDCG@10 tăng vọt lên 0.1597 tại k = 37 (gấp 14.4 lần Most-Popular và 3.2 lần Random), đồng thời giảm RMSE xuống 0.8198 (MAE = 0.6023) và đạt Coverage 32.25%. Đặc biệt ngay từ k = 15, mô hình đã đạt hiệu năng ổn định với RMSE = 0.8201.",
    )

    add_heading_h3(doc, "2.6.6. Đánh giá tốc độ phản hồi (Latency) và khả năng mở rộng hệ thống")
    add_figure(
        doc,
        FIG_DIR / "fig8_latency_comparison.png",
        "Hình 2.8. So sánh độ trễ suy luận trung bình mỗi truy vấn (ms) của các module KNN.",
    )
    lat = ml_exp["latency"]
    add_body(
        doc,
        f"Kết quả đo độ trễ tại Hình 2.8 cho thấy mọi module đều đáp ứng dư dả ngưỡng yêu cầu dưới 3.000 ms cho API mạng: nhờ precompute ma trận tương đồng item-item dưới dạng thưa CSR (thời gian dựng ngoại tuyến {lat['item_sim_build_ms']:.1f} ms), thời gian truy vấn trực tuyến của Item-KNN Cached chỉ còn {lat['item_knn_cached_query_ms']:.3f} ms/user (nhanh hơn so với User-KNN tính tương đồng trực tiếp {lat['user_knn_query_ms']:.3f} ms/user). Module Hàng mới Content-KNN đạt {ni_exp['cold_query_ms']:.3f} ms/sản phẩm, và module Tài liệu sau khi giảm về 100 chiều bằng TruncatedSVD (dựng hết {doc_exp['svd_build_ms']:.1f} ms) đạt độ trễ truy vấn chỉ {doc_exp['TF-IDF + SVD(100) KNN']['Query_ms']:.3f} ms, sẵn sàng phục vụ đồng thời nhiều kết nối FastAPI.",
    )

    # =========================================================================
    # TÀI LIỆU THAM KHẢO (15 NGUỒN CHUẨN IEEE — TUẦN 6)
    # =========================================================================
    add_major_title(doc, "TÀI LIỆU THAM KHẢO", page_break_before=True)
    refs = [
        "[1] F. Ricci, L. Rokach, and B. Shapira, \"Recommender Systems: Introduction and Challenges,\" in Recommender Systems Handbook, 2nd ed., Boston, MA: Springer, 2015, pp. 1–34.",
        "[2] C. C. Aggarwal, Recommender Systems: The Textbook. Cham: Springer International Publishing, 2016.",
        "[3] I. MacKenzie, C. Meyer, and S. Noble, \"How retailers can keep up with consumers,\" McKinsey & Company, Oct. 2013.",
        "[4] C. A. Gomez-Uribe and N. Hunt, \"The Netflix Recommender System: Algorithms, Business Value, and Innovation,\" ACM Trans. Manag. Inf. Syst., vol. 6, no. 4, pp. 1–19, Jan. 2016.",
        "[5] Y. Hu, Y. Koren, and C. Volinsky, \"Collaborative Filtering for Implicit Feedback Datasets,\" in Proc. 8th IEEE Int. Conf. Data Mining (ICDM), Pisa, Italy, 2008, pp. 263–272.",
        "[6] R. Burke, \"Hybrid Recommender Systems: Survey and Experiments,\" User Model. User-Adapt. Interact., vol. 12, no. 4, pp. 331–370, Nov. 2002.",
        "[7] J. L. Herlocker, J. A. Konstan, A. Borchers, and J. Riedl, \"An Algorithmic Framework for Performing Collaborative Filtering,\" in Proc. 22nd Annu. Int. ACM SIGIR Conf., Berkeley, CA, 1999, pp. 230–237.",
        "[8] B. Sarwar, G. Karypis, J. Konstan, and J. Riedl, \"Item-Based Collaborative Filtering Recommendation Algorithms,\" in Proc. 10th Int. Conf. World Wide Web (WWW), Hong Kong, 2001, pp. 285–295.",
        "[9] A. I. Schein, A. Popescul, L. H. Ungar, and D. M. Pennock, \"Methods and Metrics for Cold-Start Recommendations,\" in Proc. 25th Annu. Int. ACM SIGIR Conf., Tampere, Finland, 2002, pp. 253–260.",
        "[10] T. Cover and P. Hart, \"Nearest neighbor pattern classification,\" IEEE Trans. Inf. Theory, vol. 13, no. 1, pp. 21–27, Jan. 1967.",
        "[11] J. L. Herlocker, J. A. Konstan, L. G. Terveen, and J. T. Riedl, \"Evaluating Collaborative Filtering Recommender Systems,\" ACM Trans. Inf. Syst., vol. 22, no. 1, pp. 5–53, Jan. 2004.",
        "[12] K. Järvelin and J. Kekäläinen, \"Cumulated Gain-Based Evaluation of IR Techniques,\" ACM Trans. Inf. Syst., vol. 20, no. 4, pp. 422–446, Oct. 2002.",
        "[13] F. M. Harper and J. A. Konstan, \"The MovieLens Datasets: History and Context,\" ACM Trans. Interact. Intell. Syst., vol. 5, no. 4, pp. 1–19, Dec. 2015.",
        "[14] M. J. Pazzani and D. Billsus, \"Content-Based Recommendation Systems,\" in The Adaptive Web, Lecture Notes in Computer Science, vol. 4321, Berlin: Springer, 2007, pp. 325–341.",
        "[15] M. Deshpande and G. Karypis, \"Item-Based Top-N Recommendation Algorithms,\" ACM Trans. Inf. Syst., vol. 22, no. 1, pp. 143–177, Jan. 2004.",
    ]
    for ref in refs:
        p = doc.add_paragraph()
        p.alignment = 3  # JUSTIFY
        pf = p.paragraph_format
        pf.left_indent = Pt(28.35)
        pf.first_line_indent = Pt(-28.35)
        pf.space_before = Pt(0)
        pf.space_after = Pt(5)
        pf.line_spacing = 1.35
        r = p.add_run(ref)
        set_run_font(r, size=Pt(13))

    # =========================================================================
    # PHỤ LỤC: LƯỢC ĐỒ CSDL & BỘ DỮ LIỆU (TUẦN 1–2 & TUẦN 4)
    # =========================================================================
    add_major_title(
        doc,
        "PHỤ LỤC KỸ THUẬT: DỮ LIỆU, LƯỢC ĐỒ CSDL SQLITE & KIỂM THỬ\n(SẢN PHẨM BÀN GIAO CHO NHÓM)",
        page_break_before=True,
    )
    add_heading_h2(doc, "A.1. Thống kê 3 bộ dữ liệu và lược đồ CSDL SQLite (docs/schema.sql)")
    add_table(
        doc,
        "Bảng A.1. Thống kê 3 bộ dữ liệu sau làm sạch & chuẩn hóa",
        ["Bộ dữ liệu", "Số User", "Số Item", "Số tương tác", "Độ thưa (%)", "Ghi chú"],
        [
            ["MovieLens ml-latest-small", f"{ml_data['n_users']:,}", f"{ml_data['n_items_total']:,}", f"{ml_data['n_ratings']:,}", f"{ml_data['sparsity_total_pct']:.2f}%", f"Rating 0.5–5.0, TB={ml_data['rating_mean']}"],
            ["Sản phẩm / Hàng mới (Zipf)", f"{prod_data['n_users']:,}", f"{prod_data['clean_product_rows']:,} ({prod_data['cold_start_new_items']} mới)", f"{prod_data['clean_interaction_rows']:,}", f"{prod_data['sparsity_pct']:.2f}%", "Giá đã chuẩn hóa Min-Max & Z-score"],
            ["Tài liệu download (Zipf)", f"{doc_data['n_users']:,}", f"{doc_data['clean_doc_rows']:,}", f"{doc_data['clean_interaction_rows']:,}", f"{doc_data['sparsity_pct']:.2f}%", "Implicit: download, bookmark, view"],
        ],
        [3.5, 1.8, 3.0, 2.5, 2.0, 3.7],
        font_size=Pt(10.5),
    )

    add_table(
        doc,
        "Bảng A.2. Lược đồ 8 bảng SQLite đã kiểm thử và nạp mẫu (data/sample_mmt.db)",
        ["Tên bảng", "Khóa & trường chính", "Số bản ghi đã seed"],
        [
            ["users", "user_id (PK), external_id, domain, username, segment", "1.363 (gồm 3 cold_start)"],
            ["movies", "movie_id (PK), title, genres, release_year", "9.742"],
            ["movie_ratings", "rating_id (PK), user_id (FK), movie_id (FK), rating, rated_at", "100.836"],
            ["products", "product_id (PK), name, category, brand, price_vnd, price_minmax, tags, is_new_item", "500 (60 hàng mới)"],
            ["product_interactions", "interaction_id (PK), user_id (FK), product_id (FK), interaction_type, rating", "10.477"],
            ["documents", "doc_id (PK), title, category, tags, abstract, file_type, file_size_mb", "400"],
            ["document_interactions", "interaction_id (PK), user_id (FK), doc_id (FK), action_type, weight", "7.456"],
            ["recommendation_logs", "log_id (PK), domain, query_mode, target_id, algorithm, top_k, result_ids, latency_ms", "2 mẫu ban đầu"],
        ],
        [3.4, 9.5, 3.6],
        font_size=Pt(10.5),
    )

    add_heading_h2(doc, "A.2. Danh sách tệp mã nguồn & kiểm thử của Hùng")
    add_bullet(doc, "src/evaluate.py: ", "Cài đặt RMSE, MAE, Precision@K, Recall@K, NDCG@K, Catalog Coverage@K và Intra-List Diversity@K.")
    add_bullet(doc, "src/rec_newitem.py: ", "Module gợi ý hàng mới Content-based + Hybrid Switching KNN kèm CLI Top-10.")
    add_bullet(doc, "docs/schema.sql & experiments/seed_data.py: ", "Lược đồ SQLite chuẩn hóa và script khởi tạo + nạp dữ liệu mẫu data/sample_mmt.db.")
    add_bullet(doc, "experiments/prepare_data.py & experiments/run_experiments.py: ", "Chuẩn bị, làm sạch dữ liệu và chạy toàn bộ bộ thực nghiệm Tuần 5 xuất 8 hình + 3 bảng.")
    add_bullet(doc, "tests/test_hung_modules.py & tests/test_integration_and_edges.py: ", "Bộ kiểm thử tự động kiểm chứng công thức tính tay, kiểm thử biên (user mới, item mới, ma trận rỗng) và seed SQLite.")

    OUT_DOCX.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT_DOCX)
    print(f"Saved complete report: {OUT_DOCX} ({OUT_DOCX.stat().st_size} bytes)")


if __name__ == "__main__":
    build_full_report()
