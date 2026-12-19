# Hướng dẫn Cài đặt & Cấu hình — `DecisionTree_Recruitment`

Tài liệu này hướng dẫn cài đặt sạch, cấu hình biến môi trường, khởi tạo CSDL SQLite, nạp dữ liệu demo và khởi chạy ứng dụng `DecisionTree_Recruitment` từ thư mục gốc dự án (`<project_root>`).

---

## 1. Yêu cầu hệ thống & Tương thích phiên bản

| Thành phần | Yêu cầu bắt buộc / Khuyến nghị | Ghi chú kỹ thuật |
|---|---|---|
| **Hệ điều hành** | Windows 10/11 (khuyến nghị chính) hoặc Linux / macOS | Toàn bộ lệnh chính dùng PowerShell; mục riêng cho Bash được cung cấp bên dưới. |
| **Python** | **Python `3.12.x`** (đã kiểm chứng trên `3.12.10`, ràng buộc `>=3.12,<3.13`) | Tệp mô hình `models/decision_tree_entropy_sk172.pkl` được đóng băng với `scikit-learn==1.7.2` trên Python 3.12. Không dùng Python 3.13/3.14/3.15. |
| **Gói Python Runtime** | Khóa cố định trong `requirements.txt` | `Flask==3.1.3`, `Werkzeug==3.1.3`, `Jinja2==3.1.6`, `click==8.4.2`, `scikit-learn==1.7.2`, `joblib==1.5.2`, `pandas==2.3.3`, `numpy==2.2.6`, `scipy==1.16.3`, `matplotlib==3.11.2`. |
| **Ổ cứng & RAM** | ~600 MB trống cho venv + ~200 MB RAM khi chạy | Tiến trình Python sau khi nạp Flask + scikit-learn + AI V1 tiêu thụ ~150–200 MB RSS. |
| **Trình duyệt** | Chrome, Edge hoặc Firefox hiện đại | Phục vụ truy cập giao diện web (`http://127.0.0.1:5000`). |

> **Cảnh báo quan trọng trên Windows:** Nếu máy có cài nhiều phiên bản Python (ví dụ `py` mặc định trỏ tới Python 3.13 hoặc đường dẫn cũ), luôn dùng lệnh tường minh `py -3.12` (hoặc đường dẫn trực tiếp tới trình thông dịch Python 3.12) khi tạo môi trường ảo.

---

## 2. Bước 1 — Tạo môi trường ảo (Virtual Environment) & Cài đặt phụ thuộc

Mở terminal tại `<project_root>` (thư mục chứa `app.py`, `requirements.txt` — có thể là bản clone repository đầy đủ hoặc bản giải nén từ gói phát hành `DecisionTree_Recruitment_Final.zip`).

### 2.1. Trên Windows (PowerShell — chính)

```powershell
# Kiểm tra đúng phiên bản Python 3.12 trước khi tạo venv
py -3.12 --version

# Tạo môi trường ảo sạch tại .\venv
py -3.12 -m venv venv

# Kích hoạt môi trường ảo (nếu PowerShell chặn script, chạy: Set-ExecutionPolicy -Scope Process Bypass)
.\venv\Scripts\Activate.ps1

# Nâng cấp pip và cài đặt chính xác các gói trong requirements.txt
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

# Xác nhận không có xung đột phụ thuộc
python -m pip check
```

Kết quả mong đợi của `python -m pip check` là: `No broken requirements found.`

### 2.2. Trên Linux / macOS (Bash — tùy chọn)

```bash
python3.12 --version
python3.12 -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip check
```

> **Ghi chú về `requirements-dev.txt` và `kagglehub`:**
> - `requirements.txt` đã bỏ chọn (comment out) `kagglehub==1.0.3` vì gói này chỉ dùng cho script tải dữ liệu nghiên cứu (`notebooks/00_tai_du_lieu.py`), không cần khi chạy web hoặc suy luận AI V1.
> - `requirements-dev.txt` (`pytest`, `playwright`) chỉ có trong repository đầy đủ phục vụ kiểm thử tự động, không có trong gói phát hành runtime.

