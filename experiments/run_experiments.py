"""Week 5 comprehensive experiment suite for Hùng.

Runs:
1. K-sweep (k = 1, 3, ..., 51) on MovieLens (User-based & Item-based KNN) and
   on New-Item Cold-Start (src/rec_newitem.py).
2. Similarity comparison: Cosine vs Pearson vs Adjusted-Cosine vs Euclidean vs
   Manhattan (hai do do khoang cach duoc doi sang do tuong dong qua 1/(1+d)).
3. Architecture comparison: User-based KNN vs Item-based KNN (+ latency).
4. Baseline comparison: Random & Most-Popular vs KNN across all 3 domains
   (Movies, New Products Cold-Start, Documents TF-IDF + TruncatedSVD).
5. Coverage@10 and Intra-List Diversity@10 measurements.

Exports:
- 3 result tables (CSV) + full JSON summary in MMT/experiments/results/
- 8 publication-quality PNG charts (300 DPI) in MMT/experiments/figures/
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Dict, List, Tuple
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from scipy.sparse.linalg import svds

MMT_ROOT = Path(__file__).resolve().parent.parent
if str(MMT_ROOT) not in sys.path:
    sys.path.insert(0, str(MMT_ROOT))

from src.evaluate import (
    catalog_coverage,
    evaluate_diversity,
    evaluate_ranking,
    evaluate_rating_predictions,
    mae,
    rmse,
)
from src.rec_newitem import NewItemRecommender, _cosine_similarity_matrix, load_data as load_products
from src.similarity import distance_to_similarity

RAW_DIR = MMT_ROOT / "data" / "raw"
FIG_DIR = MMT_ROOT / "experiments" / "figures"
RES_DIR = MMT_ROOT / "experiments" / "results"
SEED = 42
K_SWEEP_VALUES = list(range(1, 52, 2))  # 1, 3, 5, ..., 51

# Cac do do dem so sanh o Bang 1 / Hinh 4. Them mot dong o day la bang va hinh
# tu co them cot, khong phai sua rai rac nhieu cho.
SIMILARITY_METRICS: List[Tuple[str, str]] = [
    ("Cosine", "cosine"),
    ("Pearson", "pearson"),
    ("Adjusted-Cosine", "adjusted_cosine"),
    ("Euclidean", "euclidean"),
    ("Manhattan", "manhattan"),
]

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 10.5,
        "axes.titlesize": 12,
        "axes.titleweight": "bold",
        "axes.labelsize": 10.5,
        "figure.dpi": 150,
    }
)


def _train_test_split_per_user(
    df: pd.DataFrame, user_col: str, test_ratio: float = 0.2, min_test: int = 2, seed: int = SEED
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    train_parts, test_parts = [], []
    for _, grp in df.groupby(user_col):
        n = len(grp)
        n_test = max(min_test, int(round(n * test_ratio)))
        if n <= min_test:
            train_parts.append(grp)
            continue
        test_idx = rng.choice(grp.index.to_numpy(), size=min(n_test, n - 1), replace=False)
        is_test = grp.index.isin(test_idx)
        test_parts.append(grp[is_test])
        train_parts.append(grp[~is_test])
    return pd.concat(train_parts, ignore_index=True), pd.concat(test_parts, ignore_index=True)


def _masked_euclidean_sim(X: np.ndarray, MX: np.ndarray, overlap: np.ndarray) -> np.ndarray:
    """Khoang cach Euclidean tren cac o DONG DANH GIA, doi sang do tuong dong.

    Khong the goi thang src.similarity.euclidean() tren ma tran rating: ham do
    coi o trong la diem 0, nghia la "chua xem" bi hieu thanh "cham 0 diem" va
    hai nguoi cung bo trong mot phim lai duoc tinh la giong nhau. O day moi
    tong chi chay tren tap I_uv (ca hai deu da danh gia):

        d(u,v) = sqrt( sum_{i in I_uv} (r_ui - r_vi)^2 / |I_uv| )

    Chia cho |I_uv| de khoang cach khong bi phong to chi vi hai nguoi cung
    danh gia nhieu phim. Khai trien (a-b)^2 = a^2 + b^2 - 2ab cho phep vector
    hoa toan bo bang 3 phep nhan ma tran.
    """
    sq = (X ** 2) @ MX.T                       # sum r_ui^2 tren tap dong danh gia
    d2 = np.maximum(sq + sq.T - 2.0 * (X @ X.T), 0.0)
    d = np.sqrt(d2 / np.maximum(overlap, 1.0))
    return distance_to_similarity(d)


def _masked_manhattan_sim(X: np.ndarray, MX: np.ndarray, overlap: np.ndarray) -> np.ndarray:
    """Khoang cach Manhattan tren cac o DONG DANH GIA, doi sang do tuong dong.

        d(u,v) = sum_{i in I_uv} |r_ui - r_vi| / |I_uv|

    Tri tuyet doi khong khai trien duoc thanh phep nhan ma tran nhu Euclidean.
    Nhung diem MovieLens chi nhan 10 muc roi rac (0.5 ... 5.0), nen dung dang
    phan ra theo nguong:

        |a - b| = sum_t (l_{t+1} - l_t) * |1[a >= l_{t+1}] - 1[b >= l_{t+1}]|

    va voi bien nhi phan thi |x - y| = x + y - 2xy. Nho vay moi nguong chi ton
    2 phep nhan ma tran -> nhanh hon vong lap thuan khoang 30 lan (1.6s so voi
    52s tren ma tran 3650 item), ket qua van dung tuyet doi.
    """
    levels = np.unique(X[MX > 0])
    n = X.shape[0]
    D = np.zeros((n, n), dtype=np.float64)

    if len(levels) <= 32:
        for t in range(1, len(levels)):
            w = float(levels[t] - levels[t - 1])
            I = ((X >= levels[t]) & (MX > 0)).astype(np.float64)
            S = I @ MX.T                       # sum 1[r_ui >= l] tren tap dong danh gia
            D += w * (S + S.T - 2.0 * (I @ I.T))
    else:
        # Du phong cho du lieu nhieu muc gia tri (vi du trong so phan hoi ngam):
        # tinh thang theo tung khoi hang de khoi tran bo nho.
        for start in range(0, n, 256):
            end = min(start + 256, n)
            diff = np.abs(X[start:end, None, :] - X[None, :, :])
            D[start:end] = (diff * (MX[start:end, None, :] * MX[None, :, :])).sum(axis=2)

    D = np.maximum(D, 0.0) / np.maximum(overlap, 1.0)
    return distance_to_similarity(D)


def _compute_user_sim(R: np.ndarray, M: np.ndarray, metric: str, min_overlap: int = 2) -> np.ndarray:
    """Compute |U|x|U| similarity matrix (Cosine, Pearson, Adjusted-Cosine, Euclidean, Manhattan)."""
    n_u = R.shape[0]
    overlap = M @ M.T
    if metric == "cosine":
        num = R @ R.T
        norms = np.linalg.norm(R, axis=1, keepdims=True)
        denom = np.maximum(norms @ norms.T, 1e-12)
        sim = num / denom
    elif metric == "pearson":
        u_counts = np.maximum(M.sum(axis=1, keepdims=True), 1.0)
        u_means = R.sum(axis=1, keepdims=True) / u_counts
        C = np.where(M > 0, R - u_means, 0.0)
        num = C @ C.T
        c2 = C ** 2
        d1 = c2 @ M.T
        denom = np.sqrt(np.maximum(d1 * d1.T, 1e-12))
        sim = np.where(denom > 1e-10, num / denom, 0.0)
    elif metric == "adjusted_cosine":
        # Center by item mean before user-user cosine
        i_counts = np.maximum(M.sum(axis=0, keepdims=True), 1.0)
        i_means = R.sum(axis=0, keepdims=True) / i_counts
        C = np.where(M > 0, R - i_means, 0.0)
        num = C @ C.T
        norms = np.linalg.norm(C, axis=1, keepdims=True)
        denom = np.maximum(norms @ norms.T, 1e-12)
        sim = num / denom
    elif metric == "euclidean":
        sim = _masked_euclidean_sim(R, M, overlap)
    elif metric == "manhattan":
        sim = _masked_manhattan_sim(R, M, overlap)
    else:
        raise ValueError(f"Unknown similarity metric: {metric}")

    sim = np.where(overlap >= min_overlap, sim, 0.0)
    np.fill_diagonal(sim, 0.0)
    return np.clip(sim, -1.0, 1.0)


def _compute_item_sim(R: np.ndarray, M: np.ndarray, metric: str, min_overlap: int = 2) -> np.ndarray:
    """Compute |I|x|I| similarity matrix (Cosine, Pearson, Adjusted-Cosine, Euclidean, Manhattan)."""
    overlap = M.T @ M
    if metric == "cosine":
        num = R.T @ R
        norms = np.linalg.norm(R, axis=0, keepdims=True)
        denom = np.maximum(norms.T @ norms, 1e-12)
        sim = num / denom
    elif metric == "pearson":
        i_counts = np.maximum(M.sum(axis=0, keepdims=True), 1.0)
        i_means = R.sum(axis=0, keepdims=True) / i_counts
        C = np.where(M > 0, R - i_means, 0.0)
        num = C.T @ C
        c2_t = (C ** 2).T
        d1 = c2_t @ M
        denom = np.sqrt(np.maximum(d1 * d1.T, 1e-12))
        sim = np.where(denom > 1e-10, num / denom, 0.0)
    elif metric == "adjusted_cosine":
        u_counts = np.maximum(M.sum(axis=1, keepdims=True), 1.0)
        u_means = R.sum(axis=1, keepdims=True) / u_counts
        C = np.where(M > 0, R - u_means, 0.0)
        num = C.T @ C
        c2_t = (C ** 2).T
        d1 = c2_t @ M
        denom = np.sqrt(np.maximum(d1 * d1.T, 1e-12))
        sim = np.where(denom > 1e-10, num / denom, 0.0)
    elif metric == "euclidean":
        sim = _masked_euclidean_sim(np.ascontiguousarray(R.T), np.ascontiguousarray(M.T), overlap)
    elif metric == "manhattan":
        sim = _masked_manhattan_sim(np.ascontiguousarray(R.T), np.ascontiguousarray(M.T), overlap)
    else:
        raise ValueError(f"Unknown similarity metric: {metric}")

    sim = np.where(overlap >= min_overlap, sim, 0.0)
    np.fill_diagonal(sim, 0.0)
    return np.clip(sim, -1.0, 1.0)


def _predict_user_knn_batch(
    R: np.ndarray,
    M: np.ndarray,
    user_sim: np.ndarray,
    test_u_idx: np.ndarray,
    test_i_idx: np.ndarray,
    k_list: List[int],
) -> Tuple[Dict[int, np.ndarray], Dict[int, np.ndarray]]:
    """Fast vectorized User-based KNN predictions for rating errors and full score matrix."""
    u_counts = np.maximum(M.sum(axis=1, keepdims=True), 1.0)
    u_means = (R.sum(axis=1, keepdims=True) / u_counts).ravel()
    C = np.where(M > 0, R - u_means[:, None], 0.0)
    n_u, n_i = R.shape

    # Pre-sort positive neighbor indices per user for rating predictions
    pos_sim = np.maximum(user_sim, 0.0)
    preds_by_k: Dict[int, np.ndarray] = {k: np.empty(len(test_u_idx), dtype=np.float64) for k in k_list}

    # Group test pairs by item for ultra-fast lookup
    by_item: Dict[int, List[int]] = {}
    for pos, i_idx in enumerate(test_i_idx):
        by_item.setdefault(int(i_idx), []).append(pos)

    for i_idx, positions in by_item.items():
        rated_users = np.where(M[:, i_idx] > 0)[0]
        for pos in positions:
            u = int(test_u_idx[pos])
            if rated_users.size == 0:
                for k in k_list:
                    preds_by_k[k][pos] = u_means[u]
                continue
            sims = pos_sim[u, rated_users]
            valid = sims > 0
            if not np.any(valid):
                for k in k_list:
                    preds_by_k[k][pos] = u_means[u]
                continue
            v_users = rated_users[valid]
            v_sims = sims[valid]
            order = np.argsort(v_sims)[::-1]
            sorted_sims = v_sims[order]
            sorted_diffs = C[v_users[order], i_idx]
            cum_num = np.cumsum(sorted_sims * sorted_diffs)
            cum_den = np.cumsum(sorted_sims)
            for k in k_list:
                idx = min(k, len(sorted_sims)) - 1
                pred = u_means[u] + cum_num[idx] / max(cum_den[idx], 1e-12)
                preds_by_k[k][pos] = float(np.clip(pred, 0.5, 5.0))

    # Full score matrices for Top-10 ranking across k_list (significance-weighted Top-N scoring)
    overlap_u = M @ M.T
    shrink_u = overlap_u / (overlap_u + 15.0)
    rank_sim = np.maximum(user_sim * shrink_u, 0.0)
    R_pos = np.maximum(R - 2.0, 0.0)
    score_mats: Dict[int, np.ndarray] = {}
    sorted_nbrs = np.argsort(rank_sim, axis=1)[:, ::-1]
    for k in k_list:
        W = np.zeros((n_u, n_u), dtype=np.float64)
        top_cols = sorted_nbrs[:, :k]
        rows = np.arange(n_u)[:, None]
        W[rows, top_cols] = rank_sim[rows, top_cols]
        score_mats[k] = W @ R_pos

    return preds_by_k, score_mats


def _predict_item_knn_batch(
    R: np.ndarray,
    M: np.ndarray,
    item_sim: np.ndarray,
    test_u_idx: np.ndarray,
    test_i_idx: np.ndarray,
    k_list: List[int],
) -> Tuple[Dict[int, np.ndarray], Dict[int, np.ndarray]]:
    """Fast vectorized Item-based KNN predictions for rating errors and full score matrix."""
    i_counts = np.maximum(M.sum(axis=0, keepdims=True), 1.0)
    i_means = (R.sum(axis=0, keepdims=True) / i_counts).ravel()
    u_counts = np.maximum(M.sum(axis=1, keepdims=True), 1.0)
    u_means = (R.sum(axis=1, keepdims=True) / u_counts).ravel()
    C = np.where(M > 0, R - i_means[None, :], 0.0)
    n_u, n_i = R.shape

    pos_sim = np.maximum(item_sim, 0.0)
    preds_by_k: Dict[int, np.ndarray] = {k: np.empty(len(test_u_idx), dtype=np.float64) for k in k_list}

    by_user: Dict[int, List[int]] = {}
    for pos, u_idx in enumerate(test_u_idx):
        by_user.setdefault(int(u_idx), []).append(pos)

    for u_idx, positions in by_user.items():
        rated_items = np.where(M[u_idx] > 0)[0]
        for pos in positions:
            i = int(test_i_idx[pos])
            if rated_items.size == 0:
                for k in k_list:
                    preds_by_k[k][pos] = i_means[i]
                continue
            sims = pos_sim[i, rated_items]
            valid = sims > 0
            if not np.any(valid):
                for k in k_list:
                    preds_by_k[k][pos] = i_means[i]
                continue
            v_items = rated_items[valid]
            v_sims = sims[valid]
            order = np.argsort(v_sims)[::-1]
            sorted_sims = v_sims[order]
            sorted_diffs = C[u_idx, v_items[order]]
            cum_num = np.cumsum(sorted_sims * sorted_diffs)
            cum_den = np.cumsum(sorted_sims)
            for k in k_list:
                idx = min(k, len(sorted_sims)) - 1
                pred = i_means[i] + cum_num[idx] / max(cum_den[idx], 1e-12)
                preds_by_k[k][pos] = float(np.clip(pred, 0.5, 5.0))

    overlap_i = M.T @ M
    shrink_i = overlap_i / (overlap_i + 10.0)
    rank_sim = np.maximum(item_sim * shrink_i, 0.0)
    score_mats: Dict[int, np.ndarray] = {}
    sorted_nbrs = np.argsort(rank_sim, axis=1)[:, ::-1]
    for k in k_list:
        W = np.zeros((n_i, n_i), dtype=np.float64)
        top_cols = sorted_nbrs[:, :k]
        rows = np.arange(n_i)[:, None]
        W[rows, top_cols] = rank_sim[rows, top_cols]
        score_mats[k] = R @ W.T

    return preds_by_k, score_mats


def _rank_top_k_from_scores(
    score_matrix: np.ndarray,
    train_mask: np.ndarray,
    idx_to_item: Dict[int, int],
    idx_to_user: Dict[int, int],
    relevant_by_user: Dict[int, List[int]],
    top_k: int = 10,
) -> Dict[int, List[int]]:
    masked = np.where(train_mask > 0, -np.inf, score_matrix)
    recs: Dict[int, List[int]] = {}
    for u_idx, uid in idx_to_user.items():
        if uid not in relevant_by_user:
            continue
        row = masked[u_idx]
        top_cols = np.argpartition(row, -top_k)[-top_k:]
        top_cols = top_cols[np.argsort(row[top_cols])[::-1]]
        recs[uid] = [idx_to_item[int(c)] for c in top_cols]
    return recs


def run_movielens_experiments() -> dict:
    """Run MovieLens K-sweep, similarity comparison, User vs Item CF, and baselines."""
    print("[1/4] Loading & splitting MovieLens ml-latest-small...")
    ratings = pd.read_csv(RAW_DIR / "ml-latest-small" / "ratings.csv")

    # Filter items with >= 5 ratings (aligns with Week 2 preprocess rule) for dense similarity evaluation
    item_counts = ratings["movieId"].value_counts()
    keep_items = item_counts[item_counts >= 5].index
    filtered = ratings[ratings["movieId"].isin(keep_items)].copy()

    train_df, test_df = _train_test_split_per_user(filtered, "userId", test_ratio=0.2, min_test=2, seed=SEED)
    # Keep only test rows whose movieId appears in train_df
    train_items = set(train_df["movieId"].unique())
    test_df = test_df[test_df["movieId"].isin(train_items)].reset_index(drop=True)

    uids = sorted(train_df["userId"].astype(int).unique().tolist())
    iids = sorted(train_df["movieId"].astype(int).unique().tolist())
    uid_to_idx = {u: idx for idx, u in enumerate(uids)}
    idx_to_uid = {idx: u for idx, u in enumerate(uids)}
    iid_to_idx = {i: idx for idx, i in enumerate(iids)}
    idx_to_iid = {idx: i for idx, i in enumerate(iids)}

    R = np.zeros((len(uids), len(iids)), dtype=np.float64)
    M = np.zeros((len(uids), len(iids)), dtype=np.float64)
    for r in train_df.itertuples(index=False):
        ui, ii = uid_to_idx[int(r.userId)], iid_to_idx[int(r.movieId)]
        R[ui, ii] = float(r.rating)
        M[ui, ii] = 1.0

    test_u = np.array([uid_to_idx[int(u)] for u in test_df["userId"]], dtype=np.int64)
    test_i = np.array([iid_to_idx[int(i)] for i in test_df["movieId"]], dtype=np.int64)
    y_true = test_df["rating"].to_numpy(dtype=np.float64)

    relevant_by_user: Dict[int, List[int]] = {}
    for uid, grp in test_df[test_df["rating"] >= 3.5].groupby("userId"):
        relevant_by_user[int(uid)] = grp["movieId"].astype(int).tolist()

    # Cosine item similarity for diversity evaluation across all models
    item_cos_for_div = _compute_item_sim(R, M, "cosine", min_overlap=1)

    # --- A. K-sweep (1, 3, ..., 51) for User-KNN (Pearson) and Item-KNN (Adjusted-Cosine) ---
    print("[2/4] Running MovieLens K-sweep (k = 1, 3, ..., 51)...")
    t0 = time.perf_counter()
    u_sim_pearson = _compute_user_sim(R, M, "pearson", min_overlap=3)
    user_sim_build_ms = (time.perf_counter() - t0) * 1000.0

    t0 = time.perf_counter()
    i_sim_adj = _compute_item_sim(R, M, "adjusted_cosine", min_overlap=3)
    item_sim_build_ms = (time.perf_counter() - t0) * 1000.0

    u_preds, u_scores = _predict_user_knn_batch(R, M, u_sim_pearson, test_u, test_i, K_SWEEP_VALUES)
    i_preds, i_scores = _predict_item_knn_batch(R, M, i_sim_adj, test_u, test_i, K_SWEEP_VALUES)

    k_sweep_records = []
    for k in K_SWEEP_VALUES:
        u_err = evaluate_rating_predictions(y_true, u_preds[k])
        i_err = evaluate_rating_predictions(y_true, i_preds[k])

        u_recs = _rank_top_k_from_scores(u_scores[k], M, idx_to_iid, idx_to_uid, relevant_by_user, top_k=10)
        i_recs = _rank_top_k_from_scores(i_scores[k], M, idx_to_iid, idx_to_uid, relevant_by_user, top_k=10)

        u_rank = evaluate_ranking(u_recs, relevant_by_user, k=10, total_items=len(iids))
        i_rank = evaluate_ranking(i_recs, relevant_by_user, k=10, total_items=len(iids))
        u_div = evaluate_diversity(u_recs, item_cos_for_div, iid_to_idx, k=10)
        i_div = evaluate_diversity(i_recs, item_cos_for_div, iid_to_idx, k=10)

        k_sweep_records.append(
            {
                "k": k,
                "user_rmse": u_err["RMSE"],
                "user_mae": u_err["MAE"],
                "user_p10": u_rank["Precision@10"],
                "user_r10": u_rank["Recall@10"],
                "user_ndcg10": u_rank["NDCG@10"],
                "user_cov10": u_rank["Coverage@10"],
                "user_div10": u_div,
                "item_rmse": i_err["RMSE"],
                "item_mae": i_err["MAE"],
                "item_p10": i_rank["Precision@10"],
                "item_r10": i_rank["Recall@10"],
                "item_ndcg10": i_rank["NDCG@10"],
                "item_cov10": i_rank["Coverage@10"],
                "item_div10": i_div,
            }
        )

    # --- B. Similarity Comparison at k = 21 ---
    # Ba do do TUONG DONG (Cosine, Pearson, Adjusted-Cosine) dat canh hai do do
    # KHOANG CACH (Euclidean, Manhattan) da doi sang tuong dong bang 1/(1+d).
    # Muc dich: tra loi bang so lieu cho cau hoi "vi sao khong dung Euclidean?"
    # thay vi chi ve hinh minh hoa ly thuyet o Chuong 1.
    print("[3/4] Running similarity comparison & baselines on MovieLens...")
    k_opt = 21
    sim_rows = []
    for arch in ["User-based KNN", "Item-based KNN"]:
        for sim_name, metric in SIMILARITY_METRICS:
            t_start = time.perf_counter()
            if arch == "User-based KNN":
                sim_mat = _compute_user_sim(R, M, metric, min_overlap=3)
                preds_map, score_map = _predict_user_knn_batch(R, M, sim_mat, test_u, test_i, [k_opt])
            else:
                sim_mat = _compute_item_sim(R, M, metric, min_overlap=3)
                preds_map, score_map = _predict_item_knn_batch(R, M, sim_mat, test_u, test_i, [k_opt])
            elapsed_ms = (time.perf_counter() - t_start) * 1000.0
            err = evaluate_rating_predictions(y_true, preds_map[k_opt])
            recs = _rank_top_k_from_scores(score_map[k_opt], M, idx_to_iid, idx_to_uid, relevant_by_user, top_k=10)
            rank_m = evaluate_ranking(recs, relevant_by_user, k=10, total_items=len(iids))
            div_m = evaluate_diversity(recs, item_cos_for_div, iid_to_idx, k=10)
            sim_rows.append(
                {
                    "Architecture": arch,
                    "Similarity": sim_name,
                    "k": k_opt,
                    "RMSE": err["RMSE"],
                    "MAE": err["MAE"],
                    "Precision@10": rank_m["Precision@10"],
                    "Recall@10": rank_m["Recall@10"],
                    "NDCG@10": rank_m["NDCG@10"],
                    "Coverage@10": rank_m["Coverage@10"],
                    "Diversity@10": div_m,
                    "TotalTime_ms": round(elapsed_ms, 1),
                }
            )

    # --- C. Baselines: Random & Most-Popular ---
    rng = np.random.default_rng(SEED)
    # Random baseline
    rand_preds = rng.uniform(0.5, 5.0, size=len(y_true))
    rand_err = evaluate_rating_predictions(y_true, rand_preds)
    rand_recs: Dict[int, List[int]] = {}
    for u_idx, uid in idx_to_uid.items():
        if uid not in relevant_by_user:
            continue
        unseen = np.where(M[u_idx] == 0)[0]
        chosen = rng.choice(unseen, size=min(10, len(unseen)), replace=False)
        rand_recs[uid] = [idx_to_iid[int(c)] for c in chosen]
    rand_rank = evaluate_ranking(rand_recs, relevant_by_user, k=10, total_items=len(iids))
    rand_div = evaluate_diversity(rand_recs, item_cos_for_div, iid_to_idx, k=10)

    # Most-Popular baseline (global item count + mean rating tie-break)
    pop_counts = M.sum(axis=0)
    i_means = np.where(pop_counts > 0, R.sum(axis=0) / np.maximum(pop_counts, 1.0), 3.5)
    pop_preds = np.array([i_means[ii] for ii in test_i], dtype=np.float64)
    pop_err = evaluate_rating_predictions(y_true, pop_preds)
    pop_order = np.argsort(pop_counts)[::-1]
    pop_recs: Dict[int, List[int]] = {}
    for u_idx, uid in idx_to_uid.items():
        if uid not in relevant_by_user:
            continue
        seen_set = set(np.where(M[u_idx] > 0)[0].tolist())
        top_cols = [c for c in pop_order if c not in seen_set][:10]
        pop_recs[uid] = [idx_to_iid[int(c)] for c in top_cols]
    pop_rank = evaluate_ranking(pop_recs, relevant_by_user, k=10, total_items=len(iids))
    pop_div = evaluate_diversity(pop_recs, item_cos_for_div, iid_to_idx, k=10)

    # Measure single-query online latency (ms/query): on-the-fly user similarity vs cached sparse item-item matrix
    sample_users = list(range(min(50, len(uids))))
    u_norms = np.maximum(np.linalg.norm(R, axis=1), 1e-12)
    R_norm_u = R / u_norms[:, None]
    t_u = time.perf_counter()
    for u_idx in sample_users:
        sims = np.maximum(R_norm_u @ R_norm_u[u_idx], 0.0)
        sims[u_idx] = 0.0
        top_nb = np.argpartition(sims, -k_opt)[-k_opt:]
        _ = sims[top_nb] @ R[top_nb]
    user_query_ms = ((time.perf_counter() - t_u) * 1000.0) / len(sample_users)

    # Precompute top-k sparse CSR item neighbor matrix for fast O(nnz) online scoring
    sorted_i = np.argsort(np.maximum(i_sim_adj, 0.0), axis=1)[:, ::-1]
    W_cached = np.zeros_like(i_sim_adj)
    top_cols = sorted_i[:, :k_opt]
    rows = np.arange(len(iids))[:, None]
    W_cached[rows, top_cols] = np.maximum(i_sim_adj[rows, top_cols], 0.0)
    W_cached_csr = csr_matrix(W_cached.T)
    R_csr = csr_matrix(R)
    t_i = time.perf_counter()
    for u_idx in sample_users:
        _ = R_csr[u_idx].dot(W_cached_csr)
    item_cached_query_ms = ((time.perf_counter() - t_i) * 1000.0) / len(sample_users)

    return {
        "n_filtered_users": len(uids),
        "n_filtered_items": len(iids),
        "n_train": len(train_df),
        "n_test": len(test_df),
        "k_sweep": k_sweep_records,
        "similarity_comparison": sim_rows,
        "baselines": {
            "Random": {**rand_err, **rand_rank, "Diversity@10": rand_div},
            "Most-Popular": {**pop_err, **pop_rank, "Diversity@10": pop_div},
        },
        "latency": {
            "user_sim_build_ms": round(user_sim_build_ms, 2),
            "item_sim_build_ms": round(item_sim_build_ms, 2),
            "user_knn_query_ms": round(user_query_ms, 3),
            "item_knn_cached_query_ms": round(item_cached_query_ms, 3),
        },
    }


def run_newitem_experiments() -> dict:
    """Run Week 5 K-sweep & baseline comparison on New-Item Cold-Start (rec_newitem.py)."""
    print("[4/4] Running New-Item Cold-Start & Document TF-IDF benchmarks...")
    products, interactions = load_products()
    rng = np.random.default_rng(SEED)
    warm_pids = products.loc[products["is_new_item"] == 0, "product_id"].to_numpy()
    holdout_pids = set(int(x) for x in rng.choice(warm_pids, size=40, replace=False))

    train_inter = interactions[~interactions["product_id"].isin(holdout_pids)].reset_index(drop=True)
    test_inter = interactions[interactions["product_id"].isin(holdout_pids)].reset_index(drop=True)

    rec = NewItemRecommender(cold_threshold=5, k_neighbors=15).fit(products, train_inter)
    all_users = sorted(train_inter["user_id"].astype(int).unique().tolist())

    rel_by_item: Dict[int, List[int]] = {}
    for pid in sorted(holdout_pids):
        pos_u = test_inter.loc[(test_inter["product_id"] == pid) & (test_inter["rating"] >= 3.5), "user_id"].astype(int).tolist()
        if pos_u:
            rel_by_item[pid] = pos_u

    # User similarity matrix based on training interactions for Diversity@10 across target users
    u_count_map = train_inter.groupby("user_id").size().to_dict()
    pop_users = [u for u, _ in sorted(u_count_map.items(), key=lambda x: x[1], reverse=True)][:10]

    # User-user cosine matrix for user-list diversity
    u_to_idx = rec.uid_to_idx
    u_norm = rec.rating_matrix / np.maximum(np.linalg.norm(rec.rating_matrix, axis=1, keepdims=True), 1e-12)
    user_cos_sim = u_norm @ u_norm.T

    sweep_rows = []
    for k in K_SWEEP_VALUES:
        recs_by_item = {
            pid: [r.target_id for r in rec.recommend_users_for_new_item(pid, top_n=10, k=k)]
            for pid in rel_by_item
        }
        rank_m = evaluate_ranking(recs_by_item, rel_by_item, k=10, total_items=len(all_users))
        div_m = evaluate_diversity(recs_by_item, user_cos_sim, u_to_idx, k=10)

        yt, yp = [], []
        for row in test_inter.itertuples(index=False):
            pred, _, _ = rec.predict_user_item_score(int(row.user_id), int(row.product_id), k=k)
            yt.append(float(row.rating))
            yp.append(pred)
        err_m = evaluate_rating_predictions(yt, yp)
        sweep_rows.append(
            {
                "k": k,
                "RMSE": err_m["RMSE"],
                "MAE": err_m["MAE"],
                "Precision@10": rank_m["Precision@10"],
                "Recall@10": rank_m["Recall@10"],
                "NDCG@10": rank_m["NDCG@10"],
                "Coverage@10": rank_m["Coverage@10"],
                "Diversity@10": div_m,
            }
        )

    # Baselines for cold-start item->user
    rand_recs = {
        pid: rng.choice(all_users, size=10, replace=False).tolist()
        for pid in rel_by_item
    }
    pop_recs = {pid: pop_users for pid in rel_by_item}
    yt_base = test_inter["rating"].to_numpy(dtype=np.float64)
    rand_err = evaluate_rating_predictions(yt_base, rng.uniform(1.0, 5.0, size=len(yt_base)))
    pop_err = evaluate_rating_predictions(yt_base, np.full(len(yt_base), float(train_inter["rating"].mean())))

    # Measure Content-KNN online prediction latency
    t_s = time.perf_counter()
    for pid in list(rel_by_item.keys())[:30]:
        _ = rec.recommend_users_for_new_item(pid, top_n=10, k=15)
    cold_query_ms = ((time.perf_counter() - t_s) * 1000.0) / min(30, len(rel_by_item))

    # --- Documents Domain (TF-IDF + Cosine KNN vs TruncatedSVD-100 vs Baselines) ---
    docs_df = pd.read_csv(RAW_DIR / "documents" / "documents_clean.csv")
    doc_inter = pd.read_csv(RAW_DIR / "documents" / "document_interactions_clean.csv")
    d_train, d_test = _train_test_split_per_user(doc_inter, "user_id", test_ratio=0.2, min_test=2, seed=SEED)

    # Build pure-NumPy TF-IDF (unigram + bigram, max_features=5000)
    corpus = (docs_df["title"] + " " + docs_df["category"] + " " + docs_df["tags"] + " " + docs_df["abstract"]).fillna("")
    token_docs = []
    df_freq: Dict[str, int] = {}
    for text in corpus:
        words = [w.strip(".,:;!?()[]{}\"'").lower() for w in str(text).split() if len(w.strip(".,:;!?()[]{}\"'")) >= 2]
        bigrams = [f"{words[i]}_{words[i+1]}" for i in range(len(words) - 1)]
        grams = words + bigrams
        token_docs.append(grams)
        for g in set(grams):
            df_freq[g] = df_freq.get(g, 0) + 1
    top_terms = [t for t, _ in sorted(df_freq.items(), key=lambda kv: (-kv[1], kv[0]))[:5000]]
    term_idx = {t: i for i, t in enumerate(top_terms)}
    n_docs = len(docs_df)
    tf_mat = np.zeros((n_docs, len(top_terms)), dtype=np.float64)
    for r_i, grams in enumerate(token_docs):
        for g in grams:
            if g in term_idx:
                tf_mat[r_i, term_idx[g]] += 1.0
    idf_vec = np.log((1.0 + n_docs) / (1.0 + np.array([df_freq[t] for t in top_terms]))) + 1.0
    tfidf = tf_mat * idf_vec
    doc_sim_full = _cosine_similarity_matrix(tfidf)

    # TruncatedSVD reduction (k=100 components)
    t_svd_start = time.perf_counter()
    u_svd, s_svd, _ = svds(csr_matrix(tfidf), k=100)
    doc_svd_vecs = u_svd * s_svd
    doc_sim_svd = _cosine_similarity_matrix(doc_svd_vecs)
    svd_build_ms = (time.perf_counter() - t_svd_start) * 1000.0

    doc_ids = docs_df["doc_id"].astype(int).tolist()
    did_to_idx = {d: i for i, d in enumerate(doc_ids)}
    idx_to_did = {i: d for i, d in enumerate(doc_ids)}

    doc_rel = {
        int(uid): grp["doc_id"].astype(int).tolist()
        for uid, grp in d_test.groupby("user_id")
    }
    doc_train_by_user: Dict[int, List[Tuple[int, float]]] = {}
    for row in d_train.itertuples(index=False):
        doc_train_by_user.setdefault(int(row.user_id), []).append((int(row.doc_id), float(row.weight)))

    def _eval_doc_sim(sim_mat: np.ndarray) -> Tuple[dict, float, float]:
        recs = {}
        t_q = time.perf_counter()
        for uid in doc_rel:
            hist = doc_train_by_user.get(uid, [])
            seen = {d for d, _ in hist}
            scores = np.zeros(n_docs, dtype=np.float64)
            for did, w in hist:
                scores += w * np.maximum(sim_mat[did_to_idx[did]], 0.0)
            for did in seen:
                scores[did_to_idx[did]] = -np.inf
            top_cols = np.argpartition(scores, -10)[-10:]
            top_cols = top_cols[np.argsort(scores[top_cols])[::-1]]
            recs[uid] = [idx_to_did[int(c)] for c in top_cols]
        q_ms = ((time.perf_counter() - t_q) * 1000.0) / max(len(doc_rel), 1)
        rk = evaluate_ranking(recs, doc_rel, k=10, total_items=n_docs)
        dv = evaluate_diversity(recs, doc_sim_full, did_to_idx, k=10)
        return rk, dv, round(q_ms, 3)

    doc_knn_rk, doc_knn_dv, doc_knn_ms = _eval_doc_sim(doc_sim_full)
    doc_svd_rk, doc_svd_dv, doc_svd_ms = _eval_doc_sim(doc_sim_svd)

    # Implicit Item-CF + TF-IDF Hybrid KNN (log1p(weight) matrix)
    doc_uids = sorted(doc_inter["user_id"].astype(int).unique().tolist())
    doc_umap = {u: i for i, u in enumerate(doc_uids)}
    W_imp = np.zeros((len(doc_uids), n_docs), dtype=np.float64)
    for row in d_train.itertuples(index=False):
        W_imp[doc_umap[int(row.user_id)], did_to_idx[int(row.doc_id)]] += np.log1p(float(row.weight))
    imp_norms = np.maximum(np.linalg.norm(W_imp, axis=0, keepdims=True), 1e-12)
    V_imp = W_imp / imp_norms
    sim_imp = V_imp.T @ V_imp
    np.fill_diagonal(sim_imp, 0.0)
    # Blend 0.85 implicit CF + 0.15 TF-IDF SVD content similarity and keep top-21 neighbors
    sim_doc_hybrid = 0.85 * np.maximum(sim_imp, 0.0) + 0.15 * np.maximum(doc_sim_svd, 0.0)
    np.fill_diagonal(sim_doc_hybrid, 0.0)
    top_d_idx = np.argsort(sim_doc_hybrid, axis=1)[:, ::-1][:, :21]
    W_d_top = np.zeros_like(sim_doc_hybrid)
    d_rows = np.arange(n_docs)[:, None]
    W_d_top[d_rows, top_d_idx] = sim_doc_hybrid[d_rows, top_d_idx]

    doc_hyb_recs = {}
    t_qh = time.perf_counter()
    for uid in doc_rel:
        ui = doc_umap[uid]
        seen = {d for d, _ in doc_train_by_user.get(uid, [])}
        scores = W_imp[ui] @ W_d_top.T
        for did in seen:
            scores[did_to_idx[did]] = -np.inf
        top_cols = np.argpartition(scores, -10)[-10:]
        top_cols = top_cols[np.argsort(scores[top_cols])[::-1]]
        doc_hyb_recs[uid] = [idx_to_did[int(c)] for c in top_cols]
    doc_hyb_ms = round(((time.perf_counter() - t_qh) * 1000.0) / max(len(doc_rel), 1), 3)
    doc_hyb_rk = evaluate_ranking(doc_hyb_recs, doc_rel, k=10, total_items=n_docs)
    doc_hyb_dv = evaluate_diversity(doc_hyb_recs, doc_sim_full, did_to_idx, k=10)

    doc_pop_counts = d_train.groupby("doc_id")["weight"].sum().sort_values(ascending=False).index.astype(int).tolist()
    doc_rand_recs = {
        uid: [
            d for d in rng.choice(
                [x for x in doc_ids if x not in {h[0] for h in doc_train_by_user.get(uid, [])}],
                size=10,
                replace=False,
            )
        ]
        for uid in doc_rel
    }
    doc_pop_recs = {
        uid: [d for d in doc_pop_counts if d not in {h[0] for h in doc_train_by_user.get(uid, [])}][:10]
        for uid in doc_rel
    }

    return {
        "holdout_items": len(rel_by_item),
        "test_interactions": len(test_inter),
        "k_sweep": sweep_rows,
        "cold_query_ms": round(cold_query_ms, 3),
        "baselines": {
            "Random": {
                **rand_err,
                **evaluate_ranking(rand_recs, rel_by_item, k=10, total_items=len(all_users)),
                "Diversity@10": evaluate_diversity(rand_recs, user_cos_sim, u_to_idx, k=10),
            },
            "Most-Popular": {
                **pop_err,
                **evaluate_ranking(pop_recs, rel_by_item, k=10, total_items=len(all_users)),
                "Diversity@10": evaluate_diversity(pop_recs, user_cos_sim, u_to_idx, k=10),
            },
        },
        "documents_domain": {
            "n_docs": n_docs,
            "tfidf_features": len(top_terms),
            "svd_build_ms": round(svd_build_ms, 2),
            "TF-IDF Cosine KNN": {**doc_knn_rk, "Diversity@10": doc_knn_dv, "Query_ms": doc_knn_ms},
            "TF-IDF + SVD(100) KNN": {**doc_svd_rk, "Diversity@10": doc_svd_dv, "Query_ms": doc_svd_ms},
            "Implicit-CF + TF-IDF Hybrid KNN": {**doc_hyb_rk, "Diversity@10": doc_hyb_dv, "Query_ms": doc_hyb_ms},
            "Random": {
                **evaluate_ranking(doc_rand_recs, doc_rel, k=10, total_items=n_docs),
                "Diversity@10": evaluate_diversity(doc_rand_recs, doc_sim_full, did_to_idx, k=10),
            },
            "Most-Popular": {
                **evaluate_ranking(doc_pop_recs, doc_rel, k=10, total_items=n_docs),
                "Diversity@10": evaluate_diversity(doc_pop_recs, doc_sim_full, did_to_idx, k=10),
            },
        },
    }


def save_tables_and_figures(ml_res: dict, ni_res: dict) -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    RES_DIR.mkdir(parents=True, exist_ok=True)

    # --- Save 3 CSV Result Tables ---
    # Table 1: Similarity & User vs Item comparison on MovieLens
    t1_df = pd.DataFrame(ml_res["similarity_comparison"])
    t1_df.to_csv(RES_DIR / "table1_similarity_and_cf_comparison.csv", index=False, encoding="utf-8-sig")

    # Table 2: Baselines vs KNN across all 3 domains
    best_u = max(ml_res["k_sweep"], key=lambda r: r["user_ndcg10"])
    best_i = max(ml_res["k_sweep"], key=lambda r: r["item_ndcg10"])
    best_ni = max(ni_res["k_sweep"], key=lambda r: r["NDCG@10"])
    doc_d = ni_res["documents_domain"]

    t2_rows = [
        {"Domain": "Phim (MovieLens)", "Model": "Random Baseline", **ml_res["baselines"]["Random"]},
        {"Domain": "Phim (MovieLens)", "Model": "Most-Popular Baseline", **ml_res["baselines"]["Most-Popular"]},
        {
            "Domain": "Phim (MovieLens)",
            "Model": f"User-based KNN (Pearson, k={best_u['k']})",
            "RMSE": best_u["user_rmse"],
            "MAE": best_u["user_mae"],
            "Precision@10": best_u["user_p10"],
            "Recall@10": best_u["user_r10"],
            "NDCG@10": best_u["user_ndcg10"],
            "Coverage@10": best_u["user_cov10"],
            "Diversity@10": best_u["user_div10"],
        },
        {
            "Domain": "Phim (MovieLens)",
            "Model": f"Item-based KNN (Adj-Cosine, k={best_i['k']})",
            "RMSE": best_i["item_rmse"],
            "MAE": best_i["item_mae"],
            "Precision@10": best_i["item_p10"],
            "Recall@10": best_i["item_r10"],
            "NDCG@10": best_i["item_ndcg10"],
            "Coverage@10": best_i["item_cov10"],
            "Diversity@10": best_i["item_div10"],
        },
        next(
            {
                "Domain": "Phim (MovieLens)",
                "Model": "Item-based KNN (Cosine, k=21)",
                **{k: v for k, v in r.items() if k not in ("Architecture", "Similarity", "k", "TotalTime_ms")},
            }
            for r in ml_res["similarity_comparison"]
            if r["Architecture"] == "Item-based KNN" and r["Similarity"] == "Cosine"
        ),
        {"Domain": "Hàng mới (Cold-Start)", "Model": "Random Baseline", **ni_res["baselines"]["Random"]},
        {"Domain": "Hàng mới (Cold-Start)", "Model": "Most-Popular Baseline", **ni_res["baselines"]["Most-Popular"]},
        {"Domain": "Hàng mới (Cold-Start)", "Model": f"Content-KNN Hybrid (k={best_ni['k']})", **{k: v for k, v in best_ni.items() if k != "k"}},
        {"Domain": "Tài liệu (Implicit)", "Model": "Random Baseline", "RMSE": "-", "MAE": "-", **doc_d["Random"]},
        {"Domain": "Tài liệu (Implicit)", "Model": "Most-Popular Baseline", "RMSE": "-", "MAE": "-", **doc_d["Most-Popular"]},
        {
            "Domain": "Tài liệu (Implicit)",
            "Model": "TF-IDF Cosine KNN",
            "RMSE": "-",
            "MAE": "-",
            **{k: v for k, v in doc_d["TF-IDF Cosine KNN"].items() if k != "Query_ms"},
        },
        {
            "Domain": "Tài liệu (Implicit)",
            "Model": "TF-IDF + SVD(100) KNN",
            "RMSE": "-",
            "MAE": "-",
            **{k: v for k, v in doc_d["TF-IDF + SVD(100) KNN"].items() if k != "Query_ms"},
        },
        {
            "Domain": "Tài liệu (Implicit)",
            "Model": "Implicit-CF + TF-IDF Hybrid KNN",
            "RMSE": "-",
            "MAE": "-",
            **{k: v for k, v in doc_d["Implicit-CF + TF-IDF Hybrid KNN"].items() if k != "Query_ms"},
        },
    ]
    t2_df = pd.DataFrame(t2_rows)
    t2_df.to_csv(RES_DIR / "table2_baselines_3domains.csv", index=False, encoding="utf-8-sig")

    # Table 3: Selected k-sweep milestones (k=1, 5, 11, 21, 31, 41, 51)
    selected_ks = {1, 5, 11, 15, 21, 31, 41, 51}
    ni_map = {r["k"]: r for r in ni_res["k_sweep"]}
    t3_rows = []
    for r in ml_res["k_sweep"]:
        if r["k"] in selected_ks:
            ni = ni_map[r["k"]]
            t3_rows.append(
                {
                    "k": r["k"],
                    "UserKNN_RMSE": r["user_rmse"],
                    "UserKNN_NDCG@10": r["user_ndcg10"],
                    "ItemKNN_RMSE": r["item_rmse"],
                    "ItemKNN_NDCG@10": r["item_ndcg10"],
                    "NewItem_RMSE": ni["RMSE"],
                    "NewItem_Precision@10": ni["Precision@10"],
                    "NewItem_NDCG@10": ni["NDCG@10"],
                }
            )
    pd.DataFrame(t3_rows).to_csv(RES_DIR / "table3_k_sweep_summary.csv", index=False, encoding="utf-8-sig")

    # Save full JSON
    full_out = {"movielens": ml_res, "newitem_and_docs": ni_res}
    (RES_DIR / "experiment_results.json").write_text(
        json.dumps(full_out, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    # --- Generate 8 Figures (300 DPI) ---
    # Fig 1: Data distribution (MovieLens ratings + Zipf product interactions)
    ratings_raw = pd.read_csv(RAW_DIR / "ml-latest-small" / "ratings.csv")
    prod_inter = pd.read_csv(RAW_DIR / "products" / "product_interactions_clean.csv")
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.3))
    r_counts = ratings_raw["rating"].value_counts().sort_index()
    axes[0].bar([str(x) for x in r_counts.index], r_counts.values, color="#2B6CB0", edgecolor="#1A365D")
    axes[0].set_title("Phân bố điểm rating trên MovieLens ml-latest-small")
    axes[0].set_xlabel("Mức điểm (0.5 – 5.0 sao)")
    axes[0].set_ylabel("Số lượt đánh giá")
    axes[0].grid(axis="y", linestyle="--", alpha=0.45)

    p_pop = prod_inter["product_id"].value_counts().values
    axes[1].plot(np.arange(1, len(p_pop) + 1), p_pop, color="#C05621", linewidth=2.0)
    axes[1].fill_between(np.arange(1, len(p_pop) + 1), p_pop, color="#FBD38D", alpha=0.5)
    axes[1].set_title("Phân phối đuôi dài (Zipf) tương tác Sản phẩm")
    axes[1].set_xlabel("Thứ hạng phổ biến của sản phẩm")
    axes[1].set_ylabel("Số lượng tương tác")
    axes[1].grid(True, linestyle="--", alpha=0.45)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "fig1_data_distributions.png", dpi=300)
    plt.close(fig)

    # Fig 2: K-sweep RMSE & MAE on MovieLens
    ks = [r["k"] for r in ml_res["k_sweep"]]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.3))
    axes[0].plot(ks, [r["user_rmse"] for r in ml_res["k_sweep"]], marker="o", ms=4, label="User-based KNN (Pearson)", color="#2B6CB0")
    axes[0].plot(ks, [r["item_rmse"] for r in ml_res["k_sweep"]], marker="s", ms=4, label="Item-based KNN (Adj-Cosine)", color="#2F855A")
    axes[0].axhline(1.1, color="#C53030", linestyle="--", linewidth=1.2, label="Ngưỡng rủi ro RMSE = 1.1")
    axes[0].set_title("Ảnh hưởng của k đến RMSE (MovieLens)")
    axes[0].set_xlabel("Số láng giềng k")
    axes[0].set_ylabel("RMSE")
    axes[0].legend(fontsize=9)
    axes[0].grid(True, linestyle="--", alpha=0.45)

    axes[1].plot(ks, [r["user_mae"] for r in ml_res["k_sweep"]], marker="o", ms=4, label="User-based KNN (Pearson)", color="#2B6CB0")
    axes[1].plot(ks, [r["item_mae"] for r in ml_res["k_sweep"]], marker="s", ms=4, label="Item-based KNN (Adj-Cosine)", color="#2F855A")
    axes[1].set_title("Ảnh hưởng của k đến MAE (MovieLens)")
    axes[1].set_xlabel("Số láng giềng k")
    axes[1].set_ylabel("MAE")
    axes[1].legend(fontsize=9)
    axes[1].grid(True, linestyle="--", alpha=0.45)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "fig2_k_sweep_rmse_mae.png", dpi=300)
    plt.close(fig)

    # Fig 3: K-sweep Ranking (Precision@10, Recall@10, NDCG@10)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.3))
    axes[0].plot(ks, [r["user_p10"] for r in ml_res["k_sweep"]], marker="o", ms=3.5, label="User-KNN Precision@10", color="#2B6CB0")
    axes[0].plot(ks, [r["item_p10"] for r in ml_res["k_sweep"]], marker="s", ms=3.5, label="Item-KNN Precision@10", color="#2F855A")
    axes[0].plot(ks, [r["user_r10"] for r in ml_res["k_sweep"]], marker="^", ms=3.5, linestyle="--", label="User-KNN Recall@10", color="#6B46C1")
    axes[0].plot(ks, [r["item_r10"] for r in ml_res["k_sweep"]], marker="d", ms=3.5, linestyle="--", label="Item-KNN Recall@10", color="#DD6B20")
    axes[0].set_title("Precision@10 và Recall@10 theo k (MovieLens)")
    axes[0].set_xlabel("Số láng giềng k")
    axes[0].set_ylabel("Giá trị độ đo")
    axes[0].legend(fontsize=8.5)
    axes[0].grid(True, linestyle="--", alpha=0.45)

    axes[1].plot(ks, [r["user_ndcg10"] for r in ml_res["k_sweep"]], marker="o", ms=4, label="User-based KNN (Pearson)", color="#2B6CB0")
    axes[1].plot(ks, [r["item_ndcg10"] for r in ml_res["k_sweep"]], marker="s", ms=4, label="Item-based KNN (Adj-Cosine)", color="#2F855A")
    axes[1].set_title("Chất lượng xếp hạng NDCG@10 theo k (MovieLens)")
    axes[1].set_xlabel("Số láng giềng k")
    axes[1].set_ylabel("NDCG@10")
    axes[1].legend(fontsize=9)
    axes[1].grid(True, linestyle="--", alpha=0.45)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "fig3_k_sweep_ranking.png", dpi=300)
    plt.close(fig)

    # Fig 4: Similarity comparison (3 do do tuong dong + 2 do do khoang cach)
    sims = [name for name, _ in SIMILARITY_METRICS]
    u_rmse = [next(r["RMSE"] for r in ml_res["similarity_comparison"] if r["Architecture"] == "User-based KNN" and r["Similarity"] == s) for s in sims]
    i_rmse = [next(r["RMSE"] for r in ml_res["similarity_comparison"] if r["Architecture"] == "Item-based KNN" and r["Similarity"] == s) for s in sims]
    u_ndcg = [next(r["NDCG@10"] for r in ml_res["similarity_comparison"] if r["Architecture"] == "User-based KNN" and r["Similarity"] == s) for s in sims]
    i_ndcg = [next(r["NDCG@10"] for r in ml_res["similarity_comparison"] if r["Architecture"] == "Item-based KNN" and r["Similarity"] == s) for s in sims]

    x = np.arange(len(sims))
    w = 0.35
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.6))
    b1 = axes[0].bar(x - w / 2, u_rmse, w, label="User-based KNN", color="#3182CE")
    b2 = axes[0].bar(x + w / 2, i_rmse, w, label="Item-based KNN", color="#38A169")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels([n.replace("-", "-\n") for n in sims], fontsize=9)
    axes[0].set_title("So sánh RMSE theo độ đo tương đồng (k = 21)")
    axes[0].set_ylabel("RMSE (càng thấp càng tốt)")
    axes[0].set_ylim(0, max(u_rmse + i_rmse) * 1.28)
    axes[0].legend(fontsize=8.5, loc="upper right", ncol=2)
    axes[0].grid(axis="y", linestyle="--", alpha=0.45)
    for bar in list(b1) + list(b2):
        axes[0].text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.015, f"{bar.get_height():.3f}", ha="center", va="bottom", fontsize=8.5)

    b3 = axes[1].bar(x - w / 2, u_ndcg, w, label="User-based KNN", color="#3182CE")
    b4 = axes[1].bar(x + w / 2, i_ndcg, w, label="Item-based KNN", color="#38A169")
    axes[1].set_xticks(x)
    axes[1].set_xticklabels([n.replace("-", "-\n") for n in sims], fontsize=9)
    axes[1].set_title("So sánh NDCG@10 theo độ đo tương đồng (k = 21)")
    axes[1].set_ylabel("NDCG@10 (càng cao càng tốt)")
    axes[1].set_ylim(0, max(u_ndcg + i_ndcg) * 1.28)
    axes[1].legend(fontsize=8.5, loc="upper right", ncol=2)
    axes[1].grid(axis="y", linestyle="--", alpha=0.45)
    for bar in list(b3) + list(b4):
        axes[1].text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.005, f"{bar.get_height():.3f}", ha="center", va="bottom", fontsize=8.5)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "fig4_similarity_comparison.png", dpi=300)
    plt.close(fig)

    # Fig 5: Baseline Comparison across 3 domains (NDCG@10 & Precision@10)
    domains = ["Phim\n(MovieLens)", "Hàng mới\n(Cold-Start)", "Tài liệu\n(Implicit)"]
    rand_ndcg = [ml_res["baselines"]["Random"]["NDCG@10"], ni_res["baselines"]["Random"]["NDCG@10"], doc_d["Random"]["NDCG@10"]]
    pop_ndcg = [ml_res["baselines"]["Most-Popular"]["NDCG@10"], ni_res["baselines"]["Most-Popular"]["NDCG@10"], doc_d["Most-Popular"]["NDCG@10"]]
    best_ml_ndcg = max(r["NDCG@10"] for r in ml_res["similarity_comparison"])
    knn_ndcg = [best_ml_ndcg, best_ni["NDCG@10"], doc_d["Implicit-CF + TF-IDF Hybrid KNN"]["NDCG@10"]]

    x = np.arange(len(domains))
    w = 0.25
    fig, ax = plt.subplots(figsize=(9.5, 4.6))
    r1 = ax.bar(x - w, rand_ndcg, w, label="Random Baseline", color="#A0AEC0")
    r2 = ax.bar(x, pop_ndcg, w, label="Most-Popular Baseline", color="#DD6B20")
    r3 = ax.bar(x + w, knn_ndcg, w, label="KNN Tối ưu (Item-KNN / Content-Hybrid / Implicit-Hybrid)", color="#2B6CB0")
    ax.set_xticks(x)
    ax.set_xticklabels(domains)
    ax.set_ylabel("NDCG@10")
    ax.set_title("So sánh hiệu năng xếp hạng (NDCG@10) giữa KNN và các Baseline trên 3 bài toán")
    ax.set_ylim(0, max(knn_ndcg + pop_ndcg) * 1.25)
    ax.legend(fontsize=9)
    ax.grid(axis="y", linestyle="--", alpha=0.45)
    for bar in list(r1) + list(r2) + list(r3):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.005, f"{bar.get_height():.3f}", ha="center", va="bottom", fontsize=8.5)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "fig5_baseline_comparison.png", dpi=300)
    plt.close(fig)

    # Fig 6: Coverage@10 vs Diversity@10 Tradeoff
    best_i_cos = next(r for r in ml_res["similarity_comparison"] if r["Architecture"] == "Item-based KNN" and r["Similarity"] == "Cosine")
    models = ["Random", "Most-Popular", f"User-KNN\n(k={best_u['k']})", "Item-KNN\n(Cosine, k=21)", "Hàng mới\n(Content-KNN)", "Tài liệu\n(Hybrid KNN)"]
    covs = [
        ml_res["baselines"]["Random"]["Coverage@10"],
        ml_res["baselines"]["Most-Popular"]["Coverage@10"],
        best_u["user_cov10"],
        best_i_cos["Coverage@10"],
        best_ni["Coverage@10"],
        doc_d["Implicit-CF + TF-IDF Hybrid KNN"]["Coverage@10"],
    ]
    divs = [
        ml_res["baselines"]["Random"]["Diversity@10"],
        ml_res["baselines"]["Most-Popular"]["Diversity@10"],
        best_u["user_div10"],
        best_i_cos["Diversity@10"],
        best_ni["Diversity@10"],
        doc_d["Implicit-CF + TF-IDF Hybrid KNN"]["Diversity@10"],
    ]
    x = np.arange(len(models))
    w = 0.35
    fig, ax = plt.subplots(figsize=(10.5, 4.6))
    b_c = ax.bar(x - w / 2, covs, w, label="Coverage@10 (Độ bao phủ danh mục)", color="#319795")
    b_d = ax.bar(x + w / 2, divs, w, label="Diversity@10 (Độ đa dạng nội danh sách)", color="#805AD5")
    ax.set_xticks(x)
    ax.set_xticklabels(models, fontsize=9)
    ax.set_ylabel("Giá trị (0 – 1)")
    ax.set_title("Đánh giá Độ bao phủ (Coverage@10) và Độ đa dạng (Diversity@10)")
    ax.set_ylim(0, 1.15)
    ax.legend(fontsize=9)
    ax.grid(axis="y", linestyle="--", alpha=0.45)
    for bar in list(b_c) + list(b_d):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.015, f"{bar.get_height():.2f}", ha="center", va="bottom", fontsize=8)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "fig6_coverage_diversity.png", dpi=300)
    plt.close(fig)

    # Fig 7: Cold-Start New Item K-sweep
    ni_ks = [r["k"] for r in ni_res["k_sweep"]]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.3))
    axes[0].plot(ni_ks, [r["Precision@10"] for r in ni_res["k_sweep"]], marker="o", ms=4, label="Content-KNN Precision@10", color="#2B6CB0")
    axes[0].plot(ni_ks, [r["NDCG@10"] for r in ni_res["k_sweep"]], marker="s", ms=4, label="Content-KNN NDCG@10", color="#2F855A")
    axes[0].axhline(ni_res["baselines"]["Random"]["NDCG@10"], color="#718096", linestyle="--", label="Random NDCG@10")
    axes[0].axhline(ni_res["baselines"]["Most-Popular"]["NDCG@10"], color="#DD6B20", linestyle=":", linewidth=1.8, label="Most-Popular NDCG@10")
    axes[0].set_title("Hiệu năng gợi ý khách hàng cho Hàng mới theo k")
    axes[0].set_xlabel("Số sản phẩm cũ láng giềng k")
    axes[0].set_ylabel("Giá trị độ đo")
    axes[0].legend(fontsize=8.5)
    axes[0].grid(True, linestyle="--", alpha=0.45)

    axes[1].plot(ni_ks, [r["RMSE"] for r in ni_res["k_sweep"]], marker="o", ms=4, label="Content-KNN RMSE", color="#C53030")
    axes[1].plot(ni_ks, [r["MAE"] for r in ni_res["k_sweep"]], marker="s", ms=4, label="Content-KNN MAE", color="#D69E2E")
    axes[1].axhline(1.1, color="#718096", linestyle="--", label="Ngưỡng rủi ro RMSE = 1.1")
    axes[1].set_title("Sai số dự đoán trên hàng mới (Cold-Start Holdout)")
    axes[1].set_xlabel("Số sản phẩm láng giềng k")
    axes[1].set_ylabel("Sai số")
    axes[1].legend(fontsize=9)
    axes[1].grid(True, linestyle="--", alpha=0.45)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "fig7_cold_start_k_sweep.png", dpi=300)
    plt.close(fig)

    # Fig 8: Latency Comparison
    lat_labels = [
        "User-KNN\n(MovieLens)",
        "Item-KNN Cached\n(MovieLens)",
        "Content-KNN\n(Hàng mới)",
        "TF-IDF Full\n(Tài liệu)",
        "TF-IDF + SVD(100)\n(Tài liệu)",
    ]
    lat_vals = [
        ml_res["latency"]["user_knn_query_ms"],
        ml_res["latency"]["item_knn_cached_query_ms"],
        ni_res["cold_query_ms"],
        doc_d["TF-IDF Cosine KNN"]["Query_ms"],
        doc_d["TF-IDF + SVD(100) KNN"]["Query_ms"],
    ]
    fig, ax = plt.subplots(figsize=(9.5, 4.3))
    bars = ax.bar(lat_labels, lat_vals, color=["#3182CE", "#2F855A", "#D69E2E", "#805AD5", "#319795"], width=0.52)
    ax.set_ylabel("Thời gian phản hồi trung bình / truy vấn (ms)")
    ax.set_title("So sánh độ trễ suy luận (Latency) giữa các module KNN (mục tiêu < 3.000 ms)")
    ax.set_ylim(0, max(lat_vals) * 1.25)
    ax.grid(axis="y", linestyle="--", alpha=0.45)
    for b in bars:
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + max(lat_vals) * 0.02, f"{b.get_height():.2f} ms", ha="center", va="bottom", fontsize=9)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "fig8_latency_comparison.png", dpi=300)
    plt.close(fig)


def main() -> None:
    ml_res = run_movielens_experiments()
    ni_res = run_newitem_experiments()
    save_tables_and_figures(ml_res, ni_res)
    print("Done! Generated 3 tables in MMT/experiments/results/ and 8 figures in MMT/experiments/figures/.")


if __name__ == "__main__":
    main()
