"""
Unit and integration tests for Linh's modules:
  - src/preprocess.py (Data cleaning, k-core filtering, matrix construction, sparsity, scaling)
  - src/rec_document.py (TF-IDF, TruncatedSVD, Cosine KNNIndex, implicit feedback, explainable AI)
"""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
import numpy as np
import pandas as pd

MMT_ROOT = Path(__file__).resolve().parent.parent
if str(MMT_ROOT) not in sys.path:
    sys.path.insert(0, str(MMT_ROOT))

from src.preprocess import (
    load_raw_ratings,
    filter_k_core,
    build_user_item_matrix,
    calculate_sparsity,
    min_max_scale,
    z_score_scale,
    mean_center,
    summary_statistics,
    save_processed_data,
    load_processed_data,
)
from src.rec_document import (
    DocumentRecommender,
    create_sample_document_dataset,
    IMPLICIT_WEIGHTS,
)


class TestPreprocessModule(unittest.TestCase):
    def setUp(self) -> None:
        # Tập dữ liệu mẫu 6 users x 6 items
        self.sample_interactions = [
            (1, 101, 5.0), (1, 102, 3.0), (1, 103, 4.0), (1, 104, 2.0), (1, 105, 1.0),
            (2, 101, 4.0), (2, 102, 3.0), (2, 103, 5.0), (2, 104, 3.0), (2, 105, 2.0),
            (3, 101, 2.0), (3, 102, 4.0), (3, 103, 4.0), (3, 104, 5.0), (3, 105, 4.0),
            (4, 101, 1.0), (4, 102, 2.0), (4, 103, 3.0), (4, 104, 4.0), (4, 105, 5.0),
            (5, 101, 3.0), (5, 102, 3.0), (5, 103, 3.0), (5, 104, 3.0), (5, 105, 3.0),
            (6, 106, 5.0),  # User 6 và item 106 chỉ có 1 tương tác -> bị k-core loại
        ]

    def test_k_core_filtering(self) -> None:
        filtered = filter_k_core(self.sample_interactions, min_user=5, min_item=5)
        self.assertEqual(len(filtered), 25)
        users = set(r[0] for r in filtered)
        items = set(r[1] for r in filtered)
        self.assertNotIn(6, users)
        self.assertNotIn(106, items)
        self.assertEqual(len(users), 5)
        self.assertEqual(len(items), 5)

    def test_matrix_construction_and_sparsity(self) -> None:
        R, uids, iids = build_user_item_matrix(self.sample_interactions, min_user=5, min_item=5)
        self.assertEqual(R.shape, (5, 5))
        self.assertEqual(len(uids), 5)
        self.assertEqual(len(iids), 5)

        stats = calculate_sparsity(R)
        self.assertEqual(stats["total_cells"], 25)
        self.assertEqual(stats["rated_cells"], 25)
        self.assertEqual(stats["density_percent"], 100.0)
        self.assertEqual(stats["sparsity_percent"], 0.0)

    def test_min_max_scaling(self) -> None:
        R, _, _ = build_user_item_matrix(self.sample_interactions, min_user=5, min_item=5)
        scaled = min_max_scale(R, feature_range=(0.0, 1.0), mask_zeros=True)
        self.assertAlmostEqual(float(np.max(scaled)), 1.0, places=6)
        self.assertGreaterEqual(float(np.min(scaled[scaled > 0])), 0.0)

    def test_mean_centering(self) -> None:
        R, _, _ = build_user_item_matrix(self.sample_interactions, min_user=5, min_item=5)
        centered = mean_center(R, axis=0, mask_zeros=True)
        # Mỗi hàng sau khi trừ trung bình sẽ có tổng độ lệch bằng 0
        for i in range(centered.shape[0]):
            self.assertAlmostEqual(float(np.sum(centered[i])), 0.0, places=6)

    def test_z_score_scaling(self) -> None:
        R, _, _ = build_user_item_matrix(self.sample_interactions, min_user=5, min_item=5)
        rated_mask = R != 0.0
        z_scaled = z_score_scale(R, axis=0, mask_zeros=True)
        for i in range(z_scaled.shape[0]):
            orig_vals = R[i][rated_mask[i]]
            row_vals = z_scaled[i][rated_mask[i]]
            self.assertAlmostEqual(float(np.mean(row_vals)), 0.0, places=5)
            if np.std(orig_vals) > 1e-6:
                self.assertAlmostEqual(float(np.std(row_vals)), 1.0, places=5)
            else:
                self.assertAlmostEqual(float(np.std(row_vals)), 0.0, places=5)

    def test_save_and_load_processed_data(self) -> None:
        R, uids, iids = build_user_item_matrix(self.sample_interactions, min_user=5, min_item=5)
        temp_dir = os.path.join(MMT_ROOT, "data", "processed")
        out_path = save_processed_data(R, uids, iids, output_dir=temp_dir, prefix="test_matrix")
        self.assertTrue(os.path.exists(out_path))

        R_loaded, u_loaded, i_loaded = load_processed_data(out_path)
        np.testing.assert_array_almost_equal(R, R_loaded)
        self.assertEqual(list(uids), list(u_loaded))
        self.assertEqual(list(iids), list(i_loaded))
        if os.path.exists(out_path):
            os.remove(out_path)


