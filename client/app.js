/**
 * ==========================================================================
 * Gợi ý KNN — Client SPA Logic
 * - Ngắn gọn, cụ thể, dễ hiểu (không thuật ngữ trừu tượng trên màn hình chính)
 * - 100% Flaticon UIcons (không emoji)
 * - Chuẩn SEO động (title, meta description, URL hash, ARIA tabs)
 * ==========================================================================
 */

const API_BASE_URL = "http://localhost:8000";

const DOMAIN_META = {
    movie: {
        tabId: "tab-movie",
        noun: "Người xem",
        userLabel: "Người xem",
        historyPrefix: "Đã thích:",
        title: "Phim gợi ý cho bạn",
        desc: "Dựa trên gu xem phim của bạn.",
        seoTitle: "Gợi ý Xem phim bằng KNN (MovieLens) | Gợi ý KNN",
        seoDesc: "Gợi ý phim phù hợp theo sở thích dựa trên thuật toán KNN và dữ liệu MovieLens, hiển thị rõ lý do từng bộ phim.",
    },
    document: {
        tabId: "tab-document",
        noun: "Bạn đọc",
        userLabel: "Bạn đọc",
        historyPrefix: "Đã tải:",
        title: "Tài liệu gợi ý cho bạn",
        desc: "Dựa trên lịch sử đọc và tải của bạn.",
        seoTitle: "Gợi ý Tài liệu Học tập bằng KNN | Gợi ý KNN",
        seoDesc: "Gợi ý tài liệu học tập đúng chủ đề dựa trên lịch sử tải, đánh dấu và độ tương đồng nội dung.",
    },
    newitem: {
        tabId: "tab-newitem",
        noun: "Khách hàng",
        userLabel: "Khách hàng",
        historyPrefix: "Đã mua:",
        title: "Sản phẩm & hàng mới gợi ý",
        desc: "Gồm cả mặt hàng mới ra mắt phù hợp với bạn.",
        seoTitle: "Gợi ý Hàng mới ra mắt (Cold-Start KNN) | Gợi ý KNN",
        seoDesc: "Gợi ý sản phẩm mới chưa có lịch sử mua hàng bằng thuộc tính tương đồng và tìm khách hàng tiềm năng.",
    },
};

const FRIENDLY_ALGO_LABELS = {
    item_based: "Theo phim đã thích",
    user_based: "Theo người cùng gu",
    implicit_hybrid: "Lượt tải & nội dung",
    svd_cosine: "Theo chủ đề",
    tfidf_cosine: "Theo từ khóa",
    hybrid: "Kết hợp hàng mới & lượt mua",
    content_knn: "Theo thông số sản phẩm",
};

const FALLBACK_ALGORITHMS = {
    movie: [
        { key: "item_based", label: FRIENDLY_ALGO_LABELS.item_based },
        { key: "user_based", label: FRIENDLY_ALGO_LABELS.user_based },
    ],
    document: [
        { key: "implicit_hybrid", label: FRIENDLY_ALGO_LABELS.implicit_hybrid },
        { key: "svd_cosine", label: FRIENDLY_ALGO_LABELS.svd_cosine },
        { key: "tfidf_cosine", label: FRIENDLY_ALGO_LABELS.tfidf_cosine },
    ],
    newitem: [
        { key: "hybrid", label: FRIENDLY_ALGO_LABELS.hybrid },
        { key: "content_knn", label: FRIENDLY_ALGO_LABELS.content_knn },
    ],
};

