"""
Vẽ hai sơ đồ của Chương 2 thành ảnh.

Chủ sở hữu: Hoàng

Trước đây hai sơ đồ này vẽ bằng ký tự (ASCII art) trong khối font Consolas.
Cách đó vi phạm quy định "font Times New Roman" của giảng viên, mà lại không
đổi font được: ASCII art chỉ thẳng hàng khi mọi ký tự rộng bằng nhau, đổi
sang Times New Roman là khung vỡ hết. Nên vẽ lại thành ảnh thật.

Sinh ra:
    docs/figures/fig_kientruc_client_server.png   — mục 2.1.2
    docs/figures/fig_erd_csdl.png                 — mục 2.1.3

Chạy:
    python scripts/ve_so_do.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")

import matplotlib.patheffects as pe  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

MMT_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = MMT_ROOT / "docs" / "figures"

# DejaVu Sans là font mặc định của matplotlib và có đủ dấu tiếng Việt.
plt.rcParams["font.family"] = "DejaVu Sans"

# Bảng màu nhạt, in đen trắng vẫn phân biệt được bằng độ đậm viền
INK = "#1f2933"
LINE = "#52606d"
BOX_CLIENT = "#eef2ff"
BOX_SERVER = "#f7f8fa"
BOX_ENGINE = "#e6f4ea"
BOX_DB = "#fdf1e3"
BOX_ENTITY = "#eef2ff"
BOX_LINK = "#e6f4ea"
BOX_LOG = "#f3f0fa"


def _box(ax, x, y, w, h, title, lines=(), fill="#ffffff", title_size=11,
         body_size=9, bold_title=True, radius=0.02):
    """
    Hộp bo góc + tiêu đề in đậm + các dòng mô tả bên dưới.

    Vị trí chữ tính theo CHIỀU CAO THẬT của hộp chứ không dùng khoảng cách
    cố định: hộp thấp mà khoảng cách cố định thì dòng cuối tụt ra ngoài viền.
    """
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f"round,pad=0,rounding_size={radius}",
        linewidth=1.3, edgecolor=LINE, facecolor=fill, zorder=2,
    ))
    cx = x + w / 2
    if not lines:
        ax.text(cx, y + h / 2, title, ha="center", va="center",
                fontsize=title_size, color=INK,
                fontweight="bold" if bold_title else "normal", zorder=3)
        return

    # chia đều chiều cao cho (1 tiêu đề + n dòng), mỗi phần canh giữa phần đó
    n = len(lines) + 1
    slot = h / n
    for i, text in enumerate([title] + list(lines)):
        cy = y + h - slot * (i + 0.5)
        ax.text(cx, cy, text, ha="center", va="center",
                fontsize=title_size if i == 0 else body_size, color=INK,
                fontweight="bold" if (i == 0 and bold_title) else "normal",
                zorder=3)


def _arrow(ax, p1, p2, text="", rad=0.0, text_dy=0.022, size=9, style="-|>"):
    ax.add_patch(FancyArrowPatch(
        p1, p2, arrowstyle=style, mutation_scale=13,
        linewidth=1.3, color=LINE,
        connectionstyle=f"arc3,rad={rad}", zorder=4,
    ))
    if text:
        mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
        ax.text(mx, my + text_dy, text, ha="center",
                va="bottom" if text_dy >= 0 else "top",
                fontsize=size, color=INK, zorder=6,
                path_effects=[pe.withStroke(linewidth=4, foreground="white")])


def _canvas(w_in, h_in):
    fig, ax = plt.subplots(figsize=(w_in, h_in))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    fig.subplots_adjust(left=0, right=1, top=1, bottom=0)
    return fig, ax


# ==========================================================================
def ve_kien_truc() -> Path:
    """Sơ đồ kiến trúc client – server ba lớp (mục 2.1.2)."""
    fig, ax = _canvas(9.6, 5.0)

    # --- lớp client ---
    _box(ax, 0.015, 0.42, 0.25, 0.24, "CLIENT",
         ["Giao diện web (HTML/JS)", "3 tab: phim · tài liệu · hàng mới"],
         fill=BOX_CLIENT, title_size=12)

    # --- khung server ---
    ax.add_patch(FancyBboxPatch(
        (0.45, 0.06), 0.53, 0.88,
        boxstyle="round,pad=0,rounding_size=0.02",
        linewidth=1.5, edgecolor=LINE, facecolor=BOX_SERVER, zorder=1,
    ))
    ax.text(0.715, 0.905, "SERVER — FastAPI (api/main.py)", ha="center",
            va="center", fontsize=12, fontweight="bold", color=INK, zorder=3)

    _box(ax, 0.485, 0.55, 0.46, 0.26, "Bộ máy gợi ý (nhân KNN dùng chung)",
         ["rec_movie · rec_document · rec_newitem",
          "similarity.py · knn_core.py"],
         fill=BOX_ENGINE, title_size=10.5)

    # Tên bảng phải ghi ĐÚNG như docs/schema.sql (8 bảng), vì Hình ERD ở mục
    # 2.1.3 và Bảng danh sách bảng cùng dùng đúng những tên đó. Bản vẽ cũ ghi
    # "ratings" và "interactions" — hai tên không tồn tại trong lược đồ — nên
    # người đọc đối chiếu hai hình sẽ thấy hai lược đồ khác nhau.
    _box(ax, 0.485, 0.13, 0.46, 0.27, "Cơ sở dữ liệu SQLite — 8 bảng (src/db.py)",
         ["users · movies · movie_ratings",
          "products · product_interactions",
          "documents · document_interactions",
          "recommendation_logs"],
         fill=BOX_DB, title_size=10.5, body_size=8.6)

    _arrow(ax, (0.715, 0.55), (0.715, 0.405), "")
    ax.text(0.728, 0.477, "đọc lịch sử · ghi nhật ký", ha="left", va="center",
            fontsize=8.5, color=INK, zorder=5)

    # --- hai chiều trao đổi ---
    _arrow(ax, (0.272, 0.605), (0.442, 0.605),
           "HTTP / JSON (REST)", size=9, text_dy=0.026)
    _arrow(ax, (0.442, 0.475), (0.272, 0.475),
           "danh sách top-N + lý do", size=9, text_dy=-0.026)

    # --- chú thích cache ---
    ax.text(0.141, 0.265,
            "Ma trận tương đồng\ntính sẵn một lần\nlúc server khởi động\n(~0,3 giây)",
            ha="center", va="center", fontsize=9, color=INK, style="italic",
            bbox=dict(boxstyle="round,pad=0.45", facecolor="#ffffff",
                      edgecolor=LINE, linewidth=0.9, linestyle="--"))

    out = OUT_DIR / "fig_kientruc_client_server.png"
    fig.savefig(out, dpi=220, facecolor="white", bbox_inches="tight",
                pad_inches=0.12)
    plt.close(fig)
    return out


# ==========================================================================
def ve_erd() -> Path:
    """Sơ đồ quan hệ thực thể của lược đồ SQLite (mục 2.1.3)."""
    fig, ax = _canvas(10.4, 6.8)

    # --- bảng users ở trên cùng ---
    _box(ax, 0.32, 0.80, 0.36, 0.19, "users",
         ["user_id (PK) · external_id · domain",
          "UNIQUE (domain, external_id)"],
         fill=BOX_ENTITY, title_size=11.5, body_size=8.6)

    cols = [
        (0.015, "movie_ratings",
         ["user_id (FK) · movie_id (FK)", "rating 0.5 – 5.0",
          "UNIQUE (user, movie)"],
         "movies", ["movie_id (PK)", "title · genres"]),
        (0.350, "product_interactions",
         ["user_id (FK) · product_id (FK)", "rating 1.0 – 5.0",
          "UNIQUE (user, product)"],
         "products", ["product_id (PK)", "category · brand · price"]),
        (0.685, "document_interactions",
         ["user_id (FK) · doc_id (FK)", "weight > 0",
          "nhiều dòng cho một cặp"],
         "documents", ["doc_id (PK)", "title · abstract · tags"]),
    ]

    W = 0.30
    for x, link_name, link_lines, ent_name, ent_lines in cols:
        _box(ax, x, 0.44, W, 0.25, link_name, link_lines,
             fill=BOX_LINK, title_size=10.5, body_size=8.2)
        _box(ax, x + 0.03, 0.15, W - 0.06, 0.19, ent_name, ent_lines,
             fill=BOX_ENTITY, title_size=10.5, body_size=8.2)

        cx = x + W / 2
        _arrow(ax, (0.5, 0.80), (cx, 0.69), "", style="-")
        ax.text(cx + 0.013, 0.742, "1..n", ha="left", va="center",
                fontsize=8.5, color=INK, zorder=6,
                path_effects=[pe.withStroke(linewidth=4, foreground="white")])
        _arrow(ax, (cx, 0.44), (cx, 0.34), "", style="-")
        ax.text(cx + 0.013, 0.39, "n..1", ha="left", va="center",
                fontsize=8.5, color=INK, zorder=6,
                path_effects=[pe.withStroke(linewidth=4, foreground="white")])

    # --- bảng nhật ký, đứng riêng, không nối với bảng nào ---
    _box(ax, 0.315, 0.0, 0.37, 0.115, "recommendation_logs",
         ["không có khóa ngoại — chỉ ghi nhật ký truy vấn"],
         fill=BOX_LOG, title_size=10, body_size=8.2)

    out = OUT_DIR / "fig_erd_csdl.png"
    fig.savefig(out, dpi=220, facecolor="white", bbox_inches="tight",
                pad_inches=0.12)
    plt.close(fig)
    return out


# ==========================================================================
def main() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, OSError):
        pass

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    print("=" * 64)
    print("VE SO DO CHUONG 2")
    print("=" * 64)
    for fn in (ve_kien_truc, ve_erd):
        path = fn()
        print(f"  {path.name:34} {path.stat().st_size:>9,} bytes")
    print("=" * 64)


if __name__ == "__main__":
    main()
