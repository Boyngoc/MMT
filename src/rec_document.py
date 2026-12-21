"""
Module gợi ý tài liệu download (Document Recommendation).

CHỦ SỞ HỮU: Linh (Tuần 3).
Đặc tả kỹ thuật:
  1. Trích xuất đặc trưng văn bản bằng TF-IDF (max_features=5000, ngram_range=(1, 2)).
  2. Giảm chiều không gian đặc trưng bằng TruncatedSVD (Latent Semantic Analysis - LSA).
  3. Sử dụng nhân KNN dùng chung: KNNIndex từ src.knn_core với metric="cosine".
  4. Xử lý phản hồi tiềm ẩn (implicit feedback):
     - Lượt tải (download - weight 1.0)
     - Xem trực tuyến (view - weight 0.5)
     - Đánh dấu yêu thích (bookmark - weight 2.5)
  5. Cơ chế giải thích gợi ý (Explainable AI):
     Chỉ ra tài liệu lịch sử nào đóng góp điểm tương đồng cao nhất cho tài liệu được gợi ý.
"""

from __future__ import annotations

import os
import sys
from typing import List, Dict, Any, Optional, Tuple, Union

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
try:
    from sklearn.decomposition._truncated_svd import TruncatedSVD
except Exception:
    try:
        from sklearn.decomposition import TruncatedSVD
    except Exception:
        TruncatedSVD = None

try:
    import pandas as pd
    HAS_PANDAS = True
except (ImportError, Exception):
    HAS_PANDAS = False
    pd = None

# Cho phép import linh hoạt cả khi chạy độc lập lẫn import từ thư mục gốc
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from .knn_core import KNNIndex
except ImportError:
    from knn_core import KNNIndex

__all__ = [
    "DocumentRecommender",
    "DocumentHybridRecommender",
    "create_sample_document_dataset",
    "IMPLICIT_WEIGHTS",
]

# Trọng số mặc định cho các hành vi phản hồi tiềm ẩn
IMPLICIT_WEIGHTS = {
    "download": 1.0,
    "view": 0.5,
    "bookmark": 2.5,
    "cite": 3.0,
}


