/**
 * ==========================================================================
 * JavaScript Logic cho Client Web - Hệ thống gợi ý KNN
 * Người thực hiện: Linh
 *
 * Chức năng:
 *   1. Quản lý trạng thái 3 Tab: Gợi ý Phim, Gợi ý Tài liệu, Gợi ý Hàng mới.
 *   2. Thao tác điều khiển: Chọn User, Chọn Top-N, Chọn thuật toán.
 *   3. Kết nối API Backend (FastAPI tại http://localhost:8000) với cơ chế
 *      tự động chuyển sang Mock Dataset nếu server chưa chạy.
 *   4. BẮT BUỘC: Hiển thị kèm lý do gợi ý rõ ràng ("Vì bạn đã thích/tải X").
 * ==========================================================================
 */

const API_BASE_URL = "http://localhost:8000";

// Trạng thái ứng dụng
const state = {
    currentTab: "movie", // 'movie' | 'document' | 'newitem'
    currentUser: "1",
    topN: 6,
    algo: "item_based",     // khóa biến thể thuật toán gửi kèm mỗi request
    isBackendOnline: false,
    algorithms: null,       // danh sách biến thể lấy từ GET / của server
};

// Danh sách biến thể thuật toán dùng khi CHƯA kết nối được server. Khi server
// sống thì danh sách thật lấy từ `GET /` (trường `algorithms`) nên hai phía
// không bao giờ lệch nhau; bảng dưới chỉ để chế độ demo ngoại tuyến vẫn có
// nội dung hiển thị.
const FALLBACK_ALGORITHMS = {
    movie: [
        { key: "item_based", label: "Item-based KNN · Adjusted Cosine (mặc định)" },
        { key: "user_based", label: "User-based KNN · Pearson Correlation" },
    ],
    document: [
        { key: "svd_cosine", label: "TF-IDF + TruncatedSVD(50) + Cosine (mặc định)" },
        { key: "tfidf_cosine", label: "TF-IDF thuần + Cosine (không giảm chiều)" },
    ],
    newitem: [
        { key: "hybrid", label: "Content-based KNN + Hybrid Switching (mặc định)" },
        { key: "content_knn", label: "Content-based KNN thuần (chỉ vector đặc trưng)" },
    ],
};

// Cách gọi người dùng ở từng tab, dùng cho nhãn các mục trong ô chọn khi
// danh sách id lấy từ server (server chỉ trả id, không trả tên).
const USER_NOUN = {
    movie: "Người xem",
    document: "Bạn đọc",
    newitem: "Khách hàng",
};

