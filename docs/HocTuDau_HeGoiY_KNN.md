# Học từ số 0 để bảo vệ đồ án: Hệ gợi ý KNN

> Tài liệu tự học, viết cho người **chưa biết gì** về hệ gợi ý.
> Mọi con số, công thức, tên hàm trong đây đều lấy từ **mã nguồn thật** của
> đồ án, không phải lý thuyết chung chung. Đọc xong là nói được về hệ thống
> này như người đã viết ra nó.

**Cách dùng:** đọc tuần tự Phần 1 → 9. Phần 10 là bộ câu hỏi bảo vệ, để ôn
lại lúc cuối. Chỗ nào có 🔑 là **phải thuộc**, kiểu gì cũng bị hỏi.

---

## Mục lục

| Phần | Nội dung | Thời gian đọc |
|---|---|---|
| 1 | Hệ gợi ý là gì — hiểu bài toán trước | 20 phút |
| 2 | KNN là gì — giải thích từ số 0 | 30 phút |
| 3 | Các độ đo tương đồng (có ví dụ tính tay) | 60 phút |
| 4 | Ba bài toán và ba module của nhóm | 60 phút |
| 5 | Kiến trúc client – server | 30 phút |
| 6 | Cơ sở dữ liệu | 20 phút |
| 7 | Đánh giá: RMSE, MAE, Precision, Recall, NDCG | 45 phút |
| 8 | Kết quả thực nghiệm và cách giải thích | 45 phút |
| 9 | Lộ trình học 7 ngày | — |
| 10 | 40 câu hỏi bảo vệ kèm đáp án | 90 phút |

---
---

# PHẦN 1 — Hệ gợi ý là gì

## 1.1. Bài toán đời thường

Bạn mở Netflix, nó hiện "Phim dành cho bạn". Bạn mở Shopee, nó hiện "Có thể
bạn thích". Đó là **hệ gợi ý** (recommender system).

Bài toán gốc rất đơn giản:

> Có **N người dùng**, có **M sản phẩm**. Ta biết một số ít cặp (người, sản
> phẩm) đã xảy ra tương tác. Hãy đoán những cặp **chưa** xảy ra.

Hình dung bằng một cái bảng — gọi là **ma trận user–item**:

```
              Phim A   Phim B   Phim C   Phim D
Người 1          5        3        ?        1
Người 2          4        ?        4        1
Người 3          1        1        5        ?
Người 4          ?        2        4        5
```

- Số trong ô = người đó chấm phim đó mấy sao.
- Dấu `?` = **chưa xem**, chính là cái ta cần đoán.

Nhiệm vụ của hệ gợi ý: **điền vào các dấu `?`**, rồi với mỗi người, lấy ra
vài phim có điểm dự đoán cao nhất mà họ chưa xem.

🔑 **Trong code của nhóm, `?` được lưu thành số `0`.** Đây là quy ước cực kỳ
quan trọng, sẽ nói kỹ ở Phần 3.2.

## 1.2. Ba loại phản hồi

Dữ liệu người dùng để lại có 3 dạng, và đồ án này làm **cả ba**:

| Loại | Nghĩa | Ví dụ | Bài toán trong đồ án |
|---|---|---|---|
| **Explicit** (tường minh) | Người dùng **chủ động chấm điểm** | 5 sao cho phim | Gợi ý **phim** |
| **Implicit** (tiềm ẩn) | Suy ra từ **hành vi**, không ai chấm điểm | đã tải tài liệu, đã bookmark | Gợi ý **tài liệu** |
| **Không có gì** (cold-start) | Sản phẩm vừa ra, **chưa ai tương tác** | hàng mới lên kệ | Gợi ý **hàng mới** |

Nói được 3 loại này là đã trả lời được câu "tại sao đồ án lại chia 3 module".

> **Tại sao chia 3 bài toán?**
> Vì mỗi loại phản hồi cần một cách tiếp cận khác nhau. Explicit có điểm số
> nên dùng được Collaborative Filtering. Implicit chỉ có 0/1 nên phải gán
> trọng số theo hành vi. Cold-start không có tương tác nào nên **bắt buộc**
> phải dùng nội dung/đặc trưng sản phẩm. Ba bài toán = ba tình huống thực
> tế mà một hệ gợi ý phải xử lý được.

## 1.3. Hai họ thuật toán

| Họ | Ý tưởng | Câu nói ngắn | Nhược điểm |
|---|---|---|---|
| **Collaborative Filtering** (Lọc cộng tác) | Dựa vào **hành vi của đám đông** | "Người giống bạn đã thích cái này" | Chết với hàng mới (cold-start) |
| **Content-based** (Dựa trên nội dung) | Dựa vào **đặc trưng bản thân sản phẩm** | "Cái này giống cái bạn từng thích" | Chỉ gợi ý quanh quẩn, thiếu bất ngờ |

🔑 Đồ án dùng **CF cho phim**, **content-based cho tài liệu**, và **lai cả
hai (hybrid) cho hàng mới**.

## 1.4. Hai kiểu Collaborative Filtering

CF lại chia làm hai:

**User-based** — "tìm người giống bạn":
> Tìm 30 người có gu giống bạn nhất. Xem họ chấm phim X mấy điểm. Lấy trung
> bình có trọng số → đó là điểm dự đoán của bạn cho phim X.

**Item-based** — "tìm phim giống phim bạn đã thích":
> Tìm 30 phim giống phim X nhất **trong số phim bạn đã chấm**. Lấy điểm bạn
> đã chấm cho chúng, trung bình có trọng số → điểm dự đoán cho X.

| | User-based | Item-based |
|---|---|---|
| So sánh | người ↔ người | phim ↔ phim |
| Ma trận tương đồng | 610 × 610 | 3650 × 3650 |
| Thời gian dựng (đo thật) | **158 ms** | **599 ms** |
| Thời gian truy vấn (đo thật) | **1,003 ms** | **0,086 ms** |
| Ổn định | Gu người thay đổi liên tục | Quan hệ phim ổn định hơn nhiều |

🔑 **Vì sao đồ án chọn item-based làm mặc định?** Vì quan hệ giữa hai bộ phim
gần như không đổi theo thời gian (Star Wars 4 và Star Wars 5 mãi mãi giống
nhau), còn gu một người thì thay đổi liên tục. Thêm nữa, ma trận item–item
tính sẵn một lần lúc khởi động rồi cache lại, nên truy vấn chỉ mất **0,086 ms**
— nhanh gấp **~12 lần** user-based.

---
---

# PHẦN 2 — KNN là gì

## 2.1. Ý tưởng, nói bằng tiếng Việt

**KNN = K-Nearest Neighbors = K láng giềng gần nhất.**

Ý tưởng chỉ có một câu:

> Muốn biết về một đối tượng, hãy nhìn **K đối tượng giống nó nhất**.

Ví dụ ngoài đời: muốn định giá một căn nhà, bạn xem 5 căn gần đó, cùng diện
tích, cùng số phòng, đã bán bao nhiêu. Lấy trung bình. Xong. Đó chính là KNN
với K = 5.

## 2.2. Ba đặc điểm phải thuộc

🔑 **1. KNN là "lazy learning" (học lười).**
Nó **không có pha huấn luyện** theo nghĩa thông thường. Không có tham số
nào được tối ưu, không có hàm mất mát nào được giảm dần. Nó chỉ **ghi nhớ
toàn bộ dữ liệu**, rồi khi có câu hỏi mới thì đi tìm láng giềng.

> Đối lập: "eager learning" như hồi quy tuyến tính hay mạng nơ-ron — học
> xong ra một bộ trọng số, lúc dự đoán thì vứt dữ liệu gốc đi cũng được.

**2. Không tham số (non-parametric).** Không giả định dữ liệu phân bố theo
hình dạng nào. Dữ liệu thế nào thì dùng y như thế.

**3. Chi phí dồn vào lúc dự đoán.** Huấn luyện gần như miễn phí, nhưng mỗi
lần dự đoán phải so sánh với toàn bộ dữ liệu → chậm nếu dữ liệu lớn.

> **Đồ án xử lý nhược điểm 3 thế nào?**
> Tính sẵn **toàn bộ ma trận tương đồng** một lần lúc server khởi động, cache
> trong RAM. Mỗi request chỉ còn là tra bảng + nhân ma trận nhỏ. Đó là lý do
> `/recommend/movie` chỉ mất ~25 ms dù phải so 3650 phim.

## 2.3. KNN cho phân loại vs KNN cho gợi ý

Đa số sách dạy KNN cho **phân loại** (classification):
> 5 láng giềng gần nhất: 3 con mèo, 2 con chó → bỏ phiếu → đoán là **mèo**.

Hệ gợi ý dùng KNN cho **hồi quy có trọng số** (weighted regression):
> 5 phim giống nhất, bạn chấm 5, 4, 4, 3, 5 sao, với độ giống lần lượt
> 0.9, 0.8, 0.7, 0.3, 0.2 → điểm dự đoán = trung bình **có trọng số**.

🔑 Khác biệt: phân loại thì **bỏ phiếu đa số**, gợi ý thì **trung bình có
trọng số theo độ tương đồng**. Láng giềng càng giống thì tiếng nói càng nặng.

## 2.4. Công thức, giải thích từng ký hiệu

### Item-based (mặc định của đồ án)

```
                 Σ (j thuộc N(i))  sim(i,j) × r_uj
    r̂_ui  =   ─────────────────────────────────────
                 Σ (j thuộc N(i))  |sim(i,j)|
```

Đọc từng phần:

| Ký hiệu | Đọc là | Nghĩa |
|---|---|---|
| `r̂_ui` | "r mũ u i" | Điểm **dự đoán** của user `u` cho item `i` |
| `r_uj` | "r u j" | Điểm user `u` **đã chấm thật** cho item `j` |
| `sim(i,j)` | | Độ tương đồng giữa item `i` và item `j` |
| `N(i)` | | Tập **k item giống `i` nhất** mà user `u` **đã chấm** |
| `Σ` | "xích ma" | Tổng |

**Giải thích bằng lời:** lấy từng phim giống phim `i`, nhân độ giống với điểm
bạn đã chấm cho nó, cộng hết lại, rồi chia cho tổng độ giống để chuẩn hóa về
đúng thang 1–5.

**Ví dụ số cụ thể.** Đoán điểm bạn cho phim *Inception*:

| Phim giống Inception | sim | Bạn đã chấm |
|---|---|---|
| The Matrix | 0,9 | 5 |
| Interstellar | 0,8 | 4 |
| Tenet | 0,5 | 3 |

```
         0,9×5 + 0,8×4 + 0,5×3     4,5 + 3,2 + 1,5     9,2
  r̂  =  ───────────────────────  =  ───────────────  =  ───  =  4,18
             0,9 + 0,8 + 0,5              2,2            2,2
```

→ Dự đoán bạn sẽ chấm Inception **4,18 sao**.

> **Tại sao mẫu số lấy trị tuyệt đối |sim|?**
> Vì similarity có thể **âm** (hai phim trái gu nhau). Nếu không lấy trị
> tuyệt đối, một sim = −0,9 sẽ **trừ bớt** mẫu số, làm mẫu nhỏ đi bất
> thường và điểm dự đoán vọt lên vô lý.

### User-based (có khử thiên lệch)

```
                      Σ (v thuộc N(u))  sim(u,v) × (r_vi − μ_v)
    r̂_ui  =  μ_u  +  ──────────────────────────────────────────
                      Σ (v thuộc N(u))  |sim(u,v)|
```

Thêm `μ_u` = **điểm trung bình của user u**.

🔑 **Vì sao phải trừ trung bình?** Vì mỗi người có thói quen chấm điểm khác
nhau. Người A dễ tính, cái gì cũng 4–5 sao. Người B khó tính, hay nhất cũng
chỉ 3 sao. Nếu lấy thẳng điểm của B để đoán cho A thì luôn bị thấp.

Giải pháp: không dùng điểm tuyệt đối, mà dùng **độ lệch so với trung bình của
chính người đó**. B chấm 3 sao mà trung bình của B là 2 → **lệch +1**, nghĩa
là B rất thích. Cộng độ lệch đó vào trung bình của A.

**Trong code:** `src/knn_core.py`, hàm `_predict_user_based()`, dòng
`dev = R[:, items] - user_means_[:, None]` chính là phép trừ `(r_vi − μ_v)`.

## 2.5. Chọn K bằng bao nhiêu?

