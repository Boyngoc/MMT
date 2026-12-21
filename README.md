# Tìm hiểu thuật toán KNN và ứng dụng gợi ý

> Đồ án môn **Trí tuệ nhân tạo (TTNT)** · Thời gian: **05/11/2026 → 16/12/2026** (6 tuần)

Hệ gợi ý theo mô hình **client – server** dùng thuật toán **K-Nearest Neighbors** cho ba bài toán:

| Bài toán | Loại phản hồi | Phương pháp |
|---|---|---|
| Gợi ý **xem phim** | Explicit (rating 1–5 sao) | Collaborative Filtering — user-based & item-based KNN |
| Gợi ý **hàng mới** | Không có lịch sử (cold-start) | Content-based KNN + Hybrid switching |
| Gợi ý **tài liệu download** | Implicit (đã tải / chưa tải) | TF-IDF + Cosine KNN |

---

## Thành viên và phân công

Báo cáo theo **cấu trúc 2 chương** do giảng viên quy định (Chương 1 — Tổng quan
về Trí tuệ nhân tạo và các thuật toán; Chương 2 — Xây dựng ứng dụng):

| Thành viên | Module code | Phần báo cáo | Nhiệm vụ xuyên suốt |
|---|---|---|---|
| **Hoàng** (nhóm trưởng) | Nhân KNN dùng chung, gợi ý phim (CF), Server/API, CSDL | Mở đầu, 1.3.4, 2.1, 2.2, Kết luận | Quản lý tiến độ, review code, ghép quyển báo cáo |
| **Linh** | Tiền xử lý dữ liệu, gợi ý tài liệu (TF-IDF), Client web | 1.1, 1.2, 1.3.2, 2.4, 2.5 | Slide thuyết trình, chuẩn hóa hình vẽ |
| **Hùng** | Dữ liệu, gợi ý hàng mới (cold-start), framework đánh giá | 1.3.1, 1.3.3, 1.3.5, 1.3.6, 2.3, 2.6, Tài liệu tham khảo | Thực nghiệm, vẽ đồ thị, kiểm thử |

Chi tiết đầy đủ xem file `KeHoach_PhanCong_Nhom_KNN.docx`.

---

## Kiến trúc hệ thống

Hệ thống chia bốn tầng. Phần nặng nhất — tính ma trận tương đồng — chạy **một
lần duy nhất lúc server khởi động** (khoảng 4 giây), nên mỗi yêu cầu gợi ý về
sau chỉ là tra cứu trên ma trận có sẵn, mất vài mili-giây.

```mermaid
flowchart TB
    subgraph L1["Tầng trình bày · client/ · cổng 5500"]
        UI["Giao diện web — index.html + app.js<br/>3 tab: Phim · Tài liệu · Hàng mới"]
    end

    subgraph L2["Tầng ứng dụng · api/main.py · FastAPI · cổng 8000"]
        EP["Lớp endpoint<br/>GET /recommend/movie · /document · /newitem<br/>POST /rating · POST /download<br/>GET /metrics · GET /users"]
        ENG["ENGINES — nạp một lần lúc khởi động<br/>ma trận tương đồng giữ trong RAM"]
    end

    subgraph L3["Tầng thuật toán · src/"]
        M1["rec_movie.py<br/>CF item-based &amp; user-based"]
        M2["rec_document.py<br/>TF-IDF + Cosine · phản hồi ngầm"]
        M3["rec_newitem.py<br/>Content-based + Hybrid switching"]
        CORE["knn_core.py · similarity.py<br/>nhân KNN và các độ đo dùng chung"]
    end

    subgraph L4["Tầng dữ liệu"]
        CSV[("data/raw/*.csv<br/>MovieLens · sản phẩm · tài liệu")]
        DB[("data/mmt.db — SQLite<br/>truy cập qua src/db.py")]
    end

    UI -- "HTTP/JSON · CORS" --> EP
    EP -- "tra cứu Top-N" --> ENG
    ENG --> M1
    ENG --> M2
    ENG --> M3
    M1 --> CORE
    M2 --> CORE
    M3 --> CORE
    CSV -- "đọc lúc khởi động" --> ENG
    EP <-- "ghi rating, lượt tải, log độ trễ<br/>đọc lịch sử và số liệu /metrics" --> DB
```

