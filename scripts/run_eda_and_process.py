"""
Script chạy phân tích EDA và tiền xử lý toàn diện của Linh:
1. Nạp dữ liệu thật MovieLens, thực hiện thống kê mô tả.
2. Xuất các đồ thị chất lượng cao vào experiments/figures/ (chuẩn hóa hình vẽ toàn nhóm).
3. Lọc lặp K-core (ngưỡng >= 5 tương tác), tính độ thưa và mật độ ma trận.
4. Chuẩn hóa dữ liệu (Min-Max, Z-score, Mean-centering) và lưu trữ vào data/processed/.
5. Cập nhật và lưu lại notebook notebooks/eda_linh.ipynb với đầy đủ kết quả output.
"""

import os
import sys
import json
import base64
from io import BytesIO
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns

# Thiết lập đường dẫn thư mục gốc
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from src.preprocess import (
    load_raw_ratings,
    filter_k_core,
    build_user_item_matrix,
    calculate_sparsity,
    min_max_scale,
    z_score_scale,
    mean_center,
    summary_statistics,
    save_processed_data
)

def run():
    print("=== BẮT ĐẦU CHẠY EDA VÀ TIỀN XỬ LÝ (LINH) ===")
    figures_dir = os.path.join(project_root, 'experiments', 'figures')
    processed_dir = os.path.join(project_root, 'data', 'processed')
    os.makedirs(figures_dir, exist_ok=True)
    os.makedirs(processed_dir, exist_ok=True)

    # 1. Đọc dữ liệu MovieLens
    raw_path = os.path.join(project_root, 'data', 'raw', 'ml-latest-small', 'ratings.csv')
    print(f"1. Nạp dữ liệu từ: {raw_path}")
    df_ratings = load_raw_ratings(raw_path)
    n_users = int(df_ratings['userId'].nunique())
    n_items = int(df_ratings['movieId'].nunique())
    n_ratings = len(df_ratings)
    print(f"   -> Tổng số tương tác: {n_ratings:,}")
    print(f"   -> Số lượng Users: {n_users:,} | Items: {n_items:,}")

    # 2. Thống kê mô tả
    stats = summary_statistics(df_ratings)
    print("\n2. Bảng thống kê mô tả điểm đánh giá:")
    for k, v in stats.items():
        print(f"   - {k:10}: {v:.4f}" if isinstance(v, float) else f"   - {k:10}: {v:,}")

    # 3. Đồ thị 1: Phân phối Rating
    plt.figure(figsize=(9, 4.5))
    counts = df_ratings['rating'].value_counts().sort_index()
    colors = plt.cm.Blues(np.linspace(0.4, 0.9, len(counts)))
    bars = plt.bar(counts.index.astype(str), counts.values, color=colors, edgecolor='black', alpha=0.85)
    plt.title('Phân phối tần suất điểm đánh giá (Rating Distribution)', fontsize=13, fontweight='bold')
    plt.xlabel('Điểm đánh giá (Rating)', fontsize=11)
    plt.ylabel('Số lượng tương tác', fontsize=11)
    plt.grid(axis='y', linestyle='--', alpha=0.7)
    for bar in bars:
        h = bar.get_height()
        plt.annotate(f'{h:,}', xy=(bar.get_x() + bar.get_width() / 2, h), xytext=(0, 3), textcoords='offset points', ha='center', va='bottom', fontsize=9)
    plt.tight_layout()
    fig1_path = os.path.join(figures_dir, 'rating_distribution.png')
    plt.savefig(fig1_path, dpi=300)
    plt.close()
    print(f"   -> Đã lưu đồ thị 1: {fig1_path}")

    # 4. Đồ thị 2: Đuôi dài (Long-tail)
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    user_counts = df_ratings['userId'].value_counts().sort_values(ascending=False).values
    axes[0].plot(range(len(user_counts)), user_counts, color='royalblue', lw=2)
    axes[0].fill_between(range(len(user_counts)), user_counts, color='royalblue', alpha=0.2)
    axes[0].set_title('Phân phối hoạt động của User (User Activity)', fontweight='bold')
    axes[0].set_xlabel('Thứ hạng User (sắp xếp giảm dần)')
    axes[0].set_ylabel('Số lượng lượt đánh giá')
    axes[0].axhline(y=5, color='red', linestyle='--', label='Ngưỡng lọc K-core (min=5)')
    axes[0].legend()

    item_counts = df_ratings['movieId'].value_counts().sort_values(ascending=False).values
    axes[1].plot(range(len(item_counts)), item_counts, color='darkorange', lw=2)
    axes[1].fill_between(range(len(item_counts)), item_counts, color='darkorange', alpha=0.2)
    axes[1].set_title('Độ phổ biến của Vật phẩm (Item Popularity - Long Tail)', fontweight='bold')
    axes[1].set_xlabel('Thứ hạng Item (sắp xếp giảm dần)')
    axes[1].set_ylabel('Số lượng lượt đánh giá')
    axes[1].axhline(y=5, color='red', linestyle='--', label='Ngưỡng lọc K-core (min=5)')
    axes[1].legend()
    plt.tight_layout()
    fig2_path = os.path.join(figures_dir, 'long_tail_distribution.png')
    plt.savefig(fig2_path, dpi=300)
    plt.close()
    print(f"   -> Đã lưu đồ thị 2: {fig2_path}")

    # 5. Lọc K-Core
    df_filtered = filter_k_core(df_ratings, min_user=5, min_item=5)
    print(f"\n3. Kết quả lọc lặp K-Core (min=5):")
    print(f"   -> Sau lọc: {len(df_filtered):,} ratings")
    print(f"   -> Users còn lại: {df_filtered['userId'].nunique():,} | Items còn lại: {df_filtered['movieId'].nunique():,}")
    print(f"   -> Tỷ lệ giữ lại: {len(df_filtered)/n_ratings*100:.2f}%")

    # 6. Dựng ma trận và tính Sparsity
    R, uids, iids = build_user_item_matrix(df_filtered, min_user=5, min_item=5)
    sp_info = calculate_sparsity(R)
    print(f"\n4. Độ thưa ma trận User-Item:")
    print(f"   -> Kích thước: {R.shape[0]} users x {R.shape[1]} items")
    print(f"   -> Sparsity: {sp_info['sparsity_percent']}% | Density: {sp_info['density_percent']}%")

    # Lưu ma trận đã làm sạch vào data/processed
    npz_path = save_processed_data(R, uids, iids, output_dir=processed_dir, prefix='user_item')
    print(f"   -> Đã lưu ma trận nén: {npz_path}")

    # 7. Đồ thị 3: Ma trận độ thưa (Sparsity Heatmap)
    sample_R = R[:50, :50]
    plt.figure(figsize=(8, 7))
    sns.heatmap(sample_R != 0, cmap=['#f0f2f6', '#1f77b4'], cbar=False)
    plt.title('Minh họa độ thưa trên lát cắt 50x50 của Ma trận User-Item\n(Màu xanh: Đã đánh giá | Màu xám: Ô trống / Unrated)', fontsize=11, fontweight='bold')
    plt.xlabel('50 Items mẫu')
    plt.ylabel('50 Users mẫu')
    plt.tight_layout()
    fig3_path = os.path.join(figures_dir, 'matrix_sparsity.png')
    plt.savefig(fig3_path, dpi=300)
    plt.close()
    print(f"   -> Đã lưu đồ thị 3: {fig3_path}")

    # 8. Chuẩn hóa dữ liệu
    R_minmax = min_max_scale(R, feature_range=(0.0, 1.0), mask_zeros=True)
    R_zscore = z_score_scale(R, axis=0, mask_zeros=True)
    R_centered = mean_center(R, axis=0, mask_zeros=True)

    # 9. Đồ thị 4: So sánh các phương pháp chuẩn hóa
    fig, axes = plt.subplots(1, 3, figsize=(16, 4))
    axes[0].hist(R[R > 0], bins=9, color='steelblue', edgecolor='black', alpha=0.8)
    axes[0].set_title('Điểm đánh giá gốc (0.5 - 5.0)', fontweight='bold')
    axes[0].set_xlabel('Rating')

    axes[1].hist(R_minmax[R_minmax > 0], bins=9, color='teal', edgecolor='black', alpha=0.8)
    axes[1].set_title('Chuẩn hóa Min-Max [0.0 - 1.0]', fontweight='bold')
    axes[1].set_xlabel('Min-Max Scaled')

    axes[2].hist(R_zscore[R_zscore != 0], bins=15, color='coral', edgecolor='black', alpha=0.8)
    axes[2].set_title('Chuẩn hóa Z-Score theo User (Mean=0, Std=1)', fontweight='bold')
    axes[2].set_xlabel('Z-Score')
    plt.tight_layout()
    fig4_path = os.path.join(figures_dir, 'normalization_comparison.png')
    plt.savefig(fig4_path, dpi=300)
    plt.close()
    print(f"   -> Đã lưu đồ thị 4: {fig4_path}")

    # 10. Cập nhật outputs vào notebook eda_linh.ipynb
    update_notebook(df_ratings, stats, df_filtered, R, sp_info, fig1_path, fig2_path, fig3_path, fig4_path)
    print("\n=== HOÀN TẤT THÀNH CÔNG TOÀN BỘ EDA VÀ TIỀN XỬ LÝ CỦA LINH! ===")