| K | Hệ quả | Gọi là |
|---|---|---|
| Quá nhỏ (K=1) | Bám sát 1 láng giềng duy nhất, **nhiễu nào cũng ăn vào** | **Overfitting** |
| Quá lớn (K=600) | Gộp cả người không liên quan, kết quả nhạt, ai cũng như ai | **Underfitting** |
| Vừa phải | Cân bằng | ✓ |

🔑 **Số liệu thật của nhóm** (quét K từ 1 đến 51, item-based, cột RMSE — càng
nhỏ càng tốt):

| K | 1 | 5 | 11 | 21 | 31 | 41 | 51 |
|---|---|---|---|---|---|---|---|
| **RMSE** | 1,135 | 0,909 | 0,869 | 0,855 | 0,851 | 0,849 | **0,848** |

Đọc bảng này:
- K = 1 cho RMSE **1,135** — tệ nhất, đúng kiểu overfitting.
- Từ K = 1 đến K = 11, sai số **giảm rất nhanh** (1,135 → 0,869).
- Từ K = 21 trở đi, đường cong **đi ngang**: thêm láng giềng gần như không
  cải thiện nữa (0,855 → 0,848, chỉ 0,007).

🔑 **Đồ án chốt K = 30** (`MOVIE_K` trong `api/main.py` dòng 86). Lý do: nằm
đúng chỗ đường cong bắt đầu bão hòa — lấy gần hết lợi ích về độ chính xác mà
không phải trả thêm chi phí tính toán cho K lớn hơn.

> **Bẫy hay bị hỏi:** "K nào cho RMSE thấp nhất?" → **K = 51** (0,848).
> "Thế sao không chọn 51?" → Vì chênh lệch so với K = 30 chỉ **0,003**, không
> đáng kể về mặt thống kê, trong khi K lớn làm **giảm tính đa dạng** của danh
> sách gợi ý (ai cũng được gợi ý giống nhau) và tốn thêm tính toán. **K = 30
> là điểm đánh đổi hợp lý**, không phải điểm tối ưu tuyệt đối của riêng RMSE.

---
---

# PHẦN 3 — Các độ đo tương đồng

File: `src/similarity.py` (561 dòng, chủ sở hữu: Hoàng)

Đây là **phần dễ bị hỏi sâu nhất**. Phải nắm chắc.

## 3.1. Vì sao cần "độ đo"?

KNN phải biết "giống nhau" nghĩa là gì mới tìm được láng giềng. Mỗi đối tượng
được biểu diễn thành một **vector số**, rồi so sánh hai vector.

Có hai cách nghĩ:
- **Khoảng cách** (distance): càng **nhỏ** càng giống. VD: Euclidean.
- **Tương đồng** (similarity): càng **lớn** càng giống. VD: Cosine.

🔑 KNN trong đồ án luôn chọn **k láng giềng có similarity LỚN nhất**. Nên mọi
độ đo khoảng cách phải đổi sang similarity trước, bằng công thức:

```
    sim = 1 / (1 + d)
```

Hàm `distance_to_similarity()`. Kiểm chứng: d=0 → sim=1 (trùng khít);
d=1 → sim=0,5; d=3 → sim=0,25. Hàm đơn điệu giảm, luôn nằm trong (0, 1].

## 3.2. 🔑 QUY ƯỚC VỀ SỐ 0 — phần quan trọng nhất của cả đồ án

Trong đồ án có **hai loại ma trận**, và số `0` mang **hai nghĩa hoàn toàn
khác nhau**:

| Loại ma trận | Số 0 nghĩa là | Ví dụ |
|---|---|---|
| **Ma trận RATING** (user × item) | **"CHƯA đánh giá"** — dữ liệu khuyết | Chưa xem phim đó |
| **Ma trận ĐẶC TRƯNG** (item × feature) | **Giá trị thật, bằng 0** | TF-IDF của từ không xuất hiện |

Vì thế `similarity.py` chia hàm làm **hai nhóm**, gọi nhầm nhóm là **sai
logic chứ không báo lỗi** — chương trình vẫn chạy, vẫn ra số, nhưng số đó
vô nghĩa:

| Nhóm 1 — cho ma trận ĐẶC TRƯNG | Nhóm 2 — cho ma trận RATING |
|---|---|
| `cosine()` | `cosine_masked()` |
| `euclidean()` | `pearson()` |
| `manhattan()` | `adjusted_cosine()` |
| `minkowski()` | `jaccard()` |
| `hamming()` | |

**Vì sao gọi nhầm là tai hại?** Dùng `cosine()` thường trên ma trận rating
tức là coi **"chưa xem" = "chấm 0 điểm"**. Mà 0 điểm là điểm **thấp nhất có
thể** (thang 0,5–5,0). Nghĩa là bạn đang nói "mọi phim tôi chưa xem đều là
phim tôi ghét cay ghét đắng". Hai người chưa xem cùng 3000 phim sẽ được coi
là **cực kỳ giống nhau** chỉ vì cùng... không xem.

🔑 Đây là **lỗi kinh điển số 1** khi làm hệ gợi ý. Trong `similarity.py` có
hẳn self-test `[5]` chứng minh `cosine_masked()` cho kết quả **khác hẳn**
`cosine()` trên cùng một ma trận rating.

**Cách giải quyết:** dùng **mặt nạ** (mask). Chỉ tính trên các ô mà **cả hai**
cùng có dữ liệu:

```python
M = (R != 0).astype(float)   # mặt nạ: 1 = đã đánh giá, 0 = chưa
n = M @ M.T                  # n[u,v] = số item mà cả u và v đều đã đánh giá
```

## 3.3. Bảng chọn độ đo

| Bài toán | Hàm nên dùng | Vì sao |
|---|---|---|
| Gợi ý phim, **user-based** | `pearson(R)` | Khử thói quen chấm điểm cao/thấp của từng người |
| Gợi ý phim, **item-based** | `adjusted_cosine(R)` | Khử thiên lệch user khi so hai phim |
| Gợi ý **tài liệu** (TF-IDF) | `cosine(X)` | Chuẩn cho vector thưa, nhiều chiều |
| Gợi ý **hàng mới** | `cosine(X)` sau chuẩn hóa | Đặc trưng sản phẩm là giá trị thật |
| Dữ liệu **nhị phân** | `jaccard(X)` | Đã tải / chưa tải |
| Minh họa lý thuyết | `euclidean`, `manhattan`, `minkowski` | Chương 1 báo cáo |

## 3.4. Cosine Similarity

```
                      x · y
    sim(x,y)  =  ───────────────
                   ‖x‖ × ‖y‖
```

**Ý nghĩa hình học:** cosine của **góc** giữa hai vector. Nó đo **hướng**,
**không đo độ dài**.

| Góc | cos | Nghĩa |
|---|---|---|
| 0° | 1 | Cùng hướng hoàn toàn — giống hệt |
| 45° | 0,707 | Khá giống |
| 90° | 0 | Vuông góc — không liên quan |
| 180° | −1 | Ngược hướng hoàn toàn |

**Ví dụ tính tay** (lấy từ self-test `[4]`):
- `x = (1,0)`, `y = (0,1)` → vuông góc → `sim = 0`
- `x = (1,1)`, `y = (2,2)` → cùng hướng (dài gấp đôi nhưng **không sao**) → `sim = 1`
- `x = (1,0)`, `y = (1,1)` → góc 45° → `sim = 1/√2 = 0,707`

🔑 **Vì sao cosine hợp với văn bản?** Một tài liệu 10 trang và một tài liệu
1 trang cùng nói về KNN thì vector TF-IDF **cùng hướng** nhưng **độ dài rất
khác**. Cosine bỏ qua độ dài → vẫn nhận ra chúng cùng chủ đề. Euclidean thì
sẽ nói chúng rất xa nhau. Đó là lý do module tài liệu dùng cosine.

**Trường hợp biên:** hàng toàn 0 → similarity = 0 với mọi hàng (không phải
NaN). Code dùng `np.maximum(norm, EPS)` với `EPS = 1e-12` để chống chia cho 0.

## 3.5. Pearson Correlation — 🔑 CÓ VÍ DỤ TÍNH TAY

```
                     Σ (r_ui − μ_u)(r_vi − μ_v)
  sim(u,v) = ─────────────────────────────────────────────
              √[Σ (r_ui − μ_u)²] × √[Σ (r_vi − μ_v)²]
```

🔑 **Hai điểm tinh tế mà giám khảo rất hay hỏi:**

1. Mọi tổng **chỉ chạy trên `I_uv`** = tập item mà **cả hai** đã đánh giá.
2. `μ_u` là trung bình của u **TRÊN TẬP `I_uv` ĐÓ**, không phải trung bình
   trên toàn bộ phim u đã xem. (Đúng theo định nghĩa Pearson, giống thư viện
   Surprise.)

### Ví dụ tính tay đầy đủ

Dùng ma trận 5×5 trong self-test của `similarity.py` (cũng là ví dụ Chương 1
của báo cáo). Số 0 = chưa xem:

```
          P0   P1   P2   P3   P4
User0      5    3    0    1    4
User1      4    0    4    1    0
User2      1    1    5    0    2
User3      0    2    4    5    1
User4      5    4    0    2    0
```

**Tính `sim(User0, User4)`:**

**Bước 1 — tìm item đồng đánh giá.**
User0 đã xem: P0, P1, P3, P4. User4 đã xem: P0, P1, P3.
→ `I_uv = {P0, P1, P3}` (3 item).

**Bước 2 — lấy điểm trên tập đó.**
- `a` = User0 trên {P0,P1,P3} = `(5, 3, 1)`
- `b` = User4 trên {P0,P1,P3} = `(5, 4, 2)`

**Bước 3 — tính trung bình TRÊN TẬP NÀY.**
- `μ_a = (5+3+1)/3 = 3,0`
- `μ_b = (5+4+2)/3 = 3,667`

> ⚠️ Chú ý: trung bình toàn bộ của User0 là **3,25** (gồm cả P4), nhưng ở
> đây ta dùng **3,0**. Đây đúng là chỗ hay sai.

**Bước 4 — trừ trung bình (mean-centering).**
- `a − μ_a = (2,0 ; 0,0 ; −2,0)`
- `b − μ_b = (1,333 ; 0,333 ; −1,667)`

**Bước 5 — tử số.**
`2,0×1,333 + 0×0,333 + (−2,0)×(−1,667) = 2,667 + 0 + 3,333 = 6,0`

**Bước 6 — mẫu số.**
- `√(2² + 0² + (−2)²) = √8 = 2,828`
- `√(1,333² + 0,333² + 1,667²) = √4,667 = 2,160`
- Tích: `2,828 × 2,160 = 6,110`

**Bước 7 — kết quả.**
```
    sim(U0, U4) = 6,0 / 6,110 = 0,982
```

→ Rất giống nhau. Hợp lý: cả hai đều thích P0 nhất, rồi P1, và chê P3.

**Ma trận Pearson đầy đủ (code chạy ra):**

```
         U0       U1       U2       U3       U4
U0    1.000    1.000    0.000   -0.996    0.982
U1    1.000    1.000    0.000   -1.000    1.000
U2    0.000    0.000    1.000    0.839    0.000
U3   -0.996   -1.000    0.839    1.000   -1.000
U4    0.982    1.000    0.000   -1.000    1.000
```

Đọc ma trận này:
- `sim(U0,U3) = −0,996`: **trái gu hoàn toàn**. U0 thích P0 (5 sao), U3 chưa
  xem P0 nhưng thích P3 (5 sao) — cái mà U0 chỉ cho 1 sao.
- `sim(U0,U2) = 0`: **không phải vì ghét nhau**, mà vì `min_support`. Xem dưới.
- Đường chéo = 1: ai cũng giống chính mình.
- Ma trận **đối xứng**: `sim(u,v) = sim(v,u)`.

### 🔑 min_support — cái bẫy của dữ liệu thưa

Code có tham số `min_support` (mặc định 2, production dùng **5**).

**Vấn đề:** hai người chỉ trùng **đúng 1 phim**, cả hai cùng chấm 5 sao.
Pearson sẽ ra **1,0 — giống nhau tuyệt đối**. Nhưng đó là **ngẫu nhiên**,
không có cơ sở thống kê gì cả.

**Giải pháp:** cặp nào có số ô đồng đánh giá < `min_support` thì **trả về 0**.

Trong code: `ok = (den > EPS) & (n >= max(min_support, 2))`

Trong `MovieRecommender`, `min_support = 5`: một cặp phim phải có ít nhất **5
lượt đồng đánh giá** mới được tính tương đồng.

