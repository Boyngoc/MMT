"""Seed sample SQLite database for Week 4 integration testing (Hùng).

Creates ``MMT/data/sample_mmt.db`` using ``MMT/docs/schema.sql`` and loads:
- Movies & movie_ratings from MovieLens ml-latest-small
- Products & product_interactions from cleaned product datasets
- Documents & document_interactions from cleaned document datasets
- Sample recommendation_logs rows for API testing
"""

from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
SCHEMA_PATH = BASE_DIR / "docs" / "schema.sql"
RAW_DIR = BASE_DIR / "data" / "raw"
DEFAULT_DB_PATH = BASE_DIR / "data" / "sample_mmt.db"


def _extract_year(title: str) -> int | None:
    title = str(title).strip()
    if title.endswith(")") and len(title) >= 6 and title[-5:-1].isdigit():
        return int(title[-5:-1])
    return None


# Các bảng dữ liệu nghiệp vụ, xếp con trước cha để xóa không vướng khóa ngoại.
DATA_TABLES = (
    "movie_ratings",
    "product_interactions",
    "document_interactions",
    "movies",
    "products",
    "documents",
    "users",
)


def seed_database(
    db_path: Path = DEFAULT_DB_PATH,
    max_movie_ratings: int | None = None,
    fresh: bool = True,
) -> dict[str, int]:
    """Initialize SQLite schema and populate all tables with sample/clean data.

    ``fresh=True`` (mặc định) xóa hẳn file .db rồi dựng lại từ đầu — dùng cho
    ``data/sample_mmt.db`` và cho test.

    ``fresh=False`` giữ nguyên file đang có: chỉ dọn bảy bảng dữ liệu rồi nạp
    lại, KHÔNG đụng vào ``recommendation_logs``. Dùng khi nạp vào CSDL mà
    server đang chạy (``data/mmt.db``), để nhật ký độ trễ tích lũy trong các
    buổi demo trước không bị mất.
    """
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if fresh and db_path.exists():
        db_path.unlink()

    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(schema_sql)
        if not fresh:
            # Khóa ngoại đang tắt (mặc định của sqlite3), nên xóa theo thứ tự
            # con trước cha là đủ an toàn.
            for tbl in DATA_TABLES:
                conn.execute(f"DELETE FROM {tbl}")
            conn.execute(
                "DELETE FROM sqlite_sequence WHERE name IN (%s)"
                % ",".join("?" * len(DATA_TABLES)),
                DATA_TABLES,
            )

        # 1. Load MovieLens
        movies_df = pd.read_csv(RAW_DIR / "ml-latest-small" / "movies.csv")
        ratings_df = pd.read_csv(RAW_DIR / "ml-latest-small" / "ratings.csv")
        if max_movie_ratings is not None:
            ratings_df = ratings_df.head(max_movie_ratings)

        movie_users = sorted(ratings_df["userId"].astype(int).unique().tolist())
        prod_df = pd.read_csv(RAW_DIR / "products" / "products_clean.csv")
        prod_inter_df = pd.read_csv(RAW_DIR / "products" / "product_interactions_clean.csv")
        prod_users = sorted(prod_inter_df["user_id"].astype(int).unique().tolist())

        doc_df = pd.read_csv(RAW_DIR / "documents" / "documents_clean.csv")
        doc_inter_df = pd.read_csv(RAW_DIR / "documents" / "document_interactions_clean.csv")
        doc_users = sorted(doc_inter_df["user_id"].astype(int).unique().tolist())

        # Insert domain-scoped users and build lookup map
        user_rows = []
        for uid in movie_users:
            user_rows.append((str(uid), "movie", f"movie_user_{uid}", "standard"))
        for uid in prod_users:
            user_rows.append((str(uid), "product", f"prod_user_{uid}", "standard"))
        for uid in doc_users:
            user_rows.append((str(uid), "document", f"doc_user_{uid}", "standard"))
        # Add 1 cold-start new user per domain (0 historical interactions)
        user_rows.append(("99999", "movie", "new_movie_user", "cold_start"))
        user_rows.append(("99999", "product", "new_prod_user", "cold_start"))
        user_rows.append(("99999", "document", "new_doc_user", "cold_start"))

        conn.executemany(
            "INSERT INTO users (external_id, domain, username, segment) VALUES (?, ?, ?, ?)",
            user_rows,
        )

        user_pk_map = {
            (dom, int(ext_id)): pk
            for pk, ext_id, dom in conn.execute("SELECT user_id, external_id, domain FROM users").fetchall()
        }

        conn.executemany(
            "INSERT INTO movies (movie_id, title, genres, release_year) VALUES (?, ?, ?, ?)",
            [
                (int(r.movieId), str(r.title), str(r.genres), _extract_year(r.title))
                for r in movies_df.itertuples(index=False)
            ],
        )

        conn.executemany(
            "INSERT INTO movie_ratings (user_id, movie_id, rating, rated_at) VALUES (?, ?, ?, ?)",
            [
                (user_pk_map[("movie", int(r.userId))], int(r.movieId), float(r.rating), int(r.timestamp))
                for r in ratings_df.itertuples(index=False)
            ],
        )

        # 2. Load Products
        conn.executemany(
            """INSERT INTO products (
                product_id, name, category, brand, price_vnd, price_minmax, price_zscore,
                release_year, tags, description, is_new_item, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            [
                (
                    int(r.product_id),
                    str(r.name),
                    str(r.category),
                    str(r.brand),
                    float(r.price_vnd),
                    float(r.price_minmax),
                    float(r.price_zscore),
                    int(r.release_year),
                    str(r.tags),
                    str(r.description),
                    int(r.is_new_item),
                    str(r.created_at),
                )
                for r in prod_df.itertuples(index=False)
            ],
        )

        conn.executemany(
            """INSERT INTO product_interactions (
                user_id, product_id, interaction_type, rating, interacted_at
            ) VALUES (?, ?, ?, ?, ?)""",
            [
                (
                    user_pk_map[("product", int(r.user_id))],
                    int(r.product_id),
                    str(r.interaction_type),
                    float(r.rating),
                    str(r.interacted_at),
                )
                for r in prod_inter_df.itertuples(index=False)
            ],
        )

        # 3. Load Documents
        conn.executemany(
            """INSERT INTO documents (
                doc_id, title, category, tags, abstract, file_type, file_size_mb, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            [
                (
                    int(r.doc_id),
                    str(r.title),
                    str(r.category),
                    str(r.tags),
                    str(r.abstract),
                    str(r.file_type),
                    float(r.file_size_mb),
                    str(r.created_at),
                )
                for r in doc_df.itertuples(index=False)
            ],
        )

        conn.executemany(
            """INSERT INTO document_interactions (
                user_id, doc_id, action_type, weight, interacted_at
            ) VALUES (?, ?, ?, ?, ?)""",
            [
                (
                    user_pk_map[("document", int(r.user_id))],
                    int(r.doc_id),
                    str(r.action_type),
                    float(r.weight),
                    str(r.interacted_at),
                )
                for r in doc_inter_df.itertuples(index=False)
            ],
        )

        # 4. Seed initial recommendation logs
        # Chỉ thêm ở chế độ dựng mới. Khi nạp đè lên CSDL đang dùng thì nhật ký
        # thật của server có giá trị hơn hai dòng mẫu này.
        if fresh:
            conn.executemany(
                """INSERT INTO recommendation_logs (
                    domain, query_mode, target_id, algorithm, top_k, result_ids, latency_ms
                ) VALUES (?, ?, ?, ?, ?, ?, ?)""",
                [
                    ("product", "recommend_users", 461, "content_knn_item_to_user", 10, json.dumps([237, 213, 366]), 4.2),
                    ("product", "recommend_items", 1, "hybrid_switching_knn", 10, json.dumps([61, 117, 122]), 6.8),
                ],
            )

        conn.commit()

        counts = {}
        for tbl in [
            "users",
            "movies",
            "movie_ratings",
            "products",
            "product_interactions",
            "documents",
            "document_interactions",
            "recommendation_logs",
        ]:
            counts[tbl] = int(conn.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0])
        return counts
    finally:
        conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Nap du lieu tu data/raw vao SQLite theo docs/schema.sql.",
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=DEFAULT_DB_PATH,
        help=f"Duong dan file .db (mac dinh: {DEFAULT_DB_PATH})",
    )
    parser.add_argument(
        "--keep-logs",
        action="store_true",
        help="Giu nguyen file .db va bang recommendation_logs, chi nap lai cac bang du lieu.",
    )
    parser.add_argument(
        "--max-movie-ratings",
        type=int,
        default=None,
        help="Chi nap N dong rating dau tien (de chay thu cho nhanh).",
    )
    args = parser.parse_args()

    counts = seed_database(
        db_path=args.db,
        max_movie_ratings=args.max_movie_ratings,
        fresh=not args.keep_logs,
    )
    print(f"Seeded SQLite database at {args.db}:")
    print(json.dumps(counts, indent=2))


if __name__ == "__main__":
    main()
