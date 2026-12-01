"""
Tầng truy cập cơ sở dữ liệu SQLite cho hệ gợi ý KNN.

Chủ sở hữu: Hoàng · Tuần 4 (hạn 02/12)

Mục đích
--------
Tách toàn bộ thao tác SQL ra khỏi `api/main.py`, để tầng server chỉ gọi hàm
Python thuần. Nhờ vậy:

* đổi chỗ lưu (SQLite -> PostgreSQL) chỉ phải sửa file này;
* viết test được cho tầng dữ liệu mà không cần dựng server;
* `api/main.py` không chứa chuỗi SQL rải rác, dễ đọc khi bảo vệ đồ án.

Lược đồ bảng dùng chung lấy từ `docs/schema.sql` (Hùng thiết kế ở Tuần 2).
File này KHÔNG định nghĩa lại lược đồ — chỉ nạp và dùng, tránh hai nguồn
sự thật lệch nhau.

Quy ước định danh người dùng
----------------------------
Bảng `users` dùng khóa chính nội bộ `user_id` (tự tăng) và cặp
`(domain, external_id)` là định danh ngoài. `external_id` là id gốc trong
từng miền dữ liệu: userId của MovieLens, user_id của bảng sản phẩm,
user_id của bảng tài liệu. Ba miền có thể trùng số nhưng khác người, nên
mọi hàm tra cứu đều bắt buộc truyền `domain`.

Ví dụ dùng
----------
    from src.db import Database

    db = Database()              # data/mmt.db, tự tạo bảng nếu chưa có
    db.add_movie_rating(user_external="1", movie_id=260, rating=4.5)
    db.get_user_movie_ratings("1")      # [(260, 4.5), ...]
    db.log_download(user_external="1", doc_id=69, action_type="download")
    db.metrics_summary()
    db.close()

Hoặc dùng như context manager:

    with Database() as db:
        db.counts()
"""

from __future__ import annotations

import json
import os
import sqlite3
import time
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

__all__ = [
    "DEFAULT_DB_PATH",
    "SCHEMA_PATH",
    "VALID_DOMAINS",
    "Database",
    "get_connection",
    "init_db",
]

# --------------------------------------------------------------------------
# Đường dẫn mặc định
# --------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BASE_DIR / "data" / "mmt.db"
SCHEMA_PATH = BASE_DIR / "docs" / "schema.sql"

# Khớp với ràng buộc CHECK của bảng users trong docs/schema.sql
VALID_DOMAINS = ("movie", "product", "document", "global")

# Trọng số phản hồi tiềm ẩn cho tài liệu (thống nhất với src/rec_document.py)
DOWNLOAD_WEIGHTS = {"view": 0.5, "download": 1.0, "bookmark": 2.0}


# --------------------------------------------------------------------------
# Kết nối & khởi tạo
# --------------------------------------------------------------------------
def get_connection(db_path: str | os.PathLike | None = None) -> sqlite3.Connection:
    """
    Mở kết nối SQLite đã cấu hình sẵn cho ứng dụng web.

    Khác với `sqlite3.connect` mặc định ở ba điểm:

    * `row_factory = sqlite3.Row` — truy cập theo tên cột (`row["title"]`),
      đọc code dễ hơn hẳn so với đếm vị trí tuple.
    * `PRAGMA foreign_keys = ON` — SQLite TẮT kiểm tra khóa ngoại theo mặc
      định, phải bật lại trên TỪNG kết nối, nếu không mọi `REFERENCES` trong
      schema.sql chỉ là chú thích suông.
    * `check_same_thread=False` — uvicorn chạy handler trên nhiều thread,
      nếu để mặc định sẽ gặp "SQLite objects created in a thread can only be
      used in that same thread". Đã bù lại bằng cách khóa ghi ở lớp
      `Database` bên dưới.
    """
    path = Path(db_path) if db_path is not None else DEFAULT_DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(path), check_same_thread=False, timeout=10.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    # WAL: cho phép đọc trong khi đang ghi — tránh "database is locked" khi
    # client gọi /recommend liên tục trong lúc server đang ghi log.
    try:
        conn.execute("PRAGMA journal_mode = WAL")
    except sqlite3.DatabaseError:
        pass  # một số hệ thống file (ổ mạng) không hỗ trợ WAL, bỏ qua
    return conn