> Self-test `[9]` kiểm tra đúng việc này: ma trận `[[5,0,0],[5,0,0]]` chỉ
> trùng 1 ô → Pearson trả về **0**, không phải 1.

### 🔑 Một mẹo cài đặt đáng khoe

Pearson theo định nghĩa phải lặp qua **từng cặp** user → với 610 user là
186.000 cặp → rất chậm trong Python.

Code **khai triển đại số** để vector hóa hoàn toàn, chỉ còn **4 phép nhân ma
trận**:

```
  num = Σ(r_u·r_v) − [Σr_u × Σr_v] / n
  den = √{ [Σr_u² − (Σr_u)²/n] × [Σr_v² − (Σr_v)²/n] }
```

```python
n      = M @ M.T       # số ô đồng đánh giá
sum_u  = R0 @ M.T      # tổng điểm u trên tập đồng đánh giá
sum_uv = R0 @ R0.T     # tổng tích
sq_u   = (R0**2) @ M.T # tổng bình phương
```

→ **Nhanh hơn hàng trăm lần.** Và self-test `[11]` đối chiếu bản vector hóa
với bản vòng lặp viết thẳng theo định nghĩa trên ma trận 30×20 ngẫu nhiên,
sai lệch < 1e-9. Đây là điểm cộng rất lớn khi bảo vệ: **có chứng minh tính
đúng đắn của tối ưu**.

## 3.6. Adjusted Cosine — độ đo cho item-based

```
                  Σ (u thuộc U_ij)  (r_ui − μ_u)(r_uj − μ_u)
  sim(i,j) = ───────────────────────────────────────────────────
              √[Σ (r_ui − μ_u)²] × √[Σ (r_uj − μ_u)²]
```

🔑 **Khác biệt mấu chốt so với Pearson:** trừ đi `μ_u` — **trung bình của
USER**, chứ không phải trung bình của item.

**Vì sao?** Ta đang so **hai bộ phim**, nhưng nguồn gây nhiễu lại nằm ở
**người chấm**. Người dễ tính cho cả hai phim 5 sao. Cosine thường sẽ nói hai
phim đó rất giống nhau — nhưng thực ra chỉ vì **gặp đúng người dễ tính**.
Trừ đi trung bình của từng người thì nhiễu đó biến mất.

**Lưu ý bộ nhớ** (ghi rõ trong docstring): kết quả là ma trận **item × item**.
MovieLens có 9.700 phim → ma trận ~750 MB. Vì vậy **bắt buộc phải lọc** bớt
phim ít lượt chấm trước khi gọi. Đó là việc của `preprocess.py`.

🔑 Production lọc: `min_user = 10`, `min_item = 30` → còn **595 user × 881 phim**.

## 3.7. Jaccard — cho dữ liệu nhị phân

```
    J(A,B) = |A ∩ B| / |A ∪ B|
```

Chỉ quan tâm **có / không**, không quan tâm mức độ.

**Ví dụ tính tay** (self-test `[6]`):
- Hàng 0 = `(1,1,0,0)` → tập {item0, item1}
- Hàng 1 = `(1,0,1,0)` → tập {item0, item2}
- Giao = {item0} → 1 phần tử. Hợp = {item0,item1,item2} → 3 phần tử.
- `J = 1/3 = 0,333`

Dùng cho phản hồi tiềm ẩn: 1 = đã tải, 0 = chưa tải.

## 3.8. Các độ đo khoảng cách

| Tên | Công thức | Ví dụ tính tay (self-test `[7]`) |
|---|---|---|
| **Euclidean** (L2) | `√Σ(xᵢ−yᵢ)²` | `(0,0)` → `(3,4)` = **5** (tam giác 3-4-5) |
| **Manhattan** (L1) | `Σ\|xᵢ−yᵢ\|` | `(0,0)` → `(3,4)` = `3+4` = **7** |
| **Minkowski** | `(Σ\|xᵢ−yᵢ\|^p)^(1/p)` | p=1 → Manhattan; p=2 → Euclidean |
| **Hamming** | Số vị trí **khác nhau** | `(1,0,1,1)` vs `(1,1,0,1)` = **2** |

🔑 **Minkowski là dạng tổng quát**: p = 1 ra Manhattan, p = 2 ra Euclidean.
Thuộc câu này là trả lời được "quan hệ giữa ba độ đo đó là gì".

> **Vì sao gọi là Manhattan?** Vì ở khu Manhattan (New York), đường kẻ ô vuông,
> đi taxi không thể cắt chéo qua tòa nhà mà phải đi theo cạnh. Còn gọi là
> *taxicab distance* hoặc *city-block distance*.

**Mẹo tối ưu trong code Euclidean:** dùng hằng đẳng thức
`‖x−y‖² = ‖x‖² + ‖y‖² − 2·x·y`
để đưa về phép nhân ma trận (nhanh), thay vì lặp từng cặp.

---
---

# PHẦN 4 — Ba bài toán, ba module

## 4.0. Nhân dùng chung

Trước khi vào từng module, phải hiểu **cả ba đều xây trên 2 lớp dùng chung**
trong `src/knn_core.py` (771 dòng, chủ sở hữu: Hoàng, chốt từ Tuần 2):

| Lớp | Dùng cho | Ai dùng |
|---|---|---|
| **`KNNIndex`** | KNN trên ma trận **đặc trưng** (content-based) | Linh (tài liệu), Hùng (hàng mới) |
| **`KNNRecommender`** | KNN **dự đoán rating** (collaborative filtering) | Hoàng (phim), Hùng (nhánh CF) |

🔑 **Đây là điểm cộng thiết kế đáng nói khi bảo vệ:** thuật toán KNN chỉ được
viết **một lần duy nhất**. Ba module khác nhau về bài toán, về loại dữ liệu,
về độ đo — nhưng **không ai viết lại KNN**. Tránh trùng lặp code và tránh
chuyện ba người cài ba kiểu rồi kết quả không so sánh được với nhau.

### Cơ chế rút lui (fallback) — 🔑 hay bị hỏi

`KNNRecommender` **không bao giờ trả về NaN**. Khi không đủ láng giềng, nó
rút lui theo thứ tự:

```
trung bình của item  →  trung bình của user  →  trung bình toàn cục
```

Code: `_predict_item_based()`, biến `fallback`. Nhờ vậy hàm **luôn** trả về
một số hợp lệ trong thang điểm.

### Tối ưu `_topk_along`

Để lấy k láng giềng lớn nhất, code dùng `np.argpartition` (độ phức tạp
**O(n)**) chứ không phải `np.argsort` (**O(n log n)**). Vì ta chỉ cần biết
"k phần tử lớn nhất là ai", **không cần** chúng được sắp xếp đầy đủ.

---

## 4.1. Module 1 — Gợi ý PHIM (Collaborative Filtering)

**File:** `src/rec_movie.py` · **Chủ sở hữu:** Hoàng · **Tuần 3**

### Dữ liệu
**MovieLens ml-latest-small**: `ratings.csv` (userId, movieId, rating 0,5–5,0,
timestamp) và `movies.csv` (movieId, title, genres).

### Tiền xử lý — lọc k-core

```python
for _ in range(5):                     # lặp 5 vòng cho ổn định
    df = df[user có >= min_user lượt]
    df = df[phim có >= min_item lượt]
```

🔑 **Vì sao phải lặp 5 vòng?** Vì lọc phim có thể làm một user tụt xuống dưới
ngưỡng (user đó chỉ chấm toàn phim hiếm), rồi lọc user lại làm phim tụt
xuống. Lặp vài vòng để đạt trạng thái **ổn định** (k-core).

**Production:** `min_user=10`, `min_item=30` → ma trận **595 × 881**.
**Thực nghiệm:** lọc nhẹ hơn → **610 × 3650**, 72.236 train / 18.038 test.

### Cấu hình production

| Tham số | Giá trị | Ở đâu |
|---|---|---|
| `k` | **30** | `MOVIE_K`, `api/main.py:86` |
| `metric` mặc định | `adjusted_cosine` | item-based |
| `metric` biến thể 2 | `pearson` | user-based |
| `min_support` | **5** | `rec_movie.py` |
| `rating_range` | **(0,5 — 5,0)** | kẹp điểm dự đoán |

### Hai biến thể người dùng chọn được trên giao diện
1. **Item-based KNN · Adjusted Cosine** (mặc định)
2. **User-based KNN · Pearson Correlation**

### Giải thích gợi ý (Explainable AI)
Mỗi thẻ phim đều kèm `reason`, ví dụ:
> *"36 người có gu gần bạn đã xem phim này"*

🔑 Đây là **yêu cầu bắt buộc của đồ án**: gợi ý phải **giải thích được**,
không được là hộp đen.

---

## 4.2. Module 2 — Gợi ý TÀI LIỆU (Content-based, implicit)

**File:** `src/rec_document.py` · **Chủ sở hữu:** Linh · **Tuần 3**

### Pipeline 4 bước

```
Corpus (tiêu đề + tóm tắt + từ khóa)
   ↓  TF-IDF (max_features=5000, ngram_range=(1,2))
   ↓  TruncatedSVD (50 chiều — LSA)
   ↓  KNNIndex (metric="cosine", k=10, min_sim=0.05)
   ↓  Gợi ý cá nhân hóa + giải thích
```

### 🔑 Ba biến thể, mặc định là bản LAI

| Khóa `algo` | Mô tả | Vai trò |
|---|---|---|
| **`implicit_hybrid`** | **Implicit-CF + TF-IDF Hybrid KNN** | **MẶC ĐỊNH** — biến thể duy nhất vượt baseline |
| `svd_cosine` | TF-IDF + TruncatedSVD(50) + Cosine | Đối chứng: nội dung thuần có giảm chiều |
| `tfidf_cosine` | TF-IDF thuần + Cosine | Đối chứng: nội dung thuần không giảm chiều |

Pipeline ở trên mô tả **nhánh nội dung**. Bản mặc định lấy ma trận tương đồng
đó rồi **trộn thêm tín hiệu đồng tải** — chi tiết ở mục 8.3. Lý do phải lai:
content thuần cho P@10 = 0,0231, **thua cả Most-Popular** (0,1343); bản lai
đạt **0,1800**.

### 🔑 TF-IDF là gì

**TF-IDF = Term Frequency × Inverse Document Frequency.**

```
    TF-IDF(t, d)  =  tf(t,d)  ×  log( N / df(t) )
                      ▲              ▲
                      │              └─ từ t hiếm đến mức nào trong cả kho
                      └─ từ t xuất hiện mấy lần trong tài liệu d
```

**Ý nghĩa bằng lời:** một từ **quan trọng** với tài liệu khi nó xuất hiện
**nhiều trong tài liệu đó** nhưng **hiếm trong các tài liệu khác**.

**Ví dụ:** từ "và", "của" xuất hiện trong **mọi** tài liệu → `df` rất lớn →
`log(N/df) ≈ 0` → **TF-IDF ≈ 0** → tự động bị loại. Còn từ "KNN" chỉ có trong
vài tài liệu → `df` nhỏ → `log(N/df)` lớn → **TF-IDF cao** → đó mới là từ
đặc trưng.

🔑 Vẻ đẹp của TF-IDF: **tự động loại từ vô nghĩa** mà không cần danh sách
stopwords thủ công.

**`ngram_range=(1,2)`** nghĩa là lấy cả **từ đơn** ("máy", "học") lẫn **cặp
từ liền nhau** ("máy học"). Quan trọng vì "máy học" là một khái niệm, khác
hẳn "máy" + "học" rời rạc.

**Thực tế:** 400 tài liệu → **1.746 đặc trưng** TF-IDF (chưa chạm trần 5.000).

### 🔑 TruncatedSVD / LSA

**Vấn đề:** ma trận TF-IDF rất **thưa** (đa số ô = 0) và **nhiều chiều**
(1.746 cột). Hai tài liệu cùng chủ đề nhưng dùng **từ đồng nghĩa khác nhau**
("xe hơi" vs "ô tô") sẽ có cosine = 0 — máy tưởng chúng không liên quan.

**Giải pháp:** **TruncatedSVD** nén 1.746 chiều xuống **50 chiều "khái niệm"
tiềm ẩn**. Gọi là **LSA — Latent Semantic Analysis** (phân tích ngữ nghĩa
tiềm ẩn). Từ đồng nghĩa hay đi cùng nhau sẽ bị gom về cùng một chiều.

**Lợi ích kép:** (1) bắt được quan hệ ngữ nghĩa, (2) ma trận nhỏ đi → nhanh
hơn. Thời gian dựng SVD đo thật: **83,78 ms**.