# ==========================================================================
# 1. Lớp gợi ý tài liệu chính (DocumentRecommender)
# ==========================================================================
class DocumentRecommender:
    """
    Hệ thống gợi ý tài liệu dựa trên nội dung (Content-Based) kết hợp KNN.

    Quy trình xử lý:
      Corpus (tiêu đề + tóm tắt + từ khóa)
        -> TF-IDF (max_features=5000, ngram=(1,2))
        -> TruncatedSVD (giảm chiều LSA, ví dụ 50 chiều)
        -> KNNIndex (Cosine similarity)
        -> Gợi ý cá nhân hóa từ lịch sử tải / tương tác kèm lời giải thích.
    """

    def __init__(
        self,
        max_features: int = 5000,
        ngram_range: Tuple[int, int] = (1, 2),
        n_components: Optional[int] = 50,
        k: int = 10,
        min_sim: float = 0.05,
        random_state: int = 42,
    ):
        self.max_features = max_features
        self.ngram_range = ngram_range
        self.n_components = n_components
        self.k = k
        self.min_sim = min_sim
        self.random_state = random_state

        self.vectorizer: Optional[TfidfVectorizer] = None
        self.svd: Optional[TruncatedSVD] = None
        self.index: Optional[KNNIndex] = None

        self.doc_map: Dict[str, Dict[str, Any]] = {}
        self.X_reduced: Optional[np.ndarray] = None

        # Số liệu phổ biến thật, nạp qua set_popularity(). Trống nghĩa là chưa
        # có dữ liệu tương tác -> _fallback_popular() sẽ nói đúng như vậy thay
        # vì bịa ra "được tải nhiều nhất".
        self.popularity_: Dict[str, Dict[str, float]] = {}
        self.popular_order_: List[str] = []

    # ----------------------------------------------------------------------
    # Fit mô hình từ dữ liệu tài liệu
    # ----------------------------------------------------------------------
    def fit(
        self,
        documents: Union[Any, List[Dict[str, Any]]],
        id_col: str = "doc_id",
        text_cols: Optional[List[str]] = None,
    ) -> "DocumentRecommender":
        """
        Huấn luyện bộ trích xuất đặc trưng và lập chỉ mục KNN.

        Parameters
        ----------
        documents : DataFrame hoặc danh sách dict
        id_col : str
            Tên cột ID tài liệu.
        text_cols : list[str], optional
            Các trường văn bản dùng để ghép nội dung.
        """
        raw_list: List[Dict[str, Any]] = []
        if HAS_PANDAS and pd is not None and isinstance(documents, pd.DataFrame):
            raw_list = documents.to_dict(orient="records")
        elif isinstance(documents, list):
            raw_list = documents
        else:
            raw_list = list(documents)

        if not raw_list:
            raise ValueError("Danh sách tài liệu rỗng")

        sample_item = raw_list[0]
        if id_col not in sample_item:
            raise ValueError(f"Thiếu trường '{id_col}' trong tài liệu")

        default_text_keys = ["title", "abstract", "tags", "category", "content"]
        keys_to_use = text_cols or [k for k in default_text_keys if k in sample_item]
        if not keys_to_use:
            raise ValueError("Không tìm thấy trường văn bản nào để xây dựng TF-IDF.")

        corpus = []
        doc_ids = []
        self.doc_map = {}

        for item in raw_list:
            d_id = str(item[id_col])
            doc_ids.append(d_id)
            self.doc_map[d_id] = item

            # Ghép văn bản
            parts = []
            for k in keys_to_use:
                v = item.get(k, "")
                if isinstance(v, (list, tuple)):
                    parts.append(" ".join(str(x) for x in v))
                elif v:
                    parts.append(str(v))
            corpus.append(" ".join(parts))

        # 1. Trích xuất đặc trưng TF-IDF
        self.vectorizer = TfidfVectorizer(
            max_features=self.max_features,
            ngram_range=self.ngram_range,
        )
        X_tfidf = self.vectorizer.fit_transform(corpus)

        # 2. Giảm chiều bằng TruncatedSVD (LSA)
        n_samples, n_feats = X_tfidf.shape
        if self.n_components and self.n_components < min(n_samples, n_feats) and TruncatedSVD is not None:
            try:
                self.svd = TruncatedSVD(
                    n_components=self.n_components,
                    random_state=self.random_state,
                )
                self.X_reduced = self.svd.fit_transform(X_tfidf)
            except Exception:
                self.svd = None
                self.X_reduced = X_tfidf.toarray()
        else:
            self.svd = None
            self.X_reduced = X_tfidf.toarray()

        # 3. Lập chỉ mục KNNIndex dùng chung với metric Cosine
        self.index = KNNIndex(
            metric="cosine",
            k=self.k,
            min_sim=self.min_sim,
        )
        self.index.fit(self.X_reduced, ids=doc_ids)

        return self

    # ----------------------------------------------------------------------
    # Tìm tài liệu tương tự một tài liệu cụ thể
    # ----------------------------------------------------------------------
    def similar_documents(
        self,
        doc_id: str,
        n: int = 5,
    ) -> List[Dict[str, Any]]:
        """Tìm top N tài liệu tương đồng nhất với doc_id."""
        if self.index is None:
            raise RuntimeError("Cần gọi fit() trước khi truy vấn.")

        doc_id = str(doc_id)
        neighbors = self.index.similar_to(doc_id, k=n)

        results = []
        for n_id, sim in neighbors:
            info = self.doc_map.get(str(n_id), {"title": f"Tài liệu {n_id}"})
            results.append({
                "doc_id": str(n_id),
                "title": info.get("title", f"Doc {n_id}"),
                "category": info.get("category", "General"),
                "similarity": round(float(sim), 4),
                "tags": info.get("tags", []),
            })
        return results

    # ----------------------------------------------------------------------
    # Gợi ý cá nhân hóa từ phản hồi tiềm ẩn (Implicit Feedback) + Giải thích
    # ----------------------------------------------------------------------
    def recommend(
        self,
        interactions: Union[List[str], List[Dict[str, Any]], Dict[str, float]],
        n: int = 5,
        exclude_interacted: bool = True,
    ) -> List[Dict[str, Any]]:
        """
        Gợi ý tài liệu dựa trên lịch sử tương tác tiềm ẩn.
        """
        if self.index is None:
            raise RuntimeError("Cần gọi fit() trước khi gợi ý.")

        liked_ids: List[str] = []
        weights: List[float] = []

        if isinstance(interactions, dict):
            for d_id, w in interactions.items():
                liked_ids.append(str(d_id))
                weights.append(float(w))
        elif isinstance(interactions, list) and interactions and isinstance(interactions[0], dict):
            for item in interactions:
                d_id = str(item.get("doc_id", ""))
                action = item.get("action", item.get("action_type", "download"))
                w = item.get("weight", IMPLICIT_WEIGHTS.get(action, 1.0))
                liked_ids.append(d_id)
                weights.append(float(w))
        else:
            liked_ids = [str(x) for x in interactions]
            weights = [1.0] * len(liked_ids)

        valid_pairs = [
            (d_id, w) for d_id, w in zip(liked_ids, weights)
            if d_id in self.doc_map and d_id in self.index._pos
        ]

        if not valid_pairs:
            return self._fallback_popular(n)

        v_ids = [p[0] for p in valid_pairs]
        v_weights = [p[1] for p in valid_pairs]

        raw_recs = self.index.recommend(
            liked_ids=v_ids,
            n=n,
            weights=v_weights,
            exclude_liked=exclude_interacted,
        )

        # ------------------------------------------------------------------
        # Sinh lý do giải thích (Explainable AI)
        # ------------------------------------------------------------------
        results = []
        for cand_id, total_score in raw_recs:
            cand_id_str = str(cand_id)
            cand_pos = self.index._pos[cand_id_str]

            best_source_id = None
            best_contrib = -1.0
            best_sim = 0.0

            for s_id, s_w in zip(v_ids, v_weights):
                s_pos = self.index._pos[s_id]
                sim_val = self.index.sim_[cand_pos, s_pos]
                contrib = sim_val * s_w
                if contrib > best_contrib:
                    best_contrib = contrib
                    best_source_id = s_id
                    best_sim = sim_val

            source_title = self.doc_map.get(best_source_id, {}).get("title", f"Tài liệu #{best_source_id}")
            cand_info = self.doc_map.get(cand_id_str, {})
            reason = f"Vì bạn đã quan tâm đến '{source_title}' (độ tương đồng nội dung: {best_sim*100:.1f}%)"

            results.append({
                "doc_id": cand_id_str,
                "title": cand_info.get("title", f"Doc {cand_id_str}"),
                "category": cand_info.get("category", "General"),
                "score": round(float(total_score), 4),
                "similarity_to_key": round(float(best_sim), 4),
                "reason": reason,
                "based_on_doc_id": best_source_id,
                "tags": cand_info.get("tags", []),
            })

        return results

    # ----------------------------------------------------------------------
    # Số liệu phổ biến — dùng cho người dùng chưa có lịch sử (cold-start user)
    # ----------------------------------------------------------------------
    def set_popularity(
        self,
        interactions: Any,
        id_col: str = "doc_id",
        user_col: str = "user_id",
        weight_col: str = "weight",
        action_col: str = "action_type",
    ) -> "DocumentRecommender":
        """
        Nạp lịch sử tương tác để xếp hạng tài liệu theo mức phổ biến THẬT.

        Content-based KNN không gợi ý được cho người dùng chưa tải tài liệu nào
        (không có điểm tựa để đo tương đồng). Khi đó hệ thống lùi về gợi ý theo
        độ phổ biến — nhưng muốn nói "được tải nhiều nhất" thì phải thực sự đếm,
        nếu không thì đó là một câu nhãn sai dán lên danh sách lấy bừa.

        Nhận DataFrame, danh sách dict, hoặc dict sẵn {doc_id: tổng trọng số}.
        Xếp hạng theo tổng trọng số hành vi, hòa thì xét số người dùng riêng
        biệt (tài liệu 10 người mỗi người tải 1 lần đáng tin hơn tài liệu 1
        người tải 10 lần).
        """
        counts: Dict[str, Dict[str, Any]] = {}

        def _bump(d_id: Any, weight: float, user: Any = None) -> None:
            key = str(d_id)
            rec = counts.setdefault(key, {"total_weight": 0.0, "n_events": 0.0, "_users": set()})
            rec["total_weight"] += float(weight)
            rec["n_events"] += 1.0
            if user is not None:
                rec["_users"].add(str(user))

        if isinstance(interactions, dict):
            for d_id, w in interactions.items():
                _bump(d_id, w)
        else:
            rows: List[Dict[str, Any]]
            if HAS_PANDAS and pd is not None and isinstance(interactions, pd.DataFrame):
                rows = interactions.to_dict(orient="records")
            else:
                rows = list(interactions)
            for row in rows:
                if id_col not in row:
                    continue
                # Ưu tiên cột weight có sẵn trong dữ liệu; thiếu thì quy đổi từ
                # tên hành vi theo IMPLICIT_WEIGHTS.
                w = row.get(weight_col)
                if w is None:
                    w = IMPLICIT_WEIGHTS.get(str(row.get(action_col, "")).lower(), 1.0)
                _bump(row[id_col], w, row.get(user_col))

        self.popularity_ = {
            d_id: {
                "total_weight": rec["total_weight"],
                "n_events": rec["n_events"],
                "n_users": float(len(rec["_users"])) or rec["n_events"],
            }
            for d_id, rec in counts.items()
        }
        # Chỉ xếp hạng tài liệu thật sự có trong chỉ mục; thứ tự chốt sẵn một
        # lần ở đây để mỗi request cold-start không phải sắp lại toàn danh mục.
        known = [d for d in self.popularity_ if not self.doc_map or d in self.doc_map]
        self.popular_order_ = sorted(
            known,
            key=lambda d: (
                -self.popularity_[d]["total_weight"],
                -self.popularity_[d]["n_users"],
                d,
            ),
        )
        return self

    def _fallback_popular(self, n: int) -> List[Dict[str, Any]]:
        """Danh sách lùi khi người dùng chưa có tương tác nào."""
        if self.popular_order_:
            top_ids = self.popular_order_[:n]
            max_w = max(self.popularity_[d]["total_weight"] for d in top_ids) or 1.0
            out: List[Dict[str, Any]] = []
            for d_id in top_ids:
                item = self.doc_map.get(d_id, {"doc_id": d_id})
                stat = self.popularity_[d_id]
                out.append(
                    {
                        "doc_id": str(d_id),
                        "title": item.get("title", f"Tài liệu #{d_id}"),
                        "category": item.get("category", "General"),
                        "score": round(float(stat["total_weight"] / max_w), 4),
                        "similarity_to_key": 0.0,
                        "reason": (
                            f"Bạn chưa có lịch sử tải — đây là tài liệu phổ biến nhất hệ thống "
                            f"({int(stat['n_users'])} người dùng, {int(stat['n_events'])} lượt tương tác)"
                        ),
                        "based_on_doc_id": None,
                        "tags": item.get("tags", []),
                    }
                )
            return out

        # Chưa nạp số liệu tương tác: vẫn trả về danh mục để giao diện không
        # trống, nhưng nói rõ đây không phải xếp hạng theo lượt tải.
        first_n = list(self.doc_map.values())[:n]
        return [
            {
                "doc_id": str(item.get("doc_id")),
                "title": item.get("title"),
                "category": item.get("category", "General"),
                "score": 1.0,
                "similarity_to_key": 0.0,
                "reason": "Tài liệu tiêu biểu trong danh mục (chưa có số liệu lượt tải để xếp hạng)",
                "based_on_doc_id": None,
                "tags": item.get("tags", []),
            }
            for item in first_n
        ]




