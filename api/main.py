"""
Server FastAPI — tích hợp ba module gợi ý vào một API chung.

Chủ sở hữu: Hoàng · Tuần 4 (mốc M4 — 02/12: hệ thống chạy end-to-end)

Vai trò trong hệ thống
----------------------
Đây là lớp giữa của mô hình ba lớp (xem mục 2.1.2 của báo cáo):

    client/ (Linh)  --HTTP/JSON-->  api/main.py (Hoàng)  -->  src/*.py
                                          |
                                          v
                                    src/db.py --> SQLite

Ba module gợi ý được **nạp và huấn luyện một lần duy nhất lúc server khởi
động** (hàm `_load_engines`), sau đó mỗi request chỉ tra cứu trên ma trận
tương đồng đã tính sẵn. Đây là lý do một truy vấn gợi ý chỉ mất vài chục
mili-giây dù phía sau là 100.836 lượt đánh giá: phần nặng (tính ma trận
tương đồng) đã làm xong ở chế độ ngoại tuyến.

Danh sách endpoint
------------------
Năm endpoint theo đúng thiết kế ở mục 2.1.2, mỗi endpoint có thêm bản sao
dưới tiền tố `/api` (ví dụ `/api/metrics`):

    GET  /recommend/user/{user_id}   gợi ý cá nhân hóa cho một người dùng
    GET  /recommend/item/{item_id}   các mục tương tự một mục
    POST /rating                     ghi nhận đánh giá (phản hồi tường minh)
    POST /download                   ghi nhận lượt tải (phản hồi tiềm ẩn)
    GET  /metrics                    độ đo chất lượng + nhật ký độ trễ

Ba endpoint phục vụ trực tiếp giao diện web của Linh (client gọi theo tab):

    GET  /recommend/movie?user_id=1&n=6
    GET  /recommend/document?user_id=1&n=6
    GET  /recommend/newitem?user_id=1&n=6

Và hai endpoint phụ trợ:

    GET  /           thông tin + trạng thái (client dùng để dò server sống)
    GET  /users      danh sách người dùng mẫu cho ô chọn ở client

Cách chạy
---------
    python -m uvicorn api.main:app --reload --port 8000

Mở tài liệu API tự sinh tại http://localhost:8000/docs

Biến môi trường
---------------
    MMT_DB_PATH     đổi chỗ file SQLite (mặc định data/mmt.db)
    MMT_MOVIE_K     số láng giềng của module phim (mặc định 30)
    MMT_SKIP_MODELS =1 thì khởi động mà KHÔNG nạp mô hình — dùng cho test
                    nhanh các endpoint ghi dữ liệu, server lên trong ~1 giây
"""

from __future__ import annotations

import os
import sys
import time
import traceback
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from fastapi import Body, FastAPI, HTTPException, Path as PathParam, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

# Cho phép chạy "python -m uvicorn api.main:app" từ thư mục gốc dự án
BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from src.db import Database  # noqa: E402
from src.rec_document import (  # noqa: E402
    DocumentRecommender,
    DocumentHybridRecommender,
)
from src.rec_movie import MovieRecommender, build_user_item, load_movielens  # noqa: E402
from src.rec_newitem import NewItemRecommender  # noqa: E402
from src.rec_newitem import load_data as load_product_data  # noqa: E402

API_VERSION = "1.0"
MOVIE_K = int(os.environ.get("MMT_MOVIE_K", "30"))
# Ngưỡng lọc k-core cho ma trận phim. Mặc định trùng với bản demo trong
# src/rec_movie.py và với thực nghiệm của Hùng, để số liệu báo cáo khớp nhau.
MOVIE_MIN_USER = int(os.environ.get("MMT_MIN_USER", "10"))
MOVIE_MIN_ITEM = int(os.environ.get("MMT_MIN_ITEM", "30"))
DOC_DIR = BASE_DIR / "data" / "raw" / "documents"

DOMAINS = ("movie", "document", "newitem")
# Tên miền ở URL (newitem) khác tên miền trong CSDL (product) — schema.sql
# dùng 'product', còn client dùng 'newitem' theo tên tab. Bảng dịch này giữ
# cả hai phía đúng với quy ước của mình.
DB_DOMAIN = {"movie": "movie", "document": "document", "newitem": "product"}

# Các biến thể thuật toán mà ô "Phương pháp / Độ đo" của client được phép
# chọn. Phần tử ĐẦU TIÊN của mỗi miền là mặc định khi request không gửi
# tham số `algo`, và phải trùng với mô hình mà `_load_engines` nạp sẵn.
#
# Danh sách này là hợp đồng chung giữa hai phía: client đọc nó qua `GET /`
# để dựng danh sách lựa chọn, nên thêm một biến thể ở đây là giao diện tự
# có thêm mục, không phải sửa hai chỗ rồi lệch nhau.
ALGO_CHOICES: Dict[str, List[str]] = {
    "movie": ["item_based", "user_based"],
    # implicit_hybrid dung dau = mac dinh (xem _resolve_algo).
    "document": ["implicit_hybrid", "svd_cosine", "tfidf_cosine"],
    "newitem": ["hybrid", "content_knn"],
}

# Nhãn tiếng Việt hiển thị trên giao diện, giữ cạnh khóa để khỏi lệch.
ALGO_LABELS: Dict[str, str] = {
    "item_based": "Item-based KNN · Adjusted Cosine (mặc định)",
    "user_based": "User-based KNN · Pearson Correlation",
    "implicit_hybrid": "Implicit-CF + TF-IDF Hybrid KNN (mặc định)",
    "svd_cosine": "TF-IDF + TruncatedSVD(50) + Cosine (nội dung thuần)",
    "tfidf_cosine": "TF-IDF thuần + Cosine (không giảm chiều)",
    "hybrid": "Content-based KNN + Hybrid Switching (mặc định)",
    "content_knn": "Content-based KNN thuần (chỉ vector đặc trưng)",
}


# ==========================================================================
# Trạng thái toàn cục: các mô hình đã huấn luyện
# ==========================================================================
@dataclass
class Engines:
    """Giữ ba mô hình đã fit + dữ liệu phụ trợ để sinh lời giải thích."""

    movie: Optional[MovieRecommender] = None
    movie_ratings: Optional[pd.DataFrame] = None
    movie_algo: str = ""
    # Biến thể user-based của cùng bài toán phim. Giữ sẵn một mô hình đã fit
    # thứ hai thay vì fit lại theo từng request: ô "Phương pháp / Độ đo" ở
    # client đổi qua lại liên tục khi demo, fit lại mỗi lần sẽ treo giao diện.
    movie_ub: Optional[MovieRecommender] = None
    movie_ub_algo: str = ""

    doc: Optional[DocumentRecommender] = None
    doc_history: Dict[str, List[Dict[str, Any]]] = field(default_factory=dict)
    doc_algo: str = ""
    # Biến thể không giảm chiều (TF-IDF thuần) để so sánh với bản SVD/LSA.
    doc_tfidf: Optional[DocumentRecommender] = None
    doc_tfidf_algo: str = ""
    # Ban lai Implicit-CF + noi dung. Day la bien the mac dinh: trong ba
    # bien the tai lieu, chi mot minh no vuot duoc baseline Most-Popular
    # (P@10 0.1800 so voi 0.1343 cua Most-Popular va 0.0231 cua noi dung
    # thuan, do tren holdout 80/20 chia theo thoi gian).
    doc_hybrid: Optional[DocumentHybridRecommender] = None
    doc_hybrid_algo: str = ""

    newitem: Optional[NewItemRecommender] = None
    products: Optional[pd.DataFrame] = None
    newitem_algo: str = ""

    errors: Dict[str, str] = field(default_factory=dict)
    load_seconds: float = 0.0

    # tên miền ở URL -> tên thuộc tính giữ mô hình tương ứng
    _ATTR = {"movie": "movie", "document": "doc", "newitem": "newitem"}

    def ready(self, domain: str) -> bool:
        return getattr(self, self._ATTR[domain], None) is not None

    def status(self) -> Dict[str, Any]:
        return {
            "movie": {"ready": self.movie is not None, "algorithm": self.movie_algo},
            # Bao ten bien the MAC DINH dang phuc vu, khong phai ban SVD:
            # tu khi implicit_hybrid dung dau ALGO_CHOICES thi request khong
            # kem ?algo= se chay hybrid, bao doc_algo o day se sai su that.
            "document": {
                "ready": self.doc is not None,
                "algorithm": self.doc_hybrid_algo or self.doc_algo,
            },
            "newitem": {"ready": self.newitem is not None, "algorithm": self.newitem_algo},
            "errors": self.errors,
            "load_seconds": round(self.load_seconds, 2),
        }