> **Vì sao là TruncatedSVD chứ không phải PCA?** Vì PCA phải trừ trung bình
> trước, làm **mất tính thưa** của ma trận → tốn bộ nhớ khủng khiếp.
> TruncatedSVD làm việc **trực tiếp trên ma trận thưa**.

### 🔑 Phản hồi tiềm ẩn (Implicit Feedback)

Không ai chấm sao cho tài liệu. Ta phải **suy ra mức quan tâm từ hành vi**:

`IMPLICIT_WEIGHTS` trong `src/rec_document.py`:

| Hành vi | Trọng số | Diễn giải |
|---|---|---|
| `view` (xem online) | **0,5** | Có thể chỉ lướt qua |
| `download` (tải về) | **1,0** | Mốc chuẩn |
| `bookmark` (đánh dấu) | **2,5** | Chủ động lưu lại → quan tâm thật |
| `cite` (trích dẫn) | **3,0** | Tín hiệu mạnh nhất |

> ⚠️ **PHÁT HIỆN — nên biết trước khi bị hỏi:** bảng trọng số trong
> `src/db.py` (`DOWNLOAD_WEIGHTS`) lại là `view 0.5, download 1.0,
> **bookmark 2.0**` và **không có `cite`**. Hai file **lệch nhau ở
> bookmark (2,5 vs 2,0)**.
>
> Nếu bị hỏi, trả lời thật: tầng CSDL chỉ nhận 3 hành vi mà giao diện có thể
> sinh ra nên dùng bảng rút gọn, còn tầng mô hình có thêm `cite` cho dữ liệu
> học thuật. **Đây là điểm cần đồng bộ lại.** Thừa nhận thẳng thắn tốt hơn
> nhiều so với bị bắt bài.

### Công thức gợi ý

```
                Σ (h thuộc H)  w_h × sim(d, h)
    score(d) = ─────────────────────────────────
                Σ (h thuộc H)  w_h
```

với `H` = tập tài liệu user đã tương tác, `w_h` = trọng số hành vi.

Code (`KNNIndex.recommend`):
```python
score = (S * w[:, None]).sum(axis=0) / max(w.sum(), EPS)
score[rows] = -np.inf     # loại tài liệu đã tải khỏi gợi ý
```

### 🔑 Vì sao tài liệu "có hiệu lực ngay" còn phim thì không?

Đây là câu **rất hay bị hỏi** và đồ án trả lời được rõ ràng:

| | `POST /rating` (phim) | `POST /download` (tài liệu) |
|---|---|---|
| Có hiệu lực ngay? | **KHÔNG** | **CÓ** |
| Vì sao | Gợi ý dựa trên **ma trận tương đồng item–item tính sẵn lúc khởi động**. Tính lại cho mỗi lượt chấm sẽ mất vài giây/request | Gợi ý dựng từ **lịch sử tương tác đọc tại thời điểm request**, ma trận tài liệu không đổi |

🔑 Đây là **lựa chọn thiết kế có chủ đích** (huấn luyện lại theo chu kỳ
offline), **không phải thiếu sót**. Phải nói rõ như vậy.

**Đã kiểm chứng thật:** user mới bookmark tài liệu Toán ứng dụng #042 →
gợi ý **đổi ngay** từ danh sách phổ biến sang 5 tài liệu Toán ứng dụng, kèm
lý do *"độ tương đồng nội dung 99,0%"*.

---

## 4.3. Module 3 — Gợi ý HÀNG MỚI (Cold-Start, Hybrid)

**File:** `src/rec_newitem.py` · **Chủ sở hữu:** Hùng · **Tuần 3**

### 🔑 Bài toán cold-start

> Sản phẩm **vừa lên kệ**, **chưa ai mua**, **chưa ai đánh giá**.
> Collaborative Filtering **bó tay hoàn toàn** — không có hàng nào trong ma
> trận rating để mà lọc.

**Giải pháp:** không nhìn vào tương tác (vì không có), mà nhìn vào **đặc
trưng bản thân sản phẩm**.

### Xây vector đặc trưng

`_build_item_features()` ghép 5 khối, mỗi khối có **trọng số riêng**:

| # | Khối | Mã hóa | Trọng số |
|---|---|---|---|
| 1 | Danh mục (category) | one-hot | **2,0** |
| 2 | Thương hiệu (brand) | one-hot | **1,0** |
| 3 | Thẻ (tags) | multi-hot × **IDF** | **1,2** |
| 4 | Giá (price) | min-max về [0,1] | **0,8** |
| 5 | Năm ra mắt | min-max về [0,1] | **0,4** |

Cuối cùng **chuẩn hóa L2** toàn vector → cosine similarity chỉ còn đo **hướng**.

🔑 **Vì sao category nặng nhất (2,0)?** Vì hai sản phẩm **cùng danh mục** (cùng
là điện thoại) chắc chắn liên quan hơn hai sản phẩm chỉ **cùng năm ra mắt**.
Trọng số thể hiện **mức độ quan trọng** của từng loại đặc trưng.

🔑 **Vì sao tags nhân thêm IDF?** Cùng ý tưởng TF-IDF: thẻ `chinh-hang` gần
như sản phẩm nào cũng có → không phân biệt được gì → IDF thấp. Thẻ `gaming`
chỉ vài sản phẩm có → IDF cao → đáng giá hơn nhiều.

```python
idf = np.log((1.0 + n_items) / (1.0 + df_counts)) + 1.0
```

### 🔑 Hybrid Switching — trái tim của module

Không phải trộn hai mô hình, mà **chọn một trong hai tùy tình huống**:

```python
n_inter = số lượt tương tác của sản phẩm
is_cold = n_inter < cold_threshold        # cold_threshold = 5

if is_cold:
    → Content-based KNN     (dựa vào đặc trưng)
else:
    → Item-based CF KNN     (dựa vào hành vi, chính xác hơn)
```

> **Switching vs Weighted:** *Weighted hybrid* lấy
> `α × CF + (1−α) × Content` — luôn trộn cả hai.
> *Switching hybrid* **chọn hẳn một cái** theo điều kiện. Đồ án dùng
> **Switching**, vì với hàng mới thì phần CF **không chỉ yếu mà vô nghĩa**
> (không có dữ liệu), trộn vào chỉ làm nhiễu.

**Nhánh lạnh — Content-based:**
```
          Σ sim_content(i,j) × r_uj
    r̂ = ───────────────────────────
             Σ sim_content(i,j)
```

**Nhánh ấm — Item-CF mean-centered:**
```
                  Σ sim_CF(i,j) × (r_uj − r̄_j)
    r̂ = r̄_i  +  ──────────────────────────────
                       Σ sim_CF(i,j)
```

**Nhánh dự phòng thứ 3:** nếu sản phẩm "ấm" nhưng **không có CF overlap nào
dương**, code tự rút về content-based (`content_knn_sparse_fallback`). Tức là
có **3 nhánh**, không phải 2.

### 🔑 Chi tiết `score_raw` — rất đáng khoe

Công thức mean-centered **có thể cho kết quả > 5**. Nếu kẹp trần về 5,0 ngay
thì **mọi mục đều hiện 5.00 và mất hoàn toàn thứ tự xếp hạng**.

Giải pháp: giữ **hai số**
- `score_raw` — điểm thô, **dùng để xếp hạng**
- `score` — điểm đã kẹp về [1, 5], **chỉ dùng để hiển thị**

Thấy rõ trên giao diện: *"Điểm dự đoán: 5.00 / 5.0 ★ (điểm gốc 5.71, dùng để
xếp hạng)"*. Đây là chi tiết thể hiện người viết **hiểu sâu vấn đề**, không
chỉ copy công thức.

### Hai chiều gợi ý

🔑 Module này làm được **cả hai chiều** — khác hẳn hai module kia:

| Chiều | Endpoint | Dùng khi |
|---|---|---|
| **User → Item** | `/recommend/newitem?user_id=5` | Gợi ý sản phẩm cho khách |
| **Item → User** | `/recommend/new-item?item_id=310` | **Hàng mới ra, tìm ai sẽ mua** → gửi email marketing |

Chiều thứ hai là **giá trị kinh doanh thật**: tung sản phẩm mới, hệ thống chỉ
ra ngay 10 khách hàng tiềm năng nhất kèm lý do.

### Cấu hình production
`cold_threshold=5`, `k_neighbors=15`, **500 sản phẩm**, **10.477 tương tác**.

---
---

# PHẦN 5 — Kiến trúc client – server

## 5.1. Sơ đồ tổng thể

```
┌─────────────────────────────┐
│  CLIENT (trình duyệt)       │
│  client/index.html          │   HTML + CSS + JavaScript thuần
│  client/app.js              │   KHÔNG dùng framework
│  client/style.css           │
│  http://localhost:5500      │
└──────────────┬──────────────┘
               │  HTTP/JSON  (fetch API, CORS)
               ▼
┌─────────────────────────────┐
│  SERVER (FastAPI + uvicorn) │
│  api/main.py  (1261 dòng)   │
│  http://localhost:8000      │
│                             │
│  3 engine nạp sẵn lúc khởi  │
│  động (~3 giây):            │
│   • MovieRecommender        │
│   • DocumentRecommender ×2  │
│   • NewItemRecommender      │
└──────┬───────────────┬──────┘
       │               │
       ▼               ▼
┌─────────────┐  ┌──────────────┐
│ src/ (KNN)  │  │ SQLite       │
│ knn_core    │  │ data/mmt.db  │
│ similarity  │  │ 8 bảng       │
└─────────────┘  └──────────────┘
```

## 5.2. 🔑 Vì sao chọn client – server?

Đây là đồ án môn **Mạng máy tính**, nên phần này **chắc chắn bị hỏi**:

1. **Tách biệt mối quan tâm** — client lo hiển thị, server lo tính toán.
2. **Tài nguyên tính toán nằm ở server** — ma trận tương đồng item–item nặng
   hàng trăm MB, không thể tải về trình duyệt.
3. **Một server phục vụ nhiều client** — web, mobile, script đều gọi chung
   một API.
4. **Bảo vệ dữ liệu và mô hình** — client không nhìn thấy dữ liệu gốc.
5. **Giao thức chuẩn** — HTTP/JSON, ai cũng gọi được.

## 5.3. Vòng đời server (lifespan)

```python
@asynccontextmanager
async def lifespan(app):
    DB = Database(...)        # mở CSDL
    ENGINES = _load_engines() # nạp 3 mô hình (~3s)
    yield                     # ← server phục vụ request ở đây
    DB.close()                # dọn khi tắt
```

🔑 **Vì sao nạp mô hình lúc khởi động chứ không nạp theo request?** Vì nạp mất
~3 giây. Nếu nạp mỗi lần có request thì mỗi người dùng phải chờ 3 giây. Nạp
sẵn một lần → mọi request sau đó chỉ còn **1–250 ms**.

**Chi tiết chống lỗi đáng chú ý:** vòng lặp nạp 3 engine có `try/except`
**riêng cho từng engine**. Một engine chết thì **hai engine kia vẫn chạy**,
lỗi được ghi vào `errors` và báo qua `/health`. Server **không sập toàn bộ**
vì một module hỏng.

## 5.4. Bảng endpoint đầy đủ

| # | Method | Endpoint | Chức năng |
|---|---|---|---|
| — | GET | `/` | Thông tin service + danh sách thuật toán |
| — | GET | `/health` | Trạng thái 3 engine |
| — | GET | `/users?domain=` | Danh sách user demo |
| **1** | GET | `/recommend/{domain}?user_id=&n=&algo=` | **Gợi ý top-N cho user** |
| **2** | GET | `/recommend/user/{user_id}?domain=&n=` | Gợi ý theo user (dạng path) |
| **3** | GET | `/recommend/item/{item_id}?domain=&n=` | **Tìm item tương tự** |
| **4** | POST | `/rating` | **Ghi nhận chấm sao** (explicit) |
| **5** | POST | `/download` | **Ghi nhận lượt tải** (implicit) |
| — | GET | `/recommend/new-item?item_id=` | **Item → User** (tìm khách tiềm năng) |
| — | GET | `/metrics` | Thống kê độ trễ, số bảng |
| — | GET | `/docs` | Swagger UI tự sinh |

Mọi endpoint đều có bản `/api/...` song song (tương thích ngược).

## 5.5. Xử lý lỗi (đã kiểm chứng thật)