---

## 3. Bước 2 — Xác minh thành phần bắt buộc trước khi chạy

Trước khi khởi tạo CSDL và chạy server, kiểm tra nhanh 2 tệp quan trọng sau có mặt đúng vị trí tương đối:

1. **Mô hình AI V1 đóng băng:** `models/decision_tree_entropy_sk172.pkl` (cùng `models/model_metadata.json`).
   - Mã băm SHA-256 hợp lệ bắt buộc của `.pkl`:
     `a5ca4e3107223c05f02075975abad4991ece4559195b67cc3076249be191490f`
   - Kiểm tra trên PowerShell:
     ```powershell
     Get-FileHash models\decision_tree_entropy_sk172.pkl -Algorithm SHA256
     ```
   - Kiểm tra trên Linux:
     ```bash
     sha256sum models/decision_tree_entropy_sk172.pkl
     ```
2. **Tệp schema SQLite bắt buộc (`SCHEMA_PATH`):** `docs/web_design/database/schema.sql`.
   - Module `database/db.py` nạp schema trực tiếp từ đường dẫn tương đối này. Tuyệt đối không xóa hay di chuyển tệp này.

---

## 4. Bước 3 — Cấu hình biến môi trường (`.env.example`)

### Cơ chế nạp cấu hình thực tế của ứng dụng

`app.py` và `config.py` đọc trực tiếp từ `os.environ` — ứng dụng **không** cài đặt hay sử dụng `python-dotenv`. Do đó, nếu bạn sao chép `.env.example` thành `.env`, **Flask sẽ không tự đọc tệp `.env`** trừ khi bạn nạp nội dung tệp đó vào biến môi trường của phiên shell hiện tại.

### Bảng biến môi trường được hỗ trợ

| Biến | Bắt buộc? | Mặc định | Mô tả |
|---|---|---|---|
| `APP_ENV` | Không | `development` | `development` hoặc `production`. *(Lưu ý: `create_app()` đọc `APP_ENV`, không dùng `FLASK_ENV`.)* |
| `SECRET_KEY` | Bắt buộc ở `production` | Sinh tạm trong RAM ở `development` | Chuỗi ký session dài tối thiểu `32` ký tự. Ở `production`, thiếu hoặc `< 32` ký tự sẽ gây `RuntimeError`. |
| `DB_PATH` | Không | `database/recruitment_demo.db` | Đường dẫn tệp SQLite runtime (tương đối theo `<project_root>` hoặc đường dẫn tuyệt đối). |
| `SESSION_COOKIE_SECURE` | Không | `0` (`development`), `1` (`production`) | `1` cho HTTPS production, `0` cho HTTP `127.0.0.1` cục bộ. |
| `PORT` | Không | `5000` | Cổng HTTP khi chạy `python app.py`. |
| `AI_INTEGRATION_ENABLED` | Không | `1` | `1`/`true`/`yes`/`on` để bật AI V1; `0`/`false`/`no`/`off` để tắt (khi tắt, `POST /candidates/new` trả HTTP `503`). |
| `MODEL_PATH` | Không | `models/decision_tree_entropy_sk172.pkl` | Đường dẫn tệp mô hình AI V1 đóng băng. |
| `DEMO_HR_PASSWORD` | Khi seed non-interactive | *(prompt ẩn nếu có TTY)* | Mật khẩu khởi tạo cục bộ cho tài khoản `hr_demo`. |
| `DEMO_ADMIN_PASSWORD` | Khi seed non-interactive | *(prompt ẩn nếu có TTY)* | Mật khẩu khởi tạo cục bộ cho tài khoản `admin_demo`. |

### Cách nạp biến môi trường vào shell

**Cách A — Thiết lập trực tiếp trên PowerShell (Windows):**