// ==========================================================================
// DỮ LIỆU MẪU KHI CHƯA BẬT SERVER
// ==========================================================================
const MOCK_DATA = {
    movie: {
        users: [
            { id: "1", name: "Người xem #1", historyItems: ["The Matrix (5★)", "Inception (4.5★)", "Terminator 2 (5★)"] },
            { id: "2", name: "Người xem #2", historyItems: ["Toy Story (5★)", "Finding Nemo (4.5★)", "Shrek (4.5★)"] },
            { id: "3", name: "Người xem #3", historyItems: ["The Godfather (5★)", "Pulp Fiction (5★)", "Fight Club (4.5★)"] },
            { id: "42", name: "Người xem #42 (mới)", historyItems: [] },
        ],
        recs: {
            "1": [
                { id: "260", title: "Star Wars: Episode IV - A New Hope (1977)", category: "Sci-Fi | Action", tags: ["Sci-Fi", "Action", "Adventure"], score: 4.85, reason: "Khán giả thích \"The Matrix (1999)\" cũng chọn (89%)" },
                { id: "1196", title: "Star Wars: Episode V - The Empire Strikes Back (1980)", category: "Sci-Fi | Adventure", tags: ["Sci-Fi", "Adventure", "Action"], score: 4.78, reason: "Khán giả thích \"Terminator 2\" cũng chọn (84%)" },
                { id: "589", title: "Terminator 2: Judgment Day (1991)", category: "Action | Sci-Fi", tags: ["Action", "Sci-Fi", "Thriller"], score: 4.70, reason: "Khán giả thích \"The Matrix (1999)\" cũng chọn (81%)" },
                { id: "2571", title: "Blade Runner (1982)", category: "Sci-Fi | Thriller", tags: ["Sci-Fi", "Thriller", "Classic"], score: 4.62, reason: "Khán giả thích \"The Matrix (1999)\" cũng chọn (79%)" },
                { id: "1240", title: "The Terminator (1984)", category: "Action | Sci-Fi", tags: ["Action", "Sci-Fi", "Classic"], score: 4.55, reason: "Khán giả thích \"Terminator 2\" cũng chọn (87%)" },
                { id: "1097", title: "E.T. the Extra-Terrestrial (1982)", category: "Sci-Fi | Drama", tags: ["Sci-Fi", "Drama", "Family"], score: 4.41, reason: "Khán giả cùng gu viễn tưởng cũng chọn (71%)" },
            ],
            "2": [
                { id: "3114", title: "Toy Story 2 (1999)", category: "Animation | Comedy", tags: ["Animation", "Comedy", "Family"], score: 4.90, reason: "Khán giả thích \"Toy Story (1995)\" cũng chọn (94%)" },
                { id: "78499", title: "Toy Story 3 (2010)", category: "Animation | Comedy", tags: ["Animation", "Comedy", "Family"], score: 4.82, reason: "Khán giả thích \"Toy Story (1995)\" cũng chọn (91%)" },
                { id: "4886", title: "Monsters, Inc. (2001)", category: "Animation | Fantasy", tags: ["Animation", "Comedy", "Fantasy"], score: 4.68, reason: "Khán giả thích \"Finding Nemo (2003)\" cũng chọn (83%)" },
                { id: "8961", title: "The Incredibles (2004)", category: "Animation | Action", tags: ["Animation", "Action", "Family"], score: 4.61, reason: "Khán giả thích \"Finding Nemo (2003)\" cũng chọn (79%)" },
                { id: "1148", title: "Wallace & Gromit: The Wrong Trousers (1993)", category: "Animation | Comedy", tags: ["Animation", "Comedy"], score: 4.54, reason: "Khán giả thích \"Toy Story (1995)\" cũng chọn (74%)" },
                { id: "68954", title: "Up (2009)", category: "Animation | Adventure", tags: ["Animation", "Adventure", "Drama"], score: 4.49, reason: "Khán giả cùng gu hoạt hình cũng chọn (72%)" },
            ],
            "3": [
                { id: "1221", title: "The Godfather: Part II (1974)", category: "Crime | Drama", tags: ["Crime", "Drama"], score: 4.92, reason: "Khán giả thích \"The Godfather (1972)\" cũng chọn (92%)" },
                { id: "1213", title: "Goodfellas (1990)", category: "Crime | Drama", tags: ["Crime", "Drama"], score: 4.76, reason: "Khán giả thích \"Pulp Fiction (1994)\" cũng chọn (85%)" },
                { id: "50", title: "The Usual Suspects (1995)", category: "Crime | Thriller", tags: ["Crime", "Mystery", "Thriller"], score: 4.71, reason: "Khán giả thích \"Fight Club (1999)\" cũng chọn (82%)" },
                { id: "47", title: "Seven (a.k.a. Se7en) (1995)", category: "Mystery | Thriller", tags: ["Mystery", "Thriller"], score: 4.66, reason: "Khán giả thích \"Fight Club (1999)\" cũng chọn (80%)" },
                { id: "1089", title: "Reservoir Dogs (1992)", category: "Crime | Thriller", tags: ["Crime", "Thriller"], score: 4.58, reason: "Khán giả thích \"Pulp Fiction (1994)\" cũng chọn (84%)" },
                { id: "318", title: "The Shawshank Redemption (1994)", category: "Crime | Drama", tags: ["Crime", "Drama"], score: 4.52, reason: "Khán giả thích \"The Godfather (1972)\" cũng chọn (76%)" },
            ],
            "42": [
                { id: "356", title: "Forrest Gump (1994)", category: "Drama | Comedy", tags: ["Drama", "Comedy"], score: 4.16, cold_start: true, reason: "Phổ biến · 329 lượt đánh giá" },
                { id: "318", title: "The Shawshank Redemption (1994)", category: "Crime | Drama", tags: ["Crime", "Drama"], score: 4.43, cold_start: true, reason: "Phổ biến · 317 lượt đánh giá" },
                { id: "296", title: "Pulp Fiction (1994)", category: "Crime | Drama", tags: ["Crime", "Drama"], score: 4.20, cold_start: true, reason: "Phổ biến · 307 lượt đánh giá" },
                { id: "593", title: "The Silence of the Lambs (1991)", category: "Crime | Thriller", tags: ["Crime", "Thriller"], score: 4.16, cold_start: true, reason: "Phổ biến · 279 lượt đánh giá" },
                { id: "2571", title: "The Matrix (1999)", category: "Action | Sci-Fi", tags: ["Action", "Sci-Fi"], score: 4.19, cold_start: true, reason: "Phổ biến · 278 lượt đánh giá" },
                { id: "260", title: "Star Wars: Episode IV - A New Hope (1977)", category: "Sci-Fi | Action", tags: ["Sci-Fi", "Action"], score: 4.23, cold_start: true, reason: "Phổ biến · 251 lượt đánh giá" },
            ],
        },
    },

    document: {
        users: [
            { id: "1", name: "Bạn đọc #1", historyItems: ["Tài liệu Hệ gợi ý — Phần 002", "Tài liệu Mạng máy tính — Phần 003", "Tài liệu Toán ứng dụng — Phần 012"] },
            { id: "2", name: "Bạn đọc #2", historyItems: ["Tài liệu Mạng máy tính — Phần 003", "Tài liệu Cơ sở dữ liệu — Phần 004"] },
            { id: "3", name: "Bạn đọc #3", historyItems: ["Tài liệu Lập trình Python — Phần 005", "Tài liệu Hệ gợi ý — Phần 014"] },
        ],
        recs: {
            "1": [
                { id: "7", title: "Tài liệu Hệ gợi ý — Phần 007", category: "Hệ gợi ý", tags: ["tfidf", "cosine", "knn"], score: 0.91, reason: "Hay được tải cùng \"Tài liệu Hệ gợi ý — Phần 002\" (67%)" },
                { id: "8", title: "Tài liệu Trí tuệ nhân tạo & KNN — Phần 008", category: "Trí tuệ nhân tạo & KNN", tags: ["svd", "knn", "phan-lop"], score: 0.86, reason: "Cùng chủ đề với \"Tài liệu Hệ gợi ý — Phần 002\" (85%)" },
                { id: "10", title: "Tài liệu Hệ gợi ý — Phần 010", category: "Hệ gợi ý", tags: ["rmse", "ndcg", "danh-gia"], score: 0.81, reason: "Hay được tải cùng \"Tài liệu Hệ gợi ý — Phần 002\" (58%)" },
                { id: "18", title: "Tài liệu Toán ứng dụng — Phần 018", category: "Toán ứng dụng", tags: ["z-score", "pearson", "ma-tran"], score: 0.77, reason: "Hay được tải cùng \"Tài liệu Toán ứng dụng — Phần 012\" (51%)" },
                { id: "21", title: "Tài liệu Hệ gợi ý — Phần 021", category: "Hệ gợi ý", tags: ["cold-start", "hybrid"], score: 0.74, reason: "Cùng chủ đề với \"Tài liệu Hệ gợi ý — Phần 002\" (76%)" },
                { id: "25", title: "Tài liệu Trí tuệ nhân tạo & KNN — Phần 025", category: "Trí tuệ nhân tạo & KNN", tags: ["kd-tree", "knn"], score: 0.70, reason: "Cùng chủ đề với tài liệu bạn đã tải (73%)" },
            ],
            "2": [
                { id: "9", title: "Tài liệu Mạng máy tính — Phần 009", category: "Mạng máy tính", tags: ["fastapi", "rest-api", "http"], score: 0.93, reason: "Hay được tải cùng \"Tài liệu Mạng máy tính — Phần 003\" (71%)" },
                { id: "16", title: "Tài liệu Cơ sở dữ liệu — Phần 016", category: "Cơ sở dữ liệu", tags: ["sqlite", "erd", "index"], score: 0.87, reason: "Cùng chủ đề với \"Tài liệu Cơ sở dữ liệu — Phần 004\" (88%)" },
                { id: "15", title: "Tài liệu Mạng máy tính — Phần 015", category: "Mạng máy tính", tags: ["http", "tcp-ip", "socket"], score: 0.82, reason: "Cùng chủ đề với \"Tài liệu Mạng máy tính — Phần 003\" (83%)" },
                { id: "22", title: "Tài liệu Cơ sở dữ liệu — Phần 022", category: "Cơ sở dữ liệu", tags: ["sqlite", "sql", "toi-uu"], score: 0.78, reason: "Hay được tải cùng \"Tài liệu Cơ sở dữ liệu — Phần 004\" (54%)" },
                { id: "27", title: "Tài liệu Mạng máy tính — Phần 027", category: "Mạng máy tính", tags: ["rest-api", "client-server"], score: 0.74, reason: "Hay được tải cùng \"Tài liệu Mạng máy tính — Phần 003\" (50%)" },
                { id: "30", title: "Tài liệu Lập trình Python — Phần 030", category: "Lập trình Python", tags: ["python", "pytest"], score: 0.69, reason: "Hay được tải cùng \"Tài liệu Cơ sở dữ liệu — Phần 004\" (42%)" },
            ],
            "3": [
                { id: "11", title: "Tài liệu Lập trình Python — Phần 011", category: "Lập trình Python", tags: ["python", "numpy", "scipy"], score: 0.90, reason: "Cùng chủ đề với \"Tài liệu Lập trình Python — Phần 005\" (91%)" },
                { id: "19", title: "Tài liệu Lập trình Python — Phần 019", category: "Lập trình Python", tags: ["python", "pandas"], score: 0.84, reason: "Hay được tải cùng \"Tài liệu Lập trình Python — Phần 005\" (63%)" },
                { id: "20", title: "Tài liệu Hệ gợi ý — Phần 020", category: "Hệ gợi ý", tags: ["k-core", "ma-tran-thua"], score: 0.79, reason: "Cùng chủ đề với \"Tài liệu Hệ gợi ý — Phần 014\" (80%)" },
                { id: "26", title: "Tài liệu Toán ứng dụng — Phần 026", category: "Toán ứng dụng", tags: ["dai-so", "chuan-hoa"], score: 0.75, reason: "Hay được tải cùng \"Tài liệu Lập trình Python — Phần 005\" (48%)" },
                { id: "29", title: "Tài liệu Lập trình Python — Phần 029", category: "Lập trình Python", tags: ["python", "clean-code"], score: 0.71, reason: "Cùng chủ đề với \"Tài liệu Lập trình Python — Phần 005\" (73%)" },
                { id: "32", title: "Tài liệu Hệ gợi ý — Phần 032", category: "Hệ gợi ý", tags: ["ndcg", "tfidf"], score: 0.68, reason: "Cùng chủ đề với \"Tài liệu Hệ gợi ý — Phần 014\" (70%)" },
            ],
        },
    },

    newitem: {
        users: [
            { id: "1", name: "Khách hàng #1", historyItems: ["Chuột Logitech Model-029 (5★)", "Chuột Microsoft Model-021 (5★)", "Điện thoại Apple Model-042 (5★)"] },
            { id: "2", name: "Khách hàng #2", historyItems: ["Laptop Dell Model-017 (5★)", "Màn hình LG Model-054 (4.5★)"] },
            { id: "3", name: "Khách hàng #3", historyItems: ["Tai nghe Sony Model-019 (5★)", "Phụ kiện Anker Model-032 (4.5★)"] },
        ],
        recs: {
            "1": [
                { id: "461", title: "Chuột máy tính Pulsar Model-461", category: "Chuột máy tính · Pulsar", description: "Giá 2.450.000 VND. Hàng mới chưa có lịch sử mua.", tags: ["khong-day", "sieu-nhe", "gaming"], score: 4.86, cold_start: true, reason: "Tương tự \"Chuột máy tính Logitech Model-029\" (73%)" },
                { id: "498", title: "Điện thoại Vivo Model-498", category: "Điện thoại · Vivo", description: "Giá 14.200.000 VND. Hàng mới chưa có lịch sử mua.", tags: ["5g", "amoled", "sac-nhanh"], score: 4.74, cold_start: true, reason: "Tương tự \"Điện thoại Apple Model-042\" (69%)" },
                { id: "397", title: "Chuột máy tính Razer Model-397", category: "Chuột máy tính · Razer", description: "Giá 2.370.000 VND.", tags: ["sieu-nhe", "silent", "gaming"], score: 4.95, reason: "Người mua \"Chuột máy tính Logitech Model-029\" cũng chọn" },
                { id: "458", title: "Điện thoại Samsung Model-458", category: "Điện thoại · Samsung", description: "Giá 19.800.000 VND. Hàng mới chưa có lịch sử mua.", tags: ["5g", "amoled", "chong-nuoc"], score: 4.65, cold_start: true, reason: "Tương tự \"Điện thoại Apple Model-042\" (85%)" },
                { id: "301", title: "Chuột máy tính Microsoft Model-301", category: "Chuột máy tính · Microsoft", description: "Giá 1.640.000 VND.", tags: ["khong-day", "cong-thai-hoc", "silent"], score: 4.61, reason: "Người mua \"Chuột máy tính Microsoft Model-021\" cũng chọn" },
                { id: "477", title: "Chuột máy tính Logitech Model-477", category: "Chuột máy tính · Logitech", description: "Giá 2.190.000 VND. Hàng mới chưa có lịch sử mua.", tags: ["khong-day", "cong-thai-hoc"], score: 4.58, cold_start: true, reason: "Tương tự \"Chuột máy tính Logitech Model-029\" (81%)" },
            ],
            "2": [
                { id: "465", title: "Laptop Lenovo Model-465", category: "Laptop · Lenovo", description: "Giá 26.500.000 VND. Hàng mới chưa có lịch sử mua.", tags: ["ultrabook", "ssd", "ram-16gb"], score: 4.88, cold_start: true, reason: "Tương tự \"Laptop Dell Model-017\" (84%)" },
                { id: "470", title: "Màn hình Dell Model-470", category: "Màn hình · Dell", description: "Giá 9.400.000 VND. Hàng mới chưa có lịch sử mua.", tags: ["ips", "2k-qhd", "usb-c"], score: 4.76, cold_start: true, reason: "Tương tự \"Màn hình LG Model-054\" (80%)" },
                { id: "468", title: "Bàn phím Keychron Model-468", category: "Bàn phím · Keychron", description: "Giá 2.890.000 VND. Hàng mới chưa có lịch sử mua.", tags: ["co-hoc", "hot-swap", "khong-day"], score: 4.71, cold_start: true, reason: "Tương tự \"Bàn phím Keychron Model-012\" (88%)" },
                { id: "214", title: "Màn hình Asus Model-214", category: "Màn hình · Asus", description: "Giá 8.150.000 VND.", tags: ["ips", "144hz", "do-hoa"], score: 4.64, reason: "Người mua \"Màn hình LG Model-054\" cũng chọn" },
                { id: "481", title: "Laptop Apple Model-481", category: "Laptop · Apple", description: "Giá 36.900.000 VND. Hàng mới chưa có lịch sử mua.", tags: ["ultrabook", "ssd", "ram-16gb"], score: 4.59, cold_start: true, reason: "Tương tự \"Laptop Dell Model-017\" (75%)" },
                { id: "260", title: "Bàn phím Akko Model-260", category: "Bàn phím · Akko", description: "Giá 1.950.000 VND.", tags: ["co-hoc", "hot-swap", "rgb"], score: 4.51, reason: "Người mua \"Bàn phím Keychron Model-012\" cũng chọn" },
            ],
            "3": [
                { id: "467", title: "Tai nghe Soundcore Model-467", category: "Tai nghe · Soundcore", description: "Giá 2.490.000 VND. Hàng mới chưa có lịch sử mua.", tags: ["bluetooth", "chong-on-anc", "hi-res"], score: 4.84, cold_start: true, reason: "Tương tự \"Tai nghe Sony Model-019\" (82%)" },
                { id: "472", title: "Phụ kiện Anker Model-472", category: "Phụ kiện · Anker", description: "Giá 1.290.000 VND. Hàng mới chưa có lịch sử mua.", tags: ["usb-c", "sac-pd", "nho-gon"], score: 4.78, cold_start: true, reason: "Tương tự \"Phụ kiện Anker Model-032\" (87%)" },
                { id: "479", title: "Sách công nghệ O'Reilly Model-479", category: "Sách công nghệ · O'Reilly", description: "Giá 490.000 VND. Hàng mới chưa có lịch sử mua.", tags: ["python", "machine-learning", "knn"], score: 4.72, cold_start: true, reason: "Tương tự \"Sách công nghệ O'Reilly Model-039\" (90%)" },
                { id: "187", title: "Tai nghe JBL Model-187", category: "Tai nghe · JBL", description: "Giá 3.150.000 VND.", tags: ["bluetooth", "chong-on-anc"], score: 4.62, reason: "Người mua \"Tai nghe Sony Model-019\" cũng chọn" },
                { id: "288", title: "Phụ kiện Ugreen Model-288", category: "Phụ kiện · Ugreen", description: "Giá 890.000 VND.", tags: ["usb-c", "hub-chuyen-doi"], score: 4.55, reason: "Người mua \"Phụ kiện Anker Model-032\" cũng chọn" },
                { id: "491", title: "Tai nghe Apple Model-491", category: "Tai nghe · Apple", description: "Giá 5.990.000 VND. Hàng mới chưa có lịch sử mua.", tags: ["bluetooth", "chong-on-anc"], score: 4.49, cold_start: true, reason: "Tương tự \"Tai nghe Sony Model-019\" (75%)" },
            ],
        },
    },
};