// ==========================================================================
// DỮ LIỆU DEMO MOCK (Đầy đủ và phong phú cho cả 3 bài toán)
// ==========================================================================
const MOCK_DATA = {
    // 1. DỮ LIỆU PHIM (MovieLens CF)
    movie: {
        users: [
            { id: "1", name: "User 1 (Fan phim Hành động & Sci-Fi)", history: "Đã thích: The Matrix (5★), Inception (4.5★), Terminator 2 (5★)" },
            { id: "2", name: "User 2 (Fan Hoạt hình & Gia đình)", history: "Đã thích: Toy Story (5★), Finding Nemo (4★), Shrek (4.5★)" },
            { id: "3", name: "User 3 (Fan Tâm lý - Tội phạm)", history: "Đã thích: The Godfather (5★), Pulp Fiction (5★), Fight Club (4★)" },
            { id: "42", name: "User 42 (Người dùng mới - Khảo sát)", history: "Đã xem: Interstellar (4.5★)" },
        ],
        recs: {
            "1": [
                {
                    id: "260",
                    title: "Star Wars: Episode IV - A New Hope (1977)",
                    category: "Sci-Fi | Action",
                    description: "Luke Skywalker dấn thân vào hành trình giải cứu Công chúa Leia khỏi Đế chế Ngân hà.",
                    tags: ["Sci-Fi", "Classic", "Space", "Action"],
                    scoreLabel: "Điểm dự đoán: 4.85 / 5.0 ★",
                    reason: "Vì bạn đã chấm 5★ cho phim 'The Matrix (1999)' (độ tương quan Adjusted Cosine: 0.89)"
                },
                {
                    id: "1196",
                    title: "Star Wars: Episode V - The Empire Strikes Back (1980)",
                    category: "Sci-Fi | Adventure",
                    description: "Phần phim kinh điển tiếp nối cuộc chiến chống lại Chúa tể Darth Vader.",
                    tags: ["Sci-Fi", "Masterpiece", "Adventure"],
                    scoreLabel: "Điểm dự đoán: 4.78 / 5.0 ★",
                    reason: "Vì bạn đã đánh giá cao 'Terminator 2: Judgment Day' (độ tương đồng láng giềng: 0.84)"
                },
                {
                    id: "589",
                    title: "Terminator 2: Judgment Day (1991)",
                    category: "Action | Sci-Fi",
                    description: "Kẻ hủy diệt T-800 được gửi về quá khứ để bảo vệ cậu bé John Connor.",
                    tags: ["Cyborg", "Action", "Arnold"],
                    scoreLabel: "Điểm dự đoán: 4.70 / 5.0 ★",
                    reason: "Cùng nằm trong cụm k-láng giềng yêu thích với 'The Matrix' của 15 người dùng tương tự"
                },
                {
                    id: "2571",
                    title: "The Matrix Reloaded (2003)",
                    category: "Action | Sci-Fi",
                    description: "Neo và các chiến binh Zion tiếp tục chiến đấu chống lại đội quân máy móc.",
                    tags: ["Cyberpunk", "Kung-fu", "Sci-Fi"],
                    scoreLabel: "Điểm dự đoán: 4.62 / 5.0 ★",
                    reason: "Vì bạn đã xem phần 1 'The Matrix' (độ tương quan item-item: 0.93)"
                },
                {
                    id: "1240",
                    title: "The Terminator (1984)",
                    category: "Action | Sci-Fi",
                    description: "Khởi đầu huyền thoại người máy sát thủ được điều khiển bởi Skynet.",
                    tags: ["Thriller", "Action", "Classic"],
                    scoreLabel: "Điểm dự đoán: 4.55 / 5.0 ★",
                    reason: "Được 89% người xem có gu giống bạn đánh giá trên 4 sao"
                },
                {
                    id: "1097",
                    title: "E.T. the Extra-Terrestrial (1982)",
                    category: "Children | Drama | Sci-Fi",
                    description: "Tình bạn xúc động giữa cậu bé Elliot và một sinh vật ngoài hành tinh.",
                    tags: ["Spielberg", "Aliens", "Family"],
                    scoreLabel: "Điểm dự đoán: 4.41 / 5.0 ★",
                    reason: "Gợi ý mở rộng thể loại Sci-Fi từ sở thích phim viễn tưởng của bạn"
                }
            ],
            "2": [
                {
                    id: "3114",
                    title: "Toy Story 2 (1999)",
                    category: "Animation | Children",
                    description: "Woody bị một kẻ buôn đồ chơi đánh cắp, Buzz Lightyear dẫn đầu nhóm giải cứu.",
                    tags: ["Pixar", "Animation", "Comedy"],
                    scoreLabel: "Điểm dự đoán: 4.90 / 5.0 ★",
                    reason: "Vì bạn đã chấm 5★ cho phim 'Toy Story (1995)' (độ tương quan: 0.94)"
                },
                {
                    id: "6377",
                    title: "Finding Nemo (2003)",
                    category: "Animation | Adventure",
                    description: "Hành trình vượt đại dương tìm con trai của chú cá hề Marlin.",
                    tags: ["Pixar", "Ocean", "Family"],
                    scoreLabel: "Điểm dự đoán: 4.82 / 5.0 ★",
                    reason: "Vì bạn yêu thích thể loại hoạt hình gia đình của Pixar"
                },
                {
                    id: "4306",
                    title: "Shrek (2001)",
                    category: "Animation | Comedy | Fantasy",
                    description: "Chàng chằn tinh tốt bụng Shrek cùng chú lừa Donkey đi giải cứu công chúa Fiona.",
                    tags: ["DreamWorks", "Humor", "Fairy Tale"],
                    scoreLabel: "Điểm dự đoán: 4.65 / 5.0 ★",
                    reason: "Thuộc nhóm phim hoạt hình có phân phối người xem trùng khớp 91% với bạn"
                }
            ]
        }
    },

    // 2. DỮ LIỆU TÀI LIỆU DOWNLOAD (TF-IDF + Cosine KNN, Implicit Feedback)
    document: {
        users: [
            { id: "student_01", name: "Sinh viên 01 (Nghiên cứu AI & Học máy)", history: "Đã tải: 'Nhập môn Trí tuệ nhân tạo' · Bookmark: 'Thuật toán KNN'" },
            { id: "student_02", name: "Sinh viên 02 (Chuyên ngành Mạng máy tính)", history: "Đã tải: 'Giáo trình Mạng máy tính' · Bookmark: 'Giao thức HTTP/HTTPS'" },
            { id: "student_03", name: "Sinh viên 03 (Làm đồ án Hệ gợi ý)", history: "Đã tải: 'Xây dựng hệ gợi ý Collaborative Filtering'" },
        ],
        recs: {
            "student_01": [
                {
                    id: "doc_07",
                    title: "Xử lý ngôn ngữ tự nhiên với kỹ thuật TF-IDF và Cosine",
                    category: "Trí tuệ nhân tạo",
                    description: "Hướng dẫn trích xuất vector đặc trưng văn bản, n-gram và tính ma trận tương đồng.",
                    tags: ["NLP", "TF-IDF", "Cosine", "Vector Space"],
                    scoreLabel: "Độ tương đồng nội dung: 89.2%",
                    reason: "Vì bạn đã tải 'Nhập môn Trí tuệ nhân tạo' và quan tâm đến thuật toán KNN"
                },
                {
                    id: "doc_08",
                    title: "Kỹ thuật giảm chiều dữ liệu TruncatedSVD và PCA",
                    category: "Học máy",
                    description: "Phân tích giá trị kỳ dị (SVD) trên ma trận thưa TF-IDF, tối ưu hóa bộ nhớ RAM.",
                    tags: ["SVD", "PCA", "LSA", "Dimension Reduction"],
                    scoreLabel: "Độ tương đồng nội dung: 84.7%",
                    reason: "Vì tài liệu này có chung tập từ khóa giải thuật với 'Thuật toán KNN' bạn đã bookmark"
                },
                {
                    id: "doc_06",
                    title: "Xây dựng hệ gợi ý bằng Lọc cộng tác Collaborative Filtering",
                    category: "Hệ gợi ý",
                    description: "Ứng dụng ma trận tương tác User-Item và công thức độ đo Pearson chuẩn hóa.",
                    tags: ["Recommender", "KNN", "Pearson", "Evaluation"],
                    scoreLabel: "Độ tương đồng nội dung: 81.5%",
                    reason: "Tài liệu mở rộng ứng dụng KNN trong hệ thống đề xuất thông minh"
                },
                {
                    id: "doc_10",
                    title: "Đánh giá chất lượng hệ gợi ý: RMSE, MAE, Precision và Recall",
                    category: "Học máy",
                    description: "Phương pháp thực nghiệm phân chia Train/Test và đo lường sai số dự đoán.",
                    tags: ["RMSE", "MAE", "Metrics", "Validation"],
                    scoreLabel: "Độ tương đồng nội dung: 76.0%",
                    reason: "Cùng chuyên mục Học máy với các tài liệu bạn đã tương tác"
                }
            ],
            "student_02": [
                {
                    id: "doc_03",
                    title: "Thiết kế kiến trúc mạng Client - Server với FastAPI",
                    category: "Mạng máy tính",
                    description: "Xây dựng RESTful API backend, xử lý bất đồng bộ async/await và kết nối web client.",
                    tags: ["Client-Server", "FastAPI", "REST", "Socket"],
                    scoreLabel: "Độ tương đồng nội dung: 92.4%",
                    reason: "Vì bạn đã tải 'Giáo trình Mạng máy tính' và bookmark 'Giao thức HTTP/HTTPS'"
                },
                {
                    id: "doc_02",
                    title: "Tìm hiểu giao thức HTTP/HTTPS và lập trình Web Socket",
                    category: "Mạng máy tính",
                    description: "Phân tích gói tin HTTP request/response, bắt tay TLS/SSL và bảo mật truyền thông.",
                    tags: ["HTTP", "HTTPS", "SSL", "Network Security"],
                    scoreLabel: "Độ tương đồng nội dung: 88.1%",
                    reason: "Tương đồng 88% về nội dung giao thức tầng ứng dụng bạn đang tìm hiểu"
                }
            ]
        }
    },

    // 3. DỮ LIỆU HÀNG MỚI (Cold-Start & Hybrid KNN)
    newitem: {
        users: [
            { id: "cust_01", name: "Khách hàng 01 (Thích đồ công nghệ cao cấp)", history: "Đã mua: MacBook Pro M2, Chuột Logitech MX Master 3S" },
            { id: "cust_02", name: "Khách hàng 02 (Dân văn phòng & Học sinh)", history: "Đã mua: Bàn phím cơ không dây, Đèn bàn thông minh" },
            { id: "cust_03", name: "Khách hàng 03 (Gamer)", history: "Đã mua: Màn hình 144Hz Gaming, Tai nghe HyperX" },
        ],
        recs: {
            "cust_01": [
                {
                    id: "prod_new_01",
                    title: "Bàn phím cơ Apple Magic Keyboard Touch ID 2026",
                    category: "Hàng mới ra mắt",
                    description: "Bàn phím không dây siêu mỏng tích hợp cảm biến vân tay và kết nối Bluetooth đa thiết bị.",
                    tags: ["Mới về", "Apple", "Wireless", "TouchID"],
                    scoreLabel: "Độ phù hợp Hybrid: 94.6%",
                    reason: "Sản phẩm mới ra mắt có thuộc tính kỹ thuật tương đồng 94% với 'MacBook Pro M2' bạn từng sở hữu"
                },
                {
                    id: "prod_new_02",
                    title: "Chuột công thái học ErgoMaster Pro Wireless",
                    category: "Hàng mới ra mắt",
                    description: "Thiết kế góc nghiêng 57 độ bảo vệ cổ tay, độ phân giải 8000 DPI cảm biến Darkfield.",
                    tags: ["Công thái học", "Logitech", "Bluetooth"],
                    scoreLabel: "Độ phù hợp Hybrid: 91.0%",
                    reason: "Cùng phân khúc văn phòng cao cấp với 'Chuột Logitech MX Master 3S' bạn đã mua"
                },
                {
                    id: "prod_new_03",
                    title: "Hub chuyển đổi Type-C Thunderbolt 4 Đa Năng 10-in-1",
                    category: "Phụ kiện mới",
                    description: "Xuất màn hình kép 4K 60Hz, sạc nhanh PD 100W, cổng mạng LAN Gigabit.",
                    tags: ["Thunderbolt 4", "Type-C", "Hub"],
                    scoreLabel: "Độ phù hợp Hybrid: 86.8%",
                    reason: "92% khách hàng mua MacBook Pro đều lựa chọn kèm phụ kiện mở rộng cổng kết nối này"
                }
            ],
            "cust_02": [
                {
                    id: "prod_new_04",
                    title: "Đế nâng laptop nhôm nguyên khối xoay 360 độ",
                    category: "Bàn làm việc",
                    description: "Tản nhiệt tối ưu, điều chỉnh độ cao linh hoạt cho góc nhìn chuẩn công thái học.",
                    tags: ["Setup", "Aluminum", "Ergonomic"],
                    scoreLabel: "Độ phù hợp Hybrid: 88.5%",
                    reason: "Phù hợp góc làm việc thông minh dựa trên lịch sử mua đèn bàn và bàn phím của bạn"
                }
            ]
        }
    }
};

