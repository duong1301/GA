# Giải thuật GA trong GASchedule.py — tài liệu chi tiết

> Tài liệu này trình bày **thuật toán di truyền đơn mục tiêu (Genetic Algorithm — GA)** đang được dùng
> trong `ConsoleApp.py`, tức lớp `algorithm/GeneticAlgorithm.py` và các phần của `model/Schedule.py`,
> `model/Criteria.py`, `model/Reservation.py`, `model/Configuration.py` mà GA gọi tới.
>
> Project hiện chỉ còn GA; các thuật toán tối ưu đa mục tiêu và siêu heuristic khác đã được lược bỏ
> khỏi thư mục `algorithm/`.
>
> Mọi công thức, tên hàm, số liệu trong tài liệu được đối chiếu với mã hiện tại và hai bộ dữ liệu:
> bộ mẫu `GaSchedule.json` (48 lớp) và bộ mini 6 lớp dùng xuyên suốt các ví dụ tính tay.

---

## Mục lục

1. [Tổng quan luồng chạy](#1-tổng-quan-luồng-chạy)
2. [Mô hình bài toán và công thức mã hóa](#2-mô-hình-bài-toán-và-công-thức-mã-hóa)
3. [Công thức tính fitness](#3-công-thức-tính-fitness)
4. [Các tham số và cách chuẩn hóa](#4-các-tham-số-và-cách-chuẩn-hóa)
5. [Các bước thực hiện chi tiết](#5-các-bước-thực-hiện-chi-tiết)
6. [Pseudocode đầy đủ](#6-pseudocode-đầy-đủ)
7. [Ví dụ tính tay](#7-ví-dụ-tính-tay)
8. [Độ phức tạp](#8-độ-phức-tạp)
9. [Những điểm cần lưu ý khi đọc code](#9-những-điểm-cần-lưu-ý-khi-đọc-code)
10. [Bảng đối chiếu code](#10-bảng-đối-chiếu-code)
11. [Tóm tắt công thức cốt lõi](#11-tóm-tắt-công-thức-cốt-lõi)
12. [Đọc nhanh trong 10 dòng](#12-đọc-nhanh-trong-10-dòng)

---

## 1. Tổng quan luồng chạy

GA trong project là GA **một mục tiêu**, dùng một số thực `fitness` để đánh giá và chọn lọc. Fitness
không chỉ cộng điểm các ràng buộc cứng P–G–N mà còn trừ hai khoản phạt mềm: **B** (tránh khung giờ bận
của giảng viên) và **C** (cân bằng số tiết dạy giữa các giảng viên). Luồng tổng quát:

```text
Đọc file JSON
    ↓
Tạo Configuration: giảng viên (môn dạy được + khung bận), môn học, phòng, lớp học phần
    ↓
Tạo Schedule "prototype" rỗng
    ↓
Khởi tạo quần thể: mỗi cá thể là một thời khóa biểu ngẫu nhiên
    ↓
Lặp từng thế hệ:
    ├─ Lấy cá thể tốt nhất hiện tại
    ├─ Kiểm tra điều kiện dừng
    ├─ (Nếu trì trệ đủ lâu) tăng cường thay thế + xác suất lai
    ├─ Chọn ngẫu nhiên các cặp cha mẹ
    ├─ Lai ghép → tạo con
    ├─ Đột biến con
    ├─ Thay con vào quần thể (trừ nhóm tốt nhất)
    ├─ Cập nhật nhóm cá thể tốt nhất
    └─ Ghi nhận tiến trình
    ↓
Trả về cá thể tốt nhất (alg.result)
```

Các file tham gia:

| File | Vai trò trong GA |
|---|---|
| `algorithm/GeneticAlgorithm.py` | Vòng lặp tiến hóa, chọn cha mẹ, thay thế, nhóm tốt nhất, điều kiện dừng |
| `model/Schedule.py` | Nhiễm sắc thể: `_slots`, `_classes`, `_professors`, `_criteria`, tính fitness; khởi tạo, lai ghép, sửa vị trí, đột biến |
| `model/Criteria.py` | Ba tiêu chí cứng P (phòng), G (giảng viên), N (nghỉ trưa); hằng số phạt mềm B, C và hàm `teachingBalance` cho C |
| `model/Reservation.py` | Công thức băm `(ngày, phòng, offset)` thành chỉ số ô phẳng và giải mã ngược |
| `model/Constant.py` | `DAYS_NUM = 5`, `DAY_HOURS = 13`, `LUNCH_PERIOD = 6`, `TEACHING_HOURS = 12`, quy đổi offset ↔ tiết |
| `model/Configuration.py` | Đọc JSON, dựng đối tượng, tra cứu môn → giảng viên, `eligibleProfessorIds()` cho ràng buộc C |
| `model/Professor.py` | `Subjects` (môn dạy được), `BusySlots` + `isBusyAt()` (đầu vào của ràng buộc B) |
| `model/AlgorithmParameters.py` | Giá trị mặc định và chuẩn hóa tham số |
| `Trace.py` | In tiến trình và lưu ảnh chụp thế hệ; không ảnh hưởng kết quả thuật toán |

---

## 2. Mô hình bài toán và công thức mã hóa

### 2.1. Không gian thời gian — không gian

Gọi:

| Ký hiệu | Ý nghĩa | Giá trị / nguồn |
|---|---|---|
| `D` | Số ngày làm việc | `Constant.DAYS_NUM = 5` |
| `H` | Số **offset** mỗi ngày (kể cả khung nghỉ trưa) | `Constant.DAY_HOURS = 13` |
| `L` | Offset của khung nghỉ trưa | `Constant.LUNCH_PERIOD = 6` |
| `T` | Số tiết dạy thật mỗi ngày | `Constant.TEACHING_HOURS = 12` |
| `R` | Số phòng học | `configuration.numberOfRooms` |
| `N` | Số lớp học phần | `configuration.numberOfCourseClasses` |
| `dur(c)` | Thời lượng của lớp `c` (số tiết liền nhau) | `CourseClass.Duration` |
| `E` | Số giảng viên **đủ điều kiện** dạy ít nhất một lớp của bài toán | `len(configuration.eligibleProfessorIds())` |

Mỗi ngày có **13 offset**, đánh số `0..12`:

```text
offset 0..5   : 6 tiết sáng, 7:00 → 12:00, mỗi tiết 50 phút, liền nhau
offset 6      : khung nghỉ trưa 12:00 → 13:00 (KHÔNG phải tiết học)
offset 7..12  : 6 tiết chiều, 13:00 → 18:00
```

Tổng số ô thời gian — không gian trong `_slots`:

```text
S = D × H × R = 5 × 13 × R
```

| Bộ dữ liệu | `R` | `N` | Tổng tiết | `S = D×H×R` | `3N` (số cờ) |
|---|---:|---:|---:|---:|---:|
| Bộ mini | 2 | 6 | 12 | 130 | 18 |
| `GaSchedule.json` | 4 | 48 | 160 | 260 | 144 |

Mỗi ô tương ứng với **một offset** trong **một phòng** vào **một ngày**. Vì bảng phẳng giữ cả offset 6
nên lưới có các ô "nghỉ trưa" luôn rỗng (ô 6, 19, 32, … với `R = 2`; ô 6, 19, 32, 45 với `R = 4`).

**Hệ quy chiếu:** mọi vòng lặp của giải thuật dùng **offset 0-based** (`Reservation.Time`,
`Professor.BusySlots`, trường `busy` trong JSON). Số tiết hiển thị 1-based chỉ do
`Constant.periodNumber()` sinh ra: sáng `offset o → tiết o + 1`; chiều `offset o → tiết o`;
`offset 6 → None`.

### 2.2. Công thức chỉ số ô

Code dùng công thức trong `Reservation.getHashCode`:

```text
idx(d, t, r) = (d × R + r) × H + t = d × H × R + r × H + t
```

Trong đó:

```text
d ∈ {0, 1, ..., D-1}      # ngày, 0 = T2 ... 4 = T6
t ∈ {0, 1, ..., H-1}      # offset trong ngày, 0..12 (6 = nghỉ trưa)
r ∈ {0, 1, ..., R-1}      # phòng, ID tự tăng theo thứ tự đọc tệp
```

Công thức giải mã ngược (`Reservation.parse`, có bảng nhớ tạm):

```text
d = idx // (H × R)
rem = idx %  (H × R)
r = rem // H
t = rem %  H
```

Hai bước nhảy cần nhớ:

```text
+1       : sang offset kế tiếp trong cùng (ngày, phòng)
+H = +13 : sang cùng offset của phòng kế tiếp trong cùng ngày
H×R      : sang cùng offset của ngày kế tiếp (26 với bộ mini R=2; 52 với bộ thật R=4)
```

Ví dụ với bộ mini (`D = 5`, `H = 13`, `R = 2`):

```text
idx(3, 9, 1) = 3 × 26 + 1 × 13 + 9 = 78 + 13 + 9 = 100
```

Giải mã `100`:

```text
d   = 100 // 26 = 3          (ngày 3 = T5)
rem = 100 % 26  = 22
r   = 22 // 13  = 1          (phòng P2)
t   = 22 % 13   = 9          (offset 9 → tiết 9, 14:40–15:30)
```

Với bộ thật (`R = 4`): `idx(0, 7, 2) = (0 × 4 + 2) × 13 + 7 = 33`, giải mã
`d = 33 // 52 = 0`, `rem = 33`, `r = 33 // 13 = 2`, `t = 33 % 13 = 7`.

`Reservation.NR` và `_reservationPool` là trạng thái cấp lớp; `getReservation(nr, …)` tự cập nhật `NR`
và xoá bảng nhớ tạm khi số phòng đổi. Nếu gọi `Reservation.parse` với chỉ số cũ sau khi đã đổi `NR`,
kết quả giải mã sẽ sai.

### 2.3. Cách một lớp chiếm ô và miền offset hợp lệ

Một lớp `c` có thời lượng `dur(c)` được đặt tại `(d, t, r)` sẽ chiếm `dur(c)` ô liên tiếp:

```text
p = idx(d, t, r)
c chiếm các ô: p, p+1, ..., p+dur(c)-1
```

Điều kiện để khối nằm gọn trong ngày và **không chồng khung nghỉ trưa**:

```text
t + dur(c) ≤ H        ⇔  t ≤ H - dur(c)
và không xảy ra:  t ≤ L < t + dur(c)      (L = 6)
```

`Schedule.randomTime(dur)` sinh ứng viên bằng đúng công thức:

```python
times = [t for t in range(Constant.DAY_HOURS - dur + 1)
         if not (t <= Constant.LUNCH_PERIOD < t + dur)]
return times[randrange(len(times))]
```

Kết quả số offset bắt đầu hợp lệ theo `dur`:

| `dur` | Miền ứng viên ban đầu | Offset hợp lệ | Số lượng |
|---:|---|---|---:|
| 1 | `0..12` | `0..5, 7..12` (loại 6) | 12 |
| 2 | `0..11` | `0..4, 7..11` | 10 |
| 3 | `0..10` | `0..3, 7..10` | 8 |
| 4 | `0..9` | `0..2, 7..9` | 6 |
| 5 | `0..8` | `0..1, 7..8` | 4 |
| 6 | `0..7` | `0, 7` (trọn buổi sáng hoặc trọn buổi chiều) | 2 |
| ≥ 7 | `0..(13-dur)` | rỗng → `randrange(0)` | lỗi |

Vì vậy dữ liệu hợp lệ phải có `1 ≤ dur ≤ 6`; với `dur = 7` trở lên, `randomTime` ném
`ValueError: high <= 0` ngay lần sinh cá thể đầu tiên. Bộ mini dùng `dur = 2` nên mỗi lớp có **10**
offset hợp lệ; bộ thật dùng `dur ∈ {2, 3, 4}` nên có lần lượt 10, 8, 6 offset hợp lệ.

Ví dụ bộ mini: lớp `c` có `dur(c) = 2` đặt tại ngày 3, phòng 1, offset 9:

```text
p = idx(3, 9, 1) = 100
c chiếm slots[100], slots[101]     (offset 9 và 10, cả hai trong buổi chiều)
classes[c] = 100
```

### 2.4. Các cấu trúc của một nhiễm sắc thể

Mỗi `Schedule` lưu **bốn cấu trúc song song**:

#### (a) Bảng gen vị trí `_classes`

```python
self._classes: dict[CourseClass, int]
```

- Khóa: đối tượng lớp học phần `c` theo đúng thứ tự chèn của `configuration.courseClasses`.
- Giá trị: chỉ số ô bắt đầu `p = idx(d, t, r)`.

#### (b) Bảng gen giảng viên `_professors`

```python
self._professors: dict[CourseClass, Professor | None]
```

- Khóa: lớp học phần `c`.
- Giá trị: giảng viên được gán (nằm trong `_professorsByCourse[môn]`), hoặc `None` nếu môn không có
  giảng viên nào dạy được.
- Đây là khối gen **thứ hai** mà GA tiến hoá: lớp không còn giữ giảng viên cài sẵn trong dữ liệu.

#### (c) Bảng ô `_slots`

```python
self._slots: list[list[CourseClass]]
```

- Độ dài `S = D × H × R` (130 mini / 260 thật).
- `slots[p]` chứa danh sách các lớp đang chiếm ô `p`.

Khi lớp `c` ở vị trí `p`:

```text
slots[p], slots[p+1], ..., slots[p+dur(c)-1]  đều chứa c
```

#### (d) Mảng cờ `_criteria` và fitness

```python
self._criteria: np.ndarray   # bool, độ dài 3 × N, class-major
self._fitness: float
```

- Mỗi lớp có **3 cờ cứng** theo thứ tự `P, G, N` tại `k × 3 + 0`, `k × 3 + 1`, `k × 3 + 2`
  (`k` là chỉ số lớp trong thứ tự `_classes`).
- Hai ràng buộc mềm B, C không có cờ riêng trong `_criteria`; chúng được tính trực tiếp trong
  `calculateFitness` và trừ vào điểm.

`_classes` và `_slots` là hai góc nhìn của cùng vị trí: `_classes` cho biết lớp nằm ở đâu (phục vụ
di chuyển / sao chép gen), `_slots` cho phép hỏi "ô này có bao nhiêu lớp" trong O(1). **Bất biến:**
mỗi lớp `c` xuất hiện đúng một lần trong `_classes`, đúng một lần trong `_professors`, và đúng `dur(c)`
lần trong `_slots` (mỗi lần ở một ô liên tiếp).

Ví dụ thật (bộ mini, `np.random.seed(2)`, cá thể đầu tiên — chi tiết ở báo cáo bộ bước):

| Lớp `k` | Môn | `dur` | `_classes[k]` | `(ngày, phòng, offset)` | Ô chiếm | `_professors[k]` |
|---:|---|---:|---:|---|---|---|
| 0 | Toán | 2 | 23 | (0, P2, 10) | 23, 24 | Cô A (id 1) |
| 1 | Lý | 2 | 88 | (3, P1, 10) | 88, 89 | Cô A (id 1) |
| 2 | Toán | 2 | 72 | (2, P2, 7) | 72, 73 | Thầy B (id 2) |
| 3 | Lý | 2 | 56 | (2, P1, 4) | 56, 57 | Cô A (id 1) |
| 4 | Toán | 2 | 82 | (3, P1, 4) | 82, 83 | Cô A (id 1) |
| 5 | Toán | 2 | 100 | (3, P2, 9) | 100, 101 | Cô A (id 1) |

Kiểm tra mã hoá: `23 = (0×2 + 1)×13 + 10`; `100 = (3×2 + 1)×13 + 9`.

Khi ô có từ 2 lớp trở lên, `slots` lộ ngay xung đột. Ví dụ `np.random.seed(7)` trên bộ mini:
lớp 0 ở `125` (chiếm 125, 126) và lớp 2 ở `126` (chiếm 126, 127), nên
`slots[126] = [lớp 0, lớp 2]` → cả hai lớp mất cờ P.

### 2.5. Hai bộ dữ liệu dùng trong tài liệu

**Bộ mini** (6 lớp, `R = 2`, mỗi lớp 2 tiết):

```json
[
  {"prof": {"id": 1, "name": "Cô A", "subjects": [1, 2],
            "busy": [{"day": 0, "start": 1, "end": 2}]}},
  {"prof": {"id": 2, "name": "Thầy B", "subjects": [1]}},
  {"course": {"id": 1, "name": "Toán"}}, {"course": {"id": 2, "name": "Lý"}},
  {"room": {"name": "P1"}}, {"room": {"name": "P2"}},
  {"class": {"course": 1, "duration": 2}}, {"class": {"course": 2, "duration": 2}},
  {"class": {"course": 1, "duration": 2}}, {"class": {"course": 2, "duration": 2}},
  {"class": {"course": 1, "duration": 2}}, {"class": {"course": 1, "duration": 2}}
]
```

- 2 phòng: P1 = ID 0, P2 = ID 1 (ID tự tăng theo thứ tự đọc).
- 2 môn: Toán = ID 1, Lý = ID 2.
- 2 giảng viên: Cô A (ID 1, dạy được Toán và Lý, `BusySlots = {(0,1), (0,2)}`);
  Thầy B (ID 2, chỉ dạy được Toán, `BusySlots = ∅`).
- 6 lớp, tổng 12 tiết; `_professorsByCourse = {1: [Cô A, Thầy B], 2: [Cô A]}`.
- Giảng viên đủ điều kiện: `{1, 2}` (E = 2); `target` của C cho cá thể có đủ 12 tiết = `12 / 2 = 6,0`.

**Bộ thật `GaSchedule.json`**:

- 5 giảng viên (ID 1..5), tất cả đều đủ điều kiện dạy ít nhất một môn có lớp → E = 5.
- `busy: []` ở cả 5 giảng viên → `BusySlots` rỗng, phạt B **luôn bằng 0** trên bộ này.
- 10 môn, 4 phòng (Phòng 201 = ID 0, Phòng 102 = ID 1, Phòng 303 = ID 2, Phòng 401 = ID 3).
- 48 lớp, tổng 160 tiết: 6 lớp 2 tiết, 20 lớp 3 tiết, 22 lớp 4 tiết.
- `_slots` 260 ô, `_criteria` 144 cờ, `target` của C khi mọi lớp có giảng viên = `160 / 5 = 32,0`.

> `Configuration.__parseCourseClass` mặc định `dur = 3` khi thiếu key `duration`. Một class trỏ tới
> môn không tồn tại nhận `None` và làm lỗi muộn khi khởi tạo; prof có `id = 0` hoặc thiếu tên làm lỗi
> ngay khi parse. Đây là các giới hạn của bộ đọc dữ liệu, không phải của GA.

---

## 3. Công thức tính fitness

### 3.1. Ba tiêu chí cứng P, G, N

Với mỗi lớp `c`, định nghĩa ba biến nhị phân:

| Biến | Tiêu chí | Bằng 1 khi | Bằng 0 khi |
|---|---|---|---|
| `P_c` | Phòng không trùng | Không lớp nào khác chiếm cùng ô `(ngày, phòng, offset)` trong `dur(c)` ô của lớp | Có ít nhất một ô trong khối bị lớp khác chiếm |
| `G_c` | Giảng viên không trùng | Không lớp khác cùng giảng viên dạy trùng bất kỳ ô nào trong khối | Có lớp khác cùng giảng viên trùng giờ (kể cả khác phòng) |
| `N_c` | Không đè nghỉ trưa | Khối `[t, t+dur(c))` không chứa offset 6 | `t ≤ 6 < t + dur(c)` |

Trọng số phạt trong `model/Criteria.py`:

```python
hardPenalty = 1.0
weights = [hardPenalty, hardPenalty, hardPenalty]   # [P, G, N]
```

Với `w_i = 1.0`, mỗi vi phạm cứng làm mất **trọn 1 điểm** của tiêu chí đó; mỗi lớp có tối đa **3
điểm cứng**. Nhờ vậy mọi vi phạm cứng có giá như nhau, và đắt hơn mọi khoản phạt mềm (xem 3.2).

### 3.2. Hai ràng buộc mềm B và C

Ràng buộc mềm không có cờ trong `_criteria`; chúng được cộng thành một khoản phạt duy nhất trước khi
chia cho `3N`.

#### B — tránh khung giờ bận của giảng viên

Hằng số: `Criteria.busyPenalty = 0.2`.

Với mỗi lớp `c`, lấy `prof = _professors[c]`:

- Nếu `prof is None` hoặc `prof.BusySlots` rỗng: không phạt.
- Ngược lại giải mã vị trí lớp thành `(day, time)`, xét `off = 0..dur(c)-1`:
  nếu `prof.isBusyAt(day, time + off)` đúng với bất kỳ `off` nào thì lớp dính bận.
- **Mỗi lớp chỉ bị phạt MỘT LẦN** (`break` sau ô bận đầu tiên), dù lớp dài bao nhiêu tiết và dính bao
  nhiêu ô bận.

```text
n_busy  = số lớp c có giảng viên bận ít nhất một ô trong khối của lớp
phạt_B  = busyPenalty × n_busy = 0.2 × n_busy
```

`Professor.BusySlots` là tập `(ngày, offset)` 0-based; dải `{day, start, end}` trong JSON được bung
thành các ô `(day, t)` với `t = start..end` khi parse. Trên `GaSchedule.json` hiện tại mọi `busy: []`
nên `n_busy = 0` và phạt B luôn bằng 0; bộ mini có Cô A bận `(0,1),(0,2)` nên B hoạt động thực sự.

#### C — cân bằng số tiết dạy giữa các giảng viên

Hằng số: `Criteria.balancePenalty = 0.5`, `Criteria.balanceTolerance = 1.0`.

Hàm `Criteria.teachingBalance(configuration, classes, professors)` thực hiện:

```text
1. loads[prof.Id] = Σ dur(c) của mọi lớp c được gán cho prof   (bỏ qua lớp có prof = None)
   → loads chứa MỌI giảng viên đang được giao lớp.

2. eligible_ids = configuration.eligibleProfessorIds()
   = tập ID giảng viên dạy được ít nhất một môn đang có lớp trong bài toán
   E = |eligible_ids|   (tập này có thể không phải toàn bộ giảng viên trong tệp)

3. total  = Σ loads[Id]  (tổng số tiết đã gán; bình thường = tổng thời lượng mọi lớp)
   target = total / E   nếu E > 0, ngược lại 0.0

4. Với từng prof_id ∈ eligible_ids (kể cả người chưa được giao lớp nào → load = 0):
       deviation = |loads.get(prof_id, 0) − target|
       maxDeviation = max(maxDeviation, deviation)
       excess += max(0, deviation − balanceTolerance)

5. imbalance = excess / (2 × total)      nếu total > 0, ngược lại 0
   imbalance = clamp(imbalance, 0, 1)

6. phạt_C = balancePenalty × imbalance = 0.5 × imbalance   ∈ [0, 0.5]
```

Giải thích các lựa chọn:

- **Chỉ tính giảng viên đủ điều kiện:** người không dạy được môn nào đang có lớp (ví dụ một giảng
  viên chỉ có môn không xuất hiện trong bộ lớp) không bị coi là "thiếu tiết" và không kéo `target`
  xuống. Ngược lại, người đủ điều kiện nhưng chưa được giao lớp vẫn có `load = 0` và bị tính lệch.
- **Dung sai `1.0` tiết:** vì tải là số nguyên nên không phải lúc nào cũng chia đều tuyệt đối; lệch
  trong khoảng `±1` tiết so với `target` không bị phạt (`excess = 0`).
- **Mẫu số `2 × total`:** đây là tổng độ lệch tối đa lý thuyết khi dồn hết tiết cho một người. Nhờ đó
  `imbalance ∈ [0, 1]`, phạt C luôn `≤ 0.5` điểm — nhỏ hơn một vi phạm cứng (`1.0`) dù bài toán có bao
  nhiêu giảng viên.
- Nếu mọi lớp đều có giảng viên và mọi giảng viên được gán đều thuộc `eligible_ids` (trường hợp bình
  thường của GA), `loads` có tổng `total` bằng tổng thời lượng các lớp.

Hàm trả về dict `{"loads", "eligible", "total", "target", "maxDeviation", "excess", "imbalance",
"penalty"}` để `Trace` và `HtmlOutput` dùng lại mà không tính lặp.

### 3.3. Công thức điểm và fitness

Với mỗi lớp `c` và tiêu chí cứng `i ∈ {P, G, N}`:

```text
điểm(c, i) = 1                 nếu cờ đạt
             1 - w_i = 0       nếu cờ vi phạm
```

Tổng điểm cứng:

```text
hard_score = Σ_c Σ_i điểm(c, i) = 3N − V_P − V_G − V_N
```

trong đó `V_P, V_G, V_N` là **số lớp** vi phạm tiêu chí tương ứng (không phải số cặp).

Điểm trừ mềm:

```text
soft = 0.2 × n_busy + 0.5 × imbalance
```

Fitness:

```text
F = (hard_score − soft) / (3N)
  = 1 − (V_P + V_G + V_N + 0.2 × n_busy + 0.5 × imbalance) / (3N)
```

Mẫu số `3N` chính là `len(self._criteria)` vì mỗi lớp có 3 tiêu chí cứng.

**Tính chất:**

```text
F = 1.0  ⇔  V_P = V_G = V_N = 0,  n_busy = 0  và  excess = 0
```

(`excess = 0` tức mọi giảng viên đủ điều kiện có tải lệch không quá `balanceTolerance = 1.0` tiết; họ
không nhất thiết phải bằng nhau tuyệt đối.)

```text
Nếu không có vi phạm cứng:  1 − (0.2N + 0.5)/(3N) ≤ F ≤ 1
Nếu có vi phạm cứng:        F có thể xuống tới −(0.2N + 0.5)/(3N) < 0
```

Diễn giải theo điểm:

| Vi phạm | Điểm bị trừ | Với bộ mini (3N = 18) | Với bộ thật (3N = 144) |
|---|---:|---:|---:|
| 1 cờ cứng sai (`P`, `G` hoặc `N`) | `1.0` | `0.055556` | `0.006944` |
| 1 lớp dính khung bận của GV (B) | `0.2` | `0.011111` | `0.001389` |
| C lệch tải tối đa (`imbalance = 1`) | `0.5` | `0.027778` | `0.003472` |

Vì `0.2 < 1.0` và tổng phạt C `≤ 0.5 < 1.0`, một vi phạm mềm **không bao giờ đắt bằng** một vi phạm
cứng: GA luôn ưu tiên sửa P/G/N trước rồi mới tối ưu B, C.

### 3.4. Cách code tính fitness

`Schedule.calculateFitness()` làm đúng các bước sau:

```text
1. score = 0 ; ci = 0
2. Với từng cặp (c, reservation_index) trong _classes.items():
     a. Giải mã reservation = Reservation.parse(reservation_index) → (day, time, room)
     b. P = not Criteria.isRoomOverlapped(slots, reservation, c.Duration)
        me._criteria[ci + 0] = P
     c. G = not Criteria.isOverlappedProf(slots, c, numberOfRooms,
                                          day × (H × R) + time, _professors)
        _criteria[ci + 1] = G
     d. N = not Criteria.isInLunchBreak(time, c.Duration)
        _criteria[ci + 2] = N
     e. Với i = 0..2:
            nếu _criteria[ci + i]: score += 1
            ngược lại:             score += 1 − weights[i]   (weights[i] = 1.0)
     f. ci += 3
3. Phạt B:
     softPenalty = 0
     Với từng lớp c trong _classes:
        prof = _professors.get(c)
        nếu prof is None hoặc prof.BusySlots rỗng: bỏ qua
        day, time = Reservation.parse(_classes[c]).Day, .Time
        với off = 0..dur(c)-1:
            nếu prof.isBusyAt(day, time + off):
                softPenalty += Criteria.busyPenalty   (= 0.2)
                break                                  (chỉ một lần cho lớp này)
4. Phạt C:
     balance = Criteria.teachingBalance(configuration, _classes, _professors)
     softPenalty += balance["penalty"]
5. score -= softPenalty
6. _fitness = score / len(_criteria) = score / (3N)
```

Trong code không lưu `V_P, V_G, V_N` thành thuộc tính; chúng chỉ là ký hiệu toán học để giải thích
công thức. `_criteria` là nguồn duy nhất để `Trace` đếm `counts` và vẽ badge.

### 3.5. Kiểm tra từng tiêu chí trong code

#### (a) Trùng phòng — `P`

`Criteria.isRoomOverlapped(slots, reservation, dur)`:

```python
p = hash(reservation)                     # = idx(d, t, r)
cls = slots[p : p + dur]
return any(len(slot) > 1 for slot in cls)
```

Công thức:

```text
P_c = 1  ⇔  ∀ k ∈ [0, dur(c)-1]: |slots[p + k]| = 1
```

Nếu một ô có từ 2 lớp trở lên, **mọi lớp chiếm ô đó** đều bị `P = 0`, vì mỗi lớp khi kiểm tra đều
thấy ô có nhiều hơn 1 phần tử.

#### (b) Trùng giảng viên — `G`

`Criteria.isOverlappedProf(slots, cc, numberOfRooms, timeId, professors)`:

```python
prof = professors.get(cc)
if prof is None:
    return False                          # lớp chưa có GV → không có trùng lịch GV

dur = cc.Duration
for mỗi phòng trong numberOfRooms:        # timeId += DAY_HOURS sau mỗi phòng
    for j in range(timeId, timeId + dur):
        for cc1 in slots[j]:
            if cc1 != cc and professors.get(cc1) == prof:
                return True
return False
```

Với `timeId = day × (H × R) + time` (ô `(ngày, offset)` ở phòng 0), mỗi lần cộng
`Constant.DAY_HOURS = 13` là nhảy sang phòng kế tiếp trong cùng ngày. Vì vậy hàm quét **mọi phòng**
trong cùng khung giờ của lớp.

Công thức:

```text
G_c = 1  ⇔  không tồn tại c' ≠ c và k, k' sao cho:
             cùng ngày, giờ(c,k) = giờ(c',k'), và professor(c) = professor(c')
```

So sánh giảng viên theo `Id` (qua `Professor.__eq__`/`__hash__`). Cặp trùng làm **cả hai** lớp mất G.
Lớp có `prof = None` luôn được coi là đạt G; nó cũng không bị phạt B và không được cộng tải cho C.

#### (c) Đè khung nghỉ trưa — `N`

`Criteria.isInLunchBreak(timeId, dur)`:

```python
return timeId <= Constant.LUNCH_PERIOD < timeId + dur     # LUNCH_PERIOD = 6
```

`timeId` ở đây được `calculateFitness` truyền vào là **offset bắt đầu** `time` của lớp (0..12).
Công thức:

```text
N_c = 1  ⇔  không có  t ≤ 6 < t + dur(c)
```

Vì `randomTime` đã lọc offset chồng nghỉ trưa khi sinh khởi tạo/đột biến và `crossover` chỉ sao
chép nguyên khối từ cha mẹ, cờ N trên thực tế **luôn đạt** trong mọi cá thể do GA sinh ra; N tồn tại
như "lưới an toàn" cho trường hợp vị trí được tạo bằng cách khác.

#### (d) Khung bận giảng viên — `B`

`Professor.isBusyAt(day, time)` chỉ là `(day, time) in self.BusySlots`. `calculateFitness` duyệt từng
lớp có giảng viên và `BusySlots` không rỗng, giải mã `(day, time)` của lớp rồi thử từng `off` trong
`0..dur-1`; chỉ cần một ô `(day, time + off)` nằm trong tập bận là cộng `0.2` và `break`. Vì vậy B
phạt **theo lớp**, không phạt theo số ô bận; một lớp dài 4 tiết nằm trọn trong khung bận vẫn chỉ mất
`0.2` điểm.

#### (e) Cân bằng tải — `C`

`Criteria.teachingBalance(configuration, classes, professors)` được gọi một lần trong
`calculateFitness`. Hàm:

1. Duyệt `classes.items()` để cộng `Duration` vào `loads[prof.Id]` cho từng lớp có giảng viên.
2. Lấy `eligible_ids = configuration.eligibleProfessorIds()`:
   ```python
   course_ids = {cc.Course.Id for cc in self._courseClasses}
   ids = {p.Id for course_id in course_ids
                for p in self._professorsByCourse.get(course_id, ())}
   ```
3. Tính `target = total / len(eligible_ids)` (mặc định 0 nếu không có giảng viên đủ điều kiện).
4. Với từng ID đủ điều kiện: `deviation = |loads.get(id, 0) - target|`; cộng vào `excess` phần vượt
   `balanceTolerance = 1.0`; ghi nhận `maxDeviation`.
5. `imbalance = excess / (2 × total)` (0 nếu `total = 0`), chặn trong `[0, 1]`.
6. Trả `penalty = balancePenalty × imbalance = 0.5 × imbalance`.

Chú ý hàm **không** trả về một cờ nhị phân cho từng lớp như P/G/N; C là một đại lượng toàn cục đưa
vào cùng công thức fitness. Vì thế C có thể thay đổi khi dù chỉ một lớp đổi giảng viên và làm tải
của hai người cùng lúc thay đổi.

### 3.6. Ví dụ tính fitness thật

#### (a) Bộ mini — cá thể đầu tiên `seed 2`

Cá thể ở §2.4 có chuỗi cờ `111101111111111101` (class-major, 3 cờ/lớp):

| Lớp | P | G | N | Ghi chú |
|---:|:-:|:-:|:-:|---|
| 0 | ✔ | ✔ | ✔ | ổn |
| 1 | ✔ | ✗ | ✔ | Cô A dạy lớp 1 (ngày 3, P1, offset 10–11) và lớp 5 (ngày 3, P2, offset 9–10) → trùng offset 10 |
| 2 | ✔ | ✔ | ✔ | ổn |
| 3 | ✔ | ✔ | ✔ | ổn |
| 4 | ✔ | ✔ | ✔ | ổn |
| 5 | ✔ | ✗ | ✔ | cùng cặp trùng với lớp 1 |

```text
V_P = 0, V_G = 2, V_N = 0  →  hard_score = 18 − 2 = 16

B: Cô A bận ngày 0, các lớp của Cô A ở ngày 2–3 → n_busy = 0 → phạt B = 0

C:
  loads = {1: 10, 2: 2}
    (Cô A dạy lớp 0,1,3,4,5 → 5 lớp × 2 = 10 tiết; Thầy B dạy lớp 2 → 2 tiết)
  E = 2, total = 12 → target = 6.0
  dev(1) = |10 − 6| = 4 → vượt dung sai 1: 3
  dev(2) = |2 − 6| = 4 → vượt dung sai 1: 3
  excess = 6 ; imbalance = 6 / (2 × 12) = 0.25
  phạt C = 0.5 × 0.25 = 0.125

F = (16 − 0 − 0.125) / 18 = 15.875 / 18 = 0.881944...
```

#### (b) Bộ mini — cá thể `seed 3` (có cả B và C)

Cha trong phép lai ở §7 có chuỗi `111001111111111001`, tức lớp #1 (ô `0` → ngày 0, P1, offset 0–1)
và lớp #5 (ô `1` → ngày 0, P1, offset 1–2) **cùng** sai P và G: cả hai cùng Cô A và cùng chiếm ô
offset 1 ở phòng P1 ngày 0:

```text
V_P = 2, V_G = 2, V_N = 0 → hard_score = 18 − 4 = 14

B: lớp #1 (ô 0, ngày 0, offset 0–1, Cô A) dính ô bận (0,1);
   lớp #5 (ô 1, ngày 0, offset 1–2, Cô A) dính ô bận (0,1),(0,2)
   → n_busy = 2 → phạt B = 2 × 0.2 = 0.4

C: loads = {1: 8, 2: 4} (Cô A dạy lớp #1,#3,#4,#5; Thầy B dạy lớp #0,#2; mỗi lớp 2 tiết)
   target = 6.0; dev = 2 và 2 → excess = (2−1)+(2−1) = 2
   imbalance = 2 / 24 = 0.0833333 ; phạt C = 0.5 × 0.0833333 = 0.0416667

F = (14 − 0.4 − 0.0416667) / 18 = 13.5583333 / 18 = 0.7532407 ≈ 0.753241
```

#### (c) Bộ thật — cá thể `seed 7` (48 lớp)

Một cá thể ngẫu nhiên trên `GaSchedule.json` (tạo từ `np.random.seed(7)` — đoạn tái lập ở báo cáo
§3.2) có kết quả chấm độc lập:

| Đại lượng | Giá trị |
|---|---|
| Cờ P đạt / vi phạm | 15 / 48 → `V_P = 33` |
| Cờ G đạt / vi phạm | 11 / 48 → `V_G = 37` |
| Cờ N đạt / vi phạm | 48 / 48 → `V_N = 0` |
| Tổng cờ đạt | 74 / 144 |
| B (`busy: []` toàn bộ) | `n_busy = 0` |
| Tải 5 giảng viên | 29, 13, 63, 16, 39 (tổng 160, `target = 32`) |
| `excess` (dung sai 1) | `2 + 18 + 30 + 15 + 6 = 71` |
| `imbalance` | `71 / (2 × 160) = 71 / 320 = 0.221875` |
| Phạt C | `0.5 × 0.221875 = 0.1109375` |

```text
hard_score = 144 − 33 − 37 − 0 = 74
score = 74 − 0 − 0.1109375 = 73.8890625
F = 73.8890625 / 144 = 0.51311849...
```

Khớp `Schedule.fitness` của chương trình.

#### (d) Ý nghĩa với ngưỡng dừng `minFitness = 0.999`

- Với bộ thật (`3N = 144`): một cờ cứng sai duy nhất đã làm `F ≤ 143/144 ≈ 0.993056 < 0.999`; do
  đó muốn vượt `0.999` phải **không sai cứng nào** và không có lớp dính B (trên bộ thật B = 0 sẵn).
  Khi đó `F = 1 − phạt_C/144 > 0.999 ⇔ phạt_C < 0.144`. Vì `phạt_C = excess/640` trên bộ thật
  (total = 160), **một lượng lệch tải vừa phải vẫn có thể dừng sớm**: ví dụ `excess = 1` cho
  `phạt_C = 0.0015625`, `F ≈ 0.999989 > 0.999`. Vì vậy `minFitness = 0.999` trên bộ 48 lớp không
  đồng nghĩa "cân bằng hoàn hảo", chỉ đảm bảo không còn vi phạm cứng.
- Với bộ mini (`3N = 18`): một cờ cứng sai làm `F ≤ 17/18 ≈ 0.944`; một lớp dính B làm giảm
  `0.011111`; phạt C nhỏ nhất khi lệch tải là `0.041667` (`loads 8/4`, `excess = 2`) → `F ≤ 0.997685`.
  Do đó muốn `F > 0.999` trên mini phải có `F = 1` (không sai cứng, không dính B, `excess = 0`).

---

## 4. Các tham số và cách chuẩn hóa

### 4.1. Giá trị mặc định

Từ `model/AlgorithmParameters.py` (`DEFAULTS`) và constructor của `GeneticAlgorithm`:

| Tham số | Ký hiệu | Mặc định | Ý nghĩa |
|---|---:|---:|---|
| `numberOfChromosomes` | `n` | 100 | Số cá thể trong quần thể |
| `trackBest` | `B` | 5 | Số cá thể tốt nhất được giữ lại, không bị thay thế |
| `replaceByGeneration` | `Rgen` | 8 | Số cá thể bị thay bằng con mỗi thế hệ |
| `numberOfCrossoverPoints` | `K` | 2 | Số điểm cắt khi lai ghép |
| `mutationSize` | `M` | 2 | Số lần di chuyển lớp trong một lần đột biến |
| `crossoverProbability` | `Pc` | 80 | Xác suất lai ghép (tham số danh nghĩa) |
| `mutationProbability` | `Pm` | 3 | Xác suất đột biến (tham số danh nghĩa) |
| `maxIterations` | `Gmax` | 1000 | Số thế hệ tối đa |
| `maxStagnation` | `Smax` | 100 | Dừng sau `Smax` thế hệ liên tiếp không cải thiện |
| `minFitness` | — | 0.999 | Ngưỡng fitness để dừng sớm (so sánh nghiêm `>`) |
| `maxRepeat` | — | 9999 | Tham số của `run()`, dùng cho nhánh tăng cường khi trì trệ |

Ví dụ minh hoạ xuyên suốt dùng bộ mini với cấu hình:
`n = 40, trackBest = 3, replaceByGeneration = 4, K = 2, M = 1, Pc = 80, Pm = 30,
maxIterations = 80, maxStagnation = 80`. Bộ thật dùng mặc định.

### 4.2. Chuẩn hóa trong code

`AlgorithmParameters.normalize(values, numberOfClasses)` kiểm tra từng field theo `FIELDS`:

```text
numberOfChromosomes       int   2..1000
trackBest                 int   1..1000   (sau đó ≤ numberOfChromosomes − 1)
replaceByGeneration       int   1..1000   (sau đó ≤ numberOfChromosomes − trackBest)
numberOfCrossoverPoints   int   1..50     (sau đó ≤ số lớp)
mutationSize              int   1..50     (sau đó ≤ số lớp)
crossoverProbability      int   0..100
mutationProbability       int   0..100
maxIterations             int   1..100000
maxStagnation             int   1..100000
minFitness                float 0.0..1.0  (hữu hạn)
```

Giá trị ngoài khoảng bị từ chối bằng `ParameterError` (khác với các bất biến tổ hợp bị hạ xuống):

```text
trackBest ≤ n − 1                (luôn chừa ít nhất 1 chỗ cho con)
replaceByGeneration ≤ n − trackBest
K ≤ N                            (tránh vòng chọn điểm cắt lặp vô hạn)
M ≤ N
```

Nếu khởi tạo `GeneticAlgorithm` trực tiếp (không qua `normalize`), constructor vẫn tự kẹp:

```text
n    = max(2, int(numberOfChromosomes))
B    = min(max(1, int(trackBest)), n − 1)
Rgen = max(1, int(replaceByGeneration)) ; nếu > n − B thì = n − B
Pc   = max(0, min(100, int(crossoverProbability)))
Pm   = max(0, min(100, int(mutationProbability)))
K    = max(1, int(numberOfCrossoverPoints))
M    = max(1, int(mutationSize))
Gmax = max(1, maxIterations) ; Smax = max(1, maxStagnation)
```

### 4.3. Xác suất thực thi thực tế

Trong `Schedule.crossover` và `Schedule.mutation`:

```python
if randrange(100) > probability:
    # bỏ qua phép toán
```

`randrange` ở đây là `numpy.random.randint`, sinh số nguyên `0..99`. Điều kiện bỏ qua là `x > p`,
nên **thực thi** khi `x ≤ p`. Số giá trị `x` thỏa mãn là `p + 1` (với `p < 100`). Vì vậy:

```text
P_thực_thi(p) = min(1, (p + 1) / 100)
```

| Tham số danh nghĩa | Xác suất thực thi |
|---:|---:|
| `Pc = 80` | `81/100 = 81 %` |
| `Pc = 3` | `4/100 = 4 %` |
| `Pm = 30` | `31/100 = 31 %` |
| `Pc = 0` | `1/100 = 1 %` |
| `Pm = 0` | `1/100 = 1 %` |
| `Pc = 100` | `100 %` |

> Nếu mô tả theo ý định thiết kế, ta nói xác suất là `Pc %` và `Pm %`. Nếu mô tả **đúng code hiện
> tại**, phải dùng `(p + 1) %`. Tài liệu này ưu tiên mô tả đúng code.

---

## 5. Các bước thực hiện chi tiết

### Bước 0 — Đọc cấu hình và tạo prototype

**Mục tiêu:** chuyển dữ liệu JSON thành các đối tượng bài toán.

```python
configuration = Configuration()
configuration.parseFile(file_name)
```

Kết quả:

```text
configuration.numberOfRooms          = R
configuration.numberOfCourseClasses  = N
configuration.numberOfProfessors     = số giảng viên
configuration.courseClasses          = [c0, c1, ..., c(N-1)]   ← thứ tự gen
configuration._professorsByCourse    = {courseId: [Professor, ...]}
```

`Configuration.parseFile` (`model/Configuration.py:206`) đọc danh sách object một khoá
(`prof` / `course` / `room` / `class`), gọi hàm parse tương ứng, rồi dựng `_professorsByCourse`.
`Room` và `CourseClass` lấy ID tự tăng theo thứ tự đọc (`Room.restartIDs()`,
`CourseClass.restartIDs()` được gọi đầu `parseFile`); `Professor` và `Course` có `id` tường minh.
`class` tra môn ngay khi đọc nên mọi object `course` phải đứng trước `class` mà nó tham chiếu.
`CourseClass` giờ chỉ còn `Course` và `Duration` — **không còn giảng viên cài sẵn, không có nhóm SV,
không có sức chứa**.

Sau đó `GeneticAlgorithm.__init__` tạo:

```python
prototype = Schedule(configuration)
```

Đây là **prototype rỗng**: `_slots` gồm `D×H×R` list rỗng, `_classes = {}`, `_professors = {}`,
`_criteria` toàn `False` dài `3N`, `_fitness = 0`. Prototype dùng làm khuôn để sinh nhiễm sắc thể.

---

### Bước 1 — Khởi tạo quần thể

**Công thức:** với mỗi cá thể `k = 1..n`, với mỗi lớp `c` theo thứ tự `courseClasses`:

```text
d ~ Uniform{0, ..., D-1}
r ~ Uniform{0, ..., R-1}
t ~ Uniform(times_hợp_lệ(dur(c)))       # randomTime: loại khối chồng offset 6
p = idx(d, t, r)
slots[p .. p+dur(c)-1] ← các danh sách thêm c
classes[c] = p
prof = Uniform(danh sách GV dạy được môn(c))   (None nếu danh sách rỗng)
professors[c] = prof
```

**Code:** `GeneticAlgorithm.initialize` gọi `prototype.makeNewFromPrototype()` cho từng vị trí quần
thể. Trong `Schedule.makeNewFromPrototype`:

```python
new_chromosome = self.copy(self, True)   # Schedule rỗng cùng configuration
for c in configuration.courseClasses:
    dur = c.Duration
    day  = randrange(DAYS_NUM)
    room = randrange(nr)
    time = Schedule.randomTime(dur)
    reservation = Reservation.getReservation(nr, day, time, room)
    p = hash(reservation)
    for i in range(dur - 1, -1, -1):
        new_chromosome_slots[p + i].append(c)
    new_chromosome_classes[c] = p
    new_chromosome_professors[c] = new_chromosome._randomProfessorFor(c)
new_chromosome.calculateFitness()
```

`randomTime` không dùng `randrange(H - dur)` cũ; nó sinh **đúng tập offset hợp lệ** đã liệt kê ở
§2.3:

```python
times = [t for t in range(Constant.DAY_HOURS - dur + 1)
         if not (t <= Constant.LUNCH_PERIOD < t + dur)]
return times[randrange(len(times))]
```

**Đầu ra:** `n` nhiễm sắc thể ngẫu nhiên, mỗi cá thể đã có `_criteria` và `_fitness`.

**Lưu ý:**

- Các lớp được xếp **hoàn toàn ngẫu nhiên**, không kiểm tra trùng phòng/giảng viên; vì vậy thế hệ 0
  thường có fitness thấp.
- `randrange` trong `Schedule` là `numpy.random.randint`; `randomTime` cũng dùng `randrange` NumPy.
- Giảng viên được rút đều trong `_professorsByCourse[môn]`; nếu môn không có ai dạy, lớp nhận `None`.
- Trong `initialize` của GA, dòng `self.addToBest(i)` bị chú thích: nhóm tốt nhất **không** được nạp
  từ quần thể ban đầu (phân tích ở §9.2).
- Mỗi lần rút `(day, room, time)` độc lập cho từng lớp; hai lớp có thể trùng ô hoặc trùng giảng viên.

Ví dụ với bộ mini (`dur = 2`): mỗi lớp Toán có `5 ngày × 2 phòng × 10 offset × 2 GV = 200` lựa chọn
thô; lớp Lý có `5 × 2 × 10 × 1 = 100` lựa chọn (chỉ Cô A dạy được Lý). Không gian thô của cả 6 lớp
khoảng `200⁴ × 100² = 1.6 × 10¹³` — GA không liệt kê mà dùng fitness dẫn đường.

---

### Bước 2 — Đánh giá fitness

**Công thức:**

```text
F = [Σ_c (P_c + G_c + N_c) − 0.2 × n_busy − 0.5 × imbalance] / (3N)
```

**Code:** `Schedule.calculateFitness()` (xem §3.4).

**Khi nào được gọi?**

- Cuối `makeNewFromPrototype` — sau khi khởi tạo.
- Cuối `Schedule.crossover` — sau khi ghép gen (nhánh không lai trả bản sao cha, không gọi lại).
- Cuối `Schedule.mutation` — sau khi di chuyển xong `M` lớp và gán lại giảng viên, nhưng **chỉ khi**
  đột biến thực sự xảy ra (nếu bị bỏ qua do xác suất thì fitness giữ nguyên từ bước trước).

---

### Bước 3 — Bắt đầu vòng lặp thế hệ và kiểm tra dừng

**Code:** `GeneticAlgorithm.run(maxRepeat=9999, minFitness=0.999, maxIterations=None, maxStagnation=None)`.

Thứ tự công việc:

```text
0. clearBest()                                  # xoá _bestFlags, _currentBestSize = 0
   initialize(self._chromosomes)                # sinh n cá thể ngẫu nhiên
   random.seed(round(time() * 1000))            # mồi Python RNG theo đồng hồ
   currentGeneration = 0; repeat = 0; lastBestFit = 0.0

1. Lặp while currentGeneration < maxIterations:
     a. best = self.result                      # đọc ở ĐẦU thế hệ
     b. nếu best.fitness > minFitness: break    # điều kiện đích (nghiêm >)
     c. difference = |best.fitness − lastBestFit|
        nếu difference <= 1e-7: repeat += 1
        ngược lại:              repeat = 0
     d. nếu repeat >= maxStagnation: break
     e. nếu repeat > maxRepeat / 100:
            random.seed(round(time() * 1000))
            self.set_replace_by_generation(self._replaceByGeneration * 3)
            self._crossoverProbability += 1
     f. self.replacement(self._chromosomes, self._replaceByGeneration)
     g. lastBestFit = best.fitness
     h. Trace.trace(self, currentGeneration + 1, repeat)
     i. currentGeneration += 1
```

**Giải thích từng điều kiện:**

#### (a) Dừng khi đạt fitness mục tiêu

```python
if best.fitness > minFitness:
    break
```

- So sánh **nghiêm** `>` chứ không phải `>=`; vì vậy `minFitness = 0.999` chỉ dừng khi `F ≥ 0.999` với
  bước nhảy đủ lớn (thực tế `F > 0.999`).
- `best` là `self.result` đọc trước khi thay thế; với `minFitness = 0.999`, trên bộ thật `3N = 144`,
  một vi phạm cứng đã làm `F ≤ 0.993056`, nên dừng sớm đòi hỏi hết vi phạm cứng (và phạt C đủ nhỏ —
  xem §3.6(d)).

#### (b) Đếm số thế hệ trì trệ

```python
difference = abs(best.fitness - lastBestFit)
if difference <= 0.0000001:       # 1e-7
    repeat += 1
else:
    repeat = 0
```

- `repeat` là số thế hệ liên tiếp fitness tốt nhất **không đổi quá `1e-7`**.
- `lastBestFit` ban đầu bằng `0.0`. Ở lần lặp đầu, `best.fitness` thường > 0 nên `difference > 1e-7`
  → `repeat = 0`; nếu fitness ban đầu xấp xỉ 0 thì có thể tăng sớm.
- `best` được lấy **trước** khi thay thế ở thế hệ hiện tại, nên `lastBestFit` là fitness tốt nhất ở
  đầu thế hệ trước.

#### (c) Dừng khi trì trệ quá lâu

```python
if repeat >= maxStagnation:
    break
```

- Mặc định dừng sau 100 thế hệ liên tiếp không cải thiện.
- Đây thường là điều kiện dừng thực tế khi `minFitness` quá cao trên bộ 48 lớp.

#### (d) Tăng cường khi trì trệ rất lâu

```python
if repeat > (maxRepeat / 100):
    random.seed(round(time() * 1000))
    self.set_replace_by_generation(self._replaceByGeneration * 3)
    self._crossoverProbability += 1
```

- `maxRepeat` mặc định `9999` → `maxRepeat / 100 = 99.99`; điều kiện chỉ đúng khi `repeat ≥ 100`.
- Với `maxStagnation = 100` (mặc định), bước (c) `break` ngay tại `repeat = 100` **trước khi** nhánh
  này chạy. Nhánh chỉ có tác dụng khi `maxStagnation > 100` (hoặc hạ `maxRepeat`).
- Khi chạy: mồi lại Python RNG theo đồng hồ (không ảnh hưởng NumPy), tăng `replaceByGeneration` lên
  gấp 3 (bị chặn trần bởi `n − trackBest` qua `set_replace_by_generation`), và tăng
  `_crossoverProbability` thêm 1 (không có giới hạn trên, tới `≥ 99` thì phép lai luôn xảy ra vì
  `randrange(100) > p` không còn đúng). Không có cơ chế phục hồi các thay đổi này.

---

### Bước 4 — Chọn cha mẹ

**Code:** `GeneticAlgorithm.selection`.

```python
def selection(self, population):
    length_chromosomes = len(population)
    return (population[randrange(32768) % length_chromosomes],
            population[randrange(32768) % length_chromosomes])
```

**Công thức:**

```text
i1 = randrange(32768) mod n
i2 = randrange(32768) mod n
parent1 = population[i1]
parent2 = population[i2]
```

**Đặc điểm:**

- Chọn **ngẫu nhiên đều** (uniform random), không tournament, không roulette wheel; fitness không tham
  gia bước này.
- Có hoàn lại: `i1` có thể bằng `i2`, tức có thể chọn cùng một cá thể làm cả cha và mẹ.
- `randrange` ở đây là `random.randrange` của Python (khác NumPy trong `Schedule`), nên chịu ảnh
  hưởng của `random.seed(round(time()*1000))` trong `run` và của nhánh tăng cường.
- `32768` không chia hết cho `n` trong nhiều trường hợp nên có sai lệch modulo rất nhỏ (không đáng kể
  với `n = 100`).

---

### Bước 5 — Lai ghép (crossover)

**Code:** `Schedule.crossover(parent, numberOfCrossoverPoints, crossoverProbability)` — `self` là cha
thứ nhất, `parent` là mẹ, trả về **một** con.

#### 5.1. Kiểm tra xác suất

```python
if randrange(100) > crossoverProbability:
    return self.copy(self, False)
```

- Nếu bỏ qua: trả về **bản sao đầy đủ của cha** (`slots`, `classes`, `professors`, `criteria`,
  `fitness` đều sao chép), không lai và không chấm điểm lại.
- Nếu thực hiện: xác suất thực tế là `(Pc + 1) %` như §4.3.

#### 5.2. Chọn điểm cắt

```python
cp = [False] * size
for i in range(numberOfCrossoverPoints, 0, -1):
    while True:
        p = randrange(size)
        if not cp[p]:
            cp[p] = True
            break
```

- Chọn `K` vị trí **phân biệt** trong `0..N-1` (không hoàn lại, rejection sampling).
- Nếu `K > N`, vòng `while` không bao giờ tìm được vị trí chưa chọn → treo vô hạn. Constructor không
  kiểm tra; `AlgorithmParameters.normalize` giới hạn `K ≤ N`, nên muốn an toàn phải đi qua normalize.
  `K = N` hợp lệ về mặt chọn điểm (chọn hết mọi vị trí).

#### 5.3. Ghép gen vị trí và gen giảng viên

```python
n = self.copy(self, True)           # Schedule rỗng cùng configuration
first = randrange(2) == 0           # True: bắt đầu từ self (cha)
for i in range(size):
    if first:
        course_class = course_classes[i]
        reservation_index = classes[course_class]
        n_classes[course_class] = reservation_index
        n_professors[course_class] = self._professors.get(course_class)
    else:
        course_class = parent_course_classes[i]
        reservation_index = parent_classes[course_class]
        n_classes[course_class] = reservation_index
        n_professors[course_class] = parent_professors.get(course_class)

    for j in range(course_class.Duration - 1, -1, -1):
        n_slots[reservation_index + j].append(course_class)

    if cp[i]:
        first = not first

n.calculateFitness()
return n
```

**Công thức khối:** giả sử `K = 2`, điểm cắt sau lớp `c1 < c2`, cha `A`, mẹ `B`. Nếu bắt đầu bằng A:

```text
child = A[0..c1] + B[c1+1..c2] + A[c2+1..N-1]
```

Nếu bắt đầu bằng B:

```text
child = B[0..c1] + A[c1+1..c2] + B[c2+1..N-1]
```

Trong đó `A[i]` / `B[i]` là **toàn bộ gen của lớp thứ i**:

- vị trí bắt đầu `p` (= `reservation_index`);
- toàn bộ `dur(c)` ô mà lớp chiếm trong `_slots`;
- giảng viên được gán cho lớp (gen thứ hai `_professors[c]`).

**Ví dụ với `N = 6`, `K = 2`, cắt sau vị trí 1 và 4, bắt đầu bằng A:**

```text
A = [A0, A1, A2, A3, A4, A5]
B = [B0, B1, B2, B3, B4, B5]
child = [A0, A1, B2, B3, B4, A5]
```

- `i = 0, 1`: lấy A; sau `i = 1` (có điểm cắt) đổi sang B.
- `i = 2, 3, 4`: lấy B; sau `i = 4` (điểm cắt) đổi lại A.
- `i = 5`: lấy A.

**Đặc điểm quan trọng:**

- Mỗi lớp được sao chép **nguyên khối** (vị trí + giảng viên), không bị cắt giữa chừng; vì vậy con
  luôn có đủ `N` lớp, mỗi lớp đúng `dur(c)` ô liên tiếp và một giảng viên.
- Lai ghép **không sửa** xung đột; nó chỉ tạo tổ hợp gen mới rồi `calculateFitness()` đánh giá.
- Code dựa vào giả định mọi nhiễm sắc thể có cùng thứ tự lớp trong `_classes` (thứ tự chèn của
  `configuration.courseClasses`), nên `course_classes[i]` và `parent_course_classes[i]` là cùng lớp.
- Ví dụ số thật với bộ mini: `seed 3`, `K = 2`, `Pc = 100` cho con có fitness `0.866667`, thấp hơn
  mẹ `0.986574` — xem §7.2.

---

### Bước 6 — Đột biến (mutation)

**Code:** `Schedule.mutation(mutationSize, mutationProbability)`.

#### 6.1. Kiểm tra xác suất

```python
if randrange(100) > mutationProbability:
    return
```

Nếu bỏ qua: không thay đổi gì, fitness giữ nguyên từ bước trước. Nếu thực hiện: xác suất thực tế là
`(Pm + 1) %`.

#### 6.2. Di chuyển lớp và gán lại giảng viên

```python
classes = self._classes
numberOfClasses = len(classes)
course_classes = tuple(classes.keys())
for i in range(mutationSize, 0, -1):
    mpos = randrange(numberOfClasses)          # rút CÓ hoàn lại
    cc1 = course_classes[mpos]
    reservation1_index = classes[cc1]
    self.repair(cc1, reservation1_index, None)
    self._professors[cc1] = self._randomProfessorFor(cc1)   # gán lại GV
self.calculateFitness()
```

Mỗi lần `repair(cc1, reservation1_index, reservation2=None)` (`model/Schedule.py:260`):

```text
1. Nếu reservation1_index > −1:
       với j = 0..dur−1:
           while cc1 in slots[old + j]: slots[old + j].remove(cc1)   # gỡ hết
2. Vì reservation2 = None, chọn ngẫu nhiên:
       d ~ Uniform{0..D-1}
       r ~ Uniform{0..R-1}
       t = randomTime(dur)        # đã loại khối chồng nghỉ trưa
       p_new = idx(d, t, r)
3. Với j = 0..dur−1:
       slots[p_new + j].append(cc1)
4. self._classes[cc1] = p_new
```

`repair` là chỗ duy nhất sửa `_classes`/`_slots`. Dùng `while cc1 in cl` để gỡ sạch cả trường hợp
một ô chứa lớp này nhiều lần (gen trùng lặp có thể xuất hiện sau lai ghép).

#### 6.3. Tính fitness

```python
self.calculateFitness()
```

- Chỉ gọi **một lần** sau khi đã di chuyển xong `M` lớp và gán lại giảng viên.
- Không kiểm tra xung đột trong lúc di chuyển; đột biến là "mù" (blind), sau đó fitness mới đánh giá.

#### 6.4. Đặc điểm

- `M` lần chọn lớp **có hoàn lại**: một lớp có thể được chọn nhiều lần, nên `M` không có nghĩa là
  "M lớp khác nhau". Nếu `M = N`, vẫn có thể có lớp không được chọn và lớp khác bị chọn nhiều lần.
- Vị trí mới có thể trùng vị trí cũ; khi đó lớp không đổi vị trí nhưng giảng viên vẫn được gán lại ngẫu
  nhiên (có thể giữ nguyên nếu rút trúng người cũ).
- Đột biến sửa **cả hai khối gen** (vị trí và giảng viên) để thoát cực trị địa phương mà lai ghép một
  mình không vượt được.
- Ví dụ số thật với bộ mini: `seed 2`, `mutation(1, 100)`: `0.881944 → 0.997685` (xem §7.3).

---

### Bước 7 — Thay thế và cập nhật nhóm tốt nhất

**Code:** `GeneticAlgorithm.replacement`.

```python
offspring = replaceByGeneration * [None]
for j in range(replaceByGeneration):
    parent = selection(population)
    offspring[j] = parent[0].crossover(
        parent[1], numberOfCrossoverPoints, crossoverProbability
    )
    offspring[j].mutation(mutationSize, mutationProbability)

    ci = randrange(32768) % length_chromosomes
    while isInBest(ci):
        ci = randrange(32768) % length_chromosomes

    population[ci] = offspring[j]
    self.addToBest(ci)
return offspring
```

**Công thức chọn vị trí thay thế:**

```text
ci ~ Uniform{0..n-1}
ci phải là cá thể không nằm trong nhóm tốt nhất (_bestFlags[ci] == False)
```

**Đặc điểm:**

- Mỗi vòng tạo **một** con và thay nó vào **một** vị trí; `Rgen` vòng lặp.
- `ci` có thể trùng vị trí vừa bị thay trong cùng thế hệ (vì chỉ kiểm tra `isInBest`, không kiểm tra
  "đã thay trong thế hệ này"), nên số vị trí **khác nhau** bị thay có thể nhỏ hơn `Rgen`.
- Không bao giờ thay cá thể đang ở trong nhóm tốt nhất (elitism): `while isInBest(ci)` rút lại.
- Sau khi thay, `addToBest(ci)` xét đưa cá thể mới vào nhóm tốt.
- Nếu phép lai bị bỏ qua, con là bản sao cha; nếu đột biến cũng bị bỏ qua, con giống hệt cha/mẹ với
  cùng fitness.

#### 7.1. Cơ chế `addToBest`

Nhóm tốt nhất là mảng `bestChromosomes` kích thước `trackBest`, sắp xếp **giảm dần** theo fitness;
`bestFlags[i]` đánh dấu chỉ số `i` thuộc nhóm; `currentBestSize` là số phần tử đang có.

```python
if (currentBestSize == len(bestChromosomes)
        and fitness[bestChromosomes[currentBestSize - 1]] >= fitness[new]) \
        or bestFlags[new]:
    return

i = currentBestSize
while i > 0:
    pos = bestChromosomes[i - 1]
    if i < len(bestChromosomes):
        if fitness[pos] > fitness[new]:
            break
        bestChromosomes[i] = pos
    else:
        bestFlags[pos] = False       # đẩy cá thể tệ nhất ra khỏi nhóm
    i -= 1

bestChromosomes[i] = new
bestFlags[new] = True
if currentBestSize < len(bestChromosomes):
    currentBestSize += 1
```

**Tóm tắt logic:**

```text
- Nếu nhóm đã đầy và cá thể mới không tốt hơn cá thể tệ nhất (>=) → bỏ qua.
- Nếu cá thể mới đã ở trong nhóm (bestFlags[new]) → bỏ qua.
- Ngược lại:
    + tìm vị trí chèn theo thứ tự giảm dần (dịch các phần tử kém hơn sang phải);
    + nếu nhóm đầy, đẩy cá thể tệ nhất ra và xoá cờ của nó;
    + ghi cá thể mới vào và đánh dấu bestFlags[new] = True;
    + tăng currentBestSize nếu nhóm chưa đầy.
```

**Kết quả:**

- `bestChromosomes[0]` là cá thể tốt nhất trong nhóm (và do chỉ nhận con tốt hơn tệ nhất khi đã đầy,
  fitness của phần tử đầu không giảm sau khi nhóm đã có phần tử).
- `result` trả về `population[bestChromosomes[0]]`.
- Các cá thể trong nhóm được bảo vệ: `replacement` không chọn `ci` nếu `isInBest(ci)`.

#### 7.2. Điểm rất quan trọng: nhóm tốt chỉ nhận con lai

Trong `GeneticAlgorithm.initialize`:

```python
for i in range(0, length_chromosomes):
    population[i] = prototype.makeNewFromPrototype()
    # self.addToBest(i)   ← bị chú thích
```

Vì dòng `addToBest(i)` bị chú thích, **quần thể ban đầu không được nạp vào nhóm tốt**. Nhóm tốt chỉ
bắt đầu được nạp từ những con lai đầu tiên trong `replacement`.

Hệ quả:

1. Trước lần thay thế đầu tiên, `result` trả về `population[bestChromosomes[0]]`; với đối tượng GA
   mới, `bestChromosomes` khởi tạo toàn 0 nên là `population[0]`, không phải cá thể tốt nhất của quần
   thể ban đầu.
2. Cá thể tốt nhất của thế hệ 0 có thể bị thay thế bởi một con lai kém hơn và không bao giờ được đưa
   vào nhóm tốt.
3. `result` là "tốt nhất trong số các con lai đã từng được chấp nhận" (và `population[0]` trước lần
   đầu), không chắc là "tốt nhất tuyệt đối của toàn bộ quần thể".
4. Sau khi nhóm đã có phần tử, fitness của `result` không giảm khi thêm cá thể mới (nhóm giữ theo thứ
   tự giảm dần); tuy nhiên lần chuyển từ `population[0]` sang con lai đầu tiên có thể làm `result`
   giảm.

---

### Bước 8 — Cập nhật trạng thái và lặp

Sau khi thay thế, vẫn trong vòng lặp:

```python
lastBestFit = best.fitness
Trace.trace(self, currentGeneration + 1, repeat)
currentGeneration += 1
```

- `best` là cá thể tốt nhất **trước** khi thay thế ở thế hệ này.
- `lastBestFit` được cập nhật bằng fitness đó, phục vụ so sánh trì trệ ở thế hệ sau.
- `Trace.trace` in tiến trình và lưu ảnh chụp; không ảnh hưởng thuật toán. Lưu ý `Trace.trace` đọc
  lại `algorithm.result` **sau** khi thay thế, nên ảnh chụp/console là trạng thái quần thể mới, còn
  phép thử dừng ở đầu vòng là kết quả của thế hệ trước.
- `currentGeneration` tăng 1; vòng lặp tiếp tục cho đến khi một trong các điều kiện dừng ở Bước 3 thỏa.

---

### Bước 9 — Trả kết quả

Khi dừng:

```python
@property
def result(self):
    return self._chromosomes[self._bestChromosomes[0]]
```

`ConsoleApp.run_schedule` lấy

```python
alg.result
```

rồi truyền cho `HtmlOutput.getResult` để hiển thị thời khóa biểu. Nếu chưa có cá thể nào được nhận
vào nhóm tốt (chưa chạy replacement nào), `result` là `population[0]` với GA mới; nếu chạy lại cùng
đối tượng, `clearBest` không xoá nội dung `bestChromosomes` nên trước lần `addToBest` đầu tiên
`result` tạm trỏ theo chỉ số cũ (vẫn là một cá thể hợp lệ của quần thể vừa tạo).

---

## 6. Pseudocode đầy đủ

### 6.1. Hàm fitness

```text
function evaluate(chromosome):
    V = [0, 0, 0]                    # V_P, V_G, V_N
    score = 0
    ci = 0

    for each (c, startIndex) in chromosome.classes (theo thứ tự chèn):
        (d, t, r) = decode(startIndex)
        dur = c.duration

        # P: trùng phòng
        P = true
        for k in 0 .. dur-1:
            if length(chromosome.slots[startIndex + k]) > 1:
                P = false
                break

        # G: trùng giảng viên (quét mọi phòng cùng khung giờ)
        G = true
        prof = chromosome.professors.get(c)
        if prof != none:
            daySize = H * R
            base = d * daySize + t
            for roomIndex in 0 .. R-1:
                for j in base + roomIndex*H .. base + roomIndex*H + dur - 1:
                    for each c1 in chromosome.slots[j]:
                        if c1 != c and chromosome.professors.get(c1) == prof:
                            G = false
                            break
                if not G: break

        # N: khung nghỉ trưa
        N = not (t <= L < t + dur)      # L = 6

        check = [P, G, N]               # lưu vào chromosome._criteria[ci..ci+2]
        for i, ok in enumerate(check):
            if ok:
                score = score + 1
            else:
                score = score + 1 - weights[i]
                V[i] = V[i] + 1
        ci = ci + 3

    # Ràng buộc mềm B: tính THEO LỚP, tối đa 1 lần/lớp
    soft = 0
    for each (c, startIndex) in chromosome.classes:
        prof = chromosome.professors.get(c)
        if prof == none or prof.BusySlots is empty:
            continue
        (d, t, r) = decode(startIndex)
        for off in 0 .. c.duration - 1:
            if prof.isBusyAt(d, t + off):
                soft = soft + busyPenalty       # 0.2
                break                            # một lần cho lớp này

    # Ràng buộc mềm C: cân bằng tải
    imbalance = teachingBalance(chromosome)
    soft = soft + balancePenalty * imbalance     # 0.5 × imbalance

    F = (score - soft) / (3 * N)
    return F, V, soft
```

Với:

```text
function teachingBalance(chromosome):
    loads = empty map
    for each (c, _) in chromosome.classes:
        prof = chromosome.professors.get(c)
        if prof != none:
            loads[prof.id] = loads.get(prof.id, 0) + c.duration

    eligible = configuration.eligibleProfessorIds()
    total = sum(loads.values())
    E = length(eligible)
    target = total / E if E > 0 else 0

    excess = 0
    maxDeviation = 0
    for each profId in eligible:              # kể cả người chưa có lớp (load = 0)
        deviation = abs(loads.get(profId, 0) - target)
        maxDeviation = max(maxDeviation, deviation)
        excess = excess + max(0, deviation - balanceTolerance)   # tolerance = 1.0

    imbalance = 0 if total == 0 else min(1, excess / (2 * total))
    return imbalance
```

### 6.2. Khởi tạo quần thể

```text
function initialize(n):
    population = []
    for k in 1 .. n:
        chromosome = empty_schedule()
        for each class c in configuration.courseClasses:
            d = random(0, D-1)                       # đều, NumPy RNG
            r = random(0, R-1)                       # đều
            t = uniform_choice(randomTime(dur(c)))   # loại offset chồng nghỉ trưa
            p = (d * R + r) * H + t
            place c into chromosome.slots[p .. p+dur(c)-1]
            chromosome.classes[c] = p
            chromosome.professors[c] = random_capable_professor(c)  # None nếu rỗng
        chromosome.fitness = evaluate(chromosome)
        population.append(chromosome)
    return population
```

### 6.3. Lai ghép

```text
function crossover(parent1, parent2, K, Pc):
    if random(0, 99) > Pc:
        return deep_copy(parent1)          # giữ nguyên fitness đã có

    N = number_of_classes
    cuts = choose K distinct positions from 0 .. N-1   # không hoàn lại

    child = empty_schedule()
    source = parent1 if random(0, 1) == 0 else parent2

    for i in 0 .. N-1:
        c = source.class_at(i)             # theo thứ tự lớp
        p = source.start_of(c)
        place c into child.slots[p .. p+dur(c)-1]
        child.classes[c] = p
        child.professors[c] = source.professors.get(c)
        if i in cuts:
            source = the other parent

    child.fitness = evaluate(child)
    return child
```

### 6.4. Đột biến

```text
function mutate(chromosome, M, Pm):
    if random(0, 99) > Pm:
        return

    for k in 1 .. M:
        c = random class in chromosome with replacement    # có hoàn lại
        old = chromosome.classes[c]
        remove c from chromosome.slots[old .. old+dur(c)-1]  # while-còn thì xoá

        d = random(0, D-1)
        r = random(0, R-1)
        t = uniform_choice(randomTime(dur(c)))
        new = (d * R + r) * H + t
        add c to chromosome.slots[new .. new+dur(c)-1]
        chromosome.classes[c] = new

        chromosome.professors[c] = random_capable_professor(c)

    chromosome.fitness = evaluate(chromosome)
```

### 6.5. Vòng lặp GA

```text
function GA(config, n, B, Rgen, K, M, Pc, Pm, Gmax, Smax, minFitness):
    clearBest()
    population = initialize(n)
    seed_python_rng(clock_ms)

    bestGroup = empty list of size B          # _bestChromosomes, flags all false
    lastBestFit = 0
    repeat = 0

    for generation in 0 .. Gmax-1:
        # result = population[bestGroup[0]] nếu có, ngược lại population[0]
        best = bestGroup[0] if bestGroup not empty else population[0]

        if best.fitness > minFitness:
            break

        if abs(best.fitness - lastBestFit) <= 1e-7:
            repeat = repeat + 1
        else:
            repeat = 0

        if repeat >= Smax:
            break

        if repeat > 99.99:                     # maxRepeat / 100
            seed_python_rng(clock_ms)
            Rgen = min(3 * Rgen, n - B)
            Pc = Pc + 1                        # không chặn trên

        for j in 1 .. Rgen:
            p1 = population[random(0, n-1)]
            p2 = population[random(0, n-1)]

            child = crossover(p1, p2, K, Pc)
            mutate(child, M, Pm)

            repeat:
                ci = random(0, n-1)
            until not isInBest(ci)

            population[ci] = child
            addToBest(ci)

        lastBestFit = best.fitness
        trace(generation + 1, repeat)
    return population[bestGroup[0]] if bestGroup not empty else population[0]
```

> Ghi chú: pseudocode dùng `bestGroup[0]`/`population[0]` cho gọn; trong code thực tế là
> `population[bestChromosomes[0]]`, và `bestChromosomes` khởi tạo toàn 0 nên với đối tượng GA mới
> khi nhóm rỗng thì `result = population[0]`. `Rgen` và `Pc` là bản sao cục bộ trong vòng lặp; code
> cập nhật trực tiếp `_replaceByGeneration` và `_crossoverProbability` trên đối tượng.

---

## 7. Ví dụ tính tay

### 7.1. Ví dụ một thế hệ nhỏ (minh hoạ cơ chế elitism)

Ví dụ quy ước dưới đây **không phải số đo từ bộ dữ liệu**, chỉ để thấy thứ tự cập nhật nhóm tốt:

```text
n = 4 cá thể: P0, P1, P2, P3
B = 2 (giữ 2 cá thể tốt)
Rgen = 2 (thay 2 cá thể mỗi thế hệ)
```

Fitness ban đầu (giả định):

| Cá thể | Fitness |
|---|---:|
| P0 | 0.80 |
| P1 | 0.85 |
| P2 | 0.82 |
| P3 | 0.78 |

**Thế hệ 0:**

- Nhóm tốt rỗng → `result = P0`, fitness `0.80` (đúng như §5 Bước 7.2: nhóm chưa được nạp từ quần
  thể ban đầu).
- Tạo 2 con (giả định):
  - `O1` fitness `0.83`
  - `O2` fitness `0.88`
- Chọn thay `P1` và `P3` (cả hai đều không nằm trong nhóm tốt vì nhóm đang rỗng):
  - `population[P1] = O1`
  - `population[P3] = O2`
- Cập nhật nhóm tốt:
  - `O1` vào nhóm → `[O1(0.83)]`
  - `O2` vào nhóm, tốt hơn `O1` → `[O2(0.88), O1(0.83)]`
- `result = O2`, fitness `0.88`.

Quần thể sau thế hệ 0:

| Vị trí | Cá thể | Fitness |
|---|---|---:|
| P0 | P0 | 0.80 |
| P1 | O1 | 0.83 |
| P2 | P2 | 0.82 |
| P3 | O2 | 0.88 |

**Nhận xét:**

- `P1` có fitness `0.85` (cá thể tốt nhất quần thể ban đầu) đã bị thay bởi `O1` (`0.83`) vì nhóm
  tốt chưa được nạp từ quần thể ban đầu.
- `P2` (`0.82`) vẫn còn trong quần thể nhưng không nằm trong nhóm tốt, nên `result` không thấy.
- Sau lần nạp đầu tiên, nhóm tốt chỉ nhận cá thể mới nếu tốt hơn phần tử tệ nhất khi nhóm đã đầy, nên
  fitness của phần tử đầu không giảm.

### 7.2. Ví dụ thật một phép lai ghép (bộ mini)

`np.random.seed(3)`, bộ mini, `K = 2`, `Pc = 100` (chắc chắn lai). Hai cá thể đầu của quần thể làm
cha và mẹ; kết quả in từ chương trình:

| | Fitness | Chuỗi cờ (18 bit) | Gen vị trí `_classes` (lớp 0..5) | Gen giảng viên `_professors` |
|---|---:|---|---|---|
| Cha | 0.753241 | `111001111111111001` | `63, 0, 89, 74, 9, 1` | `2, 1, 2, 1, 1, 1` |
| Mẹ | 0.986574 | `111111111111111111` | `53, 75, 49, 14, 91, 105` | `2, 1, 2, 1, 2, 2` |
| **Con** | **0.866667** | `111111111101111101` | `63, 75, 49, 14, 91, 1` | `2, 1, 2, 1, 2, 1` |

Nguồn từng lớp của con (cắt sau lớp #0 và sau lớp #4):

```text
lớp #      0     1     2     3     4     5
vị trí    63    75    49    14    91     1
GV         2     1     2     1     2     1
nguồn    CHA   MẸ    MẸ    MẸ    MẸ   CHA
```

Tính lại từng cá thể (ký hiệu `#k` là chỉ số lớp 0-based trong `_classes`; "ô" là chỉ số ô phẳng):

- **Cha:** lớp #1 (ô `0` → ngày 0, P1, offset 0–1) và lớp #5 (ô `1` → ngày 0, P1, offset 1–2)
  cùng Cô A, cùng chiếm ô offset 1 ở P1 → cả hai **vừa sai P vừa sai G** (4 cờ sai).
  `V_P = 2, V_G = 2, V_N = 0` → hard `14/18`. Hai lớp này đều dính khung bận `(0,1),(0,2)` của Cô A
  → `n_busy = 2`, phạt B `0.4`. Tải: Cô A 8, Thầy B 4 → `dev = 2, 2`, `excess = 2`,
  `imbalance = 2/24 = 0.083333`, phạt C `0.041667`.
  `F = (14 − 0.4 − 0.041667) / 18 = 13.558333 / 18 = 0.753241`.
- **Mẹ:** sạch cứng 18/18. Chỉ lớp #3 (ô `14` → ngày 0, P2, offset 1–2, Cô A) dính khung bận
  → `n_busy = 1`, phạt B `0.2`. Tải: Cô A 4, Thầy B 8 → `excess = 2`, phạt C `0.041667`.
  `F = (18 − 0.2 − 0.041667) / 18 = 17.758333 / 18 = 0.986574`.
- **Con:** bốn lớp giữa (#1..#4) lấy từ mẹ nên phần lớn sạch; lớp #3 (từ mẹ: ô `14`, ngày 0, P2,
  offset 1–2, Cô A) và lớp #5 (từ cha: ô `1`, ngày 0, P1, offset 1–2, Cô A) **cùng giờ, cùng Cô A,
  khác phòng** → không trùng phòng nhưng **trùng giảng viên**, mất 2 cờ G (`111111111101111101`). Cả
  hai lớp đều dính khung bận Cô A → `n_busy = 2`, phạt B `0.4`. Tải con: Cô A 6, Thầy B 6 →
  `dev = 0`, `excess = 0`, phạt C `0`.
  `F = (16 − 0.4 − 0) / 18 = 15.6 / 18 = 0.866667`.

**Bài học:** con **không chắc tốt hơn cha mẹ tốt nhất** (`0.866667 < 0.986574`). Đây là lý do cần
bước thay thế có elit: con chỉ cạnh tranh để vào quần thể và nhóm tốt, còn elit không bao giờ bị mất.
Ví dụ cũng cho thấy lai ghép nguyên khối **không sửa** xung đột: nó ghép một phần gen của cha với
một phần gen của mẹ và có thể tạo cặp trùng giảng viên mới không có ở cha hay mẹ.

### 7.3. Ví dụ thật một phép đột biến (bộ mini)

Vẫn cá thể đầu `np.random.seed(2)` ở §2.4/§3.6(a) (`F = 0.881944`), gọi
`mutation(mutationSize=1, mutationProbability=100)` sau khi đặt lại `np.random.seed(2)` (để tái lập
dãy rút NumPy). Kết quả:

| | Trước | Sau |
|---|---|---|
| Lớp bị dời | lớp #5: ô `100` (ngày 3, P2, offset 9–10) | ô `2` (ngày 0, P1, offset 2–3) |
| Giảng viên lớp #5 | Cô A (id 1) | Thầy B (id 2) |
| Các lớp khác | không đổi | không đổi |
| Chuỗi cờ | `111101111111111101` | `111111111111111111` |
| Tải Cô A / Thầy B | 10 / 2 tiết | 8 / 4 tiết |
| Phạt B | 0 | 0 |
| Phạt C | `0.125` (`imbalance 0.25`) | `0.041667` (`excess 2`, `imbalance 2/24`) |
| Fitness | `0.881944` | **`0.997685`** |

Giải thích: lớp #5 rời ô `100` (ngày 3, P2, offset 9–10) nên lớp #1 (ô `88`, ngày 3, P1, offset
10–11, cùng Cô A) không còn trùng giờ → cờ G của lớp #1 được sửa dù lớp #1 không bị dời. Lớp #5
chuyển sang ô `2` (ngày 0, P1, offset 2–3), nơi Thầy B chưa có lớp nào và `BusySlots` của Thầy B
rỗng → hai cờ đều đạt, không phạt B. Tuy nhiên tải đổi từ 10–2 thành 8–4 nên vẫn lệch quá dung sai 1
tiết ở cả hai người: `dev = 2, 2`, `excess = 1 + 1 = 2`, `imbalance = 2 / 24`, phạt C
`0.5 × 2/24 = 0.041667`. Vì vậy:

```text
F = (18 − 0 − 0.041667) / 18 = 17.958333 / 18 = 0.997685   (chưa phải 1.0)
```

Đột biến dời **một** lớp nhưng sửa được **hai** cờ G (của lớp #1 và lớp #5) và cải thiện C — minh
hoạ vì sao fitness phải được tính lại toàn bộ sau đột biến chứ không sửa cục bộ theo lớp.

### 7.4. Ví dụ thật một lần chạy GA trên bộ mini

Chạy `GeneticAlgorithm` trên bộ mini với:

```text
n = 40, trackBest = 3, replaceByGeneration = 4, K = 2, M = 1,
Pc = 80, Pm = 30, maxIterations = 80, maxStagnation = 80
```

và đặt `np.random.seed(2)` trước khi chạy (Python `random` được `run()` mồi lại theo đồng hồ nên
*diễn biến từng thế hệ* có thể khác giữa các lần chạy; xem §9.3). Một lần đo thực tế:

```text
số thế hệ được ghi vào Trace._history : 2
thế hệ 1                              : fitness 0.997685, counts (6, 6, 6)
thế hệ 2                              : fitness 1.000000, counts (6, 6, 6)
fitness tốt nhất                      : 1.000000
cờ của cá thể thắng                   : 111111111111111111
tải giảng viên                        : Cô A 6 tiết, Thầy B 6 tiết (phạt C = 0)
```

Thế hệ 1 đã đủ 18/18 cờ cứng nhưng còn phạt C `0.041667` (tải 8–4) nên `F = 0.997685 < 0.999`; sang
thế hệ 2 đạt `1.0 > 0.999` nên vòng lặp dừng ở đầu thế hệ thứ ba (không chạy thêm replacement), lịch
sử có 2 ảnh. Trong lần kiểm chứng, cả `seed 2` và `seed 3` đều đạt `F = 1.0` với tải 6–6.

> Vì `run()` gọi `random.seed(round(time() * 1000))` sau khi khởi tạo, **không thể tái lập từng bước**
> kết quả này chỉ bằng `np.random.seed(2)`/`random.seed(2)` bên ngoài; các ví dụ một phép toán ở
> §7.2–§7.3 thì tái lập được vì chỉ dùng NumPy RNG với seed tường minh.

---

## 8. Độ phức tạp

Gọi:

- `N`: số lớp học phần.
- `R`: số phòng.
- `dur`: thời lượng trung bình (hoặc tối đa) của một lớp.
- `Occ`: số lớp trung bình trong một ô (thường rất nhỏ; trên dữ liệu thật phần lớn ô rỗng hoặc 1 lớp).
- `E`: số giảng viên đủ điều kiện (cho C).
- `G`: số thế hệ chạy.
- `Rgen`: số cá thể thay mỗi thế hệ.
- `B`: kích thước nhóm tốt.
- `n`: kích thước quần thể.

### 8.1. Tính fitness

Với mỗi lớp:

- P: cắt `dur` ô và so `len > 1`: `O(dur)`.
- G: duyệt `R` phòng × `dur` ô × số lớp trong mỗi ô: `O(R × dur × Occ)` (dừng sớm nếu thấy trùng).
- N: `O(1)`.
- B: vòng riêng qua các lớp có giảng viên bận, thử tối đa `dur` offset: `O(N × dur)` (dừng ở ô bận
  đầu tiên; bỏ qua lớp không có giảng viên hoặc `BusySlots` rỗng).
- C: duyệt các lớp để cộng `loads` (`O(N)`) rồi duyệt `E` giảng viên đủ điều kiện: `O(N + E)`.

Ước lượng:

```text
fitness = O( N × R × dur × Occ + N × dur + N + E )
        ≈ O( N × (R × dur × Occ + dur) + E )
```

Trường hợp xấu nhất `Occ` có thể lớn, nhưng trong dữ liệu thực tế `Occ` nhỏ (phần lớn 0 hoặc 1). P và G
dùng `Reservation.parse` có bảng nhớ tạm nên giải mã không phải chia lấy dư lặp lại (O(1) trung bình).

### 8.2. Các phép toán

| Phép toán | Độ phức tạp |
|---|---|
| Chọn offset hợp lệ `randomTime` | `O(dur)` để lọc danh sách (thực tế ≤ 13 ứng viên) |
| Khởi tạo một cá thể | `O(N × dur + fitness)` |
| Khởi tạo quần thể | `O(n × (N × dur + fitness))` |
| Lai ghép | `O(N × dur + fitness)` |
| Đột biến | `O(M × dur + fitness)` (mỗi lần `repair` gỡ/thêm `dur` ô + 1 lần chọn GV) |
| Chọn cha mẹ | `O(1)` |
| Thay thế (mỗi con) | `O(1)` chọn `ci` + `O(B)` `addToBest` |
| Một thế hệ | `O(Rgen × (N × dur + M × dur + fitness + B))` |
| Toàn bộ GA | `O(G × Rgen × (N × dur + M × dur + fitness + B))` |

### 8.3. Bộ nhớ

Một nhiễm sắc thể:

```text
- _slots     : D × H × R list rỗng/danh sách lớp  (260 ô với bộ thật; 130 ô với bộ mini)
               tổng số phần tử lớp thực trong các ô = Σ dur(c) (160 thật / 12 mini)
- _classes   : N cặp khóa-giá trị (lớp → chỉ số ô)
- _professors: N cặp khóa-giá trị (lớp → Professor/None)
- _criteria  : 3N boolean (144 thật / 18 mini)
- _fitness   : 1 số thực
```

Toàn GA:

```text
- quần thể: n nhiễm sắc thể, mỗi nhiễm sắc thể có 4 cấu trúc trên
- _bestFlags: n boolean; _bestChromosomes: B chỉ số
- Reservation._reservationPool: tối đa D×H×R đối tượng Reservation (dùng chung toàn cục)
```

Với dữ liệu mẫu thật (`N = 48`, `R = 4`, `n = 100`):

```text
D×H×R = 5 × 13 × 4 = 260 ô / nhiễm sắc thể
N = 48 lớp ; 3N = 144 boolean / nhiễm sắc thể
```

Bộ nhớ rất nhỏ so với chi phí tính toán; phần lớn thời gian nằm ở tính fitness lặp lại qua các thế
hệ.

---

## 9. Những điểm cần lưu ý khi đọc code

### 9.1. Xác suất bị lệch 1 đơn vị

Như §4.3:

```text
P_thực_thi = (p + 1) / 100   với p < 100
```

- `Pc = 80` → thực tế 81 %.
- `Pm = 3` → thực tế 4 %.
- `p = 0` vẫn có 1 % thực thi, không phải 0 %.

Nguyên nhân: dùng `>` thay vì `>=`, và `randrange(100)` sinh `0..99` (NumPy).

### 9.2. Nhóm tốt chỉ nhận con lai

`GeneticAlgorithm.initialize` không gọi `addToBest`. Vì vậy:

- `result` ban đầu là `population[0]` (với GA mới), không phải cá thể tốt nhất quần thể ban đầu.
- Cá thể tốt nhất của thế hệ 0 có thể bị mất.
- `result` không đảm bảo là cá thể tốt nhất tuyệt đối của toàn bộ quần thể trong vài thế hệ đầu; nó là
  "tốt nhất trong các cá thể đã từng được nhận vào nhóm tốt" (sau lần nhận đầu tiên).
- `clearBest()` xoá `_bestFlags` và `_currentBestSize` nhưng **không** xoá mảng `_bestChromosomes`;
  nếu chạy lại cùng một đối tượng GA, trước lần `addToBest` đầu tiên `result` trỏ theo chỉ số cũ
  (vẫn hợp lệ vì quần thể đã được khởi tạo lại).
- Nếu muốn sửa để đúng ý tưởng elitism, có thể bỏ chú thích `addToBest(i)` trong `initialize`, hoặc
  nạp toàn bộ quần thể ban đầu vào nhóm tốt sau khi khởi tạo xong.

### 9.3. Hai nguồn ngẫu nhiên khác nhau

| Nơi dùng | Module | Bị ảnh hưởng bởi |
|---|---|---|
| `GeneticAlgorithm.selection`; phần chọn chỉ số `ci` trong `replacement` | `random` (Python) | `random.seed(round(time()*1000))` trong `run` và trong nhánh tăng cường |
| `Schedule.makeNewFromPrototype`, `crossover`, `mutation`, `randomTime`, `_randomProfessorFor` | `numpy.random` | `np.random.seed(...)` bên ngoài; `run` **không** seed NumPy |

Hệ quả:

- `run()` mồi lại Python RNG theo đồng hồ **sau** `initialize`, nên mỗi lần chạy thường khác nhau dù
  bên ngoài đã gọi `random.seed(...)`.
- Muốn tái lập các phép toán đơn lẻ (sinh một cá thể, một phép lai, một phép đột biến) chỉ cần seed
  `numpy.random` — đây là cách các ví dụ §7.2–§7.3 được tạo.
- Muốn tái lập **toàn bộ** vòng GA phải kiểm soát cả NumPy RNG và Python RNG; hiện `run()` luôn ghi đè
  seed Python bằng đồng hồ (và nhánh tăng cường còn ghi đè lần nữa), nên một lần chạy GA đầy đủ không
  tái lập từng bước nếu không sửa code. Các bảng thực nghiệm trong báo cáo chính vì thế ghi rõ là một
  lần chạy thật.

### 9.4. Miền thời gian bắt đầu và giới hạn `dur`

`randomTime(dur)` sinh danh sách `times` rồi rút đều một phần tử:

```python
times = [t for t in range(DAY_HOURS - dur + 1)
         if not (t <= LUNCH_PERIOD < t + dur)]
```

- Với `dur` từ 1 đến 6: danh sách có lần lượt 12, 10, 8, 6, 4, 2 offset (xem §2.3); không có lớp nào
  bắt đầu tại offset 6 (nghỉ trưa).
- Với `dur ≥ 7`: mọi ứng viên `t ∈ 0..6` đều chứa offset 6, danh sách rỗng → `randrange(0)` ném
  `ValueError: high <= 0` ngay lần sinh cá thể đầu tiên.
- Dữ liệu chuẩn cần `dur` nguyên dương, `1 ≤ dur ≤ 6`; `dur = 0` không hợp lệ (có thể sinh offset
  ngoài ngày). Các lớp trong dữ liệu mẫu thật dùng `dur ∈ {2, 3, 4}`.

### 9.5. `K > N` có thể treo

Trong `Schedule.crossover`:

```python
while True:
    p = randrange(size)
    if not cp[p]:
        cp[p] = True
        break
```

Nếu `numberOfCrossoverPoints > size` (số lớp), không còn vị trí chưa chọn → vòng lặp vô hạn.
`AlgorithmParameters.normalize` giới hạn `K ≤ N`; nếu khởi tạo `GeneticAlgorithm` trực tiếp với `K > N`
thì có thể treo. `K = N` vẫn hợp lệ về mặt chọn điểm (chọn hết tất cả vị trí).

### 9.6. Đột biến chọn lớp có hoàn lại và gán lại giảng viên

`M` lần chọn lớp là `M` lần lấy ngẫu nhiên **có hoàn lại**:

- Không đảm bảo `M` lớp khác nhau bị di chuyển.
- Một lớp có thể bị di chuyển nhiều lần; kết quả cuối là vị trí và giảng viên của lần cuối.
- Mỗi lần dời, giảng viên của lớp được gán lại ngẫu nhiên trong tập dạy được môn — ngay cả khi lớp
  rơi đúng vị trí cũ, giảng viên vẫn có thể đổi.
- Nếu muốn "M lớp khác nhau", cần chọn không hoàn lại (shuffle danh sách lớp rồi lấy `M` phần tử đầu).

### 9.7. Thay thế có thể chọn trùng vị trí

`replacement` chỉ tránh các vị trí trong nhóm tốt, không tránh các vị trí **vừa bị thay trong cùng thế
hệ**. Vì vậy:

- Có thể thay cùng một vị trí nhiều lần trong một thế hệ.
- Số vị trí khác nhau bị thay có thể nhỏ hơn `Rgen`.
- Điều này không sai về mặt thuật toán, nhưng cần biết khi phân tích tốc độ hội tụ.

### 9.8. Nhánh tăng cường gần như không chạy với mặc định

```python
if repeat >= maxStagnation:
    break

if repeat > (maxRepeat / 100):
    random.seed(round(time() * 1000))
    self.set_replace_by_generation(self._replaceByGeneration * 3)
    self._crossoverProbability += 1
```

Với `maxStagnation = 100` và `maxRepeat = 9999`:

- `repeat = 100` → dừng ở điều kiện đầu.
- Nhánh sau cần `repeat ≥ 100`, nhưng không bao giờ tới được.

Chỉ khi `maxStagnation > 100` (hoặc hạ `maxRepeat`) nhánh mới có cơ hội chạy. Khi chạy, nó **không có
cơ chế phục hồi**: `_replaceByGeneration` nhân 3 mỗi lần bật (chặn trần ở `n − trackBest`),
`_crossoverProbability` tăng 1 mỗi lần (không chặn trên), và mồi lại Python RNG theo đồng hồ. Trong
thí nghiệm báo cáo chính (chạy B với `maxStagnation` lớn hơn), cơ chế này bật nhiều lần khiến số con
lai/thế hệ leo lên 24 → 72 → 95 và thời gian chạy 1500 thế hệ là 101,15 s so với 5,57 s cho 1000 thế
hệ ở chạy A.

### 9.9. Ngưỡng `minFitness` và kích thước bài toán

Điều kiện dừng là `best.fitness > minFitness` (nghiêm).

Với bộ thật `N = 48`, `3N = 144`:

- Một cờ cứng sai làm mất `1/144 ≈ 0.006944` → `F ≤ 143/144 ≈ 0.993056 < 0.999`.
- Do đó muốn vượt `0.999` phải không sai cứng nào (và trên dữ liệu mẫu B = 0 sẵn).
- Khi đó `F = 1 − phạt_C/144 > 0.999 ⇔ phạt_C < 0.144`. Với `total = 160`,
  `phạt_C = excess/640`, nên một mức lệch tải nhỏ vẫn có thể dừng sớm (ví dụ `excess = 1` cho
  `F ≈ 0.999989 > 0.999`). Ngưỡng này vì vậy không đảm bảo C cân bằng hoàn hảo trên bộ lớn.

Với bộ mini `N = 6`, `3N = 18`:

- Một cờ cứng sai → `F ≤ 17/18 ≈ 0.944`.
- Một lớp dính B → giảm `0.2/18 ≈ 0.0111`.
- Phạt C dương nhỏ nhất (với 2 giảng viên, tổng 12, target 6) là `0.041667` (`loads 8/4`,
  `excess = 2`) → `F = 0.997685 < 0.999`.
- Vì vậy trên mini, `F > 0.999` chỉ đạt khi `F = 1.0` (không sai cứng, không dính B, `excess = 0`).

### 9.10. Cách đếm vi phạm

`V_P, V_G, V_N` đếm **số lớp vi phạm**, không phải số cặp. Nếu hai lớp trùng giảng viên:

```text
V_G += 2
```

Nếu ba lớp cùng trùng một giảng viên trong cùng khung giờ:

```text
V_G += 3
```

Tương tự với P. Điều này ảnh hưởng đến cách diễn giải fitness: một xung đột giữa 2 lớp làm `V_i` tăng
2, tức mức phạt gấp đôi so với việc chỉ có 1 lớp bị đánh dấu vi phạm.

Với ràng buộc mềm:

- `n_busy` đếm **số lớp** dính ít nhất một ô bận, mỗi lớp chỉ cộng `0.2` một lần.
- C không đếm theo lớp; `imbalance` là đại lượng toàn cục từ tải của các giảng viên đủ điều kiện.
- Cờ N trên thực tế luôn đạt 3N/3N trong mọi quần thể sinh bởi GA (vì `randomTime` lọc nghỉ trưa và
  lai ghép/đột biến giữ nguyên khối hợp lệ), nên N chỉ là lưới an toàn; 1/3 mẫu số `3N` là hằng số
  đóng góp vào việc kéo fitness về gần 1.

### 9.11. `result` trước lần thay thế đầu tiên

Vì `bestChromosomes` được khởi tạo toàn số 0 và nhóm tốt rỗng:

```python
result = population[bestChromosomes[0]] = population[0]   # với đối tượng GA mới
```

Không có bước kiểm tra "nhóm rỗng" trong `result`. Đây là lý do `result` không lỗi khi gọi trước
`replacement`, nhưng ý nghĩa là "cá thể đầu tiên", không phải "cá thể tốt nhất". Nếu chạy lại cùng đối
tượng, `clearBest` không xoá nội dung `_bestChromosomes`, nên chỉ số này có thể khác 0 nhưng vẫn là chỉ
số hợp lệ của quần thể vừa khởi tạo.

### 9.12. Ghi chú về `Trace` và hiển thị

- `Trace.trace` lấy quy mô quần thể:

  ```python
  population_size = getattr(algorithm, "_populationSize", 0)
  if not population_size:
      population_size = len(getattr(algorithm, "_chromosomes", ()) or ())
  ```

  `GeneticAlgorithm` không có `_populationSize` nhưng có `_chromosomes`, nên dòng tóm tắt in đúng
  `n` (không còn hiển thị "Cá thể: 0" như phiên bản cũ).
- `Trace.trace` đọc `algorithm.result` **sau** `replacement`, nên ảnh chụp trong `Trace._history` và
  bảng console phản ánh quần thể **mới** của thế hệ vừa thay thế, trong khi các phép thử dừng ở đầu
  vòng dùng kết quả của thế hệ **trước**.
- Mỗi thế hệ, `Trace.trace` gọi `_record` (lưu một dict vào `_history`, tối đa `MAX_HISTORY = 5000`
  phần tử), in dòng tóm tắt + bảng `Đạt / tổng` cho P, G, N (`Trace.generation`), rồi bảng ràng buộc
  mềm B, C (`Trace.softCriteria`). Mọi lỗi trong `Trace` được bắt để không làm hỏng vòng chạy.
- **Lệch hệ quy chiếu tiết trên console:** `Trace.detail` và `Trace.professors` in cột "Tiết" bằng
  `res.Time + 1`, tức **số dòng bảng** `1..13` (nghỉ trưa ở dòng 7), còn `PERIODS`/báo cáo HTML in
  **số tiết** `1..12` không đếm nghỉ trưa (`Constant.periodNumber`). Với lớp buổi chiều offset 7,
  console ghi "Tiết 8" trong khi HTML ghi "Tiết 7 — 13:00". Các con số trong tài liệu này dùng
  **offset 0-based** để tránh nhầm.
- Trên `GaSchedule.json` hiện tại mọi `busy: []`, nên bảng mềm B luôn hiển thị `0 lớp dính bận`;
  bảng C vẫn có tác dụng và hiển thị `TB` (target), `lệch tối đa` (maxDeviation) và hệ số phạt.

---

## 10. Bảng đối chiếu code

Số dòng dưới đây theo mã hiện tại trong repo (có thể xê dịch nếu sửa code; tên hàm là mốc chính).

### 10.1. Hằng số và mô hình

| Thành phần | Vị trí | Vai trò |
|---|---|---|
| `Constant.DAYS_NUM = 5` | `model/Constant.py:23` | Số ngày làm việc `D` |
| `Constant.START_HOUR = 7`, `PERIOD_MINUTES = 50`, `AFTERNOON_START_HOUR = 13` | `model/Constant.py:25,27,29` | Quy đổi offset ↔ giờ hiển thị |
| `Constant.DAY_HOURS = 13` | `model/Constant.py:34` | Số offset mỗi ngày `H` (gồm nghỉ trưa) |
| `Constant.LUNCH_PERIOD = 6` | `model/Constant.py:37` | Offset nghỉ trưa `L` |
| `Constant.TEACHING_HOURS = 12` | `model/Constant.py:39` | Số tiết thật mỗi ngày (`DAY_HOURS − 1`) |
| `Constant.periodNumber` / `periodStart` / `periodTimeRange` / `lunchRange` | `model/Constant.py:42–86` | Chỉ dùng cho hiển thị; không ảnh hưởng GA |
| `Reservation.getHashCode` | `model/Reservation.py:53–55` | `(day × NR + room) × 13 + time` |
| `Reservation.parse` | `model/Reservation.py:36–50` | Giải mã chỉ số ô → `(day, time, room)`, có cache |
| `Reservation.getReservation` | `model/Reservation.py:58–75` | Tạo/tra cứu đối tượng `Reservation` theo `NR` hiện tại |
| `Professor.isBusyAt` | `model/Professor.py:36–37` | Kiểm tra `(day, time)` có trong `BusySlots` (B) |
| `Configuration.professors` | `model/Configuration.py:52–53` | Danh sách tất cả giảng viên |
| `Configuration.eligibleProfessorIds` | `model/Configuration.py:59–65` | Tập ID giảng viên đủ điều kiện dạy môn đang có lớp (C) |
| `Configuration.parseFile` | `model/Configuration.py:206–252` | Đọc JSON, dựng `_professorsByCourse`, reset ID phòng/lớp |
| `Configuration.__parseProfessor` / `__parseCourseClass` | `model/Configuration.py:113–148` / `185–203` | Parse giảng viên (kể cả `busy`, `subjects`) / lớp (`course`, `duration` mặc định 3) |

### 10.2. Tiêu chí và nhiễm sắc thể

| Thành phần | Vị trí | Vai trò |
|---|---|---|
| `Criteria.hardPenalty = 1.0` | `model/Criteria.py:24` | Trọng số phạt chung cho tiêu chí cứng |
| `Criteria.weights = [1.0, 1.0, 1.0]` | `model/Criteria.py:32` | Trọng số `[P, G, N]` |
| `Criteria.isRoomOverlapped` | `model/Criteria.py:36–47` | Tiêu chí cứng P |
| `Criteria.isOverlappedProf` | `model/Criteria.py:52–89` | Tiêu chí cứng G |
| `Criteria.isInLunchBreak` | `model/Criteria.py:93–102` | Tiêu chí cứng N (`t ≤ 6 < t + dur`) |
| `Criteria.busyPenalty = 0.2` | `model/Criteria.py:114` | Phạt mềm B cho mỗi lớp dính khung bận |
| `Criteria.balancePenalty = 0.5` | `model/Criteria.py:120` | Hệ số phạt C |
| `Criteria.balanceTolerance = 1.0` | `model/Criteria.py:125` | Dung sai tải (tiết) không bị phạt |
| `Criteria.teachingBalance` | `model/Criteria.py:128–182` | Tính tải, `target`, `excess`, `imbalance`, `penalty` cho C |
| `Schedule.randomTime` | `model/Schedule.py:41–52` | Rút offset bắt đầu hợp lệ, loại khối chồng nghỉ trưa |
| `Schedule.__init__` | `model/Schedule.py:55–75` | Prototype rỗng: `_slots` kích thước `D×H×R`, `_classes`, `_professors`, `_criteria`, `_fitness` |
| `Schedule._randomProfessorFor` | `model/Schedule.py:78–88` | Rút giảng viên dạy được môn của lớp (hoặc `None`) |
| `Schedule.copy` | `model/Schedule.py:91–112` | Sao chép nông/sâu đủ `_slots`, `_classes`, `_professors`, `_criteria`, `_fitness` |
| `Schedule.makeNewFromPrototype` | `model/Schedule.py:115–167` | Sinh một cá thể ngẫu nhiên + tính fitness |
| `Schedule.crossover` | `model/Schedule.py:170–258` | Lai ghép theo điểm cắt, sao chép cả gen vị trí và giảng viên |
| `Schedule.repair` | `model/Schedule.py:260–297` | Gỡ ô cũ, chọn vị trí mới bằng `randomTime`, ghi ô mới |
| `Schedule.mutation` | `model/Schedule.py:300–341` | Dời `M` lớp (có hoàn lại) và gán lại giảng viên |
| `Schedule.calculateFitness` | `model/Schedule.py:345–451` | Chấm P/G/N, trừ phạt B, gọi `teachingBalance` cho C, chia `3N` |
| Thuộc tính `fitness`, `configuration`, `classes`, `professors`, `criteria`, `slots` | `model/Schedule.py:456–481` | Getter đọc trạng thái cá thể |

### 10.3. GA và tham số

| Thành phần | Vị trí | Vai trò |
|---|---|---|
| `AlgorithmParameters.DEFAULTS`, `FIELDS` | `model/AlgorithmParameters.py:31`, `56` | Giá trị mặc định và ràng buộc kiểu/miền |
| `AlgorithmParameters.normalize` | `model/AlgorithmParameters.py:202–243` | Chuẩn hoá, chặn `K`, `M` theo số lớp |
| `GeneticAlgorithm.initAlgorithm` | `algorithm/GeneticAlgorithm.py:39–68` | Dựng mảng quần thể rỗng, chặn `trackBest`/`replaceByGeneration` |
| `GeneticAlgorithm.__init__` | `algorithm/GeneticAlgorithm.py:71–96` | Nhận tham số, kẹp giá trị, gọi `initAlgorithm` |
| `GeneticAlgorithm.result` | `algorithm/GeneticAlgorithm.py:103–104` | Trả `_chromosomes[_bestChromosomes[0]]` |
| `GeneticAlgorithm.set_replace_by_generation` | `algorithm/GeneticAlgorithm.py:106–117` | Chặn `Rgen` trong `[1, n − B]` |
| `GeneticAlgorithm.addToBest` | `algorithm/GeneticAlgorithm.py:120–164` | Chèn cá thể vào nhóm tốt (giảm dần) |
| `GeneticAlgorithm.clearBest` | `algorithm/GeneticAlgorithm.py:172–174` | Reset cờ/ kích thước nhóm tốt đầu `run()` |
| `GeneticAlgorithm.initialize` | `algorithm/GeneticAlgorithm.py:177–188` | Sinh `n` cá thể từ prototype (không gọi `addToBest`) |
| `GeneticAlgorithm.selection` | `algorithm/GeneticAlgorithm.py:190–201` | Chọn ngẫu nhiên đều cha mẹ bằng `random.randrange` |
| `GeneticAlgorithm.replacement` | `algorithm/GeneticAlgorithm.py:203–239` | Tạo `Rgen` con (lai + đột biến), thay vào vị trí không thuộc nhóm tốt, gọi `addToBest` |
| `GeneticAlgorithm.run` | `algorithm/GeneticAlgorithm.py:243–310` | Vòng lặp thế hệ, điều kiện dừng, nhánh tăng cường, gọi `Trace.trace` |
| `Trace._record` / `trace` / `generation` / `softCriteria` | `Trace.py:190–224` / `342–370` / `373–406` / `409–452` | Lưu ảnh chụp thế hệ; in bảng cứng P/G/N và bảng mềm B/C |
| `Trace.detail` | `Trace.py:455–489` | In lịch dạng bảng chi tiết; cột tiết dùng `res.Time + 1` |
| `HtmlOutput.getResult` | `HtmlOutput.py:4235–4250` | Dựng báo cáo HTML từ cá thể kết quả + lịch sử `Trace` |

---

## 11. Tóm tắt công thức cốt lõi

```text
Không gian ô:       idx(d, t, r) = (d × R + r) × 13 + t = d × (13R) + r × 13 + t
                    D = 5, H = 13, L = 6, T = 12, S = D × H × R
                    d ∈ 0..4, t ∈ 0..12, r ∈ 0..R−1

Offset hợp lệ:      t ∈ [0, 13 − dur]  sao cho  không(t ≤ 6 < t + dur)

Ba tiêu chí cứng:   P_c = 1 nếu không lớp nào khác chiếm ô trong [p, p+dur(c))
                    G_c = 1 nếu không lớp khác cùng giảng viên trùng bất kỳ ô nào của lớp
                    N_c = 1 nếu không(t ≤ 6 < t + dur(c))
                    weights = [1.0, 1.0, 1.0]

Phạt mềm B:         n_busy = số lớp có ít nhất một ô rơi vào BusySlots của giảng viên
                    phạt_B = 0.2 × n_busy

Phạt mềm C:         loads[prof.Id] = tổng dur của các lớp được giao cho prof
                    eligible_ids = configuration.eligibleProfessorIds()
                    total = Σ loads ; target = total / |eligible_ids|
                    excess = Σ_{id ∈ eligible_ids} max(0, |loads.get(id,0) − target| − 1.0)
                    imbalance = min(1, excess / (2 × total))
                    phạt_C = 0.5 × imbalance ∈ [0, 0.5]

Fitness:            F = 1 − (V_P + V_G + V_N + 0.2 × n_busy + 0.5 × imbalance) / (3N)
                    F = 1 ⇔ không vi phạm cứng, n_busy = 0, excess = 0

Xác suất thực thi:  P_thực_thi(p) = min(1, (p + 1) / 100)

Dừng:               best.fitness > minFitness  hoặc  repeat ≥ maxStagnation
                    hoặc  currentGeneration ≥ maxIterations
                    (repeat = số thế hệ liên tiếp |best.fitness − lastBestFit| ≤ 1e-7)

Tăng cường:         repeat > maxRepeat / 100
                    → random.seed(round(time() × 1000))
                    → Rgen ← min(3 × Rgen, n − B)
                    → Pc ← Pc + 1
```

Các mốc số học của hai bộ dữ liệu:

| | Bộ mini | `GaSchedule.json` |
|---|---:|---:|
| `N` (lớp) | 6 | 48 |
| `R` (phòng) | 2 | 4 |
| Tổng tiết | 12 | 160 |
| `S = D × H × R` | 130 | 260 |
| `3N` (cờ cứng) | 18 | 144 |
| `E` (GV đủ điều kiện) | 2 | 5 |
| `target` của C (khi gán đủ) | 6,0 | 32,0 |
| Bậc nhảy ngày `H × R` | 26 | 52 |

---

## 12. Đọc nhanh trong 10 dòng

1. Mỗi nhiễm sắc thể là một `Schedule` gồm 3 bảng song song: vị trí lớp (`_classes`), giảng viên
   (`_professors`), và lưới ô `D×H×R` (`_slots`); `_criteria` chỉ lưu cờ cứng P/G/N.
2. `H = 13` offset/ngày (0..5 sáng, 6 nghỉ trưa, 7..12 chiều); `randomTime` chỉ rút offset không
   chồng nghỉ trưa nên N luôn đạt với cá thể do GA sinh.
3. Fitness = `1 − (V_P + V_G + V_N + 0.2·n_busy + 0.5·imbalance)/(3N)`: ba tiêu chí cứng nặng 1 điểm
   mỗi cờ, phạt mềm B (0.2/lớp dính bận) và C (tối đa 0.5 cho cả bài toán) luôn nhẹ hơn.
4. C dùng hàm `teachingBalance`: chia tổng tiết cho các giảng viên **đủ điều kiện**, bỏ qua phần lệch
   trong dung sai `±1` tiết, phần vượt còn lại chuẩn hoá theo `2 × total` để `imbalance ∈ [0,1]`.
5. Lai ghép cắt theo lớp, sao chép nguyên khối cả vị trí lẫn giảng viên; đột biến dời `M` lớp (có
   hoàn lại) bằng `randomTime` và **gán lại giảng viên** cho lớp bị dời.
6. Toán tử dùng xác suất thực thi `(p + 1)/100` do điều kiện `randrange(100) > p`.
7. `run()` mồi `random` (Python) theo đồng hồ, còn `Schedule` dùng `numpy.random`; vì vậy một lần
   chạy GA đầy đủ không tái lập chỉ bằng seed, còn từng phép toán đơn lẻ thì tái lập được.
8. `initialize` **không** nạp quần thể ban đầu vào nhóm tốt; `result` là `population[0]` cho đến khi
   `replacement` gọi `addToBest` lần đầu.
9. Vòng lặp dừng khi `best.fitness > minFitness` (nghiêm), hoặc `repeat ≥ maxStagnation`, hoặc đủ
   `maxIterations`; nhánh tăng cường chỉ chạy khi `maxStagnation > 100` (hoặc hạ `maxRepeat`).
10. Hai giới hạn cần nhớ: `dur ≥ 7` gây `randrange(0)` trong `randomTime`; `K > N` gây treo vòng
    chọn điểm cắt nếu bỏ qua `AlgorithmParameters.normalize`.