const OFFLINE_BENCHMARKS = [
    { domain: "Phim", model: "Item-KNN Cosine (k=21)", rmse: "0.8307", p10: "0.2209", ndcg: "0.2900", cov: "16.2%" },
    { domain: "Phim", model: "Most-Popular", rmse: "0.9434", p10: "0.1307", ndcg: "0.1708", cov: "1.5%" },
    { domain: "Hàng mới", model: "Content-KNN Hybrid (k=37)", rmse: "0.8198", p10: "0.1410", ndcg: "0.1597", cov: "32.3%" },
    { domain: "Hàng mới", model: "Most-Popular", rmse: "1.1604", p10: "0.0154", ndcg: "0.0111", cov: "2.5%" },
    { domain: "Tài liệu", model: "Implicit-CF + TF-IDF Hybrid", rmse: "-", p10: "0.1571", ndcg: "0.3638", cov: "47.8%" },
    { domain: "Tài liệu", model: "Most-Popular", rmse: "-", p10: "0.1551", ndcg: "0.3597", cov: "5.8%" },
];

// ==========================================================================
// Trạng thái ứng dụng
// ==========================================================================
const state = {
    currentTab: "movie",
    currentUser: "1",
    topN: 6,
    algo: "item_based",
    isBackendOnline: false,
    algorithms: null,
    activeController: null,
    requestSeq: 0,
    lastFocusedElement: null,
    userRatings: {},
    bookmarkedDocs: {},
};