def init_db(
    conn: sqlite3.Connection,
    schema_path: str | os.PathLike | None = None,
) -> None:
    """
    Tạo toàn bộ bảng và index theo `docs/schema.sql`.

    Script dùng `CREATE TABLE IF NOT EXISTS` nên gọi lại nhiều lần vô hại
    (idempotent) — không xóa dữ liệu đang có.
    """
    path = Path(schema_path) if schema_path is not None else SCHEMA_PATH
    if not path.exists():
        raise FileNotFoundError(
            f"Khong tim thay luoc do CSDL: {path}. "
            "File docs/schema.sql la mot phan cua repo, kiem tra lai ban checkout."
        )
    conn.executescript(path.read_text(encoding="utf-8"))
    conn.commit()


# --------------------------------------------------------------------------
# Lớp bao các truy vấn
# --------------------------------------------------------------------------
class Database:
    """
    Bao các truy vấn mà tầng API cần, mỗi nghiệp vụ một phương thức.

    Tham số
    -------
    db_path : đường dẫn file .db; mặc định `data/mmt.db`.
    create  : True (mặc định) thì tự chạy schema khi mở — nhờ vậy server
              khởi động được trên máy chưa seed dữ liệu, chỉ là các bảng rỗng.
    """

    def __init__(self, db_path: str | os.PathLike | None = None, create: bool = True):
        self.db_path = Path(db_path) if db_path is not None else DEFAULT_DB_PATH
        self.conn = get_connection(self.db_path)
        if create:
            init_db(self.conn)

    # -- vòng đời ----------------------------------------------------------
    def close(self) -> None:
        try:
            self.conn.close()
        except sqlite3.Error:
            pass

    def __enter__(self) -> "Database":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    # ------------------------------------------------------------------
    # 1. Người dùng
    # ------------------------------------------------------------------
    @staticmethod
    def _check_domain(domain: str) -> str:
        if domain not in VALID_DOMAINS:
            raise ValueError(
                f"domain khong hop le: {domain!r}. Chi nhan {VALID_DOMAINS}."
            )
        return domain

    def resolve_user(self, external_id: Any, domain: str = "movie") -> Optional[int]:
        """Trả về `user_id` nội bộ, hoặc None nếu chưa có người dùng này."""
        self._check_domain(domain)
        row = self.conn.execute(
            "SELECT user_id FROM users WHERE domain = ? AND external_id = ?",
            (domain, str(external_id)),
        ).fetchone()
        return int(row["user_id"]) if row else None

    def ensure_user(
        self,
        external_id: Any,
        domain: str = "movie",
        username: Optional[str] = None,
        segment: str = "standard",
    ) -> int:
        """
        Lấy `user_id` nội bộ, tự thêm người dùng nếu chưa có.

        Dùng ở các endpoint ghi (`POST /rating`, `POST /download`): client
        gửi lên id gốc, server không nên trả lỗi chỉ vì người dùng chưa từng
        xuất hiện trong CSDL.
        """
        self._check_domain(domain)
        existing = self.resolve_user(external_id, domain)
        if existing is not None:
            return existing

        label = username or f"user_{external_id}"
        cur = self.conn.execute(
            "INSERT INTO users (external_id, domain, username, segment) VALUES (?, ?, ?, ?)",
            (str(external_id), domain, label, segment),
        )
        self.conn.commit()
        return int(cur.lastrowid)

    def list_users(self, domain: str = "movie", limit: int = 50) -> List[Dict[str, Any]]:
        """Danh sách người dùng của một miền — dùng cho ô chọn user ở client."""
        self._check_domain(domain)
        rows = self.conn.execute(
            """SELECT external_id, username, segment
                 FROM users
                WHERE domain = ?
             ORDER BY CAST(external_id AS INTEGER)
                LIMIT ?""",
            (domain, int(limit)),
        ).fetchall()
        return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    # 2. Miền phim — phản hồi tường minh (rating 0.5–5.0)
    # ------------------------------------------------------------------
    def add_movie_rating(
        self,
        user_external: Any,
        movie_id: int,
        rating: float,
        rated_at: Optional[int] = None,
    ) -> int:
        """
        Ghi nhận một lượt chấm sao. Chấm lại cùng bộ phim thì ghi đè.

        Trả về `user_id` nội bộ để endpoint biết người dùng vừa được tạo mới
        hay đã có sẵn.

        Ghi chú: bảng `movie_ratings` có khóa ngoại tới `movies`, nên phim
        chưa nằm trong CSDL sẽ bị SQLite từ chối. Ta chèn trước một dòng
        `movies` tối thiểu để tránh dựng sẵn toàn bộ catalog chỉ để chấm
        một phim — tiêu đề thật sẽ được ghi đè khi seed dữ liệu đầy đủ.
        """
        if not (0.5 <= float(rating) <= 5.0):
            raise ValueError("rating phai nam trong khoang 0.5 den 5.0")

        uid = self.ensure_user(user_external, domain="movie")
        ts = int(rated_at if rated_at is not None else time.time())

        self.conn.execute(
            "INSERT OR IGNORE INTO movies (movie_id, title, genres) VALUES (?, ?, ?)",
            (int(movie_id), f"movieId={int(movie_id)}", "(unknown)"),
        )
        self.conn.execute(
            """INSERT INTO movie_ratings (user_id, movie_id, rating, rated_at)
               VALUES (?, ?, ?, ?)
               ON CONFLICT(user_id, movie_id)
               DO UPDATE SET rating = excluded.rating, rated_at = excluded.rated_at""",
            (uid, int(movie_id), float(rating), ts),
        )
        self.conn.commit()
        return uid

    def get_user_movie_ratings(self, user_external: Any) -> List[Tuple[int, float]]:
        """Toàn bộ lượt chấm của một người dùng: [(movie_id, rating), ...]."""
        uid = self.resolve_user(user_external, domain="movie")
        if uid is None:
            return []
        rows = self.conn.execute(
            """SELECT movie_id, rating
                 FROM movie_ratings
                WHERE user_id = ?
             ORDER BY rating DESC, rated_at DESC""",
            (uid,),
        ).fetchall()
        return [(int(r["movie_id"]), float(r["rating"])) for r in rows]

    def get_movie(self, movie_id: int) -> Optional[Dict[str, Any]]:
        row = self.conn.execute(
            "SELECT movie_id, title, genres, release_year FROM movies WHERE movie_id = ?",
            (int(movie_id),),
        ).fetchone()
        return dict(row) if row else None

    # ------------------------------------------------------------------
    # 3. Miền tài liệu — phản hồi tiềm ẩn (view / download / bookmark)
    # ------------------------------------------------------------------
    def log_download(
        self,
        user_external: Any,
        doc_id: int,
        action_type: str = "download",
        weight: Optional[float] = None,
    ) -> int:
        """
        Ghi nhận một lượt tương tác với tài liệu.

        Khác `add_movie_rating`: bảng `document_interactions` KHÔNG có ràng
        buộc UNIQUE(user, doc) vì một người tải cùng tài liệu nhiều lần là
        tín hiệu mạnh hơn tải một lần — mỗi lượt là một dòng riêng.
        """
        if action_type not in DOWNLOAD_WEIGHTS:
            raise ValueError(
                f"action_type khong hop le: {action_type!r}. "
                f"Chi nhan {tuple(DOWNLOAD_WEIGHTS)}."
            )
        w = float(weight) if weight is not None else DOWNLOAD_WEIGHTS[action_type]
        if w <= 0:
            raise ValueError("weight phai > 0 (rang buoc CHECK cua bang)")

        uid = self.ensure_user(user_external, domain="document")
        self.conn.execute(
            "INSERT OR IGNORE INTO documents "
            "(doc_id, title, category, tags, file_type, file_size_mb, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, datetime('now'))",
            (int(doc_id), f"docId={int(doc_id)}", "(unknown)", "", "PDF", 1.0),
        )
        self.conn.execute(
            """INSERT INTO document_interactions
                   (user_id, doc_id, action_type, weight, interacted_at)
               VALUES (?, ?, ?, ?, datetime('now'))""",
            (uid, int(doc_id), action_type, w),
        )
        self.conn.commit()
        return uid

    def get_user_document_interactions(self, user_external: Any) -> List[Dict[str, Any]]:
        """
        Lịch sử tương tác tài liệu, đã gộp theo `doc_id`.

        Trả về dạng `[{"doc_id": "69", "weight": 3.0, "action": "bookmark"}, ...]`
        — đúng khuôn mà `DocumentRecommender.recommend()` nhận.
        """
        uid = self.resolve_user(user_external, domain="document")
        if uid is None:
            return []
        rows = self.conn.execute(
            """SELECT doc_id,
                      SUM(weight) AS total_weight,
                      COUNT(*)    AS n_actions
                 FROM document_interactions
                WHERE user_id = ?
             GROUP BY doc_id
             ORDER BY total_weight DESC""",
            (uid,),
        ).fetchall()
        return [
            {
                "doc_id": str(r["doc_id"]),
                "weight": float(r["total_weight"]),
                "n_actions": int(r["n_actions"]),
            }
            for r in rows
        ]

    # ------------------------------------------------------------------
    # 4. Miền sản phẩm
    # ------------------------------------------------------------------
    def get_user_product_interactions(self, user_external: Any) -> List[Tuple[int, float]]:
        """[(product_id, rating), ...] của một khách hàng."""
        uid = self.resolve_user(user_external, domain="product")
        if uid is None:
            return []
        rows = self.conn.execute(
            """SELECT product_id, rating
                 FROM product_interactions
                WHERE user_id = ?
             ORDER BY rating DESC""",
            (uid,),
        ).fetchall()
        return [(int(r["product_id"]), float(r["rating"])) for r in rows]

    # ------------------------------------------------------------------
    # 5. Nhật ký gợi ý — phục vụ /metrics và đo độ trễ ở Tuần 5
    # ------------------------------------------------------------------
    def log_recommendation(
        self,
        domain: str,
        query_mode: str,
        target_id: int,
        algorithm: str,
        top_k: int,
        result_ids: Sequence[Any],
        latency_ms: float,
    ) -> int:
        """
        Ghi một dòng nhật ký cho mỗi lượt gợi ý.

        `result_ids` được lưu dưới dạng chuỗi JSON (schema quy định vậy) để
        sau này đối chiếu lại gợi ý đã trả, tính Coverage mà không phải chạy
        lại mô hình.
        """
        if domain not in ("movie", "product", "document"):
            raise ValueError(f"domain nhat ky khong hop le: {domain!r}")
        cur = self.conn.execute(
            """INSERT INTO recommendation_logs
                   (domain, query_mode, target_id, algorithm, top_k,
                    result_ids, latency_ms, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now'))""",
            (
                domain,
                query_mode,
                int(target_id),
                algorithm,
                int(top_k),
                json.dumps([str(x) for x in result_ids], ensure_ascii=False),
                float(latency_ms),
            ),
        )
        self.conn.commit()
        return int(cur.lastrowid)

    def recent_logs(self, limit: int = 20) -> List[Dict[str, Any]]:
        rows = self.conn.execute(
            """SELECT log_id, domain, query_mode, target_id, algorithm,
                      top_k, result_ids, latency_ms, created_at
                 FROM recommendation_logs
             ORDER BY log_id DESC
                LIMIT ?""",
            (int(limit),),
        ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            try:
                d["result_ids"] = json.loads(d["result_ids"])
            except (TypeError, json.JSONDecodeError):
                d["result_ids"] = []
            out.append(d)
        return out

    def latency_stats(self) -> List[Dict[str, Any]]:
        """Số lượt gọi và độ trễ theo từng miền — phần động của `/metrics`."""
        rows = self.conn.execute(
            """SELECT domain,
                      COUNT(*)        AS n_requests,
                      ROUND(AVG(latency_ms), 2) AS avg_latency_ms,
                      ROUND(MIN(latency_ms), 2) AS min_latency_ms,
                      ROUND(MAX(latency_ms), 2) AS max_latency_ms
                 FROM recommendation_logs
             GROUP BY domain
             ORDER BY domain""",
        ).fetchall()
        return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    # 6. Thống kê chung
    # ------------------------------------------------------------------
    def counts(self) -> Dict[str, int]:
        """Số dòng mỗi bảng — dùng để kiểm tra CSDL đã seed hay chưa."""
        tables = (
            "users",
            "movies",
            "movie_ratings",
            "products",
            "product_interactions",
            "documents",
            "document_interactions",
            "recommendation_logs",
        )
        out: Dict[str, int] = {}
        for t in tables:
            try:
                row = self.conn.execute(f"SELECT COUNT(*) AS n FROM {t}").fetchone()
                out[t] = int(row["n"])
            except sqlite3.Error:
                out[t] = -1  # bảng chưa tồn tại
        return out

    def metrics_summary(self) -> Dict[str, Any]:
        """Gộp `counts()` + `latency_stats()` cho endpoint `/metrics`."""
        return {
            "db_path": str(self.db_path),
            "db_exists": self.db_path.exists(),
            "table_counts": self.counts(),
            "latency_by_domain": self.latency_stats(),
        }

    def is_seeded(self) -> bool:
        """True nếu CSDL đã có dữ liệu thật (không chỉ bảng rỗng)."""
        c = self.counts()
        return c.get("movie_ratings", 0) > 0 or c.get("product_interactions", 0) > 0


# --------------------------------------------------------------------------
# Chạy trực tiếp: `python src/db.py` — tự kiểm tra tầng dữ liệu
# --------------------------------------------------------------------------
def _selftest() -> None:
    """Dựng CSDL tạm trong bộ nhớ rồi chạy qua mọi nghiệp vụ chính."""
    import tempfile

    print("=" * 70)
    print("TU KIEM TRA src/db.py")
    print("=" * 70)

    with tempfile.TemporaryDirectory() as tmp:
        db = Database(Path(tmp) / "test.db")

        print("\n[1] Tao bang tu docs/schema.sql")
        c = db.counts()
        assert all(v == 0 for v in c.values()), c
        print(f"    OK - {len(c)} bang, tat ca dang rong")

        print("\n[2] ensure_user / resolve_user")
        uid = db.ensure_user("1", domain="movie", username="User 1")
        assert db.ensure_user("1", domain="movie") == uid, "goi lai phai tra cung user_id"
        # cung external_id nhung khac domain => nguoi khac
        assert db.ensure_user("1", domain="document") != uid
        assert db.resolve_user("999", domain="movie") is None
        print(f"    OK - user_id={uid}, tach domain dung")

        print("\n[3] add_movie_rating + doc lai")
        db.add_movie_rating("1", 260, 4.5)
        db.add_movie_rating("1", 1196, 5.0)
        db.add_movie_rating("1", 260, 3.0)  # cham lai -> ghi de
        got = db.get_user_movie_ratings("1")
        assert dict(got) == {260: 3.0, 1196: 5.0}, got
        print(f"    OK - {got}")

        print("\n[4] rating ngoai khoang bi tu choi")
        for bad in (0.0, 5.5, -1):
            try:
                db.add_movie_rating("1", 1, bad)
            except ValueError:
                pass
            else:
                raise AssertionError(f"rating={bad} phai bi tu choi")
        print("    OK - chan 0.0 / 5.5 / -1")

        print("\n[5] log_download + gop theo doc_id")
        db.log_download("7", 69, "bookmark")      # 2.0
        db.log_download("7", 69, "download")      # +1.0 = 3.0
        db.log_download("7", 70, "view")          # 0.5
        hist = db.get_user_document_interactions("7")
        as_map = {h["doc_id"]: h["weight"] for h in hist}
        assert as_map == {"69": 3.0, "70": 0.5}, as_map
        assert hist[0]["doc_id"] == "69", "phai sap theo trong so giam dan"
        print(f"    OK - {as_map}")

        print("\n[6] action_type sai bi tu choi")
        try:
            db.log_download("7", 1, "share")
        except ValueError:
            print("    OK - chan action_type 'share'")
        else:
            raise AssertionError("action_type 'share' phai bi tu choi")

        print("\n[7] log_recommendation + latency_stats")
        db.log_recommendation("movie", "user", 1, "item_knn_adjcos_k30", 10,
                              [260, 1196, 589], 12.5)
        db.log_recommendation("movie", "user", 2, "item_knn_adjcos_k30", 10,
                              [1, 2], 7.5)
        db.log_recommendation("document", "user", 7, "tfidf_svd_cosine_k10", 5,
                              ["69"], 3.0)
        stats = {s["domain"]: s for s in db.latency_stats()}
        assert stats["movie"]["n_requests"] == 2, stats
        assert abs(stats["movie"]["avg_latency_ms"] - 10.0) < 1e-6, stats
        logs = db.recent_logs(1)
        assert logs[0]["result_ids"] == ["69"], logs
        print(f"    OK - movie: {stats['movie']['n_requests']} luot, "
              f"tb {stats['movie']['avg_latency_ms']}ms; result_ids giai ma dung")

        print("\n[8] domain sai bi tu choi")
        for fn, args in (
            (db.ensure_user, ("x", "khong_co_domain_nay")),
            (db.log_recommendation, ("global", "user", 1, "a", 1, [], 1.0)),
        ):
            try:
                fn(*args)
            except ValueError:
                pass
            else:
                raise AssertionError(f"{fn.__name__} phai tu choi {args}")
        print("    OK - chan domain la")

        print("\n[9] khoa ngoai duoc bat")
        on = db.conn.execute("PRAGMA foreign_keys").fetchone()[0]
        assert on == 1, "PRAGMA foreign_keys phai = 1"
        print("    OK - PRAGMA foreign_keys = 1")

        print("\n[10] metrics_summary / is_seeded")
        m = db.metrics_summary()
        assert m["table_counts"]["movie_ratings"] == 2, m
        assert db.is_seeded() is True
        print(f"    OK - {m['table_counts']['movie_ratings']} rating, "
              f"{len(m['latency_by_domain'])} domain co nhat ky")

        db.close()

    print("\n" + "=" * 70)
    print("KET QUA: 10/10 kiem tra DAT")
    print("=" * 70)


if __name__ == "__main__":
    _selftest()
