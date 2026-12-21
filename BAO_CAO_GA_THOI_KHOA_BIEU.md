# Báo cáo: Áp dụng giải thuật di truyền vào bài toán lập thời khoá biểu

Tài liệu này mô tả **từng bước** cách giải thuật di truyền (Genetic Algorithm — GA) được dùng để
xếp thời khoá biểu trong dự án, kèm **một ví dụ số thật ở mỗi bước**. Toàn bộ số liệu trong báo cáo
được trích ra bằng cách chạy chính bộ mã trong thư mục này trên bộ dữ liệu mẫu `GaSchedule.json`
(không phải số bịa); cách tái tạo từng ví dụ được ghi ở **Phụ lục C**.

| | |
|---|---|
| Mã giải thuật | `algorithm/GeneticAlgorithm.py`, `model/Schedule.py`, `model/Criteria.py` |
| Mã hoá nhiễm sắc thể | `model/Schedule.py` (lớp `Schedule`) |
| Bộ dữ liệu minh hoạ | `GaSchedule.json` — 5 giảng viên · 10 môn · 4 phòng · 48 lớp học phần |
| Tài liệu tham khảo bộ toán tử | Lakshmi, R. et al. *"A New Biological Operator in Genetic Algorithm for Class Scheduling Problem."* International Journal of Computer Applications 60 (2012): 6–11 |

---

## Mục lục

