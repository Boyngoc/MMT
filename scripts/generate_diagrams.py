"""
Script tạo toàn bộ sơ đồ học thuật chuẩn hóa cho Báo cáo và Slide của Linh:
1. ai_ml_dl_hierarchy.png: Thứ bậc AI - ML - DL và phân loại bài toán học máy.
2. knn_concept_2d.png: Minh họa thuật toán KNN trên không gian 2D với k=3 và k=5.
3. knn_flowchart.png: Lưu đồ thuật toán KNN 5 bước chuẩn hóa.
4. distance_metrics_comparison.png: So sánh trực quan Euclidean, Manhattan, Cosine và Pearson.
5. tfidf_svd_pipeline.png: Kiến trúc pipeline trích xuất TF-IDF + TruncatedSVD + KNNIndex.
6. client_web_architecture.png: Sơ đồ kiến trúc Client-Server và giao diện 3 Tab Explainable AI.
"""

import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np

OUTPUT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'experiments', 'figures'))
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Phong cách chung: Font Plus Jakarta Sans / Arial, màu sắc học thuật thanh lịch
NAVY = "#1e3a8a"
BLUE = "#2563eb"
SKY = "#0284c7"
TEAL = "#0d9488"
ORANGE = "#ea580c"
AMBER = "#d97706"
GRAY_BG = "#f8fafc"
BORDER = "#cbd5e1"

def draw_ai_hierarchy():
    fig, ax = plt.subplots(figsize=(10, 6), facecolor="white")
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6)
    ax.axis("off")

    # Vòng 1: AI
    circle_ai = patches.FancyBboxPatch((0.5, 0.5), 9.0, 5.0, boxstyle="round,pad=0.3",
                                       fc="#eff6ff", ec=BLUE, lw=2.5)
    ax.add_patch(circle_ai)
    ax.text(1.0, 5.0, "TRÍ TUỆ NHÂN TẠO (ARTIFICIAL INTELLIGENCE - AI)", fontsize=13, fontweight='bold', color=NAVY)
    ax.text(1.0, 4.6, "Mô phỏng các quá trình nhận thức, suy luận và giải quyết vấn đề của con người trên máy tính", fontsize=9.5, color="#475569")

    # Vòng 2: Machine Learning
    circle_ml = patches.FancyBboxPatch((1.5, 1.0), 7.5, 3.2, boxstyle="round,pad=0.3",
                                       fc="#dbeafe", ec=BLUE, lw=2.0)
    ax.add_patch(circle_ml)
    ax.text(2.0, 3.8, "HỌC MÁY (MACHINE LEARNING - ML)", fontsize=12, fontweight='bold', color=BLUE)
    ax.text(2.0, 3.4, "Học tự động từ dữ liệu và kinh nghiệm E (Tom Mitchell, 1997) thay vì lập trình quy tắc tĩnh", fontsize=9, color="#334155")

    # Vòng 3: Deep Learning
    circle_dl = patches.FancyBboxPatch((2.5, 1.3), 3.2, 1.7, boxstyle="round,pad=0.25",
                                       fc="#bfdbfe", ec="#1d4ed8", lw=1.8)
    ax.add_patch(circle_dl)
    ax.text(2.7, 2.6, "HỌC SÂU (DEEP LEARNING)", fontsize=10.5, fontweight='bold', color="#1e40af")
    ax.text(2.7, 1.7, "Mạng nơ-ron nhân tạo đa tầng\n(Deep Neural Networks)\nTự trích xuất đặc trưng", fontsize=8.5, color="#1e3a8a")

    # Vòng 4: Vị trí của KNN & Hệ gợi ý
    circle_knn = patches.FancyBboxPatch((6.0, 1.3), 2.8, 1.7, boxstyle="round,pad=0.25",
                                        fc="#fef3c7", ec=AMBER, lw=2.0)
    ax.add_patch(circle_knn)
    ax.text(6.2, 2.6, "THUẬT TOÁN KNN & HỆ GỢI Ý", fontsize=10.5, fontweight='bold', color="#b45309")
    ax.text(6.2, 1.6, "• Thuật toán Lazy Learning\n• Lọc cộng tác CF (Pearson)\n• Lọc theo nội dung (TF-IDF)\n• Explainable AI trực quan", fontsize=8.5, color="#78350f")

    plt.tight_layout()
    path = os.path.join(OUTPUT_DIR, "ai_ml_dl_hierarchy.png")
    plt.savefig(path, dpi=300)
    plt.close()
    print("Saved:", path)