// ==========================================================================
// KHỞI TẠO VÀ SỰ KIỆN GIAO DIỆN
// ==========================================================================
// Thứ tự ở đây là có chủ đích và PHẢI giữ nguyên `await`:
// `checkBackendConnection()` là hàm async, trước đây được gọi mà không chờ
// nên `loadRecommendations()` chạy khi `state.isBackendOnline` vẫn còn false.
// Hậu quả: lần mở trang đầu tiên luôn vẽ dữ liệu mô phỏng trong khi thanh
// trạng thái đã kịp chuyển sang "đã kết nối" — người xem tưởng đang nhìn kết
// quả của nhân KNN thật. Phải biết server sống hay chết TRƯỚC khi quyết định
// lấy dữ liệu ở đâu.
document.addEventListener("DOMContentLoaded", async () => {
    initElements();
    bindEvents();
    await checkBackendConnection();
    renderAlgoSelector();
    await renderUserSelector();
    await loadRecommendations();
});

let el = {};

function initElements() {
    el = {
        tabs: document.querySelectorAll(".tab-btn"),
        userSelect: document.getElementById("userSelect"),
        userSelectLabel: document.getElementById("userSelectLabel"),
        topNSlider: document.getElementById("topNSlider"),
        topNValue: document.getElementById("topNValue"),
        metricSelect: document.getElementById("metricSelect"),
        btnFetchRecs: document.getElementById("btnFetchRecs"),
        userContextBanner: document.getElementById("userContextBanner"),
        sectionTitle: document.getElementById("sectionTitle"),
        sectionDesc: document.getElementById("sectionDesc"),
        resultsCount: document.getElementById("resultsCount"),
        recommendationsGrid: document.getElementById("recommendationsGrid"),
        loadingSpinner: document.getElementById("loadingSpinner"),
        emptyState: document.getElementById("emptyState"),
        noticeBanner: document.getElementById("noticeBanner"),
        backendStatusBadge: document.getElementById("backendStatusBadge"),
        statusDot: document.getElementById("statusDot"),
        statusText: document.getElementById("statusText"),
    };
}