ENGINES = Engines()
DB: Optional[Database] = None


def _load_movie(e: Engines) -> None:
    ratings, movies = load_movielens()
    # min_user=10, min_item=30: lọc bớt phim quá ít lượt chấm trước khi fit.
    # Không lọc thì ma trận item-item là 9.724 x 9.724 (~750 MB) và phần lớn
    # các cặp chỉ trùng 1-2 lượt nên độ tương đồng vô nghĩa (xem
    # docs/API_noi_bo.md mục 4).
    R, uids, iids = build_user_item(
        ratings, min_user=MOVIE_MIN_USER, min_item=MOVIE_MIN_ITEM
    )
    e.movie = MovieRecommender(k=MOVIE_K, user_based=False).fit(R, uids, iids, movies)
    e.movie_ratings = ratings
    e.movie_algo = f"item_knn_adjusted_cosine_k{MOVIE_K}"

    # Ma trận user-user sau khi lọc k-core chỉ cỡ 600x600 nên fit thêm bản
    # user-based gần như không ảnh hưởng thời gian khởi động, đổi lại giao
    # diện so sánh được hai hướng tiếp cận của mục 1.3.4 ngay khi demo.
    e.movie_ub = MovieRecommender(k=MOVIE_K, user_based=True).fit(R, uids, iids, movies)
    e.movie_ub_algo = f"user_knn_pearson_k{MOVIE_K}"
    print(f"    [movie]    R={R.shape}  k={MOVIE_K}  item-based adjusted-cosine "
          f"+ user-based pearson "
          f"(loc >={MOVIE_MIN_USER} luot/user, >={MOVIE_MIN_ITEM} luot/phim)")


def _load_documents(e: Engines) -> None:
    docs = pd.read_csv(DOC_DIR / "documents_clean.csv")
    inter = pd.read_csv(DOC_DIR / "document_interactions_clean.csv")
    docs.columns = [c.strip().lstrip("﻿") for c in docs.columns]
    inter.columns = [c.strip().lstrip("﻿") for c in inter.columns]

    e.doc = DocumentRecommender(
        max_features=5000, ngram_range=(1, 2), n_components=50, k=10
    ).fit(docs, id_col="doc_id", text_cols=["title", "abstract", "tags"])
    # Xếp hạng phổ biến thật từ bảng tương tác, để người dùng chưa tải tài liệu
    # nào nhận được Top-N theo lượt tải chứ không phải N dòng đầu của file.
    e.doc.set_popularity(inter)

    # Gom lịch sử tương tác theo người dùng, cộng dồn trọng số của các lượt
    # trên cùng một tài liệu (tải 2 lần = tín hiệu mạnh hơn tải 1 lần).
    grouped = (
        inter.groupby(["user_id", "doc_id"])["weight"].sum().reset_index()
    )
    hist: Dict[str, List[Dict[str, Any]]] = {}
    for uid, sub in grouped.groupby("user_id"):
        sub = sub.sort_values("weight", ascending=False)
        hist[str(uid)] = [
            {"doc_id": str(r.doc_id), "weight": float(r.weight)}
            for r in sub.itertuples()
        ]
    e.doc_history = hist
    e.doc_algo = "tfidf_svd50_cosine_knn_k10"

    # Bản không giảm chiều: 400 tài liệu x 5000 đặc trưng là ma trận nhỏ nên
    # giữ cả hai trong bộ nhớ được, và đây chính là cặp đối chứng cho nhận
    # xét "SVD làm mượt nhiễu từ vựng" ở phần thực nghiệm.
    e.doc_tfidf = DocumentRecommender(
        max_features=5000, ngram_range=(1, 2), n_components=None, k=10
    ).fit(docs, id_col="doc_id", text_cols=["title", "abstract", "tags"])
    e.doc_tfidf.set_popularity(inter)
    e.doc_tfidf_algo = "tfidf_raw_cosine_knn_k10"

    # Ban lai: tron tuong dong dong-tai (implicit item-CF) voi tuong dong noi
    # dung cua ban SVD da fit o tren, ti le 0.85/0.15 dung nhu thuc nghiem.
    # Khong fit lai TF-IDF nen chi ton them ~0.1s.
    e.doc_hybrid = DocumentHybridRecommender(alpha=0.85, k=21).fit(e.doc, inter)
    e.doc_hybrid_algo = "implicit_cf_tfidf_hybrid_knn_k21_a085"

    print(f"    [document] {len(docs)} tai lieu  {len(hist)} nguoi dung co lich su"
          f"  (3 bien the: hybrid[mac dinh] + svd50 + tfidf thuan)")


def _load_newitem(e: Engines) -> None:
    products, inter = load_product_data()
    e.newitem = NewItemRecommender(cold_threshold=5, k_neighbors=15).fit(products, inter)
    e.products = products.set_index("product_id")
    e.newitem_algo = "content_knn_hybrid_switching_k15"
    print(f"    [newitem]  {len(products)} san pham  {len(inter)} tuong tac")


