# BÁO CÁO TỔNG KẾT TRIỂN KHAI GIAI ĐOẠN 11–12 — `DecisionTree_Recruitment`

> **Dự án:** `DecisionTree_Recruitment` — Hệ thống Web Demo Học thuật Dự đoán Nhãn Tuyển dụng (Dữ liệu Mô phỏng)  
> **Phạm vi báo cáo:** Hoàn thiện Backend Flask + SQLite, Bảo mật, Giao diện Jinja2 và Kiểm thử Giai đoạn 11–12 (**dừng trước Giai đoạn 13**)  
> **Trạng thái mô hình kế thừa:** `KEEP V1 · CONDITIONAL READY` (`models/decision_tree_entropy_sk172.pkl`)  
> **Kết luận tổng quát:** **`READY FOR PHASE 13 — STOP AFTER PHASES 11–12`**

---

## 1. Tổng quan & Mục tiêu Giai đoạn 11–12

Giai đoạn 11–12 chuyển hóa bộ thiết kế và prototype tĩnh offline từ Giai đoạn 07–10 (`docs/web_design/` và `prototype/web/`) thành ứng dụng web **Flask + SQLite + Jinja2** chạy cục bộ trên `127.0.0.1`, tuân thủ 100% hợp đồng gốc `docs/web_design/00_SHARED_CONTRACT.md` và `docs/web_implementation/00_IMPLEMENTATION_CONTRACT.md`.

Các mục tiêu cốt lõi đã hoàn thành:
- Xây dựng kiến trúc 5 lớp gọn (Presentation, Routing/Controller, Service, Data Access, AI Adapter) không dùng `localStorage` hay hàm mô phỏng JS.
- Thiết lập cơ sở dữ liệu SQLite chuẩn hóa (`users`, `candidates`, `predictions` 1:1) kèm giao dịch nguyên tử, chỉ mục, ràng buộc miền và lệnh CLI khởi tạo/seed idempotent.
- Áp dụng đầy đủ phòng vệ bảo mật (Werkzeug password hashing, session kiểm tra `is_active = 1` mỗi request, CSRF `hmac.compare_digest` xoay vòng khi login, strict `int64` validation, CSP nghiêm ngặt, anti-cache headers, error handlers sạch không lộ traceback).
- Chuyển đổi toàn bộ 7 trang chức năng và 6 trang lỗi sang Jinja2 SSR với Design System Indigo/Navy, hỗ trợ responsive (`1440×900` và `390×844`) và khả năng tiếp cận (accessibility).
- Chuẩn hóa giao diện dự đoán `services/ai_service.py` cho Giai đoạn 13 mà **không** nạp `.pkl` trong `Development`/`Production` và **không** chỉnh sửa bất kỳ tài sản AI/thiết kế nào bị đóng băng.

---

## 2. Phạm vi Thực hiện & Giới hạn Dừng trước Giai đoạn 13

Hệ thống triển khai trọn vẹn các chức năng nội bộ cho hai vai trò `hr` và `admin`:
- **Trong phạm vi GĐ 11–12:** Đăng nhập/đăng xuất (`/` , `/login`, `/logout`), Tổng quan Dashboard (`/dashboard`), Nhập hồ sơ 6 thuộc tính (`/candidates/new`), Trang kết quả mô phỏng (`/candidates/<id>/result`), Danh sách tìm kiếm/lọc/phân trang (`/candidates`), Chi tiết & xét duyệt độc lập của HR (`/candidates/<id>`, `/candidates/<id>/review`), Xóa theo quyền sở hữu/admin (`/candidates/<id>/delete`), và Phân tích minh bạch mô hình (`/model-analysis`).
- **Giới hạn dừng trước GĐ 13:** Chưa tích hợp nạp mô hình thật `models/decision_tree_entropy_sk172.pkl` qua `ai_model.load_model()` trong môi trường `Development` / `Production`. Yêu cầu `POST /candidates/new` ở `Development` trả về **HTTP 503** sạch và không ghi dữ liệu giả lập.
- **Ngoài phạm vi:** Không có cổng ứng viên tự đăng ký, không upload CV, không thu thập PII (`email`, `phone`, CCCD, địa chỉ), không tự động tuyển/loại ứng viên thật, không tính `% phù hợp` / `predict_proba()`.

---

## 3. Ngăn xếp Công nghệ & Môi trường Thực thi

| Thành phần | Công nghệ / Phiên bản xác minh | Ghi chú ràng buộc |
|---|---|---|
| **Python Runtime** | `3.12.10` (`C:\Python312\python.exe`) | Khớp `"python": "3.12.10"` trong `models/model_metadata.json` |
| **Web Framework** | Flask `3.1.3`, Werkzeug `3.1.3`, Jinja2 `3.1.6` | Server-side rendering, auto-escaping mặc định |
| **Cơ sở dữ liệu** | SQLite `3.49.1` (`sqlite3` chuẩn Python) | Bật `PRAGMA foreign_keys = ON`, `WAL`, `busy_timeout = 5000` |
| **Kiểm thử tự động** | `pytest 9.1.1`, `Playwright 1.64.1` | Kiểm thử đơn vị, tích hợp, đối kháng và trình duyệt thật |
| **Thư viện AI (Đóng băng)** | `scikit-learn==1.7.2`, `joblib==1.5.2`, `pandas==2.3.3`, `numpy==2.2.6`, `scipy==1.16.3`, `matplotlib==3.11.2` | `requirements.txt` giữ nguyên trạng 100% |

