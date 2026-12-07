"""
Noi dung bo sung cho quyen bao cao — du lieu van ban cho buoc 0 cua
``scripts/ghep_quyen_bao_cao.py``.

Chu so huu: Hoang (bien tap toan quyen)

Tai sao tach ra mot tep rieng
-----------------------------
Bon viec sua NOI DUNG (khac voi sua hinh thuc o chuan_hoa_hinh_thuc.py) can
mot luong van ban kha lon. De nguyen trong ghep_quyen_bao_cao.py thi tep do
phinh len va kho doc; dat o day thi phan "van ban" va phan "thao tac XML"
tach bach, va ``scripts/build_hoang_report.py`` cung dung lai duoc tieu muc
2.1.5 cho ban nop rieng cua Hoang ma khong phai chep lai chu nao.

Bon viec do la:

1. ``TIEU_MUC_RANH_GIOI`` — tieu muc 2.1.5 giai trinh ranh gioi giua phan tu
   cai dat va phan dung thu vien. Giang vien yeu cau "khong su dung ham co
   san cho ca thuat toan cua minh"; nhan KNN dung dung yeu cau nhung
   ``src/rec_document.py`` co dung TfidfVectorizer/TruncatedSVD, nen phai noi
   ro ranh gioi thay vi de nguoi doc tu suy dien.
2. ``CAPTION_BANG`` — caption cho hai bang trong muc 2.1 dang khong co
   caption, nen khong vao duoc Danh muc bang bieu.
3. ``SUA_GIONG_TIEN_DO`` — cac doan con viet theo giong bao cao tien do
   nhom (ten thanh vien, moc tuan) can viet lai theo giong bao cao ky thuat.
4. ``KET_QUA_23`` — tieu muc ket qua thuc nghiem cho muc 2.3.

MOI CON SO trong tep nay deu lay tu
``experiments/results/experiment_results.json`` (nhanh ``newitem_and_docs``),
khong co so nao uoc luong. Sua lai thuc nghiem thi phai doi o day theo.
"""

from __future__ import annotations

