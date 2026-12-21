"""
Kiểm thử tầng server và tầng cơ sở dữ liệu.

Chủ sở hữu: Hoàng · phần kiểm thử cho `src/db.py` và `api/main.py`.

Cách chạy (từ thư mục gốc dự án, đã activate .venv):

    python tests/test_hoang_api_db.py

Không cần bật server trước: `TestClient` của FastAPI tự chạy vòng đời ứng
dụng trong tiến trình test, kể cả bước nạp ba mô hình gợi ý (mất khoảng
0,3 giây nên để nạp thật, không giả lập).

Mỗi lần chạy dùng một file SQLite tạm riêng (biến `MMT_DB_PATH`), nên test
không bao giờ chạm vào `data/mmt.db` của máy đang phát triển.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

# Phải đặt MMT_DB_PATH TRƯỚC khi import api.main, vì CSDL được mở trong
# lifespan dựa trên biến môi trường đọc lúc khởi động.
_TMPDIR = tempfile.TemporaryDirectory()
os.environ["MMT_DB_PATH"] = str(Path(_TMPDIR.name) / "test_api.db")

from fastapi.testclient import TestClient  # noqa: E402

from api.main import app  # noqa: E402
from src.db import Database  # noqa: E402


def tearDownModule() -> None:
    _TMPDIR.cleanup()


# ==========================================================================
# 1. Tầng dữ liệu
# ==========================================================================
class TestDatabaseLayer(unittest.TestCase):
    """src/db.py — ghi/đọc và các ràng buộc."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Database(Path(self.tmp.name) / "t.db")

    def tearDown(self) -> None:
        self.db.close()
        self.tmp.cleanup()

    def test_schema_creates_all_tables(self) -> None:
        """Mở CSDL mới phải dựng đủ 8 bảng theo docs/schema.sql."""
        counts = self.db.counts()
        self.assertEqual(len(counts), 8)
        self.assertNotIn(-1, counts.values(), "co bang chua duoc tao")

    def test_same_external_id_different_domain_is_different_person(self) -> None:
        """userId=1 của MovieLens và user_id=1 của tài liệu là hai người."""
        a = self.db.ensure_user("1", domain="movie")
        b = self.db.ensure_user("1", domain="document")
        self.assertNotEqual(a, b)
        self.assertEqual(self.db.ensure_user("1", domain="movie"), a)

    def test_rating_upsert_not_duplicate(self) -> None:
        """Chấm lại cùng một phim phải ghi đè, không tạo dòng thứ hai."""
        self.db.add_movie_rating("1", 260, 4.0)
        self.db.add_movie_rating("1", 260, 2.5)
        self.assertEqual(self.db.get_user_movie_ratings("1"), [(260, 2.5)])

    def test_rating_out_of_range_rejected(self) -> None:
        for bad in (0.0, 5.5, -3.0):
            with self.subTest(rating=bad):
                with self.assertRaises(ValueError):
                    self.db.add_movie_rating("1", 1, bad)

    def test_download_weights_accumulate(self) -> None:
        """Tải nhiều lần cùng tài liệu = tín hiệu mạnh hơn, trọng số cộng dồn."""
        self.db.log_download("9", 5, "bookmark")   # 2.0
        self.db.log_download("9", 5, "download")   # +1.0
        self.db.log_download("9", 6, "view")       # 0.5
        hist = {h["doc_id"]: h["weight"] for h in self.db.get_user_document_interactions("9")}
        self.assertEqual(hist, {"5": 3.0, "6": 0.5})

    def test_invalid_action_type_rejected(self) -> None:
        with self.assertRaises(ValueError):
            self.db.log_download("9", 1, "share")

    def test_foreign_keys_enabled(self) -> None:
        """SQLite tắt khóa ngoại theo mặc định — phải chắc chắn đã bật lại."""
        self.assertEqual(self.db.conn.execute("PRAGMA foreign_keys").fetchone()[0], 1)

    def test_recommendation_log_roundtrip(self) -> None:
        """result_ids lưu JSON và đọc ra phải nguyên vẹn."""
        self.db.log_recommendation("movie", "user", 1, "item_knn", 3, [10, 20, 30], 5.5)
        log = self.db.recent_logs(1)[0]
        self.assertEqual(log["result_ids"], ["10", "20", "30"])
        self.assertAlmostEqual(log["latency_ms"], 5.5)
        self.assertEqual(self.db.latency_stats()[0]["n_requests"], 1)