# ==========================================================================
# 1b. Lớp gợi ý tài liệu lai (Implicit-CF + TF-IDF Hybrid)
# ==========================================================================
class DocumentHybridRecommender:
    """
    Gợi ý tài liệu bằng cách TRỘN hai nguồn tương đồng:

      1. Implicit Item-CF — hai tài liệu giống nhau nếu CÙNG MỘT NHÓM NGƯỜI
         hay tải cả hai. Không đọc nội dung, chỉ nhìn hành vi đồng tải.
      2. Content TF-IDF/SVD — hai tài liệu giống nhau nếu NỘI DUNG giống nhau.

    Vì sao cần trộn (kết quả thực nghiệm của nhóm, bảng 2):

        TF-IDF Cosine KNN thuần   Precision@10 = 0.0203
        TF-IDF + SVD(100) KNN     Precision@10 = 0.0209
        Most-Popular (baseline)   Precision@10 = 0.1551   <-- content thua xa
        Implicit-CF + TF-IDF lai  Precision@10 = 0.1571   <-- chỉ bản lai vượt

    Nguyên nhân content thuần thua: kho tài liệu sinh mô phỏng nên các tài
    liệu trong cùng một chủ đề gần như trùng nhau về từ vựng. TF-IDF phân biệt
    được CHỦ ĐỀ nhưng không phân biệt được tài liệu nào trong chủ đề đó đáng
    gợi ý hơn. Tín hiệu đồng tải bù đúng chỗ thiếu đó.

    Công thức tương đồng lai:

        sim_lai(i,j) = alpha * max(sim_CF(i,j), 0) + (1 - alpha) * max(sim_ND(i,j), 0)

    với alpha = 0.85 — tỉ lệ đã dùng trong experiments/run_experiments.py và
    là tỉ lệ sinh ra con số 0.1571 ở trên. Giữ nguyên để số liệu báo cáo và
    số liệu lúc chạy thật khớp nhau.

    sim_CF tính bằng cosine giữa các CỘT của ma trận trọng số tiềm ẩn
    (người dùng x tài liệu), mỗi lượt tương tác vào ma trận dưới dạng
    log1p(weight) chứ không phải weight thô — xem ghi chú ở fit().

    Điểm gợi ý cho một người dùng:

        score(c) = tổng theo j thuộc lịch sử   log1p(w_j) * sim_lai_topk(c, j)

    Chỉ giữ `k` láng giềng mạnh nhất của mỗi tài liệu (phần còn lại coi như 0)
    để cắt nhiễu từ đuôi tương đồng yếu.
    """

    def __init__(self, alpha: float = 0.85, k: int = 21):
        if not 0.0 <= alpha <= 1.0:
            raise ValueError(f"alpha phải trong [0, 1], nhận được {alpha}")
        self.alpha = float(alpha)
        self.k = int(k)

        self.content: Optional[DocumentRecommender] = None
        self.doc_ids_: List[str] = []
        self._pos: Dict[str, int] = {}
        self.sim_cf_: Optional[np.ndarray] = None
        self.sim_content_: Optional[np.ndarray] = None
        self.sim_hybrid_topk_: Optional[np.ndarray] = None

    # ------------------------------------------------------------------
    @property
    def doc_map(self) -> Dict[str, Dict[str, Any]]:
        """Chuyển tiếp doc_map của mô hình nội dung, để API dùng chung một lối."""
        return self.content.doc_map if self.content is not None else {}

    # ------------------------------------------------------------------
    def fit(
        self,
        content_rec: "DocumentRecommender",
        interactions: Any,
        user_col: str = "user_id",
        id_col: str = "doc_id",
        weight_col: str = "weight",
        action_col: str = "action_type",
    ) -> "DocumentHybridRecommender":
        """
        content_rec : DocumentRecommender ĐÃ fit — cung cấp ma trận tương đồng
                      nội dung và doc_map. Không fit lại TF-IDF ở đây để khỏi
                      tốn thêm một lần dựng SVD.
        interactions: DataFrame hoặc list dict các lượt tương tác tiềm ẩn.
        """
        if content_rec is None or content_rec.index is None:
            raise ValueError("content_rec phải là DocumentRecommender đã gọi fit()")

        self.content = content_rec
        self.doc_ids_ = [str(d) for d in content_rec.index.ids_]
        self._pos = {d: i for i, d in enumerate(self.doc_ids_)}
        n_docs = len(self.doc_ids_)

        rows = self._iter_rows(interactions, user_col, id_col, weight_col, action_col)

        # Ma trận trọng số tiềm ẩn (người dùng x tài liệu).
        # Dùng log1p(weight) chứ không phải weight thô: một người tải đi tải
        # lại cùng một tài liệu 20 lần không có nghĩa họ thích nó gấp 20 lần
        # người tải 1 lần. log1p nén biên độ lại nhưng vẫn giữ thứ tự, nên
        # người dùng cuồng nhiệt không áp đảo toàn bộ ma trận tương đồng.
        users: Dict[str, int] = {}
        triples: List[Tuple[int, int, float]] = []
        for u_raw, d_raw, w in rows:
            d_key = str(d_raw)
            if d_key not in self._pos:
                continue
            u_key = str(u_raw)
            if u_key not in users:
                users[u_key] = len(users)
            triples.append((users[u_key], self._pos[d_key], float(np.log1p(max(w, 0.0)))))

        W = np.zeros((max(len(users), 1), n_docs), dtype=np.float64)
        for u_i, d_i, w in triples:
            W[u_i, d_i] += w

        # Cosine giữa các CỘT: hai tài liệu giống nhau khi vector "ai đã tải
        # tôi" của chúng cùng hướng. Chuẩn hóa theo cột trước khi nhân, nên
        # tài liệu hot không tự động giống mọi thứ chỉ vì nó có nhiều lượt.
        col_norms = np.maximum(np.linalg.norm(W, axis=0, keepdims=True), 1e-12)
        V = W / col_norms
        sim_cf = V.T @ V
        np.fill_diagonal(sim_cf, 0.0)
        self.sim_cf_ = sim_cf

        sim_content = np.asarray(content_rec.index.sim_, dtype=np.float64).copy()
        np.fill_diagonal(sim_content, 0.0)
        self.sim_content_ = sim_content

        # Chỉ lấy phần dương của mỗi nguồn: tương đồng âm ở đây không mang
        # nghĩa "trái gu" như với rating, nó chỉ là nhiễu của phép chiếu.
        blended = (
            self.alpha * np.maximum(sim_cf, 0.0)
            + (1.0 - self.alpha) * np.maximum(sim_content, 0.0)
        )
        np.fill_diagonal(blended, 0.0)

        # Giữ top-k láng giềng mỗi hàng, phần còn lại về 0.
        k_eff = min(self.k, max(n_docs - 1, 1))
        keep = np.zeros_like(blended)
        top_idx = np.argpartition(-blended, k_eff - 1, axis=1)[:, :k_eff]
        r_idx = np.arange(n_docs)[:, None]
        keep[r_idx, top_idx] = blended[r_idx, top_idx]
        self.sim_hybrid_topk_ = keep

        return self

    # ------------------------------------------------------------------
    @staticmethod
    def _iter_rows(interactions, user_col, id_col, weight_col, action_col):
        """Chuẩn hóa đầu vào về danh sách (user, doc, weight)."""
        out: List[Tuple[Any, Any, float]] = []

        def _weight_of(get) -> float:
            w = get(weight_col)
            if w is not None and str(w) != "nan":
                try:
                    return float(w)
                except (TypeError, ValueError):
                    pass
            act = str(get(action_col) or "").strip().lower()
            return float(IMPLICIT_WEIGHTS.get(act, 1.0))

        if HAS_PANDAS and pd is not None and isinstance(interactions, pd.DataFrame):
            if interactions.empty:
                return out
            cols = set(interactions.columns)
            if user_col not in cols or id_col not in cols:
                raise ValueError(
                    f"Bảng tương tác phải có cột '{user_col}' và '{id_col}'"
                )
            for rec in interactions.to_dict(orient="records"):
                out.append(
                    (rec.get(user_col), rec.get(id_col), _weight_of(rec.get))
                )
            return out

        for rec in interactions or []:
            if not isinstance(rec, dict):
                continue
            out.append((rec.get(user_col), rec.get(id_col), _weight_of(rec.get)))
        return out

    # ------------------------------------------------------------------
    def recommend(
        self,
        interactions: Union[List[str], List[Dict[str, Any]], Dict[str, float]],
        n: int = 5,
        exclude_interacted: bool = True,
    ) -> List[Dict[str, Any]]:
        """
        Trả về cùng dạng dict với DocumentRecommender.recommend(), nên tầng
        API dùng chung một hàm dựng thẻ, không phải rẽ nhánh.
        """
        if self.sim_hybrid_topk_ is None:
            raise RuntimeError("Cần gọi fit() trước khi gợi ý.")

        liked: Dict[str, float] = {}
        if isinstance(interactions, dict):
            for d_id, w in interactions.items():
                liked[str(d_id)] = float(w)
        elif isinstance(interactions, list) and interactions and isinstance(interactions[0], dict):
            for item in interactions:
                d_id = str(item.get("doc_id", ""))
                act = item.get("action", item.get("action_type", "download"))
                liked[d_id] = float(item.get("weight", IMPLICIT_WEIGHTS.get(act, 1.0)))
        else:
            for x in interactions or []:
                liked[str(x)] = 1.0

        pairs = [(d, w) for d, w in liked.items() if d in self._pos]
        if not pairs:
            # Chưa có lịch sử thì không có điểm tựa nào để lai, lùi về danh
            # sách phổ biến thật của mô hình nội dung (đã nạp set_popularity).
            return self.content._fallback_popular(n)

        src_pos = np.array([self._pos[d] for d, _ in pairs])
        src_w = np.array([float(np.log1p(max(w, 0.0))) for _, w in pairs])

        # score(c) = tổng log1p(w_j) * sim_lai_topk(c, j)
        scores = self.sim_hybrid_topk_[:, src_pos] @ src_w
        if exclude_interacted:
            scores[src_pos] = -np.inf

        finite = np.isfinite(scores)
        if not finite.any():
            return self.content._fallback_popular(n)
        cand = np.where(finite)[0]
        order = cand[np.argsort(-scores[cand], kind="stable")[: int(n)]]

        results: List[Dict[str, Any]] = []
        for c in order:
            c = int(c)
            # Nguồn đóng góp nhiều nhất, để giải thích được gợi ý.
            contrib = self.sim_hybrid_topk_[c, src_pos] * src_w
            b = int(np.argmax(contrib))
            best_id = pairs[b][0]
            best_pos = int(src_pos[b])
            cf_part = float(max(self.sim_cf_[c, best_pos], 0.0))
            nd_part = float(max(self.sim_content_[c, best_pos], 0.0))
            src_title = self.doc_map.get(best_id, {}).get("title", f"Tài liệu #{best_id}")

            # Nói rõ tín hiệu nào thắng, đúng yêu cầu gợi ý phải giải thích được.
            if cf_part * self.alpha >= nd_part * (1.0 - self.alpha) and cf_part > 0:
                reason = (
                    f"Người đã tải '{src_title}' thường tải tiếp tài liệu này "
                    f"(mức đồng tải: {cf_part * 100:.1f}%)"
                )
            else:
                reason = (
                    f"Vì bạn đã quan tâm đến '{src_title}' "
                    f"(độ tương đồng nội dung: {nd_part * 100:.1f}%)"
                )

            d_key = self.doc_ids_[c]
            info = self.doc_map.get(d_key, {})
            results.append(
                {
                    "doc_id": d_key,
                    "title": info.get("title", f"Doc {d_key}"),
                    "category": info.get("category", "General"),
                    "score": round(float(scores[c]), 4),
                    "similarity_to_key": round(max(cf_part, nd_part), 4),
                    "reason": reason,
                    "based_on_doc_id": best_id,
                    "tags": info.get("tags", []),
                }
            )
        return results