---

## 4. Kiến trúc Phân lớp & Cấu trúc Mã nguồn

Mã nguồn Giai đoạn 11–12 được tổ chức theo 5 lớp tách biệt trách nhiệm và phân quyền sở hữu tệp độc lập:
1. **Cấu hình & Khởi tạo (`config.py`, `app.py`):** Application Factory `create_app()`, cấu hình môi trường, request hooks, filters, context processor, error handlers.
2. **Routing / Controller (`routes/`):** `auth_routes.py`, `dashboard_routes.py`, `candidate_routes.py`, `analysis_routes.py`, `decorators.py`.
3. **Service Layer (`services/`):** `auth_service.py`, `validation_service.py`, `candidate_service.py`, `model_analysis_service.py`, `ai_service.py`.
4. **Data Access Layer (`database/`):** `db.py`, `repositories.py` (`UserRepository`, `CandidateRepository`, `DashboardRepository`), `seed.py`.
5. **Presentation Layer (`templates/`, `static/`):** `base.html`, `login.html`, `dashboard.html`, `candidates/{new,result,list,detail}.html`, `model_analysis.html`, `errors/{400,401,403,404,500,503}.html`, `static/css/{tokens,app}.css`, `static/js/app.js`, và 4 biểu đồ PNG + `favicon.svg`.

---

## 5. Cấu hình Môi trường, Bí mật & Cô lập Kiểm thử (`config.py`, `app.py`)

`config.py` định nghĩa `Config`, `DevelopmentConfig`, `TestingConfig`, `ProductionConfig` và `CONFIG_MAP`:
- **Debugger tắt mặc định:** `DEBUG = False` ở mọi lớp cấu hình; `app.py` `__main__` chỉ bind `host="127.0.0.1"`, `debug=False`.
- **Quản lý `SECRET_KEY` an toàn (không có chuỗi tĩnh fallback):**
  - `ProductionConfig.resolve_secret_key()`: bắt buộc `os.environ.get("SECRET_KEY")` có độ dài `>= 32` ký tự, ném `RuntimeError` ngay lập tức (fail-fast) nếu thiếu hoặc quá ngắn.
  - `DevelopmentConfig.resolve_secret_key()`: đọc `SECRET_KEY` từ môi trường; nếu thiếu hoặc `< 32` ký tự, sinh khóa tạm trong RAM bằng `secrets.token_hex(32)` và ghi `logger.warning(...)`.
  - `TestingConfig.resolve_secret_key()`: sử dụng `TEST_SECRET_KEY` hoặc `secrets.token_hex(32)`.
- **Cô lập DB kiểm thử & Guard inject predictor:**
  - Khi `TESTING=True`, `create_app()` kiểm tra `DATABASE_PATH` trước khi gọi `Path(...).resolve()`, từ chối `""`, `":memory:"`, `"file::memory:"`, `mode=memory`, và từ chối đường dẫn trùng `DEFAULT_RUNTIME_DB_PATH` (`database/recruitment_demo.db`).
  - Tham số `predictor` (hoặc `test_config["PREDICTOR"]`) chỉ được chấp nhận khi `TESTING=True` cùng DB tệp tạm hợp lệ; mọi trường hợp khác đều ném `RuntimeError`.
  - Khởi động `create_app()` không bao giờ xóa, drop hay reset dữ liệu DB hiện có.

---

## 6. Thiết kế & Vận hành Cơ sở dữ liệu SQLite (`database/`)

Tầng dữ liệu tuân thủ `docs/web_design/database/schema.sql`:
- **Kết nối (`database/db.py`):** `open_connection()` mở `sqlite3.connect(db_path, detect_types=0)`, gán `row_factory = sqlite3.Row`, thực thi `PRAGMA foreign_keys = ON;`, `PRAGMA busy_timeout = 5000;`, `PRAGMA journal_mode = WAL;` (cho DB tệp) và đăng ký hàm Unicode `py_lower`. `get_db()` tái sử dụng `g.db` trong suốt request và `close_db()` đóng tại `teardown_appcontext`.
- **Truy vấn tham số hóa 100% (`database/repositories.py`):** Toàn bộ `SELECT`/`INSERT`/`UPDATE`/`DELETE` dùng placeholder `?`. Tìm kiếm chuỗi con thoát ký tự wildcard `\`, `%`, `_` qua `escape_like_pattern()` và `ESCAPE '\'`.
- **Quan hệ `1:1` & Giao dịch nguyên tử:** `create_candidate_with_prediction()` ghi `candidates` (`review_status = 'pending_review'`) và `predictions` trong cùng một khối `with conn:`; lỗi ở bất kỳ bước nào đều rollback toàn bộ, đảm bảo 0 hồ sơ mồ côi.
- **Cập nhật tường minh `updated_at`:** Mọi câu `UPDATE` trên `users` và `candidates` đều gán tường minh `updated_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now')`. Không có trigger tự động thay đổi `review_status` theo `predicted_label`.