let el = {};

// ==========================================================================
// Khởi tạo
// ==========================================================================
document.addEventListener("DOMContentLoaded", async () => {
    initElements();
    state.currentTab = readTabFromUrl();
    bindEvents();
    applyDomainChrome(state.currentTab, false);
    renderSkeletons(state.topN);

    await checkBackendConnection();
    renderAlgoSelector();
    await renderUserSelector();
    await loadRecommendations();
});

function initElements() {
    el = {
        tabs: Array.from(document.querySelectorAll(".tab-btn")),
        userSelect: document.getElementById("userSelect"),
        userSelectLabel: document.getElementById("userSelectLabel"),
        topNSlider: document.getElementById("topNSlider"),
        topNValue: document.getElementById("topNValue"),
        metricSelect: document.getElementById("metricSelect"),
        btnFetchRecs: document.getElementById("btnFetchRecs"),
        userContextBanner: document.getElementById("userContextBanner"),
        panel: document.getElementById("recommendationsPanel"),
        sectionTitle: document.getElementById("sectionTitle"),
        sectionDesc: document.getElementById("sectionDesc"),
        resultsCount: document.getElementById("resultsCount"),
        resultsLatency: document.getElementById("resultsLatency"),
        recommendationsGrid: document.getElementById("recommendationsGrid"),
        emptyState: document.getElementById("emptyState"),
        btnResetEmpty: document.getElementById("btnResetEmpty"),
        noticeBanner: document.getElementById("noticeBanner"),
        backendStatusBadge: document.getElementById("backendStatusBadge"),
        statusIcon: document.getElementById("statusIcon"),
        statusText: document.getElementById("statusText"),
        btnOpenMetrics: document.getElementById("btnOpenMetrics"),
        swaggerLink: document.getElementById("swaggerLink"),
        detailModal: document.getElementById("detailModal"),
        modalBackdrop: document.getElementById("modalBackdrop"),
        modalIcon: document.getElementById("modalIcon"),
        modalTitle: document.getElementById("modalTitle"),
        modalSubtitle: document.getElementById("modalSubtitle"),
        btnCloseModal: document.getElementById("btnCloseModal"),
        modalBody: document.getElementById("modalBody"),
        toastContainer: document.getElementById("toastContainer"),
    };
}

function readTabFromUrl() {
    const hash = window.location.hash.replace("#", "").trim().toLowerCase();
    const param = new URLSearchParams(window.location.search).get("tab");
    const candidate = hash || (param ? param.toLowerCase() : "");
    return DOMAIN_META[candidate] ? candidate : "movie";
}

function bindEvents() {
    el.tabs.forEach((tab, idx) => {
        tab.addEventListener("click", () => switchTab(tab.dataset.tab));
        tab.addEventListener("keydown", (e) => {
            let next = idx;
            if (e.key === "ArrowRight") next = (idx + 1) % el.tabs.length;
            else if (e.key === "ArrowLeft") next = (idx - 1 + el.tabs.length) % el.tabs.length;
            else if (e.key === "Home") next = 0;
            else if (e.key === "End") next = el.tabs.length - 1;
            else return;

            e.preventDefault();
            el.tabs[next].focus();
            switchTab(el.tabs[next].dataset.tab);
        });
    });

    window.addEventListener("hashchange", () => {
        const nextTab = readTabFromUrl();
        if (nextTab !== state.currentTab) switchTab(nextTab, false);
    });

    el.topNSlider.addEventListener("input", (e) => {
        state.topN = parseInt(e.target.value, 10);
        el.topNValue.textContent = String(state.topN);
    });
    el.topNSlider.addEventListener("change", () => loadRecommendations());

    el.userSelect.addEventListener("change", (e) => {
        state.currentUser = e.target.value;
        updateUserContextInfo();
        loadRecommendations();
    });

    el.metricSelect.addEventListener("change", (e) => {
        state.algo = e.target.value;
        loadRecommendations();
    });

    el.btnFetchRecs.addEventListener("click", () => loadRecommendations());
    el.btnResetEmpty.addEventListener("click", () => {
        state.topN = 6;
        el.topNSlider.value = "6";
        el.topNValue.textContent = "6";
        loadRecommendations();
    });

    el.btnOpenMetrics.addEventListener("click", () => openMetricsModal());
    el.btnCloseModal.addEventListener("click", closeModal);
    el.modalBackdrop.addEventListener("click", closeModal);
    document.addEventListener("keydown", (e) => {
        if (e.key === "Escape" && !el.detailModal.classList.contains("hidden")) closeModal();
    });
}

// ==========================================================================
// Đồng bộ giao diện & SEO theo miền
// ==========================================================================
function applyDomainChrome(domain, updateUrl = true) {
    const meta = DOMAIN_META[domain] || DOMAIN_META.movie;
    document.documentElement.setAttribute("data-domain", domain);

    el.tabs.forEach((t) => {
        const active = t.dataset.tab === domain;
        t.classList.toggle("active", active);
        t.setAttribute("aria-selected", String(active));
        t.setAttribute("tabindex", active ? "0" : "-1");
    });

    el.panel.setAttribute("aria-labelledby", meta.tabId);
    el.sectionTitle.textContent = meta.title;
    el.sectionDesc.textContent = meta.desc;
    el.userSelectLabel.textContent = meta.userLabel;

    document.title = meta.seoTitle;
    const descTag = document.querySelector('meta[name="description"]');
    if (descTag) descTag.setAttribute("content", meta.seoDesc);
    if (updateUrl && window.location.hash !== `#${domain}`) {
        history.replaceState(null, "", `#${domain}`);
    }
}

async function switchTab(domain, updateUrl = true) {
    if (!DOMAIN_META[domain]) return;
    if (domain === state.currentTab && el.recommendationsGrid.children.length > 0) return;

    state.currentTab = domain;
    applyDomainChrome(domain, updateUrl);
    renderAlgoSelector();
    await renderUserSelector();
    await loadRecommendations();
}

// ==========================================================================
// Kết nối Backend
// ==========================================================================
async function checkBackendConnection() {
    try {
        const res = await fetch(`${API_BASE_URL}/`, {
            method: "GET",
            signal: AbortSignal.timeout(1500),
        });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);

        const info = await res.json();
        state.isBackendOnline = true;
        state.algorithms = info.algorithms || null;

        el.backendStatusBadge.className = "status-pill online";
        el.statusIcon.className = "fi fi-rr-wifi";
        el.statusText.textContent = "Online";
        el.swaggerLink.classList.remove("hidden");
        hideNotice();
    } catch (_err) {
        state.isBackendOnline = false;
        state.algorithms = null;

        el.backendStatusBadge.className = "status-pill offline";
        el.statusIcon.className = "fi fi-rr-wifi-slash";
        el.statusText.textContent = "Demo";
        el.swaggerLink.classList.add("hidden");
        showNotice("Chưa kết nối máy chủ API — đang hiển thị dữ liệu mẫu.", "warn");
    }
}

// ==========================================================================
// Biểu tượng Flaticon & Thông báo
// ==========================================================================
function createIcon(className) {
    const i = document.createElement("i");
    i.className = `fi ${className}`;
    i.setAttribute("aria-hidden", "true");
    return i;
}

function showNotice(msg, type = "warn") {
    el.noticeBanner.textContent = "";

    const body = document.createElement("span");
    body.className = "notice-body";
    body.append(
        createIcon(type === "error" ? "fi-rr-exclamation" : "fi-rr-triangle-warning"),
        document.createTextNode(msg)
    );

    const closeBtn = document.createElement("button");
    closeBtn.type = "button";
    closeBtn.className = "notice-close";
    closeBtn.setAttribute("aria-label", "Đóng");
    closeBtn.appendChild(createIcon("fi-rr-cross-small"));
    closeBtn.addEventListener("click", hideNotice);

    el.noticeBanner.append(body, closeBtn);
    el.noticeBanner.className = `notice-banner ${type}`;
}

