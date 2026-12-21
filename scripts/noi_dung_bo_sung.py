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


# ==========================================================================
# 3c) Sua cac diem MAU THUAN giua hai muc cua chinh quyen bao cao
# ==========================================================================
# Khac hai nhom tren: day khong phai van phong, cung khong phai mot cau don
# le sai so voi ma nguon, ma la HAI CHO TRONG QUYEN NOI NGUOC NHAU. Nguoi
# doc doi chieu hai muc se thay he thong duoc mo ta thanh hai he khac nhau.
#
# Can cu cho tung cap, doi chieu truc tiep ma nguon:
#
# a) So chieu TruncatedSVD. api/main.py dong 203 nap mo hinh tai lieu voi
#    n_components=50, va ALGO_CHOICES ghi "TF-IDF + TruncatedSVD(50) +
#    Cosine (mac dinh)". Mac dinh cua lop DocumentRecommender
#    (src/rec_document.py dong 81) cung la 50. Nhung muc 1.3.5c viet
#    "100-200 chieu" con muc 2.6.6 ket luan do tre "sau khi giam ve 100
#    chieu" — con so 100 do lay tu
#    experiments/results/experiment_results.json, khoa
#    "TF-IDF + SVD(100) KNN", tuc la MOT BIEN THE DOI CHUNG chu khong phai
#    cau hinh van hanh. Khong sua duoc so do thanh 50 (phai chay lai toan bo
#    thuc nghiem), nen cach dung la noi ro no la bien the doi chung.
#
# b) Trich dan [10]. [10] la Cover & Hart 1967 — bai bao goc ve Nearest
#    Neighbor, khong he noi toi HNSW/FAISS/LSH (deu ra doi sau 2010). Chuyen
#    [10] len muc 1.2.1 la cho gioi thieu y tuong KNN, va bo sung hai nguon
#    ANN that lam [15], [16]. Tien the: [14] (Pazzani & Billsus) trong danh
#    muc ma khong doan nao trich — gan vao muc 1.3.2 dung chu de cua no.
#
# c) Thang trong so phan hoi ngam. Buoc 1h2 da sua muc 2.4.1 cho dung ma
#    nguon, nhung cau moi van de nguoi doc hieu la server va thuc nghiem
#    dung y het nhau, trong khi experiments/run_experiments.py dong 644 con
#    cong them np.log1p(). Noi tach bach: cung mot thang {1, 2, 3}, thuc
#    nghiem co them buoc lam muot.
SUA_MAU_THUAN: list[tuple[str, str]] = [
    # --- muc 2.1.2: cau dan vao bang endpoint ---------------------------
    ("Giao tiếp giữa client và server qua REST API trả về dữ liệu dạng "
     "JSON. Các endpoint chính:",
     "Giao tiếp giữa client và server qua REST API trả về dữ liệu dạng "
     "JSON. Bảng dưới đây liệt kê toàn bộ endpoint theo đúng khai báo trong "
     "api/main.py: năm endpoint đầu là thiết kế chính của hệ thống, endpoint "
     "hàng mới phục vụ riêng bài toán cold-start, ba endpoint theo tab phục "
     "vụ trực tiếp giao diện web, và nhóm endpoint trạng thái để client dò "
     "xem server có sống hay không. Sáu endpoint đầu đều có thêm một bản sao "
     "dưới tiền tố /api (ví dụ /rating và /api/rating); phần diễn giải ở các "
     "mục sau viết ở dạng không có tiền tố."),

    # --- muc 1.2.1: dua [10] ve dung cho gioi thieu KNN ------------------
    ("Ý tưởng cốt lõi của KNN dựa trên tiên đề hình học:",
     "Ý tưởng cốt lõi của KNN — được Cover và Hart hình thức hóa từ năm "
     "1967 [10] — dựa trên tiên đề hình học:"),

    # --- muc 1.3.2: gan [14] vao dung chu de cua no ----------------------
    ("tương tự các vật phẩm người dùng từng thích trong quá khứ. Thông tin "
     "văn bản",
     "tương tự các vật phẩm người dùng từng thích trong quá khứ [14]. Thông "
     "tin văn bản"),

    # --- muc 1.3.5c: do phuc tap KNN khong phai noi dung cua [10] --------
    ("đối với Item-based KNN [8], [10].",
     "đối với Item-based KNN [2], [8]."),

    # --- muc 1.3.5c: so chieu SVD + nguon that cho ANN -------------------
    ("giảm chiều đặc trưng TF-IDF bằng TruncatedSVD (về 100–200 chiều) đối "
     "với module tài liệu",
     "giảm chiều đặc trưng TF-IDF bằng TruncatedSVD (hệ thống đặt mặc định "
     "50 chiều, xem mục 2.4.3) đối với module tài liệu"),
    ("ANN như HNSW, FAISS, LSH) để đạt độ phức tạp truy vấn gần O(log N) "
     "[10].",
     "ANN như HNSW [15], FAISS [16], LSH) để đạt độ phức tạp truy vấn gần "
     "O(log N)."),

    # --- muc 2.4.1: tach bach thang cua server va cua thuc nghiem --------
    ("được ghi sẵn ở cột weight của tập dữ liệu, và là thang duy nhất mà cả "
     "server lẫn phần thực nghiệm sử dụng (mục 2.6.1); số lượt",
     "được ghi sẵn ở cột weight của tập dữ liệu. Server dùng trực tiếp thang "
     "này khi tính điểm quan tâm; phần thực nghiệm ở mục 2.6.1 vẫn dựa trên "
     "đúng thang đó nhưng cộng thêm một bước làm mượt log(1 + weight) để thu "
     "hẹp khoảng cách giữa ba mức. Số lượt"),

    # --- muc 2.4.3 va 2.6.6: thong nhat so chieu SVD ---------------------
    ("Thuật toán TruncatedSVD (LSA) được tích hợp để nén ma trận đặc trưng "
     "về 50 chiều tiềm ẩn giàu thông tin nhất.",
     "Thuật toán TruncatedSVD (LSA) được tích hợp để nén ma trận đặc trưng "
     "về 50 chiều tiềm ẩn giàu thông tin nhất — đây là cấu hình vận hành mặc "
     "định của hệ thống, khai báo ở src/rec_document.py và được api/main.py "
     "nạp đúng như vậy; mốc 100 chiều chỉ là một biến thể đối chứng của phần "
     "thực nghiệm (mục 2.6.6)."),
    ("và module Tài liệu sau khi giảm về 100 chiều bằng TruncatedSVD (dựng "
     "hết 81.1 ms) đạt độ trễ truy vấn chỉ 0.064 ms, sẵn sàng phục vụ đồng "
     "thời nhiều kết nối FastAPI.",
     "và module Tài liệu — số đo lấy trên biến thể đối chứng TruncatedSVD "
     "100 chiều (dựng hết 81.1 ms) — đạt độ trễ truy vấn chỉ 0.064 ms, sẵn "
     "sàng phục vụ đồng thời nhiều kết nối FastAPI. Cấu hình vận hành mặc "
     "định của hệ thống còn nén mạnh hơn, chỉ 50 chiều (mục 2.4.3), nên độ "
     "trễ thực tế không cao hơn con số vừa nêu."),
]