---

## 7. Hợp đồng Dữ liệu Hạt giống & Khởi tạo CLI (`database/seed.py`)

`database/seed.py` cung cấp `seed_demo_data(conn, hr_password, admin_password)` và hai lệnh CLI:
- `flask init-db`: khởi tạo bảng/chỉ mục từ `schema.sql` một cách an toàn (không drop bảng cũ).
- `flask seed-demo` (và `python -m database.seed`): đọc `DEMO_HR_PASSWORD` / `DEMO_ADMIN_PASSWORD` từ biến môi trường (hoặc cờ `--hr-password` / `--admin-password` / prompt ẩn ký tự khi có TTY; từ chối mật khẩu rỗng), băm mật khẩu qua `werkzeug.security.generate_password_hash()` và chèn idempotent:
  - 2 tài khoản: `hr_demo` (`role='hr'`, `is_active=1`) và `admin_demo` (`role='admin'`, `is_active=1`).
  - 10 hồ sơ mô phỏng chuẩn (`UV-0001`..`UV-0010`) khớp 100% nhãn V1 và quyền sở hữu (`UV-0005`, `UV-0008`, `UV-0010` thuộc `admin_demo`; 7 hồ sơ còn lại thuộc `hr_demo`).
- Chạy `seed_demo_data()` lần thứ hai trả về `0` bản ghi tạo mới, không ghi đè dữ liệu đã tồn tại. Không có giao diện web reset CSDL ở môi trường chạy thật.

---

## 8. Lớp Dịch vụ Nghiệp vụ (`services/`)

- `services/auth_service.py`: `authenticate_user()` kiểm tra chuỗi `username.strip()` (`3..50`), `password` (`1..128`), `check_password_hash()` và `is_active == 1`, ném `AuthError` chung không phân biệt sai mật khẩu/thiếu user/bị khóa; `get_active_user_by_id()` kiểm tra `user_id` nằm trong `[1, 9223372036854775807]` trước khi truy vấn DB.
- `services/candidate_service.py`: điều phối `create_and_predict_candidate` (kiểm tra trùng mã -> gọi AI -> lưu nguyên tử), `get_dashboard_summary`, `list_candidates`, `get_candidate_detail`, `build_features_display` (trả `"Mã 1"`..`"Mã 4"` cho `EducationLevel`), `can_user_delete`, `update_candidate_review`, `delete_candidate` kèm bảo vệ biên ID SQLite `int64` (`NotFoundError`).
- `services/model_analysis_service.py`: cung cấp `get_model_analysis_data()` chỉ đọc từ `ai_model.META` và số liệu xác minh của `00_SHARED_CONTRACT.md` §2.

---

## 9. Định tuyến Flask, PRG & Giao diện Ngữ cảnh (`routes/`)

Toàn bộ 11 endpoint chuẩn khớp bảng phân công:
- `auth.index` (`GET /`), `auth.login` (`GET/POST /login`), `auth.logout` (`POST /logout`)
- `dashboard.index` (`GET /dashboard`)
- `candidates.new_candidate` (`GET/POST /candidates/new`), `candidates.candidate_result` (`GET /candidates/<int:candidate_id>/result`), `candidates.list_candidates` (`GET /candidates`), `candidates.candidate_detail` (`GET /candidates/<int:candidate_id>`), `candidates.review_candidate` (`POST /candidates/<int:candidate_id>/review`), `candidates.delete_candidate` (`POST /candidates/<int:candidate_id>/delete`)
- `analysis.model_analysis` (`GET /model-analysis`)

Mọi route `POST` thành công đều thực hiện redirect `302` theo mẫu **PRG (Post-Redirect-Get)** và flash message chuẩn hóa trong đúng 4 category (`success`, `info`, `warning`, `danger`). Các route chi tiết/kết quả/review/delete kiểm tra biên ID SQLite (`_ensure_valid_candidate_id` → `404`).

---

## 10. Xác thực, Phân quyền & Bảo vệ CSRF

- **Phiên & Kiểm tra `is_active` liên tục:** Hook `before_request` bỏ qua `/static`, nạp lại user theo `session["user_id"]`; nếu user bị xóa hoặc `is_active != 1`, lập tức gọi `session.clear()` và đặt `g.current_user = None`.
- **Phân quyền (RBAC + Ownership):**
  - `hr` và `admin` đều xem được Dashboard, Danh sách, Chi tiết, Phân tích mô hình, tạo hồ sơ và cập nhật xét duyệt HR (`review_status`, `notes`).
  - Chỉ `admin` hoặc `hr` là người tạo hồ sơ (`created_by == current_user["id"]`) được phép xóa (`POST /candidates/<id>/delete`); vi phạm trả `403 Forbidden`.
  - Không vai trò nào được sửa 6 thuộc tính đầu vào hoặc nhãn AI đã lưu.
