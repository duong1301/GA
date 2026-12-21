"""Theo dõi từng bước khi thuật toán đang chạy.

In ra console:
  0. Toàn bộ thông tin đầu vào đọc từ tệp cấu hình (gọi thủ công trước khi chạy).
  1. Một dòng tóm tắt cho MỖI thế hệ.
  2. Bảng thời khóa biểu của cá thể tốt nhất, lặp lại mỗi SCHEDULE_EVERY_GENERATION thế hệ.
  3. Chi tiết từng lớp học của cá thể tốt nhất, lặp lại mỗi DETAIL_EVERY_GENERATION thế hệ.
  4. Lưu lịch sử từng thế hệ (fitness, tiêu chí, lịch) để HtmlOutput vẽ bảng
     đánh giá và thời khóa biểu của các bước. Dùng Trace.get_history() để lấy.

Tinh chỉnh:
  - SCHEDULE_EVERY_GENERATION = 1  -> in bảng thời khóa biểu mỗi thế hệ
  - SCHEDULE_EVERY_GENERATION = None -> không in bảng thời khóa biểu
  - MAX_HISTORY = 5000 -> số thế hệ tối đa lưu lại cho biểu đồ fitness/lịch sử HTML
"""
import time

from model.Reservation import Reservation
from model.Constant import Constant
from model.Criteria import Criteria

# In bảng thời khóa biểu mỗi N thế hệ (None = không in)
SCHEDULE_EVERY_GENERATION = 10
# In chi tiết từng lớp học của cá thể tốt nhất, mỗi N thế hệ (None = không in)
DETAIL_EVERY_GENERATION = 50
# Độ rộng tối đa của một cột trong bảng (ký tự)
MAX_COLUMN_WIDTH = 30
# Số bản ghi tối đa giữ lại để xuất lịch sử ra HTML
MAX_HISTORY = 5000


class Table:
    """Bộ kẻ bảng dùng ký tự vẽ khung Unicode, tự co giãn cột theo nội dung."""

    TL, TR, BL, BR = "┌", "┐", "└", "┘"
    H, V = "─", "│"
    LT, RT, TT, BT = "├", "┤", "┬", "┴"
    X = "┼"
    BAR, DASH, CHECK, CROSS = "┃", "─", "✓", "✗"

    def __init__(self, headers, aligns=None, maxWidth=MAX_COLUMN_WIDTH):
        self.headers = list(headers)
        # aligns: 'l' trái, 'r' phải, 'c' giữa
        self.aligns = list(aligns) if aligns else ["l"] * len(self.headers)
        self.maxWidth = maxWidth
        self.rows = []
        self.footer = None
        self.indent = " "

    def add(self, row):
        # Ô có thể chứa nhiều dòng, phân tách bằng "\n"
        self.rows.append(["" if v is None else str(v) for v in row])
        return self

    def add_footer(self, row):
        # Hàng tổng cộng, đặt dưới cùng của bảng sau một kẻ ngăn
        self.footer = ["" if v is None else str(v) for v in row]
        return self

    # ---- đo ----
    def _lines_of(self, cell):
        return cell.split("\n") if cell else [""]

    def _widths(self):
        widths = [len(h) for h in self.headers]
        for row in self.rows:
            for i, cell in enumerate(row):
                if i < len(widths):
                    for piece in self._lines_of(cell):
                        widths[i] = max(widths[i], len(piece))
        return [min(w, self.maxWidth) for w in widths]

    def _clip(self, text, width):
        return text if len(text) <= width else text[:width - 1] + "…"

    def _cell(self, text, width, align):
        text = self._clip(text, width).ljust(width)
        if align == "r":
            return text.rjust(width)
        if align == "c":
            return text.center(width)
        return text

    def _rule(self, left, mid, right):
        return left + mid.join(self.H * (w + 2) for w in self._widths()) + right

    # ---- kẻ ----
    def _render_row(self, cells, widths, aligns):
        parts = [" " + self._cell(cells[i] if i < len(cells) else "",
                                  widths[i], aligns[i]) + " "
                 for i in range(len(widths))]
        return self.V + self.V.join(parts) + self.V

    def _render_multiline(self, cells, widths, aligns):
        """Ô chứa nhiều dòng: kẻ thành nhiều dòng vật lý, mỗi dòng một hàng."""
        columns = [self._lines_of(cells[i] if i < len(cells) else "")
                   for i in range(len(widths))]
        height = max((len(c) for c in columns), default=1)
        lines = []
        for h in range(height):
            parts = []
            for i in range(len(widths)):
                lines_of_cell = columns[i]
                text = lines_of_cell[h] if h < len(lines_of_cell) else ""
                parts.append(" " + self._cell(text, widths[i], aligns[i]) + " ")
            lines.append(self.V + self.V.join(parts) + self.V)
        return lines

    def render(self, title=None):
        widths, aligns = self._widths(), self.aligns
        inner = sum(w + 3 for w in widths)          # bề rộng bên trong khung
        lines = []
        if title:
            lines.append(self.indent + self.BAR + " " + title +
                         " " * max(1, inner - len(title) - 1) + self.BAR)
        lines.append(self.indent + self._rule(self.TL, self.TT, self.TR))
        lines.append(self.indent + self._render_row(self.headers, widths, aligns))
        lines.append(self.indent + self._rule(self.LT, self.X, self.RT))
        for row in self.rows:
            lines.extend(self.indent + ln
                         for ln in self._render_multiline(row, widths, aligns))
        if self.footer:
            lines.append(self.indent + self._rule(self.LT, self.X, self.RT))
            lines.extend(self.indent + ln
                         for ln in self._render_multiline(self.footer,
                                                          widths, aligns))
        lines.append(self.indent + self._rule(self.BL, self.BT, self.BR))
        return "\n".join(lines)

    def show(self, title=None):
        print(self.render(title))
        return self