// Kiểm tra kết nối tới FastAPI Backend
async function checkBackendConnection() {
    try {
        const res = await fetch(`${API_BASE_URL}/`, { method: "GET", signal: AbortSignal.timeout(1500) });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);

        const info = await res.json();
        state.isBackendOnline = true;
        // Server công bố luôn các biến thể thuật toán nó chạy được; lấy theo
        // đó thì thêm biến thể mới ở server là giao diện tự có thêm mục.
        state.algorithms = info.algorithms || null;

        el.backendStatusBadge.className = "status-badge online";
        el.statusText.textContent = "Backend FastAPI: Sẵn sàng (Port 8000)";
        showNotice("Đã kết nối trực tiếp đến máy chủ FastAPI. Dữ liệu tính toán từ nhân KNN thực tế!", "info");
    } catch (e) {
        state.isBackendOnline = false;
        state.algorithms = null;
        el.backendStatusBadge.className = "status-badge offline";
        el.statusText.textContent = "Chế độ Demo (Offline Mockup)";
        showNotice("Chưa kết nối được máy chủ FastAPI (cổng 8000). Toàn bộ số liệu dưới đây là DỮ LIỆU MÔ PHỎNG.", "warn");
    }
}

// Hẹn giờ tự ẩn của thông báo đang hiện; giữ ở ngoài để lần gọi sau hủy
// được lần trước, nếu không hai thông báo chồng nhau sẽ ẩn lẫn của nhau.
let noticeTimer = null;

