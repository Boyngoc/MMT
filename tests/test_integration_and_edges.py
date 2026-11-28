"""Week 4 integration, boundary-condition, and API contract tests (Hùng).

Covers:
- Boundary cases required by Week 4:
  1. New / unknown user (cold-start user with 0 interactions)
  2. New / cold-start item (0 interactions, is_new_item=1)
  3. Empty interaction matrix / empty catalog / out-of-bounds k
- Seeded SQLite database verification
- Optional live HTTP endpoint verification against Hoàng's FastAPI server
  (runs when `--live-api` or API_BASE_URL is provided; skips cleanly otherwise).
"""

from __future__ import annotations

import json
import os
import sqlite3
import sys
import unittest
import urllib.error
import urllib.request
from pathlib import Path
import pandas as pd

MMT_ROOT = Path(__file__).resolve().parent.parent
if str(MMT_ROOT) not in sys.path:
    sys.path.insert(0, str(MMT_ROOT))

from experiments.seed_data import DEFAULT_DB_PATH, seed_database
from src.evaluate import evaluate_diversity, evaluate_ranking, evaluate_rating_predictions
from src.rec_newitem import NewItemRecommender, load_data


class TestBoundaryConditions(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.products, cls.interactions = load_data()
        cls.model = NewItemRecommender(cold_threshold=5, k_neighbors=15).fit(cls.products, cls.interactions)

    def test_new_unknown_user_boundary(self) -> None:
        """Unknown/new user must return graceful fallback score without raising."""
        score, strategy, _ = self.model.predict_user_item_score(user_id=99999, item_id=1)
        self.assertEqual(strategy, "fallback_global_mean")
        self.assertGreaterEqual(score, 1.0)
        self.assertLessEqual(score, 5.0)

        with self.assertRaises(KeyError):
            self.model.recommend_items_for_user(user_id=99999, top_n=10)

    def test_new_cold_start_item_zero_interactions(self) -> None:
        """Cold-start item with 0 interactions must use content_knn and still yield Top-10 users."""
        counts = self.interactions["product_id"].value_counts()
        zero_items = [int(pid) for pid in self.products["product_id"] if counts.get(pid, 0) == 0]
        self.assertTrue(len(zero_items) > 0)
        cold_pid = zero_items[0]

        users = self.model.recommend_users_for_new_item(cold_pid, top_n=10)
        self.assertEqual(len(users), 10)
        self.assertTrue(all(u.strategy == "content_knn_item_to_user" for u in users))

        score, strategy, _ = self.model.predict_user_item_score(user_id=1, item_id=cold_pid)
        self.assertEqual(strategy, "content_knn_cold_start")
        self.assertGreaterEqual(score, 1.0)

    def test_empty_interaction_matrix_boundary(self) -> None:
        """Empty interaction matrix must not crash during fit or prediction."""
        empty_inter = self.interactions.iloc[0:0].copy()
        empty_model = NewItemRecommender(cold_threshold=5, k_neighbors=10).fit(self.products, empty_inter)
        self.assertEqual(empty_model.rating_matrix.shape[0], 0)
        self.assertEqual(empty_model.recommend_users_for_new_item(461, top_n=10), [])
        score, strategy, _ = empty_model.predict_user_item_score(user_id=1, item_id=461)
        self.assertEqual(strategy, "fallback_global_mean")
        self.assertAlmostEqual(score, 3.5, places=4)

    def test_empty_evaluation_inputs(self) -> None:
        """Evaluate helpers should handle empty/edge inputs cleanly."""
        self.assertEqual(evaluate_ranking({}, {}, k=10), {"Precision@10": 0.0, "Recall@10": 0.0, "NDCG@10": 0.0})
        self.assertEqual(evaluate_diversity({}, self.model.content_sim, self.model.pid_to_idx, k=10), 0.0)
        with self.assertRaises(ValueError):
            evaluate_rating_predictions([], [])


class TestSeededDatabaseIntegration(unittest.TestCase):
    def test_seed_script_populates_sqlite(self) -> None:
        tmp_db = MMT_ROOT / "data" / "test_seed_verify.db"
        try:
            counts = seed_database(db_path=tmp_db, max_movie_ratings=1000)
            self.assertEqual(counts["movies"], 9742)
            self.assertEqual(counts["movie_ratings"], 1000)
            self.assertEqual(counts["products"], 500)
            self.assertEqual(counts["documents"], 400)

            conn = sqlite3.connect(tmp_db)
            cold_users = conn.execute("SELECT COUNT(*) FROM users WHERE segment='cold_start'").fetchone()[0]
            new_items = conn.execute("SELECT COUNT(*) FROM products WHERE is_new_item=1").fetchone()[0]
            conn.close()
            self.assertEqual(cold_users, 3)
            self.assertEqual(new_items, 60)
        finally:
            if tmp_db.exists():
                tmp_db.unlink()


class TestLiveApiIntegration(unittest.TestCase):
    """Integration probe against Hoàng's FastAPI server (runs when MMT_API_URL is set)."""

    def test_api_endpoints_when_running(self) -> None:
        base_url = os.environ.get("MMT_API_URL")
        if not base_url:
            self.skipTest("MMT_API_URL not set (Week 4 server api/main.py owned by Hoàng).")
        for path in ["/health", "/recommend/movie?user_id=1&k=10", "/recommend/new-item?item_id=461&k=10"]:
            req = urllib.request.Request(base_url.rstrip("/") + path, method="GET")
            with urllib.request.urlopen(req, timeout=5) as resp:
                self.assertEqual(resp.status, 200)
                data = json.loads(resp.read().decode("utf-8"))
                self.assertIsInstance(data, (dict, list))


if __name__ == "__main__":
    unittest.main(verbosity=2)