# ==========================================================================
# 2. Bộ dữ liệu tài liệu mẫu (Sample Dataset)
# ==========================================================================
def create_sample_document_dataset() -> List[Dict[str, Any]]:
    """Tạo bộ dữ liệu tài liệu học tập mẫu môn Mạng máy tính & Trí tuệ nhân tạo."""
    return [
        {
            "doc_id": "doc_01",
            "title": "Giáo trình Mạng máy tính cơ bản và nâng cao",
            "abstract": "Tổng quan về mô hình OSI, giao thức TCP/IP, địa chỉ IP subnetting, định tuyến router và chuyển mạch switch trong mạng LAN/WAN.",
            "category": "Mạng máy tính",
            "tags": ["OSI", "TCP/IP", "Router", "Subnet"],
        },
        {
            "doc_id": "doc_02",
            "title": "Tìm hiểu giao thức HTTP/HTTPS và lập trình Web Socket",
            "abstract": "Phân tích gói tin HTTP request response, bảo mật SSL TLS và truyền thông hai chiều thời gian thực qua Web Socket.",
            "category": "Mạng máy tính",
            "tags": ["HTTP", "HTTPS", "WebSocket", "Security"],
        },
        {
            "doc_id": "doc_03",
            "title": "Thiết kế kiến trúc mạng Client - Server với FastAPI",
            "abstract": "Xây dựng RESTful API backend, xử lý đa tiến trình bất đồng bộ async await, tích hợp CSDL SQLite và kết nối web client.",
            "category": "Kỹ thuật phần mềm",
            "tags": ["Client-Server", "FastAPI", "REST API", "Backend"],
        },
        {
            "doc_id": "doc_04",
            "title": "Nhập môn Trí tuệ nhân tạo và Học máy căn bản",
            "abstract": "Khái niệm AI, Machine Learning, Deep Learning, phân biệt học có giám sát và không giám sát, các thuật toán phân lớp phổ biến.",
            "category": "Trí tuệ nhân tạo",
            "tags": ["AI", "Machine Learning", "Supervised", "Classification"],
        },
        {
            "doc_id": "doc_05",
            "title": "Thuật toán K-Nearest Neighbors và ứng dụng thực tế",
            "abstract": "Nguyên lý phân lớp và hồi quy bằng KNN, các độ đo khoảng cách Euclidean Manhattan Cosine, xử lý lời nguyền số chiều.",
            "category": "Trí tuệ nhân tạo",
            "tags": ["KNN", "Distance Metric", "Cosine", "Neighbors"],
        },
        {
            "doc_id": "doc_06",
            "title": "Xây dựng hệ gợi ý bằng Lọc cộng tác Collaborative Filtering",
            "abstract": "Ma trận tương tác User-Item, dự đoán điểm đánh giá rating bằng User-based và Item-based KNN với độ đo Pearson tương quan.",
            "category": "Hệ gợi ý",
            "tags": ["Recommender", "Collaborative Filtering", "Pearson", "Rating"],
        },
        {
            "doc_id": "doc_07",
            "title": "Xử lý ngôn ngữ tự nhiên với kỹ thuật TF-IDF và Cosine",
            "abstract": "Trích xuất đặc trưng văn bản bằng TF-IDF n-gram, tính độ tương đồng tài liệu Cosine similarity và lọc theo nội dung Content-based.",
            "category": "Hệ gợi ý",
            "tags": ["NLP", "TF-IDF", "Cosine", "Content-based"],
        },
        {
            "doc_id": "doc_08",
            "title": "Kỹ thuật giảm chiều dữ liệu TruncatedSVD và PCA",
            "abstract": "Phân tích giá trị kỳ dị Singular Value Decomposition, giảm chiều ma trận thưa TF-IDF, tối ưu hóa tốc độ và bộ nhớ cho mô hình học máy.",
            "category": "Học máy",
            "tags": ["SVD", "PCA", "Dimension Reduction", "Sparse"],
        },
        {
            "doc_id": "doc_09",
            "title": "Giải quyết bài toán Cold-Start trong hệ thống gợi ý",
            "abstract": "Phân tích thách thức khi có người dùng mới hoặc vật phẩm mới chưa có tương tác, ứng dụng kiến trúc hệ gợi ý lai Hybrid.",
            "category": "Hệ gợi ý",
            "tags": ["Cold-start", "Hybrid", "New User", "New Item"],
        },
        {
            "doc_id": "doc_10",
            "title": "Đánh giá chất lượng hệ gợi ý: RMSE, MAE, Precision và Recall",
            "abstract": "Phương pháp thực nghiệm phân chia tập Train Test, đo lường sai số dự đoán hồi quy và chất lượng xếp hạng Top-N với NDCG.",
            "category": "Hệ gợi ý",
            "tags": ["Evaluation", "RMSE", "MAE", "Precision", "NDCG"],
        },
    ]