/**
 * Hiện dải thông báo.
 *
 * `type` quyết định cả màu lẫn tuổi thọ: "info" chỉ là xác nhận kết nối nên
 * tự rút lui sau vài giây để khỏi chiếm chỗ vĩnh viễn trên màn hình, còn
 * "warn" và "error" phải ở lại tới khi người dùng tự đóng — đó là những tin
 * mà bỏ lỡ sẽ dẫn tới hiểu sai số liệu đang xem.
 */
function showNotice(msg, type = "warn") {
    el.noticeBanner.innerHTML = "";

    const text = document.createElement("span");
    text.className = "notice-text";
    text.textContent = msg;

    const close = document.createElement("button");
    close.type = "button";
    close.className = "notice-close";
    close.setAttribute("aria-label", "Đóng thông báo");
    close.textContent = "×";
    close.addEventListener("click", hideNotice);

    el.noticeBanner.append(text, close);
    el.noticeBanner.className = `notice-banner ${type}`;

    clearTimeout(noticeTimer);
    if (type === "info") {
        noticeTimer = setTimeout(hideNotice, 6000);
    }
}

function hideNotice() {
    clearTimeout(noticeTimer);
    noticeTimer = null;
    el.noticeBanner.classList.add("hidden");
}

function bindEvents() {
    // Chuyển Tab
    el.tabs.forEach((tab) => {
        tab.addEventListener("click", () => {
            el.tabs.forEach((t) => {
                t.classList.remove("active");
                t.setAttribute("aria-selected", "false");
            });
            tab.classList.add("active");
            tab.setAttribute("aria-selected", "true");
            state.currentTab = tab.dataset.tab;
            onTabChanged();
        });
    });

    // Thay đổi số lượng Top-N. Tách làm hai sự kiện có chủ đích: "input" bắn
    // liên tục trong lúc kéo nên chỉ cập nhật con số hiển thị, còn "change"
    // bắn một lần khi nhả chuột mới gọi lại API. Trước đây chỉ có "input" nên
    // kéo xong vẫn phải bấm nút mới thấy thay đổi.
    el.topNSlider.addEventListener("input", (e) => {
        state.topN = parseInt(e.target.value, 10);
        el.topNValue.textContent = state.topN;
    });
    el.topNSlider.addEventListener("change", () => {
        loadRecommendations();
    });

    // Thay đổi User
    el.userSelect.addEventListener("change", (e) => {
        state.currentUser = e.target.value;
        updateUserContextInfo();
        loadRecommendations();
    });

    // Thay đổi Phương pháp / Độ đo — thiếu đúng chỗ này là ô chọn trở thành
    // nút trang trí: người dùng đổi thuật toán mà không có gì xảy ra.
    el.metricSelect.addEventListener("change", (e) => {
        state.algo = e.target.value;
        loadRecommendations();
    });

    // Nút Lấy Gợi Ý
    el.btnFetchRecs.addEventListener("click", () => {
        loadRecommendations();
    });
}