# ==========================================================================
# 1) Tieu muc 2.1.5 — ranh gioi tu cai dat / dung thu vien
# ==========================================================================
# Moi phan tu: ("h3", tieu de) | ("p", doan van) | ("b", doan gach dau dong)
TIEU_MUC_RANH_GIOI: list[tuple[str, str]] = [
    ("h3", "2.1.5. Ranh giới giữa phần tự cài đặt và phần dùng thư viện"),
    ("p",
     "Một yêu cầu đặt ra cho đồ án là thuật toán của đề tài phải được tự cài "
     "đặt, không gọi hàm có sẵn của thư viện để làm thay. Mục này nêu rõ ranh "
     "giới đó trước khi đi vào từng module: phần nào là mã nhóm tự viết, phần "
     "nào là thư viện ngoài, và vì sao cách phân chia như vậy không vi phạm "
     "yêu cầu trên."),
    ("p",
     "Toàn bộ thuật toán K-Nearest Neighbors của hệ thống được cài đặt từ đầu "
     "trong ba tệp dưới đây, chỉ dựa vào numpy ở mức phép toán mảng và đại số "
     "tuyến tính cơ bản (nhân ma trận, chuẩn vector, sắp xếp):"),
    ("b",
     "– src/similarity.py — chín độ đo khoảng cách và độ tương đồng, mỗi độ đo "
     "viết trực tiếp từ công thức gốc: cosine, euclidean, manhattan, minkowski, "
     "hamming và jaccard cho vector đặc trưng đặc; cosine_masked, pearson và "
     "adjusted_cosine cho ma trận đánh giá thưa, chỉ tính trên những ô mà cả "
     "hai đối tượng đều có dữ liệu. Hai hàm phụ masked_row_means và "
     "distance_to_similarity lo việc tính trung bình bỏ qua ô trống và đổi "
     "khoảng cách thành độ tương đồng. Để chứng minh các bản vector hóa cho "
     "đúng kết quả của công thức, tệp còn giữ hai bản tham chiếu tính bằng "
     "vòng lặp thuần là _ref_pearson_pair và _ref_adjusted_cosine_pair; lệnh "
     "python src/similarity.py chạy 25 kiểm tra đối chiếu hai bản với nhau."),
    ("b",
     "– src/knn_core.py — nhân KNN dùng chung của cả ba module, gồm hai lớp. "
     "Lớp KNNIndex làm KNN trên ma trận đặc trưng: fit tính trước ma trận "
     "tương đồng, _topk_along chọn k láng giềng lớn nhất của từng hàng bằng "
     "np.argpartition rồi sắp lại đúng thứ tự giảm dần, similar_to và "
     "kneighbors_vector trả láng giềng của một mục có sẵn hoặc của một vector "
     "bất kỳ, recommend cộng dồn điểm từ những mục người dùng đã thích. Lớp "
     "KNNRecommender làm KNN dự đoán điểm, với hai công thức dự đoán viết tay "
     "trong _predict_item_based và _predict_user_based (hai công thức trình "
     "bày ở mục 1.3.3 và mục 2.2.3). Lệnh python src/knn_core.py chạy 28 kiểm "
     "tra, trong đó hai hàm tham chiếu _ref_item_based và _ref_user_based "
     "tính lại bằng vòng lặp để đối chiếu với bản vector hóa."),
    ("b",
     "– src/evaluate.py — khung đánh giá, cũng tự viết toàn bộ: rmse, mae, "
     "precision_at_k, recall_at_k, ndcg_at_k (kèm phần chuẩn hóa theo DCG lý "
     "tưởng), catalog_coverage và intra_list_diversity."),
    ("p",
     "Ba module gợi ý đều gọi xuống nhân này chứ không cài lại KNN: "
     "src/rec_movie.py dùng KNNRecommender, src/rec_document.py dùng "
     "KNNIndex, còn src/rec_newitem.py ngoài việc dùng nhân chung còn tự viết "
     "thêm _cosine_similarity_matrix và _top_k_indices làm bản dự phòng độc "
     "lập, cùng _build_item_features để dựng vector đặc trưng sản phẩm. Trong "
     "toàn bộ hai thư mục src/ và api/ không có một lần gọi nào tới "
     "sklearn.neighbors, NearestNeighbors hay "
     "sklearn.metrics.pairwise.cosine_similarity — điều này kiểm chứng được "
     "bằng cách tìm chuỗi trực tiếp trên mã nguồn."),
    ("p",
     "Các thư viện ngoài được dùng ở những tầng không thuộc thuật toán của đề "
     "tài: numpy cho phép toán mảng, pandas để đọc và nối bảng dữ liệu CSV, "
     "FastAPI và uvicorn cho tầng mạng, sqlite3 cho cơ sở dữ liệu, matplotlib "
     "để vẽ đồ thị thực nghiệm. Riêng scikit-learn chỉ xuất hiện tại một chỗ "
     "duy nhất trong cả hệ thống là src/rec_document.py, với hai lớp "
     "TfidfVectorizer và TruncatedSVD."),
    ("p",
     "Hai lớp này thuộc tầng tiền xử lý đặc trưng, không phải tầng thuật toán "
     "gợi ý, vì ba lẽ. Thứ nhất là về vai trò: TfidfVectorizer là phép vector "
     "hóa văn bản — đổi chuỗi tiêu đề, tóm tắt và từ khóa của tài liệu thành "
     "ma trận số theo công thức tần suất từ nhân tần suất nghịch đảo văn bản; "
     "TruncatedSVD là phép giảm chiều tuyến tính của chính ma trận đó. Cả hai "
     "chạy xong trước khi thuật toán gợi ý bắt đầu và không hề biết tới khái "
     "niệm láng giềng, giá trị k hay thứ hạng gợi ý. Thứ hai là về luồng dữ "
     "liệu: đầu ra của chúng chỉ là ma trận đặc trưng; chính KNNIndex tự cài "
     "đặt mới nhận ma trận đó để tính độ tương đồng, tìm k láng giềng gần "
     "nhất và xếp hạng danh sách trả về (mục 2.4). Nếu thay hai lớp này bằng "
     "một cách vector hóa khác thì phần thuật toán gợi ý không phải sửa một "
     "dòng nào."),
    ("p",
     "Thứ ba, chính số liệu thực nghiệm cho thấy chúng không phải nơi quyết "
     "định chất lượng gợi ý. Trên miền tài liệu, bỏ bước giảm chiều SVD đi "
     "hay giữ lại cho kết quả gần như không đổi — NDCG@10 lần lượt là 0,0336 "
     "và 0,0324 — trong khi đổi cách khai thác phản hồi ngầm lại đẩy NDCG@10 "
     "lên 0,3638, tức hơn mười lần (xem mục 2.6.4). Nói cách khác, chất lượng "
     "gợi ý đến từ phần thuật toán nhóm tự cài đặt, không đến từ lời gọi thư "
     "viện."),
    ("p",
     "Bằng chứng rõ nhất cho ranh giới này nằm ở miền hàng mới. Module gợi ý "
     "hàng mới dựng vector đặc trưng sản phẩm bằng mã tự viết hoàn toàn — mã "
     "hóa one-hot, multi-hot có trọng số IDF và chuẩn hóa Min-Max trong "
     "_build_item_features (mục 2.3.2) — rồi đưa vào đúng cơ chế KNN mà miền "
     "tài liệu dùng. Hai miền khác nhau ở tầng đặc trưng nhưng chạy chung một "
     "thuật toán, nên tầng đặc trưng rõ ràng tách rời khỏi thuật toán. "
     "scikit-learn trong đồ án này vì vậy đóng vai trò một tiện ích xử lý văn "
     "bản, tương đương vai trò của pandas khi đọc tệp CSV, chứ không thay thế "
     "bất kỳ phần nào của thuật toán KNN mà đề tài phải tự cài đặt."),
]