- **CSRF Thống nhất (`routes/decorators.py`):**
  - `get_csrf_token()` (Jinja global `csrf_token()`) tạo token ngẫu nhiên `secrets.token_urlsafe(32)` chỉ khi render.
  - `validate_csrf_token()` yêu cầu đúng 1 trường `csrf_token` ASCII khác rỗng và so khớp bằng `hmac.compare_digest()`.
  - `POST /login` kiểm tra CSRF trước tiên (`403`), xoay vòng phiên và cấp `_csrf_token` mới khi đăng nhập thành công; các route bảo vệ chạy `@login_required` (`302 -> /login`) trước `@csrf_required` (`403`).

---

## 11. Kiểm tra Hợp lệ Đầu vào Nghiêm ngặt (`validation_service.py`)

- **Kiểm tra tập khóa (`validate_allowed_keys`):** Từ chối trường gửi lặp (`len(getlist(k)) > 1`) và tham số ngoài hợp đồng (`unexpected_fields=True` → `400`).
- **Số nguyên nghiêm ngặt (`parse_strict_int`):** Chỉ nhận `str`, loại bỏ NUL, trim, bắt buộc khớp `re.fullmatch(r"[0-9]+", s, re.ASCII)` với độ dài `<= 20`, kiểm tra miền `[lo, hi]` theo `ai_model.META["observed_ranges"]` và biên `int64` — chặn triệt để số âm, dấu `+`, số thực (`1.5`), ký pháp khoa học (`1e2`, `1e100`), `NaN`, `Infinity`, chữ cái và số ngoài ASCII.
- **Trường văn bản & Enum:**
  - `candidate_code`: khớp `[A-Za-z0-9_-]{3,20}` (ASCII), duy nhất `COLLATE NOCASE`.
  - `display_name`: dài `2..100` ký tự (tên giả lập phi PII).
  - `notes`: tùy chọn, dài `<= 1000` ký tự.
  - `review_status`: thuộc `{"pending_review", "reviewed", "shortlisted", "rejected_manual"}`.
  - Bộ lọc `GET /candidates`: kiểm tra chặt `q` (`<= 100`), `predicted_label` (`""`, `"0"`, `"1"`), `review_status`, `page` (`1..100000`).

---

## 12. Bảo mật Web, Security Headers & Xử lý Lỗi (`400/401/403/404/500/503`)

- **Security & Cache Headers (`after_request`):**
  - `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: same-origin`
  - `Content-Security-Policy: default-src 'self'; img-src 'self'; style-src 'self'; script-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'`
  - Mọi phản hồi không phải `/static` gắn `Cache-Control: no-store, no-cache, must-revalidate, private`, `Pragma: no-cache`, `Expires: 0` (ngăn trình duyệt hiển thị lại trang bảo vệ khi nhấn Back sau logout).
- **Cookie phiên:** `SESSION_COOKIE_HTTPONLY = True`, `SESSION_COOKIE_SAMESITE = "Lax"`, `SESSION_COOKIE_SECURE` bật theo env (`1` mặc định ở Production), `PERMANENT_SESSION_LIFETIME = 8 giờ`.
- **Log Sanitization:** Tên đăng nhập thất bại được lọc ký tự điều khiển (`\r`, `\n`, `\t`, `\x00`) trước khi ghi log cảnh báo để chống log injection.
- **Trang lỗi sạch:** Các handler `400`, `401`, `403`, `404`, `500`, `503` render template tiếng Việt thân thiện, không lộ traceback hay đường dẫn nội bộ; handler `500` rollback giao dịch DB nếu `in_transaction`.

---

## 13. Giao diện Tích hợp AI Giai đoạn 13 (`ai_service.py`): Development 503 vs Testing Injection

`services/ai_service.py` cung cấp giao diện chuẩn sẵn sàng cho Giai đoạn 13:
- `build_feature_frame()` tạo `pandas.DataFrame` 1 dòng đúng thứ tự 6 cột `ai_model.META["features"]` kiểu `int64` và gọi `ai_model.validate(frame)` (không bao giờ truyền `candidate_code`, `display_name`, `notes`, `Age`, `Gender`, `DistanceFromCompany`, `RecruitmentStrategy`).
- `predict_candidate(predictor, features_dict)`:
  - Nếu `predictor is None` (`DevelopmentConfig` / `ProductionConfig` ở GĐ 11–12): ném `PredictorUnavailableError` → `POST /candidates/new` trả **HTTP 503** (`errors/503.html`), **0 bản ghi** được ghi vào SQLite.
  - Nếu `predictor` lỗi thực thi: ném `PredictionInferenceError` → **HTTP 500**, **0 bản ghi** được ghi.
  - Nếu đầu ra không phải `list` độ dài `1` thuộc `{"Not Hired", "Hired"}`: ném `PredictionContractError` → **HTTP 500**, **0 bản ghi** được ghi.
  - Ánh xạ `"Not Hired" -> 0`, `"Hired" -> 1` và gắn metadata cố định của V1 (`model_version="V1"`, `model_name="decision_tree_entropy_sk172.pkl"`, `model_sha256`).