function hideNotice() {
    el.noticeBanner.classList.add("hidden");
}

function showToast(msg, type = "success") {
    const iconMap = {
        success: "fi-rr-check-circle",
        warn: "fi-rr-triangle-warning",
        error: "fi-rr-exclamation",
    };
    const toast = document.createElement("div");
    toast.className = `toast ${type}`;
    toast.append(createIcon(iconMap[type] || "fi-rr-info"), document.createTextNode(msg));
    el.toastContainer.appendChild(toast);

    setTimeout(() => {
        toast.style.opacity = "0";
        toast.style.transition = "opacity 160ms ease";
        setTimeout(() => toast.remove(), 180);
    }, 2800);
}

// ==========================================================================
// Bộ chọn & Lịch sử người dùng (ngắn gọn, 1 dòng)
// ==========================================================================
function renderAlgoSelector() {
    const rawList =
        (state.algorithms && state.algorithms[state.currentTab]) ||
        FALLBACK_ALGORITHMS[state.currentTab];

    el.metricSelect.textContent = "";
    rawList.forEach((a) => {
        const opt = document.createElement("option");
        opt.value = a.key;
        opt.textContent = FRIENDLY_ALGO_LABELS[a.key] || a.label;
        el.metricSelect.appendChild(opt);
    });

    state.algo = rawList[0].key;
    el.metricSelect.value = state.algo;
}

async function renderUserSelector() {
    const tabData = MOCK_DATA[state.currentTab];
    const meta = DOMAIN_META[state.currentTab];
    let options = null;

    if (state.isBackendOnline) {
        try {
            const res = await fetch(`${API_BASE_URL}/users?domain=${state.currentTab}&limit=20`);
            if (res.ok) {
                const data = await res.json();
                if (Array.isArray(data.user_ids) && data.user_ids.length > 0) {
                    options = data.user_ids.map((id) => ({
                        id: String(id),
                        name: `${meta.noun} #${id}`,
                    }));
                }
            }
        } catch (_err) {
            // Dùng danh sách mẫu
        }
    }

    if (!options) {
        options = tabData.users.map((u) => ({ id: u.id, name: u.name }));
    }

    el.userSelect.textContent = "";
    options.forEach((u) => {
        const opt = document.createElement("option");
        opt.value = u.id;
        opt.textContent = u.name;
        el.userSelect.appendChild(opt);
    });

    state.currentUser = options[0].id;
    updateUserContextInfo();
}

function appendRichText(parent, text) {
    const parts = String(text || "").split("★");
    parts.forEach((part, idx) => {
        if (part) parent.appendChild(document.createTextNode(part));
        if (idx < parts.length - 1) parent.appendChild(createIcon("fi-sr-star inline-star"));
    });
}

function shortenHistoryItem(text) {
    // Bỏ phần chú thích "(trọng số X)" rườm rà cho gọn mắt
    return String(text || "").replace(/\s*\(trọng số\s*[\d.]+\)/gi, "").trim();
}

function updateUserContextInfo(profile = null, forceMock = false) {
    const meta = DOMAIN_META[state.currentTab];
    el.userContextBanner.textContent = "";

    const label = document.createElement("span");
    label.className = "history-label";
    label.append(createIcon("fi-rr-time-past"), document.createTextNode(meta.historyPrefix));
    el.userContextBanner.appendChild(label);

    let items = [];
    if (profile && Array.isArray(profile.items)) {
        items = profile.items;
    } else if (!state.isBackendOnline || forceMock) {
        const tabData = MOCK_DATA[state.currentTab];
        const u = tabData.users.find((x) => x.id === state.currentUser) || tabData.users[0];
        items = u.historyItems || [];
    } else {
        const loading = elt("span", "history-empty", "Đang tải...");
        el.userContextBanner.appendChild(loading);
        return;
    }

    if (items.length === 0) {
        el.userContextBanner.appendChild(elt("span", "history-empty", "Chưa có lịch sử — đang gợi ý theo độ phổ biến."));
        return;
    }

    items.slice(0, 3).forEach((raw) => {
        const clean = shortenHistoryItem(raw);
        const chip = elt("span", "history-chip");
        chip.title = clean.replace(/★/g, " sao");
        appendRichText(chip, clean);
        el.userContextBanner.appendChild(chip);
    });
}

// ==========================================================================
// Biến đổi câu giải thích dài/kỹ thuật thành 1 câu tiếng Việt ngắn & cụ thể
// ==========================================================================
function formatConcreteReason(rawReason, domain) {
    const text = String(rawReason || "").trim();
    if (!text) return "Phù hợp với sở thích của bạn";

    // 1. Movie Item-based: "Vì bạn đã đánh giá 'X' (độ tương đồng Adjusted-Cosine: 0.68)"
    let m = text.match(/Vì bạn đã đánh giá '([^']+)' \(độ tương đồng [^:]+:\s*([\d.]+)\)/i);
    if (m) {
        const pct = Math.round(parseFloat(m[2]) * 100);
        return `Khán giả thích "${m[1]}" cũng chọn (${pct}%)`;
    }

    // 2. Movie User-based: "36 người có gu gần bạn đã xem phim này; gần nhất là người dùng #42 (Pearson: 0.72, chấm 5★)"
    m = text.match(/(\d+) người có gu gần bạn đã xem phim này;.*chấm ([\d.]+★)/i);
    if (m) {
        return `${m[1]} người cùng gu đã xem · chấm ${m[2]}`;
    }

    // 3. Movie / Newitem Cold-start Popular
    m = text.match(/\((\d[\d.,]*)\s*(lượt chấm|lượt mua)/i);
    if (m && text.includes("chưa có lịch sử")) {
        return `Phổ biến · ${m[1]} ${m[2]}`;
    }

    // 4. Document Cold-start Popular
    m = text.match(/\((\d+)\s*người dùng,\s*(\d+)\s*lượt tương tác\)/i);
    if (m) {
        return `Phổ biến · ${m[1]} bạn đọc`;
    }

    // 5. Document Hybrid CF: "Người đã tải 'X' thường tải tiếp tài liệu này (mức đồng tải: 66.7%)"
    m = text.match(/Người đã tải '([^']+)' thường tải tiếp tài liệu này \(mức đồng tải:\s*([\d.]+)%\)/i);
    if (m) {
        return `Hay tải cùng "${m[1]}" (${Math.round(parseFloat(m[2]))}%)`;
    }

    // 6. Document Content: "Vì bạn đã quan tâm đến 'X' (độ tương đồng nội dung: 84.7%)"
    m = text.match(/Vì bạn đã quan tâm đến '([^']+)' \(độ tương đồng nội dung:\s*([\d.]+)%\)/i);
    if (m) {
        return `Cùng chủ đề "${m[1]}" (${Math.round(parseFloat(m[2]))}%)`;
    }

    // 7. New Item Cold-Start / Content: "... Hàng mới tương đồng 'X' (cos_sim=0.730)"
    m = text.match(/(?:Hàng mới tương đồng|Đặc trưng nội dung gần) '([^']+)' \(cos_sim=([\d.]+)\)/i);
    if (m) {
        const pct = Math.round(parseFloat(m[2]) * 100);
        return `Tương tự "${m[1]}" (${pct}%)`;
    }

    // 8. New Item CF: "... Khách hàng thích 'X' thường chọn sản phẩm này (cf_sim=0.128)"
    m = text.match(/Khách hàng thích '([^']+)' thường chọn sản phẩm này/i);
    if (m) {
        return `Người mua "${m[1]}" cũng chọn`;
    }

    // 9. New Item sparse fallback
    m = text.match(/Gợi ý nội dung theo '([^']+)'/i);
    if (m) {
        return `Tương tự "${m[1]}" bạn đã mua`;
    }

    // Fallback: bỏ tiền tố chiến lược kỹ thuật nếu có
    return text.replace(/^[^—]+—\s*/, "").replace(/\s*\((?:cf_sim|cos_sim)=[\d.]+\)/gi, "");
}