# ==========================================================================
# 2) Caption cho hai bang dang thieu trong muc 2.1
# ==========================================================================
# Moi phan tu: (chuoi nhan dang o dau tien cua bang, caption can chen).
#
# Nhan dang bang theo NOI DUNG O DAU TIEN chu khong theo chi so: muc 2.1 con
# duoc sua tiep thi thu tu bang co the doi. So hieu trong caption de "2.0" —
# buoc 2 cua ghep_quyen_bao_cao.py danh so lai toan bo caption theo thu tu
# xuat hien nen khong can tu chon so.
CAPTION_BANG: list[tuple[str, str]] = [
    ("Use-case",
     "Bảng 2.0. Danh sách use-case của hệ thống và tác nhân tương ứng"),
    ("Endpoint",
     "Bảng 2.0. Đặc tả các endpoint chính của REST API"),
]


# ==========================================================================
# 3) Bo giong bao cao tien do
# ==========================================================================
# Moi phan tu: (doan/cum CU, doan/cum MOI).
#
# Quyen nop cho giang vien phai viet o giong bao cao ky thuat: mo ta HE
# THONG lam gi, chu khong phai AI lam gi vao TUAN NAO. Phan phan cong van
# giu nguyen o trang bia va o README, nen khong mat thong tin.
#
# Thay theo chuoi con chu khong theo chi so doan, va thay xong thi chuoi cu
# khong con khop nua — nen chay lai script nhieu lan van cho dung mot ket qua.
SUA_GIONG_TIEN_DO: list[tuple[str, str]] = [
    # --- muc 2.1.4: ke lai theo giong bao cao tien do -------------------
    ("Theo phân công Tuần 1–2, Hùng đã hoàn thành việc tải bộ dữ liệu chuẩn "
     "MovieLens ml-latest-small vào thư mục data/raw/ml-latest-small/ và "
     "triển khai kịch bản chuẩn bị/làm sạch dữ liệu "
     "(experiments/prepare_data.py) để tạo dữ liệu cho hai miền còn lại theo "
     "phân phối Zipf (tuân thủ phương án dự phòng Mục 6 của kế hoạch).",
     "Hệ thống dùng ba bộ dữ liệu. Bộ phim là dữ liệu thật: MovieLens "
     "ml-latest-small, tải về thư mục data/raw/ml-latest-small/. Hai bộ còn "
     "lại — sản phẩm và tài liệu — được sinh theo phân phối Zipf bằng kịch "
     "bản experiments/prepare_data.py, vì không có bộ dữ liệu công khai nào "
     "cung cấp đồng thời đủ thuộc tính nội dung và đủ lịch sử tương tác cho "
     "hai miền này; phân phối Zipf được chọn để tái tạo đúng đặc tính đuôi "
     "dài của tương tác thực tế. Cùng kịch bản đó đảm nhận việc làm sạch dữ "
     "liệu."),
    # --- muc 2.1.2: ten thanh vien trong cau ve kien truc ---------------
    ("giúp từng thành viên phát triển song song: client (Linh), server và "
     "nhân gợi ý (Hoàng), còn dữ liệu và đánh giá (Hùng), đồng thời",
     "cho phép phát triển song song ba tầng giao diện, dịch vụ và dữ liệu, "
     "đồng thời"),
    # --- muc 2.1.3: ten thanh vien + moc tuan o cuoi doan ve luoc do CSDL
    ("tối ưu truy vấn cho module db.py và FastAPI của Hoàng ở Tuần 4.",
     "tối ưu truy vấn cho tầng truy cập dữ liệu db.py và cho server FastAPI."),
    # --- Bang 1.3 va Bang 2.1: moc tuan va ten thanh vien trong o bang --
    ("Thực nghiệm Tuần 5 (chống thiên lệch phổ biến)",
     "Thực nghiệm so sánh với baseline (chống thiên lệch phổ biến)"),
    ("Lưu nội dung cho TF-IDF của Linh",
     "Lưu nội dung nguồn cho mô-đun TF-IDF"),
    ("Ghi log API & đo latency Tuần 4–5",
     "Ghi log API & đo độ trễ phản hồi"),
    # --- muc 2.3 (ban cua Hung): moc M3, Tuan 4, "nhom truong" ----------
    ("hỗ trợ tự động import nhân dùng chung knn_core của nhóm trưởng nếu có",
     "tự động dùng nhân KNN chung knn_core khi khả dụng"),
    ("Thiết kế này đảm bảo module luôn chạy độc lập qua CLI đạt mốc M3 và dễ "
     "dàng tích hợp vào FastAPI ở Tuần 4.",
     "Thiết kế này đảm bảo module chạy độc lập được qua giao diện dòng lệnh, "
     "đồng thời tích hợp được vào tầng server FastAPI mà không phải sửa lõi "
     "thuật toán."),
    ("Module đã hỗ trợ đầy đủ 3 chế độ CLI (--mode recommend_users, "
     "recommend_items, evaluate) và vượt qua 10/10 bài kiểm thử đơn vị + "
     "kiểm thử biên (Tuần 4): xử lý",
     "Module hỗ trợ đầy đủ 3 chế độ CLI (--mode recommend_users, "
     "recommend_items, evaluate) và vượt qua 10/10 bài kiểm thử đơn vị cùng "
     "kiểm thử biên: xử lý"),
]