# ==========================================================================
# 3d) Bang endpoint o muc 2.1.2 — viet lai cho khop api/main.py
# ==========================================================================
# Bang cu chi liet ke 5 endpoint va deu ghi kem tien to /api, trong khi phan
# dien giai o muc 2.2.6 / 2.3.6 lai goi ten dang khong tien to va con nhac
# toi hai endpoint khong co trong bang (/recommend/new-item va ba endpoint
# theo tab). Lay dang KHONG tien to lam dang chinh vi do la dang client goi
# that (client/app.js dong 584), roi noi ro o cau dan vao bang rang moi
# endpoint deu co ban sao duoi /api.
BANG_ENDPOINT_HEADER = ["Endpoint", "Chức năng", "Phương thức"]
BANG_ENDPOINT_ROWS = [
    ["/recommend/user/{user_id}",
     "Gợi ý cá nhân hóa cho một người dùng (tham số domain, n, algo)", "GET"],
    ["/recommend/item/{item_id}",
     "Các mục tương tự một mục đang xem (tham số domain, n)", "GET"],
    ["/rating", "Ghi nhận đánh giá tường minh (user, item, điểm)", "POST"],
    ["/download", "Ghi nhận lượt tải — phản hồi tiềm ẩn", "POST"],
    ["/metrics", "Trả về độ đo chất lượng và độ trễ hiện tại", "GET"],
    ["/recommend/new-item",
     "Tìm top-k khách hàng tiềm năng cho một mặt hàng mới", "GET"],
    ["/recommend/{domain} — domain ∈ {movie, document, newitem}",
     "Gợi ý top-N cho từng tab của giao diện web", "GET"],
    ["/ · /health · /users",
     "Trạng thái server và danh sách người dùng để client dò", "GET"],
]


# ==========================================================================
# 3e) Hai tai lieu tham khao bo sung cho phan ANN (muc 1.3.5c)
# ==========================================================================
TAI_LIEU_BO_SUNG: list[str] = [
    "[15] Y. A. Malkov and D. A. Yashunin, “Efficient and Robust Approximate "
    "Nearest Neighbor Search Using Hierarchical Navigable Small World "
    "Graphs,” IEEE Trans. Pattern Anal. Mach. Intell., vol. 42, no. 4, "
    "pp. 824–836, Apr. 2020.",
    "[16] J. Johnson, M. Douze, and H. Jégou, “Billion-Scale Similarity "
    "Search with GPUs,” IEEE Trans. Big Data, vol. 7, no. 3, pp. 535–547, "
    "Jul. 2021.",
]