| Tình huống | Mã HTTP | Thông báo |
|---|---|---|
| `domain=anime` | **422** | `String should match pattern '^(movie\|document\|newitem)$'` |
| `n=999` | **422** | `Input should be less than or equal to 50` |
| `algo=bogus` | **400** | `Chọn một trong: item_based, user_based` |
| `item_id=999999` | **404** | `Không có movieId 999999` |
| `rating=9` | **422** | `Input should be less than or equal to 5` |
| `action=xyz` | **422** | `Chỉ nhận ('view','download','bookmark')` |

🔑 FastAPI dùng **Pydantic** để tự kiểm tra kiểu và khoảng giá trị → trả **422
Unprocessable Entity** tự động, lập trình viên không phải viết tay.

## 5.6. CORS

```python
app.add_middleware(CORSMiddleware, allow_origins=["*"], ...)
```

🔑 **CORS = Cross-Origin Resource Sharing.** Trình duyệt **mặc định chặn**
JavaScript ở trang `localhost:5500` gọi sang `localhost:8000` — vì **khác
cổng là khác origin**. Không bật CORS thì giao diện **không gọi được API**.

> `allow_origins=["*"]` cho phép **mọi** nguồn. Chấp nhận được với đồ án
> trong mạng nội bộ; **lên production phải giới hạn** đúng domain.

## 5.7. Client

**Công nghệ:** HTML + CSS + **JavaScript thuần** (vanilla JS), không framework.

**Cơ chế phát hiện server:**
```javascript
fetch(`${API_BASE_URL}/`, { signal: AbortSignal.timeout(1500) })
```
- Gọi được → badge xanh **"Backend FastAPI: Sẵn sàng"**
- Timeout 1,5 giây → badge đỏ **"Chế độ Demo (Offline Mockup)"** + cảnh báo
  rõ *"Toàn bộ số liệu dưới đây là DỮ LIỆU MÔ PHỎNG"*

🔑 Thiết kế tốt: khi mất server vẫn demo được giao diện, và **nói thật** với
người xem rằng số liệu là giả.

**Nạp thuật toán động:** server công bố danh sách biến thể ở `/`, client đọc
`info.algorithms` và tự dựng dropdown. → Thêm thuật toán mới ở server thì
giao diện **tự có thêm mục**, không phải sửa code client.

> ⚠️ **Hạn chế đã kiểm chứng:** `client/app.js` chỉ có **3 lệnh `fetch`, tất
> cả đều là GET**. Giao diện **chưa gọi** `POST /rating` và `POST /download`.
> Hai endpoint đó chạy tốt (có test phủ) nhưng **chỉ demo được qua `/docs`**.
> Biết trước để không bị bất ngờ.

---
---

# PHẦN 6 — Cơ sở dữ liệu

**File:** `src/db.py` (596 dòng) · **SQLite** · `data/mmt.db`

## 6.1. Tám bảng

| Bảng | Cột chính | Vai trò |
|---|---|---|
| `users` | user_id, external_id, **domain**, username, segment | Người dùng |
| `movies` | movie_id, title, genres, release_year | Phim |
| `movie_ratings` | rating_id, user_id, movie_id, rating, rated_at | Chấm sao (explicit) |
| `products` | product_id, name, category, brand, price_vnd, price_minmax, price_zscore, tags, **is_new_item** | Sản phẩm |
| `product_interactions` | user_id, product_id, interaction_type, rating | Tương tác SP |
| `documents` | doc_id, title, category, tags, abstract, file_type | Tài liệu |
| `document_interactions` | user_id, doc_id, **action_type**, **weight** | Tương tác TL (implicit) |
| `recommendation_logs` | domain, query_mode, target_id, algorithm, top_k, result_ids, **latency_ms** | Nhật ký để tính `/metrics` |

## 6.2. 🔑 Bốn chi tiết thiết kế hay bị hỏi

**1. `UNIQUE(domain, external_id)` trên bảng `users`**

Cùng một `external_id = "9999"` nhưng **domain khác nhau thì là hai người
khác nhau**. Đã kiểm chứng: POST `/rating` cho user "9999" → internal id **1**;
POST `/download` cho **cùng** user "9999" → internal id **2**.

> **Vì sao?** Vì user số 5 của MovieLens và user số 5 của kho tài liệu là hai
> tập dữ liệu **độc lập hoàn toàn**, không có lý do gì để coi là một người.

**2. `movie_ratings` CÓ `UNIQUE(user_id, movie_id)` — dùng upsert**

Một người chấm lại cùng một phim = **sửa điểm cũ**, không phải thêm dòng mới.

**3. `document_interactions` KHÔNG có UNIQUE — mỗi lượt một dòng**

> **Vì sao ngược lại?** Vì tải **cùng một tài liệu nhiều lần** là **tín hiệu
> mạnh hơn** tải một lần. Giữ từng lượt để tích lũy trọng số. Còn chấm sao
> lại thì chỉ là **đổi ý**, không phải thích gấp đôi.

🔑 Cặp 2–3 này là ví dụ rất đẹp: **ràng buộc CSDL phản ánh ngữ nghĩa bài
toán**, không phải áp dụng máy móc.

**4. `PRAGMA foreign_keys = ON`**

SQLite **mặc định TẮT** kiểm tra khóa ngoại (lý do tương thích ngược). Phải
bật tường minh mỗi kết nối. Có test riêng kiểm tra điều này.

## 6.3. Kiểm tra ràng buộc ở tầng CSDL

```sql
rating REAL NOT NULL CHECK (rating >= 0.5 AND rating <= 5.0)
action_type TEXT NOT NULL CHECK (action_type IN ('view','bookmark','download'))
domain TEXT NOT NULL CHECK (domain IN ('movie','product','document','global'))
weight REAL NOT NULL CHECK (weight > 0)
```

🔑 **Kiểm tra hai tầng:** Pydantic chặn ở tầng API, `CHECK` chặn ở tầng CSDL.
Nếu ai đó ghi thẳng vào DB không qua API, ràng buộc vẫn giữ được dữ liệu sạch.

## 6.4. Vì sao SQLite?

| Ưu | Nhược |
|---|---|
| Không cần cài server riêng | Ghi đồng thời kém |
| Toàn bộ CSDL = **1 file**, dễ nộp bài | Không phù hợp tải lớn |
| Có sẵn trong Python, không thêm phụ thuộc | |
| Đủ cho quy mô đồ án | |

## 6.5. 🔑 Vì sao các bảng dữ liệu rỗng?

`/metrics` cho thấy `users: 0, movies: 0, documents: 0...` — **đây KHÔNG phải
lỗi**.

**Kiến trúc dữ liệu của đồ án:**
- Mô hình nạp từ **file CSV** trong `data/raw/` lúc khởi động.
- SQLite **chỉ dùng để ghi phản hồi phát sinh lúc chạy** (rating, download)
  và **nhật ký gợi ý**.

Nên `recommendation_logs` có vài trăm dòng (log các request thật) còn các
bảng dữ liệu gốc thì rỗng. Phải biết để khỏi lúng túng khi bị chỉ vào.

---
---

# PHẦN 7 — Đánh giá

**File:** `src/evaluate.py` (191 dòng) · **Chủ sở hữu:** Hùng · Tuần 2–3

Chia hai nhóm: đo **sai số dự đoán điểm** và đo **chất lượng xếp hạng**.

## 7.1. Nhóm 1 — Sai số dự đoán

### RMSE — Root Mean Squared Error
```
    RMSE = √[ (1/n) × Σ (yᵢ − ŷᵢ)² ]
```

### MAE — Mean Absolute Error
```
    MAE = (1/n) × Σ |yᵢ − ŷᵢ|
```

🔑 **Khác nhau chỗ nào?** RMSE **bình phương** sai số nên **phạt nặng các sai
số lớn**. MAE coi mọi sai số như nhau.

**Ví dụ quyết định:** hai mô hình cùng có MAE = 1,0
- Mô hình A: sai đều đều 1 sao ở mọi dự đoán → **RMSE = 1,0**
- Mô hình B: đa số đúng, nhưng thỉnh thoảng sai **3 sao** → **RMSE ≈ 1,7**

→ MAE nói hai mô hình **như nhau**; RMSE nói **A tốt hơn hẳn**. Với hệ gợi ý,
A tốt hơn thật: gợi ý sai lệch hẳn 3 sao làm người dùng **mất lòng tin**.

🔑 **Luôn đúng: RMSE ≥ MAE.** Hai số bằng nhau chỉ khi mọi sai số giống hệt.

## 7.2. Nhóm 2 — Chất lượng xếp hạng

### Precision@K — Độ chính xác
```
    P@K = (số item đúng trong top-K) / K
```
> *"Trong 10 cái tôi gợi ý, có mấy cái trúng?"*

### Recall@K — Độ bao phủ
```
    R@K = (số item đúng trong top-K) / (tổng số item user thực sự thích)
```
> *"Trong tất cả cái user thích, tôi tóm được mấy cái?"*

**Ví dụ:** user thích 20 phim. Hệ gợi ý 10 phim, trúng 4.
- `P@10 = 4/10 = 0,40`
- `R@10 = 4/20 = 0,20`

🔑 **Đánh đổi:** gợi ý **nhiều** → Recall tăng, Precision giảm. Gợi ý **ít mà
chắc** → Precision tăng, Recall giảm.

### NDCG@K — có tính đến THỨ TỰ

```
              K      relᵢ                        DCG@K
    DCG@K =   Σ   ───────────       NDCG@K =  ─────────
             i=1   log₂(i+1)                   IDCG@K
```

🔑 **Vì sao cần NDCG?** Precision và Recall **không quan tâm thứ tự**. Hai
danh sách sau có **Precision bằng nhau** nhưng chất lượng khác hẳn:

| | Vị trí 1 | 2 | 3 | ... | 10 | P@10 |
|---|---|---|---|---|---|---|
| Danh sách A | ✓ | ✓ | ✓ | | ✗ | 0,3 |
| Danh sách B | ✗ | ✗ | ✗ | | ✓✓✓ | 0,3 |

Người dùng **nhìn từ trên xuống**, A rõ ràng tốt hơn. NDCG bắt được điều đó
nhờ **chia cho `log₂(i+1)`** — vị trí càng thấp, đóng góp càng ít.

**Ví dụ chiết khấu:** hạng 1 → `log₂2 = 1` (giữ nguyên 100%); hạng 3 →
`log₂4 = 2` (còn 50%); hạng 7 → `log₂8 = 3` (còn 33%).

**IDCG** = DCG của danh sách **lý tưởng** (mọi item đúng xếp trên đầu) → chia
cho nó để chuẩn hóa về **[0, 1]**, so sánh được giữa các user.

## 7.3. Nhóm 3 — Ngoài độ chính xác

### Coverage@K — độ phủ danh mục
```
    Coverage = (số item xuất hiện trong ít nhất 1 danh sách top-K) / (tổng số item)
```

🔑 Coverage thấp = hệ thống chỉ gợi ý đi gợi ý lại vài món hot → **"hiệu ứng
bong bóng"**, hàng dài đuôi (long tail) không bao giờ được nhìn thấy.

### Intra-List Diversity (ILD@K) — độ đa dạng trong danh sách
```
    ILD = 1 − (trung bình sim(i,j) của mọi cặp trong top-K)
```

🔑 Gợi ý 10 phim Marvel đều "chính xác" nhưng **nhàm chán**. ILD cao = danh
sách phong phú.

> **Vì sao nhóm đo cả Coverage và Diversity?** Vì **độ chính xác không phải
> tất cả**. Một hệ gợi ý chỉ chăm chăm tối ưu RMSE sẽ gợi ý toàn phim bom tấn
> ai cũng thích — đúng nhưng **vô dụng**. Đo thêm hai chỉ số này cho thấy
> nhóm hiểu bài toán ở tầm **hệ thống thật**, không chỉ tầm bài tập.

---
---

# PHẦN 8 — Kết quả thực nghiệm

**File:** `experiments/run_experiments.py` → `experiments/results/`

## 8.1. Quy mô

| | Giá trị |
|---|---|
| MovieLens sau lọc | **610 user × 3.650 phim** |
| Train / Test | **72.236 / 18.038** (chia theo **thời gian**) |
| Tài liệu | **400 tài liệu**, 1.746 đặc trưng TF-IDF |
| Sản phẩm | **500 sản phẩm**, 10.477 tương tác, 39 item holdout |

🔑 **Vì sao chia theo thời gian chứ không ngẫu nhiên?** Vì ngẫu nhiên gây
**rò rỉ dữ liệu tương lai** (data leakage): mô hình được học từ hành vi tháng
12 rồi đi dự đoán hành vi tháng 6 — thực tế không bao giờ có chuyện đó. Chia
theo thời gian **mô phỏng đúng tình huống thật**: học quá khứ, dự đoán tương lai.