# ==========================================================================
# 2. Tầng server
# ==========================================================================
class TestApiEndpoints(unittest.TestCase):
    """api/main.py — năm endpoint thiết kế + ba endpoint cho client."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.client = TestClient(app)
        cls.client.__enter__()          # chạy lifespan: nạp mô hình + mở CSDL
        cls.status = cls.client.get("/").json()["engines"]

    @classmethod
    def tearDownClass(cls) -> None:
        cls.client.__exit__(None, None, None)

    def _skip_unless(self, domain: str) -> None:
        if not self.status[domain]["ready"]:
            self.skipTest(f"module {domain} khong nap duoc: {self.status['errors']}")

    # -- phụ trợ -------------------------------------------------------
    def test_root_reports_three_engines(self) -> None:
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertEqual(body["status"], "ok")
        self.assertEqual(set(body["engines"]) >= {"movie", "document", "newitem"}, True)

    def test_all_three_engines_loaded(self) -> None:
        """Mốc M4: cả ba module phải nạp được trên máy có đủ dữ liệu."""
        missing = [d for d in ("movie", "document", "newitem")
                   if not self.status[d]["ready"]]
        if missing:
            self.skipTest(f"thieu du lieu cho: {missing} -> {self.status['errors']}")
        self.assertEqual(missing, [])

    def test_health(self) -> None:
        body = self.client.get("/health").json()
        self.assertEqual(body["status"], "ok")

    # -- gợi ý theo miền -----------------------------------------------
    def test_movie_recommendations_shape(self) -> None:
        """Khuôn dữ liệu trả về phải đúng những khóa mà client/app.js đọc."""
        self._skip_unless("movie")
        body = self.client.get("/recommend/movie?user_id=1&n=5").json()
        recs = body["recommendations"]
        self.assertEqual(len(recs), 5)
        for card in recs:
            for key in ("id", "title", "category", "description", "tags",
                        "scoreLabel", "reason"):
                self.assertIn(key, card, f"thieu khoa {key} -> client khong render duoc")
            self.assertTrue(card["reason"], "moi goi y BAT BUOC co ly do giai thich")
            self.assertIsInstance(card["tags"], list)
        # điểm dự đoán phải giảm dần và nằm trong thang 0.5–5.0
        scores = [c["score"] for c in recs]
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertTrue(all(0.5 <= s <= 5.0 for s in scores), scores)

    def test_user_id_prefix_normalised(self) -> None:
        """Client gửi cả "1" và "user_1" — hai dạng phải cho cùng kết quả."""
        self._skip_unless("movie")
        a = self.client.get("/recommend/movie?user_id=1&n=3").json()
        b = self.client.get("/recommend/movie?user_id=user_1&n=3").json()
        self.assertEqual([c["id"] for c in a["recommendations"]],
                         [c["id"] for c in b["recommendations"]])

    def test_client_user_id_formats_accepted(self) -> None:
        """
        Giao diện gửi id khác nhau theo từng tab: "1" cho phim,
        "student_01" cho tài liệu, "cust_01" cho hàng mới. Server phải nhận
        đúng cả ba — không nhận thì client rơi về dữ liệu mô phỏng trong khi
        thanh trạng thái vẫn báo đã kết nối.
        """
        cases = [
            ("document", "student_01", "1"),
            ("document", "student_02", "2"),
            ("newitem", "cust_01", "1"),
            ("newitem", "cust_03", "3"),
            ("movie", "user_1", "1"),
        ]
        for domain, sent, expected in cases:
            with self.subTest(domain=domain, user_id=sent):
                self._skip_unless(domain)
                r = self.client.get(f"/recommend/{domain}?user_id={sent}&n=3")
                self.assertEqual(r.status_code, 200, r.text)
                body = r.json()
                self.assertEqual(body["user_id"], expected)
                self.assertEqual(len(body["recommendations"]), 3)

    def test_leading_zero_user_id(self) -> None:
        """"01" và "1" phải là cùng một người."""
        self._skip_unless("document")
        a = self.client.get("/recommend/document?user_id=01&n=3").json()
        b = self.client.get("/recommend/document?user_id=1&n=3").json()
        self.assertEqual([c["id"] for c in a["recommendations"]],
                         [c["id"] for c in b["recommendations"]])

    def test_k_is_alias_of_n(self) -> None:
        """Một số script dùng tên tham số k thay vì n."""
        self._skip_unless("movie")
        body = self.client.get("/recommend/movie?user_id=1&k=4").json()
        self.assertEqual(body["count"], 4)

    def test_document_recommendations(self) -> None:
        self._skip_unless("document")
        body = self.client.get("/recommend/document?user_id=1&n=4").json()
        self.assertEqual(len(body["recommendations"]), 4)
        self.assertIn("tfidf", body["algorithm"])

    def test_newitem_recommendations(self) -> None:
        self._skip_unless("newitem")
        body = self.client.get("/recommend/newitem?user_id=5&n=4").json()
        self.assertEqual(len(body["recommendations"]), 4)
        self.assertTrue(all(c["reason"] for c in body["recommendations"]))

    def test_unknown_domain_rejected(self) -> None:
        self.assertEqual(self.client.get("/recommend/phim?user_id=1").status_code, 422)

    def test_unknown_user_falls_back_to_most_popular(self) -> None:
        """
        Người dùng mới: phải nhận được gợi ý theo độ phổ biến, không phải 404.

        Đây là lối xử lý cold-start người dùng mới nêu ở mục 1.3.5. Phản hồi
        bắt buộc phải tự khai là đã lùi về Most-Popular, nếu không thì nhật ký
        độ trễ sẽ ghi nhầm thành KNN.
        """
        self._skip_unless("movie")
        r = self.client.get("/recommend/movie?user_id=999999&n=3")
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertTrue(body["cold_start_user"])
        self.assertEqual(body["algo"], "most_popular")
        self.assertEqual(len(body["recommendations"]), 3)
        self.assertTrue(all(c["reason"] for c in body["recommendations"]))
        # Phổ biến nhất phải đứng đầu: số lượt chấm giảm dần.
        self.assertIn("lượt chấm", body["recommendations"][0]["reason"])

    def test_unknown_user_popular_list_is_really_sorted(self) -> None:
        """Danh sách lùi phải xếp theo số lượt chấm thật, không phải thứ tự file."""
        self._skip_unless("movie")
        import re

        body = self.client.get("/recommend/movie?user_id=999999&n=8").json()
        counts = [
            int(re.search(r"\(([\d.,]+) lượt chấm", c["reason"]).group(1).replace(".", "").replace(",", ""))
            for c in body["recommendations"]
        ]
        self.assertEqual(counts, sorted(counts, reverse=True), counts)

    def test_n_out_of_range_rejected(self) -> None:
        self.assertEqual(self.client.get("/recommend/movie?user_id=1&n=0").status_code, 422)
        self.assertEqual(self.client.get("/recommend/movie?user_id=1&n=999").status_code, 422)

    # -- 5 endpoint theo thiết kế mục 2.1.2 ----------------------------
    def test_endpoint1_recommend_user(self) -> None:
        self._skip_unless("movie")
        r = self.client.get("/recommend/user/1?domain=movie&n=3")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["count"], 3)

    def test_endpoint2_recommend_item_similar(self) -> None:
        """Phim tương tự Toy Story phải ra chính loạt Toy Story."""
        self._skip_unless("movie")
        body = self.client.get("/recommend/item/1?domain=movie&n=5").json()
        titles = " | ".join(s["title"] for s in body["similar"])
        self.assertIn("Toy Story 2", titles,
                      f"ket qua khong hop ly, nhan duoc: {titles}")

    def test_endpoint3_post_rating(self) -> None:
        r = self.client.post("/rating", json={"user_id": "user_42",
                                              "item_id": 260, "rating": 4.5})
        self.assertEqual(r.status_code, 201)
        self.assertTrue(r.json()["ok"])
        self.assertEqual(r.json()["stored"]["user_id"], "42", "phai bo tien to user_")

    def test_endpoint3_post_rating_validation(self) -> None:
        r = self.client.post("/rating", json={"user_id": "1", "item_id": 1, "rating": 9.9})
        self.assertEqual(r.status_code, 422)

    def test_endpoint4_post_download_affects_recommendations(self) -> None:
        """
        Vòng phản hồi end-to-end: người dùng mới chưa có lịch sử -> gợi ý
        theo độ phổ biến; sau khi ghi một lượt bookmark -> gợi ý cá nhân hóa
        ngay, và cờ cold_start_user phải tắt.
        """
        self._skip_unless("document")
        uid = "900001"
        before = self.client.get(f"/recommend/document?user_id={uid}&n=2")
        self.assertEqual(before.status_code, 200)
        self.assertTrue(before.json()["cold_start_user"])
        r = self.client.post("/download", json={"user_id": uid, "item_id": 14,
                                                "action": "bookmark"})
        self.assertEqual(r.status_code, 201)
        after = self.client.get(f"/recommend/document?user_id={uid}&n=2")
        self.assertEqual(after.status_code, 200)
        self.assertFalse(after.json()["cold_start_user"])
        recs = after.json()["recommendations"]
        self.assertEqual(len(recs), 2)
        # lý do phải trích đúng tài liệu vừa bookmark
        self.assertTrue(any("014" in c["reason"] for c in recs), [c["reason"] for c in recs])

    def test_endpoint4_invalid_action_rejected(self) -> None:
        r = self.client.post("/download", json={"user_id": "1", "item_id": 1,
                                                "action": "share"})
        self.assertEqual(r.status_code, 422)

    def test_endpoint5_metrics(self) -> None:
        body = self.client.get("/metrics").json()
        self.assertIn("runtime", body)
        self.assertIn("table_counts", body["runtime"])
        self.assertIn("engines", body)

    def test_metrics_logs_latency_per_request(self) -> None:
        """Mỗi lượt gợi ý phải để lại một dòng nhật ký để đo độ trễ ở Tuần 5."""
        self._skip_unless("movie")
        before = self.client.get("/metrics").json()["runtime"]["table_counts"]["recommendation_logs"]
        self.client.get("/recommend/movie?user_id=1&n=3")
        after = self.client.get("/metrics").json()["runtime"]["table_counts"]["recommendation_logs"]
        self.assertGreater(after, before)

    # -- bí danh /api và endpoint cold-start ---------------------------
    def test_api_prefix_aliases(self) -> None:
        """Mục 2.1.2 của báo cáo ghi endpoint có tiền tố /api — phải chạy được."""
        self.assertEqual(self.client.get("/api/metrics").status_code, 200)
        self._skip_unless("movie")
        self.assertEqual(self.client.get("/api/recommend/user/1?n=2").status_code, 200)

    def test_new_item_endpoint_contract(self) -> None:
        """
        /recommend/new-item là hợp đồng mà test tích hợp của Hùng giả định.
        Route chữ cố định phải thắng route tham số /recommend/{domain}.
        """
        self._skip_unless("newitem")
        r = self.client.get("/recommend/new-item?item_id=461&k=5")
        self.assertEqual(r.status_code, 200, r.text)
        body = r.json()
        self.assertEqual(body["item_id"], 461)
        self.assertEqual(len(body["users"]), 5)
        self.assertTrue(all(u["reason"] for u in body["users"]))

    def test_cors_header_present(self) -> None:
        """Thiếu CORS thì client mở bằng file:// sẽ bị trình duyệt chặn."""
        r = self.client.get("/", headers={"Origin": "http://localhost:5500"})
        self.assertEqual(r.headers.get("access-control-allow-origin"), "*")

    def test_openapi_documents_every_route(self) -> None:
        spec = self.client.get("/openapi.json").json()
        for path in ("/recommend/{domain}", "/recommend/user/{user_id}",
                     "/recommend/item/{item_id}", "/rating", "/download",
                     "/metrics", "/recommend/new-item"):
            self.assertIn(path, spec["paths"], f"{path} chua duoc tai lieu hoa")


if __name__ == "__main__":
    unittest.main(verbosity=2)