```powershell
$env:FLASK_APP = "app:create_app"
$env:APP_ENV = "development"
$env:SECRET_KEY = .\venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
$env:DB_PATH = "database/recruitment_demo.db"
$env:SESSION_COOKIE_SECURE = "0"
$env:PORT = "5000"
$env:AI_INTEGRATION_ENABLED = "1"
$env:MODEL_PATH = "models/decision_tree_entropy_sk172.pkl"
$env:DEMO_HR_PASSWORD = "<mat-khau-hr-cuc-bo>"
$env:DEMO_ADMIN_PASSWORD = "<mat-khau-admin-cuc-bo>"
```

**Cách B — Nạp từ tệp `.env` cục bộ trên PowerShell (Windows):**

```powershell
Copy-Item .env.example .env
# Chỉnh sửa .env (thay SECRET_KEY, DEMO_HR_PASSWORD, DEMO_ADMIN_PASSWORD; không commit .env lên Git)
Get-Content .env | Where-Object { $_ -and $_ -notmatch '^\s*#' } | ForEach-Object {
    $k, $v = $_ -split '=', 2
    [Environment]::SetEnvironmentVariable($k.Trim(), $v.Trim(), 'Process')
}
$env:FLASK_APP = "app:create_app"
```

**Cách C — Trên Linux / macOS (Bash):**

```bash
cp .env.example .env
# Chỉnh sửa .env với giá trị cục bộ hợp lệ
set -a
source .env
set +a
export FLASK_APP="app:create_app"
```

---

## 5. Bước 4 — Khởi tạo Database & Nạp tài khoản/dữ liệu Demo

Sau khi đã kích hoạt `venv` và nạp biến môi trường ở Bước 3:

```powershell
# 1. Khởi tạo schema SQLite (idempotent: không xóa dữ liệu đã có)
.\venv\Scripts\python.exe -m flask --app app:create_app init-db

# 2. Nạp idempotent 2 tài khoản demo (hr_demo, admin_demo) + 10 hồ sơ mô phỏng (UV-0001..UV-0010)
.\venv\Scripts\python.exe -m flask --app app:create_app seed-demo
```

- Nếu bạn **chưa** đặt `DEMO_HR_PASSWORD` và `DEMO_ADMIN_PASSWORD` trong shell, `seed-demo` sẽ mở prompt ẩn nhập mật khẩu và xác nhận mật khẩu trực tiếp trên terminal (`1`–`128` ký tự, không để toàn khoảng trắng).
- Nếu bạn chạy lại `seed-demo` lần thứ hai trên cùng DB, dữ liệu sẽ **không** bị nhân đôi (`users_created=0, candidates_created=0, predictions_created=0`).
- Ngoài ra, có thể dùng trực tiếp module seed nếu cần chỉ định đường dẫn DB riêng:
  ```powershell
  .\venv\Scripts\python.exe -m database.seed --db-path database/recruitment_demo.db
  ```

---

## 6. Bước 5 — Khởi chạy ứng dụng

### 6.1. Chạy chế độ Development / Demo cục bộ

```powershell
$env:APP_ENV = "development"
$env:AI_INTEGRATION_ENABLED = "1"
$env:MODEL_PATH = "models/decision_tree_entropy_sk172.pkl"
.\venv\Scripts\python.exe app.py
```

Mở trình duyệt tại `http://127.0.0.1:5000/login` và đăng nhập bằng `hr_demo` hoặc `admin_demo` với mật khẩu bạn đã thiết lập ở Bước 4.

### 6.2. Chạy chế độ Production (WSGI Server)

`python app.py` sử dụng máy chủ Werkzeug tích hợp của Flask (`127.0.0.1`, `DEBUG=False`), phù hợp cho demo cục bộ. Khi triển khai ở chế độ `production`:

1. Đặt đầy đủ các biến môi trường bắt buộc:
   ```powershell
   $env:APP_ENV = "production"
   $env:SECRET_KEY = .\venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
   $env:SESSION_COOKIE_SECURE = "1"   # Đặt "0" chỉ khi test HTTP loopback nội bộ không qua HTTPS
   $env:AI_INTEGRATION_ENABLED = "1"
   $env:MODEL_PATH = "models/decision_tree_entropy_sk172.pkl"
   ```