function extractPriceText(description) {
    const m = String(description || "").match(/Giá\s+([\d.,]+)\s*VND/i);
    return m ? `${m[1]} đ` : "";
}

// ==========================================================================
// Tải & hiển thị gợi ý
// ==========================================================================
function renderSkeletons(count) {
    el.emptyState.classList.add("hidden");
    el.recommendationsGrid.setAttribute("aria-busy", "true");
    el.recommendationsGrid.textContent = "";

    const n = Math.min(Math.max(count || 6, 2), 12);
    for (let i = 0; i < n; i += 1) {
        const card = document.createElement("div");
        card.className = "skeleton-card";
        card.setAttribute("aria-hidden", "true");
        card.innerHTML = `
            <div class="skel-top">
                <span class="skel-line skel-rank"></span>
                <span class="skel-line skel-score"></span>
            </div>
            <span class="skel-line skel-title"></span>
            <div class="skel-tags">
                <span class="skel-line skel-tag"></span>
                <span class="skel-line skel-tag"></span>
                <span class="skel-line skel-tag"></span>
            </div>
            <span class="skel-line skel-explain"></span>
        `;
        el.recommendationsGrid.appendChild(card);
    }
}

function getMockRecommendations(tab, userId, topN, algo) {
    const tabData = MOCK_DATA[tab];
    let list = (tabData.recs[userId] || Object.values(tabData.recs)[0] || []).map((item) => ({ ...item }));

    if (algo === "user_based" && tab === "movie") {
        list = list.map((it, i) => ({
            ...it,
            score: Math.max(3.6, Number((it.score - 0.08 + (i % 2 ? 0.05 : -0.03)).toFixed(2))),
            reason: `${24 - i * 2} người cùng gu đã xem · chấm 5★`,
        }));
    } else if (algo === "svd_cosine" && tab === "document") {
        list = list.map((it, i) => ({
            ...it,
            score: Number(Math.max(0.45, it.score - 0.06).toFixed(2)),
            reason: `Cùng chủ đề với tài liệu bạn đã đọc (${86 - i * 3}%)`,
        }));
    } else if (algo === "tfidf_cosine" && tab === "document") {
        list = list.map((it, i) => ({
            ...it,
            score: Number(Math.max(0.4, it.score - 0.1).toFixed(2)),
            reason: `Trùng nhiều từ khóa với tài liệu bạn đã tải (${81 - i * 3}%)`,
        }));
    } else if (algo === "content_knn" && tab === "newitem") {
        list = list.sort((a, b) => (b.cold_start ? 1 : 0) - (a.cold_start ? 1 : 0));
    }

    if (list.length < topN) {
        const seen = new Set(list.map((x) => x.id));
        Object.values(tabData.recs).forEach((bucket) => {
            bucket.forEach((item) => {
                if (list.length < topN && !seen.has(item.id)) {
                    seen.add(item.id);
                    list.push({ ...item });
                }
            });
        });
    }

    return list.slice(0, topN);
}

async function loadRecommendations() {
    if (state.activeController) state.activeController.abort();
    const controller = new AbortController();
    state.activeController = controller;
    const seq = ++state.requestSeq;

    el.btnFetchRecs.classList.add("is-loading");
    renderSkeletons(state.topN);

    let recs = [];
    let fromServer = false;
    let apiError = "";
    let latencyMs = null;

    if (state.isBackendOnline) {
        const endpoint =
            `${API_BASE_URL}/recommend/${state.currentTab}` +
            `?user_id=${encodeURIComponent(state.currentUser)}` +
            `&n=${state.topN}` +
            `&algo=${encodeURIComponent(state.algo)}`;
        try {
            const res = await fetch(endpoint, { signal: controller.signal });
            if (res.ok) {
                const data = await res.json();
                recs = data.recommendations || [];
                latencyMs = typeof data.latency_ms === "number" ? data.latency_ms : null;
                fromServer = true;
                updateUserContextInfo(data.profile, false);
            } else {
                const body = await res.json().catch(() => ({}));
                apiError = body.detail || `HTTP ${res.status}`;
            }
        } catch (err) {
            if (err.name === "AbortError") return;
            apiError = err.message || String(err);
        }
    }

    if (seq !== state.requestSeq) return;

    if (!fromServer) {
        if (state.isBackendOnline) {
            showNotice(`Không tải được từ máy chủ (${apiError}) — đang hiện dữ liệu mẫu.`, "error");
        }
        updateUserContextInfo(null, true);
        await new Promise((r) => setTimeout(r, 120));
        if (seq !== state.requestSeq) return;
        recs = getMockRecommendations(state.currentTab, state.currentUser, state.topN, state.algo);
    }

    el.btnFetchRecs.classList.remove("is-loading");
    el.recommendationsGrid.setAttribute("aria-busy", "false");
    el.recommendationsGrid.textContent = "";

    if (!recs || recs.length === 0) {
        el.emptyState.classList.remove("hidden");
        el.resultsCount.textContent = "0 kết quả";
        el.resultsLatency.classList.add("hidden");
        return;
    }

    el.emptyState.classList.add("hidden");

    el.resultsCount.textContent = fromServer ? `${recs.length} gợi ý` : `${recs.length} gợi ý mẫu`;
    if (fromServer && latencyMs !== null) {
        el.resultsLatency.textContent = "";
        el.resultsLatency.append(createIcon("fi-rr-clock"), document.createTextNode(`${latencyMs.toFixed(1)} ms`));
        el.resultsLatency.classList.remove("hidden");
    } else {
        el.resultsLatency.classList.add("hidden");
    }

    const maxScore = Math.max(...recs.map((r) => Number(r.score) || 0), 1);
    const fragment = document.createDocumentFragment();
    recs.forEach((item, index) => {
        fragment.appendChild(createRecommendationCard(item, index + 1, maxScore));
    });
    el.recommendationsGrid.appendChild(fragment);
}

// ==========================================================================
// Dựng thẻ gợi ý (gọn 4 khối, ít chữ, rõ ý)
// ==========================================================================
function elt(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = text;
    return node;
}

function buildScoreInfo(item, domain, batchMaxScore) {
    const val = Number(item.score);
    const isStar = domain === "movie" || domain === "newitem";

    if (isStar && Number.isFinite(val)) {
        return {
            text: `${val.toFixed(2)} / 5`,
            pct: Math.min(100, Math.max(12, (val / 5.0) * 100)),
            icon: "fi-sr-star",
            isStar: true,
        };
    }

    const denom = batchMaxScore > 1 ? batchMaxScore : 1.0;
    const pct = Number.isFinite(val) && val > 0 ? Math.min(100, Math.max(15, (val / denom) * 100)) : 70;
    const displayText =
        Number.isFinite(val) && val <= 1.0 && val > 0
            ? `${Math.round(val * 100)}%`
            : `${Number.isFinite(val) ? val.toFixed(2) : "—"} điểm`;

    return {
        text: displayText,
        pct,
        icon: item.cold_start ? "fi-rr-flame" : "fi-rr-stats",
        isStar: false,
    };
}