// Cập nhật giao diện khi chuyển Tab
async function onTabChanged() {
    if (state.currentTab === "movie") {
        el.sectionTitle.textContent = "🎬 Danh sách Phim gợi ý (MovieLens CF)";
        el.sectionDesc.textContent = "Dự đoán rating bằng thuật toán KNN Lọc cộng tác (Collaborative Filtering).";
        el.userSelectLabel.textContent = "Chọn Người xem phim:";
    } else if (state.currentTab === "document") {
        el.sectionTitle.textContent = "📄 Danh sách Tài liệu gợi ý tải về (Hybrid KNN)";
        el.sectionDesc.textContent = "Gợi ý từ phản hồi tiềm ẩn (Implicit Feedback): trộn tín hiệu đồng tải của người dùng với tương đồng nội dung TF-IDF/LSA.";
        el.userSelectLabel.textContent = "Chọn Sinh viên / Bạn đọc:";
    } else if (state.currentTab === "newitem") {
        el.sectionTitle.textContent = "🛍️ Gợi ý Hàng mới ra mắt (Cold-Start Hybrid)";
        el.sectionDesc.textContent = "Khắc phục hiện tượng mặt hàng mới chưa có tương tác thông qua vector đặc trưng sản phẩm.";
        el.userSelectLabel.textContent = "Chọn Khách hàng:";
    }

    renderAlgoSelector();
    await renderUserSelector();
    await loadRecommendations();
}

/**
 * Đổ danh sách biến thể thuật toán cho tab hiện tại vào ô "Phương pháp / Độ đo".
 *
 * Trước đây ô này chỉ là nhãn trang trí: nội dung do JS ghi cứng theo tab,
 * không có sự kiện `change` và giá trị không bao giờ được gửi lên server, nên
 * chọn Item-based hay User-based đều ra đúng một kết quả. Giờ các khóa ở đây
 * chính là khóa `algo` mà `GET /recommend/{domain}` chấp nhận.
 */
function renderAlgoSelector() {
    const list =
        (state.algorithms && state.algorithms[state.currentTab]) ||
        FALLBACK_ALGORITHMS[state.currentTab];

    el.metricSelect.innerHTML = "";
    list.forEach((a) => {
        const opt = document.createElement("option");
        opt.value = a.key;
        opt.textContent = a.label;
        el.metricSelect.appendChild(opt);
    });

    state.algo = list[0].key;
    el.metricSelect.value = state.algo;
}