def draw_knn_2d():
    np.random.seed(42)
    fig, ax = plt.subplots(figsize=(8, 6), facecolor="white")

    # Lớp A (Xanh dương)
    xA = np.random.normal(3.0, 0.8, 20)
    yA = np.random.normal(3.5, 0.8, 20)

    # Lớp B (Cam)
    xB = np.random.normal(6.5, 0.9, 20)
    yB = np.random.normal(6.0, 0.9, 20)

    ax.scatter(xA, yA, c=BLUE, s=80, label="Lớp A (Đã xem phim Hành động)", edgecolors="black", alpha=0.85)
    ax.scatter(xB, yB, c=ORANGE, s=80, marker="^", label="Lớp B (Đã xem phim Tình cảm)", edgecolors="black", alpha=0.85)

    # Điểm truy vấn x_q
    xq, yq = 4.8, 4.6
    ax.scatter(xq, yq, c="red", s=150, marker="*", label="Điểm truy vấn mới $x_q$", zorder=5)
    ax.annotate("$x_q$", (xq + 0.15, yq + 0.15), fontsize=13, fontweight='bold', color="red")

    # Vòng láng giềng k=3
    circle_k3 = plt.Circle((xq, yq), 1.45, color="green", fill=False, lw=2, ls="--", label="Vùng láng giềng $k=3$ (2 Cam, 1 Xanh)")
    # Vòng láng giềng k=5
    circle_k5 = plt.Circle((xq, yq), 2.1, color="purple", fill=False, lw=1.8, ls=":", label="Vùng láng giềng $k=5$ (3 Cam, 2 Xanh)")
    ax.add_patch(circle_k3)
    ax.add_patch(circle_k5)

    ax.set_title("Minh họa thuật toán K-Nearest Neighbors trong không gian đặc trưng 2D", fontsize=12, fontweight='bold', pad=12)
    ax.set_xlabel("Đặc trưng 1 (Ví dụ: Mức độ ưa thích kỹ xảo, hành động)", fontsize=10.5)
    ax.set_ylabel("Đặc trưng 2 (Ví dụ: Mức độ ưa thích cốt truyện sâu lắng)", fontsize=10.5)
    ax.legend(loc="lower right", framealpha=0.95, fontsize=9.5)
    ax.grid(True, linestyle="--", alpha=0.5)

    plt.tight_layout()
    path = os.path.join(OUTPUT_DIR, "knn_concept_2d.png")
    plt.savefig(path, dpi=300)
    plt.close()
    print("Saved:", path)

def draw_knn_flowchart():
    fig, ax = plt.subplots(figsize=(10, 4.5), facecolor="white")
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 3)
    ax.axis("off")

    steps = [
        ("BƯỚC 1\nTiếp nhận truy vấn\nĐiểm dữ liệu $x_q$", "#eff6ff", BLUE),
        ("BƯỚC 2\nTính khoảng cách\n$d_i = \\text{dist}(x_q, x_i)$\ncho mọi mẫu trong $D$", "#f0fdf4", TEAL),
        ("BƯỚC 3\nSắp xếp khoảng cách\n$O(n \\log n)$ hoặc\nQuickSelect $O(n)$", "#fefce8", AMBER),
        ("BƯỚC 4\nTrích xuất Top-$k$\nTập láng giềng gần nhất\n$N_k(x_q)$", "#faf5ff", "#9333ea"),
        ("BƯỚC 5\nTổng hợp dự đoán\n• Voting (Phân lớp)\n• Weighted (Hồi quy)", "#fff1f2", "#e11d48"),
    ]

    for idx, (text, fc, ec) in enumerate(steps):
        x = 0.3 + idx * 1.95
        box = patches.FancyBboxPatch((x, 0.6), 1.65, 1.8, boxstyle="round,pad=0.2",
                                     fc=fc, ec=ec, lw=2.0)
        ax.add_patch(box)
        ax.text(x + 0.825, 1.5, text, ha="center", va="center", fontsize=8.8, fontweight="bold", color="#0f172a")

        if idx < len(steps) - 1:
            ax.annotate("", xy=(x + 1.92, 1.5), xytext=(x + 1.68, 1.5),
                        arrowprops=dict(arrowstyle="->", lw=2.5, color="#64748b"))

    ax.text(5.0, 2.75, "LƯU ĐỒ QUY TRÌNH THỰC THI THUẬT TOÁN K-NEAREST NEIGHBORS (KNN)",
            ha="center", va="center", fontsize=12, fontweight="bold", color=NAVY)

    plt.tight_layout()
    path = os.path.join(OUTPUT_DIR, "knn_flowchart.png")
    plt.savefig(path, dpi=300)
    plt.close()
    print("Saved:", path)