1. [Bài toán và dữ liệu](#1-bài-toán-và-dữ-liệu)
2. [Bước 1 — Mã hoá nhiễm sắc thể](#2-bước-1--mã-hoá-nhiễm-sắc-thể)
3. [Bước 2 — Hàm fitness](#3-bước-2--hàm-fitness)
4. [Bước 3 — Khởi tạo quần thể](#4-bước-3--khởi-tạo-quần-thể)
5. [Bước 4 — Lựa chọn cha mẹ](#5-bước-4--lựa-chọn-cha-mẹ)
6. [Bước 5 — Lai ghép nhiều điểm](#6-bước-5--lai-ghép-nhiều-điểm-multi-point-crossover)
7. [Bước 6 — Đột biến](#7-bước-6--đột-biến)
8. [Bước 7 — Thay thế và elitism](#8-bước-7--thay-thế-và-elitism)
9. [Bước 8 — Điều kiện dừng](#9-bước-8--điều-kiện-dừng)
10. [Bước 9 — Đọc kết quả](#10-bước-9--đọc-kết-quả)
11. [Nhận xét: điểm mạnh, hạn chế, hướng cải tiến](#11-nhận-xét-điểm-mạnh-hạn-chế-hướng-cải-tiến)
12. [Phụ lục A — Tham số mặc định](#phụ-lục-a--tham-số-mặc-định)
13. [Phụ lục B — Cách chạy](#phụ-lục-b--cách-chạy)
14. [Phụ lục C — Tái tạo các ví dụ](#phụ-lục-c--tái-tạo-các-ví-dụ)
15. [Phụ lục D — Ánh xạ khái niệm → mã nguồn](#phụ-lục-d--ánh-xạ-khái-niệm--mã-nguồn)

---

## 0. Đọc nhanh: 9 bước của giải thuật

| Bước | Việc thực hiện | Mã nguồn | Ví dụ trong báo cáo |
|---|---|---|---|
| 1 | Mã hoá một phương án xếp lịch thành nhiễm sắc thể | `model/Schedule.py` | §2.3 — 10 gen đầu |
| 2 | Chấm điểm (fitness) theo ràng buộc cứng P, G, N và ràng buộc mềm B, C | `Schedule.calculateFitness` | §3.2 — 0,513118 |
| 3 | Sinh quần thể 100 cá thể ngẫu nhiên | `Schedule.makeNewFromPrototype` | §4.2 — phân phối fitness |
| 4 | Chọn ngẫu nhiên đều 2 cá thể làm cha mẹ | `GeneticAlgorithm.selection` | §5 |
| 5 | Lai ghép nhiều điểm theo thứ tự lớp → 1 con | `Schedule.crossover` | §6.2 — con 0,617871 vượt cả bố lẫn mẹ |
| 6 | Đột biến: dời `mutationSize` lớp (có thể trùng) + gán lại giảng viên | `Schedule.mutation` | §7.2 — 0,652289 → 0,666113 |
| 7 | Cài con lai vào chỗ **không phải elit** | `GeneticAlgorithm.replacement` | §8 |
| 8 | Kiểm tra 3 điều kiện dừng (đích / hết thế hệ / đứng yên) | `GeneticAlgorithm.run` | §9.2 — hai lần chạy thật |
| 9 | Lưu ảnh chụp từng thế hệ, in bảng và xuất HTML | `Trace.py`, `HtmlOutput.py` | §10 |

---

## 1. Bài toán và dữ liệu

### 1.1 Đầu vào và đầu ra

**Đầu vào** (đọc từ `GaSchedule.json` bởi `model/Configuration.py`):

* Danh sách giảng viên, mỗi người kèm **các môn dạy được** (`subjects`) và **các khung đã bận** (`busy`).
* Danh sách môn học.
* Danh sách phòng học.
* Danh sách **lớp học phần** (`CourseClass`): một môn + số tiết liền nhau trong một buổi.

**Đầu ra**: với **mỗi lớp học phần**, GA phải quyết định 4 đại lượng

```
lớp  →  (ngày trong tuần, phòng học, tiết bắt đầu, giảng viên được giao)
```

sao cho không vi phạm ràng buộc cứng và hạn chế tối đa ràng buộc mềm.

### 1.2 Mô hình thời gian

Một tuần có **5 ngày** (T2–T6). Một ngày được chia thành **13 offset**, đánh số `0..12`
(`model/Constant.py`: `DAY_HOURS = 13`, `LUNCH_PERIOD = 6`, `PERIOD_MINUTES = 50`):

| offset | Tiết hiển thị | Khung giờ |
|---:|---:|---|
| 0 | Tiết 1 | 7:00 – 7:50 |
| 1 | Tiết 2 | 7:50 – 8:40 |
| 2 | Tiết 3 | 8:40 – 9:30 |
| 3 | Tiết 4 | 9:30 – 10:20 |
| 4 | Tiết 5 | 10:20 – 11:10 |
| 5 | Tiết 6 | 11:10 – 12:00 |
| **6** | **—** | **12:00 – 13:00 (nghỉ trưa)** |
| 7 | Tiết 7 | 13:00 – 13:50 |
| 8 | Tiết 8 | 13:50 – 14:40 |
| 9 | Tiết 9 | 14:40 – 15:30 |
| 10 | Tiết 10 | 15:30 – 16:20 |
| 11 | Tiết 11 | 16:20 – 17:10 |
| 12 | Tiết 12 | 17:10 – 18:00 |

Có **hai hệ quy chiếu** và báo cáo này dùng hệ **offset 0-based** (hệ mà giải thuật thao tác nội bộ):
buổi sáng `offset o → tiết o + 1`, buổi chiều `offset o → tiết o` — hai hệ **lệch nhau 1 đơn vị từ buổi chiều**.
Toàn bộ mã của GA (`Reservation.Time`, `Professor.BusySlots`, trường `busy` trong JSON) dùng offset.

> **Số liệu mẫu:** 48 lớp với tổng **160 tiết/tuần**. Sức chứa phòng học =
> 4 phòng × 5 ngày × 12 tiết thật = **240 tiết**, tức nhu cầu chiếm **66,7 %** — về mặt tổng lượng,
> bài toán **không** bị quá tải; mọi vi phạm còn lại đều do GA kẹt ở cực trị địa phương (xem §11).

### 1.3 Bộ dữ liệu mẫu `GaSchedule.json`

**Phòng học** (ID do `Room` tự tăng theo thứ tự đọc tệp):

| ID | Tên |
|---:|---|
| 0 | Phòng 201 |
| 1 | Phòng 102 |
| 2 | Phòng 303 |
| 3 | Phòng 401 |

**Giảng viên** — `Subjects` là môn dạy được (ID môn), `Busy` là tập ô `(ngày, offset)` đã bận.
Trong tệp `GaSchedule.json` hiện tại **mọi giảng viên đều có `busy: []`** (0 ô bận), nên ràng buộc
mềm B không bị kích hoạt trên dữ liệu mẫu; người dùng vẫn có thể thêm khối bận trong JSON hoặc
tô lưới giờ bận trên báo cáo HTML để B hoạt động.

| ID | Họ tên | Môn dạy được | Số ô bận | Khung bận `(ngày, offset)` |
|---:|---|---|---:|---|
| 1 | Nguyễn Văn An | 1, 2, 4, 6, 9 | 0 | — |
| 2 | Trần Thị Bình | 1, 2, 3, 5, 10 | 0 | — |
| 3 | Lê Quốc Cường | 1, 2, 3, 4, 8 | 0 | — |
| 4 | Phạm Thị Dung | 1, 3, 6, 7, 9 | 0 | — |
| 5 | Vũ Anh Đức | 1, 2, 4, 5, 7 | 0 | — |

Cả 5 giảng viên đều **đủ điều kiện** nhận ít nhất một lớp (`Configuration.eligibleProfessorIds()`),
nên ràng buộc mềm C lấy trung bình trên 5 người: `target = 160 / 5 = 32,0` tiết/giảng viên.

**Lớp học phần** — ID lớp chính là thứ tự trong tệp, và cũng là **thứ tự gen** của nhiễm sắc thể:

| Lớp | Môn | Số tiết |
|---:|---|---:|
| 0–5 | Lập trình hướng đối tượng (môn 1) | 3 |
| 6–9 | Cấu trúc dữ liệu và giải thuật (môn 2) | 4 |
| … | … | … |

Phân bố số tiết của 48 lớp: **6 lớp 2 tiết · 20 lớp 3 tiết · 22 lớp 4 tiết** (trung bình 3,33 tiết/lớp).

### 1.4 Các ràng buộc

| Ký hiệu | Loại | Nội dung | Cách kiểm tra | Trọng số / mức phạt |
|---|---|---|---|---|
| **P** | cứng | Phòng học không bị hai lớp chiếm cùng một ô | `Criteria.isRoomOverlapped` | `weights[0] = 1.0` |
| **G** | cứng | Một giảng viên không dạy hai lớp cùng (ngày, offset) | `Criteria.isOverlappedProf` | `weights[1] = 1.0` |
| **N** | cứng | Khối tiết của lớp không chồng offset nghỉ trưa (6) | `Criteria.isInLunchBreak` | `weights[2] = 1.0` |
| **B** | **mềm** | Lớp không rơi vào khung đã bận của chính giảng viên được gán | `Professor.isBusyAt` | `busyPenalty = 0.2` / **lớp** |
| **C** | **mềm** | Số tiết dạy các giảng viên cân bằng quanh trung bình | `Criteria.teachingBalance` | `balancePenalty = 0.5` × `imbalance` |

Ba điểm cần nhớ:

* Phạt B tính **một lần cho mỗi lớp** dù lớp dài mấy tiết (`break` ngay sau ô bận đầu tiên).
* Phạt C tính trên **các giảng viên đủ điều kiện** (`eligibleProfessorIds()`): với mỗi người,
  `lệch = max(0, |tải − target| − balanceTolerance)`, `imbalance = min(1, Σ lệch / (2 × tổng tải))`,
  rồi nhân `balancePenalty = 0.5`; dung sai mặc định `balanceTolerance = 1.0` tiết.
* Vì `weights = [1, 1, 1]` (`hardPenalty = 1.0`), `busyPenalty = 0.2` và tổng phạt C ≤ 0.5,
  **mọi vi phạm mềm đều rẻ hơn một vi phạm cứng** — thiết kế này giữ cho GA không "đổi chỗ vi
  phạm cứng lấy vi phạm mềm".

### 1.5 Vì sao phải dùng GA

Không gian tìm kiếm của **một lớp** (sau khi `randomTime` đã loại các offset chồng nghỉ trưa):

| Số tiết | Offset hợp lệ | Phương án vị trí (5 ngày × 4 phòng × offset) |
|---:|---|---:|
| 2 | 10 → `0,1,2,3,4,7,8,9,10,11` | 5 × 4 × 10 = **200** |
| 3 | 8 → `0,1,2,3,7,8,9,10` | 5 × 4 × 8 = **160** |
| 4 | 6 → `0,1,2,7,8,9` | 5 × 4 × 6 = **120** |

Nhân với số giảng viên dạy được môn của lớp (1 đến 5 người, tuỳ môn) rồi nhân chéo **48 lớp**, ta được

```
log10(không gian tìm kiếm) ≈ 122,4   →   ≈ 10^122 phương án
```

Duyệt exhaustive là bất khả thi, và bài toán lại **có nhiều cực trị địa phương** (dời một lớp làm
thay đổi vi phạm của các lớp khác). Đó chính là lý do cần một phương pháp tiến hoá theo quần thể.

---

## 2. Bước 1 — Mã hoá nhiễm sắc thể

### 2.1 Cấu trúc gen

Một **cá thể** (nhiễm sắc thể) là một phương án xếp lịch **hoàn chỉnh** cho cả 48 lớp, được biểu diễn
bằng 5 trường trong `model/Schedule.py`:

| Trường | Kiểu | Ý nghĩa |
|---|---|---|
| `_slots` | mảng phẳng độ dài `5 × 13 × sốPhòng` = **260** (với 4 phòng) | Mỗi ô là **danh sách** lớp đang chiếm ô; ô có ≥ 2 phần tử ⇔ **trùng phòng** |
| `_classes` | `lớp → chỉ số ô mở đầu` | **Gen vị trí** — 48 gen |
| `_professors` | `lớp → giảng viên` | **Gen giảng viên** — 48 gen |
| `_criteria` | mảng bool độ dài `3 × 48 = 144` | Cờ đạt P/G/N, sắp **class-major**: lớp `k`, tiêu chí `i` ở chỉ số `k*3 + i` |
| `_fitness` | float | Điểm chuẩn hoá của cá thể |

Như vậy nhiễm sắc thể có **96 gen** (48 gen vị trí + 48 gen giảng viên), và độ dài mảng cờ
**144 = 3 × 48** chính là mẫu số của công thức fitness.

### 2.2 Công thức quy đổi ô ⇄ toạ độ

`model/Reservation.py` — với `NR` = số phòng, `DH = DAY_HOURS = 13`:

```
index = (ngày × NR + phòng) × 13 + offset         (mã hoá)

ngày   = index // (13 × NR)
phòng  = (index % (13 × NR)) // 13
offset = index % 13                                (giải mã)
```

Đi hết một ngày là nhảy `13 × NR = 52` chỉ số; tiến một `offset` là `+1`; tiến một **phòng**
(nhưng vẫn cùng ngày, cùng offset) là `+13`.

### 2.3 Ví dụ minh hoạ — 10 gen đầu của một cá thể khởi tạo

Cá thể đầu tiên của quần thể sinh với `numpy.random.seed(7)` (xem Phụ lục C):

| Lớp | Môn | Số tiết | `index` ô mở đầu | Giải mã (ngày, phòng, offset) | Các ô bị chiếm | GV được gán |
|---:|---|---:|---:|---|---|---|
| 0 | Lập trình hướng đối tượng | 3 | 230 | (4, 1 → Phòng 102, 9) | 230, 231, 232 | Phạm Thị Dung (4) |
| 1 | Lập trình hướng đối tượng | 3 | 205 | (3, 3 → Phòng 401, 10) | 205, 206, 207 | Vũ Anh Đức (5) |
| 2 | Lập trình hướng đối tượng | 3 | 88 | (1, 2 → Phòng 303, 10) | 88, 89, 90 | Nguyễn Văn An (1) |
| 3 | Lập trình hướng đối tượng | 3 | 80 | (1, 2 → Phòng 303, 2) | 80, 81, 82 | Lê Quốc Cường (3) |
| 4 | Lập trình hướng đối tượng | 3 | 48 | (0, 3 → Phòng 401, 9) | 48, 49, 50 | Vũ Anh Đức (5) |
| 5 | Lập trình hướng đối tượng | 3 | 49 | (0, 3 → Phòng 401, 10) | 49, 50, 51 | Vũ Anh Đức (5) |
| 6 | Cấu trúc dữ liệu & giải thuật | 4 | 41 | (0, 3 → Phòng 401, 2) | 41, 42, 43, 44 | Lê Quốc Cường (3) |
| 7 | Cấu trúc dữ liệu & giải thuật | 4 | 164 | (3, 0 → Phòng 201, 8) | 164–167 | Vũ Anh Đức (5) |
| 8 | Cấu trúc dữ liệu & giải thuật | 4 | 9 | (0, 0 → Phòng 201, 9) | 9–12 | Nguyễn Văn An (1) |
| 9 | Cấu trúc dữ liệu & giải thuật | 4 | 169 | (3, 1 → Phòng 102, 0) | 169–172 | Lê Quốc Cường (3) |

**Kiểm tra lại phép mã hoá** bằng tay cho lớp 0: ngày 4, phòng 1, offset 9

```
index = (4 × 4 + 1) × 13 + 9 = 17 × 13 + 9 = 221 + 9 = 230  ✔
```

và giải mã ngược: `230 // 52 = 4` (ngày); `230 % 52 = 22` → `22 // 13 = 1` (phòng 1),
`22 % 13 = 9` (offset) ✔.

Hai điểm dễ thấy ngay trong bảng, và sẽ được §3 chấm thành điểm:

* **Lớp 4 và lớp 5 cùng phòng 401, ngày 0**: khối ô `48,49,50` và `49,50,51` chồng nhau tại ô 49, 50 → **vi phạm P**.
* Hai lớp đó còn do **cùng một giảng viên** (Vũ Anh Đức) dạy, trùng offset 10–11 → **vi phạm G**.

### 2.4 Vì sao gen là "cả khối ô" chứ không phải một ô

Một lớp `dur` tiết chiếm `dur` ô **liền nhau** và `index` lưu trong `_classes` chỉ là ô **mở đầu**.
Nhờ `randomTime(dur)` (§4) luôn chọn offset sao cho khối `[offset, offset + dur)` nằm gọn trong ngày,
phép `index + i` không bao giờ tràn sang phòng/ngày kế tiếp — đây là **bất biến** mà mọi hàm đếm ô khác
(`isRoomOverlapped`, phạt B, vẽ bảng) đều dựa vào.

---

## 3. Bước 2 — Hàm fitness

### 3.1 Công thức

`Schedule.calculateFitness()` duyệt 48 lớp, với mỗi lớp tính 3 cờ và cộng điểm, rồi trừ hai
khoản phạt mềm (B và C):

```
điểm_cứng = Σ_{lớp k} Σ_{i ∈ {P,G,N}} ( 1              nếu cờ i của lớp k ĐẠT
                                         | 1 - weights[i] nếu cờ i VI PHẠM )

imbalance = min(1, Σ_{i ∈ eligible} max(0, |tải_i − target| − balanceTolerance)
                    / (2 × Σ_{i ∈ eligible} tải_i))

phạt_B   = (số lớp dính khung bận của GV được gán) × busyPenalty
phạt_C   = balancePenalty × imbalance

điểm  = điểm_cứng − phạt_B − phạt_C
fitness = điểm / len(_criteria) = điểm / (3 × số lớp) = điểm / 144
```

Với `weights = [1.0, 1.0, 1.0]`, `busyPenalty = 0.2`, `balancePenalty = 0.5`,
`balanceTolerance = 1.0` và `eligibleProfessorIds()` gồm 5 giảng viên của bộ dữ liệu mẫu:

```
điểm   = (số cờ ĐẠT trong 144 cờ) − 0.2 × (số lớp bị phạt B) − 0.5 × imbalance
fitness = điểm / 144
```

| Đại lượng | Giá trị | Ý nghĩa |
|---|---:|---|
| Tổng số cờ | 144 | điểm cứng tối đa |
| Một vi phạm cứng | −1 điểm ≈ −0,00694 fitness | mất trọn 1/144 |
| Một lớp bị phạt B | −0,2 điểm ≈ −0,00139 fitness | rẻ hơn 5 lần so với vi phạm cứng |
| Phạt C tối đa | −0,5 điểm ≈ −0,00347 fitness | `imbalance = 1`; luôn rẻ hơn 1 vi phạm cứng |
| fitness = 1.0 | 144/144 | lịch hoàn hảo: **0** vi phạm cứng, 0 lớp dính bận, `imbalance = 0` (mọi tải lệch ≤ 1 tiết so với trung bình) |

Vì các khoản phạt mềm có thể trừ thêm ngay cả khi có nhiều vi phạm cứng, `fitness` **không bị
chặn dưới bởi 0** trên mọi cá thể: điều kiện `fitness ∈ [0, 1]` chỉ chắc chắn đúng khi không
vi phạm cứng. Trong thực tế quần thể khởi tạo và các thế hệ tiến hoá đều có fitness dương trên
bộ dữ liệu mẫu.

### 3.2 Ví dụ tính tay — chính cá thể ở §2.3

Chấm cá thể `seed 7` bằng ba hàm kiểm tra độc lập rồi đối chiếu với `_fitness` của chương trình:

| Thành phần | Kết quả đo được |
|---|---|
| Lớp vi phạm **P** | 33 lớp → 33 cờ P sai |
| Lớp vi phạm **G** | 37 lớp → 37 cờ G sai |
| Lớp vi phạm **N** | 0 lớp → 48/48 cờ N đúng |
| **Tổng cờ SAI** | 33 + 37 + 0 = **70** |
| **Tổng cờ ĐẠT** | 144 − 70 = **74** |
| Số ô phòng bị trùng | 33 ô |
| Số cặp giảng viên trùng lịch | 35 cặp |
| Số lớp bị phạt **B** | **0** (mọi `busy` trong tệp hiện tại đều rỗng) |
| Tải từng giảng viên | An 29 · Bình 13 · Cường 63 · Dung 16 · Đức 39 (tổng 160, `target = 32`) |
| Lệch vượt dung sai 1 tiết | An 2 · Bình 18 · Cường 30 · Dung 15 · Đức 6 → tổng **71** |
| `imbalance` của **C** | 71 / (2 × 160) = 71 / 320 = **0,221875** |
| Phạt **C** | 0,5 × 0,221875 = **0,1109375** điểm |

```
điểm    = 74 − 0 − 0,1109375 = 73,8890625
fitness = 73,8890625 / 144   = 0,513118489…
```

`Schedule.fitness` của cá thể này: **0.51311849** — khớp tuyệt đối ✔.

### 3.3 Ví dụ từng loại vi phạm, đọc từ chính cá thể trên

**P — trùng phòng (ô 49 và 50).** Lớp 4 chiếm `48,49,50`; lớp 5 chiếm `49,50,51`; cả hai ở
Phòng 401, ngày 0 (T2). Ô 49 = `(0×4 + 3)×13 + 10` chứa `[lớp 4, lớp 5]` ⇒ `len > 1` ⇒ cả hai mất cờ P.

Một ô trầm trọng hơn: ô `9` (ngày 0, Phòng 201, offset 9) chứa **3 lớp** `[8, 13, 23]`.

**G — giảng viên trùng lịch (không dính trùng phòng).** Lớp 0 (Phòng 102, ngày 4, offset 9–11) và
lớp 14 (Phòng 201, ngày 4, offset 7–9) **được giao cùng cho Phạm Thị Dung**. Hai phòng khác nhau nên
P không bị ảnh hưởng, nhưng `Criteria.isOverlappedProf` quét **mọi phòng** tại cùng `(ngày, offset)`:

```
timeId = ngày × (13 × NR) + offset          → ô của phòng đầu tiên
timeId += 13                                → nhảy sang CÙNG (ngày, offset) của phòng kế
lặp NR lần                                 → phủ hết mọi phòng
```

⇒ offset chung là `9` ⇒ cả hai lớp mất cờ G. Đây là ví dụ sạch để thấy G và P là hai ràng buộc độc lập.

**N — nghỉ trưa.** Cá thể này (và mọi cá thể trong dự án) có **0 vi phạm N**, vì `randomTime(dur)`
(§4.1) đã loại offset chồng nghỉ trưa **ngay khi sinh gen**, và `repair()` khi đột biến cũng dùng lại
chính hàm đó. Cờ N vì thế hoạt động như một **lưới an toàn** hơn là một tiêu chí thật sự cạnh tranh
(ghi chú này được nhắc lại ở §11.2).

**B — khung bận của giảng viên.** Trong `GaSchedule.json` hiện tại mọi giảng viên đều có `busy: []`,
nên **không lớp nào bị phạt B** (cá thể ở §3.2 có 0 lớp dính bận). Cơ chế B vẫn hoạt động khi có
khối `busy` (thêm trong JSON hoặc tô trên lưới giờ bận của báo cáo HTML). Ví dụ minh hoạ với một
giảng viên bận `(0,1)` và `(0,2)`: lớp dài 3 tiết bắt đầu tại ngày 0, offset 0 chiếm các offset
`0, 1, 2`, chạm **hai** ô bận nhưng vòng phạt có `break` ngay sau ô bận đầu tiên nên lớp chỉ mất
**một lần** `0,2` điểm — phạt tính **theo lớp**, không theo ô. Một lớp khác cũng 3 tiết bắt đầu
tại offset 3 (chiếm `3,4,5`) không chạm ô bận nào nên không bị phạt.

**C — cân bằng số tiết dạy.** Cá thể ở §3.1–3.2 giao tổng cộng 160 tiết cho 5 giảng viên đủ điều
kiện, nên `target = 160 / 5 = 32` tiết/người. Với dung sai `balanceTolerance = 1.0`:
An 29 (`|29−32|−1 = 2`), Bình 13 (`18`), Cường 63 (`30`), Dung 16 (`15`), Đức 39 (`6`); tổng
phần vượt dung sai là `71`. Do đó `imbalance = 71 / (2 × 160) = 0,221875` và phạt
`C = 0,5 × 0,221875 = 0,1109375` điểm. Đây là khoản trừ duy nhất ngoài điểm cứng của cá thể này
(và nó cũng cho thấy `C` tạo tín hiệu dẫn đường ngay cả khi B bằng 0).

---

## 4. Bước 3 — Khởi tạo quần thể

### 4.1 Cách sinh một cá thể ngẫu nhiên

`GeneticAlgorithm.initialize()` gọi `Schedule.makeNewFromPrototype()` **N lần**. Mỗi lần, với **từng** lớp
theo đúng thứ tự trong `configuration.courseClasses`:

```python
day  = randrange(DAYS_NUM)          # 0..4, đều
room = randrange(numberOfRooms)     # 0..3, đều
time = Schedule.randomTime(dur)     # offset hợp lệ, không chồng nghỉ trưa
professors[lop] = _randomProfessorFor(lop)   # đều trong GV dạy được môn đó
```

`randomTime(dur)` là bước **lọc không gian mẫu**:

```python
times = [t for t in range(DAY_HOURS - dur + 1) if not (t <= LUNCH_PERIOD < t + dur)]
```

Ví dụ với `dur = 3`: `range(11)` cho `0..10`, loại `t ∈ {4,5,6}` (vì `t ≤ 6 < t+3`) ⇒ còn
`[0,1,2,3,7,8,9,10]` — 8 ứng viên, đúng bằng bảng §1.5.

**Không gen nào được đảm nhận từ dữ liệu đầu vào**: giảng viên do GA tự gán (mô hình cũ cài sẵn GV
cho lớp đã được bỏ), nên `_randomProfessorFor` rút đều trong `Configuration._professorsByCourse[môn]`.
Nếu một môn không có GV nào dạy được, lớp đó nhận `None` — và khi đó **không phát sinh vi phạm G,
không phát sinh phạt B và không được cộng tải cho C** (các hàm đều bỏ qua khi `prof is None`).

### 4.2 Ví dụ — phân phối fitness của quần thể khởi tạo

Quần thể 100 cá thể, `numpy.random.seed(7)` (cá thể số 0 chính là cá thể đã chấm ở §3.2):

| Thống kê | Fitness |
|---|---:|
| Thấp nhất | 0,513118 |
| Tứ phân vị 25 % | 0,562142 |
| Trung vị | 0,589865 |
| Tứ phân vị 75 % | 0,612600 |
| Cao nhất | 0,680284 |
| Trung bình | 0,590578 |

Phân bố theo khoảng: **61 cá thể trong [0,50 – 0,60) · 39 cá thể trong [0,60 – 0,70) · 0 cá thể ≥ 0,70.**
Trên quần thể này B luôn bằng 0 (không có `busy`), còn phạt C dao động từ **0,0078** đến **0,1109**
điểm; chính khoản phạt C tạo thêm khác biệt giữa các cá thể chưa hoàn hảo về P/G.

Nhận xét quan trọng cho phần tinh chỉnh tham số: quần thể khởi tạo **đã tập trung hẹp** quanh 0,59.
Đó là hệ quả tổ hợp của hai việc — (a) không có ràng buộc nào bị vi phạm *nặng* ngay từ đầu vì mỗi
phòng chỉ chứa trung bình 160/260 ≈ 0,6 lớp, và (b) N đã bị chặn bằng `randomTime`. GA không tiến hoá
từ "con số 0" mà từ "đã khá tốt", nên tín hiệu chọn lọc (**chênh lệch fitness giữa các cá thể**) nhỏ.

### 4.3 Ghi chú cài đặt

* `initialize()` **không** nạp elitelist. Các chỉ số `_bestChromosomes` chỉ được nạp dần trong
  `replacement()` của thế hệ đầu, nên trước lần `addToBest` đầu tiên `result` trả về cá thể ngẫu nhiên
  ở chỉ số 0.
* `_criteria` được cấp phát bằng `np.zeros(..., dtype=bool)`, nên một cá thể chưa chấm điểm có
  "tất cả cờ = sai" — vì thế `makeNewFromPrototype` luôn gọi `calculateFitness()` trước khi trả cá thể.

---

## 5. Bước 4 — Lựa chọn cha mẹ

`GeneticAlgorithm.selection(population)`:

```python
return (population[randrange(32768) % N], population[randrange(32768) % N])
```

Đây là **uniform random pairing**, không phải roulette wheel, không phải tournament:

* Mỗi cá thể có xác suất `1/N` như nhau, **bất kể fitness**.
* Hai vị trí được rút **có hoàn lại** ⇒ cha và mẹ có thể **chính là một cá thể** (xác suất 1/100 = 1 %
  với quần thể 100). Khi đó con lai chỉ là bản sao của bố mẹ.
* Áp lực chọn lọc **không** đến từ bước này, mà đến từ bước 7 (elit được bảo vệ) và từ việc con lai
  phải tự chứng minh bằng fitness.

**Ví dụ với quần thể 100 ở §4.2**: xác suất một cá thể cụ thể được chọn làm cha (hoặc mẹ) trong một
lượt sinh sản là 1 %. Với `replaceByGeneration = 8`, mỗi thế hệ có **8 cặp** ⇒ **16 lượt rút**;
xác suất một cá thể *không* bao giờ được rút trong thế hệ đó ≈ `(1 − 0,01)^16 ≈ 85 %`.

> Chi tiết kỹ thuật: `randrange(32768) % N` lấy số ngẫu nhiên từ **Python `random`**, còn toàn bộ phần
> sinh gen/lai ghép/đột biến trong `Schedule` dùng **`numpy.random`**. Hai dòng RNG độc lập — hệ quả
> được bàn ở §9.3 và Phụ lục C.

---

## 6. Bước 5 — Lai ghép nhiều điểm (multi-point crossover)

### 6.1 Cơ chế

`Schedule.crossover(parent, k, p)` — `self` là **cha**, đối số `parent` là **mẹ**, trả về **một con duy nhất**:

1. **Cổng xác suất**: `if randrange(100) > p: return copy(cha)` — không lai, chỉ sao chép cha.
   Vì `randrange(100)` cho `0..99`, điều kiện sai khi `r ≤ p`, tức **xác suất lai thật sự = (p + 1)/100**.
   Với `p = 80` mặc định ⇒ **81 %**, không phải 80 %.
2. **Chọn điểm cắt**: `k` vị trí trong dãy gen được rút **không hoàn lại** trên toàn bộ `size` lớp.
   Vì vậy `k ≤ số lớp`; `AlgorithmParameters.normalize` ép điều này, nếu không vòng `while` chọn
   điểm cắt sẽ **lặp vô hạn**. Mặc định `k = 2` ⇒ 3 đoạn.
3. **Nguồn khởi đầu**: `first = (randrange(2) == 0)` — đoạn đầu lấy từ cha hay mẹ là ngẫu nhiên.
4. **Sao chép theo đoạn**: với mỗi lớp `i`, nếu `first` thì **copy nguyên khối** từ cha
   (`_classes[lop]` + `dur` ô + giảng viên), ngược lại copy từ mẹ. `if cp[i]: first = not first`.

Hai tính chất đáng chú ý:

* Vì mỗi lớp lấy **nguyên** `(vị trí, giảng viên)` của **một** cha mẹ, con luôn có đúng một vị trí cho
  mỗi lớp ⇒ **không cần repair sau lai ghép**.
* Gen **giảng viên di truyền cùng gen vị trí** của cùng một lớp, không bao giờ bị trộn chéo giữa hai
  cha mẹ. Đây là lựa chọn thiết kế: cặp (lớp ở đâu, ai dạy) được coi là một "allele" thống nhất.

### 6.2 Ví dụ minh hoạ — con vượt cả hai cha mẹ

Hai cá thể khởi tạo (`numpy.random.seed(1)`), ép lai ghép bằng `crossoverProbability = 100`
(⇒ cổng luôn cho qua), `k = 2`:

| Cá thể | Fitness | Sai P | Sai G | Sai N | Phạt C (điểm) | Kiểm tra công thức |
|---|---:|---:|---:|---:|---:|---|
| Cha (P₁) | 0,555197 | 35 | 29 | 0 | 0,0516 | (144 − 35 − 29 − 0,0516)/144 = **0,555197** ✔ |
| Mẹ (P₂) | 0,590072 | 32 | 27 | 0 | 0,0297 | (144 − 32 − 27 − 0,0297)/144 = **0,590072** ✔ |
| **Con** | **0,617871** | 27 | 28 | 0 | 0,0266 | (144 − 27 − 28 − 0,0266)/144 = **0,617871** ✔ |

Cả ba cá thể đều có 0 lớp dính bận (B = 0 vì `busy` rỗng), nên công thức kiểm tra chỉ còn trừ phạt C.
Phạt C chính xác: cha `0,5 × 33/320 = 0,0515625`; mẹ `0,5 × 19/320 = 0,0296875`; con
`0,5 × 17/320 = 0,0265625`.

Hai điểm cắt rơi **sau lớp 13** và **sau lớp 36**, nguồn khởi đầu là **mẹ**, nên cấu trúc nhiễm sắc thể con:

```
lớp  0 … 13  →  từ MẸ     (14 lớp)
lớp 14 … 36  →  từ CHA     (23 lớp)
lớp 37 … 47  →  từ MẸ      (11 lớp)
-------------------------------------------
             tổng: mẹ 25 gen, cha 23 gen  (đếm bằng cách so sánh từng gen với hai cha mẹ)
```

Vài dòng cụ thể (cột *gen* là `[index, ngày, phòng, offset]`):

| Lớp | Gen cha | Gen mẹ | **Gen con** | GV cha | GV mẹ | **GV con** | Nguồn |
|---:|---|---|---|---:|---:|---:|---|
| 0 | `[156,3,0,0]` | `[256,4,3,9]` | **`[256,4,3,9]`** | 2 | 1 | **1** | mẹ |
| 1 | `[179,3,1,10]` | `[195,3,3,0]` | **`[195,3,3,0]`** | 1 | 4 | **4** | mẹ |
| 2 | `[20,0,1,7]` | `[88,1,2,10]` | **`[88,1,2,10]`** | 5 | 5 | **5** | mẹ |
| 14 | *(đoạn cha)* | | | | | | cha |
| 26 | `[223,4,1,2]` | `[118,2,1,1]` | **`[223,4,1,2]`** | 1 | 1 | **1** | cha |
| 27 | `[176,3,1,7]` | `[2,0,0,2]` | **`[176,3,1,7]`** | 4 | 1 | **4** | cha |
| 44 | `[234,4,2,0]` | `[34,0,2,8]` | **`[34,0,2,8]`** | 4 | 1 | **1** | mẹ |
| 47 | `[86,1,2,8]` | `[195,3,3,0]` | **`[195,3,3,0]`** | 4 | 5 | **5** | mẹ |

**Vì sao con lại tốt hơn cả hai cha mẹ?** Số lớp vi phạm P giảm từ 35 (cha) / 32 (mẹ) xuống **27**, và
phạt C của con (0,0266) cũng thấp hơn cả cha (0,0516) lẫn mẹ (0,0297): mỗi đoạn gen mang theo *cách
xếp của cả một nhóm lớp* lẫn giảng viên, nên khi ghép đoạn "mẹ 0–13" với đoạn "cha 14–36", hai nhóm
lớp vốn không cạnh tranh nhau trong cha/mẹ giờ được đặt vào **các phòng khác nhau** và tải giảng
viên cũng chia đều hơn. Đây đúng là cơ chế mà GA mong đợi: **tái tổ hợp** tạo ra cá thể nằm ngoài
"hộp lồi" của cha mẹ.

Lưu ý ngược lại: điểm G của con (28 sai) **xấu hơn mẹ** (27 sai) — tái tổ hợp cũng có thể phá vỡ một
lịch đã tốt. Vì vậy fitness phải được **tính lại từ đầu** sau lai ghép (`n.calculateFitness()`), và con
vẫn phải cạnh tranh ở bước 7.

---

## 7. Bước 6 — Đột biến

### 7.1 Cơ chế

`Schedule.mutation(mutationSize, mutationProbability)` — áp dụng **trên chính con lai** sau bước 5:

```python
if randrange(100) > mutationProbability:      # xác suất ĐỘT BIẾN thật = (p + 1)/100
    return                                    # mặc định p = 3  ⇒  4 %
for i in range(mutationSize, 0, -1):
    mpos = randrange(numberOfClasses)         # rút CÓ hoàn lại ⇒ có thể dời 2 lần cùng một lớp
    repair(lop, ô_cũ, reservation2=None)      # gỡ khỏi dur ô cũ, đặt vào (ngày, phòng, offset) ngẫu nhiên
    professors[lop] = _randomProfessorFor(lop) # gán lại GV trong set dạy được môn
calculateFitness()                             # chỉ chấm MỘT lần sau toàn bộ các lần dời
```

* Đột biến đổi **cả hai khối gen** (vị trí *và* giảng viên) để thoát cực trị địa phương mà lai ghép
  một mình không vượt được. Nó luôn chạy `mutationSize` lần dời, mỗi lần rút **có hoàn lại** nên một
  lớp có thể bị dời nhiều lần trong cùng một lần đột biến.
* `repair(..., reservation2=None)` tái dùng đúng phân phối của bước sinh khởi tạo (`randomTime`),
  nên **sau đột biến vẫn không bao giờ sinh vi phạm N**.
* Với mặc định `mutationProbability = 3`, chỉ **4 %** số con lai bị đột biến — đây là toán tử *hiếm*,
  đóng vai trò "đánh thức" quần thể chứ không phải nguồn thay đổi chính.

### 7.2 Ví dụ minh hoạ — hai lớp bị dời, một lần chấm điểm

Lấy một cá thể ngẫu nhiên (`numpy.random.seed(101)`), rồi gọi `mutation(2, 100)` (ép chắc chắn xảy ra,
dời đúng 2 lớp). Kết quả đo:

| | Fitness | Sai P | Sai G | Sai N | Phạt C (điểm) | Kiểm tra |
|---|---:|---:|---:|---:|---:|---|
| **Trước** | 0,652289 | 26 | 24 | 0 | 0,0703 | (144 − 50 − 0,0703)/144 = **0,652289** ✔ |
| **Sau** | **0,666113** | 26 | 22 | 0 | 0,0797 | (144 − 48 − 0,0797)/144 = **0,666113** ✔ |

Cả hai trạng thái đều có B = 0 (không có `busy`). Phạt C chính xác tăng từ `0,5 × 45/320 = 0,0703125`
lên `0,5 × 51/320 = 0,0796875`: lớp 14 (3 tiết) chuyển từ Cường sang Dung làm tải hai người này lệch
khỏi trung bình thêm.

Hai gen thay đổi:

| Lớp | Môn | Tiết | **Trước** | **Sau** | GV trước → sau |
|---:|---|---:|---|---|---|
| 14 | Cơ sở dữ liệu | 3 | `index 55` → (ngày 1, Phòng 201, offset 3), ô 55–57 | `index 140` → (ngày 2, Phòng 303, offset 10), ô 140–142 | Cường (3) → **Dung (4)** |
| 43 | An toàn thông tin | 4 | `index 216` → (ngày 4, Phòng 201, offset 8), ô 216–219 | `index 61` → (ngày 1, Phòng 201, offset 9), ô 61–64 | Cường (3) → Cường (3) *(rút trúng cùng người)* |

Kiểm tra mã hoá của gen mới lớp 14: `(2 × 4 + 2) × 13 + 10 = 10 × 13 + 10 = 140` ✔.

**Ba quan sát rất quan trọng để hiểu cách fitness vận hành:**

1. **Lớp 43 hết vi phạm G** — nó được dời khỏi trùng lịch với các lớp khác của GV Cường. Hợp lý.
2. **Lớp 31 cũng hết vi phạm G**, dù **không bị đụng tới**. Đây là *hiệu ứng lan truyền*: cờ G của lớp
   31 được tính bằng cách quét các lớp **khác** của cùng giảng viên; khi lớp 43 rời khỏi ô đó, lớp 31
   tự động sạch. ⇒ **fitness là hàm toàn cục, không separable theo lớp**; một đột biến nhỏ đổi điểm của
   nhiều lớp.
3. **Số vi phạm P không giảm** dù đã dời 2 lớp: danh sách lớp sai P **bớt lớp 12** nhưng **thêm lớp 40**
   (một lớp khác giờ đè vào ô mới của lớp 14 hoặc 43). Net = 0; hai cờ G được sửa cộng `+2/144 ≈ +0,01389`
   fitness, nhưng phạt C tăng thêm `0,009375` điểm (tương đương `−0,009375/144 ≈ −0,000065` fitness),
   nên mức cải thiện ròng là `(2 − 0,009375)/144 ≈ +0,01382` (0,652289 → 0,666113).

---

## 8. Bước 7 — Thay thế và elitism

`GeneticAlgorithm.replacement(population, replaceByGeneration)` chạy `replaceByGeneration` vòng;
mỗi vòng làm trọn chuỗi **chọn → lai → đột biến → cài**:

```python
for j in range(replaceByGeneration):          # mặc định 8
    parent = selection(population)             # bước 4
    child  = parent[0].crossover(parent[1], k, p_crossover)   # bước 5
    child.mutation(mutationSize, p_mutation)                  # bước 6
    ci = randrange(32768) % N
    while isInBest(ci):                        # ⚠ bỏ qua mọi chỗ đang bị elit chiếm
        ci = randrange(32768) % N
    population[ci] = child
    addToBest(ci)                              # nạp con vào elitelist nếu đủ tốt
```

**Elitelist** là `_bestChromosomes` (độ dài `trackBest`, mặc định 5) cùng `_bestFlags`, với bất biến:

> các chỉ số trong `_bestChromosomes` được sắp theo **fitness GIẢM DẦN**, nên
> `_bestChromosomes[0]` luôn là cá thể tốt nhất toàn quần thể — đó chính là `GeneticAlgorithm.result`.

`addToBest(ci)` bỏ qua ngay trong hai trường hợp: (a) nhóm đã đầy **và** cá thể mới không tốt hơn
phần tử cuối nhóm; (b) cá thể đã nằm trong nhóm. Khi nhóm đầy, phần tử cuối (kém nhất) bị rút
`_bestFlags` để nhường chỗ ⇒ **cá thể elit không bao giờ bị con lai ghi đè** (elitism cổ điển).

**Ví dụ đếm theo tham số mặc định** (`N = 100`, `trackBest = 5`, `replaceByGeneration = 8`):

| Đại lượng | Giá trị |
|---|---:|
| Chỗ bị elit chiếm (không bao giờ bị thay) | 5 |
| Chỗ con lai có thể đứng | 95 |
| Số con lai mỗi thế hệ | 8 |
| Tỷ lệ quần thể bị "trẻ hoá" mỗi thế hệ | 8/100 = **8 %** |
| Số cá thể giữ nguyên qua một thế hệ | 92 (90 không elit + 5 elit) |
| Tổng số phép `crossover` cho 100 thế hệ | 800 |

Clamp bảo đảm cấu hình luôn hợp lệ (`initAlgorithm` + `set_replace_by_generation`):

```
N        ≥ 2
1 ≤ trackBest ≤ N − 1                     (phải chừa ít nhất 1 chỗ cho con)
1 ≤ replaceByGeneration ≤ N − trackBest   (số chỗ không bị elit chiếm)
```

---

## 9. Bước 8 — Điều kiện dừng

### 9.1 Ba điều kiện, kiểm tra ở **đầu** mỗi thế hệ

```python
while currentGeneration < maxIterations:
    best = self.result
    if best.fitness > minFitness:          # ① đạt đích — so sánh NGHIÊM
        break
    difference = abs(best.fitness - lastBestFit)
    if difference <= 0.0000001:            # ② stagnation: fitness đứng yên
        repeat += 1
    else:
        repeat = 0
    if repeat >= maxStagnation:
        break
    ... replacement ... Trace.trace(self, currentGeneration + 1, repeat)
```

| # | Điều kiện | Mặc định | Hệ quả của cách viết |
|---|---|---|---|
| ① | `best.fitness > minFitness` | `minFitness = 0.999` | So sánh **nghiêm**: `minFitness = 1.0` **không bao giờ** thoả (cần lịch hoàn hảo tuyệt đối); `minFitness = 0.0` dừng ngay ở thế hệ 0 |
| ② | `repeat >= maxStagnation` | `maxStagnation = 100` | Ngưỡng "đứng yên" là `|Δ| ≤ 1e-7` |
| ③ | `currentGeneration >= maxIterations` | `maxIterations = 1000` | Ngân sách thế hệ |

Vì `best` được đọc ở **đầu** vòng, `Trace` lại chụp **sau** khi cài con lai, nên dòng thế hệ in ra
phản ánh quần thể **mới**, còn phép so sánh `minFitness`/stagnation dùng kết quả của thế hệ **trước**.
Đây là lý do `Trace` ghi thế hệ 1-based (`currentGeneration + 1`) trong khi bộ đếm vòng lặp là 0-based.

### 9.2 Ví dụ minh hoạ — cùng một dữ liệu, hai số phận

Cả hai lần chạy đều đặt `numpy.random.seed(2026)` ngay trước `alg.run()` để có **cùng quần thể khởi
tạo**; Python RNG vẫn được `run()` mồi theo đồng hồ nên đường tiến hoá khác nhau. Số liệu dưới đây
trích từ một lần chạy thật với bộ mã hiện tại.

**Chạy A — tham số mặc định** (`N = 100`, `maxIterations = 1000`, `maxStagnation = 100`,
`replaceByGeneration = 8`, `crossover 80 %`, `mutation 3 %`, `maxRepeat = 9999`):

| Thế hệ | Fitness | P đạt | G đạt | N đạt | Thế hệ không cải thiện | elapsed |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0,617925 | 20/48 | 21/48 | 48/48 | 0 | 0,13 s |
| 10 | 0,666547 | 21/48 | 27/48 | 48/48 | 6 | 0,16 s |
| 25 | 0,701291 | 24/48 | 29/48 | 48/48 | 11 | 0,26 s |
| 50 | 0,708084 | 21/48 | 33/48 | 48/48 | 15 | 0,36 s |
| 100 | 0,708084 | 21/48 | 33/48 | 48/48 | 65 | 0,61 s |
| 125 | 0,722016 | 24/48 | 32/48 | 48/48 | 4 | 0,76 s |
| 200 | 0,722016 | 24/48 | 32/48 | 48/48 | 79 | 1,12 s |
| 300 | 0,763748 | 30/48 | 32/48 | 48/48 | 5 | 1,63 s |
| 400 | 0,770779 | 29/48 | 34/48 | 48/48 | 64 | 2,17 s |
| 500 | 0,791547 | 30/48 | 36/48 | 48/48 | 1 | 2,74 s |
| 750 | 0,819195 | 31/48 | 39/48 | 48/48 | 18 | 4,12 s |
| **1000** | **0,833171** | 33/48 | 39/48 | 48/48 | 15 | **5,57 s** |

Chạy A dừng vì **hết `maxIterations = 1000`** (điều kiện ③): `repeat` đạt cực đại 96 (thế hệ 867) rồi
có cải thiện, nên chưa chạm `maxStagnation = 100`; do đó nhánh thích ứng ở §9.3 cũng chưa bao giờ bật.
Fitness cuối **0,833171** (còn 15 lớp sai P, 9 lớp sai G; phạt C `0,0234`).

**Chạy B — nới ngân sách** (`maxIterations = 1500`, `maxStagnation = 400`, các tham số còn lại giữ
nguyên, cùng seed quần thể):

| Thế hệ | Fitness | P đạt | G đạt | N đạt | Thế hệ không cải thiện | elapsed |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0,652441 | 23/48 | 23/48 | 48/48 | 0 | 0,13 s |
| 7 | 0,687381 | 24/48 | 27/48 | 48/48 | 3 | 0,19 s |
| 25 | 0,693978 | 22/48 | 30/48 | 48/48 | 10 | 0,27 s |
| 50 | 0,701183 | 23/48 | 30/48 | 48/48 | 12 | 0,38 s |
| 100 | 0,701335 | 23/48 | 30/48 | 48/48 | 34 | 0,64 s |
| 200 | 0,749837 | 27/48 | 33/48 | 48/48 | 4 | 1,19 s |
| 300 | 0,756825 | 27/48 | 34/48 | 48/48 | 28 | 1,71 s |
| 400 | 0,798448 | 30/48 | 37/48 | 48/48 | 72 | 2,27 s |
| 500 | 0,867980 | 33/48 | 44/48 | 48/48 | 25 | 7,66 s |
| 600 | 0,902745 | 36/48 | 46/48 | 48/48 | 24 | 15,36 s |
| 750 | 0,916580 | 36/48 | 48/48 | 48/48 | 4 | 30,21 s |
| 1000 | 0,937467 | 39/48 | 48/48 | 48/48 | 96 | 54,32 s |
| 1250 | 0,951345 | 41/48 | 48/48 | 48/48 | 160 | 78,44 s |
| **1500** | **0,951367** | 41/48 | 48/48 | 48/48 | 154 | **101,15 s** |

Khác biệt lớn nhất không chỉ ở ngân sách thế hệ: vì `maxStagnation = 400 > 100`, khi `repeat` chạm
100 lần đầu (thế hệ 428) **nhánh thích ứng bật** — `replaceByGeneration` bị nhân 3 (8 → 24) và
`crossoverProbability` tăng thêm 1. Nhánh này bật lại ở các thế hệ 705, 1004, 1190… nên số con lai
mỗi thế hệ tăng dần lên 24, 72 rồi chạm trần `N − trackBest = 95`. Nhờ vậy chạy B sửa sạch G (48/48
từ thế hệ 750), chỉ còn 7 lớp sai P và đạt **0,951367**, nhưng thời gian tăng từ 5,57 s lên
**101,15 s** (≈ 18 lần). Cả hai lần chạy trong ví dụ này đều kết thúc bởi điều kiện ③; ở một lần
chạy khác, điều kiện ② hoặc ① (với `minFitness = 0.999`) có thể dừng sớm hơn.

Bài học thực nghiệm: với tham số mặc định, GA chỉ đạt ~0,83 sau 1000 thế hệ vì áp lực chọn lọc yếu;
nới ngân sách kích hoạt được nhánh thích ứng giúp vượt bình nguyên và đạt ~0,95, nhưng cơ chế nhân 3
không có giới hạn làm mỗi thế hệ ngày càng đắt. Cần cân nhắc ngân sách và sửa nhánh thích ứng thay vì
chỉ tăng `maxStagnation` (§11.3).

### 9.3 Nhánh "mồi nổ" và tính tái lập

* **Nhánh thích ứng** (`if repeat > maxRepeat / 100`) tăng gấp 3 số con lai mỗi thế hệ và +1 % xác suất
  lai ghép. Với `maxRepeat = 9999` mặc định, điều kiện chỉ thành từ `repeat = 100`. Khi dùng
  `maxStagnation = 100` (mặc định), `break` ở trên xảy ra trước nên **nhánh không bao giờ chạy**;
  nhưng khi nới `maxStagnation > 100` (như chạy B, `maxStagnation = 400`), nhánh **có chạy** — mỗi lần
  điều kiện đúng lại nhân 3 `_replaceByGeneration` (bị chặn bởi `N − trackBest`), tăng
  `_crossoverProbability` thêm 1, và không có cơ chế hạ lại sau khi thoát bình nguyên.
* `run()` gọi `random.seed(round(time() * 1000))` ⇒ chỉ **Python RNG** (dùng ở `selection`/`replacement`)
  được mồi theo đồng hồ; `Schedule` dùng `numpy.random` nên không chịu ảnh hưởng của lệnh đó. Vì vậy
  ngay cả khi đặt lại cùng `numpy.random.seed(...)` (cùng cá thể khởi tạo), hai lần chạy vẫn có thể
  đi theo hai quỹ đạo khác nhau; các bảng ở §9.2–§10 là **một lần chạy thật**, cần đọc như kết quả
  điển hình chứ không phải từng chữ số tái lập được.

---

## 10. Bước 9 — Đọc kết quả

### 10.1 Cá thể tốt nhất của chạy B: `fitness = 0,951367`

| Thành phần | Giá trị |
|---|---:|
| Cờ ĐẠT | 137 / 144 (sai: 7 P + 0 G + 0 N = 7) |
| Lớp bị phạt B | 0 ⇒ 0 điểm (mọi `busy` rỗng) |
| Tải giảng viên (An / Bình / Cường / Dung / Đức) | 30 / 34 / 31 / 32 / 33 tiết (tổng 160, `target = 32`) |
| Phạt **C** | lệch tối đa 2 tiết; phần vượt dung sai 1: 1 + 1 = 2 ⇒ `imbalance = 2/320 = 0,00625` ⇒ `0,5 × 0,00625 = 0,003125` |
| `điểm = 137 − 0 − 0,003125` | 136,996875 |
| **fitness** | 136,996875 / 144 = **0,95136719** ✔ (khớp `Schedule.fitness`) |
| Ô phòng còn trùng | 3 nhóm ô (2 cặp + 1 bộ ba lớp), 7 lớp mất cờ P |
| Cặp giảng viên còn trùng | 0 (G đạt 48/48) |
| Thời gian tiến hoá | 101,15 s / 1500 thế hệ (trung bình ≈ 67 ms/thế hệ; nhánh thích ứng làm số con lai tăng 8 → 24 → 72 → 95) |

**Ba nhóm vi phạm P còn lại** — các lớp nằm cùng phòng, cùng ngày, chồng nhau về offset:

| Nhóm lớp | Ngày | Phòng | Offset chung |
|---|---|---|---|
| 8 & 15 | 2 (T4) | Phòng 201 | 9, 10 |
| 3 & 19 | 4 (T6) | Phòng 201 | 7, 8, 9 |
| 17 & 44 & 46 | 4 (T6) | Phòng 102 | 1, 2, 3 |

**Vi phạm G:** không còn lớp nào (48/48 cờ G đạt — mọi giảng viên đều rảnh trong khung của lớp mình).
**Lớp dính phạt B:** không có (0 lớp). **Phạt C:** 5 giảng viên lệch không quá 2 tiết so với trung bình;
chỉ An (30) và Bình (34) vượt dung sai 1 tiết, mỗi người 1 tiết, nên phạt C chỉ còn `0,003125` điểm.

### 10.2 Đầu ra dạng bảng — ngày 0 (Thứ hai) của cá thể 0,951367

9 lớp được xếp trong 4 phòng, **không lớp nào chồng nghỉ trưa**; ngày 0 sạch cả P, G, B:

| Phòng | offset → | Tiết | Môn | Lớp | GV |
|---|---|---|---|---:|---|
| Phòng 201 | 1–4 | 2–5 | Mạng máy tính | 16 | Vũ Anh Đức |
| Phòng 201 | 9–11 | 9–11 | Cơ sở dữ liệu | 40 | Phạm Thị Dung |
| Phòng 102 | 1–3 | 2–4 | Trí tuệ nhân tạo | 30 | Phạm Thị Dung |
| Phòng 102 | 8–10 | 8–10 | Hệ điều hành | 23 | Trần Thị Bình |
| Phòng 303 | 0–3 | 1–4 | An toàn thông tin | 43 | Lê Quốc Cường |
| Phòng 303 | 8–10 | 8–10 | Hệ điều hành | 22 | Vũ Anh Đức |
| Phòng 401 | 1–3 | 2–4 | Hệ điều hành | 25 | Trần Thị Bình |
| Phòng 401 | 4–5 | 5–6 | Đồ hoạ máy tính | 36 | Trần Thị Bình |
| Phòng 401 | 9–12 | 9–12 | Cấu trúc dữ liệu và giải thuật | 42 | Nguyễn Văn An |

Không có nhãn ⚠ vì cá thể này có 0 lớp dính bận (B = 0) và ngày 0 không có vi phạm P/G nào; phạt C
được tính trên toàn bộ tải tuần nên không gắn riêng vào một ô lịch.

### 10.3 Kết quả được trình bày ở đâu

Mỗi thế hệ, `Trace.trace()` chụp một ảnh vào `Trace._history` (`generation`, `fitness`, `criteria`,
`classes`, `professors`, `configuration`, `counts`, `total`, `populationSize`, `bestNotEnhance`, `elapsed`)
rồi in ra console:

* **Console**: một dòng tóm tắt thế hệ + bảng `Đạt / tổng` cho P, G, N và một bảng ràng buộc mềm
  cho cả **B** (số lớp dính bận) lẫn **C** (trung bình tiết, độ lệch tối đa, hệ số phạt).
* **HTML** (`HtmlOutput.py`): biểu đồ fitness theo thế hệ, lưới "qua các bước" (điều hướng bằng phím
  mũi tên), bảng thời khoá biểu theo phòng với các ô liền nhau được gộp bằng `rowspan`, badge tiêu chí
  P/G/N, ô bị phạt B được tô riêng, và badge lệch tải `C` trên bảng giảng viên (tô cam khi lệch quá
  dung sai) cùng dòng chú thích/legend cho cả B và C.

---

## 11. Nhận xét: điểm mạnh, hạn chế, hướng cải tiến

### 11.1 Điểm mạnh của cách áp dụng GA ở đây

1. **Mã hoá "một lớp = một gen khối"** tránh được các nhiễm sắc thể *không hợp lệ về cấu trúc*: mỗi lớp
   luôn có đúng một vị trí, không cần sửa (repair) sau lai ghép.
2. **Tách rõ ràng giữa "gen" và "điểm"**: `Schedule` chỉ chứa gen + cờ + fitness; mọi chính sách tiến hoá
   (chọn, thay, elit, dừng) nằm trong `GeneticAlgorithm`. Đổi thuật toán không đụng tới mã hoá.
3. **`_slots` dạng mảng ô cho phép đếm trùng phòng trong O(1)** mỗi lớp; `Reservation.parse` dùng bảng nhớ
   tạm theo `numberOfRooms` để giải mã không phải chia lấy dư lặp lại.
4. **Elitism + thay thế một phần** giữ lại các cá thể tốt nhất: sau khi nhóm elit đã đầy, fitness của
   `result` không giảm theo thế hệ — xu hướng này thấy rõ ở bảng §9.2 và §10. Lưu ý `initialize()` không
   nạp quần thể ban đầu vào nhóm tốt nên trước lần `addToBest` đầu tiên `result = population[0]`; nhóm
   tốt chỉ gồm các con lai được nhận (xem thêm tài liệu giải thuật §9.2/§9.11).
5. **Hai ràng buộc mềm B, C đều rẻ hơn ràng buộc cứng** (B = 0,2/lớp; C tối đa 0,5 điểm toàn lịch,
   đều < `hardPenalty = 1.0`) ⇒ GA luôn "ưu tiên sửa xong trùng lịch/nghỉ trưa rồi mới tối ưu sự thoải
   mái của giảng viên và cân bằng tải", đúng thứ tự mong muốn về mặt nghiệp vụ.

### 11.2 Hạn chế (đo được, không phải suy đoán)

1. **Tiêu chí N hầu như không cạnh tranh.** `randomTime()` và `repair()` loại offset chồng nghỉ trưa
   *ngay khi sinh gen*, và `crossover` chỉ copy nguyên khối từ cha mẹ (cũng đã hợp lệ), nên trong mọi
   quần thể được khảo sát, **N luôn 48/48**. 1/3 mẫu số fitness (48 cờ trên 144) do đó **luôn là hằng số**
   và chỉ có tác dụng kéo giá trị fitness về 1,0. §9.2/§10 đều hiển thị cột này bằng 48.
2. **Nhánh thích ứng vừa là mã chết (ở mặc định) vừa có tác dụng phụ (khi nới ngưỡng).** Với
   `maxStagnation = 100`, `break` chặn trước khi `repeat > 99,99` nên nhánh không bao giờ bật; nhưng khi
   nới `maxStagnation` lớn hơn (chạy B, 400), mỗi lần `repeat` chạm 100 nhánh lại nhân 3
   `_replaceByGeneration` (bị chặn trần ở `N − trackBest`) và tăng `_crossoverProbability` thêm 1, **không
   có cơ chế phục hồi**. Trong chạy B, số con lai/thế hệ leo lên 24 → 72 → 95, fitness tăng tới 0,951367
   nhưng thời gian từ 5,57 s vọt lên 101,15 s (≈ 18 lần). Cần sửa cơ chế này thay vì chỉ tăng
   `maxStagnation`.
3. **Fitness chỉ là một số vô hướng tổng hợp.** Cùng một fitness có thể ứng với nhiều cách phân bố
   vi phạm P/G/C khác nhau; bộ đếm stagnation so sánh tuyệt đối `|Δ| ≤ 1e-7` nên không phân biệt được
   quần thể đang tiến hoá về "chất" (ví dụ cơ cấu P/G thay đổi) nếu tổng điểm không đổi. Hệ quả là
   elitelist có thể giữ lại cá thể chỉ tốt hơn ở mặt này nhưng kém hơn ở mặt khác so với vòng trước.
4. **Chọn cha mẹ hoàn toàn ngẫu nhiên** ⇒ tín hiệu chọn lọc yếu (chỉ elit + cạnh tranh con–cha mới tạo
   áp lực). Đây là nguyên nhân chính của các bình nguyên dài ở §9.2 (ví dụ chạy A giữ nguyên 0,708084
   từ thế hệ 50 đến 100 trước khi nhích lên; kết thúc 1000 thế hệ vẫn chỉ ở 0,833171).
5. **B chưa được kích hoạt trên dữ liệu mẫu.** Tệp `GaSchedule.json` hiện có `busy: []` cho cả 5 giảng
   viên, nên mọi phạt B đều bằng 0 trong các thí nghiệm §9–§10; muốn kiểm chứng tác dụng của B cần thêm
   khung bận thật (JSON hoặc lưới giờ bận trên HTML).
6. **C chỉ là ràng buộc mềm, không phải trần cứng.** Phạt C tối đa chỉ 0,5 điểm và có dung sai 1 tiết,
   nên khi phải đánh đổi với P/G, mức lệch tải vẫn có thể còn lớn: ví dụ chạy A kết thúc với tải
   29/27/35/30/39 (lệch tối đa 7 tiết so với trung bình 32), còn chạy B tốt hơn nhiều (30/34/31/32/33,
   lệch tối đa 2 tiết).
7. **Lệch hệ quy chiếu khi đọc console.** Cột "Tiết" trong `Trace.detail`/`Trace.professors` in
   `res.Time + 1`, tức **số dòng bảng** (1–13, nghỉ trưa ở dòng 7), còn `PERIODS` và báo cáo HTML in
   **số tiết** (1–12, không đếm nghỉ trưa). Với một lớp chiều offset 7, console ghi "Tiết 8" trong khi
   HTML ghi "Tiết 7 — 13:00". Số liệu trong tài liệu này dùng **offset** để tránh nhầm.

### 11.3 Hướng cải tiến đề xuất

| Ưu tiên | Việc | Kỳ vọng |
|---|---|---|
| Cao | Sửa nhánh thích ứng: chỉ nhân 3 `replaceByGeneration` tạm thời (hoặc giới hạn số lần bật), không cộng dồn `_crossoverProbability` vô hạn; cân nhắc restart khi stagnation | Tránh thời gian tăng phi mã và áp lực chọn lọc bị lệch |
| Cao | Đổi `selection` sang **tournament** (k = 3) hoặc roulette theo `fitness − min(fitness)` | Tăng áp lực chọn lọc, rút ngắn bình nguyên như ở chạy A |
| Trung bình | Bỏ cờ N khỏi `_criteria` **hoặc** cho `randomTime` sinh cả offset chồng trưa để N thực sự cạnh tranh | Mẫu số 96 thay vì 144, gradient "thật" hơn |
| Trung bình | Thêm tiêu chí mềm phân tán lớp của một môn trong tuần hoặc ưu tiên khung giờ mong muốn của giảng viên | Lịch khả thi hơn về nghiệp vụ (B và C đã được cài) |
| Trung bình | Bổ sung khung `busy` mẫu vào `GaSchedule.json` (hoặc bộ dữ liệu kiểm thử riêng) | Kiểm chứng và tận dụng ràng buộc mềm B |
| Thấp | Sửa cột "Tiết" trong console dùng `Constant.periodNumber()` | Đồng nhất với HTML |

---

## Phụ lục A — Tham số mặc định

Nguồn: `model/AlgorithmParameters.py` (`DEFAULTS` + `FIELDS`), `algorithm/GeneticAlgorithm.py`
và giá trị thực đo ở §9–§10.

| Tham số | Mặc định | Khoảng nhập | Ý nghĩa | Xác suất / hiệu lực **thật** |
|---|---:|---|---|---|
| `numberOfChromosomes` | 100 | 2–1000 | Kích thước quần thể `N` | — |
| `trackBest` | 5 | 1…`N−1` | Số cá thể elit không bao giờ bị ghi đè | — |
| `replaceByGeneration` | 8 | 1…`N−trackBest` | Số con lai cài vào quần thể mỗi thế hệ | 8 % quần thể trẻ hoá/thế hệ |
| `numberOfCrossoverPoints` | 2 | 1–50 (normalize ≤ số lớp) | Số điểm cắt ⇒ 3 đoạn gen | — |
| `mutationSize` | 2 | 1–50 (normalize ≤ số lớp) | Số lần dời lớp khi đột biến kích hoạt | — |
| `crossoverProbability` | 80 | 0–100 | Ngưỡng cổng lai ghép | **(80+1)/100 = 81 %** |
| `mutationProbability` | 3 | 0–100 | Ngưỡng cổng đột biến | **(3+1)/100 = 4 %** |
| `maxIterations` | 1000 | 1–100000 | Trần số thế hệ | — |
| `maxStagnation` | 100 | 1–100000 | Số thế hệ fitness không đổi thì dừng | `|Δ| ≤ 1e-7` |
| `minFitness` | 0.999 | 0.0–1.0 | Đích dừng sớm | so sánh **nghiêm** `>` |
| `maxRepeat` | 9999 | *(đối số `run()`)* | Ngưỡng bật nhánh thích ứng | `repeat > maxRepeat/100` (từ 100); bị chặn bởi `break` khi `maxStagnation = 100`, nhưng bật khi `maxStagnation > 100` (§9.3) |

Trọng số chấm điểm: `Criteria.weights = [1.0, 1.0, 1.0]` cho (P, G, N), `Criteria.hardPenalty = 1.0`,
`Criteria.busyPenalty = 0.2` cho B, `Criteria.balancePenalty = 0.5` và
`Criteria.balanceTolerance = 1.0` cho C (`imbalance` chuẩn hoá trong `[0, 1]`).

Ba bất biến được `normalize()` ép buộc: `N ≥ 2`; `1 ≤ trackBest ≤ N − 1`;
`1 ≤ replaceByGeneration ≤ N − trackBest`; ngoài ra `numberOfCrossoverPoints ≤ số lớp`
(nếu vượt, vòng chọn điểm cắt lặp vô hạn) và `mutationSize ≤ số lớp`.

---

## Phụ lục B — Cách chạy

```bash
# Chạy một lần, in console + xuất báo cáo HTML tĩnh
python ConsoleApp.py GaSchedule.json --no-serve

# Chạy kèm máy chủ /rerun để chỉnh tham số ngay trên báo cáo
python ConsoleApp.py GaSchedule.json
```

Quy trình bên trong `ConsoleApp.run_schedule`:

```
Trace.reset()  →  Configuration().parseFile(json)  →  Trace.input(...)
   →  GeneticAlgorithm(configuration, **tham_số)  →  alg.run()
   →  Trace.get_history()  →  HtmlOutput(...).getDocument()  →  ghi tệp .htm
```

`Trace.reset()` **phải** đứng trước `alg.run()` vì mọi cột giây trong bảng thế hệ và trục thời gian của
biểu đồ fitness tính từ mốc này.

---

## Phụ lục C — Tái tạo các ví dụ

Kết quả của **vòng tiến hoá** phụ thuộc RNG mồi theo đồng hồ (§9.3), nên các bảng §9–§10 là *một lần
chạy thật*. Ngược lại, **mọi ví dụ về một cá thể / một phép toán** dưới đây tái lập được 100 % vì
`Schedule` dùng `numpy.random` và ta mồi trước khi gọi:

```python
import sys, os, numpy as np, random
sys.path.insert(0, os.getcwd())          # chạy từ thư mục GA
import numpy as np
from model.Configuration import Configuration
from model.Schedule import Schedule

conf = Configuration(); conf.parseFile("GaSchedule.json")
proto = Schedule(conf)

# §2.3 + §3.2 + §3.3 + §4.2 — cá thể đầu và quần thể khởi tạo
np.random.seed(7); random.seed(7)
pop = [proto.makeNewFromPrototype() for _ in range(100)]
ch0 = pop[0]
print(ch0.fitness, ch0.classes[conf.courseClasses[0]])      # 0.5131184…, 230

# §6.2 — lai ghép
np.random.seed(1)
dad = proto.makeNewFromPrototype(); mom = proto.makeNewFromPrototype()
kid = dad.crossover(mom, 2, 100)        # p = 100 ⇒ cổng luôn cho qua
print(dad.fitness, mom.fitness, kid.fitness)                 # 0.555197 / 0.590072 / 0.617871

# §7.2 — đột biến
np.random.seed(101); m = proto.makeNewFromPrototype()
before = dict(m.classes), dict(m.professors), m.fitness
np.random.seed(102); m.mutation(2, 100)
print(before[2], m.fitness)                                   # 0.652289 → 0.666113
```

| Ví dụ | Seed quần thể/gen | Seed toán tử | Ghi chú |
|---|---|---|---|
| §2.3, §3.2–3.3, §4.2 | `np.random.seed(7)` | — | `random.seed(7)` chỉ ảnh hưởng `selection`/`replacement` |
| §6.2 | `np.random.seed(1)` | cùng seed (cùng dòng RNG) | `crossoverProbability = 100` để chắc chắn lai |
| §7.2 | `np.random.seed(101)` | `np.random.seed(102)` | `mutationProbability = 100` để chắc chắn đột biến |
| §9.2 run A | `np.random.seed(2026)` | đồng hồ | `alg.run()` dùng mặc định (`maxIterations=1000`, `maxStagnation=100`) |
| §9.2 run B, §10 | `np.random.seed(2026)` | đồng hồ | `maxIterations = 1500`, `maxStagnation = 400` (bật nhánh thích ứng) |

---

## Phụ lục D — Ánh xạ khái niệm → mã nguồn

| Khái niệm GA kinh điển | Trong dự án này | Vị trí |
|---|---|---|
| Nhiễm sắc thể | `Schedule` (một phương án xếp lịch đầy đủ) | `model/Schedule.py` |
| Gen vị trí | `Schedule._classes[lop] = index ô mở đầu` | `model/Schedule.py` |
| Gen giảng viên | `Schedule._professors[lop]` | `model/Schedule.py` |
| Giải mã gen ⇄ toạ độ | `Reservation.getHashCode` / `Reservation.parse` | `model/Reservation.py` |
| Hàm mục tiêu | `Schedule.calculateFitness` (cứng P/G/N trừ mềm B, C) | `model/Schedule.py` |
| Ràng buộc cứng | `Criteria.isRoomOverlapped` / `isOverlappedProf` / `isInLunchBreak` | `model/Criteria.py` |
| Ràng buộc mềm B | `Professor.isBusyAt` + vòng phạt trong `Schedule.calculateFitness` | `model/Professor.py`, `model/Schedule.py` |
| Ràng buộc mềm C | `Criteria.teachingBalance` + `Configuration.eligibleProfessorIds` | `model/Criteria.py`, `model/Configuration.py` |
| Khởi tạo quần thể | `GeneticAlgorithm.initialize` | `algorithm/GeneticAlgorithm.py` |
| Chọn cha mẹ | `GeneticAlgorithm.selection` (uniform random pairing) | `algorithm/GeneticAlgorithm.py` |
| Lai ghép | `Schedule.crossover` (multi-point theo thứ tự lớp) | `model/Schedule.py` |
| Đột biến | `Schedule.mutation` + `Schedule.repair` | `model/Schedule.py` |
| Thay thế + elitism | `GeneticAlgorithm.replacement` + `addToBest` / `isInBest` | `algorithm/GeneticAlgorithm.py` |
| Vòng tiến hoá & dừng | `GeneticAlgorithm.run` | `algorithm/GeneticAlgorithm.py` |
| Theo dõi & báo cáo | `Trace` (console + `_history`), `HtmlOutput` (biểu đồ, lưới bước, TKB) | `Trace.py`, `HtmlOutput.py` |
| Tham số | `AlgorithmParameters.DEFAULTS` / `FIELDS` / `normalize` | `model/AlgorithmParameters.py` |

*Tài liệu được cập nhật cùng bộ mã chú thích giải thuật (docstring + công thức) trong các tệp
`algorithm/GeneticAlgorithm.py`, `model/Schedule.py`, `model/Criteria.py`, `model/Reservation.py`,
`model/Constant.py` và `model/AlgorithmParameters.py`.*