Hai đường đi vào tầng dữ liệu có vai trò khác nhau, dễ nhầm:

* **CSV → ENGINES** là đường *huấn luyện*. Ba module gợi ý đọc thẳng
  `data/raw/` lúc khởi động để dựng ma trận tương đồng.
* **Endpoint ↔ SQLite** là đường *vận hành*. CSDL giữ người dùng, lịch sử
  tương tác và nhật ký độ trễ; mỗi lượt chấm sao hay tải tài liệu đều ghi vào
  đây, còn `/metrics` đọc ra để báo cáo.

Nói cách khác, hiện tại engine **không** đọc dữ liệu huấn luyện từ SQLite. Muốn
CSDL có đủ dữ liệu khớp với sơ đồ, nạp bằng:

```bash
python -m experiments.seed_data --db data/mmt.db --keep-logs
```

Lược đồ bảng xem `docs/schema.sql`, sơ đồ quan hệ thực thể xem
`docs/figures/fig_erd_csdl.png`.

---

## Cấu trúc dự án và quyền sở hữu file

```
MMT/
├── data/
│   ├── raw/                     [Hùng]   dữ liệu thô — KHÔNG commit
│   └── processed/               [Linh]   dữ liệu đã làm sạch — KHÔNG commit
├── src/
│   ├── similarity.py            [Hoàng]  các độ đo khoảng cách
│   ├── knn_core.py              [Hoàng]  nhân KNN dùng chung — CHỐT TUẦN 2
│   ├── preprocess.py            [Linh]   tiền xử lý, ma trận user-item
│   ├── rec_movie.py             [Hoàng]  Collaborative Filtering
│   ├── rec_document.py          [Linh]   TF-IDF + Cosine
│   ├── rec_newitem.py           [Hùng]   Content-based + Hybrid
│   ├── evaluate.py              [Hùng]   RMSE, MAE, P@K, R@K, NDCG
│   └── db.py                    [Hoàng]  kết nối SQLite
├── api/main.py                  [Hoàng]  FastAPI server — 5 endpoint
├── client/                      [Linh]   giao diện web 3 tab
├── experiments/                 [Hùng]   script thực nghiệm + figures/ + results/
├── scripts/                              script sinh hình & dựng file báo cáo
├── tests/                                test_hoang_api_db · test_linh_modules
│                                         test_hung_modules · test_integration_and_edges
├── notebooks/                   mỗi người một file riêng: eda_linh.ipynb ...
├── docs/                        báo cáo + slide + schema.sql + API_noi_bo.md
└── requirements.txt             [Hoàng]
```

**Quy tắc vàng:** mỗi người **chỉ sửa file mình sở hữu**. Cần đổi file của người khác thì nhắn trong nhóm, không tự sửa. Riêng `similarity.py` và `knn_core.py` là giao diện dùng chung — chỉ Hoàng được sửa sau khi đã chốt.

---

## Cài đặt môi trường

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Nếu PowerShell chặn script khi activate, chạy một lần:
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

### Dữ liệu

Dataset chính: **MovieLens ml-latest-small** (100k rating / 610 user / 9.700 phim).
Tải tại <https://grouplens.org/datasets/movielens/> rồi giải nén vào `data/raw/`.
Thư mục `data/` không được commit — mỗi người tự tải về máy mình.

Hai bộ dữ liệu còn lại (sản phẩm và tài liệu) do Hùng sinh và làm sạch:

```powershell
python experiments/prepare_data.py       # tao data/raw/products/ va data/raw/documents/
python experiments/seed_data.py          # nap du lieu vao SQLite (tuy chon)
```

Sau khi có dữ liệu, cây `data/raw/` phải gồm:

```
data/raw/
├── ml-latest-small/     ratings.csv, movies.csv, ...
├── products/            products_clean.csv, product_interactions_clean.csv
└── documents/           documents_clean.csv, document_interactions_clean.csv
```

---

## Chạy hệ thống

### 1. Khởi động server gợi ý (FastAPI)

```powershell
python -m uvicorn api.main:app --reload --port 8000
```

Server nạp và huấn luyện cả ba module **một lần lúc khởi động** (khoảng 0,3 giây
trên dữ liệu hiện tại), sau đó mỗi truy vấn chỉ tra trên ma trận tương đồng đã
tính sẵn. Mở <http://localhost:8000/docs> để xem tài liệu API tự sinh và bấm thử
từng endpoint.

Thiếu một bộ dữ liệu thì server **vẫn lên**, chỉ module tương ứng báo lỗi ở
`GET /` — hai module còn lại dùng bình thường.

### 2. Mở giao diện web

Mở `client/index.html` bằng trình duyệt (hoặc Live Server của VS Code). Giao
diện tự dò server ở cổng 8000: kết nối được thì dùng dữ liệu thật, không thì
tự chuyển sang dữ liệu mô phỏng và hiện nhãn *Chế độ Demo*.

### 3. Danh sách endpoint

Năm endpoint theo thiết kế ở mục 2.1.2 của báo cáo (mỗi endpoint có thêm bản
sao dưới tiền tố `/api`):

| Endpoint | Chức năng |
|---|---|
| `GET /recommend/user/{user_id}?domain=&n=` | Gợi ý cá nhân hóa cho một người dùng |
| `GET /recommend/item/{item_id}?domain=&n=` | Các mục tương tự một mục đang xem |
| `POST /rating` | Ghi nhận đánh giá (phản hồi tường minh) |
| `POST /download` | Ghi nhận lượt tải (phản hồi tiềm ẩn) |
| `GET /metrics` | Độ đo thực nghiệm + độ trễ thật của server |

Ba endpoint phục vụ trực tiếp ba tab của giao diện:

| Endpoint | Module |
|---|---|
| `GET /recommend/movie?user_id=1&n=6` | Collaborative Filtering (item-based, adjusted-cosine) |
| `GET /recommend/document?user_id=1&n=6` | TF-IDF + TruncatedSVD + Cosine KNN |
| `GET /recommend/newitem?user_id=5&n=6` | Content-based KNN + Hybrid switching |

Và hai endpoint phụ trợ: `GET /` (trạng thái, client dùng để dò server),
`GET /users?domain=` (vài id người dùng có thật để chọn nhanh khi demo),
`GET /recommend/new-item?item_id=461&k=10` (bài toán ngược của cold-start:
hàng mới này nên chào những khách nào).

Mỗi mục trả về đều kèm trường `reason` giải thích bằng chính con số mô hình đã
dùng, ví dụ:

```
Vì bạn đã đánh giá 'Full Metal Jacket (1987)' (độ tương đồng Adjusted-Cosine: 0.68)
```

### 4. Thử nhanh bằng dòng lệnh

```powershell
curl "http://localhost:8000/recommend/movie?user_id=1&n=5"
```

```powershell
curl -X POST http://localhost:8000/rating -H "Content-Type: application/json" -d "{\"user_id\":\"1\",\"item_id\":260,\"rating\":4.5}"
```

### 5. Biến môi trường

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `MMT_DB_PATH` | `data/mmt.db` | Chỗ lưu file SQLite |
| `MMT_MOVIE_K` | `30` | Số láng giềng của module phim |
| `MMT_MIN_USER` / `MMT_MIN_ITEM` | `10` / `30` | Ngưỡng lọc k-core trước khi dựng ma trận |
| `MMT_SKIP_MODELS` | — | `=1` thì khởi động không nạp mô hình (test nhanh) |

---

## Kiểm thử