def draw_distance_metrics():
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), facecolor="white")

    # Trục 1: Euclidean vs Manhattan
    ax1 = axes[0]
    ax1.set_xlim(0, 6)
    ax1.set_ylim(0, 6)
    ax1.grid(True, linestyle="--", alpha=0.5)

    A = (1, 1)
    B = (5, 4)
    ax1.plot([A[0], B[0]], [A[1], B[1]], c="green", lw=3, label="Euclidean $L_2$ ($d = 5.0$)")
    ax1.plot([A[0], B[0], B[0]], [A[1], A[1], B[1]], c="red", lw=2.5, ls="--", label="Manhattan $L_1$ ($d = 4 + 3 = 7.0$)")
    ax1.scatter([A[0], B[0]], [A[1], B[1]], c=NAVY, s=100, zorder=5)
    ax1.text(A[0]-0.4, A[1], "A(1, 1)", fontsize=10, fontweight="bold")
    ax1.text(B[0]+0.15, B[1], "B(5, 4)", fontsize=10, fontweight="bold")
    ax1.set_title("Khoảng cách Euclidean vs Manhattan", fontsize=11, fontweight="bold")
    ax1.legend(loc="upper left", fontsize=9.5)

    # Trục 2: Cosine Similarity (Góc nghiêng vector)
    ax2 = axes[1]
    ax2.set_xlim(-0.5, 5)
    ax2.set_ylim(-0.5, 5)
    ax2.grid(True, linestyle="--", alpha=0.5)

    v1 = np.array([4.0, 1.5])
    v2 = np.array([2.5, 3.5])
    ax2.quiver(0, 0, v1[0], v1[1], angles='xy', scale_units='xy', scale=1, color=BLUE, width=0.015, label="Vector tài liệu 1")
    ax2.quiver(0, 0, v2[0], v2[1], angles='xy', scale_units='xy', scale=1, color=ORANGE, width=0.015, label="Vector tài liệu 2")

    # Góc theta
    arc = patches.Arc((0, 0), 2.0, 2.0, angle=0, theta1=np.degrees(np.arctan2(v1[1], v1[0])),
                      theta2=np.degrees(np.arctan2(v2[1], v2[0])), color="purple", lw=2.5)
    ax2.add_patch(arc)
    ax2.text(1.2, 0.8, "$\\theta$", fontsize=13, fontweight="bold", color="purple")
    ax2.text(0.5, 4.3, "$\\text{sim}_{\\text{Cosine}} = \\cos(\\theta) = \\frac{\\mathbf{u} \\cdot \\mathbf{v}}{\\|\\mathbf{u}\\| \\|\\mathbf{v}\\|}$", fontsize=11, bbox=dict(boxstyle="round", fc="#f8fafc", ec="#cbd5e1"))

    ax2.set_title("Độ tương đồng Cosine (Góc nghiêng vector văn bản)", fontsize=11, fontweight="bold")
    ax2.legend(loc="lower right", fontsize=9.5)

    plt.tight_layout()
    path = os.path.join(OUTPUT_DIR, "distance_metrics_comparison.png")
    plt.savefig(path, dpi=300)
    plt.close()
    print("Saved:", path)