- Ở Giai đoạn 13, chỉ cần nạp singleton `ai_model.load_model()` và truyền `lambda frame: ai_model.predict(model, frame)` vào `app.extensions["ai_predictor"]` khi khởi động mà không phải thay đổi logic routes hay services.

---

## 14. Giao diện Jinja2, CSS Tokens & Vanilla JS (`templates/`, `static/`)

Toàn bộ giao diện prototype tĩnh được chuyển đổi sang Jinja2 SSR hoàn chỉnh:
- `templates/base.html`: khung ứng dụng gồm `.skip-link`, `#appSidebar`, `#mobileMenuBtn`, `#sidebarCloseBtn`, `#sidebarBackdrop`, topbar, flash banners, `#confirmModal` (gắn `#confirmDeleteForm` gửi `POST` thật kèm `csrf_token`) và footer học thuật.
- 7 trang chức năng (`login.html`, `dashboard.html`, `candidates/new.html`, `candidates/result.html`, `candidates/list.html`, `candidates/detail.html`, `model_analysis.html`) và 6 trang lỗi (`errors/400.html`..`503.html`) sử dụng `url_for()` nhất quán.
- `templates/candidates/new.html` hiển thị `#aiUnavailableBanner` khi `not ai_available`.
- `templates/candidates/result.html` hiển thị nhãn mô phỏng (`0` / `1`), 6 thẻ đầu vào (`EducationLevel` là `"Mã 1"`..`"Mã 4"`), tuyên bố học thuật và **tuyệt đối không có** `% phù hợp`.
- `static/css/tokens.css` & `static/css/app.css`: giữ nguyên bảng màu Enterprise Light Theme (Indigo `#3730A3` / Navy `#0F172A`), thanh tiến độ có độ rộng định nghĩa qua CSS classes (không dùng `style=""` inline).
- `static/js/app.js`: chỉ xử lý UX thuần túy (client-side validation bổ trợ trên blur/submit, focus trap trong mobile drawer & `#confirmModal`, `Escape` đóng & trả focus, `pageshow` reload khi `event.persisted` sau logout). Đã loại bỏ 100% `DTProtoData`, `localStorage`, `simulateUiFlowPrediction` và nút tự điền demo password.

---

## 15. Khả năng Tiếp cận (A11y), Responsive & Tuân thủ CSP

- **CSP 100% sạch:** Không có inline `<script>`, không có thuộc tính `style="..."`, không có `on*=`, không có `eval()`, không dùng Jinja filter `|safe` lên dữ liệu người dùng nhập; tự động escape chống XSS đã được kiểm chứng với payload `<script>...`.
- **Accessibility:** Mỗi trang có đúng 1 thẻ `<h1>`, mọi input có `<label for=...>`, lỗi hiển thị qua `[aria-invalid="true"]` + `aria-describedby` + `#formErrorSummary` (`role="alert"`), điều hướng bàn phím đầy đủ (`skip-link`, focus ring `:focus-visible`, quản lý `inert` trên mobile drawer `<= 900px`, `Escape` đóng modal/drawer và trả focus).
- **Responsive:** Bố cục thích ứng mượt ở cả Desktop (`1440×900`) và Mobile (`390×844`) với `0` tràn ngang trang (`scrollWidth <= innerWidth`), bảng cuộn cục bộ trong `.table-responsive`.

---

## 16. Minh bạch Mô hình AI & Tách biệt Học thuật (`/model-analysis`)

Trang `/model-analysis` render dữ liệu chỉ đọc từ `model_analysis_service.get_model_analysis_data()`:
- Công bố rõ quyết định `KEEP V1 · CONDITIONAL READY`, tham số `DecisionTreeClassifier(criterion="entropy", max_depth=7, min_samples_leaf=5, class_weight="balanced", splitter="best", random_state=42)` với `72` nút lá.
- Tách biệt rõ hai bối cảnh đánh giá trong bảng so sánh:
  - **V1 — Test lịch sử (300 mẫu):** Accuracy `68,00%`, Precision/Recall/F1 Hired `48,39%`, Balanced Acc `62,60%`, `TN=159, FP=48, FN=48, TP=45`.
  - **V1 — 5-Fold Outer CV (1.200 mẫu Train):** Accuracy `64,83%`, Precision `45,26%`, Recall `60,77%`, F1 Hired `51,76% ± 3,34%`, Balanced Acc `63,72%`, `TN=552, FP=276, FN=146, TP=226`.
  - Kèm các dòng đối chứng `V2 — 5-Fold Outer CV` (`49,79% ± 5,19%`), `V2 Post7` (sâu 3, 6 lá), `Dummy đa số` (`F1 0,00%`), `Baseline Entropy không giới hạn` (sâu 21, 269 lá).