# ==========================================================================
# 3b) Sua so lieu SAI so voi ma nguon / du lieu that
# ==========================================================================
# Khac SUA_GIONG_TIEN_DO (sua van phong): day la cac cau noi SAI SU THAT ve
# he thong, phat hien khi doi chieu voi ma nguon.
#
# Cau o muc 2.4.1 mo ta hang IMPLICIT_WEIGHTS trong src/rec_document.py
# (download 1,0 · view 0,5 · bookmark 2,5), nhung hang do la THANG MAC DINH
# DU PHONG, chi duoc dung khi loi goi dua ten hanh vi ma khong kem trong so:
#
#     w = item.get("weight", IMPLICIT_WEIGHTS.get(action, 1.0))
#
# Duong chay that khong bao gio toi do. api/main.py dong 451 truyen vao mot
# dict {doc_id: weight} nen ham recommend() di nhanh isinstance(..., dict) va
# dung nguyen trong so cua du lieu. Ma trong so cua du lieu la thang khac,
# sinh o experiments/prepare_data.py dong 355:
#
#     action_weights = {"view": 1.0, "bookmark": 2.0, "download": 3.0}
#
# Dem truc tiep tren data/raw/documents/document_interactions_clean.csv:
# view 2.702 luot (weight 1,0) · bookmark 1.738 (2,0) · download 3.016 (3,0),
# tong 7.456 — khop Bang 2.4. Thuc nghiem cung dung thang nay, co nen log:
# experiments/run_experiments.py dong 644 cong np.log1p(row.weight).
#
# Nen muc 2.6.1 ("log(1 + weight) voi weight thuoc {1, 2, 3}") la DUNG, con
# muc 2.4.1 la SAI — va sai theo huong dao nguoc thu tu: no noi bookmark
# (2,5) manh hon download (1,0), trong khi du lieu that thi download (3) manh
# hon bookmark (2). Giu nguyen la hai muc cua quyen noi nguoc nhau.
SUA_SO_LIEU_SAI: list[tuple[str, str]] = [
    ("Hành vi tải file (download) được gán trọng số 1.0, xem trực tuyến "
     "(view) trọng số 0.5, và đánh dấu yêu thích (bookmark) trọng số 2.5 "
     "nhằm phản ánh mức độ gắn kết học thuật cao nhất.",
     "Mỗi hành vi được gán một trọng số tin cậy tăng dần theo mức gắn kết: "
     "xem trực tuyến (view) trọng số 1, đánh dấu để đọc lại (bookmark) trọng "
     "số 2, và tải tệp về máy (download) trọng số 3 — tải về là hành vi tốn "
     "công nhất nên được coi là tín hiệu quan tâm mạnh nhất. Trọng số này "
     "được ghi sẵn ở cột weight của tập dữ liệu, và là thang duy nhất mà cả "
     "server lẫn phần thực nghiệm sử dụng (mục 2.6.1); số lượt của từng hành "
     "vi xem ở bảng thống kê ba bộ dữ liệu tại mục 2.1.4."),
]


