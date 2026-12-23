# Hướng dẫn cài đặt và chạy chương trình GASchedule.py

Tài liệu này hướng dẫn cài đặt môi trường và chạy chương trình lập thời khóa biểu bằng thuật toán di truyền trên Windows, macOS và Linux.

## 1. Yêu cầu hệ thống

- **Python 3.10 trở lên — khuyến nghị Python 3.13.x hoặc 3.14.x (bản 64-bit)**:
  - đã kiểm thử trực tiếp với **Python 3.13.17** và **numpy 2.5.5**;
  - cấu hình CI của dự án dùng **Python 3.14.4**.
- **pip** (thường đi kèm Python).
- **Trình duyệt web** (Chrome, Edge, Firefox, Safari...) để xem báo cáo thời khóa biểu.
- Thư viện Python duy nhất trong `requirements.txt` là `numpy >= 1.2.0`.

Chương trình **không cần** cơ sở dữ liệu, Node.js, trình biên dịch C/C++ hay kết nối mạng khi chạy. Báo cáo HTML đã nhúng sẵn CSS/JavaScript.

## 2. Chuẩn bị mã nguồn

Mở terminal tại thư mục gốc của dự án — thư mục chứa các tệp `ConsoleApp.py`, `requirements.txt`, `GaSchedule.json`.

Nếu có mã nguồn dạng nén, giải nén ra một thư mục rồi `cd` vào đó. Nếu dùng Git:

```powershell
git clone <địa-chỉ-kho-mã>
cd <tên-thư-mục-vừa-clone>
```

Kiểm tra Python:

```powershell
python --version
```

Windows cũng có thể dùng lệnh `py --version`; macOS/Linux dùng `python3 --version`.

### Cài đặt đúng phiên bản Python (nếu máy chưa có hoặc có nhiều bản)

**Windows:**

- Tải bản **Python 3.13.x hoặc 3.14.x 64-bit** từ <https://www.python.org/downloads/windows/>, khi cài tích chọn **Add python.exe to PATH**.
- Hoặc cài bằng `winget`:

  ```powershell
  winget install -e --id Python.Python.3.13
  ```

- Liệt kê các bản Python đang cài bằng trình khởi chạy `py`:

  ```powershell
  py -0p
  ```

  Ví dụ đầu ra có `-V:3.13` và `-V:3.14`. Chỉ định đúng bản khi tạo môi trường ảo:

  ```powershell
  py -3.13 -m venv .venv
  .\.venv\Scripts\Activate.ps1
  python --version   # phải in ra Python 3.13.x
  ```

**macOS (Homebrew):**

```bash
brew install python@3.13
python3.13 -m venv .venv
source .venv/bin/activate
python --version
```

**Ubuntu/Debian:**

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip
python3 --version
```

Phiên bản `python3` của hệ điều hành phụ thuộc bản phân phối; chỉ cần từ 3.10 trở lên. Sau khi kích hoạt môi trường ảo, lệnh `python` và `pip` luôn trỏ vào đúng phiên bản đã tạo `.venv`.

## 3. Cài đặt thư viện

Khuyến nghị tạo môi trường ảo (virtual environment) để không ảnh hưởng Python hệ thống.

### Windows — PowerShell

```powershell
cd C:\Users\PC\Desktop\DACN\GA
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Nếu PowerShell báo lỗi không cho kích hoạt script, chạy một lần lệnh sau trong phiên hiện tại rồi kích hoạt lại:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Hoặc dùng Command Prompt (CMD):

```bat
cd /d C:\Users\PC\Desktop\DACN\GA
py -m venv .venv
.venv\Scripts\activate.bat
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### macOS / Linux

```bash
cd /duong/dan/toi/GASchedule
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### Kiểm tra cài đặt

```powershell
python -c "import numpy; print(numpy.__version__)"
```

Nếu in ra số phiên bản numpy (ví dụ `2.5.5`) là cài đặt thành công. Các lần chạy sau chỉ cần kích hoạt lại môi trường ảo:

```powershell
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
```

```bash
# macOS / Linux
source .venv/bin/activate
```

> Có thể bỏ qua bước tạo môi trường ảo và chỉ chạy `python -m pip install -r requirements.txt` nếu muốn cài trực tiếp vào Python hệ thống.

## 4. Chạy chương trình

### 4.1. Chạy với dữ liệu mặc định

Đứng tại thư mục gốc dự án và chạy:

```powershell
python ConsoleApp.py
```

Trên macOS/Linux, nếu chưa kích hoạt môi trường ảo thì dùng `python3 ConsoleApp.py`.

Khi khởi động, chương trình sẽ:

1. Đọc tệp cấu hình mặc định `GaSchedule.json`.
2. Tạo tệp báo cáo `.htm` trong thư mục tạm của hệ điều hành (trên Windows thường là `%TEMP%\GaSchedule.htm`, trên Linux/macOS là `/tmp/GaSchedule.htm`).
3. Mở một máy chủ cục bộ tại `127.0.0.1` với cổng ngẫu nhiên và tự mở trình duyệt mặc định.
4. Hiển thị trang báo cáo **ban đầu để trống** — thuật toán chưa chạy ngay.

Trên trang vừa mở:

1. Bấm nút **▶ Chạy** (trong khối **Thông số thuật toán**) để bắt đầu chạy thuật toán di truyền.
2. Theo dõi tiến trình in ra terminal; khi xong, thời khóa biểu và các biểu đồ sẽ hiện trên trang.
3. Có thể chỉnh các thông số như kích thước quần thể, số thế hệ, xác suất lai ghép/đột biến... ngay trên trang rồi bấm **↻ Chạy lại**.
4. Có thể chọn khung giờ bận cho từng giảng viên trên lưới; khi chạy lại, lịch bận được ghi vào tệp JSON cấu hình.