def _load_engines() -> Engines:
    """
    Nạp và huấn luyện cả ba mô hình. Một module lỗi không làm sập server.

    Cố ý KHÔNG để một `try` bao cả ba: nếu máy chưa tải MovieLens thì hai
    module còn lại vẫn phải chạy được, và `/` sẽ báo rõ module nào hỏng vì
    sao. Người chấm mở client lên vẫn thấy hai tab hoạt động thay vì một
    trang trắng.
    """
    e = Engines()
    if os.environ.get("MMT_SKIP_MODELS") == "1":
        print("  MMT_SKIP_MODELS=1 -> bo qua nap mo hinh (che do test nhanh)")
        return e

    t0 = time.perf_counter()
    print("  Nap mo hinh goi y...")
    for name, loader in (
        ("movie", _load_movie),
        ("document", _load_documents),
        ("newitem", _load_newitem),
    ):
        try:
            loader(e)
        except Exception as exc:  # noqa: BLE001 - ghi lại rồi đi tiếp
            e.errors[name] = f"{type(exc).__name__}: {exc}"
            print(f"    [{name}] LOI: {e.errors[name]}")
            traceback.print_exc(limit=2)
    e.load_seconds = time.perf_counter() - t0
    print(f"  Xong trong {e.load_seconds:.1f}s")
    return e


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Nạp mô hình + mở CSDL khi server lên, dọn khi tắt."""
    global ENGINES, DB
    print("=" * 70)
    print("KHOI DONG SERVER GOI Y KNN")
    print("=" * 70)
    DB = Database(os.environ.get("MMT_DB_PATH"))
    print(f"  CSDL: {DB.db_path}  (da seed: {DB.is_seeded()})")
    ENGINES = _load_engines()
    print("  San sang: http://localhost:8000/docs")
    print("=" * 70)
    yield
    if DB is not None:
        DB.close()


app = FastAPI(
    title="Hệ gợi ý KNN — API nội bộ",
    description=(
        "Server gợi ý cho ba bài toán: xem phim (Collaborative Filtering), "
        "tài liệu download (TF-IDF + Cosine) và hàng mới (Content-based + Hybrid). "
        "Đồ án môn Trí tuệ nhân tạo."
    ),
    version=API_VERSION,
    lifespan=lifespan,
)

# Client của Linh mở bằng file:// hoặc một cổng khác (Live Server 5500) nên
# trình duyệt coi là khác origin. Không có CORS thì mọi fetch() đều bị chặn
# và giao diện tự rơi về dữ liệu mô phỏng — triệu chứng rất dễ bị hiểu nhầm
# thành "server chết" khi demo.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==========================================================================
# Khuôn dữ liệu vào
# ==========================================================================
class RatingIn(BaseModel):
    """Một lượt chấm sao phim."""

    user_id: str = Field(..., examples=["1"], description="id người dùng (MovieLens userId)")
    item_id: int = Field(..., examples=[260], description="movieId")
    rating: float = Field(..., ge=0.5, le=5.0, examples=[4.5])


class DownloadIn(BaseModel):
    """Một lượt tương tác với tài liệu (phản hồi tiềm ẩn)."""

    user_id: str = Field(..., examples=["1"])
    item_id: int = Field(..., examples=[69], description="doc_id")
    action: str = Field("download", examples=["download"],
                        description="view | download | bookmark")


# ==========================================================================
# Hàm phụ trợ
# ==========================================================================
# Tiền tố id mà giao diện web thực sự gửi lên, theo từng tab:
#   tab phim      -> "1", "42"            (và "user_1" là giá trị khởi tạo)
#   tab tài liệu  -> "student_01"
#   tab hàng mới  -> "cust_01"
# Danh sách lấy từ client/app.js (MOCK_DATA.*.users). Server phải chấp nhận
# đúng những gì client gửi — không bắt client sửa theo mình.
_USER_ID_PREFIXES = (
    "user_", "u_", "nguoidung_",
    "student_", "sv_", "sinhvien_",
    "cust_", "customer_", "khach_", "kh_",
)


def _norm_user(user_id: str) -> str:
    """
    Chuẩn hóa id người dùng từ client về đúng dạng khóa trong dữ liệu.

    Hai bước, cả hai đều cần thiết:

    1. Bỏ tiền tố theo tab (``student_01`` -> ``01``). Thiếu bước này thì tab
       tài liệu và tab hàng mới nhận 404 rồi âm thầm rơi về dữ liệu mô phỏng,
       trong khi thanh trạng thái vẫn báo "đã kết nối" — rất khó phát hiện.
    2. Bỏ số 0 ở đầu (``01`` -> ``1``). Khóa trong dữ liệu gốc là số nguyên
       nên ``"01"`` sẽ không khớp với ``"1"``.
    """
    s = str(user_id).strip()
    for prefix in _USER_ID_PREFIXES:
        if s.lower().startswith(prefix):
            s = s[len(prefix):]
            break
    if s.isdigit():
        s = str(int(s))
    return s


def _as_int(value: str, what: str) -> int:
    try:
        return int(float(value))
    except (TypeError, ValueError):
        raise HTTPException(status_code=422, detail=f"{what} phai la so nguyen, nhan duoc {value!r}")


def _require(domain: str) -> None:
    """Chặn sớm nếu module của miền đó không nạp được."""
    if not ENGINES.ready(domain):
        why = ENGINES.errors.get("newitem" if domain == "newitem" else domain, "chua nap")
        raise HTTPException(
            status_code=503,
            detail=f"Module '{domain}' chua san sang: {why}",
        )


def _log(domain: str, mode: str, target: Any, algo: str, ids: List[Any], ms: float) -> None:
    """Ghi nhật ký gợi ý; lỗi ghi log không được làm hỏng phản hồi."""
    if DB is None:
        return
    try:
        DB.log_recommendation(
            domain=DB_DOMAIN[domain],
            query_mode=mode,
            target_id=_as_int(str(target), "target") if str(target).isdigit() else 0,
            algorithm=algo,
            top_k=len(ids),
            result_ids=ids,
            latency_ms=ms,
        )
    except Exception:  # noqa: BLE001
        pass


# --- sinh thẻ kết quả đúng khuôn mà client/app.js đang đọc ----------------
# client đọc các khóa: id, title, category, description, tags, scoreLabel, reason
# ==========================================================================
# Lớp hiển thị: trả lại dấu tiếng Việt cho chữ sinh từ dữ liệu
# ==========================================================================
# Bộ dữ liệu tài liệu và sản phẩm do `experiments/prepare_data.py` sinh ra
# bằng chữ không dấu, nên giao diện hiện "Chuot may tinh Razer Model-397" —
# rất lộ trong một đồ án tiếng Việt. KHÔNG sửa ở bộ sinh rồi tạo lại dữ liệu:
# đổi chữ là đổi token TF-IDF, kéo theo toàn bộ số liệu thực nghiệm của Hùng
# và các con số đã viết trong quyển báo cáo. Vì vốn từ ở bộ sinh là một tập
# đóng và nhỏ, dịch ngược ngay lúc hiển thị là cách an toàn nhất: dữ liệu,
# mô hình và kết quả đánh giá không hề thay đổi.
#
# Thứ tự trong bảng có ý nghĩa: cụm dài phải đứng trước cụm ngắn lồng trong
# nó ("Tai lieu chuyen de" trước "Tai lieu").
_VI_PHRASES = (
    # Chủ đề tài liệu
    ("Tri tue nhan tao & KNN", "Trí tuệ nhân tạo & KNN"),
    ("Lap trinh Python", "Lập trình Python"),
    ("Co so du lieu", "Cơ sở dữ liệu"),
    ("Mang may tinh", "Mạng máy tính"),
    ("Toan ung dung", "Toán ứng dụng"),
    ("He goi y", "Hệ gợi ý"),
    # Nhóm hàng và nhà xuất bản
    ("Chuot may tinh", "Chuột máy tính"),
    ("Sach cong nghe", "Sách công nghệ"),
    ("Dien thoai", "Điện thoại"),
    ("Ban phim", "Bàn phím"),
    ("Man hinh", "Màn hình"),
    ("Phu kien", "Phụ kiện"),
    ("NXB Giao Duc", "NXB Giáo Dục"),
    ("NXB Tre", "NXB Trẻ"),
    # Khung câu của bộ sinh dữ liệu
    ("Tai lieu chuyen de", "Tài liệu chuyên đề"),
    ("Tai lieu", "Tài liệu"),
    ("trinh bay chi tiet cac khai niem", "trình bày chi tiết các khái niệm"),
    ("kem vi du minh hoa va bai tap thuc hanh", "kèm ví dụ minh họa và bài tập thực hành"),
    ("thuoc nhom", "thuộc nhóm"),
    ("thuong hieu", "thương hiệu"),
    ("noi bat voi", "nổi bật với"),
    ("- Phan ", "— Phần "),
    # Lời giải thích do src/rec_newitem.py sinh (module viết không dấu)
    ("Hang moi tuong dong", "Hàng mới tương đồng"),
    ("Dac trung noi dung gan", "Đặc trưng nội dung gần"),
    ("Khach hang thich", "Khách hàng thích"),
    ("thuong chon SP nay", "thường chọn sản phẩm này"),
    ("Goi y noi dung theo", "Gợi ý nội dung theo"),
    ("User hoac san pham chua co du lieu", "Người dùng hoặc sản phẩm chưa có dữ liệu"),
    ("User chua co lich su tuong tac", "Người dùng chưa có lịch sử tương tác"),
    ("Khong co dac trung trung khop", "Không có đặc trưng trùng khớp"),
)


def _vi(text: Any) -> str:
    """Thêm dấu cho chữ lấy từ dữ liệu. Gọi nhiều lần cũng ra một kết quả."""
    out = str(text)
    for plain, accented in _VI_PHRASES:
        if plain in out:
            out = out.replace(plain, accented)
    return out


def _vnd(amount: float) -> str:
    """Định dạng tiền theo quy ước Việt Nam: dấu chấm ngăn hàng nghìn."""
    return f"{amount:,.0f}".replace(",", ".")


# Tên tiếng Việt cho mã chiến lược của module hàng mới. Thẻ gợi ý trước đây
# in thẳng mã nội bộ ("item_cf_hybrid") cho người dùng cuối đọc.
_NEWITEM_STRATEGY_VI = {
    "content_knn_cold_start": "Hàng mới, lọc theo nội dung",
    "content_knn_pure": "Lọc theo nội dung",
    "content_knn_sparse_fallback": "Lọc theo nội dung (thiếu dữ liệu cộng tác)",
    "content_knn_fallback": "Lọc theo nội dung",
    "item_cf_hybrid": "Lọc cộng tác theo sản phẩm",
    "fallback_global_mean": "Điểm trung bình toàn hệ",
    "fallback_item_mean": "Điểm trung bình của sản phẩm",
}


def _resolve_algo(domain: str, algo: Optional[str]) -> str:
    """
    Chuẩn hóa tham số `algo` của client về một khóa hợp lệ của miền đó.

    Cố ý trả 400 khi khóa lạ thay vì âm thầm dùng mặc định: nếu im lặng thì
    giao diện đổi lựa chọn mà kết quả không đổi, đúng cái lỗi "ô chọn thuật
    toán chỉ để trang trí" mà thay đổi này sinh ra để xóa bỏ.
    """
    choices = ALGO_CHOICES[domain]
    if not algo:
        return choices[0]
    if algo not in choices:
        raise HTTPException(
            status_code=400,
            detail=(
                f"algo='{algo}' khong hop le cho mien '{domain}'. "
                f"Chon mot trong: {', '.join(choices)}."
            ),
        )
    return algo


def _algo_name(domain: str, algo: str) -> str:
    """Tên kỹ thuật của mô hình thực sự chạy, để client hiện đúng cái đã dùng."""
    if domain == "movie":
        return ENGINES.movie_ub_algo if algo == "user_based" else ENGINES.movie_algo
    if domain == "document":
        return {
            "tfidf_cosine": ENGINES.doc_tfidf_algo,
            "implicit_hybrid": ENGINES.doc_hybrid_algo,
        }.get(algo, ENGINES.doc_algo)
    if algo == "content_knn":
        k = getattr(ENGINES.newitem, "k_neighbors", "")
        return f"content_knn_pure_k{k}"
    return ENGINES.newitem_algo


def _profile(domain: str, user_id: str) -> Dict[str, Any]:
    """
    Lịch sử tương tác THẬT của người dùng, tóm tắt thành một dòng.

    Dải thông tin trên giao diện trước đây lấy từ dữ liệu mô phỏng viết sẵn
    trong `client/app.js`, nên khi server đã online thì nó mô tả một người
    dùng không hề tồn tại trong dữ liệu đang chạy — "đã mua MacBook Pro M2"
    trong khi gợi ý thật là chuột Razer. Hàm này trả về đúng những gì mô
    hình đã nhìn thấy, để phần giải thích không mâu thuẫn với kết quả.
    """
    items: List[str] = []
    label = "Lịch sử tương tác"
    try:
        if domain == "movie" and ENGINES.movie is not None:
            label = "Đã chấm điểm cao"
            uid = _as_int(user_id, "user_id")
            items = [
                f"{title} ({star:g}★)"
                for title, star in ENGINES.movie.liked_by(
                    uid, ENGINES.movie_ratings, top=3
                )
            ]
        elif domain == "document" and ENGINES.doc is not None:
            label = "Đã tải / đánh dấu"
            hist = list(ENGINES.doc_history.get(str(user_id), []))
            if DB is not None:
                for row in DB.get_user_document_interactions(user_id):
                    hist.append({"doc_id": row["doc_id"], "weight": row["weight"]})
            hist.sort(key=lambda h: -float(h["weight"]))
            for h in hist[:3]:
                info = ENGINES.doc.doc_map.get(str(h["doc_id"]), {})
                title = _vi(info.get("title") or h["doc_id"])
                items.append(f"{title} (trọng số {float(h['weight']):g})")
        elif domain == "newitem" and ENGINES.newitem is not None:
            label = "Đã mua / đánh giá"
            rec = ENGINES.newitem
            uid = _as_int(user_id, "user_id")
            row = rec.rating_matrix[rec.uid_to_idx[uid]]
            for i_idx in np.argsort(row)[::-1][:3]:
                if row[i_idx] <= 0:
                    continue
                name = _vi(rec.products_df.loc[int(i_idx), "name"])
                items.append(f"{name} ({float(row[i_idx]):g}★)")
    except (KeyError, IndexError, ValueError, HTTPException):
        items = []

    summary = f"{label}: " + " · ".join(items) if items else (
        "Người dùng này chưa có lịch sử tương tác trong dữ liệu."
    )
    return {"label": label, "items": items, "summary": summary}


# ==========================================================================
# Gợi ý theo độ phổ biến — lối lùi cho NGƯỜI DÙNG MỚI (cold-start user)
# ==========================================================================
# KNN không gợi ý được cho người chưa có tương tác nào: ma trận không có dòng
# của họ, mọi độ tương đồng đều bằng 0. Trước đây API trả 404 cho trường hợp
# này, nghĩa là người dùng mới mở giao diện lên chỉ thấy báo lỗi — đúng y cái
# cold-start mà báo cáo phân tích ở mục 1.3.5 nhưng chưa xử lý trong mã. Lối
# lùi chuẩn mực là gợi ý theo độ phổ biến, và phải nói rõ với người dùng rằng
# đây là danh sách chung chứ chưa phải gợi ý cá nhân hóa.
_POPULAR_RANKING: Dict[str, List[Tuple[Any, int, float]]] = {}


def _popular_ranking(domain: str) -> List[Tuple[Any, int, float]]:
    """
    Thứ tự phổ biến giảm dần: (id, số lượt tương tác, điểm trung bình).

    Xếp theo SỐ LƯỢT trước, điểm trung bình chỉ dùng để phá hòa — nếu xếp theo
    điểm trung bình thì một phim duy nhất được chấm 5★ sẽ đứng trên cả nghìn
    phim được hàng trăm người chấm 4★.

    Tính một lần rồi giữ lại: dữ liệu huấn luyện không đổi trong vòng đời
    tiến trình, mà groupby trên 100.000 dòng ratings cho mỗi request thì lãng
    phí và làm hỏng chính con số độ trễ đang đo ở mục 2.6.
    """
    if domain in _POPULAR_RANKING:
        return _POPULAR_RANKING[domain]

    ranking: List[Tuple[Any, int, float]] = []
    if domain == "movie" and ENGINES.movie is not None and ENGINES.movie_ratings is not None:
        stats = ENGINES.movie_ratings.groupby("movieId")["rating"].agg(["count", "mean"])
        # Chỉ giữ phim có trong ma trận đã huấn luyện, để thẻ gợi ý vẫn tra
        # được tên và thể loại.
        known = ENGINES.movie.engine._ipos
        stats = stats[stats.index.isin(known.keys())]
        stats = stats.sort_values(["count", "mean"], ascending=[False, False])
        ranking = [
            (int(mid), int(row["count"]), float(row["mean"]))
            for mid, row in stats.iterrows()
        ]
    elif domain == "newitem" and ENGINES.newitem is not None:
        rec = ENGINES.newitem
        counts = np.asarray(rec.item_interaction_counts, dtype=np.int64)
        means = np.asarray(rec.item_mean_ratings, dtype=np.float64)
        if counts.size:
            # lexsort xét khóa CUỐI trước, nên số lượt phải đứng sau điểm.
            order = np.lexsort((-means, -counts))
            ranking = [
                (int(rec.idx_to_pid[int(i)]), int(counts[i]), float(means[i]))
                for i in order
            ]

    _POPULAR_RANKING[domain] = ranking
    return ranking


def _movie_popular_cards(n: int) -> List[Dict[str, Any]]:
    """Top-N phim phổ biến nhất, cho người dùng chưa có trong ma trận."""
    rec = ENGINES.movie
    cards: List[Dict[str, Any]] = []
    for movie_id, count, mean_rating in _popular_ranking("movie")[:n]:
        genres = rec._genres(movie_id)
        cards.append({
            "id": str(movie_id),
            "title": rec._title(movie_id),
            "category": genres.replace("|", " | ") or "Chung",
            "description": (
                f"Phim thuộc thể loại {genres.replace('|', ', ')}."
                if genres and genres != "(no genres listed)"
                else "Phim phổ biến trong toàn hệ thống."
            ),
            "tags": [g for g in genres.split("|") if g and g != "(no genres listed)"],
            "scoreLabel": f"Điểm trung bình: {mean_rating:.2f} / 5.0 ★ ({count:,} lượt chấm)",
            "reason": (
                f"Bạn chưa có lịch sử đánh giá — đây là phim được xem nhiều nhất "
                f"({count:,} lượt chấm, trung bình {mean_rating:.2f}★)"
            ),
            "score": round(float(mean_rating), 4),
            "cold_start": True,
        })
    return cards


def _newitem_popular_cards(n: int) -> List[Dict[str, Any]]:
    """Top-N sản phẩm bán chạy nhất, cho khách hàng chưa có trong dữ liệu."""
    products = ENGINES.products
    cards: List[Dict[str, Any]] = []
    for pid, count, mean_rating in _popular_ranking("newitem")[:n]:
        info = products.loc[pid] if products is not None and pid in products.index else None
        tags = str(info["tags"]) if info is not None else ""
        price = float(info["price_vnd"]) if info is not None else 0.0
        cards.append({
            "id": str(pid),
            "title": _vi(info["name"]) if info is not None else f"San pham #{pid}",
            "category": _vi(f"{info['category']} | {info['brand']}") if info is not None else "Hàng mới",
            "description": f"Giá {_vnd(price)} VND." if info is not None else "",
            "tags": [t.strip() for t in tags.split(",") if t.strip()][:4],
            "scoreLabel": f"Điểm trung bình: {mean_rating:.2f} / 5.0 ★ ({count:,} lượt mua)",
            "reason": (
                f"Bạn chưa có lịch sử mua hàng — đây là sản phẩm bán chạy nhất "
                f"({count:,} lượt mua, trung bình {mean_rating:.2f}★)"
            ),
            "score": round(float(mean_rating), 4),
            "cold_start": True,
        })
    return cards


def _movie_cards(user_id: int, n: int, algo: str = "item_based") -> List[Dict[str, Any]]:
    rec = ENGINES.movie_ub if algo == "user_based" else ENGINES.movie
    if rec is None:
        raise HTTPException(
            status_code=503,
            detail=f"Bien the '{algo}' cua mien movie chua nap duoc.",
        )
    engine = rec.engine
    if user_id not in engine._upos:
        # Người dùng mới (hoặc bị lọc ở bước build_user_item vì dưới 10 lượt
        # chấm): không có dòng trong ma trận nên KNN không chạy được. Lùi về
        # Most-Popular thay vì trả 404 — chính là baseline đang so sánh ở mục
        # 2.6.4 của báo cáo.
        return _movie_popular_cards(n)

    # Hàm giải thích của biến thể user-based cần biết người dùng này nằm ở
    # dòng nào của ma trận tương đồng user-user; gắn tạm vào engine để khỏi
    # phải đổi chữ ký của _movie_reason cho cả hai hướng.
    engine._u_self = engine._upos[user_id]
    top = engine.top_n(user_id, n=n)

    # Lịch sử chấm điểm cao của chính người này — để nói "vì bạn đã thích X"
    liked = rec.liked_by(user_id, ENGINES.movie_ratings, top=20)
    rated_ids = [
        int(m) for m in ENGINES.movie_ratings.loc[
            ENGINES.movie_ratings.userId == user_id, "movieId"
        ].tolist()
        if int(m) in engine._ipos
    ]

    cards: List[Dict[str, Any]] = []
    for movie_id, score in top:
        genres = rec._genres(movie_id)
        reason = _movie_reason(engine, rec, movie_id, rated_ids, liked)
        cards.append({
            "id": str(movie_id),
            "title": rec._title(movie_id),
            "category": genres.replace("|", " | ") or "Chung",
            "description": (
                f"Phim thuộc thể loại {genres.replace('|', ', ')}."
                if genres and genres != "(no genres listed)"
                else "Phim được gợi ý từ lịch sử đánh giá của bạn."
            ),
            "tags": [g for g in genres.split("|") if g and g != "(no genres listed)"],
            "scoreLabel": f"Điểm dự đoán: {score:.2f} / 5.0 ★",
            "reason": reason,
            "score": round(float(score), 4),
        })
    return cards


def _movie_reason(engine, rec, movie_id: int, rated_ids: List[int], liked) -> str:
    """
    Giải thích gợi ý bằng chính con số mô hình đã dùng.

    Với item-based CF, điểm dự đoán cho phim i là trung bình có trọng số
    similarity của các phim người dùng ĐÃ chấm. Nên lời giải thích trung
    thực nhất là: phim đã chấm nào có độ tương đồng cao nhất với phim i.
    Không bịa thêm chữ nào ngoài số liệu lấy từ `engine.sim_`.
    """
    if engine.user_based:
        return _movie_reason_user_based(engine, rec, movie_id, liked)
    try:
        if engine.sim_ is None or not rated_ids:
            raise ValueError
        ipos = engine._ipos
        i = ipos[movie_id]
        best_id, best_sim = None, -np.inf
        for mid in rated_ids:
            s = float(engine.sim_[i, ipos[mid]])
            if s > best_sim:
                best_sim, best_id = s, mid
        if best_id is None or not np.isfinite(best_sim) or best_sim <= 0:
            raise ValueError
        return (
            f"Vì bạn đã đánh giá '{rec._title(best_id)}' "
            f"(độ tương đồng Adjusted-Cosine: {best_sim:.2f})"
        )
    except (ValueError, KeyError, IndexError):
        if liked:
            title, star = liked[0]
            return f"Dựa trên lịch sử của bạn, nổi bật là '{title}' ({star:g}★)"
        return "Gợi ý từ nhóm người dùng có sở thích gần với bạn"


def _movie_reason_user_based(engine, rec, movie_id: int, liked) -> str:
    """
    Giải thích cho biến thể user-based.

    Ở hướng này mô hình không hề dùng độ tương đồng giữa hai bộ phim, nên câu
    "vì bạn đã xem phim X tương tự" là bịa. Điểm dự đoán là trung bình có
    trọng số theo độ tương đồng Pearson của NHỮNG NGƯỜI giống mình, vậy lời
    giải thích trung thực phải nói về người: có bao nhiêu người gần gu đã xem
    phim này, và người gần nhất chấm mấy sao.
    """
    try:
        i = engine._ipos[movie_id]
        sim_u = engine.sim_[engine._u_self].copy()
        sim_u[engine._u_self] = -np.inf
        raters = engine.mask_[:, i]
        cand = np.where(raters & np.isfinite(sim_u) & (sim_u > 0))[0]
        if cand.size == 0:
            raise ValueError
        best = cand[int(np.argmax(sim_u[cand]))]
        return (
            f"{cand.size} người có gu gần bạn đã xem phim này; gần nhất là "
            f"người dùng #{engine.user_ids_[best]} "
            f"(Pearson: {float(sim_u[best]):.2f}, chấm {float(engine.R_[best, i]):g}★)"
        )
    except (AttributeError, ValueError, KeyError, IndexError):
        if liked:
            title, star = liked[0]
            return f"Dựa trên lịch sử của bạn, nổi bật là '{title}' ({star:g}★)"
        return "Gợi ý từ nhóm người dùng có sở thích gần với bạn"


def _doc_cards(user_id: str, n: int, algo: str = "implicit_hybrid") -> List[Dict[str, Any]]:
    rec = {
        "tfidf_cosine": ENGINES.doc_tfidf,
        "implicit_hybrid": ENGINES.doc_hybrid,
    }.get(algo, ENGINES.doc)
    if rec is None:
        raise HTTPException(
            status_code=503,
            detail=f"Bien the '{algo}' cua mien document chua nap duoc.",
        )
    # Lịch sử = dữ liệu có sẵn + các lượt tải mới ghi qua POST /download,
    # nhờ vậy demo thấy được tác động ngay sau khi bấm tải.
    history = list(ENGINES.doc_history.get(str(user_id), []))
    if DB is not None:
        for row in DB.get_user_document_interactions(user_id):
            history.append({"doc_id": row["doc_id"], "weight": row["weight"]})
    # Lịch sử rỗng không còn là lỗi: rec.recommend({}) lùi về danh sách phổ
    # biến thật (xem DocumentRecommender.set_popularity), nên người dùng mới
    # vẫn nhận được Top-N kèm lời giải thích trung thực.
    liked = {h["doc_id"]: h["weight"] for h in history}
    raw = rec.recommend(liked, n=n)
    cards = []
    for item in raw:
        tags = item.get("tags") or []
        if isinstance(tags, str):
            tags = [t.strip() for t in tags.split(",") if t.strip()]

        # Mô tả LÀ tóm tắt của chính tài liệu. Trước đây chỗ này in lại
        # `similarity_to_key` dưới dạng phần trăm, nên thẻ #1 hiện 82,3% còn
        # thẻ #2 hiện 98,2% và trông như xếp hạng sai. Thực ra hai con số đó
        # đo hai thứ khác nhau: phần trăm là độ giống MỘT tài liệu nguồn, còn
        # thứ hạng tính trên điểm tổng hợp của CẢ lịch sử. Bỏ phần trăm khỏi
        # mô tả, để nó nằm đúng chỗ của nó trong câu giải thích.
        info = rec.doc_map.get(str(item["doc_id"]), {})
        abstract = str(info.get("abstract") or "").strip()
        if len(abstract) > 160:
            abstract = abstract[:159].rstrip() + "…"

        cards.append({
            "id": str(item["doc_id"]),
            "title": _vi(item["title"]),
            "category": _vi(item.get("category", "Tài liệu")),
            "description": _vi(abstract) or "Tài liệu phù hợp với chủ đề bạn đang quan tâm.",
            "tags": tags[:4],
            "scoreLabel": (
                f"Điểm phù hợp: {item['score']:.3f} "
                f"(tổng hợp từ {len(liked)} tài liệu bạn đã tải)"
                if liked
                else f"Mức phổ biến: {item['score']:.3f} (cao nhất = 1.000)"
            ),
            "reason": _vi(item.get("reason", "")),
            "score": item["score"],
            "cold_start": not liked,
        })
    return cards


def _newitem_score_label(item) -> str:
    """
    Nhãn điểm của tab Hàng mới.

    Điểm dự đoán bị kẹp về thang 1..5, nên những mục mà công thức
    mean-centered Item-CF cho kết quả vượt trần đều hiện đúng 5.00 và trông
    như nhau. Thứ tự xếp hạng thì vẫn đúng (xếp theo điểm thô), nên nhãn kèm
    luôn điểm thô để người xem thấy được mục nào thực sự nhỉnh hơn — nhưng
    diễn đạt bằng tiếng Việt, không in mã chiến lược nội bộ kiểu
    "item_cf_hybrid" cho người dùng cuối đọc; mã đó đã chuyển thành tên tiếng
    Việt đứng đầu câu giải thích.
    """
    raw = float(getattr(item, "score_raw", 0.0) or 0.0)
    if raw > item.score + 5e-4:
        return (
            f"Điểm dự đoán: {item.score:.2f} / 5.0 ★ "
            f"(điểm gốc {raw:.2f}, dùng để xếp hạng)"
        )
    return f"Điểm dự đoán: {item.score:.2f} / 5.0 ★"


def _newitem_cards(user_id: int, n: int, algo: str = "hybrid") -> List[Dict[str, Any]]:
    rec = ENGINES.newitem
    try:
        raw = rec.recommend_items_for_user(
            user_id, top_n=n, content_only=(algo == "content_knn")
        )
    except KeyError:
        # Khách hàng mới chưa từng mua gì: lùi về danh sách bán chạy.
        return _newitem_popular_cards(n)

    products = ENGINES.products
    cards = []
    for item in raw:
        info = products.loc[item.target_id] if item.target_id in products.index else None
        tags = str(info["tags"]) if info is not None else ""
        price = float(info["price_vnd"]) if info is not None else 0.0
        method = _NEWITEM_STRATEGY_VI.get(item.strategy, item.strategy)
        cards.append({
            "id": str(item.target_id),
            "title": _vi(item.name),
            "category": _vi(f"{info['category']} | {info['brand']}") if info is not None else "Hàng mới",
            "description": (
                f"Giá {_vnd(price)} VND. "
                + ("Hàng mới chưa có lịch sử mua." if info is not None
                   and int(info["is_new_item"]) == 1 else "")
            ).strip(),
            "tags": [t.strip() for t in tags.split(",") if t.strip()][:4],
            "scoreLabel": _newitem_score_label(item),
            "reason": f"{method} — {_vi(item.reason)}",
            "score": item.score,
        })
    return cards


# ==========================================================================
# Endpoint phụ trợ
# ==========================================================================
@app.get("/", tags=["health"])
def root() -> Dict[str, Any]:
    """
    Thông tin server + trạng thái ba module.

    Client gọi endpoint này khi vừa mở trang (timeout 1,5 giây) để quyết
    định dùng dữ liệu thật hay dữ liệu mô phỏng.
    """
    return {
        "service": "He goi y KNN - do an Tri tue nhan tao",
        "version": API_VERSION,
        "status": "ok",
        "engines": ENGINES.status(),
        "algorithms": {
            d: [{"key": a, "label": ALGO_LABELS.get(a, a)} for a in choices]
            for d, choices in ALGO_CHOICES.items()
        },
        "endpoints": [
            "GET  /recommend/{movie|document|newitem}?user_id=&n=&algo=",
            "GET  /recommend/user/{user_id}?domain=&n=",
            "GET  /recommend/item/{item_id}?domain=&n=",
            "POST /rating",
            "POST /download",
            "GET  /metrics",
            "GET  /users?domain=",
        ],
        "docs": "/docs",
    }


@app.get("/health", tags=["health"])
def health() -> Dict[str, Any]:
    """Kiểm tra sống/chết, dùng cho script kiểm thử tích hợp."""
    ready = [d for d in DOMAINS if ENGINES.ready(d)]
    return {"status": "ok", "ready_domains": ready, "n_ready": len(ready)}


@app.get("/users", tags=["health"])
def users(
    domain: str = Query("movie", pattern="^(movie|document|newitem)$"),
    limit: int = Query(20, ge=1, le=200),
) -> Dict[str, Any]:
    """
    Vài id người dùng có thật trong miền đó, để ô chọn ở client không phải
    đoán id và người chấm bấm vào là ra kết quả ngay.
    """
    ids: List[str] = []
    if domain == "movie" and ENGINES.movie is not None:
        ids = [str(u) for u in ENGINES.movie.engine.user_ids_[:limit]]
    elif domain == "document":
        ids = list(ENGINES.doc_history.keys())[:limit]
    elif domain == "newitem" and ENGINES.newitem is not None:
        ids = [str(u) for u in list(ENGINES.newitem.uid_to_idx.keys())[:limit]]
    return {"domain": domain, "count": len(ids), "user_ids": ids}


# ==========================================================================
# Endpoint gợi ý theo tab của client
# ==========================================================================
# CHÚ Ý THỨ TỰ KHAI BÁO: Starlette so khớp route theo đúng thứ tự đăng ký và
# lấy cái khớp đầu tiên. Đường dẫn chữ cố định "/recommend/new-item" phải
# đứng TRƯỚC "/recommend/{domain}", nếu không nó sẽ bị route tham số bắt mất
# rồi trả 422 vì "new-item" không khớp mẫu domain.
@app.get("/recommend/new-item", tags=["recommend"])
@app.get("/api/recommend/new-item", tags=["recommend"])
def recommend_users_for_new_item(
    item_id: int = Query(..., description="product_id cua hang moi"),
    k: int = Query(10, ge=1, le=50, description="so khach hang tra ve"),
    min_rating: float = Query(3.5, ge=1.0, le=5.0),
) -> Dict[str, Any]:
    """
    Bài toán ngược của cold-start: hàng vừa nhập về thì nên chào ai?

    Đây là truy vấn mà bộ phận kinh doanh cần thật — có 500 sản phẩm mới mà
    không biết gửi thông báo cho khách nào. Mô hình tìm k sản phẩm cũ giống
    sản phẩm mới nhất (theo đặc trưng nội dung), rồi lấy những khách đã chấm
    cao các sản phẩm đó.

    Đường dẫn `/recommend/new-item` giữ đúng hợp đồng mà
    `tests/test_integration_and_edges.py` (Hùng viết ở Tuần 4) giả định.
    """
    _require("newitem")
    if item_id not in ENGINES.newitem.pid_to_idx:
        raise HTTPException(status_code=404, detail=f"Khong co product_id={item_id}")

    t0 = time.perf_counter()
    raw = ENGINES.newitem.recommend_users_for_new_item(
        item_id, top_n=k, min_positive_rating=min_rating
    )
    ms = (time.perf_counter() - t0) * 1000

    name = (
        str(ENGINES.products.loc[item_id, "name"])
        if item_id in ENGINES.products.index else f"product {item_id}"
    )
    users_out = [
        {
            "user_id": item.target_id,
            "score": item.score,
            "strategy": item.strategy,
            "reason": item.reason,
        }
        for item in raw
    ]
    _log("newitem", "new_item", item_id, "content_knn_item_to_user",
         [u["user_id"] for u in users_out], ms)
    return {
        "domain": "newitem",
        "item_id": item_id,
        "item_name": name,
        "count": len(users_out),
        "latency_ms": round(ms, 2),
        "users": users_out,
    }


@app.get("/recommend/{domain}", tags=["recommend"])
def recommend_by_domain(
    domain: str = PathParam(..., pattern="^(movie|document|newitem)$"),
    user_id: str = Query(..., description='id nguoi dung, vi du "1" hoac "user_1"'),
    n: int = Query(10, ge=1, le=50, description="so ket qua top-N"),
    k: Optional[int] = Query(None, ge=1, le=50,
                             description="bi danh cua n (mot so script dung ten k)"),
    algo: Optional[str] = Query(None,
                                description="bien the thuat toan, xem ALGO_CHOICES"),
) -> Dict[str, Any]:
    """
    Gợi ý top-N cho một người dùng trong một miền dữ liệu.

    Đây là endpoint mà giao diện web gọi cho từng tab. Mỗi phần tử trả về
    đều kèm `reason` — yêu cầu bắt buộc của đồ án: gợi ý phải giải thích
    được, không phải hộp đen.
    """
    _require(domain)
    uid = _norm_user(user_id)
    if k is not None:
        n = k
    algo_key = _resolve_algo(domain, algo)
    t0 = time.perf_counter()

    if domain == "movie":
        cards = _movie_cards(_as_int(uid, "user_id"), n, algo_key)
    elif domain == "document":
        cards = _doc_cards(uid, n, algo_key)
    else:
        cards = _newitem_cards(_as_int(uid, "user_id"), n, algo_key)
    # Người dùng mới thì cả ba miền đều lùi về Most-Popular. Ghi đúng tên
    # chiến lược đã chạy vào nhật ký và vào phản hồi, nếu không thì bảng đo độ
    # trễ và `recommendation_logs` sẽ ghi là KNN trong khi thực tế không hề
    # chạy KNN lần nào.
    cold = bool(cards) and all(c.get("cold_start") for c in cards)
    algo_name = _algo_name(domain, algo_key)
    if cold:
        algo_name = f"Most-Popular — người dùng mới, chưa chạy {_algo_name(domain, algo_key)}"

    ms = (time.perf_counter() - t0) * 1000
    _log(domain, "user", uid, algo_name, [c["id"] for c in cards], ms)
    return {
        "domain": domain,
        "user_id": uid,
        "algo": "most_popular" if cold else algo_key,
        "algorithm": algo_name,
        "cold_start_user": cold,
        "profile": _profile(domain, uid),
        "count": len(cards),
        "latency_ms": round(ms, 2),
        "recommendations": cards,
    }


# ==========================================================================
# Năm endpoint theo thiết kế ở mục 2.1.2
# ==========================================================================
@app.get("/recommend/user/{user_id}", tags=["recommend"])
@app.get("/api/recommend/user/{user_id}", tags=["recommend"])
def recommend_for_user(
    user_id: str,
    domain: str = Query("movie", pattern="^(movie|document|newitem)$"),
    n: int = Query(10, ge=1, le=50),
    algo: Optional[str] = Query(None),
) -> Dict[str, Any]:
    """Gợi ý cá nhân hóa cho người dùng (endpoint 1/5 trong thiết kế)."""
    # Gọi trực tiếp như hàm Python nên phải truyền k=None tường minh: nếu bỏ
    # trống, tham số sẽ nhận giá trị mặc định là chính đối tượng Query(...)
    # chứ không phải None, và nhánh "k ghi đè n" sẽ chạy sai. Lý do đó áp
    # dụng y hệt cho `algo`.
    return recommend_by_domain(domain=domain, user_id=user_id, n=n, k=None, algo=algo)


@app.get("/recommend/item/{item_id}", tags=["recommend"])
@app.get("/api/recommend/item/{item_id}", tags=["recommend"])
def recommend_similar_items(
    item_id: str,
    domain: str = Query("movie", pattern="^(movie|document|newitem)$"),
    n: int = Query(10, ge=1, le=50),
) -> Dict[str, Any]:
    """
    Các mục tương tự một mục đang xem (endpoint 2/5).

    Dùng ma trận tương đồng item-item có sẵn nên không cần biết người dùng
    là ai — đúng tình huống "khách chưa đăng nhập vẫn phải gợi ý được".
    """
    _require(domain)
    t0 = time.perf_counter()
    results: List[Dict[str, Any]] = []

    if domain == "movie":
        mid = _as_int(item_id, "item_id")
        try:
            pairs = ENGINES.movie.similar_movies(mid, n=n)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc))
        results = [{"title": t, "similarity": s} for t, s in pairs]

    elif domain == "document":
        try:
            results = ENGINES.doc.similar_documents(str(item_id), n=n)
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=404, detail=f"doc_id={item_id}: {exc}")

    else:
        pid = _as_int(item_id, "item_id")
        if pid not in ENGINES.newitem.pid_to_idx:
            raise HTTPException(status_code=404, detail=f"Khong co product_id={pid}")
        for other_id, sim in ENGINES.newitem.find_similar_warm_items(pid, k=n):
            name = (
                str(ENGINES.products.loc[other_id, "name"])
                if other_id in ENGINES.products.index else f"product {other_id}"
            )
            results.append({"product_id": other_id, "name": name,
                            "similarity": round(float(sim), 4)})

    ms = (time.perf_counter() - t0) * 1000
    _log(domain, "item", item_id, f"similar_{domain}", [str(item_id)], ms)
    return {
        "domain": domain,
        "item_id": str(item_id),
        "count": len(results),
        "latency_ms": round(ms, 2),
        "similar": results,
    }


@app.post("/rating", tags=["feedback"], status_code=201)
@app.post("/api/rating", tags=["feedback"], status_code=201)
def post_rating(payload: RatingIn = Body(...)) -> Dict[str, Any]:
    """
    Ghi nhận một lượt chấm sao (endpoint 3/5) — phản hồi tường minh.

    Lưu ý về cách hoạt động: lượt chấm được ghi vào SQLite ngay, nhưng ma
    trận tương đồng của mô hình đã tính sẵn lúc khởi động nên gợi ý CHƯA
    thay đổi tức thì. Đây là lựa chọn thiết kế có chủ đích (huấn luyện lại
    theo chu kỳ ngoại tuyến), không phải thiếu sót: tính lại ma trận
    item-item cho mỗi lượt chấm sẽ khiến mỗi request mất vài giây. Khởi
    động lại server là mô hình nạp luôn dữ liệu mới.
    """
    if DB is None:
        raise HTTPException(status_code=503, detail="CSDL chua san sang")
    uid = _norm_user(payload.user_id)
    try:
        internal = DB.add_movie_rating(uid, payload.item_id, payload.rating)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    total = len(DB.get_user_movie_ratings(uid))
    return {
        "ok": True,
        "stored": {"user_id": uid, "item_id": payload.item_id, "rating": payload.rating},
        "internal_user_id": internal,
        "user_total_ratings_in_db": total,
        "note": "Da luu. Mo hinh dung cho lan huan luyen lai ke tiep.",
    }


@app.post("/download", tags=["feedback"], status_code=201)
@app.post("/api/download", tags=["feedback"], status_code=201)
def post_download(payload: DownloadIn = Body(...)) -> Dict[str, Any]:
    """
    Ghi nhận lượt tải / xem / đánh dấu tài liệu (endpoint 4/5) — phản hồi
    tiềm ẩn.

    Khác `POST /rating`: lượt tải có hiệu lực NGAY với gợi ý tài liệu, vì
    module tài liệu gợi ý từ lịch sử tương tác (đọc lúc có request) chứ
    không từ ma trận rating cố định. Bấm tải rồi gọi lại
    `/recommend/document` là thấy danh sách đổi — chỗ này demo rất rõ.
    """
    if DB is None:
        raise HTTPException(status_code=503, detail="CSDL chua san sang")
    uid = _norm_user(payload.user_id)
    try:
        internal = DB.log_download(uid, payload.item_id, payload.action)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    hist = DB.get_user_document_interactions(uid)
    return {
        "ok": True,
        "stored": {"user_id": uid, "doc_id": payload.item_id, "action": payload.action},
        "internal_user_id": internal,
        "user_history_size_in_db": len(hist),
        "note": "Co hieu luc ngay voi /recommend/document.",
    }


@app.get("/metrics", tags=["metrics"])
@app.get("/api/metrics", tags=["metrics"])
def metrics() -> Dict[str, Any]:
    """
    Độ đo chất lượng và tình hình vận hành (endpoint 5/5).

    Gồm hai phần:

    * `offline` — kết quả thực nghiệm đã chạy sẵn, đọc từ
      `experiments/results/experiment_results.json` (Hùng sinh ra ở Tuần 5).
      Không tính lại khi có request vì quét toàn bộ k mất vài phút.
    * `runtime`  — số lượt gọi và độ trễ thật của server, lấy từ bảng
      `recommendation_logs`. Đây là nguồn số liệu cho mục đo thời gian phản
      hồi API trong báo cáo.
    """
    out: Dict[str, Any] = {
        "engines": ENGINES.status(),
        "runtime": DB.metrics_summary() if DB is not None else {},
    }
    res_path = BASE_DIR / "experiments" / "results" / "experiment_results.json"
    if res_path.exists():
        try:
            import json

            data = json.loads(res_path.read_text(encoding="utf-8"))
            out["offline"] = {
                "source": "experiments/results/experiment_results.json",
                "keys": sorted(data.keys()) if isinstance(data, dict) else [],
                "data": data,
            }
        except Exception as exc:  # noqa: BLE001
            out["offline"] = {"error": f"khong doc duoc: {exc}"}
    else:
        out["offline"] = {"error": "chua co ket qua thuc nghiem (chay experiments/run_experiments.py)"}
    return out


# ==========================================================================
# Chạy trực tiếp: python api/main.py
# ==========================================================================
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "api.main:app",
        host=os.environ.get("MMT_HOST", "127.0.0.1"),
        port=int(os.environ.get("MMT_PORT", "8000")),
        reload=False,
    )
