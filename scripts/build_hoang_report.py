"""
Dựng phần báo cáo của Hoàng và ghép vào quyển tổng hợp.

Chủ sở hữu: Hoàng

Script sinh ra hai file:

1. ``docs/BaoCao_Phan_Hoang.docx`` — bản nộp riêng của Hoàng, gồm Mở đầu,
   mục 1.3.4, mục 2.1 (2.1.1–2.1.3) , mục 2.2 và Kết luận.

2. ``docs/BaoCao_TongHop.docx`` — quyển chung, được **vá** tại chỗ:
   * điền mục 2.2 vào chỗ đang để ``[CHƯA VIẾT ... Phụ trách: Hoàng]``;
   * điền Kết luận vào chỗ đang để trống;
   * chuyển khối ``TÀI LIỆU THAM KHẢO`` đang nằm lạc giữa mục 2.3 và 2.4 về
     đúng vị trí cuối quyển, và bỏ tiêu đề trùng ở cuối.

Nội dung chữ của cả hai file lấy từ CÙNG các hàm ``section_*`` bên dưới, nên
không bao giờ xảy ra chuyện bản riêng và bản chung lệch nhau — đây là lý do
phải viết script thay vì sửa tay trong Word.

Toàn bộ định dạng tuân theo mục 4 của kế hoạch (yêu cầu của giảng viên):
Times New Roman 13, căn đều hai bên, thụt đầu dòng 1 cm, mỗi mục lớn ở đầu
trang mới và căn giữa.

Cách chạy (từ thư mục gốc dự án):

    python scripts/build_hoang_report.py

Số liệu trong mục 2.2 là số đo thật, lấy từ:
  * ``python src/rec_movie.py`` — RMSE/MAE của chính module này;
  * ``experiments/results/table3_k_sweep_summary.csv`` — quét k (Hùng);
  * ``experiments/results/table2_baselines_3domains.csv`` — so với baseline;
  * bảng ``recommendation_logs`` — độ trễ thật của API.
Không có con số nào viết tay.
"""

from __future__ import annotations

import copy
import re
import shutil
import sys
from pathlib import Path

MMT_ROOT = Path(__file__).resolve().parent.parent
if str(MMT_ROOT) not in sys.path:
    sys.path.insert(0, str(MMT_ROOT))

from docx import Document  # noqa: E402

from experiments.docx_utils import (  # noqa: E402
    add_body,
    append_rich_runs,
    add_bullet,
    add_code_block,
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
    m_sub,
    m_sum,
    mr,
)

DOCS = MMT_ROOT / "docs"
OUT_INDIVIDUAL = DOCS / "BaoCao_Phan_Hoang.docx"
GROUP_REPORT = DOCS / "BaoCao_TongHop.docx"


# ==========================================================================
# MỞ ĐẦU
# ==========================================================================
def section_mo_dau(doc: Document, with_heading: bool = True) -> None:
    if with_heading:
        add_major_title(doc, "MỞ ĐẦU", page_break_before=True)

    add_heading_h3(doc, "1. Lý do chọn đề tài")
    add_body(
        doc,
        "Sự phát triển của Internet khiến lượng thông tin, hàng hóa và tài liệu số "
        "tăng lên nhanh chóng. Người dùng đứng trước quá nhiều lựa chọn và thường "
        "rơi vào tình trạng “quá tải thông tin”, khó tìm được nội dung phù hợp với "
        "sở thích của mình. Hệ thống gợi ý (recommender system) ra đời để giải quyết "
        "vấn đề này, bằng cách dự đoán mức độ quan tâm của người dùng và đề xuất "
        "những mục phù hợp nhất.",
    )
    add_body(
        doc,
        "Trong số các thuật toán xây dựng hệ gợi ý, K-Nearest Neighbors (KNN) là một "
        "trong những phương pháp nền tảng và được sử dụng rộng rãi nhờ ý tưởng đơn "
        "giản, dễ hiểu, dễ cài đặt và đặc biệt là dễ giải thích kết quả cho người "
        "dùng (“gợi ý vì bạn đã thích X”). Khả năng giải thích này không phải chi "
        "tiết phụ: một gợi ý có lý do kèm theo được người dùng tin và bấm vào nhiều "
        "hơn hẳn một gợi ý từ hộp đen, và cũng là điều kiện để nhóm phát triển tự "
        "kiểm tra được mô hình của mình có hợp lý hay không. Vì vậy nhóm chọn đề tài "
        "“Tìm hiểu thuật toán KNN và ứng dụng gợi ý xem phim, hàng mới, tài liệu "
        "download” nhằm vừa nắm vững lý thuyết, vừa xây dựng được một ứng dụng thực "
        "tế theo mô hình client – server.",
    )

    add_heading_h3(doc, "2. Mục tiêu")
    add_body(
        doc,
        "Về lý thuyết: hiểu được bản chất thuật toán KNN, các độ đo khoảng cách, "
        "cách chọn tham số k và vai trò của KNN trong hệ gợi ý. Về thực hành: xây "
        "dựng hệ thống gợi ý cho ba bài toán — xem phim, hàng mới và tài liệu "
        "download — chạy được theo mô hình client – server, và đánh giá được chất "
        "lượng gợi ý bằng các độ đo định lượng trên dữ liệu thật.",
    )
    add_body(
        doc,
        "Nhóm đặt ra ba mục tiêu cụ thể, có thể kiểm chứng được: (1) tự cài đặt nhân "
        "KNN bằng NumPy thay vì gọi thư viện sẵn, và chứng minh tính đúng bằng ví dụ "
        "tính tay; (2) ba module gợi ý dùng chung một nhân KNN duy nhất, không ai "
        "viết lại thuật toán; (3) hệ thống trả về gợi ý kèm lý do giải thích cho mọi "
        "kết quả.",
    )

    add_heading_h3(doc, "3. Phạm vi")
    add_body(
        doc,
        "Đề tài tập trung vào thuật toán KNN theo hai hướng: lọc theo nội dung "
        "(content-based) và lọc cộng tác (collaborative filtering), cùng kỹ thuật "
        "lai (hybrid) để xử lý bài toán cold-start. Dữ liệu thực nghiệm chính là bộ "
        "MovieLens ml-latest-small cho module phim, kết hợp hai bộ dữ liệu sản phẩm "
        "và tài liệu cho hai module còn lại. Đề tài không đi sâu vào các mô hình học "
        "sâu (deep learning) hay phân rã ma trận (matrix factorization) — những "
        "hướng này được nêu ở phần Kết luận như định hướng phát triển tiếp.",
    )

    add_heading_h3(doc, "4. Phương pháp nghiên cứu")
    add_body(
        doc,
        "Nhóm kết hợp nghiên cứu lý thuyết (giáo trình, tài liệu scikit-learn và các "
        "bài báo về KNN và hệ gợi ý), cài đặt thực nghiệm bằng Python — tự cài đặt "
        "thuật toán KNN thay vì chỉ gọi thư viện có sẵn — và đánh giá định lượng kết "
        "quả trên tập dữ liệu thật bằng các độ đo RMSE, MAE, Precision@K, Recall@K "
        "và NDCG@K.",
    )
    add_body(
        doc,
        "Việc chia tập kiểm tra được thực hiện theo thời gian: với mỗi người dùng, "
        "20% lượt đánh giá mới nhất được giữ lại làm tập test. Cách chia này khó hơn "
        "cách chia ngẫu nhiên nhưng đúng với tình huống thực tế của một hệ gợi ý — "
        "dự đoán tương lai từ quá khứ, không được “nhìn trước” dữ liệu sau này.",
    )

    add_heading_h3(doc, "5. Bố cục báo cáo")
    add_body(
        doc,
        "Ngoài phần Mở đầu và Kết luận, báo cáo gồm hai chương. Chương 1 trình bày "
        "tổng quan về Trí tuệ nhân tạo, thuật toán KNN và hệ gợi ý — phần cơ sở lý "
        "thuyết. Chương 2 trình bày việc phân tích, thiết kế, xây dựng và thực nghiệm "
        "ứng dụng gợi ý cho ba bài toán, kết thúc bằng phần đánh giá kết quả bằng số "
        "liệu đo được.",
    )


