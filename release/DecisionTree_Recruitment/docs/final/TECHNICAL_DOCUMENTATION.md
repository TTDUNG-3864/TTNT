# Tài liệu Kỹ thuật Hệ thống — `DecisionTree_Recruitment`

Tài liệu mô tả kiến trúc phần mềm, vòng đời khởi tạo Flask (`create_app`), kiểm soát bảo mật, thiết kế CSDL SQLite, cấu trúc repository vs gói phát hành và hướng dẫn kiểm thử theo hai chế độ.

---

## 1. Kiến trúc 3 tầng & Phân tách trách nhiệm

Hệ thống được tổ chức theo kiến trúc phân lớp rõ ràng trên Flask `3.1.3` + SQLite + Jinja2 `3.1.6`, kết nối với mô hình AI đóng băng qua `ai_model.py`:

| Tầng | Module | Trách nhiệm chính |
|---|---|---|
| **Application Factory & Config** | `app.py`, `config.py` | Khởi tạo Flask theo môi trường (`development` \| `testing` \| `production`), nạp singleton `DecisionTreePredictor`, đăng ký filter Jinja2 (`format_dt_vi`, `review_status_label`), `before_request`, security headers (`after_request`), error handlers (`400`/`401`/`403`/`404`/`500`/`503`) và Flask CLI. |
| **Presentation (`routes/`)** | `auth_routes.py`, `dashboard_routes.py`, `candidate_routes.py`, `analysis_routes.py`, `decorators.py` | Định tuyến HTTP, áp dụng `@login_required` và `@csrf_required`, ủy quyền xử lý nghiệp vụ xuống tầng `services/`, thực hiện PRG (`302`) và render template Jinja2. Không chứa truy vấn SQL trực tiếp. |
| **Business & Integration (`services/`)** | `validation_service.py`, `auth_service.py`, `ai_service.py`, `candidate_service.py`, `model_analysis_service.py` | Kiểm tra hợp lệ đầu vào chặt (`int64`, enum, allowlist key), xác thực người dùng, chuyển đổi dict sang DataFrame 6 cột cho AI, điều phối giao dịch nguyên tử, kiểm tra quyền xóa (`admin` vs `hr`), cung cấp số liệu `/model-analysis`. |
| **Data Access (`database/`)** | `db.py`, `repositories.py`, `seed.py` | Quản lý kết nối SQLite theo `flask.g` (`WAL`, `PRAGMA foreign_keys = ON`, `busy_timeout = 5000`), hàm `py_lower()`, truy vấn SQL tham số hóa (`?`), khởi tạo schema từ `SCHEMA_PATH` và seed dữ liệu mẫu idempotent. |
| **AI Inference Contract** | `ai_model.py` | Nạp một lần và giữ `DecisionTreePredictor`, kiểm tra phiên bản `scikit-learn`, kích thước tệp `<= 10 MiB`, SHA-256 trước khi `joblib.load()`, kiểm tra metadata và chạy `predict_structured()`. |
| **UI & Static Assets** | `templates/` (`14` HTML), `static/` (`css/`, `js/`, `images/`) | Giao diện tiếng Việt chuẩn hóa, sử dụng CSS Custom Properties (`tokens.css`, `app.css`) và Vanilla JS (`app.js`) không dùng thư viện CDN hay inline script/style. |

### Sơ đồ bảng định tuyến (Routes)

| Blueprint | Route | Phương thức | Bảo vệ | Chức năng |
|---|---|---|---|---|
| `auth_bp` | `/` | `GET` | Công khai | Chuyển hướng `/dashboard` (nếu đã login) hoặc `/login`. |
| `auth_bp` | `/login` | `GET`, `POST` | `@csrf_required` | Hiển thị form và xác thực đăng nhập (`401` khi sai). |
| `auth_bp` | `/logout` | `POST` | `@login_required`, `@csrf_required` | Xóa session và chuyển hướng `/login`. |
| `dashboard_bp` | `/dashboard` | `GET` | `@login_required` | KPI tổng hợp và 5 hồ sơ gần nhất. |
| `candidates_bp` | `/candidates/new` | `GET`, `POST` | `@login_required`, `@csrf_required` | Tạo hồ sơ 6 thuộc tính + suy luận AI V1 (`503` nếu AI tắt/lỗi). |
| `candidates_bp` | `/candidates/<int:candidate_id>/result` | `GET` | `@login_required` | Hiển thị kết quả 0/1 và `predict_proba` thập phân chỉ đọc. |
| `candidates_bp` | `/candidates` | `GET` | `@login_required` | Tìm kiếm (`q`), lọc (`predicted_label`, `review_status`), phân trang (`per_page=6`). |
| `candidates_bp` | `/candidates/<int:candidate_id>` | `GET` | `@login_required` | Chi tiết hồ sơ (Khối 1 AI chỉ đọc + Khối 2 xét duyệt HR). |
| `candidates_bp` | `/candidates/<int:candidate_id>/review` | `POST` | `@login_required`, `@csrf_required` | Cập nhật độc lập `review_status` & `notes` (không sửa `predictions`). |
| `candidates_bp` | `/candidates/<int:candidate_id>/delete` | `POST` | `@login_required`, `@csrf_required` | Xóa hồ sơ theo RBAC (`admin` mọi hồ sơ; `hr` hồ sơ tự tạo). |
| `analysis_bp` | `/model-analysis` | `GET` | `@login_required` | Báo cáo chỉ đọc cấu hình V1, metrics CV/Test và 4 biểu đồ PNG. |