function createRecommendationCard(item, rank, batchMaxScore) {
    const domain = state.currentTab;
    const card = elt("article", "rec-card");

    // 1. Top row: #Rank + Kicker/New Badge + Score Pill
    const top = elt("div", "card-top");
    const left = elt("div", "card-left-badges");
    left.appendChild(elt("span", "card-rank", `#${rank}`));

    const isNewProduct =
        domain === "newitem" &&
        (item.cold_start || String(item.description || "").includes("chưa có lịch sử"));

    if (isNewProduct) {
        const badge = elt("span", "card-new-pill");
        badge.append(createIcon("fi-rr-sparkles"), document.createTextNode("Mới ra mắt"));
        left.appendChild(badge);
    } else if (item.cold_start) {
        const badge = elt("span", "card-new-pill");
        badge.append(createIcon("fi-rr-flame"), document.createTextNode("Phổ biến"));
        left.appendChild(badge);
    } else if (item.category) {
        const firstCat = String(item.category).split("|")[0].trim();
        left.appendChild(elt("span", "card-kicker", firstCat));
    }

    const scoreInfo = buildScoreInfo(item, domain, batchMaxScore);
    const scorePill = elt("span", `card-score-pill${scoreInfo.isStar ? " is-star" : ""}`);
    scorePill.append(createIcon(scoreInfo.icon), document.createTextNode(scoreInfo.text));
    if (item.scoreLabel) scorePill.title = String(item.scoreLabel).replace(/★/g, " sao");

    top.append(left, scorePill);

    // 2. Body: Title + Price (chỉ hàng mới) + Tối đa 3 thẻ ngắn (không lặp mô tả sáo rỗng)
    const body = elt("div", "card-body");
    const titleEl = elt("h2", "card-title", item.title || `Mục #${item.id}`);
    titleEl.title = item.title || "";
    body.appendChild(titleEl);

    if (domain === "newitem") {
        const price = extractPriceText(item.description);
        if (price) body.appendChild(elt("div", "card-price", price));
    }

    const tags = (item.tags || []).slice(0, 3);
    if (tags.length > 0) {
        const tagsBox = elt("div", "card-tags");
        tags.forEach((t) => tagsBox.appendChild(elt("span", "tag-chip", String(t))));
        body.appendChild(tagsBox);
    }

    // Thanh mức độ phù hợp mỏng
    const track = elt("div", "score-track");
    const fill = elt("div", "score-fill");
    fill.style.width = `${scoreInfo.pct.toFixed(0)}%`;
    track.appendChild(fill);

    // 3. Lý do gợi ý 1 dòng ngắn gọn, dễ hiểu
    const explain = elt("div", "explain-box");
    const reasonEl = elt("span", "explain-text");
    const formattedReason = formatConcreteReason(item.reason, domain);
    reasonEl.title = formattedReason.replace(/★/g, " sao");
    appendRichText(reasonEl, formattedReason);
    explain.append(createIcon("fi-rr-lightbulb-on explain-icon"), reasonEl);

    // 4. Hành động gọn gàng
    const actions = elt("div", "card-actions");

    const btnSimilar = elt("button", "card-action-btn");
    btnSimilar.type = "button";
    btnSimilar.append(createIcon("fi-rr-layers"), document.createTextNode("Tương tự"));
    btnSimilar.addEventListener("click", () => openSimilarModal(item));
    actions.appendChild(btnSimilar);

    if (domain === "movie") {
        actions.appendChild(createMovieStarRater(item));
    } else if (domain === "document") {
        const group = elt("div", "card-action-group");
        const isSaved = Boolean(state.bookmarkedDocs[item.id]);
        const btnBookmark = elt("button", `card-action-btn${isSaved ? " active" : ""}`);
        btnBookmark.type = "button";
        btnBookmark.append(
            createIcon(isSaved ? "fi-sr-bookmark" : "fi-rr-bookmark"),
            document.createTextNode(isSaved ? "Đã lưu" : "Lưu")
        );
        btnBookmark.addEventListener("click", () => submitDocumentFeedback(item, "bookmark", btnBookmark));

        const btnDownload = elt("button", "card-action-btn");
        btnDownload.type = "button";
        btnDownload.append(createIcon("fi-rr-download"), document.createTextNode("Tải"));
        btnDownload.addEventListener("click", () => submitDocumentFeedback(item, "download", btnDownload));

        group.append(btnBookmark, btnDownload);
        actions.appendChild(group);
    } else if (domain === "newitem") {
        const btnUsers = elt("button", "card-action-btn card-action-primary");
        btnUsers.type = "button";
        btnUsers.append(createIcon("fi-rr-users"), document.createTextNode("Khách phù hợp"));
        btnUsers.addEventListener("click", () => openPotentialUsersModal(item));
        actions.appendChild(btnUsers);
    }

    card.append(top, body, track, explain, actions);
    return card;
}

function createMovieStarRater(item) {
    const rater = elt("div", "star-rater");
    rater.setAttribute("role", "group");
    rater.setAttribute("aria-label", `Đánh giá phim ${item.title}`);

    const current = state.userRatings[item.id] || 0;
    const buttons = [];

    for (let star = 1; star <= 5; star += 1) {
        const btn = elt("button", `star-rate-btn${star <= current ? " filled" : ""}`);
        btn.type = "button";
        btn.title = `Chấm ${star} sao`;
        btn.setAttribute("aria-label", `Chấm ${star} sao`);
        btn.appendChild(createIcon(star <= current ? "fi-sr-star" : "fi-rr-star"));

        btn.addEventListener("mouseenter", () => {
            buttons.forEach((b, idx) => b.classList.toggle("preview", idx < star));
        });
        btn.addEventListener("mouseleave", () => {
            buttons.forEach((b) => b.classList.remove("preview"));
        });
        btn.addEventListener("click", () => submitMovieRating(item, star, buttons));

        buttons.push(btn);
        rater.appendChild(btn);
    }
    return rater;
}

// ==========================================================================
// Ghi nhận tương tác trực tiếp (POST /rating & POST /download)
// ==========================================================================
async function submitMovieRating(item, rating, buttons) {
    state.userRatings[item.id] = rating;
    buttons.forEach((btn, idx) => {
        const filled = idx < rating;
        btn.classList.toggle("filled", filled);
        btn.textContent = "";
        btn.appendChild(createIcon(filled ? "fi-sr-star" : "fi-rr-star"));
    });

    if (!state.isBackendOnline) {
        showToast(`Đã chấm ${rating}/5 sao (chế độ mẫu).`, "warn");
        return;
    }

    try {
        const res = await fetch(`${API_BASE_URL}/rating`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                user_id: String(state.currentUser),
                item_id: Number(item.id),
                rating: Number(rating),
            }),
        });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        showToast(`Đã lưu ${rating}/5 sao cho "${item.title}".`, "success");
    } catch (err) {
        showToast(`Không lưu được đánh giá (${err.message}).`, "error");
    }
}

async function submitDocumentFeedback(item, action, buttonEl) {
    if (action === "bookmark") {
        state.bookmarkedDocs[item.id] = true;
        buttonEl.classList.add("active");
        buttonEl.textContent = "";
        buttonEl.append(createIcon("fi-sr-bookmark"), document.createTextNode("Đã lưu"));
    }

    if (!state.isBackendOnline) {
        showToast(action === "bookmark" ? "Đã lưu tài liệu (chế độ mẫu)." : "Đã ghi nhận lượt tải (chế độ mẫu).", "warn");
        return;
    }

    try {
        const res = await fetch(`${API_BASE_URL}/download`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                user_id: String(state.currentUser),
                item_id: Number(item.id),
                action,
            }),
        });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        showToast("Đã cập nhật lịch sử và làm mới gợi ý.", "success");
        await loadRecommendations();
    } catch (err) {
        showToast(`Không ghi nhận được (${err.message}).`, "error");
    }
}

// ==========================================================================
// Hộp thoại chi tiết (Tương tự, Khách phù hợp, Thống kê)
// ==========================================================================
function openModal(iconClass, title, subtitle) {
    state.lastFocusedElement = document.activeElement;
    el.modalIcon.className = `fi ${iconClass}`;
    el.modalTitle.textContent = title;
    el.modalSubtitle.textContent = subtitle;
    el.modalBody.textContent = "";
    el.detailModal.classList.remove("hidden");
    document.body.style.overflow = "hidden";
    el.btnCloseModal.focus();
}

function closeModal() {
    el.detailModal.classList.add("hidden");
    document.body.style.overflow = "";
    if (state.lastFocusedElement && typeof state.lastFocusedElement.focus === "function") {
        state.lastFocusedElement.focus();
    }
}