## 8.2. Bảng 1 — So sánh độ đo (k = 21)

| Kiến trúc | Độ đo | RMSE ↓ | MAE ↓ | P@10 ↑ | NDCG@10 ↑ | Coverage ↑ |
|---|---|---|---|---|---|---|
| User-based | Cosine | 0,8565 | 0,6526 | 0,2070 | 0,2655 | 0,0753 |
| User-based | Pearson | 0,8566 | 0,6546 | 0,1606 | 0,2076 | 0,0611 |
| User-based | Adjusted-Cosine | 0,8831 | 0,6723 | 0,1874 | 0,2467 | 0,0874 |
| User-based | Euclidean | 0,8606 | 0,6592 | 0,1650 | 0,2097 | 0,0499 |
| User-based | Manhattan | 0,8597 | 0,6582 | 0,1716 | 0,2168 | 0,0523 |
| **Item-based** | **Cosine** | **0,8307** | **0,6348** | **0,2209** | **0,2900** | 0,1616 |
| Item-based | Pearson | 0,8682 | 0,6634 | 0,0767 | 0,0951 | **0,3414** |
| Item-based | Adjusted-Cosine | 0,8551 | 0,6552 | 0,1061 | 0,1284 | 0,2474 |
| Item-based | Euclidean | 0,8565 | 0,6561 | 0,1621 | 0,2088 | 0,2362 |
| Item-based | Manhattan | 0,8544 | 0,6539 | 0,1772 | 0,2258 | 0,2296 |

### 🔑🔑 ĐIỂM NÓNG NHẤT — phải chuẩn bị kỹ

**Item-based + Cosine thắng tất cả về độ chính xác** (RMSE 0,8307; P@10 0,2209).
Nhưng **API lại đặt mặc định là `adjusted_cosine`** (RMSE 0,8551 — kém hơn).

**Đây gần như chắc chắn bị hỏi.** Cách trả lời trung thực và đầy đủ:

> "Về lý thuyết, Adjusted Cosine là độ đo chuẩn cho item-based vì nó khử được
> thiên lệch thói quen chấm điểm của từng người. Nhưng thực nghiệm trên
> MovieLens của nhóm cho thấy **Cosine lại tốt hơn về RMSE và các chỉ số xếp
> hạng**.
>
> Giải thích: sau khi lọc `min_user=10, min_item=30`, tập dữ liệu còn lại khá
> **đồng nhất** — toàn user tích cực và phim phổ biến. Thiên lệch thói quen
> chấm điểm trong nhóm này **vốn đã nhỏ**, nên lợi ích của việc trừ trung
> bình không bù lại được phần **mất mát thông tin** do mean-centering trên
> ma trận thưa gây ra.
>
> Mặt khác, Adjusted Cosine cho **Coverage 0,2474** so với **0,1616** của
> Cosine — tức là **phủ được nhiều phim hơn 50%**, ít bị hiệu ứng bong bóng
> hơn. Mặc định hiện tại ưu tiên tính đa dạng và sự nhất quán với lý thuyết.
>
> Nếu ưu tiên độ chính xác thuần túy thì nên đổi mặc định sang Cosine — và
> đó là một cải tiến cụ thể nhóm sẽ làm tiếp."

🔑 Trả lời như vậy **mạnh hơn nhiều** so với giả vờ không có mâu thuẫn. Nó cho
thấy nhóm **đọc được kết quả của chính mình**.

### Nhận xét khác rút ra từ bảng
1. **Item-based nhìn chung tốt hơn user-based** về RMSE và Coverage.
2. **Pearson + Item-based rất tệ về Precision (0,0767)** nhưng **Coverage cao
   nhất (0,3414)** — đánh đổi rõ rệt giữa chính xác và đa dạng.
3. **Manhattan chậm nhất** (5.526 ms so với 1.416 ms của Cosine) vì không
   đưa được về phép nhân ma trận như Euclidean.

## 8.3. Bảng 2 — So với baseline

| Miền | Mô hình | RMSE ↓ | P@10 ↑ | NDCG@10 ↑ |
|---|---|---|---|---|
| **Phim** | Random | 1,8362 | 0,0060 | 0,0059 |
| **Phim** | Most-Popular | 0,9434 | 0,1307 | 0,1708 |
| **Phim** | User-KNN (Pearson, k=39) | 0,8559 | 0,1674 | 0,2192 |
| **Phim** | Item-KNN (Adj-Cos, k=1) | 1,1352 | 0,1131 | 0,1539 |
| **Phim** | **Item-KNN (Cosine, k=21)** | **0,8307** | **0,2209** | **0,2900** |
| **Hàng mới** | Random | 1,8603 | 0,0462 | 0,0501 |
| **Hàng mới** | Most-Popular | 1,1604 | 0,0154 | 0,0111 |
| **Hàng mới** | **Content-KNN Hybrid (k=37)** | **0,8198** | **0,1410** | **0,1597** |
| **Tài liệu** | Random | — | 0,0100 | 0,0182 |
| **Tài liệu** | Most-Popular | — | **0,1551** | 0,3597 |
| **Tài liệu** | TF-IDF Cosine KNN | — | 0,0203 | 0,0336 |
| **Tài liệu** | TF-IDF + SVD(100) KNN | — | 0,0209 | 0,0321 |
| **Tài liệu** | **Implicit-CF + TF-IDF Hybrid** | — | **0,1571** | **0,3638** |

### 🔑 Vì sao phải có baseline?

**Random** = gợi ý bừa → **sàn tuyệt đối**. Không hơn được nó thì mô hình vô dụng.
**Most-Popular** = gợi ý món hot nhất cho mọi người → **sàn thực tế**, không
cá nhân hóa gì cả nhưng **rất khó vượt**.

🔑 Một mô hình chỉ có giá trị khi **vượt được Most-Popular**. Nếu thua, nghĩa
là toàn bộ công sức cá nhân hóa **không đem lại gì** so với việc treo bảng xếp
hạng.

### 🔑🔑 ĐIỂM YẾU LỚN NHẤT — phải biết trước

**Miền tài liệu: TF-IDF Cosine KNN cho P@10 = 0,0203, trong khi Most-Popular
được 0,1551.** Tức là **mô hình content-based thua baseline gần 8 lần**.

Chỉ **Hybrid (0,1571)** mới nhỉnh hơn Most-Popular (0,1551) — và chỉ hơn **1,3%**.

### ✅ Nhóm đã xử lý điểm yếu này

🔑 **Đây giờ là điểm mạnh, không còn là điểm yếu — phải nói rõ như vậy.**

Trước đây mặc định của API là `svd_cosine` (content thuần — chính là biến thể
yếu). Nhóm đã **cài bản lai vào tầng phục vụ** (`DocumentHybridRecommender`
trong `src/rec_document.py`) và **đặt nó làm mặc định**.

**Kiểm chứng lại trên holdout 80/20 chia theo thời gian:**

| Mô hình miền tài liệu | P@10 ↑ | R@10 ↑ | NDCG@10 ↑ | Coverage@10 |
|---|---|---|---|---|
| Content thuần (`svd_cosine`) | 0,0231 | 0,0479 | 0,0358 | **0,8775** |
| Most-Popular (baseline) | 0,1343 | 0,2950 | 0,2394 | 0,0250 |
| **Hybrid (mặc định mới)** | **0,1800** | **0,3926** | **0,3978** | 0,5175 |

→ Hybrid **gấp 7,8 lần** content thuần và **hơn Most-Popular 34%** về
Precision, NDCG **hơn 66%**, mà Coverage vẫn **gấp 20 lần** Most-Popular.

**Cách trả lời khi bị hỏi:**

> "Đúng, content-based thuần thua Most-Popular — và nhóm đã xử lý.
>
> **Nguyên nhân thua:** dữ liệu tài liệu là **sinh mô phỏng**, nội dung các
> tài liệu trong cùng một chủ đề gần như giống hệt nhau về từ vựng. TF-IDF vì
> thế **không phân biệt được** tài liệu nào trong chủ đề đó đáng gợi ý hơn —
> nó chỉ biết chúng cùng chủ đề. Trong khi tập 'liên quan' dùng để chấm điểm
> lại bị chi phối bởi **độ phổ biến**, nên Most-Popular thắng dễ.
>
> **Cách khắc phục:** bổ sung tín hiệu **đồng tải** (implicit item-CF) để bù
> đúng chỗ TF-IDF thiếu, rồi trộn hai nguồn theo tỉ lệ **0,85 CF / 0,15 nội
> dung**. Bản lai này hiện là **mặc định** của API, đạt **P@10 = 0,1800** —
> hơn Most-Popular 34% chứ không còn thua.
>
> **Vẫn giữ được ưu điểm của content:** Coverage 0,5175 so với 0,0250 của
> Most-Popular, tức **phủ gấp 20 lần** — hệ thống vừa chính xác hơn vừa không
> rơi vào hiệu ứng bong bóng.
>
> Hai biến thể cũ (`svd_cosine`, `tfidf_cosine`) vẫn giữ nguyên trong hệ
> thống làm **đối chứng**, chọn được trên giao diện."

### 🔑 Bản lai hoạt động thế nào

```
sim_lai(i,j) = 0,85 × max(sim_CF(i,j), 0) + 0,15 × max(sim_nội_dung(i,j), 0)
```

- **`sim_CF`** — cosine giữa các **cột** của ma trận (người dùng × tài liệu).
  Hai tài liệu giống nhau nếu **cùng một nhóm người hay tải cả hai**. Mỗi
  lượt vào ma trận dưới dạng **`log1p(weight)`**, không phải weight thô: một
  người tải đi tải lại 20 lần không có nghĩa họ thích gấp 20 lần, log1p nén
  biên độ nhưng giữ nguyên thứ tự.
- **`sim_nội_dung`** — chính ma trận cosine TF-IDF/SVD đã có sẵn, **không fit
  lại**, nên bản lai chỉ tốn thêm **~0,1 giây** lúc khởi động.
- Chỉ giữ **21 láng giềng** mạnh nhất mỗi tài liệu, phần còn lại coi như 0 —
  cắt nhiễu từ đuôi tương đồng yếu.
- Điểm gợi ý: `score(c) = Σ log1p(w_j) × sim_lai_topk(c, j)` với `j` chạy
  trên lịch sử của người dùng.

**Lời giải thích cũng đổi theo tín hiệu nào thắng:**
- Thắng nhờ CF → *"Người đã tải 'X' thường tải tiếp tài liệu này (mức đồng tải: 42,1%)"*
- Thắng nhờ nội dung → *"Vì bạn đã quan tâm đến 'X' (độ tương đồng nội dung: 99,0%)"*

> **Vì sao chọn alpha = 0,85?** Đó là tỉ lệ đã dùng trong
> `experiments/run_experiments.py` và là tỉ lệ sinh ra con số 0,1571 trong
> bảng 2. Giữ nguyên để **số liệu báo cáo và số liệu lúc chạy thật khớp nhau**.

### Điểm sáng cần nhấn mạnh

🔑 **Module cold-start là thành công rõ ràng nhất:**
- Content-KNN Hybrid: **RMSE 0,8198**
- Most-Popular: **RMSE 1,1604**
- → **Tốt hơn 29%**

Và P@10 = **0,1410** so với Most-Popular **0,0154** — **gấp hơn 9 lần**.

> **Điều thú vị:** với hàng mới, **Most-Popular còn tệ hơn Random** về
> Precision (0,0154 vs 0,0462). Rất hợp lý — hàng mới **theo định nghĩa**
> chưa phổ biến, nên chiến lược "gợi ý món hot" hoàn toàn không áp dụng được.
> Đây là **minh chứng đanh thép** cho sự cần thiết của module cold-start.

## 8.4. Độ trễ (đo thật)

| Phép đo | Thời gian |
|---|---|
| Dựng ma trận tương đồng **user–user** | 158,45 ms |
| Dựng ma trận tương đồng **item–item** | 599,27 ms |
| Truy vấn user-based KNN | 1,003 ms |
| **Truy vấn item-based KNN (đã cache)** | **0,086 ms** |
| Dựng SVD cho tài liệu | 83,78 ms |
| Truy vấn cold-start | 0,393 ms |

🔑 **Đọc bảng này:** item–item dựng **lâu gấp ~4 lần** user–user (599 vs 158 ms)
vì ma trận lớn hơn nhiều (3650² vs 610²). **Nhưng** truy vấn lại **nhanh gấp
~12 lần** (0,086 vs 1,003 ms).

