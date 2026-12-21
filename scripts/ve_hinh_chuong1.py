"""
Vẽ ba hình minh họa cho Chương 1 của quyển báo cáo.

    Hình 1.1  Ý tưởng KNN trong không gian đặc trưng (mục 1.2.1)
    Hình 1.2  Ảnh hưởng của k tới biên quyết định — Bias/Variance (mục 1.2.3)
    Hình 1.3  User-based KNN và Item-based KNN trên ma trận R (mục 1.3.3)

Hình 1.2 chạy đúng thuật toán KNN tự cài đặt bằng numpy (đa số phiếu trên k
láng giềng gần nhất theo khoảng cách Euclidean) chứ không gọi thư viện, để
biên quyết định vẽ ra đúng là biên của thuật toán mà đồ án trình bày.

    python scripts/ve_hinh_chuong1.py
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Circle, FancyArrowPatch, Rectangle  # noqa: E402

MMT_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = MMT_ROOT / "docs" / "figures"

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

INK = "#1f2933"
GRID = "#d7dce2"
C_A = "#2f6fb5"   # lớp A
C_B = "#d4793a"   # lớp B
C_Q = "#1f2933"   # điểm truy vấn
C_RING = "#3f9150"

SEED = 42


# ---------------------------------------------------------------------------
# KNN tự cài đặt — dùng cho Hình 1.2
# ---------------------------------------------------------------------------
def knn_predict(X_train: np.ndarray, y_train: np.ndarray, X_query: np.ndarray, k: int) -> np.ndarray:
    """Phân lớp theo đa số phiếu trên k láng giềng gần nhất (khoảng cách Euclidean)."""
    d2 = ((X_query[:, None, :] - X_train[None, :, :]) ** 2).sum(axis=2)
    k = min(k, X_train.shape[0])
    idx = np.argpartition(d2, k - 1, axis=1)[:, :k]
    votes = y_train[idx]
    return (votes.mean(axis=1) >= 0.5).astype(int)


# ---------------------------------------------------------------------------
# Hình 1.1 — ý tưởng KNN
# ---------------------------------------------------------------------------
def ve_hinh_1_1() -> Path:
    rng = np.random.default_rng(SEED)
    a = rng.normal([3.1, 6.4], [1.05, 0.95], size=(14, 2))
    b = rng.normal([6.6, 3.2], [1.05, 0.95], size=(14, 2))
    q = np.array([5.0, 4.9])

    pts = np.vstack([a, b])
    lab = np.array([0] * len(a) + [1] * len(b))
    d = np.linalg.norm(pts - q, axis=1)
    order = np.argsort(d)[:5]
    r = d[order].max() * 1.06

    fig, ax = plt.subplots(figsize=(7.2, 5.0))
    ax.add_patch(Circle(q, r, fill=True, facecolor="#eef7f0", edgecolor=C_RING,
                        lw=1.6, ls="--", zorder=1))

    for i in order:
        ax.plot([q[0], pts[i, 0]], [q[1], pts[i, 1]], color=C_RING, lw=1.0,
                alpha=0.75, zorder=2)

    ax.scatter(a[:, 0], a[:, 1], s=74, c=C_A, marker="o", edgecolor="white",
               lw=1.1, zorder=3, label="Lớp A (đã biết nhãn)")
    ax.scatter(b[:, 0], b[:, 1], s=74, c=C_B, marker="s", edgecolor="white",
               lw=1.1, zorder=3, label="Lớp B (đã biết nhãn)")
    ax.scatter([q[0]], [q[1]], s=190, c=C_Q, marker="*", edgecolor="white",
               lw=1.2, zorder=5, label="Điểm truy vấn $x_q$")

    n_a = int((lab[order] == 0).sum())
    n_b = int((lab[order] == 1).sum())
    ax.annotate(
        f"k = 5 láng giềng gần nhất\n{n_a} phiếu lớp A — {n_b} phiếu lớp B\n→ gán nhãn lớp "
        + ("A" if n_a > n_b else "B"),
        xy=(q[0] + r * 0.72, q[1] + r * 0.72), xytext=(7.4, 7.3),
        fontsize=10, color=INK, ha="left", va="center",
        bbox=dict(boxstyle="round,pad=0.45", facecolor="#ffffff", edgecolor=GRID),
        arrowprops=dict(arrowstyle="-", color=GRID, lw=1.2),
    )

    ax.set_xlabel("Đặc trưng $x_1$")
    ax.set_ylabel("Đặc trưng $x_2$")
    ax.set_title("Ý tưởng KNN: nhãn của điểm truy vấn do k điểm gần nó nhất quyết định",
                 fontsize=11.5)
    ax.set_xlim(0.2, 10.6)
    ax.set_ylim(0.6, 9.2)
    ax.set_aspect("equal", adjustable="box")
    ax.grid(True, color=GRID, lw=0.6, alpha=0.7)
    ax.set_axisbelow(True)
    for s in ax.spines.values():
        s.set_color(GRID)
    ax.legend(loc="lower left", frameon=True, framealpha=0.95, fontsize=9.5)

    out = OUT_DIR / "fig_c1_01_y_tuong_knn.png"
    fig.tight_layout()
    fig.savefig(out, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out


# ---------------------------------------------------------------------------
# Hình 1.2 — ảnh hưởng của k
# ---------------------------------------------------------------------------
def ve_hinh_1_2() -> Path:
    rng = np.random.default_rng(SEED)
    n = 90
    a = rng.normal([3.4, 6.2], [1.25, 1.15], size=(n, 2))
    b = rng.normal([6.4, 3.6], [1.25, 1.15], size=(n, 2))
    X = np.vstack([a, b])
    y = np.array([0] * n + [1] * n)
    # Trộn nhiễu: đổi nhãn 8% số điểm để thấy rõ hiện tượng quá khớp ở k = 1.
    flip = rng.choice(len(y), size=int(0.08 * len(y)), replace=False)
    y[flip] = 1 - y[flip]

    gx, gy = np.meshgrid(np.linspace(0, 10, 260), np.linspace(0, 10, 260))
    grid = np.c_[gx.ravel(), gy.ravel()]

    ks = [(1, "k = 1 — quá khớp (variance cao)"),
          (15, "k = 15 — cân bằng"),
          (90, "k = 90 — chưa khớp (bias cao)")]

    fig, axes = plt.subplots(1, 3, figsize=(13.2, 4.5))
    for ax, (k, title) in zip(axes, ks):
        zz = knn_predict(X, y, grid, k).reshape(gx.shape)
        ax.contourf(gx, gy, zz, levels=[-0.5, 0.5, 1.5],
                    colors=["#e3edf8", "#fbeee3"], alpha=0.95)
        ax.contour(gx, gy, zz, levels=[0.5], colors=[INK], linewidths=1.3)
        ax.scatter(X[y == 0, 0], X[y == 0, 1], s=22, c=C_A, marker="o",
                   edgecolor="white", lw=0.5, zorder=3)
        ax.scatter(X[y == 1, 0], X[y == 1, 1], s=22, c=C_B, marker="s",
                   edgecolor="white", lw=0.5, zorder=3)
        ax.set_title(title, fontsize=11)
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 10)
        ax.set_xlabel("Đặc trưng $x_1$")
        ax.set_xticks([]), ax.set_yticks([])
        for s in ax.spines.values():
            s.set_color(GRID)
    axes[0].set_ylabel("Đặc trưng $x_2$")

    handles = [
        Line2D([], [], marker="o", ls="", color=C_A, label="Lớp A", markersize=7),
        Line2D([], [], marker="s", ls="", color=C_B, label="Lớp B", markersize=7),
        Line2D([], [], color=INK, lw=1.4, label="Biên quyết định"),
    ]
    fig.legend(handles=handles, loc="lower center", ncol=3, frameon=False,
               fontsize=10, bbox_to_anchor=(0.5, -0.03))
    fig.suptitle("Tham số k điều tiết cân bằng Bias – Variance của biên quyết định",
                 fontsize=12.5, fontweight="bold")

    out = OUT_DIR / "fig_c1_02_anh_huong_k.png"
    fig.tight_layout(rect=(0, 0.02, 1, 0.95))
    fig.savefig(out, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out


# ---------------------------------------------------------------------------
# Hình 1.3 — User-based vs Item-based
# ---------------------------------------------------------------------------
def ve_hinh_1_3() -> Path:
    R = [
        [5, 3, 4, 0, 0],
        [5, 3, 4, 2, 5],
        [1, 5, 2, 4, 2],
        [4, 2, 3, 0, 4],
        [2, 4, 1, 5, 1],
    ]
    users = ["U1", "U2", "U3", "U4", "U5"]
    items = ["M1", "M2", "M3", "M4", "M5"]
    target = (0, 4)  # U1 × M5

    def ve_bang(ax, kieu):
        ax.set_xlim(-1.15, 5.15)
        ax.set_ylim(-0.85, 6.35)
        ax.invert_yaxis()
        ax.axis("off")

        for j, it in enumerate(items):
            ax.text(j + 0.5, -0.32, it, ha="center", va="center",
                    fontsize=10, fontweight="bold", color=INK)
        for i, u in enumerate(users):
            ax.text(-0.22, i + 0.5, u, ha="right", va="center",
                    fontsize=10, fontweight="bold", color=INK)

        if kieu == "user":
            ax.add_patch(Rectangle((-0.02, 1.0), 5.04, 1.0, facecolor="#e3edf8",
                                   edgecolor=C_A, lw=2.0, zorder=1))
            ax.add_patch(Rectangle((-0.02, 3.0), 5.04, 1.0, facecolor="#e3edf8",
                                   edgecolor=C_A, lw=2.0, zorder=1))
        else:
            for j in (0, 2):
                ax.add_patch(Rectangle((j, -0.02), 1.0, 5.04, facecolor="#fbeee3",
                                       edgecolor=C_B, lw=2.0, zorder=1))

        for i in range(5):
            for j in range(5):
                v = R[i][j]
                if (i, j) == target:
                    ax.add_patch(Rectangle((j, i), 1.0, 1.0, facecolor="#e9f4ec",
                                           edgecolor=C_RING, lw=2.4, zorder=3))
                    ax.text(j + 0.5, i + 0.5, "?", ha="center", va="center",
                            fontsize=14, fontweight="bold", color=C_RING, zorder=4)
                    continue
                ax.add_patch(Rectangle((j, i), 1.0, 1.0, facecolor="none",
                                       edgecolor=GRID, lw=0.9, zorder=2))
                ax.text(j + 0.5, i + 0.5, "–" if v == 0 else str(v),
                        ha="center", va="center", fontsize=11,
                        color="#9aa5b1" if v == 0 else INK, zorder=4)

    fig, axes = plt.subplots(1, 2, figsize=(11.6, 4.6))

    ve_bang(axes[0], "user")
    axes[0].set_title("a) User-based KNN — tìm k NGƯỜI DÙNG giống U1", fontsize=11)
    axes[0].text(2.5, 5.75,
                 "U2 và U4 chấm điểm giống U1 trên {M1, M2, M3}\n"
                 "→ lấy điểm họ đã chấm cho M5 để dự đoán",
                 ha="center", va="center", fontsize=9.6, color=INK,
                 bbox=dict(boxstyle="round,pad=0.4", facecolor="#f4f8fc",
                           edgecolor=C_A, lw=1.0))

    ve_bang(axes[1], "item")
    axes[1].set_title("b) Item-based KNN — tìm k PHIM giống M5", fontsize=11)
    axes[1].text(2.5, 5.75,
                 "M1 và M3 có cột đánh giá giống cột M5\n"
                 "→ lấy điểm U1 đã chấm cho M1, M3 để dự đoán",
                 ha="center", va="center", fontsize=9.6, color=INK,
                 bbox=dict(boxstyle="round,pad=0.4", facecolor="#fdf5ee",
                           edgecolor=C_B, lw=1.0))

    fig.suptitle("Hai hướng khai thác cùng một ma trận đánh giá R (5 người dùng × 5 phim)",
                 fontsize=12.5, fontweight="bold")
    out = OUT_DIR / "fig_c1_03_user_vs_item_cf.png"
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(out, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out


# ---------------------------------------------------------------------------
# Hình 2.6 — cắt lại đúng MỘT thẻ kết quả từ ảnh chụp tab phim
# ---------------------------------------------------------------------------
def cat_lai_hinh_2_6() -> Path:
    from PIL import Image

    src = OUT_DIR / "fig_ui_01_tab_phim.png"
    im = Image.open(src)
    # Thẻ #1 trong ảnh 1223x898: từ (52, 508) đến (410, 846).
    card = im.crop((46, 502, 416, 852))
    out = OUT_DIR / "fig_ui_04_the_ket_qua.png"
    card.save(out, "PNG", optimize=True)
    return out


if __name__ == "__main__":
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for f in (ve_hinh_1_1, ve_hinh_1_2, ve_hinh_1_3, cat_lai_hinh_2_6):
        p = f()
        print(f"  [ok] {p.relative_to(MMT_ROOT)}")