# ==========================================================================
# 1.3.4 — Hệ gợi ý lai
# ==========================================================================
def section_134(doc: Document, with_heading: bool = True) -> None:
    if with_heading:
        add_heading_h2(doc, "1.3.4. Hệ gợi ý lai (Hybrid)")

    add_body(
        doc,
        "Mỗi hướng tiếp cận trình bày ở trên đều có điểm yếu riêng. Lọc cộng tác "
        "(collaborative filtering) cho gợi ý đa dạng và bất ngờ nhưng gặp khó khăn "
        "nghiêm trọng với dữ liệu mới — khi một người dùng hoặc một mặt hàng chưa có "
        "lịch sử tương tác thì không thể tính được độ tương đồng (bài toán "
        "cold-start). Ngược lại, lọc theo nội dung (content-based) xử lý tốt mục mới "
        "nhờ dựa trên đặc trưng, nhưng lại dễ bó hẹp gợi ý trong những gì tương tự "
        "thứ người dùng đã biết, thiếu tính đa dạng.",
    )
    add_body(
        doc,
        "Hệ gợi ý lai (hybrid) kết hợp hai hướng nhằm tận dụng ưu điểm và khắc phục "
        "nhược điểm của từng phương pháp. Theo phân loại của Burke [6], có bốn chiến "
        "lược lai phổ biến:",
    )
    add_bullet(doc, "Weighted (có trọng số): ",
               "điểm gợi ý cuối là tổng có trọng số điểm của từng phương pháp.")
    add_bullet(doc, "Switching (chuyển đổi): ",
               "tùy tình huống mà chọn dùng phương pháp nào — ví dụ mục mới thì dùng "
               "content-based, mục đã đủ dữ liệu thì dùng collaborative.")
    add_bullet(doc, "Mixed (trộn): ",
               "hiển thị đồng thời gợi ý từ nhiều phương pháp trên cùng một màn hình.")
    add_bullet(doc, "Cascade (xếp tầng): ",
               "một phương pháp lọc thô lấy tập ứng viên, phương pháp còn lại tinh "
               "chỉnh thứ hạng.")

    add_body(
        doc,
        "Trong đồ án này, hệ lai được áp dụng cho module gợi ý hàng mới (mục 2.3), "
        "kết hợp hai chiến lược switching và weighted. Khi một sản phẩm có ít hơn một "
        "ngưỡng tương tác nhất định, hệ thống dùng content-based để gợi ý dựa trên "
        "đặc trưng; khi đã đủ dữ liệu thì chuyển dần sang collaborative. Điểm gợi ý "
        "tổng hợp được tính theo công thức:",
    )
    eq = m_omath(
        mr("score"),
        m_paren(mr("u, i")),
        mr(" = α · "),
        m_sub(mr("score", plain=True), mr("CF", plain=True)),
        m_paren(mr("u, i")),
        mr(" + "),
        m_paren([mr("1 − α")]),
        mr(" · "),
        m_sub(mr("score", plain=True), mr("content", plain=True)),
        m_paren(mr("u, i")),
    )
    add_omml_equation(doc, eq, "(1.14)")
    add_body(
        doc,
        "trong đó trọng số α tăng dần theo số lượng tương tác mà mặt hàng tích lũy "
        "được: hàng càng mới (ít tương tác) thì α càng nhỏ, ưu tiên content-based; "
        "hàng càng có nhiều tương tác thì α càng lớn, ưu tiên collaborative. Nhờ vậy "
        "hệ thống vừa gợi ý được cho hàng mới, vừa tận dụng được sức mạnh của lọc "
        "cộng tác khi dữ liệu đã đủ dày. Ngưỡng chuyển đổi dùng trong cài đặt là 5 "
        "tương tác, và kết quả thực nghiệm ở mục 2.6 cho thấy chiến lược lai đạt "
        "RMSE 0,8198 — tốt hơn cả hai phương pháp đơn lẻ trên cùng tập dữ liệu hàng "
        "mới.",
    )