→ **Đánh đổi kinh điển: trả giá một lần lúc khởi động, lãi mãi mãi về sau.**
Đây chính là lý do thiết kế nạp mô hình ở `lifespan`.

**Độ trễ API end-to-end đo thật khi chạy hệ thống:**

| Miền | Trung bình | Nhận xét |
|---|---|---|
| document | **~1,3 ms** | Nhanh nhất — chỉ 400 tài liệu, 50 chiều |
| movie | **~25 ms** | Ma trận đã cache |
| newitem | **~250 ms** | **Chậm nhất, gấp ~200 lần document** |

> ⚠️ Nếu bị hỏi vì sao `newitem` chậm: vì mỗi request phải **tính lại điểm dự
> đoán cho cả 500 sản phẩm**, mỗi sản phẩm đi qua nhánh hybrid riêng (kiểm
> tra cold/warm, chọn nhánh, tính trung bình có trọng số) — **không cache sẵn
> được như ma trận item–item** của phim. Đây là điểm còn tối ưu được.

## 8.5. Kiểm thử

| File test | Số test | Phạm vi |
|---|---|---|
| `test_hoang_api_db.py` | **34** | API + CSDL |
| `test_linh_modules.py` | **10** | Tiền xử lý + tài liệu |
| `test_integration_and_edges.py` | **6** | Tích hợp + biên |
| `test_hung_modules.py` | **4** | Đánh giá + cold-start |
| **Tổng** | **54** | **Toàn bộ PASS** |

Thêm vào đó, `similarity.py` có **self-test 11 nhóm** đối chiếu bản vector hóa
với bản vòng lặp viết thẳng theo định nghĩa.

🔑 Nói được "nhóm có **54 test tự động**, tất cả đều pass, cộng với self-test
đối chiếu công thức" là một điểm cộng đáng kể.

---
---

# PHẦN 9 — Lộ trình học 7 ngày

| Ngày | Nội dung | Việc phải làm |
|---|---|---|
| **1** | Phần 1 + 2 | Vẽ lại ma trận user–item ra giấy. Tự tính ví dụ Inception (4,18). |
| **2** | Phần 3.1 → 3.5 | **Tính tay** `sim(U0,U4) = 0,982` **không nhìn tài liệu**. Chạy self-test của `similarity.py`. |
| **3** | Phần 3.6 → 3.8 + Phần 4.0, 4.1 | Mở `src/knn_core.py`, đọc `_predict_item_based()`. Đối chiếu từng dòng với công thức. |
| **4** | Phần 4.2 + 4.3 | Giải thích được TF-IDF và Hybrid Switching **bằng lời, không công thức**. |
| **5** | Phần 5 + 6 | **Chạy hệ thống thật.** Mở `/docs`, bấm thử từng endpoint. Xem response JSON. |
| **6** | Phần 7 + 8 | Học thuộc bảng số. Chuẩn bị kỹ **2 điểm nóng** ở 8.2 và 8.3. |
| **7** | Phần 10 | Tự trả lời 40 câu, **nói thành tiếng**. Câu nào ấp úng thì quay lại phần tương ứng. |

### Lệnh chạy hệ thống

Bật server API:

```powershell
.venv\Scripts\python.exe -m uvicorn api.main:app --port 8000
```

Bật giao diện (mở cửa sổ PowerShell thứ hai):

```powershell
.venv\Scripts\python.exe scripts\serve_client.py 5500
```

Chạy toàn bộ kiểm thử API và CSDL:

```powershell
.venv\Scripts\python.exe tests\test_hoang_api_db.py
```

Xem self-test các độ đo (có sẵn ví dụ tính tay):

```powershell
.venv\Scripts\python.exe src\similarity.py
```

Sau đó mở trình duyệt: giao diện ở `http://localhost:5500`, tài liệu API ở
`http://localhost:8000/docs`.

---
---

# PHẦN 10 — 40 câu hỏi bảo vệ kèm đáp án

## A. Câu hỏi nền tảng (1–8)

**1. Hệ gợi ý là gì?**
> Hệ thống dự đoán mức độ quan tâm của người dùng với các sản phẩm họ **chưa
> tương tác**, từ đó đưa ra danh sách top-N. Về bản chất là bài toán **điền
> vào các ô trống** của ma trận user–item.

**2. KNN là gì? Vì sao gọi là "lazy learning"?**
> K-Nearest Neighbors: dự đoán cho một đối tượng dựa trên **K đối tượng giống
> nó nhất**. Gọi là "lười" vì **không có pha huấn luyện** — không tối ưu tham
> số nào, chỉ ghi nhớ dữ liệu rồi tính toán lúc có truy vấn.

**3. Vì sao chọn KNN mà không phải Matrix Factorization hay Deep Learning?**
> Ba lý do: (1) **Đề tài là "Tìm hiểu thuật toán KNN"** — tự cài đặt KNN
> được điểm cao hơn gọi thư viện; (2) KNN **giải thích được tự nhiên** —
> chỉ thẳng ra láng giềng nào đóng góp, đáp ứng yêu cầu Explainable AI của
> đồ án; (3) **không cần GPU, không cần huấn luyện lâu**, phù hợp quy mô và
> thời gian 6 tuần.

**4. Ưu nhược điểm của KNN?**
> **Ưu:** đơn giản, dễ giải thích, không cần huấn luyện, không giả định phân
> bố dữ liệu.
> **Nhược:** chậm khi dữ liệu lớn, tốn bộ nhớ (phải giữ toàn bộ dữ liệu), kém
> với dữ liệu thưa, **chết với cold-start**.
> **Nhóm khắc phục:** cache ma trận tương đồng lúc khởi động (giải quyết tốc
> độ), lọc k-core (giải quyết thưa), module hybrid riêng (giải quyết cold-start).