---

## 2. Vòng đời Factory `create_app()` & Cơ chế Fail-Fast / Thoái lui An toàn

1. **Xác định cấu hình (`APP_ENV`):** `create_app(config_name)` đọc `config_name` hoặc biến môi trường `APP_ENV` (mặc định `development`), ánh xạ qua `CONFIG_MAP` (`development`, `testing`, `production`).
2. **Xử lý `SECRET_KEY` (`config.py`):**
   - `ProductionConfig`: Bắt buộc `len(SECRET_KEY) >= 32`; nếu không đạt, ném `RuntimeError` ngay khi khởi động (**fail-fast**).
   - `DevelopmentConfig`: Dùng `SECRET_KEY` nếu `>= 32` ký tự; nếu thiếu sẽ cảnh báo qua logger và sinh khóa tạm `secrets.token_hex(32)` trong RAM.
3. **Cô lập `TestingConfig`:** Cấm `:memory:`, yêu cầu `DATABASE_PATH` trỏ tới tệp mới trong thư mục tạm con thuộc `tempfile.gettempdir()` (chống ghi đè DB runtime); chỉ cho phép truyền `PREDICTOR` giả lập hoặc `LOAD_REAL_MODEL=True` khi `TESTING=True`.
4. **Nạp mô hình AI V1 theo môi trường (`AI_INTEGRATION_ENABLED` & `MODEL_PATH`):**
   - Nếu `AI_INTEGRATION_ENABLED` tắt (`0`/`false`/`no`/`off`): đặt `ai_predictor = None`, `ai_status = "disabled"`.
   - Nếu bật ở `production`: gọi `ai_model.load_predictor(model_path)`. Mọi lỗi (thiếu tệp, sai SHA-256, lệch `sklearn`, sai metadata) ném `RuntimeError` chặn khởi động ứng dụng (**fail-fast**).
   - Nếu bật ở `development`: nếu nạp lỗi, đặt `ai_predictor = None`, `ai_status = "load_failed"`, ghi log lỗi và hiển thị thông báo trên `/candidates/new`.
   - Khi người dùng gửi `POST /candidates/new` mà `predictor is None`, `ai_service.predict_candidate()` ném `PredictorUnavailableError` → `candidate_routes.py` trả **HTTP 503** (`templates/errors/503.html`), **không** ghi bản ghi dở dang hay dự đoán giả vào SQLite.

---

## 3. Kiểm soát Bảo mật