async function openSimilarModal(item) {
    const domain = state.currentTab;
    openModal("fi-rr-layers", "Các mục tương tự", item.title);
    el.modalBody.appendChild(elt("p", "modal-item-meta", "Đang tìm mục gần giống nhất..."));

    let similar = [];
    let latency = null;

    if (state.isBackendOnline) {
        try {
            const res = await fetch(
                `${API_BASE_URL}/recommend/item/${encodeURIComponent(item.id)}?domain=${domain}&n=5`
            );
            if (res.ok) {
                const data = await res.json();
                similar = data.similar || [];
                latency = data.latency_ms;
            }
        } catch (_err) {
            // fallback
        }
    }

    if (similar.length === 0) {
        similar = getMockRecommendations(domain, state.currentUser, 8, state.algo)
            .filter((x) => x.id !== item.id)
            .slice(0, 5)
            .map((x, idx) => ({
                title: x.title,
                category: x.category,
                similarity: Number((0.86 - idx * 0.07).toFixed(2)),
            }));
    }

    el.modalBody.textContent = "";
    if (latency !== null) el.modalSubtitle.textContent = `${item.title} · ${latency} ms`;

    const ul = elt("ul", "modal-list");
    similar.forEach((s, idx) => {
        const li = elt("li", "modal-list-item");
        const simPct = Math.round(Math.max(0, Number(s.similarity || 0)) * 100);
        const top = elt("div", "modal-item-top");
        top.append(
            elt("span", "modal-item-title", `#${idx + 1} · ${s.title || s.name}`),
            elt("span", "modal-item-score", `${simPct}%`)
        );
        li.appendChild(top);
        const track = elt("div", "score-track");
        const fill = elt("div", "score-fill");
        fill.style.width = `${Math.min(100, Math.max(8, simPct))}%`;
        track.appendChild(fill);
        li.appendChild(track);
        ul.appendChild(li);
    });
    el.modalBody.appendChild(ul);
}

async function openPotentialUsersModal(item) {
    openModal("fi-rr-users", "Khách hàng phù hợp", item.title);
    el.modalBody.appendChild(elt("p", "modal-item-meta", "Đang tìm khách hàng quan tâm sản phẩm cùng loại..."));

    let users = [];
    let latency = null;

    if (state.isBackendOnline) {
        try {
            const res = await fetch(`${API_BASE_URL}/recommend/new-item?item_id=${encodeURIComponent(item.id)}&k=6`);
            if (res.ok) {
                const data = await res.json();
                users = data.users || [];
                latency = data.latency_ms;
            }
        } catch (_err) {
            // fallback
        }
    }

    if (users.length === 0) {
        users = [
            { user_id: 237, score: 9.25, reason: "Thích sản phẩm cùng phân khúc (khớp 73%)" },
            { user_id: 213, score: 8.71, reason: "Đánh giá cao sản phẩm tương tự (khớp 68%)" },
            { user_id: 366, score: 7.87, reason: "Hay mua phụ kiện cùng nhóm (khớp 64%)" },
            { user_id: 142, score: 7.12, reason: "Thích cùng thương hiệu (khớp 61%)" },
            { user_id: 89, score: 6.54, reason: "Khách quen nhóm sản phẩm này (khớp 58%)" },
        ];
    }

    el.modalBody.textContent = "";
    if (latency !== null) el.modalSubtitle.textContent = `${item.title} · ${latency} ms`;

    const ul = elt("ul", "modal-list");
    users.forEach((u, idx) => {
        const li = elt("li", "modal-list-item");
        const top = elt("div", "modal-item-top");
        top.append(
            elt("span", "modal-item-title", `#${idx + 1} · Khách hàng #${u.user_id}`),
            elt("span", "modal-item-score", `Điểm ${Number(u.score || 0).toFixed(2)}`)
        );
        const reason = String(u.reason || "")
            .replace(/^Thich SP tuong dong/i, "Thích sản phẩm tương tự")
            .replace(/\(cos_sim=([\d.]+)\)/i, (_m, n) => `(khớp ${Math.round(parseFloat(n) * 100)}%)`);
        li.append(top, elt("span", "modal-item-meta", reason));
        ul.appendChild(li);
    });
    el.modalBody.appendChild(ul);
}

async function openMetricsModal() {
    openModal(
        "fi-rr-stats",
        "Thống kê hệ thống",
        state.isBackendOnline ? "Số liệu từ máy chủ đang chạy" : "Số liệu thử nghiệm"
    );

    let liveMetrics = null;
    if (state.isBackendOnline) {
        try {
            const res = await fetch(`${API_BASE_URL}/metrics`);
            if (res.ok) liveMetrics = await res.json();
        } catch (_err) {
            // fallback
        }
    }

    const grid = elt("div", "metrics-grid");
    const runtimeCounts = liveMetrics?.runtime?.table_counts || {};
    const loadSeconds = liveMetrics?.engines?.load_seconds;
    const latencyRows = liveMetrics?.runtime?.latency_by_domain || [];
    const totalReqs = latencyRows.reduce((acc, r) => acc + (Number(r.n_requests) || 0), 0);
    const weightedAvgMs =
        totalReqs > 0
            ? latencyRows.reduce(
                  (acc, r) => acc + (Number(r.avg_latency_ms) || 0) * (Number(r.n_requests) || 0),
                  0
              ) / totalReqs
            : null;

    [
        {
            label: "Máy chủ",
            value: state.isBackendOnline ? "Online" : "Offline",
            sub: loadSeconds !== undefined ? `Khởi động ${loadSeconds}s` : "Chế độ mẫu",
        },
        {
            label: "Lượt gợi ý",
            value: String(runtimeCounts.recommendation_logs ?? 0),
            sub: "Đã ghi nhận",
        },
        {
            label: "Tốc độ tra cứu",
            value: weightedAvgMs !== null ? `${weightedAvgMs.toFixed(1)} ms` : "0.09 ms",
            sub: weightedAvgMs !== null ? "Trung bình thực tế" : "Đo thử nghiệm",
        },
    ].forEach((k) => {
        const card = elt("div", "metric-stat-card");
        card.append(
            elt("span", "metric-stat-label", k.label),
            elt("span", "metric-stat-value", k.value),
            elt("span", "metric-stat-sub", k.sub)
        );
        grid.appendChild(card);
    });
    el.modalBody.appendChild(grid);

    if (latencyRows.length > 0) {
        const heading = elt("h3", "metrics-section-title");
        heading.append(createIcon("fi-rr-clock"), document.createTextNode("Thời gian phản hồi thực tế"));
        el.modalBody.appendChild(heading);

        const tblWrap = elt("div", "table-scroll");
        const tbl = elt("table", "metrics-table");
        tbl.innerHTML = "<thead><tr><th>Miền</th><th>Lượt</th><th>TB (ms)</th><th>Nhanh nhất</th><th>Chậm nhất</th></tr></thead><tbody></tbody>";
        const tbody = tbl.querySelector("tbody");
        const domainName = { movie: "Phim", document: "Tài liệu", product: "Hàng mới" };
        latencyRows.forEach((r) => {
            const tr = document.createElement("tr");
            tr.append(
                elt("td", null, domainName[r.domain] || r.domain),
                elt("td", "num", String(r.n_requests)),
                elt("td", "num", String(r.avg_latency_ms)),
                elt("td", "num", String(r.min_latency_ms)),
                elt("td", "num", String(r.max_latency_ms))
            );
            tbody.appendChild(tr);
        });
        tblWrap.appendChild(tbl);
        el.modalBody.appendChild(tblWrap);
    }

    const benchTitle = elt("h3", "metrics-section-title");
    benchTitle.append(createIcon("fi-rr-chart-histogram"), document.createTextNode("So sánh độ chính xác (Top-10)"));
    el.modalBody.appendChild(benchTitle);

    const benchWrap = elt("div", "table-scroll");
    const benchTable = elt("table", "metrics-table");
    benchTable.innerHTML = "<thead><tr><th>Miền</th><th>Mô hình</th><th>RMSE</th><th>P@10</th><th>NDCG@10</th><th>Độ phủ</th></tr></thead><tbody></tbody>";
    const btbody = benchTable.querySelector("tbody");
    OFFLINE_BENCHMARKS.forEach((b) => {
        const tr = document.createElement("tr");
        tr.append(
            elt("td", null, b.domain),
            elt("td", null, b.model),
            elt("td", "num", b.rmse),
            elt("td", "num", b.p10),
            elt("td", "num", b.ndcg),
            elt("td", "num", b.cov)
        );
        btbody.appendChild(tr);
    });
    benchWrap.appendChild(benchTable);
    el.modalBody.appendChild(benchWrap);
}