- Ghi chú tường minh đối chứng `FS08` (`F1 82,71%`) có sử dụng `RecruitmentStrategy`, không phải hiệu năng của mô hình web 6 trường.
- Hiển thị 6 thanh Feature Importance (`SkillScore 26,38%` → `PreviousCompanies 4,85%`) và 4 biểu đồ PNG nội bộ (`ty_le_nhan.png`, `muc_do_quan_trong.png`, `learning_curve.png`, `cay_quyet_dinh.png` kèm chú thích cây vẽ đến độ sâu 3 của cây đầy đủ sâu 7).

---

## 17. Bằng chứng Tuân thủ Đóng băng AI & Thiết kế (AI Freeze & Design Freeze)

Kiểm tra trực tiếp hàm băm SHA-256 tại thời điểm nghiệm thu xác nhận toàn bộ tệp đóng băng giữ nguyên từng byte:

| Tệp đóng băng | SHA-256 xác minh thực tế | Trạng thái |
|---|---|---|
| `models/decision_tree_entropy_sk172.pkl` | `a5ca4e3107223c05f02075975abad4991ece4559195b67cc3076249be191490f` | Khớp 100% |
| `models/model_metadata.json` | `eeb5bcfb127174a0af526fe0b66ddcc04d403ff532e8cd2f3ca5f94ddc779267` | Khớp 100% |
| `ai_model.py` | `7f8a28ce0e3d97ac1cf2fb2e9ebafe4cd306f59d6bd2849dd41b0067c2f63d18` | Khớp 100% |
| `data/raw/recruitment_data.csv` | `282faa349f5e6a817c347209502be41212d2eb2b4985bfd5c45ce3308221f68a` | Khớp 100% |
| `static/images/cay_quyet_dinh.png` | `5cc350f55407f9270ebc67ea0f1f12e9835f87b8a33980d6f5b09ea1dcedd531` | Khớp 100% |
| `static/images/muc_do_quan_trong.png` | `b300953ff4f4d592ae246dd301ae4255d12692fb6728f983c5c1998ce2e1777d` | Khớp 100% |
| `requirements.txt` | `940047df002db1d09694f2762a3497b52384da64ed9f2a7ff03449b18b5a5b0f` | Không sửa đổi |

Ngoài ra, `prototype/web/`, `data/processed/`, `notebooks/`, `reports/`, `docs/web_design/` không bị chỉnh sửa; không có tệp nào chứa mật khẩu demo hardcoded hoặc `SECRET_KEY` fallback tĩnh.

---

## 18. Kết quả Kiểm thử Tự động (Schema, Pytest & Challenger Regression)

1. **Bộ kiểm thử Schema kế thừa (`docs/web_design/database/test_schema.py`):**
   - Lệnh: `C:\Python312\python.exe -B -X utf8 docs\web_design\database\test_schema.py`
   - Kết quả: **`8/8` suite PASS** (Schema objects/indexes/zero triggers/non-PII, Seed counts & frozen V1 labels, CRUD transactions/CASCADE/SET NULL, Negative constraints, Dashboard KPI & filter/LIKE, Atomic seed, Rollback & no orphans, SQLite affinity & uniqueness).
2. **Bộ kiểm thử Backend, Database, Security & Challenger (`pytest`):**
   - Lệnh: `C:\Python312\python.exe -m pytest -v tests --ignore=tests/browser_flask_test.py`
   - Kết quả sau sửa lỗi Gate 2 (`int64` ID boundary guard & log sanitization): **`103 passed`** (`69` bài kiểm thử core/integration trên `test_database.py`, `test_auth_and_csrf.py`, `test_validation_and_ai.py`, `test_candidates_and_routes.py`, `test_security_and_config.py` + `34` bài kiểm thử hồi quy đối kháng trong `test_challenger_probes.py`).
   - Toàn bộ các trường hợp biên đã được xác minh: tràn số nguyên SQLite `>= 2**63` trả `404` sạch thay vì `500`, chặn log injection `\r\n\x00`, rollback giao dịch khi lỗi AI/DB, `DevelopmentConfig` trả `503` với `0` bản ghi giả lập.

---

## 19. Kết quả Kiểm thử Trình duyệt E2E & Kiểm toán Giao diện (Playwright)