# ==========================================================================
# 3f) Muc 1.2.6 — thay vi du trung lap bang vi du phan lop Euclidean
# ==========================================================================
# Muc 1.2.6 va muc 1.3.3c dang la MOT vi du ke hai lan: deu la ma tran 5x5,
# deu la User-based KNN, deu dung Pearson co khu trung binh, deu k = 2, chi
# khac bo so (ra 1,97 sao va 4,97 sao). Doc lien hai muc thay thua han mot
# trang ma khong them y nao.
#
# Giu vi du Pearson o 1.3.3c vi do moi la cho cua no (muc "Loc cong tac
# User-based"), con 1.2.6 nam trong muc 1.2 "Thuat toan KNN" noi chung nen
# viet lai thanh vi du PHAN LOP bang khoang cach Euclidean — dung dang
# nguyen ban cua KNN, dung ma gia 6 buoc o muc 1.2.1, va minh hoa duoc hai
# thu ma 1.3.3c khong minh hoa duoc: KNN co trong so 1/d^2 va anh huong cua
# tham so k (muc 1.2.3).
#
# Bo so chon de k = 1 cho nhan KHAC k = 3: lang gieng gan nhat S6 thuoc
# thieu so. Nho vay vi du noi duoc y "k = 1 qua khop". Moi con so trong
# phan nay doi chieu bang src.similarity.euclidean:
#
#     d(Q,S1)=0,4301  d(Q,S2)=0,2500  d(Q,S3)=0,3041
#     d(Q,S4)=0,3354  d(Q,S5)=0,4301  d(Q,S6)=0,2236
VI_DU_126_TIEU_DE = ("1.2.6. Ví dụ tính toán thủ công: phân lớp KNN với "
                     "khoảng cách Euclidean")

BANG_VI_DU_126_CAPTION = ("Bảng 1.0. Sáu mẫu huấn luyện và khoảng cách "
                          "Euclidean tới mặt hàng cần phân lớp Q")
BANG_VI_DU_126_HEADER = ["Mẫu", "Giá (Min-Max)", "Điểm đánh giá",
                         "Danh mục", "d(Q, Sᵢ)"]
BANG_VI_DU_126_ROWS = [
    ["S1", "0,80", "0,90", "Điện tử", "0,4301"],
    ["S2", "0,75", "0,70", "Điện tử", "0,2500"],
    ["S3", "0,60", "0,85", "Điện tử", "0,3041"],
    ["S4", "0,25", "0,40", "Gia dụng", "0,3354"],
    ["S5", "0,30", "0,20", "Gia dụng", "0,4301"],
    ["S6", "0,45", "0,35", "Gia dụng", "0,2236"],
]
# Tong <= 16,5 cm (khung chu A4, le 2,5 / 2,0 cm).
BANG_VI_DU_126_WIDTHS = [2.0, 3.6, 3.6, 3.3, 3.0]

VI_DU_126: list[tuple[str, str]] = [
    ("p",
     "Ví dụ dưới đây chạy đúng sáu bước của mã giả ở mục 1.2.1 trên bài "
     "toán phân lớp — dạng nguyên bản của KNN — với khoảng cách Euclidean. "
     "Biến thể dự đoán điểm số bằng hệ số tương quan Pearson có khử trung "
     "bình, tức dạng mà hệ gợi ý thực sự dùng, được tính tay đầy đủ ở mục "
     "1.3.3c nên không nhắc lại ở đây."),
    ("p",
     "Xét sáu mặt hàng đã biết danh mục, mỗi mặt hàng mô tả bằng hai thuộc "
     "tính số đã chuẩn hóa Min-Max về đoạn [0, 1] theo đúng bước tiền xử lý "
     "ở mục 1.2.3: giá bán và điểm đánh giá trung bình. Cần xác định danh "
     "mục cho một mặt hàng mới Q có vector đặc trưng (0,55; 0,55)."),
    ("TABLE", ""),
    ("p",
     "Bước 1 — tính khoảng cách. Với hai thuộc tính, công thức Euclidean "
     "rút gọn thành d(Q, Sᵢ) = căn bậc hai của [(q₁ − sᵢ₁)² + (q₂ − sᵢ₂)²]. "
     "Lấy S6 làm ví dụ: d = căn của [(0,55 − 0,45)² + (0,55 − 0,35)²] = căn "
     "của (0,01 + 0,04) = căn của 0,05 = 0,2236. Cột cuối của bảng trên là "
     "kết quả của cả sáu phép tính, đối chiếu khớp với hàm euclidean trong "
     "src/similarity.py."),
    ("p",
     "Bước 2 — sắp xếp tăng dần theo khoảng cách rồi lấy k = 3 mẫu đầu "
     "tiên: S6 (0,2236 · Gia dụng), S2 (0,2500 · Điện tử) và S3 (0,3041 · "
     "Điện tử)."),
    ("p",
     "Bước 3 — bỏ phiếu đa số. Trong ba láng giềng có hai phiếu Điện tử và "
     "một phiếu Gia dụng, nên Q được gán nhãn Điện tử."),
    ("p",
     "Bước 4 — bỏ phiếu có trọng số nghịch đảo bình phương khoảng cách (mục "
     "1.2.3), wᵢ = 1 / dᵢ². Trọng số của ba láng giềng lần lượt là 20,00 "
     "(S6), 16,00 (S2) và 10,81 (S3). Cộng theo nhãn: Điện tử được 16,00 + "
     "10,81 = 26,81 điểm, Gia dụng được 20,00 điểm. Kết luận vẫn là Điện "
     "tử, nhưng khoảng cách giữa hai nhãn thu hẹp rõ rệt vì S6 tuy thuộc "
     "phe thiểu số lại là mẫu gần Q nhất."),
    ("p",
     "Nhận xét. Ví dụ này cho thấy rất rõ vai trò của tham số k đã nêu ở "
     "mục 1.2.3. Nếu chọn k = 1 thì chỉ còn S6 được xét và Q bị gán nhãn "
     "Gia dụng — đúng kiểu quá khớp, mô hình nghe theo duy nhất một điểm dữ "
     "liệu gần nhất. Tăng lên k = 3 hay k = 5 đều cho nhãn Điện tử, ổn định "
     "hơn hẳn. Đây cũng là lý do đồ án không cố định k mà quét cả dải k = "
     "1, 3, 5, …, 51 rồi chọn theo kết quả thực nghiệm (mục 2.6.5)."),
]