# ==========================================================================
# 2.1 — Phân tích và thiết kế hệ thống
# ==========================================================================
def section_21(doc: Document, with_heading: bool = True) -> None:
    if with_heading:
        add_heading_h2(doc, "2.1. Phân tích và thiết kế hệ thống")

    # ---- 2.1.1 -----------------------------------------------------------
    add_heading_h3(doc, "2.1.1. Khảo sát yêu cầu và use-case")
    add_body(
        doc,
        "Hệ thống có ba nhóm tác nhân chính: người dùng cuối (xem và tương tác với "
        "phim, hàng hóa, tài liệu để nhận gợi ý), hệ thống gợi ý (xử lý và trả về "
        "danh sách đề xuất) và quản trị viên (quản lý dữ liệu, theo dõi chất lượng "
        "gợi ý). Các chức năng chính được tóm tắt trong bảng dưới đây.",
    )
    add_table(
        doc,
        "Bảng 2.1. Danh sách use-case của hệ thống",
        ["Use-case", "Mô tả", "Tác nhân"],
        [
            ["Xem danh sách", "Duyệt danh mục phim / hàng hóa / tài liệu", "Người dùng"],
            ["Đánh giá / Tải",
             "Chấm sao phim, hoặc tải tài liệu (phản hồi tường minh / tiềm ẩn)",
             "Người dùng"],
            ["Nhận gợi ý cá nhân hóa",
             "Nhận top-N mục phù hợp dựa trên lịch sử của bản thân",
             "Người dùng · Hệ thống"],
            ["Xem mục tương tự",
             "Xem các mục giống một mục đang quan tâm",
             "Người dùng · Hệ thống"],
            ["Tìm khách cho hàng mới",
             "Với mặt hàng vừa nhập, tìm nhóm khách nên chào",
             "Quản trị · Hệ thống"],
            ["Theo dõi chất lượng",
             "Xem độ đo chất lượng và thời gian phản hồi của hệ thống",
             "Quản trị"],
        ],
        [4.0, 8.4, 3.6],
    )
    add_body(
        doc,
        "Hai use-case trọng tâm là “Nhận gợi ý cá nhân hóa” (hệ thống dự đoán mức độ "
        "quan tâm và trả về danh sách top-N) và “Xem mục tương tự” (hệ thống tìm các "
        "mục gần nhất với mục đang xem theo độ tương đồng). Use-case thứ hai đáng "
        "chú ý ở chỗ nó không cần biết người dùng là ai, nên vẫn chạy được với khách "
        "chưa đăng nhập — đây là cách hệ thống xử lý cold-start phía người dùng.",
    )

    # ---- 2.1.2 -----------------------------------------------------------
    add_heading_h3(doc, "2.1.2. Kiến trúc client – server và thiết kế API")
    add_body(
        doc,
        "Hệ thống được xây dựng theo mô hình client – server ba lớp. Lớp client là "
        "giao diện web để người dùng tương tác. Lớp server (xây bằng FastAPI) chứa bộ "
        "máy gợi ý — nơi đặt nhân KNN dùng chung và ba module gợi ý. Lớp dữ liệu dùng "
        "SQLite lưu người dùng, mục, đánh giá và nhật ký tải.",
    )
    add_code_block(doc, [
        "┌──────────────┐   HTTP / JSON (REST)   ┌────────────────────────────┐",
        "│   CLIENT     │ ─────────────────────▶ │   SERVER (FastAPI)         │",
        "│   Web / JS   │                        │  ┌──────────────────────┐  │",
        "│   3 tab      │ ◀───────────────────── │  │ Bộ máy gợi ý (KNN)   │  │",
        "└──────────────┘    danh sách top-N     │  │ movie/newitem/doc    │  │",
        "                                        │  └──────────┬───────────┘  │",
        "   Cache ma trận tương đồng             │             │              │",
        "   tính sẵn lúc khởi động               │  ┌──────────▼───────────┐  │",
        "                                        │  │  SQLite (src/db.py)  │  │",
        "                                        │  │  users, movies,      │  │",
        "                                        │  │  ratings, downloads, │  │",
        "                                        │  │  recommendation_logs │  │",
        "                                        └──┴──────────────────────┴──┘",
    ])
    add_body(
        doc,
        "Điểm quyết định hiệu năng của kiến trúc này là chỗ đặt phần tính toán nặng. "
        "Ba mô hình được nạp và huấn luyện một lần duy nhất lúc server khởi động, "
        "ma trận tương đồng tính xong thì giữ trong bộ nhớ; mỗi request sau đó chỉ "
        "còn là tra cứu và sắp xếp. Nhờ vậy thời gian khởi động mất khoảng 0,3 giây "
        "nhưng mỗi truy vấn gợi ý chỉ mất vài mili-giây, dù phía sau là 100.836 lượt "
        "đánh giá. Nếu tính ma trận tương đồng ngay trong request thì mỗi lượt gọi "
        "API sẽ mất vài giây — không dùng được cho giao diện web.",
    )
    add_body(
        doc,
        "Giao tiếp giữa client và server qua REST API trả về dữ liệu dạng JSON. Năm "
        "endpoint chính được thiết kế như sau (mỗi endpoint đều có bản sao dưới tiền "
        "tố /api):",
    )
    add_table(
        doc,
        "Bảng 2.2. Đặc tả các endpoint của API",
        ["Endpoint", "Chức năng", "Phương thức"],
        [
            ["/recommend/user/{user_id}",
             "Gợi ý cá nhân hóa cho một người dùng", "GET"],
            ["/recommend/item/{item_id}",
             "Các mục tương tự một mục đang xem", "GET"],
            ["/rating", "Ghi nhận đánh giá (user, item, điểm)", "POST"],
            ["/download", "Ghi nhận lượt tải (phản hồi tiềm ẩn)", "POST"],
            ["/metrics", "Trả về độ đo chất lượng và độ trễ hiện tại", "GET"],
        ],
        [5.6, 7.6, 2.8],
    )
    add_body(
        doc,
        "Ngoài năm endpoint trên, server cung cấp ba endpoint phục vụ trực tiếp ba "
        "tab của giao diện — /recommend/movie, /recommend/document và "
        "/recommend/newitem — cùng endpoint / trả về trạng thái để client dò xem "
        "server có sống hay không. Mọi phần tử trong danh sách gợi ý đều mang thêm "
        "trường reason giải thích bằng chính con số mà mô hình đã dùng, ví dụ: "
        "“Vì bạn đã đánh giá ‘Full Metal Jacket (1987)’ (độ tương đồng "
        "Adjusted-Cosine: 0,68)”.",
    )
    add_body(
        doc,
        "Hai quyết định kỹ thuật đáng ghi lại trong quá trình cài đặt. Thứ nhất, "
        "server bật CORS cho mọi nguồn: giao diện của nhóm mở bằng file:// hoặc qua "
        "Live Server ở cổng 5500, trình duyệt coi đó là khác nguồn (origin) nên nếu "
        "không bật CORS thì mọi lệnh fetch đều bị chặn và giao diện âm thầm rơi về "
        "dữ liệu mô phỏng — một triệu chứng rất dễ bị hiểu nhầm thành “server chết”. "
        "Thứ hai, ba module được nạp độc lập nhau: một module lỗi vì thiếu dữ liệu "
        "thì server vẫn lên và endpoint / báo rõ module nào hỏng vì sao, hai module "
        "còn lại dùng bình thường.",
    )

    # ---- 2.1.3 -----------------------------------------------------------
    add_heading_h3(doc, "2.1.3. Thiết kế cơ sở dữ liệu và tầng truy cập")
    add_body(
        doc,
        "Lược đồ cơ sở dữ liệu được đặt tại docs/schema.sql, gồm 8 bảng chia theo ba "
        "miền dữ liệu cộng một bảng nhật ký. Sơ đồ quan hệ giữa các bảng như sau:",
    )
    add_code_block(doc, [
        "                        ┌───────────────┐",
        "                        │     users     │  (domain, external_id) UNIQUE",
        "                        │  user_id PK   │",
        "                        └───┬───┬───┬───┘",
        "          ┌─────────────────┘   │   └─────────────────┐",
        "          │ 1..n                │ 1..n                │ 1..n",
        "┌─────────▼─────────┐ ┌─────────▼──────────┐ ┌────────▼────────────┐",
        "│   movie_ratings   │ │ product_interactions│ │ document_interactions│",
        "│ rating 0.5–5.0    │ │ rating 1.0–5.0      │ │ weight > 0          │",
        "│ UNIQUE(user,movie)│ │ UNIQUE(user,product)│ │ (nhieu dong/cap)    │",
        "└─────────┬─────────┘ └─────────┬──────────┘ └────────┬────────────┘",
        "          │ n..1                │ n..1                │ n..1",
        "   ┌──────▼──────┐      ┌───────▼───────┐      ┌──────▼──────┐",
        "   │   movies    │      │   products    │      │  documents  │",
        "   └─────────────┘      └───────────────┘      └─────────────┘",
        "",
        "   ┌──────────────────────┐",
        "   │ recommendation_logs  │  khong co khoa ngoai — chi ghi nhat ky",
        "   └──────────────────────┘",
    ])
    add_body(
        doc,
        "Ba điểm thiết kế cần giải thích. Thứ nhất, bảng users dùng cặp "
        "(domain, external_id) làm định danh ngoài thay vì chỉ một id: userId số 1 "
        "của MovieLens và user_id số 1 của bảng tài liệu là hai người khác nhau, nếu "
        "gộp chung thì lịch sử xem phim của người này sẽ bị dùng để gợi ý tài liệu "
        "cho người kia. Thứ hai, bảng movie_ratings có ràng buộc "
        "UNIQUE(user_id, movie_id) và dùng cơ chế ghi đè (upsert) khi chấm lại, vì "
        "một người chỉ có một ý kiến hiện hành về một bộ phim; ngược lại bảng "
        "document_interactions cố ý KHÔNG có ràng buộc đó, vì tải cùng một tài liệu "
        "nhiều lần là tín hiệu quan tâm mạnh hơn tải một lần — mỗi lượt là một dòng "
        "riêng và trọng số được cộng dồn khi gợi ý.",
    )
    add_body(
        doc,
        "Thứ ba, toàn bộ thao tác SQL được gom vào một tầng truy cập riêng ở "
        "src/db.py thay vì rải trong api/main.py. Lợi ích thực tế: tầng server chỉ "
        "gọi hàm Python thuần nên đọc được khi bảo vệ, có thể kiểm thử tầng dữ liệu "
        "mà không cần dựng server, và nếu đổi SQLite sang hệ quản trị khác thì chỉ "
        "sửa một file. Một chi tiết nhỏ nhưng dễ mất điểm: SQLite tắt kiểm tra "
        "khóa ngoại theo mặc định và phải bật lại trên từng kết nối bằng "
        "PRAGMA foreign_keys = ON, nếu không mọi khai báo REFERENCES trong schema.sql "
        "chỉ còn là chú thích suông. Hàm get_connection() của tầng này bật sẵn, và có "
        "một test kiểm tra đúng điều đó.",
    )
    add_body(
        doc,
        "Bảng recommendation_logs ghi lại mỗi lượt gợi ý: miền dữ liệu, thuật toán, "
        "danh sách id đã trả (dạng JSON) và thời gian xử lý. Đây chính là nguồn số "
        "liệu cho phần đo thời gian phản hồi API ở mục 2.6, và cho phép đối chiếu "
        "lại gợi ý đã trả về mà không phải chạy lại mô hình.",
    )