- **Kịch bản:** `C:\Python312\python.exe -B -X utf8 tests\browser_flask_test.py` (chạy trên máy chủ localhost `127.0.0.1` cổng động và dừng máy chủ sạch trong `try ... finally`).
- **Kết quả:** **`18/18` luồng người dùng PASS** trên cả Desktop (`1440×900`) và Mobile (`390×844`):
  1. Điều hướng `/` (chưa login -> `/login`, đã login -> `/dashboard`).
  2. Chặn truy cập chưa xác thực trên các route bảo vệ (`302 -> /login`).
  3. Đăng nhập sai thông tin -> HTTP `401` + `#loginErrorBox`.
  4. Đăng nhập `hr_demo` thành công -> `/dashboard` (`10/5/5/3`, 6 thanh phân bố).
  5. Điều hướng bàn phím `skip-link`, mở/đóng mobile drawer, `Tab` trap, `Escape` khôi phục focus.
  6. Validation client & server trên `/candidates/new` (`NaN`, `Infinity`, `-1`, `1.5`, `101`, `1e2`, `1e100`, trùng mã `uv-0001` không phân biệt hoa thường -> HTTP `400`, `[aria-invalid="true"]`, `#formErrorSummary`).
  7. Tạo hồ sơ mới với test predictor trên DB tạm -> PRG `302 -> /candidates/<id>/result` (payload XSS tự escape, 6 thẻ thuộc tính, 0 `% phù hợp`).
  8. Chuyển sang chi tiết `/candidates/<id>` & cập nhật xét duyệt HR độc lập (`predicted_label` giữ nguyên sau reload).
  9. Phân trang danh sách (`6` dòng trang 1, `5` dòng trang 2) và cuộn `.table-responsive` trên mobile.
  10. Lọc kết hợp tìm kiếm + nhãn + trạng thái + đặt lại lọc.
  11. Hủy modal xóa bằng `Escape` giữ nguyên bản ghi.
  12. `hr_demo` xóa hồ sơ do mình tạo qua `#confirmModal` (`POST` + CSRF).
  13. `hr_demo` không thể xóa hồ sơ của `admin_demo` (`UV-0010`), vẫn cập nhật được review HR.
  14. Trang `/model-analysis` (4 ảnh PNG tải thành công, 6 thanh importance, `48,39%`, `51,76%`, `FS08`, `82,71%`, ghi chú độ sâu 3).
  15. Xử lý `404` với ID không tồn tại (`/candidates/999999`, `/candidates/999999/result`).
  16. `POST /logout` + Back trình duyệt (`Cache-Control: no-store` + `pageshow` -> về `/login`).
  17. `admin_demo` đăng nhập và xóa hồ sơ `UV-0001` của HR qua `#confirmModal`.
  18. Môi trường `Development` (chưa tích hợp AI): `GET /candidates/new` hiển thị `#aiUnavailableBanner` và `POST /candidates/new` trả HTTP `503` với `0` bản ghi giả tạo.
- **Kiểm toán trực quan:** Hoàn tất qua 2 vòng rà soát UI (`23` ảnh chụp màn hình trong `docs/web_implementation/ui_audit/screenshots/`), `0` lỗi console/pageerror/requestfailed, `0` request ra ngoài `127.0.0.1`, `0` tràn ngang (`scrollWidth <= innerWidth`), `h1 == 1`, `0` trùng ID, `0` input thiếu label. Báo cáo chi tiết lưu tại `docs/web_implementation/ui_audit/BROWSER_TEST_REPORT.md`.

---

## 20. Đánh giá Thành phần (/10) & Đối chiếu 21 Điều kiện Hoàn thành Giai đoạn 11–12

### 20.1. Bảng Chấm điểm Thành phần (/10)

| Thành phần đánh giá | Điểm (/10) | Cơ sở đánh giá |
|---|---:|---|
| **1. Backend & Bảo mật (`config.py`, `app.py`, `routes/`, `services/`)** | **9,6 / 10** | Kiến trúc phân lớp sạch, guard ordering chuẩn, fail-fast `SECRET_KEY`, CSRF `hmac`, strict `int64` + sửa triệt để biên ID `>= 2^63` và log sanitization. |
| **2. Cơ sở dữ liệu & Giao dịch (`database/`)** | **9,7 / 10** | `8/8` `test_schema.py` PASS, `PRAGMA foreign_keys = ON`, WAL, `py_lower`, atomic transaction `candidates + predictions`, seed idempotent không chứa mật khẩu tĩnh. |
| **3. Giao diện Jinja2 & Khả năng Tiếp cận (`templates/`, `static/`)** | **9,5 / 10** | Trung thực với prototype Indigo/Navy, 100% CSP sạch, không `localStorage`/mock JS, A11y đầy đủ (skip-link, focus trap, Escape, responsive 0 tràn ngang). |
| **4. Kiểm thử Tự động & Trình duyệt E2E (`tests/`)** | **9,8 / 10** | `103/103` pytest PASS (gồm `34` challenger probes) + `18/18` Playwright E2E flows PASS trên Desktop & Mobile với 23 ảnh chụp kiểm chứng. |
| **5. Tuân thủ Đóng băng & Hợp đồng (`AI Freeze`, `Design Freeze`, Docs)** | **10,0 / 10** | 100% checksum SHA-256 nguyên vẹn, dừng đúng trước GĐ 13 (`Development` trả `503`), đầy đủ `00_IMPLEMENTATION_CONTRACT.md`, `README.md`, `.env.example`, `.gitignore`. |
| **Tổng điểm Trung bình Trọng số** | **9,7 / 10** | Đạt chuẩn xuất sắc để chuyển giao sang Giai đoạn 13. |

### 20.2. Đối chiếu 21 Điều kiện Hoàn thành Giai đoạn 11–12