# ==========================================================================
# 4) Tieu muc 2.3.6 — ket qua thuc nghiem cua module goi y hang moi
# ==========================================================================
# Bang ket qua: tieu de cot, cac dong, va do rong cot (cm).
BANG_KET_QUA_23_HEADER = ["Mô hình", "RMSE", "MAE", "P@10", "NDCG@10", "Cov@10"]
BANG_KET_QUA_23_ROWS = [
    ["Random (ngẫu nhiên)", "1,8603", "1,5496", "0,0462", "0,0501", "61,25%"],
    ["Most-Popular (theo độ phổ biến)", "1,1604", "0,9891", "0,0154", "0,0111", "2,50%"],
    ["Content-based KNN + Hybrid (k = 37)", "0,8198", "0,6023", "0,1410", "0,1597", "32,25%"],
]
# Tong phai <= 16,5 cm — do rong khung chu cua quyen (A4, le 2,5/2,0 cm).
# Vuot qua la bang tran ra ngoai le phai khi mo bang Word.
BANG_KET_QUA_23_WIDTHS = [5.6, 2.0, 2.0, 2.0, 2.3, 2.3]
BANG_KET_QUA_23_CAPTION = (
    "Bảng 2.0. Kết quả của module gợi ý hàng mới trên tập holdout cold-start "
    "so với hai mốc tham chiếu"
)

KET_QUA_23: list[tuple[str, str]] = [
    ("h3", "2.3.6. Kết quả thực nghiệm của module"),
    ("p",
     "Module được đánh giá theo kịch bản holdout mô phỏng đúng tình huống "
     "hàng mới ra mắt: chọn 39 sản phẩm đang có đủ tương tác, ẩn toàn bộ 711 "
     "lượt tương tác của chúng khỏi tập huấn luyện để chúng trở thành sản "
     "phẩm 0 tương tác, rồi yêu cầu mô hình làm cả hai việc — tìm khách hàng "
     "tiềm năng cho từng sản phẩm (chiều Item → Users) và dự đoán mức độ quan "
     "tâm của người dùng với chúng (chiều User → Item). Hai nhóm độ đo được "
     "dùng tương ứng: Precision@10, Recall@10, NDCG@10 và Coverage@10 cho "
     "chất lượng xếp hạng; RMSE và MAE cho sai số dự đoán điểm. Hai mốc tham "
     "chiếu là gợi ý ngẫu nhiên (Random) và gợi ý theo độ phổ biến "
     "(Most-Popular), chạy trên đúng tập kiểm thử đó."),
    ("TABLE", ""),  # cho dat bang ket qua
    ("p",
     "Số liệu cho thấy đúng chỗ mà lọc theo nội dung có giá trị. Most-Popular "
     "dự đoán điểm khá hơn ngẫu nhiên (RMSE 1,1604 so với 1,8603) nhưng xếp "
     "hạng thì gần như vô dụng trên bài toán này: NDCG@10 chỉ 0,0111, còn "
     "thấp hơn cả gợi ý ngẫu nhiên, vì nhóm khách hàng tích cực nhất của toàn "
     "hệ thống không trùng với phân khúc của từng mặt hàng mới cụ thể. Mô "
     "hình đề xuất đạt NDCG@10 0,1597 — gấp 14,4 lần Most-Popular và 3,2 lần "
     "Random — đồng thời hạ RMSE xuống 0,8198 và MAE xuống 0,6023, tức sai số "
     "dự đoán trung bình dưới 0,61 sao trên thang 5 sao. Độ bao phủ danh mục "
     "32,25% cũng cho thấy mô hình không dồn gợi ý vào một nhóm sản phẩm hẹp "
     "như Most-Popular (chỉ 2,50%)."),
    ("p",
     "Về tham số k, phép quét 26 giá trị k lẻ từ 1 đến 51 trên cùng tập "
     "holdout (chi tiết ở mục 2.6.5) cho thấy hai quy luật trái chiều. Sai số "
     "dự đoán điểm xuống thấp nhất rất sớm — tại k = 5 với RMSE 0,8076 — rồi "
     "đi ngang quanh 0,8198 từ k ≈ 11 trở lên, vì tập láng giềng có độ tương "
     "đồng dương của một sản phẩm chỉ gồm vài chục mục, tăng k thêm cũng "
     "không lấy được láng giềng nào mới. Chất lượng xếp hạng thì ngược lại, "
     "tăng dần tới k = 37 (NDCG@10 0,1597) vì nhiều láng giềng hơn giúp cộng "
     "dồn tín hiệu từ nhiều sản phẩm cũ, nhưng đổi lại độ bao phủ giảm từ "
     "53,25% ở k = 5 xuống còn 32,25%. Giá trị mặc định trong mã nguồn đặt ở "
     "k = 15 (tham số k_neighbors của NewItemRecommender): mức này đạt RMSE "
     "0,8201, chỉ kém mức tốt nhất 0,0125, mà vẫn giữ được độ bao phủ 47,00% "
     "— một đánh đổi hợp lý cho hệ thống phải giới thiệu hàng mới chứ không "
     "phải chỉ xếp hạng cho đúng."),
    ("p",
     "Về tốc độ, nhờ ma trận tương đồng nội dung của 500 sản phẩm được tính "
     "trước một lần lúc nạp mô hình, mỗi truy vấn tìm khách hàng tiềm năng "
     "cho một mặt hàng mới chỉ mất 0,696 ms (mục 2.6.6) — đủ nhanh để phục vụ "
     "trực tiếp qua endpoint /recommend/newitem, không cần hàng đợi xử lý nền."),
]