| Lớp bảo vệ | Cơ chế triển khai thực tế |
|---|---|
| **Xác thực & Phiên** | Mật khẩu băm bằng `werkzeug.security.generate_password_hash` / `check_password_hash`. Từ chối nhanh mật khẩu `> 128` ký tự hoặc chứa `\x00`. Thông báo lỗi `401` đồng nhất không tiết lộ tài khoản tồn tại. `before_request` kiểm tra `is_active == 1` trên mỗi request (tài khoản bị khóa giữa phiên bị `session.clear()`). |
| **Cookie & Session Fixation** | `SESSION_COOKIE_HTTPONLY = True`, `SESSION_COOKIE_SAMESITE = "Lax"`, `SESSION_COOKIE_SECURE` (`1` ở `production`, `0` ở `development`), thời hạn `8` giờ (`PERMANENT_SESSION_LIFETIME`), xoay vòng `session.clear()` + cấp mới `_csrf_token` khi đăng nhập. |
| **Chống Back sau Logout** | Mọi phản hồi động (không phải `static`) đặt `Cache-Control: no-store, no-cache, must-revalidate, private`, `Pragma: no-cache`, `Expires: 0`, kết hợp `pageshow` (`event.persisted` → `location.reload()`) trong `static/js/app.js`. |
| **CSRF Protection** | Token 32-byte URL-safe (`secrets.token_urlsafe(32)`), kiểm tra độ dài danh sách `getlist("csrf_token") == 1`, ASCII và đối chiếu bằng `hmac.compare_digest` trên mọi route `POST`; vi phạm trả `403`. |
| **CSP & HTTP Headers** | `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: same-origin`, `Content-Security-Policy: default-src 'self'; img-src 'self'; style-src 'self'; script-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'`. |
| **Chống XSS & SQLi** | Jinja2 auto-escape mặc định (không dùng `|safe`), JS không dùng `innerHTML`/`eval()`. 100% truy vấn SQLite dùng tham số `?`; tìm kiếm `LIKE` dùng `escape_like_pattern()` + `ESCAPE '\'` và `py_lower()`. |
| **Validation đầu vào** | `validate_allowed_keys()` chặn khóa thừa/lặp (`400`), `parse_strict_int()` chỉ nhận `[0-9]+` ASCII trong biên `int64` và `observed_ranges`, lọc ký tự điều khiển C0/C1/DEL. ID route ngoài `1..2^63-1` trả `404`. |
| **Giới hạn bảo mật được ghi nhận** | Chưa áp dụng rate-limiting / khóa brute-force ở `/login` và không có danh sách thu hồi cookie phía server do ứng dụng định vị chạy nội bộ cục bộ `127.0.0.1` cho demo học thuật. |

---

## 4. Thiết kế Cơ sở dữ liệu SQLite & Phụ thuộc `SCHEMA_PATH`

Tệp DDL chính thức nằm tại `docs/web_design/database/schema.sql`. Hàm `database/db.py:init_schema()` đọc trực tiếp hằng số:

```python
SCHEMA_PATH = (
    Path(__file__).resolve().parent.parent
    / "docs" / "web_design" / "database" / "schema.sql"
)
```

> **Lưu ý đóng gói quan trọng:** Vì `SCHEMA_PATH` trỏ tới `docs/web_design/database/schema.sql`, tệp này **bắt buộc** phải được giữ lại ở đúng đường dẫn tương đối đó trong mọi gói phát hành; nếu thiếu, `flask init-db`, `flask seed-demo` và `python -m database.seed` sẽ ném `FileNotFoundError`.

Mỗi kết nối qua `open_connection()` bật `PRAGMA foreign_keys = ON;`, `PRAGMA busy_timeout = 5000;`, và `PRAGMA journal_mode = WAL;` (trừ `:memory:`).

### Lược đồ 3 bảng & quan hệ 1:1

1. **`users`**:
   - `id` (`INTEGER PK AUTOINCREMENT`), `username` (`TEXT NOT NULL UNIQUE`, dài `3..50`), `password_hash` (`TEXT NOT NULL`), `role` (`'hr' | 'admin'`), `is_active` (`0 | 1`), `created_at`, `updated_at`.
2. **`candidates`**:
   - `id` (`INTEGER PK AUTOINCREMENT`), `candidate_code` (`TEXT NOT NULL COLLATE NOCASE UNIQUE`, `3..20` ký tự `[A-Za-z0-9_-]`), `display_name` (`TEXT NOT NULL`, `2..100` ký tự).
   - 6 cột số nguyên có `CHECK (typeof(...) = 'integer' AND ... BETWEEN ...)`: `education_level` (`1..4`), `experience_years` (`0..15`), `previous_companies` (`1..5`), `interview_score` (`0..100`), `skill_score` (`0..100`), `personality_score` (`0..100`).
   - `review_status` (`DEFAULT 'pending_review'`, chỉ nhận `'pending_review' | 'reviewed' | 'shortlisted' | 'rejected_manual'`), `notes` (`<= 1000` ký tự), `created_by` (`FK -> users(id) ON DELETE SET NULL`), `created_at`, `updated_at`.
3. **`predictions` (quan hệ 1:1 với `candidates`)**:
   - `id` (`INTEGER PK AUTOINCREMENT`), `candidate_id` (`INTEGER NOT NULL UNIQUE REFERENCES candidates(id) ON DELETE CASCADE`).
   - `predicted_label` (`0 | 1`), `label_text` (`'Not Hired' | 'Hired'`, có ràng buộc `CHECK` khớp đôi `0/'Not Hired'` và `1/'Hired'`), `model_version` (`'V1'`), `model_name`, `model_sha256`, `predicted_by` (`FK -> users(id) ON DELETE SET NULL`), `predicted_at`.