// Đổ dữ liệu người dùng vào Select
//
// Khi server sống thì id phải lấy từ `GET /users?domain=` chứ không lấy từ
// MOCK_DATA: danh sách ghi cứng có thể trỏ tới người dùng không tồn tại trong
// dữ liệu đang chạy, và khi đó server trả 404 còn giao diện lặng lẽ rơi về
// dữ liệu mô phỏng trong lúc vẫn báo "đã kết nối".
async function renderUserSelector() {
    const tabData = MOCK_DATA[state.currentTab];
    let options = null;

    if (state.isBackendOnline) {
        try {
            const res = await fetch(
                `${API_BASE_URL}/users?domain=${state.currentTab}&limit=20`
            );
            if (res.ok) {
                const data = await res.json();
                if (Array.isArray(data.user_ids) && data.user_ids.length > 0) {
                    const noun = USER_NOUN[state.currentTab] || "Người dùng";
                    options = data.user_ids.map((id) => ({
                        id: String(id),
                        name: `${noun} #${id}`,
                    }));
                }
            }
        } catch (err) {
            console.warn("Không lấy được danh sách người dùng từ API:", err);
        }
    }

    if (!options) {
        options = tabData.users.map((u) => ({ id: u.id, name: u.name }));
    }

    el.userSelect.innerHTML = "";
    options.forEach((u) => {
        const opt = document.createElement("option");
        opt.value = u.id;
        opt.textContent = u.name;
        el.userSelect.appendChild(opt);
    });

    state.currentUser = options[0].id;
    updateUserContextInfo();
}

/** Nhãn đang hiển thị của người dùng được chọn. */
function currentUserLabel() {
    const opt = el.userSelect.options[el.userSelect.selectedIndex];
    return opt ? opt.textContent : `Người dùng ${state.currentUser}`;
}

/**
 * Dải thông tin "Lịch sử tương tác".
 *
 * `profile` là phần `profile` trong phản hồi của server — lịch sử THẬT mà mô
 * hình đã nhìn thấy. Chỉ khi không có nó (chế độ ngoại tuyến) mới dùng đoạn
 * mô tả mô phỏng, và khi đó phải nói rõ là dữ liệu mô phỏng: trước đây dải này
 * luôn hiện lịch sử bịa, mâu thuẫn ngay với danh sách gợi ý thật bên dưới.
 *
 * `forceMock` dành cho trường hợp đang online nhưng request hỏng: thẻ gợi ý
 * bên dưới lúc đó là dữ liệu mô phỏng nên dải này phải nói đúng như vậy. Thiếu
 * cờ đó thì dải kẹt vĩnh viễn ở dòng "đang lấy lịch sử tương tác từ máy chủ…".
 */
function updateUserContextInfo(profile, forceMock) {
    if (profile && profile.summary) {
        setContextBanner(`Lịch sử tương tác của ${currentUserLabel()}:`, profile.summary);
        return;
    }

    if (state.isBackendOnline && !forceMock) {
        setContextBanner(currentUserLabel(), "— đang lấy lịch sử tương tác từ máy chủ…");
        return;
    }

    const tabData = MOCK_DATA[state.currentTab];
    const u = tabData.users.find((x) => x.id === state.currentUser) || tabData.users[0];
    setContextBanner(`Lịch sử tương tác của ${u.name} (dữ liệu mô phỏng):`, u.history);
}

/** Ghi dải lịch sử bằng node văn bản, không ghép chuỗi HTML. */
function setContextBanner(strongText, rest) {
    el.userContextBanner.textContent = "";
    const label = document.createElement("strong");
    label.textContent = strongText;
    el.userContextBanner.append(label, document.createTextNode(" " + rest));
}