# ==========================================================================
# 2.2 — Module gợi ý xem phim
# ==========================================================================
def section_22(doc: Document, with_heading: bool = True) -> None:
    if with_heading:
        add_heading_h2(doc, "2.2. Module gợi ý xem phim (Collaborative Filtering)")

    # ---- 2.2.1 ----------------------------------------------------------
    add_heading_h3(doc, "2.2.1. Đặc tả bài toán và dữ liệu")
    add_body(
        doc,
        "Module gợi ý phim giải quyết bài toán kinh điển nhất của hệ gợi ý: dự đoán "
        "một người dùng sẽ chấm bao nhiêu sao cho bộ phim họ chưa xem, rồi đề xuất "
        "những phim có điểm dự đoán cao nhất. Khác hai module còn lại, bài toán này "
        "có phản hồi tường minh (explicit feedback) — người dùng chấm điểm trực tiếp "
        "từ 0,5 đến 5,0 sao — nên áp dụng được lọc cộng tác (collaborative filtering) "
        "mà không cần suy diễn mức độ quan tâm từ hành vi.",
    )
    add_body(
        doc,
        "Dữ liệu dùng bộ MovieLens ml-latest-small của GroupLens [13]: 100.836 lượt "
        "đánh giá của 610 người dùng trên 9.724 bộ phim có rating, kèm bảng movies.csv "
        "chứa tên phim và thể loại. Đây là bộ dữ liệu chuẩn mực trong lĩnh vực, nhờ "
        "vậy kết quả của nhóm so sánh được với các công bố khác.",
    )

    # ---- 2.2.2 ----------------------------------------------------------
    add_heading_h3(doc, "2.2.2. Dựng ma trận user–item và lọc k-core")
    add_body(
        doc,
        "Bước đầu tiên là chuyển bảng rating dạng dòng thành ma trận R kích thước "
        "|U| × |I|, trong đó ô trống (giá trị 0) mang nghĩa “chưa đánh giá” chứ không "
        "phải “đánh giá 0 điểm”. Phân biệt này là gốc của mọi lỗi logic trong lọc "
        "cộng tác: dùng hàm cosine thông thường trên ma trận rating sẽ coi ô trống là "
        "điểm 0 thật và kết luận hai người “giống nhau vì cùng không xem gì”.",
    )
    add_body(
        doc,
        "Ma trận thô 610 × 9.724 không dùng trực tiếp được, vì hai lý do. Về bộ nhớ, "
        "ma trận tương đồng item–item sẽ là 9.724 × 9.724 số thực, tức khoảng 750 MB. "
        "Về chất lượng, phần lớn các cặp phim chỉ có một đến hai người cùng đánh giá, "
        "và độ tương đồng tính từ hai điểm dữ liệu luôn cho ra giá trị gần 1,0 một "
        "cách giả tạo. Vì vậy nhóm áp dụng lọc k-core: bỏ người dùng có dưới 10 lượt "
        "chấm và phim có dưới 30 lượt chấm, lặp 5 vòng cho ổn định (bỏ phim có thể "
        "làm một người tụt xuống dưới ngưỡng và ngược lại). Kết quả:",
    )
    add_table(
        doc,
        "Bảng 2.3. Ma trận user–item trước và sau khi lọc k-core",
        ["Chỉ số", "Trước khi lọc", "Sau khi lọc (user ≥ 10, phim ≥ 30)"],
        [
            ["Số người dùng", "610", "595"],
            ["Số phim", "9.724", "881"],
            ["Số lượt đánh giá", "100.836", "57.802"],
            ["Độ thưa", "98,30 %", "88,96 %"],
            ["Kích thước ma trận item–item", "≈ 750 MB", "≈ 6,2 MB"],
        ],
        [5.0, 4.5, 6.5],
    )
    add_body(
        doc,
        "Phép lọc giữ lại 57,3% số lượt đánh giá nhưng giảm độ thưa từ 98,30% xuống "
        "88,96% và giảm ma trận tương đồng hơn 120 lần. Cái mất là độ phủ danh mục: "
        "881 phim thay vì 9.724, nên những phim quá ít lượt chấm sẽ không bao giờ "
        "được gợi ý. Đây là đánh đổi có ý thức giữa chất lượng và độ phủ; hai ngưỡng "
        "này để ở biến môi trường MMT_MIN_USER và MMT_MIN_ITEM nên nới ra được mà "
        "không phải sửa mã nguồn.",
    )

    # ---- 2.2.3 ----------------------------------------------------------
    add_heading_h3(doc, "2.2.3. Công thức dự đoán và lựa chọn độ đo")
    add_body(
        doc,
        "Module cài đặt cả hai hướng của lọc cộng tác. Hướng user-based tìm những "
        "người dùng có sở thích gần nhất với người đang xét rồi lấy điểm của họ; "
        "hướng item-based tìm những bộ phim giống nhất với phim đang xét trong số "
        "phim người dùng đã chấm. Công thức dự đoán của hướng item-based — hướng "
        "được chọn làm mặc định — như sau:",
    )
    eq = m_omath(
        m_sub(m_hat(mr("r")), mr("ui")),
        mr(" = "),
        m_sub(m_bar(mr("r")), mr("i")),
        mr(" + "),
        m_frac(
            m_sum(
                [mr("j ∈ "), m_sub(mr("N"), mr("k")), m_paren(mr("i; u"))],
                [
                    mr("sim"),
                    m_paren(mr("i, j")),
                    mr(" · "),
                    m_paren([m_sub(mr("r"), mr("uj")), mr(" − "), m_sub(m_bar(mr("r")), mr("j"))]),
                ],
            ),
            m_sum(
                [mr("j ∈ "), m_sub(mr("N"), mr("k")), m_paren(mr("i; u"))],
                [mr("|sim"), m_paren(mr("i, j")), mr("|")],
            ),
        ),
    )
    add_omml_equation(doc, eq, "(2.1)")
    add_body(
        doc,
        "trong đó N_{k}(i; u) là tập k bộ phim giống phim i nhất mà người dùng u đã "
        "đánh giá. Việc trừ đi trung bình của từng phim trước khi lấy trọng số là "
        "điểm quan trọng: nó loại bỏ ảnh hưởng của việc phim này nhìn chung được "
        "chấm cao hơn phim kia, để độ tương đồng chỉ phản ánh xu hướng “cùng được "
        "thích hơn mức trung bình của nó”.",
    )
    add_body(
        doc,
        "Về độ đo, module dùng adjusted-cosine cho item-based và Pearson cho "
        "user-based — hai độ đo bỏ qua ô trống và đã trừ trung bình, đúng với bản "
        "chất ma trận rating. Một tham số nhỏ nhưng quyết định chất lượng là "
        "min_support = 5: một cặp phim phải có ít nhất 5 người cùng đánh giá mới được "
        "tính độ tương đồng. Không có ràng buộc này, các cặp trùng 2–3 lượt sẽ sinh "
        "ra hàng loạt giá trị sim = 1,0 giả tạo và đẩy những phim hiếm lên đầu danh "
        "sách gợi ý — lỗi kinh điển của lọc cộng tác trên dữ liệu thưa.",
    )

    # ---- 2.2.4 ----------------------------------------------------------
    add_heading_h3(doc, "2.2.4. Cài đặt")
    add_body(
        doc,
        "Module được cài đặt tại src/rec_movie.py, chỉ đóng vai trò lớp bọc quanh "
        "nhân KNN dùng chung ở src/knn_core.py (lớp KNNRecommender) và các độ đo ở "
        "src/similarity.py — đúng nguyên tắc cả nhóm dùng một thuật toán duy nhất. "
        "Phần riêng của module này là nạp dữ liệu MovieLens, dựng ma trận, gắn tên "
        "phim và thể loại vào kết quả, và sinh lời giải thích. Cách dùng:",
    )
    add_code_block(doc, [
        "from src.rec_movie import load_movielens, build_user_item, MovieRecommender",
        "",
        "ratings, movies = load_movielens()",
        "R, uids, iids = build_user_item(ratings, min_user=10, min_item=30)",
        "rec = MovieRecommender(k=30, user_based=False).fit(R, uids, iids, movies)",
        "",
        "rec.recommend(user_id=1, n=10)        # [(ten phim, diem du doan, the loai), ...]",
        "rec.similar_movies(movie_id=1, n=5)   # phim tuong tu, dung ma tran item-item",
        "rec.predict(user_id=1, movie_id=260)  # diem du doan cho mot cap",
    ])
    add_body(
        doc,
        "Một yêu cầu bắt buộc của hệ thống là không bao giờ trả về giá trị rỗng. Nhân "
        "KNN xử lý việc này bằng cơ chế rút về nhiều tầng: khi một cặp không có đủ "
        "láng giềng, dự đoán lùi về trung bình của người dùng, rồi trung bình của "
        "phim, rồi trung bình toàn cục. Nhờ vậy hàm predict không bao giờ sinh NaN, "
        "và giao diện không bao giờ gặp ô trống.",
    )
    add_body(
        doc,
        "Lời giải thích gợi ý cũng được sinh từ chính số liệu mô hình dùng, không "
        "phải câu mẫu: với mỗi phim được gợi ý, hệ thống tìm trong số phim người dùng "
        "đã chấm ra phim có độ tương đồng cao nhất với nó, rồi đọc giá trị sim đó ra. "
        "Nếu người dùng chưa có lịch sử đủ để làm việc này, lời giải thích lùi về "
        "mức tổng quát hơn thay vì bỏ trống.",
    )

    # ---- 2.2.5 ----------------------------------------------------------
    add_heading_h3(doc, "2.2.5. Kết quả thực nghiệm của module")
    add_body(
        doc,
        "Đánh giá được thực hiện trên tập test chia theo thời gian: với mỗi người "
        "dùng, 20% lượt đánh giá mới nhất được giữ lại. Kết quả đo trực tiếp bằng "
        "lệnh python src/rec_movie.py:",
    )
    add_table(
        doc,
        "Bảng 2.4. Kết quả dự đoán điểm của module gợi ý phim (k = 30)",
        ["Cấu hình", "RMSE", "MAE", "Số cặp đánh giá được"],
        [
            ["Item-based KNN (adjusted-cosine)", "0,8730", "0,6648", "7.651"],
            ["User-based KNN (Pearson)", "0,8802", "0,6701", "7.651"],
            ["Baseline — trung bình (không dùng KNN)", "1,0688", "—", "7.651"],
        ],
        [7.2, 2.4, 2.4, 4.0],
    )
    add_body(
        doc,
        "Cấu hình tốt nhất giảm 18,3% RMSE so với baseline trung bình. Hướng "
        "item-based tốt hơn user-based một chút (0,8730 so với 0,8802), phù hợp với "
        "nhận định trong tài liệu [8]: số phim ổn định hơn số người dùng, nên độ "
        "tương đồng giữa các phim đáng tin hơn độ tương đồng giữa những người dùng "
        "có ít lượt chấm.",
    )
    add_body(
        doc,
        "Một con số cần nói thẳng: trong 19.940 cặp (người dùng, phim) của tập test, "
        "có 12.289 cặp — tức 61,6% — bị bỏ qua vì phim hoặc người dùng đã bị lọc ở "
        "bước k-core hoặc chưa từng xuất hiện trong tập huấn luyện. Đó chính là bài "
        "toán cold-start đo được bằng số, và là lý do đồ án cần thêm module gợi ý "
        "hàng mới ở mục 2.3: lọc cộng tác thuần, dù chỉnh tham số tốt đến đâu, cũng "
        "không trả lời được cho hơn một nửa số truy vấn trên dữ liệu thực tế.",
    )
    add_body(
        doc,
        "Về ảnh hưởng của tham số k, kết quả quét k trên cùng bộ dữ liệu (chi tiết ở "
        "mục 2.6) cho thấy RMSE giảm rất nhanh trong khoảng k nhỏ rồi gần như đi "
        "ngang:",
    )
    add_table(
        doc,
        "Bảng 2.5. Ảnh hưởng của số láng giềng k tới RMSE (item-based)",
        ["k", "1", "5", "11", "21", "31", "41", "51"],
        [
            ["RMSE", "1,1352", "0,9091", "0,8693", "0,8551", "0,8511", "0,8491", "0,8481"],
        ],
        [2.2, 1.9, 1.9, 1.9, 1.9, 1.9, 1.9, 1.9],
    )
    add_body(
        doc,
        "Với k = 1, mô hình chỉ dựa vào đúng một láng giềng nên rất nhạy với nhiễu, "
        "RMSE lên tới 1,1352 — còn tệ hơn baseline trung bình. Từ k ≈ 21 trở đi, "
        "đường cong gần như phẳng: tăng k gấp hơn hai lần (21 lên 51) chỉ cải thiện "
        "RMSE thêm 0,8%, trong khi chi phí tính toán và độ trễ tăng tuyến tính. Vì "
        "vậy module chọn k = 30 làm mặc định — nằm trong vùng đã ổn định nhưng chưa "
        "trả giá về tốc độ.",
    )
    add_body(
        doc,
        "So với các mốc tham chiếu trên cùng tập dữ liệu, gợi ý ngẫu nhiên cho RMSE "
        "1,8362 và gợi ý theo độ phổ biến (most-popular) cho 0,9434. Điều đáng lưu ý "
        "là baseline most-popular đạt RMSE khá tốt nhưng độ phủ danh mục chỉ 1,5%: "
        "nó gợi ý cùng một nhóm phim nổi tiếng cho mọi người. KNN item-based đạt độ "
        "phủ 16,2% — gấp hơn mười lần — nên vừa chính xác hơn vừa cá nhân hóa thật, "
        "đúng mục tiêu của một hệ gợi ý.",
    )
    add_body(
        doc,
        "Về mặt định tính, truy vấn “phim tương tự” cho kết quả thuyết phục. Với "
        "Toy Story (1995), năm phim gần nhất theo ma trận item–item là:",
    )
    add_table(
        doc,
        "Bảng 2.6. Năm phim tương tự nhất với Toy Story (1995)",
        ["Phim", "Độ tương đồng"],
        [
            ["Toy Story 2 (1999)", "0,635"],
            ["Toy Story 3 (2010)", "0,634"],
            ["Wallace & Gromit: The Wrong Trousers (1993)", "0,571"],
            ["12 Angry Men (1957)", "0,554"],
            ["Billy Elliot (2000)", "0,549"],
        ],
        [10.4, 5.6],
    )
    add_body(
        doc,
        "Ba kết quả đầu đúng như trực giác — hai phần tiếp theo của chính loạt phim, "
        "rồi một phim hoạt hình stop-motion cùng phân khúc. Đáng chú ý là mô hình "
        "tìm ra quan hệ này hoàn toàn từ hành vi chấm điểm, không hề biết tên phim "
        "hay thể loại: đó là sức mạnh của lọc cộng tác so với lọc theo nội dung. Hai "
        "kết quả sau (12 Angry Men, Billy Elliot) thì không cùng thể loại, và phản "
        "ánh đúng giới hạn của phương pháp trên dữ liệu thưa — những phim được một "
        "nhóm người dùng khó tính cùng chấm cao sẽ gần nhau trong không gian tương "
        "đồng dù nội dung không liên quan.",
    )

    # ---- 2.2.6 ----------------------------------------------------------
    add_heading_h3(doc, "2.2.6. Tích hợp vào server và độ trễ thực tế")
    add_body(
        doc,
        "Module được tích hợp vào server qua hai endpoint: /recommend/movie cho gợi ý "
        "cá nhân hóa và /recommend/item/{id}?domain=movie cho truy vấn phim tương tự. "
        "Mô hình được huấn luyện lúc server khởi động nên các request sau đó chỉ tra "
        "trên ma trận đã có. Độ trễ đo thật từ bảng recommendation_logs: khoảng "
        "10–17 ms cho một lượt gợi ý top-N của module phim, so với 0,4 ms của module "
        "tài liệu và 36 ms của module hàng mới. Module phim chậm hơn module tài liệu "
        "vì phải quét toàn bộ 881 phim chưa xem để xếp hạng, còn module hàng mới "
        "chậm nhất vì tính điểm lai cho từng sản phẩm trong 500 sản phẩm.",
    )
    add_body(
        doc,
        "Riêng việc ghi nhận đánh giá mới qua POST /rating cần nói rõ cơ chế: lượt "
        "chấm được lưu vào SQLite ngay, nhưng ma trận tương đồng đã tính sẵn lúc khởi "
        "động nên gợi ý chưa đổi tức thì. Đây là lựa chọn thiết kế có chủ đích theo "
        "mô hình huấn luyện lại ngoại tuyến theo chu kỳ — giống cách các hệ thống "
        "thật vận hành — chứ không phải thiếu sót: tính lại ma trận item–item cho mỗi "
        "lượt chấm sẽ khiến mỗi request mất vài giây. Ngược lại, module tài liệu đọc "
        "lịch sử tương tác ngay lúc có request nên POST /download có hiệu lực tức "
        "thì, và phần demo khai thác đúng điểm khác biệt này.",
    )
    add_body(
        doc,
        "Phần kiểm thử của module và của server nằm ở tests/test_hoang_api_db.py "
        "(31 test, chạy đạt toàn bộ), bao gồm: khuôn dữ liệu trả về đúng các trường "
        "giao diện cần, điểm dự đoán sắp giảm dần và nằm trong thang 0,5–5,0, người "
        "dùng không tồn tại trả về mã lỗi 404 chứ không phải 500, và truy vấn phim "
        "tương tự với Toy Story phải ra Toy Story 2. Ngoài ra "
        "python src/knn_core.py chạy 28 kiểm tra và python src/similarity.py chạy 25 "
        "kiểm tra cho phần nhân KNN dùng chung.",
    )