class TestDocumentRecommendationModule(unittest.TestCase):
    def setUp(self) -> None:
        self.docs = create_sample_document_dataset()
        self.model = DocumentRecommender(
            max_features=5000,
            ngram_range=(1, 2),
            n_components=5,
            k=5,
            min_sim=0.01,
        ).fit(self.docs, id_col="doc_id")

    def test_sample_dataset_structure(self) -> None:
        self.assertEqual(len(self.docs), 10)
        for d in self.docs:
            self.assertIn("doc_id", d)
            self.assertIn("title", d)
            self.assertIn("abstract", d)
            self.assertIn("category", d)

    def test_similar_documents_retrieval(self) -> None:
        # Tìm tài liệu tương tự với doc_05 (KNN)
        sims = self.model.similar_documents("doc_05", n=3)
        self.assertEqual(len(sims), 3)
        self.assertNotIn("doc_05", [s["doc_id"] for s in sims])
        self.assertTrue(all(s["similarity"] >= 0.0 for s in sims))
        # doc_04 (Nhập môn AI & Học máy) là tài liệu liên quan mật thiết nhất
        doc_ids = [s["doc_id"] for s in sims]
        self.assertIn("doc_04", doc_ids)

    def test_explainable_recommendation_with_implicit_feedback(self) -> None:
        history = [
            {"doc_id": "doc_07", "action": "download"},  # NLP TF-IDF
            {"doc_id": "doc_08", "action": "bookmark"},  # TruncatedSVD
        ]
        recs = self.model.recommend(history, n=4, exclude_interacted=True)
        self.assertEqual(len(recs), 4)

        # Kiểm tra không gợi ý lại tài liệu trong lịch sử
        rec_ids = [r["doc_id"] for r in recs]
        self.assertNotIn("doc_07", rec_ids)
        self.assertNotIn("doc_08", rec_ids)

        # Kiểm tra tính giải thích (Explainable AI)
        for r in recs:
            self.assertIn("reason", r)
            self.assertIn("Vì bạn đã quan tâm đến", r["reason"])
            self.assertIn("score", r)
            self.assertGreater(r["score"], 0.0)

    def test_real_dataset_integration(self) -> None:
        docs_file = MMT_ROOT / "data" / "raw" / "documents" / "documents_clean.csv"
        inter_file = MMT_ROOT / "data" / "raw" / "documents" / "document_interactions_clean.csv"
        if docs_file.exists() and inter_file.exists():
            df_docs = pd.read_csv(docs_file)
            df_inter = pd.read_csv(inter_file)

            real_model = DocumentRecommender(
                max_features=5000,
                ngram_range=(1, 2),
                n_components=25,
                k=10,
            ).fit(df_docs, id_col="doc_id")

            u1_history = df_inter[df_inter["user_id"] == 1][["doc_id", "action_type", "weight"]].to_dict(orient="records")
            recs = real_model.recommend(u1_history, n=10)
            self.assertEqual(len(recs), 10)
            self.assertTrue(all("reason" in r for r in recs))


if __name__ == "__main__":
    unittest.main()