// ==========================================================================
// TẢI VÀ HIỂN THỊ DANH SÁCH GỢI Ý (BẮT BUỘC KÈM LÝ DO GIẢI THÍCH)
// ==========================================================================
async function loadRecommendations() {
    el.loadingSpinner.classList.remove("hidden");
    el.recommendationsGrid.innerHTML = "";
    el.emptyState.classList.add("hidden");

    let recs = [];
    let fromServer = false;
    let apiError = "";
    let algoName = "";

    // 1. Thử gọi API Backend nếu online. `algo` là biến thể thuật toán đang
    //    chọn ở ô "Phương pháp / Độ đo" — không gửi tham số này thì server
    //    luôn chạy mặc định và ô chọn trở nên vô nghĩa.
    if (state.isBackendOnline) {
        const endpoint =
            `${API_BASE_URL}/recommend/${state.currentTab}` +
            `?user_id=${encodeURIComponent(state.currentUser)}` +
            `&n=${state.topN}` +
            `&algo=${encodeURIComponent(state.algo)}`;
        try {
            const res = await fetch(endpoint);
            if (res.ok) {
                const data = await res.json();
                recs = data.recommendations || [];
                algoName = data.algorithm || "";
                fromServer = true;
                updateUserContextInfo(data.profile);
            } else {
                const body = await res.json().catch(() => ({}));
                apiError = body.detail || `HTTP ${res.status}`;
            }
        } catch (err) {
            apiError = err.message || String(err);
        }
    }

    // 2. Nếu không có dữ liệu API, dùng Mock Dataset — nhưng phải NÓI RÕ, vì
    //    rơi về dữ liệu mô phỏng trong im lặng trong khi thanh trạng thái vẫn
    //    báo "đã kết nối" là cách hỏng khó phát hiện nhất khi demo.
    if (!fromServer) {
        if (state.isBackendOnline) {
            showNotice(
                `Máy chủ không trả được kết quả (${apiError}). Đang hiển thị DỮ LIỆU MÔ PHỎNG.`,
                "error"
            );
            updateUserContextInfo(null, true);
        }
        await new Promise((r) => setTimeout(r, 200)); // Hiệu ứng mượt mà
        const tabData = MOCK_DATA[state.currentTab];
        const userRecs = tabData.recs[state.currentUser] || Object.values(tabData.recs)[0] || [];
        recs = userRecs.slice(0, state.topN);
    }

    el.loadingSpinner.classList.add("hidden");

    if (!recs || recs.length === 0) {
        el.emptyState.classList.remove("hidden");
        el.resultsCount.textContent = "0 kết quả";
        return;
    }

    el.resultsCount.textContent = fromServer
        ? `${recs.length} kết quả · ${algoName}`
        : `${recs.length} kết quả Top-${state.topN} (mô phỏng)`;

    // Render Cards
    recs.forEach((item, index) => {
        const card = createRecommendationCard(item, index + 1);
        el.recommendationsGrid.appendChild(card);
    });
}

/** Tạo phần tử con đơn giản: thẻ, lớp CSS, nội dung chữ. */
function elt(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = text;
    return node;
}

/**
 * Tạo phần tử DOM Card cho một kết quả gợi ý.
 * BẮT BUỘC CÓ: khối .explain-box giải thích "Vì bạn đã thích X".
 *
 * Dựng bằng createElement + textContent chứ không ghép chuỗi vào innerHTML:
 * tên tài liệu và sản phẩm đến từ tệp CSV, nên một dấu nhỏ hơn trong tiêu đề
 * cũng đủ làm vỡ thẻ, và nếu dữ liệu ấy về sau do người dùng nhập thì đó là
 * lỗ hổng XSS thực sự. textContent không bao giờ diễn giải chuỗi thành HTML.
 */
function createRecommendationCard(item, rank) {
    const card = elt("article", "rec-card");

    // --- Nửa trên: hạng, danh mục, tiêu đề, mô tả, thẻ từ khóa ---
    const head = document.createElement("div");

    const top = elt("div", "card-top");
    top.append(
        elt("span", "card-rank", `#${rank}`),
        elt("span", "card-category", item.category || "Chung")
    );

    const tagsBox = elt("div", "card-tags");
    (item.tags || []).forEach((t) => tagsBox.append(elt("span", "tag-chip", `#${t}`)));

    head.append(
        top,
        elt("h3", "card-title", item.title),
        elt(
            "p",
            "card-description",
            item.description || "Nội dung đề xuất phù hợp với sở thích của bạn."
        ),
        tagsBox
    );

    // --- Nửa dưới: điểm và lý do gợi ý ---
    const foot = document.createElement("div");

    const metricRow = elt("div", "card-metric-row");
    const badge = elt("span", "score-badge");
    badge.append(
        elt("span", null, "⚡"),
        document.createTextNode(
            " " +
                (item.scoreLabel ||
                    `Điểm phù hợp: ${(item.score || 0.95).toFixed(2)}`)
        )
    );
    metricRow.append(badge);

    const explain = elt("div", "explain-box");
    const explainText = elt("div", "explain-text");
    explainText.append(
        elt("strong", null, "Lý do gợi ý:"),
        document.createTextNode(
            " " +
                (item.reason ||
                    "Dựa trên các hành vi tương tự trong quá khứ của bạn.")
        )
    );
    explain.append(elt("span", "explain-icon", "💡"), explainText);

    foot.append(metricRow, explain);

    card.append(head, foot);
    return card;
}