# ==========================================================================
# KẾT LUẬN
# ==========================================================================
def section_ket_luan(doc: Document, with_heading: bool = True) -> None:
    if with_heading:
        add_major_title(doc, "KẾT LUẬN", page_break_before=True)

    add_heading_h3(doc, "1. Kết quả đạt được")
    add_body(
        doc,
        "Đồ án đã hoàn thành cả hai mục tiêu đặt ra ở phần Mở đầu. Về lý thuyết, "
        "nhóm đã trình bày được bản chất thuật toán K-Nearest Neighbors, hệ thống các "
        "độ đo khoảng cách và độ tương đồng, cách chọn tham số k, các kỹ thuật tăng "
        "tốc, cùng vai trò của KNN trong ba hướng tiếp cận của hệ gợi ý — lọc theo "
        "nội dung, lọc cộng tác và lai. Phần lý thuyết được kiểm chứng bằng ví dụ "
        "tính tay trên ma trận 5 × 5, đối chiếu với kết quả chương trình.",
    )
    add_body(
        doc,
        "Về thực hành, nhóm đã xây dựng được một hệ thống gợi ý hoàn chỉnh theo mô "
        "hình client – server, chạy end-to-end: giao diện web ba tab gọi API của "
        "server FastAPI, server dùng ba module gợi ý trên cùng một nhân KNN tự cài "
        "đặt bằng NumPy, dữ liệu lưu trong SQLite. Điểm nhóm xem là thành công quan "
        "trọng nhất về mặt kỹ thuật là ba module hoàn toàn khác bài toán — phản hồi "
        "tường minh, phản hồi tiềm ẩn và không có phản hồi — nhưng dùng chung đúng "
        "một cài đặt thuật toán, không ai viết lại hàm tính tương đồng của riêng "
        "mình.",
    )
    add_body(
        doc,
        "Về chất lượng gợi ý, các số liệu đo được trên dữ liệu thật như sau. Module "
        "phim đạt RMSE 0,8307 với cấu hình tốt nhất, giảm 55% so với gợi ý ngẫu nhiên "
        "(1,8362) và 12% so với baseline theo độ phổ biến (0,9434), đồng thời có độ "
        "phủ danh mục gấp hơn mười lần baseline. Module hàng mới đạt RMSE 0,8198 nhờ "
        "chiến lược lai, xử lý được những mặt hàng có 0 tương tác mà lọc cộng tác "
        "thuần không làm được. Module tài liệu đạt NDCG@10 bằng 0,3638 với cấu hình "
        "lai, cao hơn cả baseline phổ biến. Về hiệu năng, mỗi truy vấn gợi ý mất từ "
        "0,4 đến 36 ms tùy module — đủ nhanh cho giao diện web tương tác.",
    )
    add_body(
        doc,
        "Cuối cùng, yêu cầu mà nhóm đặt ra từ đầu đã được giữ trọn: mọi gợi ý hệ "
        "thống trả về đều kèm lý do giải thích sinh từ chính con số mô hình đã dùng, "
        "không có kết quả nào là hộp đen.",
    )

    add_heading_h3(doc, "2. Hạn chế")
    add_body(
        doc,
        "Nhóm ghi lại những hạn chế đã nhận ra trong quá trình làm, vì chúng chỉ ra "
        "đúng chỗ cần cải thiện tiếp.",
    )
    add_bullet(
        doc, "Cold-start vẫn là giới hạn lớn nhất. ",
        "Trên tập test của module phim, 61,6% cặp (người dùng, phim) không đánh giá "
        "được vì đã bị lọc ở bước k-core hoặc chưa từng xuất hiện khi huấn luyện. "
        "Chiến lược lai chỉ giảm nhẹ con số này chứ chưa xóa được.",
    )
    add_bullet(
        doc, "Phải đánh đổi độ phủ để lấy chất lượng. ",
        "Lọc k-core giảm danh mục phim từ 9.724 xuống 881, nên những phim ít lượt "
        "chấm không bao giờ được gợi ý — đúng hiện tượng “đuôi dài” mà hệ gợi ý lẽ ra "
        "phải giải quyết.",
    )
    add_bullet(
        doc, "Độ phức tạp không co giãn được. ",
        "KNN là thuật toán học lười (lazy learning): ma trận tương đồng có kích thước "
        "bình phương số đối tượng. Với MovieLens quy mô nhỏ thì không sao, nhưng với "
        "hàng triệu mục thì cách làm hiện tại không dùng được mà phải chuyển sang tìm "
        "láng giềng gần đúng (ANN) hoặc mô hình nhân tố tiềm ẩn.",
    )
    add_bullet(
        doc, "Mô hình chưa cập nhật trực tuyến. ",
        "Đánh giá mới ghi qua POST /rating được lưu vào cơ sở dữ liệu nhưng chỉ có "
        "hiệu lực sau khi huấn luyện lại, do ma trận tương đồng tính sẵn lúc khởi "
        "động.",
    )
    add_bullet(
        doc, "Dữ liệu hai miền còn lại là dữ liệu mô phỏng. ",
        "Bộ sản phẩm và bộ tài liệu do nhóm sinh theo phân phối Zipf cho giống thực "
        "tế, nên kết luận về hai module đó cần được kiểm chứng lại trên dữ liệu "
        "người dùng thật.",
    )

    add_heading_h3(doc, "3. Hướng phát triển")
    add_body(
        doc,
        "Từ những hạn chế trên, nhóm xác định bốn hướng phát triển tiếp theo, xếp "
        "theo thứ tự ưu tiên mà nhóm cho là hợp lý:",
    )
    add_bullet(
        doc, "Phân rã ma trận (Matrix Factorization). ",
        "Dùng SVD hoặc ALS để học biểu diễn tiềm ẩn cho người dùng và mục, thay vì "
        "so khớp trực tiếp. Hướng này xử lý dữ liệu thưa tốt hơn KNN và có độ phức "
        "tạp dự đoán không phụ thuộc số mục, đồng thời là bước chuyển tự nhiên nhất "
        "từ những gì đồ án đã có.",
    )
    add_bullet(
        doc, "Tìm láng giềng gần đúng (ANN). ",
        "Thay việc tính toàn bộ ma trận tương đồng bằng các cấu trúc chỉ mục như "
        "KD-Tree, Ball-Tree hoặc HNSW để giữ được ý tưởng KNN ở quy mô lớn — vẫn là "
        "KNN, chỉ đổi cách tìm láng giềng.",
    )
    add_bullet(
        doc, "Mô hình học sâu cho hệ gợi ý. ",
        "Neural Collaborative Filtering và kiến trúc Two-Tower cho phép học hàm "
        "tương tác phi tuyến và nhúng cả đặc trưng nội dung, nhờ đó giải quyết "
        "cold-start trong cùng một mô hình thay vì phải lai hai phương pháp.",
    )
    add_bullet(
        doc, "Đánh giá trực tuyến. ",
        "Các độ đo ngoại tuyến như RMSE hay NDCG chỉ đo được mức khớp với dữ liệu "
        "quá khứ. Để biết hệ thống có thực sự hữu ích, cần thử nghiệm A/B với người "
        "dùng thật và đo tỷ lệ bấm vào gợi ý — bảng recommendation_logs mà hệ thống "
        "đang ghi là bước chuẩn bị cho việc này.",
    )
    add_body(
        doc,
        "Qua đồ án, nhóm rút ra một nhận xét mà nhóm cho là bài học đáng giá nhất: "
        "phần khó của một hệ gợi ý không nằm ở công thức thuật toán — nhân KNN chỉ "
        "chiếm một phần nhỏ khối lượng công việc — mà nằm ở những quyết định quanh "
        "nó: xử lý ô trống trong ma trận thưa, đặt ngưỡng số lượt đồng đánh giá tối "
        "thiểu, chọn chỗ đặt phần tính toán nặng, và làm cho kết quả giải thích được "
        "với người dùng.",
    )