1. [x] Giữ nguyên vẹn `models/decision_tree_entropy_sk172.pkl` (`a5ca4e31...`), `models/model_metadata.json`, `ai_model.py`, `data/`, `notebooks/`, `reports/`, `requirements.txt`.
2. [x] Giữ nguyên vẹn `docs/web_design/`, `prototype/web/`, `cay_quyet_dinh.png`, `muc_do_quan_trong.png`.
3. [x] Khởi tạo đầy đủ cấu trúc Flask + SQLite (`app.py`, `config.py`, `routes/`, `services/`, `database/`, `templates/`, `static/`, `tests/`).
4. [x] Không nạp `.pkl` qua `ai_model.load_model()` trong `Development`/`Production`; dừng đúng trước GĐ 13.
5. [x] `DevelopmentConfig` hiển thị `#aiUnavailableBanner` ở `GET /candidates/new` và trả HTTP `503` ở `POST /candidates/new` với `0` bản ghi giả tạo.
6. [x] `TestingConfig` bắt buộc DB tệp tạm (cấm `:memory:` và `DEFAULT_RUNTIME_DB_PATH`) và hỗ trợ inject `predictor` để kiểm thử.
7. [x] Đầy đủ 11 endpoint chuẩn với PRG trên mọi `POST` và không thay đổi trạng thái trên `GET`.
8. [x] Xác thực Werkzeug hash + session cookie (`HttpOnly`, `SameSite=Lax`, `Secure` theo env) + kiểm tra `users.is_active = 1` mỗi request.
9. [x] Lỗi đăng nhập `401` không tiết lộ tài khoản, giữ `username_value` đã trim, xóa trống mật khẩu, lọc ký tự điều khiển trong log.
10. [x] Bảo vệ CSRF thống nhất (`_csrf_token`, `csrf_token()`, `hmac.compare_digest`, xoay vòng khi login) trên tất cả 5 `POST` route.
11. [x] Phân quyền HR/Admin đúng chuẩn (`hr` chỉ xóa hồ sơ mình tạo, `admin` xóa mọi hồ sơ kể cả `created_by IS NULL`, không vai trò nào sửa 6 features/nhãn AI).
12. [x] Kiểm tra hợp lệ phía server nghiêm ngặt (`[0-9]+` ASCII, `int64`, miền `ai_model.META`, từ chối lặp khóa/ngoài hợp đồng/`NaN`/`Infinity`/float/âm).
13. [x] Không thu thập PII và không truyền `candidate_code`/`display_name`/`notes`/4 cột bị loại vào giao diện dự đoán.
14. [x] `EducationLevel` giữ nguyên nhãn `"Mã 1"`..`"Mã 4"`, tuyệt đối không hiển thị `% phù hợp` hay `predict_proba()`.
15. [x] Giao dịch nguyên tử `candidates` + `predictions` rollback sạch khi lỗi; `review_status` độc lập hoàn toàn với `predicted_label`.
16. [x] Lệnh CLI `flask init-db` và `flask seed-demo` idempotent dùng biến môi trường (không hardcode mật khẩu demo hay `SECRET_KEY` tĩnh).
17. [x] Đầy đủ security headers (CSP nghiêm ngặt, `nosniff`, `DENY`, `same-origin`, `Cache-Control: no-store`) và 6 trang lỗi sạch (`400`, `401`, `403`, `404`, `500`, `503`) có guard biên `int64` ID.
18. [x] Trang `/model-analysis` tách bạch Historical Test (`300`) vs 5-Fold Outer CV (`1.200`), ghi chú `FS08` (`82,71%`) và 4 biểu đồ PNG.
19. [x] Đạt `8/8` `test_schema.py` và `103/103` `pytest` (bao gồm `34` challenger probes).
20. [x] Đạt `18/18` luồng Playwright E2E trên Desktop `1440×900` và Mobile `390×844`, `0` lỗi JS/CSS/A11y/tràn ngang.
21. [x] Hoàn thiện bộ tài liệu bàn giao (`00_IMPLEMENTATION_CONTRACT.md`, `BAO_CAO_GIAI_DOAN_11_12.md`, `README.md`, `.gitignore`, `.env.example`).

---

## 21. Kết luận Mức độ Sẵn sàng Giai đoạn 13 (Phase 13 Readiness Conclusion)

**Kết luận: `READY FOR PHASE 13 — STOP AFTER PHASES 11–12`**

Toàn bộ hạ tầng Flask, cơ sở dữ liệu SQLite, lớp kiểm tra hợp lệ, bảo mật phiên/CSRF/RBAC, giao diện Jinja2 SSR và bộ kiểm thử tự động đã được xây dựng và nghiệm thu đầy đủ trong phạm vi Giai đoạn 11–12. Khi bước sang Giai đoạn 13, chỉ cần kích hoạt nạp mô hình `ai_model.load_model()` một lần khi khởi động trong `create_app()` cho `DevelopmentConfig`/`ProductionConfig` và nối vào `app.extensions["ai_predictor"]` thông qua hợp đồng sẵn có của `services/ai_service.py`, bảo toàn tuyệt đối toàn bộ mã nguồn và kiểm thử đã xác minh.