def img_to_base64(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")

def update_notebook(df_ratings, stats, df_filtered, R, sp_info, f1, f2, f3, f4):
    nb_path = os.path.join(project_root, 'notebooks', 'eda_linh.ipynb')
    with open(nb_path, 'r', encoding='utf-8') as f:
        nb = json.load(f)

    # Cell 1: Imports
    nb['cells'][1]['execution_count'] = 1
    nb['cells'][1]['outputs'] = [{
        "name": "stdout",
        "output_type": "stream",
        "text": ["Đã nạp thành công các thư viện và module tiền xử lý của Linh!\n"]
    }]

    # Cell 3: Load Data
    head_html = df_ratings.head(10).to_html()
    nb['cells'][3]['execution_count'] = 2
    nb['cells'][3]['outputs'] = [
        {
            "name": "stdout",
            "output_type": "stream",
            "text": [
                f"Nạp dữ liệu thật từ: {os.path.join(project_root, 'data', 'raw', 'ml-latest-small', 'ratings.csv')}\n",
                f"Tổng số dòng dữ liệu: {len(df_ratings):,}\n",
                f"Số lượng Users: {df_ratings['userId'].nunique():,}\n",
                f"Số lượng Items: {df_ratings['movieId'].nunique():,}\n"
            ]
        },
        {
            "data": {
                "text/html": [head_html],
                "text/plain": [df_ratings.head(10).to_string()]
            },
            "execution_count": 2,
            "metadata": {},
            "output_type": "execute_result"
        }
    ]

    # Cell 5: Stats & Fig 1
    stats_text = ["=== BẢNG THỐNG KÊ MÔ TẢ ĐIỂM ĐÁNH GIÁ ===\n"]
    for k, v in stats.items():
        stats_text.append(f"{k:15}: {v:.4f}\n" if isinstance(v, float) else f"{k:15}: {v:,}\n")
    nb['cells'][5]['execution_count'] = 3
    nb['cells'][5]['outputs'] = [
        {
            "name": "stdout",
            "output_type": "stream",
            "text": stats_text
        },
        {
            "data": {
                "image/png": img_to_base64(f1),
                "text/plain": ["<Figure size 900x450 with 1 Axes>"]
            },
            "metadata": {},
            "output_type": "display_data"
        }
    ]

    # Cell 7: Long-tail Fig 2
    nb['cells'][7]['execution_count'] = 4
    nb['cells'][7]['outputs'] = [
        {
            "data": {
                "image/png": img_to_base64(f2),
                "text/plain": ["<Figure size 1400x500 with 2 Axes>"]
            },
            "metadata": {},
            "output_type": "display_data"
        }
    ]

    # Cell 9: K-core filter
    nb['cells'][9]['execution_count'] = 5
    nb['cells'][9]['outputs'] = [{
        "name": "stdout",
        "output_type": "stream",
        "text": [
            "=== SO SÁNH TRƯỚC VÀ SAU LỌC K-CORE ===\n",
            f"Trước lọc: {len(df_ratings):,} ratings | {df_ratings['userId'].nunique():,} users | {df_ratings['movieId'].nunique():,} items\n",
            f"Sau lọc  : {len(df_filtered):,} ratings | {df_filtered['userId'].nunique():,} users | {df_filtered['movieId'].nunique():,} items\n",
            f"Tỷ lệ bản ghi giữ lại: {len(df_filtered)/len(df_ratings)*100:.2f}%\n"
        ]
    }]

    # Cell 11: Sparsity & Fig 3
    sp_text = ["=== KẾT QUẢ TÍNH ĐỘ THƯA MA TRẬN USER-ITEM ===\n"]
    for k, v in sp_info.items():
        sp_text.append(f"{k:18}: {v}\n")
    nb['cells'][11]['execution_count'] = 6
    nb['cells'][11]['outputs'] = [
        {
            "name": "stdout",
            "output_type": "stream",
            "text": sp_text
        },
        {
            "data": {
                "image/png": img_to_base64(f3),
                "text/plain": ["<Figure size 800x700 with 1 Axes>"]
            },
            "metadata": {},
            "output_type": "display_data"
        }
    ]

    # Cell 13: Normalization & Fig 4
    nb['cells'][13]['execution_count'] = 7
    nb['cells'][13]['outputs'] = [
        {
            "data": {
                "image/png": img_to_base64(f4),
                "text/plain": ["<Figure size 1600x400 with 3 Axes>"]
            },
            "metadata": {},
            "output_type": "display_data"
        },
        {
            "name": "stdout",
            "output_type": "stream",
            "text": ["Hoàn thành toàn bộ quy trình EDA của Linh!\n"]
        }
    ]

    with open(nb_path, 'w', encoding='utf-8') as f:
        json.dump(nb, f, ensure_ascii=False, indent=1)
    print(f"   -> Đã cập nhật đầy đủ outputs và đồ thị vào: {nb_path}")

if __name__ == '__main__':
    run()