# ==========================================================================
# 3. Chạy thử nghiệm độc lập (CLI Demo)
# ==========================================================================
if __name__ == "__main__":
    print("================================================================")
    print("   DEMO MODULE GỢI Ý TÀI LIỆU DOWNLOAD - REC_DOCUMENT.PY (LINH)")
    print("================================================================\n")

    docs = create_sample_document_dataset()
    print(f"-> Nạp thành công {len(docs)} tài liệu học tập mẫu.")

    recommender = DocumentRecommender(
        max_features=5000,
        ngram_range=(1, 2),
        n_components=5,
        k=5,
        min_sim=0.01,
    )
    recommender.fit(docs, id_col="doc_id")
    print(f"-> Đã trích xuất TF-IDF và giảm chiều TruncatedSVD thành công.")
    print(f"-> Đã lập chỉ mục không gian đặc trưng vào nhân KNNIndex (metric='cosine').\n")

    target_doc = "doc_05"
    print(f"--- KỊCH BẢN 1: TÀI LIỆU TƯƠNG TỰ VỚI '{recommender.doc_map[target_doc]['title']}' ---")
    sims = recommender.similar_documents(target_doc, n=3)
    for idx, item in enumerate(sims, 1):
        print(f"  {idx}. [{item['doc_id']}] {item['title']} (Cosine Sim: {item['similarity']:.4f})")
    print()

    student_history = [
        {"doc_id": "doc_07", "action": "download"},  # weight 1.0
        {"doc_id": "doc_08", "action": "bookmark"},  # weight 2.5
    ]
    print("--- KỊCH BẢN 2: GỢI Ý TOP-N TÀI LIỆU DỰA TRÊN LỊCH SỬ TIỀM ẨN ---")
    print(f"Lịch sử tương tác của sinh viên: {student_history}")
    recommendations = recommender.recommend(student_history, n=4)

    for rank, rec in enumerate(recommendations, 1):
        print(f"\nTop {rank}: [{rec['doc_id']}] {rec['title']}")
        print(f"   Thể loại: {rec['category']} | Tổng điểm gợi ý: {rec['score']:.4f}")
        print(f"   💡 {rec['reason']}")

    print("\n================================================================")
    print("   MODULE REC_DOCUMENT.PY ĐÃ CHẠY HOÀN HẢO THEO ĐÚNG ĐẶC TẢ!")
    print("================================================================")