2. Kiểm tra khởi tạo fail-fast thành công (`ai_status == ready`):
   ```powershell
   .\venv\Scripts\python.exe -c "from app import create_app; app = create_app('production'); print(app.extensions['ai_status'])"
   ```
3. Phục vụ ứng dụng bằng WSGI server chuyên dụng (chưa đóng gói sẵn trong `requirements.txt` tối thiểu, có thể cài thêm tùy hạ tầng):
   - **Windows (Waitress):** `pip install waitress` rồi chạy `waitress-serve --host=127.0.0.1 --port=5000 --call app:create_app`.
   - **Linux (Gunicorn):** `pip install gunicorn` rồi chạy `gunicorn -w 1 --threads 4 -b 127.0.0.1:5000 "app:create_app()"` *(khuyến nghị `1` worker đa luồng để hạn chế tranh chấp khóa ghi đơn trên SQLite)*.

---

## 7. Xử lý sự cố thường gặp (Troubleshooting)

| Triệu chứng / Thông báo lỗi | Nguyên nhân | Cách khắc phục |
|---|---|---|
| `Unable to create process` khi gõ `py` hoặc `scikit-learn` báo lỗi giải tuần tự `.pkl` | `py` mặc định trỏ phiên bản Python khác (3.13/3.15) hoặc không dùng Python 3.12 | Xóa venv cũ nếu sai phiên bản, tạo lại bằng `py -3.12 -m venv venv` và cài lại `requirements.txt`. |
| `ModelLoadError: Phiên bản scikit-learn khác môi trường đã kiểm thử` | Cài `scikit-learn` khác `1.7.2` | Kiểm tra `python -c "import sklearn; print(sklearn.__version__)"`, cài đúng `pip install -r requirements.txt`. |
| `ModelLoadError: Sai SHA-256 mô hình` | Tệp `.pkl` bị hỏng, bị sửa đổi hoặc `MODEL_PATH` trỏ nhầm tệp `.pkl` cũ (`decision_tree_baseline.pkl`, ...) | Khôi phục `models/decision_tree_entropy_sk172.pkl` chuẩn và kiểm tra SHA-256 khớp `a5ca4e31...90f`. |
| `FileNotFoundError` khi chạy `init-db` / `seed-demo` | Thiếu tệp `docs/web_design/database/schema.sql` (`SCHEMA_PATH` trong `database/db.py`) | Đảm bảo giữ nguyên thư mục `docs/web_design/database/schema.sql` tại đúng vị trí tương đối tính từ gốc dự án. |
| `RuntimeError: ProductionConfig yêu cầu biến môi trường SECRET_KEY có độ dài tối thiểu 32 ký tự` | Chạy `APP_ENV=production` nhưng chưa nạp `SECRET_KEY` vào shell (hoặc chỉ đặt trong file `.env` chưa source) | Tạo `SECRET_KEY` bằng `secrets.token_hex(32)` và export vào biến môi trường shell trước khi chạy. |
| Gửi biểu mẫu `/candidates/new` trả **HTTP 503** kèm banner cảnh báo | `AI_INTEGRATION_ENABLED=0` hoặc `ai_status="load_failed"` ở chế độ `development` | Kiểm tra `AI_INTEGRATION_ENABLED=1`, `MODEL_PATH` tồn tại đúng SHA-256 và khởi động lại ứng dụng. |
| Đăng nhập xong bị bật lại trang `/login` khi chạy HTTP cục bộ với `APP_ENV=production` | `SESSION_COOKIE_SECURE=1` khiến trình duyệt không gửi cookie phiên qua `http://127.0.0.1` | Dùng `APP_ENV=development` cho localhost HTTP, hoặc đặt `SESSION_COOKIE_SECURE=0` nếu chỉ kiểm thử HTTP cục bộ. |