4. **Chỉ mục (4 indexes):** `idx_candidates_review_status`, `idx_candidates_created_at`, `idx_predictions_predicted_label`, `idx_predictions_predicted_at` (cộng thêm chỉ mục `UNIQUE` tự động trên `predictions.candidate_id`).
5. **Không có TRIGGER và không lưu `confidence_score` / `predict_proba`:** Mọi cập nhật HR qua `CandidateRepository.update_candidate_review()` chỉ cập nhật `candidates.review_status`, `candidates.notes`, `candidates.updated_at`; bảng `predictions` bất biến sau khi tạo.

---

## 5. Phân biệt Cấu trúc Repository Đầy đủ vs Gói Phát hành (Release)

| Thành phần | Repository đầy đủ | Gói phát hành (`release/DecisionTree_Recruitment/`) | Ghi chú |
|---|---|---|---|
| `app.py`, `config.py`, `ai_model.py`, `routes/`, `services/`, `database/*.py` | Có | **Có** | Lõi runtime bắt buộc |
| `templates/`, `static/{css,js,images}` | Có | **Có** | Giao diện & 4 biểu đồ PNG + favicon |
| `models/decision_tree_entropy_sk172.pkl`, `models/model_metadata.json` | Có | **Có** | Mô hình AI V1 đóng băng & metadata |
| `docs/web_design/database/schema.sql` | Có | **Có** | Bắt buộc tại runtime theo `SCHEMA_PATH` |
| `requirements.txt`, `.env.example`, `README.md`, `docs/final/*.md` | Có | **Có** | Cài đặt, cấu hình & tài liệu bàn giao |
| `models/{decision_tree_baseline,decision_tree_optimized,decision_tree_model,features}.pkl` | Có | **Không** | Hiện vật mô hình nghiên cứu cũ GĐ 04–08 |
| `data/`, `notebooks/`, `prototype/`, `reports/` | Có | **Không** | Dữ liệu huấn luyện, script nghiên cứu, prototype & báo cáo |
| `tests/`, `requirements-dev.txt`, `docs/web_design/database/test_schema.py`, `docs/web_implementation/` | Có | **Không** | Bộ kiểm thử tự động & tài liệu lịch sử |
| `.venv/`, `venv/`, `__pycache__/`, `.pytest_cache/`, `.git/`, `.env`, `*.db`, `*.log` | Ignored / cục bộ | **Tuyệt đối không** | Tránh rò rỉ môi trường máy phát triển hoặc bí mật |

---

## 6. Kiểm thử theo 2 chế độ: Full-Repository vs Release Smoke Checks

### A. Kiểm thử toàn diện trên Repository đầy đủ (Full-Repository Verification)

Yêu cầu môi trường đầy đủ kèm `requirements-dev.txt`, `tests/`, `notebooks/` và `docs/web_design/database/test_schema.py`:

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\venv\Scripts\python.exe -B -X utf8 docs\web_design\database\test_schema.py
node --check static/js/app.js
.\venv\Scripts\python.exe -m pytest -v tests --ignore=tests/browser_flask_test.py
.\venv\Scripts\python.exe -B notebooks/09_kiem_thu_mo_hinh.py
.\venv\Scripts\python.exe -B notebooks/12_kiem_thu_v2.py
.\venv\Scripts\python.exe -B -X utf8 tests\browser_flask_test.py
```

Kết quả chuẩn của nền Giai đoạn 14: `8/8` schema suites PASS, `node --check` exit `0`, `147/147` pytest PASS, `09` & `12` PASS, `19/19` Playwright Chrome E2E PASS.

### B. Kiểm tra nhanh vận hành trên Gói phát hành (Release-Package Runtime Smoke Checks)

Áp dụng khi cài đặt từ gói phát hành `release/DecisionTree_Recruitment/` (nơi `tests/`, `notebooks/`, `requirements-dev.txt` và `test_schema.py` không có mặt):

```powershell
# 1. Xác nhận nhất quán gói cài đặt
.\venv\Scripts\python.exe -m pip check

# 2. Kiểm tra SHA-256 của mô hình AI V1
Get-FileHash models\decision_tree_entropy_sk172.pkl -Algorithm SHA256

# 3. Khởi tạo DB & seed idempotent (nên dùng đường dẫn DB tạm/cục bộ)
.\venv\Scripts\python.exe -m flask --app app:create_app init-db
.\venv\Scripts\python.exe -m flask --app app:create_app seed-demo

# 4. Kiểm tra nạp production fail-fast & development
.\venv\Scripts\python.exe -c "from app import create_app; app = create_app('production'); print(app.extensions['ai_status'])"

# 5. Chạy server `.\venv\Scripts\python.exe app.py` và kiểm tra HTTP/trình duyệt:
#    /login -> /dashboard -> /candidates/new (tạo 1 hồ sơ) -> /result -> /detail -> /model-analysis
```