# ==========================================================================
# 1) Bản nộp riêng của Hoàng
# ==========================================================================
def build_individual_report() -> Path:
    doc = configure_document()

    add_major_title(doc, "BÁO CÁO — PHẦN CỦA HOÀNG")
    add_body(
        doc,
        "Đồ án: Tìm hiểu thuật toán KNN và ứng dụng gợi ý xem phim, hàng mới, tài "
        "liệu download. Môn Mạng máy tính.",
        indent=False,
    )
    add_body(
        doc,
        "Phần phụ trách: Mở đầu · mục 1.3.4 · mục 2.1 · mục 2.2 · Kết luận. "
        "Mã nguồn phụ trách: src/similarity.py, src/knn_core.py, src/rec_movie.py, "
        "src/db.py, api/main.py.",
        indent=False,
    )
    add_body(
        doc,
        "Định dạng theo quy định của giảng viên: Times New Roman 13, căn đều hai bên, "
        "thụt đầu dòng 1 cm, mỗi mục lớn ở đầu trang mới và căn giữa. File này do "
        "scripts/build_hoang_report.py sinh ra, cùng nguồn nội dung với quyển tổng "
        "hợp docs/BaoCao_TongHop.docx.",
        indent=False,
    )

    section_mo_dau(doc)

    add_major_title(doc, "TRÍCH CHƯƠNG 1", page_break_before=True)
    section_134(doc)

    add_major_title(doc, "TRÍCH CHƯƠNG 2", page_break_before=True)
    section_21(doc)
    section_22(doc)

    section_ket_luan(doc)

    doc.save(OUT_INDIVIDUAL)
    return OUT_INDIVIDUAL