```powershell
python tests/test_hoang_api_db.py          # 31 test: tang CSDL + 5 endpoint
python tests/test_linh_modules.py          # 10 test: tien xu ly + goi y tai lieu
python tests/test_hung_modules.py          #  4 test: do do danh gia + cold-start
python tests/test_integration_and_edges.py #  6 test: tich hop + truong hop bien
```

Hai file nhân KNN tự kiểm tra khi chạy trực tiếp:

```powershell
python src/similarity.py    # 25 kiem tra
python src/knn_core.py      # 28 kiem tra
python src/db.py            # 10 kiem tra
```

`tests/test_integration_and_edges.py` có một test gọi API thật, mặc định bị bỏ
qua. Muốn chạy thì bật server rồi đặt biến môi trường:

```powershell
$env:MMT_API_URL = "http://127.0.0.1:8000"; python tests/test_integration_and_edges.py
```

---

## Quy ước làm việc với Git

Mỗi người có **một nhánh làm việc riêng**, đã tạo sẵn trên GitHub:

| Thành viên | Nhánh làm việc |
|---|---|
| Hoàng | `dev/hoang` |
| Linh | `dev/linh` |
| Hùng | `dev/hung` |

- Nhánh `main` luôn ở trạng thái chạy được. **Không ai commit trực tiếp vào `main`** — kể cả nhóm trưởng.
- Làm xong trên nhánh của mình thì mở **Pull Request** vào `main`, **Hoàng review** rồi mới merge.
- Việc lớn tách riêng được thì cắt nhánh con từ nhánh mình: `feat/linh-tfidf`, `fix/hoang-api`…
- Tiền tố commit message: `feat:` · `fix:` · `docs:` · `exp:` · `chore:`

```powershell
# LAN DAU - lay nhanh cua minh ve may
git clone https://github.com/Boyngoc/MMT.git
cd MMT
git switch dev/linh          # Hoang: dev/hoang · Hung: dev/hung

# LAM XONG MOT VIEC
git add src/rec_document.py
git commit -m "feat: them module goi y tai lieu bang TF-IDF + cosine"
git push

# DAU MOI BUOI LAM VIEC - keo code moi nhat tu main ve nhanh minh
git switch main
git pull
git switch dev/linh
git merge main
```

Khi muốn đưa code lên `main`: vào GitHub, chọn nhánh của mình → **Contribute → Open pull request** → gán Hoàng làm reviewer. Merge xong thì cả nhóm `git pull` trên `main` rồi `git merge main` vào nhánh mình.

> **Notebook là nguồn conflict số một** vì lưu cả output. Mỗi người dùng một file notebook riêng. Muốn chắc hơn thì cài: `pip install nbstripout` rồi `nbstripout --install`.

---

## Các mốc nghiệm thu

| Mốc | Hạn | Nội dung | Trạng thái |
|---|---|---|---|
| M1 | 11/11 | Repo chạy được trên máy cả 3 người · Đề cương xong · Đủ 3 nguồn dữ liệu | ✅ |
| M2 | 18/11 | `knn_core` chạy đúng trên ví dụ tính tay 5×5 · Dữ liệu đã sạch · Lý thuyết KNN ~60% | ✅ |
| M3 | 25/11 | Cả 3 module trả về được top-10 qua CLI · Chương 1 xong | ✅ |
| M4 | 02/12 | Hệ thống chạy end-to-end client–server · Chương 1 và mục 2.1 xong | ✅ |
| M5 | 09/12 | **Feature freeze** · Đủ số liệu thực nghiệm · Chương 2 ~80% · Slide bản 1 | 🔄 |
| M6 | 16/12 | Nộp quyển + mã nguồn + slide, bảo vệ | ⬜ |

**Định nghĩa XONG** — Code: đã merge vào `main`, chạy được trên máy người khác, có ít nhất 1 test hoặc ví dụ minh chứng. Báo cáo: đã nộp vào `docs/`, đúng định dạng giảng viên quy định, đủ hình và bảng, đã có người khác đọc soát.