**Giữ cửa sổ terminal mở** trong lúc dùng trang. Nhấn `Ctrl+C` trong terminal để dừng máy chủ.

### 4.2. Chạy với tệp cấu hình khác

```powershell
python ConsoleApp.py du_lieu_rieng.json
python ConsoleApp.py "C:\duong\dan\du_lieu_rieng.json"
```

Đường dẫn tương đối được tính từ thư mục hiện tại nên hãy chạy lệnh từ thư mục gốc dự án (hoặc truyền đường dẫn tuyệt đối).

### 4.3. Chạy trên Windows bằng tệp batch

```bat
run_schedule.bat
run_schedule.bat du_lieu_rieng.json
```

Tệp `run_schedule.bat` tự chuyển vào thư mục chứa nó rồi gọi `python ConsoleApp.py` với các tham số truyền vào.

### 4.4. Chế độ chỉ tạo báo cáo tĩnh (`--no-serve`)

```powershell
python ConsoleApp.py --no-serve
```

Chế độ này **không chạy thuật toán ngay** và **không mở máy chủ cục bộ**: chương trình chỉ tạo tệp HTML ban đầu (lịch trống) trong thư mục tạm rồi mở bằng trình duyệt. Nút **▶ Chạy** / **↻ Chạy lại** trên trang tĩnh sẽ không hoạt động cho đến khi chạy lại `ConsoleApp.py` ở chế độ mặc định. `--once` là tên gọi tương đương của `--no-serve`.

### 4.5. Các tùy chọn dòng lệnh

```powershell
python ConsoleApp.py --help
```

| Lệnh | Ý nghĩa |
|---|---|
| `python ConsoleApp.py` | Dùng `GaSchedule.json`, bật máy chủ cục bộ và mở trình duyệt |
| `python ConsoleApp.py ten_file.json` | Dùng tệp cấu hình chỉ định |
| `python ConsoleApp.py --no-serve` | Chỉ tạo HTML tĩnh, không bật máy chủ |
| `python ConsoleApp.py --once` | Tương đương `--no-serve` |
| `python ConsoleApp.py -h` / `--help` | In hướng dẫn sử dụng |

### 4.6. Chạy tự động không cần giao diện (tùy chọn)

Nếu muốn chạy thuật toán ngay từ dòng lệnh và lưu báo cáo HTML mà không cần bấm nút trên trang:

```python
from ConsoleApp import run_schedule, write_report, report_path_for

file_name = "GaSchedule.json"
html_result, seconds, applied = run_schedule(file_name)
report_path = report_path_for(file_name)
write_report(report_path, html_result)
print(f"Hoàn tất sau {seconds:.2f} giây: {report_path}")
```

Lưu đoạn trên vào một tệp `.py` trong thư mục dự án rồi chạy bằng `python ten_file.py`.

### 4.7. Kiểm tra nhanh kết quả thuật toán

Dự án có sẵn `_verify.py` để chạy thuật toán với `GaSchedule.json`, in thời khóa biểu và kiểm tra độc lập các ràng buộc cứng/mềm:

```powershell
python _verify.py
```

## 5. Cấu hình dữ liệu đầu vào

- Tệp mẫu: `GaSchedule.json` gồm giảng viên (`prof`), môn học (`course`), phòng học (`room`) và lớp học (`class`).
- Có thể sửa trực tiếp tệp JSON hoặc sao chép thành tệp mới rồi truyền cho `ConsoleApp.py`.
- Chi tiết cấu trúc JSON, ý nghĩa các ràng buộc `P/G/N/B/C`, cách tính fitness và thông số thuật toán: xem `README.md`.

## 6. Xử lý sự cố thường gặp

| Hiện tượng | Cách xử lý |
|---|---|
| `'python' is not recognized` | Cài Python từ python.org và tích chọn **Add python.exe to PATH**, hoặc dùng `py` thay cho `python`. |
| `No module named pip` | Chạy `python -m ensurepip --upgrade` hoặc cài lại Python có kèm pip. |
| `ModuleNotFoundError: No module named 'numpy'` | Kích hoạt đúng môi trường ảo rồi chạy `python -m pip install -r requirements.txt`. |
| PowerShell không cho chạy `Activate.ps1` | Chạy `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` trong phiên hiện tại, hoặc dùng CMD với `.venv\Scripts\activate.bat`. |
| Trình duyệt không tự mở | Sao chép địa chỉ `http://127.0.0.1:<cổng>/...` đã in trong terminal và dán vào trình duyệt. |
| Bấm **▶ Chạy** không có phản hồi | Đang chạy chế độ `--no-serve`, hoặc terminal/máy chủ đã bị đóng. Hãy chạy `python ConsoleApp.py` và giữ terminal mở. |
| `FileNotFoundError` khi đọc JSON | Kiểm tra tên/đường dẫn tệp cấu hình và chạy lệnh từ thư mục gốc dự án. |
| Tiếng Việt hiển thị lỗi trong terminal | `ConsoleApp.py` đã ép UTF-8; có thể đặt thêm `set PYTHONUTF8=1` (CMD) hoặc `$env:PYTHONUTF8=1` (PowerShell), và dùng Windows Terminal. |
| Muốn dừng chương trình | Nhấn `Ctrl+C` trong terminal đang chạy máy chủ. |