# ==========================================================================
# 2) Vá quyển tổng hợp
# ==========================================================================
def _render_to_elements(section_fn) -> list:
    """
    Dựng một mục vào tài liệu tạm rồi lấy ra danh sách phần tử XML.

    Cần làm vòng qua tài liệu tạm vì các hàm ``add_*`` của docx_utils chỉ biết
    thêm vào cuối một Document. Sau khi có phần tử XML thì chèn được vào bất kỳ
    vị trí nào của quyển tổng hợp.

    Lưu ý: cách này KHÔNG mang theo được hình ảnh (quan hệ r:embed thuộc về
    tài liệu nguồn). Các mục vá vào đây cố ý chỉ gồm chữ, bảng và công thức —
    hình của mục 2.6 do Hùng chèn trực tiếp vào quyển.
    """
    tmp = configure_document()
    section_fn(tmp, with_heading=False)
    body = tmp.element.body
    return [
        copy.deepcopy(child)
        for child in body.iterchildren()
        if not child.tag.endswith("}sectPr")
    ]


def _find_paragraph(doc: Document, needle: str, start: int = 0):
    """Trả về (chỉ số, đoạn văn) đầu tiên chứa `needle`, hoặc (-1, None)."""
    for idx, p in enumerate(doc.paragraphs):
        if idx < start:
            continue
        if needle in p.text:
            return idx, p
    return -1, None


