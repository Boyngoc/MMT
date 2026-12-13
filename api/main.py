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
from typing import Any, Dict, List, Optional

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
from src.rec_document import DocumentRecommender  # noqa: E402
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


# ==========================================================================
# Trạng thái toàn cục: các mô hình đã huấn luyện
# ==========================================================================
@dataclass
class Engines:
    """Giữ ba mô hình đã fit + dữ liệu phụ trợ để sinh lời giải thích."""

    movie: Optional[MovieRecommender] = None
    movie_ratings: Optional[pd.DataFrame] = None
    movie_algo: str = ""

    doc: Optional[DocumentRecommender] = None
    doc_history: Dict[str, List[Dict[str, Any]]] = field(default_factory=dict)
    doc_algo: str = ""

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
            "document": {"ready": self.doc is not None, "algorithm": self.doc_algo},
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
    print(f"    [movie]    R={R.shape}  k={MOVIE_K}  item-based adjusted-cosine "
          f"(loc >={MOVIE_MIN_USER} luot/user, >={MOVIE_MIN_ITEM} luot/phim)")


def _load_documents(e: Engines) -> None:
    docs = pd.read_csv(DOC_DIR / "documents_clean.csv")
    inter = pd.read_csv(DOC_DIR / "document_interactions_clean.csv")
    docs.columns = [c.strip().lstrip("﻿") for c in docs.columns]
    inter.columns = [c.strip().lstrip("﻿") for c in inter.columns]

    e.doc = DocumentRecommender(
        max_features=5000, ngram_range=(1, 2), n_components=50, k=10
    ).fit(docs, id_col="doc_id", text_cols=["title", "abstract", "tags"])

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
    print(f"    [document] {len(docs)} tai lieu  {len(hist)} nguoi dung co lich su")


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
def _movie_cards(user_id: int, n: int) -> List[Dict[str, Any]]:
    rec = ENGINES.movie
    engine = rec.engine
    if user_id not in engine._upos:
        raise HTTPException(
            status_code=404,
            detail=(
                f"Khong co userId={user_id} trong ma tran da huan luyen. "
                "Nguoi dung co duoi 10 luot cham da bi loc o buoc build_user_item."
            ),
        )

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
                f"Phim thuoc the loai {genres.replace('|', ', ')}."
                if genres and genres != "(no genres listed)"
                else "Phim duoc goi y tu lich su danh gia cua ban."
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
    try:
        if engine.user_based or engine.sim_ is None or not rated_ids:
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


def _doc_cards(user_id: str, n: int) -> List[Dict[str, Any]]:
    rec = ENGINES.doc
    # Lịch sử = dữ liệu có sẵn + các lượt tải mới ghi qua POST /download,
    # nhờ vậy demo thấy được tác động ngay sau khi bấm tải.
    history = list(ENGINES.doc_history.get(str(user_id), []))
    if DB is not None:
        for row in DB.get_user_document_interactions(user_id):
            history.append({"doc_id": row["doc_id"], "weight": row["weight"]})
    if not history:
        raise HTTPException(
            status_code=404,
            detail=f"Nguoi dung {user_id} chua co lich su tuong tac tai lieu nao.",
        )

    raw = rec.recommend({h["doc_id"]: h["weight"] for h in history}, n=n)
    cards = []
    for item in raw:
        tags = item.get("tags") or []
        if isinstance(tags, str):
            tags = [t.strip() for t in tags.split(",") if t.strip()]
        cards.append({
            "id": str(item["doc_id"]),
            "title": item["title"],
            "category": item.get("category", "Tài liệu"),
            "description": f"Độ tương đồng nội dung với tài liệu bạn đã quan tâm: "
                           f"{item.get('similarity_to_key', 0) * 100:.1f}%",
            "tags": tags[:4],
            "scoreLabel": f"Điểm phù hợp: {item['score']:.3f}",
            "reason": item.get("reason", ""),
            "score": item["score"],
        })
    return cards


def _newitem_score_label(item) -> str:
    """
    Nhãn điểm của tab Hàng mới.

    Điểm dự đoán bị kẹp về thang 1..5, nên những mục mà công thức
    mean-centered Item-CF cho kết quả vượt trần đều hiện đúng 5.00 và trông
    như nhau. Thứ tự xếp hạng thì vẫn đúng (xếp theo điểm thô), nên nhãn kèm
    luôn điểm thô để người xem thấy được mục nào thực sự nhỉnh hơn.
    """
    raw = float(getattr(item, "score_raw", 0.0) or 0.0)
    if raw > item.score + 5e-4:
        return f"Điểm dự đoán: {item.score:.2f} (thô {raw:.2f} · {item.strategy})"
    return f"Điểm dự đoán: {item.score:.2f} ({item.strategy})"


def _newitem_cards(user_id: int, n: int) -> List[Dict[str, Any]]:
    rec = ENGINES.newitem
    try:
        raw = rec.recommend_items_for_user(user_id, top_n=n)
    except KeyError:
        raise HTTPException(
            status_code=404,
            detail=f"Khong co khach hang user_id={user_id} trong du lieu san pham.",
        )

    products = ENGINES.products
    cards = []
    for item in raw:
        info = products.loc[item.target_id] if item.target_id in products.index else None
        tags = str(info["tags"]) if info is not None else ""
        price = float(info["price_vnd"]) if info is not None else 0.0
        cards.append({
            "id": str(item.target_id),
            "title": item.name,
            "category": (f"{info['category']} | {info['brand']}" if info is not None else "Hàng mới"),
            "description": (
                f"Giá {price:,.0f} VND. "
                + ("Hàng mới chưa có lịch sử mua." if info is not None
                   and int(info["is_new_item"]) == 1 else "")
            ).strip(),
            "tags": [t.strip() for t in tags.split(",") if t.strip()][:4],
            "scoreLabel": _newitem_score_label(item),
            "reason": item.reason,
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
        "endpoints": [
            "GET  /recommend/{movie|document|newitem}?user_id=&n=",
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
    t0 = time.perf_counter()

    if domain == "movie":
        cards = _movie_cards(_as_int(uid, "user_id"), n)
        algo = ENGINES.movie_algo
    elif domain == "document":
        cards = _doc_cards(uid, n)
        algo = ENGINES.doc_algo
    else:
        cards = _newitem_cards(_as_int(uid, "user_id"), n)
        algo = ENGINES.newitem_algo

    ms = (time.perf_counter() - t0) * 1000
    _log(domain, "user", uid, algo, [c["id"] for c in cards], ms)
    return {
        "domain": domain,
        "user_id": uid,
        "algorithm": algo,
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
) -> Dict[str, Any]:
    """Gợi ý cá nhân hóa cho người dùng (endpoint 1/5 trong thiết kế)."""
    # Gọi trực tiếp như hàm Python nên phải truyền k=None tường minh: nếu bỏ
    # trống, tham số sẽ nhận giá trị mặc định là chính đối tượng Query(...)
    # chứ không phải None, và nhánh "k ghi đè n" sẽ chạy sai.
    return recommend_by_domain(domain=domain, user_id=user_id, n=n, k=None)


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