def _kv_table(pairs, keyWidth=34):
    """Bảng hai cột Nhãn : Giá trị cho phần thống kê."""
    t = Table(["", ""], ["l", "l"])
    t.indent = "  "
    for k, v in pairs:
        t.add([k, v])
    return t


class Trace:
    WEEK_DAYS = ("T2", "T3", "T4", "T5", "T6")
    # Tiết dài 50 phút, các tiết trong cùng buổi liền nhau (không nghỉ 10 phút).
    # Đánh số Tiết 1..6 (sáng), 7..12 (chiều); khung nghỉ trưa không chiếm số.
    PERIODS = tuple(
        "Nghỉ trưa    {}".format(Constant.lunchRange(sep="-"))
        if offset == Constant.LUNCH_PERIOD
        else "Tiết {:<2} {}".format(
            Constant.periodNumber(offset), Constant.periodTimeRange(offset, sep="-"))
        for offset in range(Constant.DAY_HOURS)
    )
    # Thứ tự ba ký hiệu PHẢI trùng với thứ tự cờ trong Schedule._criteria và với
    # Criteria.weights: 0 = P (phòng), 1 = G (giảng viên), 2 = N (nghỉ trưa).
    CRITERIA_NAMES = ("P", "G", "N")
    CRITERIA_MEAN = ("Phòng", "GV", "Nghỉ trưa")
    _start_time = time.time()
    # Lịch sử từng thế hệ để xuất biểu đồ fitness và thời khóa biểu của các bước ra HTML.
    _history = []

    @staticmethod
    def reset():
        """Đặt lại mốc thời gian và xóa lịch sử, gọi một lần trước khi chạy.

        Mốc này là cơ sở của cột giây trong dòng thế hệ và trục thời gian của biểu
        đồ fitness, nên phải reset TRƯỚC alg.run nếu không elapsed sẽ tính từ lúc
        nhập dữ liệu.
        """
        Trace._start_time = time.time()
        Trace._history = []

    @staticmethod
    def elapsed() -> float:
        """Số giây đã trôi qua kể từ lần gọi reset() gần nhất."""
        return time.time() - Trace._start_time

    @staticmethod
    def get_history():
        """Trả về bản sao danh sách ảnh chụp kết quả của từng thế hệ đã chạy.

        Mỗi lần chạy lại một bộ thông số phải có danh sách riêng; trả về bản sao để
        HtmlOutput không vô tình sửa lịch sử đang dùng.
        """
        return list(Trace._history)


    @staticmethod
    def _record(solution, generation: int, populationSize: int, bestNotEnhance: int):
        """Chụp lại trạng thái cá thể tốt nhất của một thế hệ vào lịch sử.

        Lịch sử này là nguồn duy nhất để HtmlOutput vẽ biểu đồ fitness và bảng
        "qua các bước", nên phần đếm tiêu chí ở đây phải khớp tuyệt đối với cách
        Schedule.calculateFitness ghi cờ.

        Đếm tiêu chí: _criteria là mảng class-major, mỗi lớp 3 cờ liên tiếp
        (P, G, N) nên bước nhảy step = 3 và:
            tổng số lớp   total = len(criteria) // 3
            số lớp đạt i  counts[i] = |{k : criteria[k × 3 + i]}|
        """
        if len(Trace._history) >= MAX_HISTORY:
            return

        criteria = solution.criteria
        step = len(Trace.CRITERIA_NAMES)
        total = len(criteria) // step
        counts = tuple(
            sum(1 for j in range(total) if criteria[j * step + i])
            for i in range(step)
        )
        Trace._history.append({
            "generation": int(generation),      # thế hệ 1-based như dòng console
            "fitness": float(solution.fitness),  # điểm / (3 × số lớp)
            "criteria": criteria.copy(),
            "classes": dict(solution.classes),
            "professors": dict(getattr(solution, "professors", {}) or {}),
            "configuration": solution.configuration,
            "counts": counts,
            "total": total,
            "populationSize": int(populationSize or 0),
            "bestNotEnhance": int(bestNotEnhance or 0),
            "elapsed": Trace.elapsed(),
        })


    # ==================== THÔNG TIN ĐẦU VÀO ====================

    @staticmethod
    def input(configuration, fileName: str = None):
        """In toàn bộ thông tin đầu vào đọc từ tệp cấu hình."""
        print()
        print("═" * 96)
        print("  THÔNG TIN ĐẦU VÀO".ljust(96))
        print("═" * 96)
        if fileName:
            print("  Tệp cấu hình : {}".format(fileName))
        print("  Quy mô       : {} giảng viên · {} môn học · {} phòng học · "
              "{} lớp học"
              .format(configuration.numberOfProfessors, configuration.numberOfCourses,
                      configuration.numberOfRooms,
                      configuration.numberOfCourseClasses))
        print()

        Trace._professors(configuration)
        Trace._courses(configuration)
        Trace._rooms(configuration)
        Trace._classes(configuration)
        Trace._statistics(configuration)
        print()

    @staticmethod
    def _professors(configuration):
        t = Table(["Mã", "Họ tên giảng viên", "Môn học phụ trách"],
                  ["r", "l", "l"])
        for prof in configuration._professors.values():
            # hiển thị năng lực giảng dạy (các môn phụ trách) từ danh sách subjects
            courses = sorted(
                {
                    configuration.getCourseById(cid).Name
                    for cid in prof.Subjects
                    if configuration.getCourseById(cid) is not None
                },
                key=str.casefold,
            )
            t.add([prof.Id, prof.Name, ", ".join(courses) if courses else "(chưa có)"])
        t.show("GIẢNG VIÊN")

    @staticmethod
    def _courses(configuration):
        t = Table(["Mã", "Tên môn học", "Số lớp", "Số tiết / tuần"],
                  ["r", "l", "r", "r"])
        totalClasses = 0
        totalPeriods = 0
        for course in configuration._courses.values():
            classes = [cc for cc in configuration.courseClasses if cc.Course == course]
            totalClasses += len(classes)
            totalPeriods += sum(cc.Duration for cc in classes)
            t.add([course.Id, course.Name, len(classes),
                   sum(cc.Duration for cc in classes)])
        t.add_footer(["", "Tổng cộng", totalClasses, totalPeriods])
        t.show("MÔN HỌC")

    @staticmethod
    def _rooms(configuration):
        t = Table(["Mã", "Tên phòng", "Sức chứa / tuần"],
                  ["r", "l", "r"])
        capacity = Constant.TEACHING_HOURS * Constant.DAYS_NUM
        for room in configuration._rooms.values():
            t.add([room.Id, room.Name,
                   "{} giờ".format(capacity)])
        t.show("PHÒNG HỌC")

    @staticmethod
    def _classes(configuration):
        t = Table(["Mã", "Môn học", "Thời lượng"],
                  ["r", "l", "c"])
        for index, cc in enumerate(configuration.courseClasses):
            # giảng viên không còn cài sẵn: GA tự gán khi xếp lịch
            t.add([index, cc.Course.Name,
                   "{} tiết".format(cc.Duration)])
        t.show("LỚP HỌC")

    @staticmethod
    def _statistics(configuration):
        """In các chỉ số quy mô: tổng giờ, sức chứa và tỉ lệ lấp đầy phòng.

        công thức:
            tổng giờ cần xếp = Σ duration của mọi lớp
            sức chứa tuần    = TEACHING_HOURS × DAYS_NUM × số phòng
                               = 12 tiết × 5 ngày × số phòng
                               (dùng 12 chứ không phải 13 vì nghỉ trưa không xếp được)
            tỉ lệ sử dụng    = tổng giờ / sức chứa × 100
        Bộ dữ liệu mẫu 160 giờ / 240 chỗ ≈ 66.7 %; càng sát 100 % thì bài toán càng
        khó vì gần như không còn chỗ trống để dời lớp tránh trùng.
        """
        classes = configuration.courseClasses
        totalHours = sum(cc.Duration for cc in classes)
        capacity = Constant.TEACHING_HOURS * Constant.DAYS_NUM * configuration.numberOfRooms


        pairs = [
            ("Tổng số giờ học trong tuần",
             "{} giờ  ({} lớp · trung bình {:.1f} giờ/lớp)"
             .format(totalHours, len(classes), totalHours / len(classes))),
            ("Sức chứa của hệ thống phòng",
             "{} tiết/ngày × {} ngày × {} phòng = {} giờ"
             .format(Constant.TEACHING_HOURS, Constant.DAYS_NUM,
                     configuration.numberOfRooms, capacity)),
            ("Tỉ lệ sử dụng phòng", "{:.1f} %".format(totalHours / capacity * 100)),
        ]

        t = Table(["Chỉ số", "Giá trị"], ["l", "l"], maxWidth=64)
        t.indent = "  "
        for k, v in pairs:
            t.add([k, v])
        t.show("THỐNG KÊ")

    # ==================== TIẾN TRÌNH THUẬT TOÁN ====================

    @staticmethod
    def trace(algorithm, generation: int, bestNotEnhance: int = None):
        """Điểm vào duy nhất mà mỗi thuật toán gọi ở cuối mỗi thế hệ.

        bestNotEnhance là số thế hệ liên tiếp không cải thiện được độ phù hợp tốt nhất;
        các thuật toán đặt biến này ở phạm vi cục bộ nên thuật toán truyền vào.
        """
        try:
            best = algorithm.result
            population_size = getattr(algorithm, "_populationSize", 0)
            if not population_size:
                # Thuật toán không lưu riêng quy mô quần thể, lấy theo số
                # nhiễm sắc thể đang có để dòng tóm tắt không ghi 0.
                population_size = len(getattr(algorithm, "_chromosomes", ()) or ())
            stagnation = 0 if bestNotEnhance is None else bestNotEnhance
            try:
                Trace._record(best, generation, population_size, stagnation)
            except Exception:
                # Việc lưu lịch sử không được làm gián đoạn phần in console.
                pass

            Trace.generation(generation, best, population_size, stagnation)

            if SCHEDULE_EVERY_GENERATION and generation % SCHEDULE_EVERY_GENERATION == 0:
                Trace.schedule(best, generation)
            if DETAIL_EVERY_GENERATION and generation % DETAIL_EVERY_GENERATION == 0:
                Trace.detail(best, generation)
        except Exception as error:
            # Theo dõi không bao giờ được làm hỏng cuộc chạy của thuật toán
            print("  [Trace] Bỏ qua do lỗi: {}: {}".format(type(error).__name__, error))

    @staticmethod
    def generation(generation: int, best, populationSize: int, bestNotEnhance: int = 0):
        """In một dòng tóm tắt cho thế hệ hiện tại, kèm bảng các tiêu chí.

        Dòng đầu là fitness của cá thểelit (best = GeneticAlgorithm.result, tức
        _bestChromosomes[0]); "Không cải thiện" chính là bộ đếm repeat mà vòng
        chạy dùng cho tiêu chí maxStagnation (|Δfitness| <= 1e-7).
        Bảng dưới đếm số lớp ĐẠT từng ràng buộc cứng trên tổng số lớp, nên cột
        chỉ đầy khi mọi lớp cùng qua tiêu chí đó — một vi phạm là thấy ngay ✗.
        """
        criteria = best.criteria
        step = len(Trace.CRITERIA_NAMES)
        total = len(criteria) // step


        print("\n" + "─" * 96)
        print("  THẾ HỆ {:<6} │ Độ phù hợp: {:.6f} │ Cá thể: {:<4} │ "
              "Không cải thiện: {:<4} │ {:6.2f}s"
              .format(generation, best.fitness, populationSize,
                      bestNotEnhance, Trace.elapsed()))

        meanings = ("Phòng học không bị trùng",
                    "Giảng viên không trùng lịch",
                    "Không xếp vào khung nghỉ trưa 12h-13h")
        t = Table(["Mã", "Ràng buộc", "Đạt / tổng", "Kết quả"],
                  ["c", "l", "r", "c"])
        t.indent = "    "
        for i in range(step):
            ok = sum(1 for j in range(total) if criteria[j * step + i])
            t.add([Trace.CRITERIA_NAMES[i], meanings[i], "{}/{}".format(ok, total),
                   Table.CHECK if ok == total else Table.CROSS])
        t.show()

        # Bảng RÀNG BUỘC MỀM (ký hiệu B) tối ưu lịch giảng dạy.
        Trace.softCriteria(best)

    @staticmethod
    def softCriteria(solution):
        """In bảng tóm tắt ràng buộc mềm B, C và trọng số.

        Chấm lại y hệt Schedule.calculateFitness để con số in ra khớp với phạt đã
        trừ vào fitness:
          - B: đếm theo LỚP (một lớp dính bao nhiêu ô bận cũng chỉ tính một lần),
            so (ngày, offset) với Professor.BusySlots bằng isBusyAt.
          - C: dùng chung Criteria.teachingBalance để lấy mức lệch tải giữa các
            giảng viên (chỉ tính người có thể nhận ít nhất một lớp).
        Tổng phạt mềm của thế hệ = busy_violations × Criteria.busyPenalty +
        balance["penalty"], quy ra fitness là chia tiếp cho (3 × số lớp).
        """
        classes = getattr(solution, "classes", None) or {}
        professors = getattr(solution, "professors", None) or {}
        busy_violations = 0

        for cc, reservation_index in classes.items():
            prof = professors.get(cc)
            if prof is None:
                continue
            reservation = Reservation.parse(reservation_index)
            day, time, dur = reservation.Day, reservation.Time, cc.Duration
            if any(prof.isBusyAt(day, time + off) for off in range(dur)):
                busy_violations += 1

        balance = {
            "target": 0.0,
            "maxDeviation": 0.0,
            "penalty": 0.0,
        }
        configuration = getattr(solution, "configuration", None)
        if configuration is not None and classes:
            balance = Criteria.teachingBalance(configuration, classes, professors)

        t = Table(["Mã", "Ràng buộc mềm", "Giá trị", "Phạt"], ["c", "l", "r", "r"])
        t.indent = "    "
        t.add(["B", "Tránh khung giờ bận của GV",
               "{} lớp dính bận".format(busy_violations),
               "×{:g}".format(Criteria.busyPenalty)])
        t.add(["C", "Cân bằng số tiết dạy của GV",
               "TB {:.1f} tiết · lệch tối đa {:.1f}".format(
                   balance["target"], balance["maxDeviation"]),
               "×{:g}".format(Criteria.balancePenalty)])
        t.show()

    @staticmethod
    def detail(solution, generation: int):
        """In chi tiết từng lớp học của cá thể tốt nhất kèm cờ từng tiêu chí.

        Mỗi hàng in lại ba ✓/✗ đúng theo cờ P-G-N mà fitness đã dùng, nên bảng này
        giải thích được vì sao một cá thể mất điểm. Cờ của lớp thứ index nằm ở
        index × 3 + i vì _criteria sắp class-major và thứ tự hàng theo đúng thứ tự
        lớp trong nhiễm sắc thể.
        """
        configuration = solution.configuration
        codes = Trace.CRITERIA_NAMES

        t = Table(["Mã", "Môn học", "Giảng viên", "Ngày",
                   "Tiết", "Phòng"] + list(codes),
                  ["r", "l", "l", "c", "c", "l"] + ["c"] * len(codes),
                  maxWidth=22)

        criteria = solution.criteria
        professors_map = getattr(solution, "professors", {}) or {}
        for index, (cc, reservation_index) in enumerate(solution.classes.items()):
            res = Reservation.parse(reservation_index)
            room = configuration.getRoomById(res.Room)
            professor = professors_map.get(cc)
            professor_name = professor.Name if professor is not None else "—"
            row = [index, cc.Course.Name, professor_name,
                   Trace.WEEK_DAYS[res.Day],
                   # res.Time + 1 là SỐ DÒNG trong lưới 13 offset (nghỉ trưa ở dòng
                   # 7), buổi chiều lệch 1 so với nhãn "Tiết" của Trace.PERIODS
                   "{} ({}h)".format(res.Time + 1, cc.Duration),
                   room.Name if room else res.Room]
            for i in range(len(codes)):
                ok = criteria[index * len(codes) + i]
                row.append(Table.CHECK if ok else Table.CROSS)
            t.add(row)

        t.show("CHI TIẾT TỪNG LỚP HỌC — thế hệ {}".format(generation))

    @staticmethod
    def schedule(solution, generation: int):
        """In bảng thời khóa biểu đầy đủ, mỗi phòng một bảng.

        Lưới dựng từ cover[(phòng, ngày, offset)] chứ không đọc trực tiếp
        Schedule._slots: mỗi lớp ghi nhãn "môn · giảng viên" lên đủ dur ô liên tiếp
        của nó, ô mở đầu mang nhãn đầy đủ, các ô sau in ký tự ↳ để báo "tiết tiếp
        theo của cùng lớp". Cách này cũng làm lộ xung đột: hai lớp cùng ô thì lớp
        ghi sau đè nhãn lớp ghi trước, đúng như cảnh trùng phòng mà penalty P phản
        ánh.
        """
        configuration = solution.configuration
        print("\n" + "═" * 96)
        print("  THỜI KHÓA BIỂU TỐI ƯU  —  thế hệ {}  │  độ phù hợp {:.6f}"
              .format(generation, solution.fitness))
        print("═" * 96)

        # cover[(phòng, ngày, tiết)] = (nhãn, có_phải_tiết_đầu, thời_lượng)
        cover = {}
        professors_map = getattr(solution, "professors", {}) or {}
        for cc, reservation_index in solution.classes.items():
            res = Reservation.parse(reservation_index)
            professor = professors_map.get(cc)
            professor_name = professor.Name if professor is not None else "—"
            label = "{} · {}".format(cc.Course.Name, professor_name)
            for offset in range(cc.Duration):
                cover[(res.Room, res.Day, res.Time + offset)] = (
                    label, offset == 0, cc.Duration)


        for room_id in range(configuration.numberOfRooms):
            room = configuration.getRoomById(room_id)

            headers = ["Tiết"] + list(Trace.WEEK_DAYS)
            rows = []
            cellWidth = 18
            for period in range(Constant.DAY_HOURS):
                row = [Trace.PERIODS[period]]
                for day in range(Constant.DAYS_NUM):
                    entry = cover.get((room_id, day, period))
                    if entry is None:
                        row.append("")
                        continue
                    label, isFirst, dur = entry
                    if not isFirst:
                        row.append("↳")          # tiết tiếp của cùng lớp
                        continue
                    # Dòng trên: tên môn. Dòng dưới: giảng viên kèm thời lượng.
                    course, professor = label.split(" · ")
                    suffix = " ({}h)".format(dur) if dur > 1 else ""
                    row.append("{}\n{}".format(course, professor + suffix))
                rows.append(row)

            t = Table(headers, ["l"] * len(headers), maxWidth=cellWidth)
            for row in rows:
                t.add(row)
            t.show("PHÒNG {}".format(room.Name))
            print()

    @staticmethod
    def professors(solution):
        """In lịch giảng dạy của từng giảng viên, sắp xếp theo GV rồi theo ngày.

        Mỗi lớp học phần thành một dòng (không gộp các lớp cùng GV), sắp theo bộ
        ba (ID giảng viên, ngày, offset) nên lịch của một người đọc từ T2 đến T6.
        Bảng này là góc nhìn "một giảng viên dạy gì ở đâu", bù cho bảng THỜI KHÓA
        BIỂU theo phòng; lớp chưa được gán giảng viên vẫn in, với tên "—".
        """
        configuration = solution.configuration

        rows = []
        professors_map = getattr(solution, "professors", {}) or {}
        for cc, reservation_index in solution.classes.items():
            res = Reservation.parse(reservation_index)
            room = configuration.getRoomById(res.Room)
            professor = professors_map.get(cc)
            rows.append((
                professor.Id if professor is not None else None,
                res.Day,
                res.Time,
                [
                    professor.Name if professor is not None else "—",
                    cc.Course.Name,
                    Trace.WEEK_DAYS[res.Day],
                    # cùng quy ước số dòng với bảng detail: res.Time + 1 (offset
                    # 0-based -> 1-based), KHÔNG phải nhãn "Tiết" của PERIODS
                    "{} ({}h)".format(res.Time + 1, cc.Duration),
                    "{} tiết".format(cc.Duration),
                    room.Name if room else str(res.Room),
                ],
            ))


        if not rows:
            return

        rows.sort(key=lambda item: (item[0], item[1], item[2]))

        t = Table(
            ["Giảng viên", "Môn học", "Ngày", "Tiết", "Thời lượng", "Phòng"],
            ["l", "l", "c", "c", "c", "l"],
            maxWidth=24,
        )
        for _, _, _, row in rows:
            t.add(row)

        print()
        print("═" * 96)
        print("  LỊCH GIẢNG DẠY THEO GIẢNG VIÊN".ljust(96))
        print("═" * 96)
        t.show()