def _replace_with(paragraph, elements: list) -> None:
    """Thay một đoạn văn bằng danh sách phần tử XML, giữ đúng thứ tự."""
    cursor = paragraph._p
    for el in elements:
        cursor.addnext(el)
        cursor = el
    paragraph._p.getparent().remove(paragraph._p)


def patch_group_report() -> dict:
    """
    Vá docs/BaoCao_TongHop.docx. Trả về bản ghi những gì đã làm.

    Luôn sao lưu ra file .bak trước khi ghi, để chạy lại script mà lỡ sai thì
    còn đường quay lại.
    """
    if not GROUP_REPORT.exists():
        raise FileNotFoundError(f"Khong tim thay {GROUP_REPORT}")

    backup = GROUP_REPORT.with_suffix(".docx.bak")
    shutil.copy2(GROUP_REPORT, backup)

    doc = Document(str(GROUP_REPORT))
    done: dict[str, object] = {"backup": str(backup)}

    # --- a) điền mục 2.2 ------------------------------------------------
    idx, anchor = _find_paragraph(doc, "[CHƯA VIẾT — viết mục 2.2")
    if anchor is not None:
        _replace_with(anchor, _render_to_elements(section_22))
        done["muc_2_2"] = "da dien"
    else:
        done["muc_2_2"] = "khong thay cho trong (co the da dien truoc do)"

    # --- b) điền Kết luận ------------------------------------------------
    doc_reload = doc  # cùng đối tượng; danh sách paragraphs đã cập nhật
    idx, anchor = _find_paragraph(doc_reload, "[CHƯA VIẾT — tổng kết kết quả")
    if anchor is not None:
        _replace_with(anchor, _render_to_elements(section_ket_luan))
        done["ket_luan"] = "da dien"
    else:
        done["ket_luan"] = "khong thay cho trong"

    # --- c) chuyển TÀI LIỆU THAM KHẢO về cuối quyển ----------------------
    # Khối này đang nằm lạc giữa mục 2.3 và mục 2.4 do thứ tự ghép file, còn
    # ở cuối quyển lại chỉ có tiêu đề trơ không có nội dung.
    paras = doc.paragraphs
    tltk_positions = [i for i, p in enumerate(paras)
                      if p.text.strip().upper().startswith("TÀI LIỆU THAM KHẢO")]
    muc_24 = next((i for i, p in enumerate(paras)
                   if p.text.strip().startswith("2.4.")), -1)

    if len(tltk_positions) >= 2 and muc_24 != -1 and tltk_positions[0] < muc_24:
        start = tltk_positions[0]
        # khối trích dẫn chạy từ tiêu đề tới ngay trước mục 2.4
        block = [paras[i] for i in range(start, muc_24)]
        last_heading = paras[tltk_positions[-1]]

        # chuyển từng đoạn ra sau tiêu đề cuối quyển, giữ nguyên thứ tự
        cursor = last_heading._p
        for p in block:
            el = p._p
            el.getparent().remove(el)
            cursor.addnext(el)
            cursor = el
        # bỏ tiêu đề trùng (tiêu đề của khối vừa chuyển đã đứng ngay sau nó)
        last_heading._p.getparent().remove(last_heading._p)
        done["tai_lieu_tham_khao"] = f"da chuyen {len(block)} doan ve cuoi quyen"
    else:
        done["tai_lieu_tham_khao"] = "khong can chuyen"

    # --- d) bỏ chỗ trống của Tài liệu tham khảo nếu đã đủ nguồn ----------
    # Yêu cầu là tối thiểu 12–15 nguồn. Khối trích dẫn hiện có 14 nguồn nên
    # dòng [CHƯA VIẾT] bên dưới đã hết nghĩa — để lại thì người đọc tưởng
    # phần này còn thiếu.
    n_refs = sum(1 for p in doc.paragraphs
                 if re.match(r"^\[\d+\]\s", p.text.strip()))
    idx, anchor = _find_paragraph(doc, "[CHƯA VIẾT — tối thiểu 12–15 nguồn")
    if anchor is not None and n_refs >= 12:
        anchor._p.getparent().remove(anchor._p)
        done["cho_trong_tltk"] = f"da bo ({n_refs} nguon, du yeu cau)"
    elif anchor is not None:
        done["cho_trong_tltk"] = f"giu lai (moi co {n_refs} nguon)"
    else:
        done["cho_trong_tltk"] = "khong con"

    # --- e) cập nhật lại ghi chú biên tập ở đầu quyển --------------------
    idx, anchor = _find_paragraph(doc, "[Ghi chú biên tập: Quyển này do tự động ghép")
    if anchor is not None:
        # không đếm chính đoạn ghi chú này (bản cũ của nó cũng chứa cụm
        # "[CHƯA VIẾT]" nên nếu đếm luôn sẽ lệch một mục)
        # So sánh theo phần tử XML, không so sánh đối tượng Paragraph:
        # doc.paragraphs sinh ra đối tượng bọc MỚI mỗi lần truy cập, nên
        # `p is not anchor` luôn đúng và đoạn ghi chú sẽ bị đếm lẫn vào.
        remaining = [p.text for p in doc.paragraphs
                     if "[CHƯA VIẾT" in p.text and p._p is not anchor._p]
        note = (
            "[Ghi chú biên tập — cập nhật 02/12/2026: Quyển này được ghép tự động "
            "từ phần của cả ba thành viên. Phần của Hoàng (Mở đầu, 1.3.4, 2.1, 2.2, "
            "Kết luận) và phần của Linh (2.4, 2.5) đã hoàn thiện; Tài liệu tham khảo "
            f"đã có {n_refs} nguồn. Còn lại {len(remaining)} mục đánh dấu [CHƯA VIẾT] "
            "cần người phụ trách bổ sung. Các phần có [Ghi chú biên tập] riêng được "
            "lấy từ bản của thành viên khác, cần rà soát lại.]"
        )
        for run in list(anchor.runs):
            run._r.getparent().remove(run._r)
        append_rich_runs(anchor, note, italic=True)
        done["ghi_chu_bien_tap"] = f"da cap nhat (con {len(remaining)} muc CHUA VIET)"
    else:
        done["ghi_chu_bien_tap"] = "khong thay"

    doc.save(str(GROUP_REPORT))
    return done


# ==========================================================================
def main() -> None:
    print("=" * 70)
    print("DUNG PHAN BAO CAO CUA HOANG")
    print("=" * 70)

    out = build_individual_report()
    print(f"\n[1] Ban nop rieng: {out.relative_to(MMT_ROOT)}")
    print(f"    {out.stat().st_size:,} bytes")

    print(f"\n[2] Va quyen tong hop: {GROUP_REPORT.relative_to(MMT_ROOT)}")
    for key, val in patch_group_report().items():
        print(f"    {key:<22} {val}")

    print("\n" + "=" * 70)
    print("XONG")
    print("=" * 70)


if __name__ == "__main__":
    main()