def draw_tfidf_pipeline():
    fig, ax = plt.subplots(figsize=(10.5, 4.5), facecolor="white")
    ax.set_xlim(0, 10.5)
    ax.set_ylim(0, 3)
    ax.axis("off")

    boxes = [
        ("1. DỮ LIỆU THÔ\nTiêu đề + Tóm tắt\n+ Nhãn tags", "#f8fafc", "#64748b"),
        ("2. TIỀN XỬ LÝ\nLowercase, lọc stopword\nN-gram range (1, 2)", "#eff6ff", BLUE),
        ("3. TF-IDF VECTOR\nmax_features=5,000\nMa trận đặc trưng thưa", "#dbeafe", "#1d4ed8"),
        ("4. TRUNCATED SVD\nGiảm về 50 chiều tiềm ẩn\nKhử Lời nguyền số chiều", "#fef3c7", AMBER),
        ("5. CHỈ MỤC KNN\nKNNIndex (Cosine)\nKhớp láng giềng nhanh", "#f0fdf4", TEAL),
        ("6. GỢI Ý TOP-N\nPhản hồi tiềm ẩn +\nExplainable AI 💡", "#fae8ff", "#c026d3"),
    ]

    for idx, (text, fc, ec) in enumerate(boxes):
        x = 0.2 + idx * 1.7
        box = patches.FancyBboxPatch((x, 0.5), 1.5, 2.0, boxstyle="round,pad=0.18",
                                     fc=fc, ec=ec, lw=2.0)
        ax.add_patch(box)
        ax.text(x + 0.75, 1.5, text, ha="center", va="center", fontsize=8.2, fontweight="bold", color="#0f172a")

        if idx < len(boxes) - 1:
            ax.annotate("", xy=(x + 1.68, 1.5), xytext=(x + 1.52, 1.5),
                        arrowprops=dict(arrowstyle="->", lw=2.2, color="#64748b"))

    ax.text(5.25, 2.8, "PIPELINE GỢI Ý TÀI LIỆU DOWNLOAD: TF-IDF + TRUNCATED SVD + COSINE KNN",
            ha="center", va="center", fontsize=11.5, fontweight="bold", color=NAVY)

    plt.tight_layout()
    path = os.path.join(OUTPUT_DIR, "tfidf_svd_pipeline.png")
    plt.savefig(path, dpi=300)
    plt.close()
    print("Saved:", path)

def draw_client_architecture():
    fig, ax = plt.subplots(figsize=(10, 5), facecolor="white")
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5)
    ax.axis("off")

    # Client Box
    client_box = patches.FancyBboxPatch((0.5, 0.5), 4.2, 3.8, boxstyle="round,pad=0.25", fc="#eff6ff", ec=BLUE, lw=2.0)
    ax.add_patch(client_box)
    ax.text(2.6, 4.0, "CLIENT WEB (SPA - HTML5 / CSS3 / JS)", ha="center", fontsize=11, fontweight="bold", color=NAVY)
    ax.text(2.6, 3.4, "• Tab 1: Gợi ý phim (MovieLens CF)\n• Tab 2: Gợi ý tài liệu (TF-IDF + Cosine)\n• Tab 3: Gợi ý hàng mới (Cold-Start Hybrid)\n• Thanh điều khiển: Chọn User, Top-N slider\n• Khối Explainable AI 💡 sinh lý do minh bạch", fontsize=8.8, color="#334155")

    # Server Box
    server_box = patches.FancyBboxPatch((5.3, 0.5), 4.2, 3.8, boxstyle="round,pad=0.25", fc="#f0fdf4", ec=TEAL, lw=2.0)
    ax.add_patch(server_box)
    ax.text(7.4, 4.0, "BACKEND FASTAPI SERVER & ML CORE", ha="center", fontsize=11, fontweight="bold", color=TEAL)
    ax.text(7.4, 3.4, "• RESTful API Endpoints (/api/recommend/...)\n• src/preprocess.py: k-core, chuẩn hóa\n• src/rec_movie.py: Item/User CF\n• src/rec_document.py: TF-IDF + SVD\n• src/knn_core.py: KNNIndex & Recommender\n• SQLite Database (docs/schema.sql)", fontsize=8.8, color="#1e293b")

    # Mũi tên giao tiếp REST API
    ax.annotate("HTTP GET / POST (JSON)", xy=(5.2, 2.5), xytext=(4.8, 2.5),
                arrowprops=dict(arrowstyle="->", lw=2.2, color=BLUE), fontsize=9, fontweight="bold", color=BLUE, ha="center")
    ax.annotate("JSON Response (Top-N + Explanations)", xy=(4.8, 1.8), xytext=(5.2, 1.8),
                arrowprops=dict(arrowstyle="->", lw=2.2, color=TEAL), fontsize=9, fontweight="bold", color=TEAL, ha="center")

    ax.text(5.0, 4.65, "SƠ ĐỒ KIẾN TRÚC CLIENT - SERVER HỆ THỐNG GỢI Ý ĐA NHIỆM KNN",
            ha="center", fontsize=12, fontweight="bold", color=NAVY)

    plt.tight_layout()
    path = os.path.join(OUTPUT_DIR, "client_web_architecture.png")
    plt.savefig(path, dpi=300)
    plt.close()
    print("Saved:", path)

if __name__ == "__main__":
    print("Đang vẽ và chuẩn hóa toàn bộ sơ đồ học thuật...")
    draw_ai_hierarchy()
    draw_knn_2d()
    draw_knn_flowchart()
    draw_distance_metrics()
    draw_tfidf_pipeline()
    draw_client_architecture()
    print("Hoàn tất tạo 6 sơ đồ học thuật chuẩn hóa!")