# ==========================================================================
# 5) Tieu muc 2.4.4 — xu ly phan hoi tiem an va lop DocumentRecommender
# ==========================================================================
# Tieu muc nay DA CO trong docs/BaoCao_Phan_Linh.docx (tieu de + 1 doan) ma
# chua duoc ghep sang quyen — giong truong hop muc 2.3 cua Hung. Giu nguyen
# y va cach dat van de cua Linh, nhung:
#
# * Cong thuc trong ban cua Linh ghi "Score(u, c) = sum(w_d * sim(c, d))",
#   THIEU MAU SO. Doc src/knn_core.py (KNNIndex.recommend) thi thay dong
#   "score = (S * w[:, None]).sum(axis=0) / max(w.sum(), EPS)" — tuc la
#   trung binh CO TRONG SO, khong phai tong co trong so. Chep y nguyen la
#   mang mot cong thuc sai vao quyen, nen dung lai cho dung code.
# * Ban cua Linh viet cong thuc bang chu ASCII, trong khi ca quyen dung OMML
#   co so hieu. Dung lai thanh OMML so (2.5).
# * Bo sung nguong min_sim va co che _fallback_popular — hai chi tiet co
#   trong code ma ca quyen chua noi o dau.
#
# So hieu cong thuc (2.5) dat tay: script khong co buoc danh so lai cong
# thuc (chi danh so lai caption hinh/bang). Chuong 2 dang dung tới (2.4) o
# muc 2.3 nen (2.5) la so ke tiep. Them cong thuc moi vao giua chuong thi
# phai doi tay cac so sau no.
MUC_244_SO_CONG_THUC = "(2.5)"

MUC_244_TIEU_DE = (
    "2.4.4. Xử lý phản hồi tiềm ẩn và thiết kế lớp DocumentRecommender"
)

# Dau nhan ban noi dung cua tieu muc 2.4.4. Buoc ghep so chuoi nay de biet
# quyen dang giu ban MOI NHAT hay mot ban cu: chi kiem tra "da co 2.4.4" thi
# sua van ban o day xong chay lai script se khong co tac dung gi, ban cu nam
# trong .docx o lai mai. Doi van ban cua 2.4.4 thi doi luon chuoi nay.
MUC_244_DAU_NHAN = "ánh xạ {mã tài liệu: trọng số}"