# Cau dan o 1.3.3c, de nguoi doc thay hai vi du bo sung nhau chu khong trung
# nhau. Them vao SUA_MAU_THUAN nen chay lai nhieu lan van dung.
#
# CHU Y: cum CU khong duoc la chuoi con cua cum MOI, neu khong chay lai
# script lan hai se chen them mot lan nua. Vi vay cau moi viet "O day xet
# mot ma tran..." chu khong giu nguyen "Xet ma tran...".
SUA_MAU_THUAN.append((
    "Xét ma trận đánh giá thu nhỏ gồm 5 người dùng (U1–U5) và 5 bộ phim "
    "(M1–M5) với thang điểm 1–5",
    "Mục 1.2.6 đã chạy tay KNN ở dạng phân lớp nguyên bản; phần này chạy "
    "tay đúng biến thể mà hệ gợi ý sử dụng — dự đoán điểm số có khử trung "
    "bình. Ở đây xét một ma trận đánh giá thu nhỏ gồm 5 người dùng (U1–U5) "
    "và 5 bộ phim (M1–M5), thang điểm 1–5",
))


# ==========================================================================
# 3g) Bien tap lai van phong muc 1.1 - 1.2.5
# ==========================================================================
# Phan dau Chuong 1 viet dac chu: moi tieu muc gan nhu chi co mot doan dai,
# ben trong la danh sach khai niem "(1)... (2)... (3)..." khong giai thich vi
# sao. Tu muc 1.3 tro di thi nguoc lai — cau ngan, co so lieu that, co dan ve
# ma nguon. Doc het quyen thay ro hai giong van khac nhau.
#
# Moi phan tu: (doan CU nguyen van, [cac doan MOI]). Mot doan cu co the tach
# thanh nhieu doan moi — do chinh la viec can lam o day.
#
# Nguyen tac khi viet lai: khong them mot y nao khong kiem chung duoc. Moi
# con so va moi ten tep nhac toi deu doi chieu ma nguon:
#   * chin ham do trong src/similarity.py (sau cho vector dac, ba cho ma
#     tran thua) — dung danh sach da liet ke o muc 2.1.5;
#   * Min-Max va Z-score trong src/preprocess.py;
#   * dai quet k = 1, 3, 5, ..., 51 (muc 2.6.5);
#   * 100.836 luot danh gia, 400 tai lieu, 5.000 tu khoa TF-IDF, 50 chieu
#     sau TruncatedSVD (muc 2.1.4 va 2.4.3).
VAN_PHONG_C1: list[tuple[str, list[str]]] = [
    # ---------------------------------------------------------------- 1.1.1
    ("Trí tuệ nhân tạo (Artificial Intelligence - AI) là một ngành khoa học "
     "máy tính liên ngành rộng lớn, tập trung vào việc nghiên cứu, thiết kế "
     "và phát triển các hệ thống hoặc máy móc có khả năng mô phỏng các quá "
     "trình nhận thức, suy luận, học hỏi, thích nghi và giải quyết vấn đề "
     "tương tự như trí tuệ con người. Khái niệm này được đề xuất chính thức "
     "lần đầu tiên vào năm 1956 tại Hội nghị Dartmouth bởi John McCarthy "
     "cùng các nhà khoa học tiên phong như Marvin Minsky, Nathaniel "
     "Rochester và Claude Shannon. Kể từ đó, AI đã trải qua nhiều giai đoạn "
     "chuyển biến mạnh mẽ, từ các hệ thống chuyên gia dựa trên luật suy diễn "
     "logic hình thức (Symbolic AI) sang các hệ thống định hướng dữ liệu "
     "hiện đại có khả năng tự động học hỏi từ thông tin thực nghiệm quy mô "
     "lớn.",
     ["Trí tuệ nhân tạo (Artificial Intelligence – AI) là ngành khoa học máy "
      "tính nghiên cứu cách làm cho máy thực hiện được những việc mà trước "
      "đây phải có trí tuệ con người mới làm được: nhận thức, suy luận, học "
      "hỏi, thích nghi và giải quyết vấn đề. Tên gọi này ra đời năm 1956 tại "
      "Hội nghị Dartmouth, do John McCarthy đề xuất cùng Marvin Minsky, "
      "Nathaniel Rochester và Claude Shannon.",
      "Bảy mươi năm qua, trọng tâm của ngành đã dịch chuyển một lần rất rõ. "
      "Giai đoạn đầu, tri thức do con người viết sẵn thành luật suy diễn "
      "hình thức và máy chỉ chạy lại những luật đó (Symbolic AI). Giai đoạn "
      "hiện nay thì ngược lại: con người cung cấp dữ liệu, máy tự rút ra quy "
      "luật. Hệ gợi ý của đồ án thuộc hẳn về hướng thứ hai — không có dòng "
      "mã nào quy định sẵn rằng người thích phim hành động thì phải được gợi "
      "ý phim hành động; mọi quy luật đều rút ra từ 100.836 lượt đánh giá có "
      "thật."]),

    ("Để nắm bắt đúng bản chất kỹ thuật, cần phân biệt rõ ba khái niệm có "
     "mối quan hệ thứ bậc chặt chẽ: Trí tuệ nhân tạo (AI), Học máy (Machine "
     "Learning - ML) và Học sâu (Deep Learning - DL). Trí tuệ nhân tạo là "
     "tập hợp bao quát nhất, đại diện cho mọi phương pháp cho phép máy tính "
     "bắt chước hành vi thông minh. Học máy là tập con cốt lõi của AI, dựa "
     "trên nguyên lý cung cấp dữ liệu mẫu để thuật toán tự động tìm ra các "
     "quy luật tiềm ẩn mà không cần lập trình thủ công từng luật xử lý. Học "
     "sâu lại là tập con chuyên sâu của học máy, ứng dụng kiến trúc mạng "
     "nơ-ron nhân tạo nhiều tầng (Deep Neural Networks) để tự động trích "
     "xuất các đặc trưng trừu tượng từ dữ liệu phi cấu trúc như hình ảnh, âm "
     "thanh hay văn bản.",
     ["Ba khái niệm hay bị dùng lẫn nhau là Trí tuệ nhân tạo, Học máy "
      "(Machine Learning – ML) và Học sâu (Deep Learning – DL). Thực ra "
      "chúng lồng vào nhau theo thứ bậc. AI là vòng ngoài cùng, gồm mọi cách "
      "làm cho máy hành xử thông minh, kể cả hệ thống luật viết tay. Học máy "
      "là vòng kế tiếp: thay vì viết luật, ta đưa dữ liệu mẫu để thuật toán "
      "tự tìm quy luật. Học sâu là vòng trong cùng, dùng mạng nơ-ron nhiều "
      "tầng để tự trích xuất đặc trưng từ dữ liệu phi cấu trúc như hình ảnh, "
      "âm thanh hay văn bản.",
      "KNN nằm ở vòng giữa — là học máy nhưng không phải học sâu. Khác biệt "
      "đó quyết định tính chất mà đồ án cần: mạng nơ-ron nhiều tầng cho độ "
      "chính xác cao nhưng không nói được vì sao, còn KNN thì mỗi kết quả "
      "đều truy ngược được về một láng giềng cụ thể."]),

    ("Các nhánh nghiên cứu chủ đạo của AI hiện đại bao gồm: (1) Xử lý ngôn "
     "ngữ tự nhiên (NLP) phục vụ việc đọc hiểu và phân tích văn bản; (2) Thị "
     "giác máy tính (Computer Vision) giúp máy trích xuất thông tin thị "
     "giác; (3) Hệ chuyên gia và biểu diễn tri thức; (4) Khai phá dữ liệu và "
     "Học máy; và (5) Hệ thống gợi ý (Recommender Systems) — nhánh ứng dụng "
     "thực tiễn giải quyết trực tiếp thách thức 'quá tải thông tin' trên "
     "không gian mạng.",
     ["AI hiện đại có nhiều nhánh: xử lý ngôn ngữ tự nhiên lo việc đọc hiểu "
      "và phân tích văn bản, thị giác máy tính lo việc trích xuất thông tin "
      "từ ảnh, hệ chuyên gia lo việc biểu diễn tri thức, khai phá dữ liệu lo "
      "việc tìm quy luật trong kho dữ liệu lớn, và hệ thống gợi ý "
      "(recommender systems) lo bài toán quá tải thông tin. Đồ án này nằm ở "
      "nhánh cuối.",
      "Ranh giới giữa các nhánh không tách bạch như danh sách trên gợi ý. "
      "Riêng module gợi ý tài liệu của đồ án đã phải mượn kỹ thuật biểu diễn "
      "văn bản TF-IDF của xử lý ngôn ngữ tự nhiên để mô tả 400 tài liệu, "
      "trước khi phần thuật toán gợi ý bắt đầu tìm láng giềng."]),

    # ---------------------------------------------------------------- 1.1.2
    ("Học máy (Machine Learning) được định nghĩa kinh điển bởi Tom Mitchell: "
     "'Một chương trình máy tính được xem là học từ kinh nghiệm E đối với "
     "một lớp tác vụ T và độ đo hiệu năng P, nếu hiệu năng của nó đối với "
     "các tác vụ trong T, được đo bởi P, cải thiện dần theo kinh nghiệm E'. "
     "Dựa trên cách thức tiếp nhận dữ liệu và phản hồi, học máy được chia "
     "thành ba nhánh kinh điển: Học có giám sát (Supervised Learning với hai "
     "bài toán Phân lớp và Hồi quy); Học không giám sát (Unsupervised "
     "Learning với bài toán Gom cụm và Giảm chiều dữ liệu); và Học tăng "
     "cường (Reinforcement Learning dựa trên tương tác tác tử - môi "
     "trường).",
     ["Định nghĩa kinh điển về học máy là của Tom Mitchell: 'Một chương "
      "trình máy tính được xem là học từ kinh nghiệm E đối với một lớp tác "
      "vụ T và độ đo hiệu năng P, nếu hiệu năng của nó đối với các tác vụ "
      "trong T, được đo bởi P, cải thiện dần theo kinh nghiệm E'. Định nghĩa "
      "này buộc người làm phải nói rõ cả ba thành phần. Với đồ án: T là dự "
      "đoán mức độ quan tâm của một người dùng với một mục họ chưa xem, E là "
      "lịch sử tương tác đã thu thập được, còn P là bộ độ đo RMSE, MAE, "
      "Precision@10 và NDCG@10 trình bày ở mục 1.3.6.",
      "Theo cách dữ liệu được cung cấp, học máy chia thành ba nhánh. Học có "
      "giám sát (supervised learning) có sẵn đáp án đúng cho từng mẫu, gồm "
      "bài toán phân lớp và bài toán hồi quy. Học không giám sát "
      "(unsupervised learning) không có đáp án, gồm gom cụm và giảm chiều dữ "
      "liệu. Học tăng cường (reinforcement learning) không có đáp án sẵn mà "
      "học dần qua thưởng phạt khi tác tử tương tác với môi trường."]),

    ("Vị trí của thuật toán K-Nearest Neighbors (KNN): KNN là một giải thuật "
     "học máy có giám sát thuộc nhóm phi tham số (non-parametric) và học "
     "lười biếng (lazy learning). KNN giải quyết cả hai bài toán: Phân lớp "
     "(Majority Voting) và Hồi quy (dự đoán rating trong hệ gợi ý). Tính "
     "trực quan, minh bạch và khả năng giải thích rõ ràng giúp KNN trở thành "
     "giải thuật kinh điển và nền tảng trong cả nghiên cứu lẫn ứng dụng công "
     "nghiệp.",
     ["KNN thuộc nhánh học có giám sát, và trong nhánh đó nó thuộc nhóm phi "
      "tham số (non-parametric) kiêm học lười (lazy learning): mô hình không "
      "rút dữ liệu thành một bộ tham số gọn nhẹ mà giữ nguyên dữ liệu để tra "
      "khi cần. KNN làm được cả hai bài toán của nhánh này — phân lớp bằng "
      "bỏ phiếu đa số, và hồi quy bằng trung bình có trọng số, chính là cách "
      "hệ gợi ý dự đoán điểm đánh giá.",
      "Lý do KNN được chọn cho đề tài không phải vì nó chính xác nhất, mà vì "
      "nó giải thích được. Với mỗi kết quả, hệ thống chỉ ra được đúng láng "
      "giềng nào đã tạo ra kết quả đó và với trọng số bao nhiêu — yêu cầu "
      "bắt buộc của đồ án, và là thứ các mô hình hộp đen không đáp ứng "
      "được."]),

    # ---------------------------------------------------------------- 1.2.1
    ("Ý tưởng cốt lõi của KNN — được Cover và Hart hình thức hóa từ năm 1967 "
     "[10] — dựa trên tiên đề hình học: các đối tượng có thuộc tính, đặc "
     "điểm hoặc hành vi tương đồng sẽ nằm gần nhau trong không gian đặc "
     "trưng. Thuật toán là một giải thuật 'học lười biếng' (Lazy Learning): "
     "pha huấn luyện chỉ đơn giản là nạp dữ liệu vào bộ nhớ RAM (chi phí "
     "tính toán O(1)). Ngược lại, toàn bộ chi phí tính toán nặng nhọc bị dồn "
     "sang pha suy luận (Inference phase) khi hệ thống phải duyệt qua toàn "
     "bộ tập dữ liệu để tính khoảng cách và chọn ra k láng giềng gần nhất "
     "(chi phí O(n·d)).",
     ["Ý tưởng cốt lõi của KNN — được Cover và Hart hình thức hóa từ năm "
      "1967 [10] — dựa trên một tiên đề hình học đơn giản: những đối tượng "
      "giống nhau về thuộc tính, đặc điểm hay hành vi thì nằm gần nhau trong "
      "không gian đặc trưng. Muốn dự đoán cho một đối tượng mới, chỉ cần tìm "
      "k đối tượng gần nó nhất rồi lấy kết quả của chúng.",
      "Hệ quả là KNN gần như không có pha huấn luyện: 'học' chỉ là nạp dữ "
      "liệu vào bộ nhớ, chi phí O(1). Toàn bộ chi phí dồn sang lúc trả lời, "
      "khi phải duyệt cả tập dữ liệu để tính khoảng cách rồi chọn k mục gần "
      "nhất, chi phí O(n·d). Tính chất này gọi là học lười (lazy learning).",
      "Học lười định hình luôn kiến trúc phần mềm ở Chương 2. Muốn API trả "
      "lời trong vài mili-giây thì không thể tính khoảng cách ngay trong "
      "từng request, mà phải tính sẵn ma trận tương đồng một lần lúc server "
      "khởi động rồi giữ trong bộ nhớ."]),

    # ---------------------------------------------------------------- 1.2.2
    ("Hiệu năng của KNN phụ thuộc căn bản vào việc lựa chọn hàm đo. Các độ "
     "đo cốt lõi được nghiên cứu và cài đặt gồm: (1) Khoảng cách Euclidean "
     "(chuẩn L2) đo đường chim bay ngắn nhất; (2) Khoảng cách Manhattan "
     "(chuẩn L1) đo theo các trục tọa độ trực giao, bền vững hơn với nhiễu "
     "ngoại lai; (3) Khoảng cách Minkowski dạng tổng quát chuẩn Lp; (4) Độ "
     "tương đồng Cosine đo góc nghiêng giữa hai vector, chuẩn hóa theo độ "
     "dài, lý tưởng cho dữ liệu văn bản TF-IDF; (5) Hệ số tương quan Pearson "
     "tự động khử đi xu hướng thiên lệch trung bình của từng người dùng, là "
     "xương sống của lọc cộng tác User-based; (6) Adjusted Cosine cho "
     "Item-based CF; (7) Độ đo Jaccard cho dữ liệu tập hợp nhị phân.",
     ["Hàm đo khoảng cách quyết định hiệu năng của KNN, vì chính nó định "
      "nghĩa thế nào là 'gần'. Đồ án tự cài chín hàm đo trong "
      "src/similarity.py, chia làm hai nhóm theo dạng dữ liệu.",
      "Nhóm thứ nhất dành cho vector đặc trưng đặc, tức mọi chiều đều có giá "
      "trị. Khoảng cách Euclidean (chuẩn L2) đo đường chim bay; Manhattan "
      "(chuẩn L1) đo theo từng trục nên ít bị một chiều lệch lớn kéo đi; "
      "Minkowski là dạng tổng quát của cả hai theo tham số p; độ tương đồng "
      "Cosine đo góc giữa hai vector và bỏ qua độ dài, nên hợp với vector "
      "TF-IDF nơi tài liệu dài ngắn rất khác nhau; Hamming và Jaccard dành "
      "cho dữ liệu nhị phân và dữ liệu tập hợp.",
      "Nhóm thứ hai dành cho ma trận đánh giá thưa, nơi phần lớn ô là trống "
      "nên chỉ được tính trên những ô mà cả hai đối tượng cùng có dữ liệu: "
      "Cosine có mặt nạ, hệ số tương quan Pearson — khử thiên lệch chấm điểm "
      "của từng người nên là xương sống của lọc cộng tác User-based — và "
      "Adjusted Cosine, bản khử thiên lệch tương ứng cho lọc cộng tác "
      "Item-based."]),

    # ---------------------------------------------------------------- 1.2.3
    ("Tham số k kiểm soát sự cân bằng giữa Độ chệch (Bias) và Phương sai "
     "(Variance). Chọn k quá nhỏ (k=1) dẫn đến hiện tượng Quá khớp "
     "(Overfitting), mô hình nhạy cảm quá mức với nhiễu. Chọn k quá lớn dẫn "
     "đến hiện tượng Chưa khớp (Underfitting) do dự đoán bị cào bằng về "
     "trung bình toàn cục. Trong đồ án, k được xác định thông qua kiểm chuẩn "
     "chéo thực nghiệm quét qua dải k = 1, 3, 5, ..., 51.",
     ["Tham số k điều khiển cân bằng giữa độ chệch (bias) và phương sai "
      "(variance). k quá nhỏ — cực đoan nhất là k = 1 — khiến dự đoán phụ "
      "thuộc vào đúng một điểm dữ liệu nên bám sát cả nhiễu; đó là quá khớp "
      "(overfitting), và mục 1.2.6 cho thấy hiện tượng này trên một ví dụ "
      "tính tay cụ thể. k quá lớn thì ngược lại, kéo mọi dự đoán về gần "
      "trung bình toàn cục và xóa mất đặc trưng riêng của từng đối tượng; đó "
      "là chưa khớp (underfitting).",
      "Không có giá trị k tốt cho mọi bộ dữ liệu, nên đồ án không chọn k "
      "theo kinh nghiệm mà quét cả dải k = 1, 3, 5, …, 51 rồi đọc kết quả "
      "thực nghiệm để chốt (mục 2.6.5)."]),

    ("Thuật toán KNN có trọng số (Weighted KNN) khắc phục nhược điểm cào "
     "bằng quyền biểu quyết bằng cách gán trọng số nghịch đảo khoảng cách "
     "w_i = 1 / (d_i^2 + eps) hoặc w_i = sim(x_q, x_i). Đồng thời, chuẩn hóa "
     "dữ liệu bằng Min-Max hoặc Z-Score là bước bắt buộc trong file "
     "preprocess.py để ngăn chặn các thuộc tính có thang đo lớn áp đảo "
     "khoảng cách.",
     ["Ngay cả khi k đã hợp lý, cách bỏ phiếu mặc định vẫn còn một điểm yếu: "
      "láng giềng gần nhất và láng giềng xa nhất trong tập k có quyền ngang "
      "nhau. KNN có trọng số (weighted KNN) sửa điều đó bằng cách cho mỗi "
      "láng giềng một trọng số nghịch đảo khoảng cách, w = 1 / (d² + eps), "
      "hoặc lấy thẳng độ tương đồng làm trọng số, w = sim.",
      "Một bước bắt buộc nữa là chuẩn hóa dữ liệu, cài trong "
      "src/preprocess.py theo cả Min-Max lẫn Z-score. Không chuẩn hóa thì "
      "một thuộc tính có thang đo lớn — chẳng hạn giá sản phẩm tính bằng "
      "đồng — sẽ áp đảo mọi thuộc tính còn lại trong phép tính khoảng cách, "
      "và kết quả KNN trên thực tế chỉ còn phản ánh đúng thuộc tính đó."]),

    # ---------------------------------------------------------------- 1.2.4
    ("Thuật toán Brute-Force có độ phức tạp truy vấn O(n·d + n log k) và bộ "
     "nhớ ma trận tương đồng O(n^2), dễ gây quá tải khi dữ liệu lên tới hàng "
     "triệu mẫu. Để khắc phục, các cấu trúc dữ liệu không gian phân cấp được "
     "ứng dụng: KD-Tree (phân chia không gian bằng siêu phẳng trực giao), "
     "Ball-Tree (phân hoạch siêu cầu lồng nhau), Locality-Sensitive Hashing "
     "(LSH - băm xác suất đưa độ phức tạp về O(1)), và đồ thị HNSW "
     "(Hierarchical Navigable Small World) — chuẩn mực của các cơ sở dữ liệu "
     "vector hiện đại.",
     ["Cách cài đặt trực tiếp (brute-force) có độ phức tạp truy vấn O(n·d + "
      "n log k) và cần O(n²) bộ nhớ nếu lưu cả ma trận tương đồng. Ở quy mô "
      "vài trăm đến vài nghìn mục như đồ án thì chi phí này không đáng kể; "
      "lên tới hàng triệu mẫu thì không còn chạy nổi.",
      "Hướng tăng tốc kinh điển là dùng cấu trúc dữ liệu không gian để khỏi "
      "phải duyệt hết. KD-Tree chia không gian bằng các siêu phẳng trực "
      "giao, Ball-Tree phân hoạch bằng các siêu cầu lồng nhau; cả hai cho "
      "kết quả chính xác tuyệt đối nhưng mất dần tác dụng khi số chiều lớn. "
      "Khi đó phải chấp nhận kết quả gần đúng: Locality-Sensitive Hashing "
      "băm những điểm gần nhau vào cùng một ô, còn đồ thị HNSW (Hierarchical "
      "Navigable Small World) duyệt theo nhiều tầng từ thô đến mịn và hiện "
      "là chuẩn mực của các cơ sở dữ liệu vector.",
      "Đồ án không dùng nhóm gần đúng này vì dữ liệu còn nhỏ và kết quả "
      "chính xác tuyệt đối vẫn đạt độ trễ dưới một mili-giây; mục 1.3.5c bàn "
      "lại chuyện này khi nói về khả năng mở rộng."]),

    # ---------------------------------------------------------------- 1.2.5
    ("Lời nguyền số chiều xảy ra khi số thuộc tính d tăng cao (như ma trận "
     "TF-IDF với 5,000 từ khóa). Khi đó không gian trở nên cực kỳ thưa thớt "
     "và khoảng cách giữa điểm xa nhất và gần nhất tiến dần về bằng nhau "
     "(Distance Concentration). Để xử lý triệt để, đồ án tích hợp giải thuật "
     "TruncatedSVD nén không gian 5,000 chiều từ khóa xuống 50 chiều ngữ "
     "nghĩa tiềm ẩn LSA, vừa khử nhiễu vừa tối ưu hóa bộ nhớ và tốc độ.",
     ["Ưu điểm lớn nhất của KNN là đơn giản và minh bạch. Không có pha huấn "
      "luyện tốn kém, ngoài k và hàm đo thì không còn tham số mô hình nào "
      "phải tinh chỉnh, thêm dữ liệu mới cũng không phải huấn luyện lại từ "
      "đầu, và mỗi kết quả đều truy ngược được về những láng giềng cụ thể đã "
      "tạo ra nó. Nhược điểm đi liền với đó là chi phí truy vấn tăng theo "
      "kích thước dữ liệu, độ nhạy cảm với thuộc tính chưa chuẩn hóa, và yêu "
      "cầu giữ toàn bộ dữ liệu trong bộ nhớ.",
      "Nhược điểm khó xử lý nhất là lời nguyền số chiều (curse of "
      "dimensionality). Khi số thuộc tính d tăng cao — ma trận TF-IDF của "
      "module tài liệu có 5.000 từ khóa — không gian trở nên cực kỳ thưa và "
      "khoảng cách từ điểm truy vấn tới mẫu gần nhất xấp xỉ bằng khoảng cách "
      "tới mẫu xa nhất (distance concentration). Đến lúc đó, khái niệm láng "
      "giềng gần mất hết ý nghĩa và KNN hỏng từ gốc.",
      "Cách xử lý của đồ án là nén 5.000 chiều từ khóa xuống 50 chiều ngữ "
      "nghĩa tiềm ẩn bằng TruncatedSVD (Latent Semantic Analysis), vừa khử "
      "nhiễu vừa giảm bộ nhớ và thời gian truy vấn. Chi tiết ở mục 2.4.3."]),
]