**5. Phân biệt Collaborative Filtering và Content-based.**
> CF dựa trên **hành vi đám đông** ("người giống bạn đã thích"), không cần
> biết sản phẩm là gì. Content-based dựa trên **đặc trưng sản phẩm** ("cái
> này giống cái bạn từng thích"). CF chết với hàng mới; Content-based thì gợi
> ý quanh quẩn, thiếu bất ngờ.

**6. Phân biệt user-based và item-based.**
> User-based tìm **người giống nhau** (ma trận 610×610). Item-based tìm **sản
> phẩm giống nhau** (ma trận 3650×3650). Đồ án mặc định item-based vì quan hệ
> giữa hai phim **ổn định theo thời gian**, còn gu người thay đổi liên tục;
> thêm nữa truy vấn item-based đã cache chỉ mất **0,086 ms** so với **1,003 ms**.

**7. Explicit và implicit feedback khác nhau thế nào?**
> Explicit = người dùng **chủ động chấm điểm** (5 sao). Implicit = **suy ra từ
> hành vi** (đã tải, đã bookmark). Implicit nhiều dữ liệu hơn nhưng **mơ hồ
> hơn** — tải về chưa chắc đã thích, và **không có tín hiệu tiêu cực** (không
> tải không có nghĩa là ghét).

**8. Cold-start là gì? Có mấy loại?**
> Vấn đề thiếu dữ liệu lịch sử. **Ba loại:** (1) **item mới** — sản phẩm vừa
> ra chưa ai mua; (2) **user mới** — người vừa đăng ký; (3) **hệ thống mới**.
> Đồ án xử lý loại 1 bằng module content-based hybrid, và loại 2 bằng **rút
> lui về Most-Popular** (đã kiểm chứng thật).

## B. Câu hỏi về độ đo (9–16)

**9. 🔑 Vì sao số 0 trong ma trận rating lại nguy hiểm?**
> Vì 0 nghĩa là **"chưa đánh giá"**, nhưng nếu dùng hàm cosine thường thì nó
> bị hiểu là **"chấm 0 điểm"** — mức thấp nhất thang 0,5–5,0. Hệ quả: hai
> người chưa xem cùng 3.000 phim bị coi là **cực kỳ giống nhau**. Đây là lỗi
> kinh điển nhất của hệ gợi ý. Giải pháp: dùng **mặt nạ**, chỉ tính trên ô mà
> **cả hai** cùng có dữ liệu — đó là `cosine_masked()`, `pearson()`,
> `adjusted_cosine()`.

**10. Cosine similarity đo cái gì?**
> Đo **góc** giữa hai vector, **không đo độ dài**. Vì thế hợp với văn bản:
> tài liệu 10 trang và 1 trang cùng chủ đề thì **cùng hướng** dù độ dài khác
> xa. Giá trị trong [−1, 1]; với TF-IDF không âm thì trong [0, 1].

**11. 🔑 Vì sao Pearson tốt hơn Cosine cho user-based?**
> Vì Pearson **trừ đi trung bình của từng người**, khử được thói quen chấm
> điểm. Người A toàn chấm 4–5 sao, người B toàn 2–3 sao — Cosine nói họ khác
> nhau, nhưng nếu **cùng xu hướng thích/ghét** thì Pearson nhận ra họ cùng gu.

**12. 🔑 Adjusted Cosine khác Pearson ở điểm nào?**
> Adjusted Cosine trừ đi **trung bình của USER** khi so **hai ITEM**. Pearson
> trừ trung bình của chính đối tượng đang so. Lý do: khi so hai phim, nguồn
> nhiễu nằm ở **người chấm** (người dễ tính cho cả hai phim 5 sao), nên phải
> khử theo user.

**13. 🔑 min_support là gì? Vì sao cần?**
> Số ô **đồng đánh giá tối thiểu** để tin một cặp. Không có nó, hai người chỉ
> trùng **đúng 1 phim** cùng chấm 5 sao sẽ ra similarity = **1,0 giả tạo**.
> Production dùng `min_support = 5`.

**14. Jaccard dùng khi nào?**
> Khi dữ liệu **nhị phân** — chỉ có / không, không có mức độ. Công thức
> giao chia hợp. Dùng cho phản hồi tiềm ẩn: đã tải = 1, chưa tải = 0.

**15. Quan hệ giữa Euclidean, Manhattan, Minkowski?**
> **Minkowski là dạng tổng quát**: `(Σ|xᵢ−yᵢ|^p)^(1/p)`.
> **p = 1** → Manhattan. **p = 2** → Euclidean.

**16. Đổi khoảng cách sang similarity thế nào? Vì sao phải đổi?**
> `sim = 1/(1+d)`. Phải đổi vì **KNN luôn chọn k láng giềng có similarity LỚN
> nhất**, trong khi khoảng cách thì **càng nhỏ càng giống**. Hàm này đơn điệu
> giảm, cho kết quả trong (0, 1], và d = 0 → sim = 1.

## C. Câu hỏi về cài đặt (17–24)

**17. 🔑 Chọn K = 30 dựa vào đâu?**
> Dựa vào **quét K từ 1 đến 51** và vẽ đường cong RMSE. K = 1 cho RMSE 1,135
> (overfitting rõ rệt). Đường cong giảm mạnh đến K ≈ 11, rồi **bão hòa** từ
> K ≈ 21 trở đi (0,855 → 0,848). Chọn K = 30 ở vùng bão hòa — gần hết lợi ích
> mà chưa phải trả giá về tính đa dạng.

**18. K nhỏ quá và lớn quá thì sao?**
> K nhỏ → **overfitting**, bám 1 láng giềng, nhiễu ăn thẳng vào kết quả
> (bằng chứng: K=1 cho RMSE 1,135, tệ nhất bảng). K lớn → **underfitting**,
> gộp cả người không liên quan, kết quả nhạt và ai cũng được gợi ý giống nhau.

**19. 🔑 Vì sao mẫu số công thức KNN lấy trị tuyệt đối |sim|?**
> Vì similarity có thể **âm** (hai item trái gu). Không lấy trị tuyệt đối thì
> sim âm sẽ **trừ bớt mẫu số**, làm mẫu nhỏ bất thường và điểm dự đoán vọt lên
> vô lý.

**20. Nếu không tìm được láng giềng nào thì sao?**
> Code **không bao giờ trả NaN**. Rút lui theo thứ tự: **trung bình item →
> trung bình user → trung bình toàn cục**. Luôn ra một số hợp lệ trong thang
> điểm.

**21. 🔑 Nhóm tối ưu Pearson thế nào?**
> Theo định nghĩa phải lặp từng cặp — 610 user là 186.000 cặp, rất chậm trong
> Python. Nhóm **khai triển đại số** để vector hóa thành **4 phép nhân ma
> trận** của NumPy, nhanh hơn hàng trăm lần. Và có **self-test đối chiếu** bản
> vector hóa với bản vòng lặp viết thẳng theo định nghĩa, sai lệch < 1e-9.

**22. Vì sao dùng argpartition thay vì argsort?**
> `argsort` sắp xếp toàn bộ: **O(n log n)**. `argpartition` chỉ đảm bảo k phần
> tử lớn nhất nằm đúng phía: **O(n)**. Ta chỉ cần biết **k láng giềng là ai**,
> không cần chúng được sắp đầy đủ.

**23. Lọc k-core là gì? Vì sao lặp 5 vòng?**
> Loại user có quá ít lượt chấm và item có quá ít lượt được chấm. Lặp vì **lọc
> item có thể làm một user tụt xuống dưới ngưỡng**, rồi lọc user lại làm item
> tụt — lặp vài vòng để đạt trạng thái **ổn định**. Production:
> `min_user=10, min_item=30` → còn **595 × 881**.

**24. Vì sao ma trận tương đồng phải tính sẵn lúc khởi động?**
> Vì nạp 3 mô hình mất **~3 giây**. Nạp theo từng request thì mỗi người dùng
> chờ 3 giây. Nạp sẵn một lần → request sau đó chỉ còn **1–250 ms**. Đây là
> đánh đổi "trả giá một lần, lãi mãi về sau".

## D. Câu hỏi về ba module (25–30)

**25. TF-IDF là gì? Vì sao nó tự loại được từ vô nghĩa?**
> `TF × log(N/df)`. Từ "và", "của" có mặt trong **mọi** tài liệu → `df`
> rất lớn → `log(N/df) ≈ 0` → **TF-IDF ≈ 0**, tự động bị loại mà không
> cần danh sách stopwords thủ công.

**26. 🔑 TruncatedSVD để làm gì? Vì sao không dùng PCA?**
> Nén 1.746 chiều TF-IDF xuống **50 chiều khái niệm tiềm ẩn** (LSA). Lợi ích:
> bắt được **từ đồng nghĩa** ("xe hơi" / "ô tô" về cùng một chiều) và chạy
> nhanh hơn. Không dùng PCA vì PCA phải **trừ trung bình trước**, làm **mất
> tính thưa** của ma trận → tốn bộ nhớ khủng khiếp. TruncatedSVD làm việc
> trực tiếp trên ma trận thưa.

**27. ngram_range=(1,2) nghĩa là gì?**
> Lấy cả **từ đơn** ("máy", "học") lẫn **cặp từ liền nhau** ("máy học").
> Cần thiết vì "máy học" là một khái niệm riêng, khác hẳn "máy" + "học" rời.

**28. 🔑 Hybrid Switching là gì? Khác Weighted Hybrid chỗ nào?**
> *Weighted* luôn trộn `α×CF + (1−α)×Content`. *Switching* **chọn hẳn một
> cái** theo điều kiện: `n_inter < cold_threshold (=5)` → content-based, ngược
> lại → item-CF. Đồ án dùng Switching vì với hàng mới, phần CF **không chỉ yếu
> mà vô nghĩa** (không có dữ liệu), trộn vào chỉ làm nhiễu.

**29. Vì sao category có trọng số 2,0 còn năm ra mắt chỉ 0,4?**
> Vì hai sản phẩm **cùng danh mục** chắc chắn liên quan hơn hai sản phẩm chỉ
> **cùng năm ra mắt**. Trọng số thể hiện mức độ quan trọng của từng loại đặc
> trưng khi tính độ giống.

**30. 🔑 Vì sao chấm sao không đổi gợi ý ngay mà tải tài liệu thì có?**
> Gợi ý phim dựa trên **ma trận item–item tính sẵn lúc khởi động**; tính lại
> cho mỗi lượt chấm sẽ mất vài giây mỗi request. Gợi ý tài liệu thì dựng từ
> **lịch sử tương tác đọc ngay tại thời điểm request**, nên có hiệu lực tức
> thì. Đây là **lựa chọn thiết kế có chủ đích** (huấn luyện lại theo chu kỳ
> offline), không phải thiếu sót.

## E. Câu hỏi về hệ thống (31–35)

**31. Vì sao chọn mô hình client – server?**
> (1) Tách biệt mối quan tâm; (2) ma trận tương đồng nặng hàng trăm MB, không
> thể tải về trình duyệt; (3) một server phục vụ nhiều loại client; (4) bảo vệ
> dữ liệu và mô hình; (5) HTTP/JSON là giao thức chuẩn.

**32. 🔑 CORS là gì? Vì sao phải bật?**
> Cross-Origin Resource Sharing. Trình duyệt **mặc định chặn** JavaScript ở
> `localhost:5500` gọi sang `localhost:8000` vì **khác cổng = khác origin**.
> Không bật thì giao diện không gọi được API. Đồ án dùng `allow_origins=["*"]`
> — chấp nhận được trong mạng nội bộ, nhưng **lên production phải giới hạn**.

**33. 🔑 Vì sao cùng external_id mà domain khác lại là hai user khác nhau?**
> Vì bảng `users` có `UNIQUE(domain, external_id)`. User số 5 của MovieLens và
> user số 5 của kho tài liệu là hai tập dữ liệu **độc lập hoàn toàn**, không
> có lý do coi là một người.

**34. 🔑 Vì sao movie_ratings có UNIQUE còn document_interactions thì không?**
> Chấm lại cùng một phim = **đổi ý**, nên dùng upsert, giữ một dòng. Tải lại
> cùng một tài liệu = **tín hiệu quan tâm mạnh hơn**, nên giữ từng lượt thành
> dòng riêng để tích lũy trọng số. Ràng buộc CSDL ở đây **phản ánh ngữ nghĩa
> bài toán**.

**35. Server xử lý lỗi thế nào?**
> Hai tầng: **Pydantic** ở tầng API (trả 422 tự động cho sai kiểu/khoảng),
> và **CHECK constraint** ở tầng CSDL. Đã kiểm chứng: domain sai → 422,
> n=999 → 422, algo sai → **400 kèm danh sách hợp lệ**, item không tồn tại →
> 404. Ngoài ra mỗi engine nạp trong `try/except` riêng nên **một engine chết
> không làm sập server**.

## F. Câu hỏi khó / phản biện (36–40)

**36. 🔑🔑 Thực nghiệm cho thấy Cosine tốt hơn Adjusted Cosine, sao mặc định
vẫn là Adjusted Cosine?**
> *(Đáp án đầy đủ ở mục 8.2)* Tóm tắt: sau khi lọc k-core, dữ liệu còn
> lại khá đồng nhất nên lợi ích khử thiên lệch không bù được mất mát thông
> tin do mean-centering trên ma trận thưa. Bù lại Adjusted Cosine cho
> **Coverage 0,2474 so với 0,1616** — phủ nhiều phim hơn 50%. Mặc định hiện
> ưu tiên đa dạng và nhất quán lý thuyết; **nếu ưu tiên độ chính xác thì nên
> đổi sang Cosine**, đó là cải tiến cụ thể tiếp theo.

**37. 🔑🔑 Miền tài liệu thua cả Most-Popular, giải thích sao?**
> *(Đáp án đầy đủ ở mục 8.3)* Tóm tắt: **content-based thuần** thua thật, vì
> dữ liệu tài liệu là **sinh mô phỏng** — tài liệu cùng chủ đề giống hệt nhau
> về từ vựng nên TF-IDF chỉ phân biệt được chủ đề, không phân biệt được tài
> liệu nào trong chủ đề đó đáng gợi ý hơn.
>
> **Nhóm đã khắc phục:** bổ sung tín hiệu **đồng tải** (implicit item-CF),
> trộn với nội dung theo tỉ lệ **0,85/0,15**, và **đặt bản lai làm mặc định**
> của API. Kết quả holdout: **P@10 = 0,1800** so với Most-Popular **0,1343**
> — **hơn 34%**, và gấp **7,8 lần** content thuần (0,0231). Coverage vẫn
> **0,5175** so với 0,0250 của Most-Popular, tức phủ gấp **20 lần**.
>
> Hai biến thể content cũ vẫn giữ làm đối chứng, chọn được trên giao diện.

**38. Vì sao Most-Popular với hàng mới còn tệ hơn Random?**
> Rất logic: hàng mới **theo định nghĩa** là chưa phổ biến. Chiến lược "gợi ý
> món hot nhất" hoàn toàn không áp dụng được cho chúng (P@10 = 0,0154 so với
> Random 0,0462). **Đây chính là minh chứng cho sự cần thiết của module
> cold-start** — module này đạt P@10 = 0,1410, gấp hơn 9 lần Most-Popular.

**39. Vì sao chia train/test theo thời gian chứ không ngẫu nhiên?**
> Vì chia ngẫu nhiên gây **rò rỉ dữ liệu tương lai** (data leakage) — mô hình
> học từ hành vi tháng 12 rồi dự đoán hành vi tháng 6, điều không bao giờ xảy
> ra trong thực tế. Chia theo thời gian mô phỏng đúng tình huống thật: **học
> quá khứ, dự đoán tương lai**.

**40. Hệ thống còn hạn chế gì? Hướng phát triển?**
> **Hạn chế đã nhận diện:**
> 1. Giao diện **chưa gọi** `POST /rating` và `POST /download` — hai endpoint
>    đó chỉ demo được qua `/docs`.
> 2. Dữ liệu tài liệu là **sinh mô phỏng**, chưa phải kho thật — bản lai đã
>    vượt baseline (P@10 0,1800 vs 0,1343) nhưng con số này cần kiểm chứng
>    lại trên dữ liệu thật mới đáng tin.
> 3. Miền `newitem` **chậm ~250 ms**, gấp ~200 lần miền document.
> 4. Trọng số `bookmark` **lệch nhau** giữa `rec_document.py` (2,5) và
>    `db.py` (2,0) — cần đồng bộ.
> 5. `allow_origins=["*"]` không an toàn cho production.
>
> **Hướng phát triển:** nối hai nút phản hồi vào giao diện; dùng dữ liệu tài
> liệu thật; cache điểm dự đoán cho miền newitem; huấn luyện lại định kỳ tự
> động; thử Matrix Factorization để so sánh với KNN.

---
---

## Phụ lục — Bảng số phải thuộc

| Hạng mục | Con số |
|---|---|
| K của module phim (production) | **30** |
| Lọc k-core production | min_user **10**, min_item **30** → **595 × 881** |
| min_support | **5** |
| MovieLens thực nghiệm | **610 × 3.650**, train **72.236** / test **18.038** |
| TF-IDF | max_features **5.000**, ngram **(1,2)**, thực tế **1.746** đặc trưng |
| SVD | **50** chiều (production) / **100** (thực nghiệm) |
| Tài liệu | **400** tài liệu, **350** user có lịch sử |
| Hybrid tài liệu | alpha **0,85** CF / **0,15** nội dung, top-**21** láng giềng |
| **P@10 tài liệu (mặc định mới)** | **0,1800** — hơn Most-Popular (0,1343) **34%** |
| Sản phẩm | **500** sản phẩm, **10.477** tương tác |
| cold_threshold / k_neighbors | **5** / **15** |
| Trọng số đặc trưng SP | cat **2,0** · brand **1,0** · tag **1,2** · price **0,8** · year **0,4** |
| Trọng số implicit (rec_document) | view **0,5** · download **1,0** · bookmark **2,5** · cite **3,0** |
| **RMSE tốt nhất (phim)** | **0,8307** — Item-KNN Cosine k=21 |
| **RMSE tốt nhất (hàng mới)** | **0,8198** — Content-KNN Hybrid k=37 |
| RMSE Most-Popular (phim) | 0,9434 |
| RMSE Random (phim) | 1,8362 |
| Thời gian nạp 3 engine | **~3 giây** |
| Truy vấn item-based đã cache | **0,086 ms** |
| Số test tự động | **54**, toàn bộ pass |

---

## Ba câu chốt nếu chỉ kịp nhớ ba điều

1. **Số 0 trong ma trận rating nghĩa là "chưa đánh giá", không phải "0 điểm"**
   — nên phải dùng các hàm có mặt nạ (`pearson`, `adjusted_cosine`,
   `cosine_masked`), không dùng `cosine()` thường.

2. **K = 30 được chọn từ thực nghiệm quét K = 1…51**, tại chỗ đường cong RMSE
   bão hòa — không phải chọn bừa.

3. **Ma trận tương đồng tính sẵn một lần lúc khởi động** (~3 giây) rồi cache —
   đó là lý do mỗi request chỉ mất 0,086 ms thay vì vài giây.