MUC_244_TRUOC_CONG_THUC = [
    "Lớp DocumentRecommender tại src/rec_document.py không tự cài lại KNN mà "
    "bọc quanh nhân KNNIndex dùng chung: lớp này lo phần biểu diễn tài liệu "
    "(TF-IDF rồi TruncatedSVD như hai tiểu mục trên) và phần quy đổi hành vi "
    "người dùng thành trọng số quan tâm, còn việc tính độ tương đồng, tìm "
    "láng giềng và xếp hạng thì gọi xuống nhân. Trọng số quan tâm của mỗi "
    "tài liệu trong lịch sử lấy trực tiếp từ cột weight của bảng tương tác — "
    "xem 1, đánh dấu 2, tải về 3 như mục 2.4.1 — theo đúng đường chạy thật "
    "của hệ thống: server đọc lịch sử từ cơ sở dữ liệu rồi truyền vào dưới "
    "dạng ánh xạ {mã tài liệu: trọng số}. Hằng IMPLICIT_WEIGHTS khai báo "
    "trong cùng tệp chỉ là thang mặc định dự phòng, dùng khi lời gọi đưa tên "
    "hành vi mà không kèm trọng số.",

    "Điểm phù hợp của một tài liệu ứng viên c với người dùng u là trung bình "
    "có trọng số của độ tương đồng giữa c và từng tài liệu d trong lịch sử "
    "tương tác H(u):",
]

MUC_244_SAU_CONG_THUC = [
    "Mẫu số là chi tiết dễ bỏ qua nhưng cần thiết. Nếu chỉ lấy tổng ở tử số "
    "thì người dùng có lịch sử dài tự nhiên được điểm cao hơn, và điểm của "
    "hai người dùng khác nhau không còn so sánh được với nhau; chia cho tổng "
    "trọng số đưa điểm về lại đúng thang [0, 1] của độ tương đồng Cosine. "
    "Ngoài ra nhân KNN chỉ cộng dồn những láng giềng đạt ngưỡng tương đồng "
    "min_sim (module này đặt 0,05): tài liệu gần như không liên quan bị loại "
    "hẳn thay vì góp một lượng nhiễu nhỏ vào điểm của mọi ứng viên.",

    "Cùng lúc tính điểm, module xác định tài liệu d* trong lịch sử có đóng "
    "góp lớn nhất để sinh lời giải thích lấy đúng con số mà mô hình đã dùng, "
    "dạng: “Vì bạn đã quan tâm đến ‘Giáo trình Mạng máy tính’ (độ tương đồng "
    "nội dung: 68,4%)”. Trường hợp lịch sử của người dùng không có tài liệu "
    "nào nằm trong danh mục đã học, module trả về danh sách phổ biến nhất qua "
    "_fallback_popular thay vì trả danh sách rỗng — giữ đúng yêu cầu hệ thống "
    "không bao giờ trả về kết quả trống.",
]


def dung_muc_244(doc) -> None:
    """
    Dựng tiểu mục 2.4.4 vào một tài liệu (thường là tài liệu tạm).

    Các hàm ``add_*`` dùng chung chỉ biết thêm vào CUỐI một Document, nên
    bước ghép dựng mục này ở tài liệu tạm rồi mới dời phần tử XML vào đúng
    chỗ trong quyển.
    """
    from experiments.docx_utils import (
        add_body,
        add_heading_h3,
        add_omml_equation,
        m_frac,
        m_omath,
        m_paren,
        m_sub,
        m_sum,
        mr,
    )

    add_heading_h3(doc, MUC_244_TIEU_DE)
    for doan in MUC_244_TRUOC_CONG_THUC:
        add_body(doc, doan)

    # Score(u, c) = [ sum_{d in H(u)} w_d · sim(c, d) ] / [ sum_{d in H(u)} w_d ]
    eq = m_omath(
        mr("Score"),
        m_paren(mr("u, c")),
        mr(" = "),
        m_frac(
            m_sum(
                [mr("d ∈ H"), m_paren(mr("u"))],
                [
                    m_sub(mr("w"), mr("d")),
                    mr(" · "),
                    mr("sim"),
                    m_paren(mr("c, d")),
                ],
            ),
            m_sum(
                [mr("d ∈ H"), m_paren(mr("u"))],
                [m_sub(mr("w"), mr("d"))],
            ),
        ),
    )
    add_omml_equation(doc, eq, MUC_244_SO_CONG_THUC)

    for doan in MUC_244_SAU_CONG_THUC:
        add_body(doc, doan)
