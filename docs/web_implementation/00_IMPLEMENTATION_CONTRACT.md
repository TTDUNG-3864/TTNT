# HỢP ĐỒNG TRIỂN KHAI KỸ THUẬT — GIAI ĐOẠN 11–12 (`00_IMPLEMENTATION_CONTRACT.md`)

> **Dự án:** `DecisionTree_Recruitment` — Ứng dụng Web Flask + SQLite + Jinja2 (Demo Học thuật)  
> **Phạm vi:** Giai đoạn 11–12 (Backend, Database, Bảo mật & Giao diện Jinja2; **dừng trước Giai đoạn 13**)  
> **Tài liệu nguồn chuẩn:** `docs/web_design/00_SHARED_CONTRACT.md`, `02_SYSTEM_ARCHITECTURE.md`, `03_DATABASE_DESIGN.md`, `04_UI_UX_DESIGN.md`, `ai_model.py`, `models/model_metadata.json`  
> **Môi trường thực thi:** Python `3.12.10` (`C:\Python312\python.exe`), Flask `3.1.3`, Werkzeug `3.1.3`, Jinja2 `3.1.6`, SQLite `3.49.1`

---

## 1. Danh sách Blueprint & Tên Endpoint (`url_for()`)

Ứng dụng khởi tạo qua Application Factory `create_app()` trong `app.py` và đăng ký 4 Blueprint từ `routes/`:

| Blueprint (`routes/`) | Endpoint chuẩn (`url_for`) | Đường dẫn URL | Phương thức | Bảo vệ truy cập |
|---|---|---|---|---|
| `auth` (`auth_bp`) | `auth.index` | `/` | `GET` | Công khai (tự kiểm tra phiên) |
| `auth` (`auth_bp`) | `auth.login` | `/login` | `GET`, `POST` | Công khai (`POST` kiểm tra CSRF trước) |
| `auth` (`auth_bp`) | `auth.logout` | `/logout` | `POST` | `@login_required` + `@csrf_required` |
| `dashboard` (`dashboard_bp`) | `dashboard.index` | `/dashboard` | `GET` | `@login_required` |
| `candidates` (`candidates_bp`) | `candidates.new_candidate` | `/candidates/new` | `GET`, `POST` | `@login_required` (`POST` + `@csrf_required`) |
| `candidates` (`candidates_bp`) | `candidates.candidate_result` | `/candidates/<int:candidate_id>/result` | `GET` | `@login_required` |
| `candidates` (`candidates_bp`) | `candidates.list_candidates` | `/candidates` | `GET` | `@login_required` |
| `candidates` (`candidates_bp`) | `candidates.candidate_detail` | `/candidates/<int:candidate_id>` | `GET` | `@login_required` |
| `candidates` (`candidates_bp`) | `candidates.review_candidate` | `/candidates/<int:candidate_id>/review` | `POST` | `@login_required` + `@csrf_required` |
| `candidates` (`candidates_bp`) | `candidates.delete_candidate` | `/candidates/<int:candidate_id>/delete` | `POST` | `@login_required` + `@csrf_required` + Admin/Owner |
| `analysis` (`analysis_bp`) | `analysis.model_analysis` | `/model-analysis` | `GET` | `@login_required` |

Mọi route `POST` thành công đều áp dụng mẫu **PRG (Post-Redirect-Get)**; mọi route `GET` tuyệt đối không làm thay đổi trạng thái dữ liệu.

---

## 2. Giao diện Lớp Dịch vụ (`services/`) & Kho dữ liệu (`database/repositories.py`)

### 2.1. Lớp Dịch vụ (`services/`)

1. **`services/auth_service.py`**
   - `AuthError`: ngoại lệ xác thực không tiết lộ thông tin tồn tại tài khoản (`401`).
   - `authenticate_user(conn, username, password) -> dict`: trim `username`, kiểm tra độ dài `3..50`, `password` `1..128`, đối chiếu `werkzeug.security.check_password_hash` và `is_active == 1`.
   - `get_active_user_by_id(conn, user_id) -> dict | None`: trả về user dict khi và chỉ khi tồn tại và `is_active == 1`.

2. **`services/validation_service.py`**
   - `ValidationError(field_errors, message, unexpected_fields=False)` (`400`).
   - `validate_allowed_keys(mapping, allowed_keys)`: chặn trường lặp (`len(getlist(k)) > 1`) và trường ngoài hợp đồng.
   - `parse_strict_int(raw, field_name, lo, hi) -> int`: chỉ nhận `str` ASCII toàn chữ số `[0-9]+`, tối đa 20 ký tự, kiểm tra miền `[lo, hi]` và biên `int64` (`-2^63 .. 2^63-1`).
   - `validate_candidate_input(form_data) -> dict`, `validate_review_input(form_data) -> dict`, `validate_list_filters(query_args) -> dict`.

3. **`services/ai_service.py`**
   - Ngoại lệ: `PredictorUnavailableError` (`503`), `PredictionInferenceError` (`500`), `PredictionContractError` (`500`).
   - `build_feature_frame(features_dict) -> pd.DataFrame`: dựng `DataFrame` 1 dòng đúng thứ tự 6 cột `ai_model.META["features"]` kiểu `int64`, gọi `ai_model.validate(frame)` (không gọi `ai_model.load_model()`).
   - `predict_candidate(predictor, features_dict) -> dict`: kiểm tra `predictor is None` (`503`), gọi `predictor(frame)`, xác thực `list` độ dài 1 thuộc `{"Not Hired", "Hired"}`, ánh xạ `"Not Hired" -> 0`, `"Hired" -> 1`, trả metadata cố định của V1.

4. **`services/candidate_service.py`**
   - Ngoại lệ: `DuplicateCodeError` (`400`), `NotFoundError` (`404`), `ForbiddenError` (`403`).
   - `create_and_predict_candidate(conn, validated_data, current_user_id, predictor) -> int`: kiểm tra trùng `candidate_code`, gọi `ai_service.predict_candidate()` **trước** khi mở ghi DB, sau đó ghi nguyên tử `candidates` + `predictions`.
   - `get_dashboard_summary(conn) -> dict`, `list_candidates(conn, filters, per_page=6) -> dict`, `get_candidate_detail(conn, candidate_id) -> dict`.
   - `build_features_display(candidate) -> list[dict]`: trả 6 phần tử (`key`, `meta_name`, `label_vi`, `value`, `display_value` với `education_level` dạng `"Mã 1"`..`"Mã 4"`).
   - `can_user_delete(candidate, current_user) -> bool`, `update_candidate_review(conn, candidate_id, review_status, notes) -> None`, `delete_candidate(conn, candidate_id, current_user) -> str`.

5. **`services/model_analysis_service.py`**
   - `get_model_analysis_data() -> dict`: hàm chỉ đọc lấy cấu hình từ `ai_model.META` và bảng số liệu đối chứng đã xác minh trong `docs/web_design/00_SHARED_CONTRACT.md` §2 (`V1` Historical Test 300 mẫu vs 5-Fold Outer CV 1.200 mẫu, `V2`, `V2 Post7`, `Dummy`, `Baseline`, ghi chú `FS08`, `feature_importance`, 4 ảnh PNG).

### 2.2. Kho dữ liệu (`database/repositories.py`)

Tất cả truy vấn sử dụng placeholder `?`, trả `dict` hoặc `None`, mọi `UPDATE` trên `users`/`candidates` đều cập nhật tường minh `updated_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now')`:
- `UserRepository`: `get_by_id`, `get_by_username`, `create_user`, `set_active_status`.
- `CandidateRepository`: `candidate_code_exists`, `create_candidate_with_prediction`, `list_candidates` (sử dụng `py_lower(...) LIKE py_lower(?) ESCAPE '\'`), `get_candidate_by_id`, `update_candidate_review`, `delete_candidate`.
- `DashboardRepository`: `get_dashboard_summary` (sử dụng `COALESCE(SUM(...), 0)` đảm bảo không trả `NULL` khi CSDL rỗng).

---

## 3. Vòng đời Kết nối Cơ sở dữ liệu (`database/db.py`)

- `open_connection(db_path)`: tạo thư mục cha nếu là đường dẫn tệp, mở `sqlite3.connect(db_path, detect_types=0)`, gán `conn.row_factory = sqlite3.Row`, bật:
  - `PRAGMA foreign_keys = ON;`
  - `PRAGMA busy_timeout = 5000;`
  - `PRAGMA journal_mode = WAL;` (khi `db_path != ":memory:"`)
  - Đăng ký hàm SQLite `py_lower` để tìm kiếm Unicode không phân biệt hoa thường.
- `get_db()`: lưu và tái sử dụng `g.db` trong phạm vi một request/app context.
- `close_db(e=None)`: đóng `g.db` tại `app.teardown_appcontext`.
- `init_schema(conn)`: đọc `docs/web_design/database/schema.sql`, chạy `executescript`, bật lại `PRAGMA foreign_keys = ON;` (không bao giờ tự xóa/reset dữ liệu đang có).
- **Giao dịch nguyên tử:** `create_candidate_with_prediction` thực thi trong một khối `with conn:` duy nhất; mọi lỗi ở bước ghi `predictions` sẽ rollback toàn bộ bảng `candidates`.
- **Cô lập DB kiểm thử (`TestingConfig`):** `create_app("testing", ...)` bắt buộc `DATABASE_PATH` là một đường dẫn tệp tạm hợp lệ, cấm `""`, `":memory:"`, `file::memory:`, và cấm trùng `DEFAULT_RUNTIME_DB_PATH` (`database/recruitment_demo.db`).

---

## 4. Dữ liệu Ngữ cảnh Template & `REVIEW_STATUS_META`

Mọi template nhận qua `@app.context_processor` và Jinja globals/filters:
- `current_user`: `g.current_user` (`dict` user đang hoạt động hoặc `None`).
- `csrf_token()`: hàm Jinja global gọi `routes.decorators.get_csrf_token()`.
- `REVIEW_STATUS_META`:
  - `"pending_review"`: `"Chờ HR xem xét"`
  - `"reviewed"`: `"Đã xem xét"`
  - `"shortlisted"`: `"Đạt vòng sơ tuyển"`
  - `"rejected_manual"`: `"Không tiếp tục"`
- Bộ lọc Jinja: `format_dt_vi` (định dạng ISO-8601 UTC sang `DD/MM/YYYY HH:MM UTC`) và `review_status_label` (ánh xạ mã trạng thái sang nhãn tiếng Việt).

Ngữ cảnh riêng theo từng trang:
- `login.html`: `username_value`, `error_message`.
- `dashboard.html`: `summary`.
- `candidates/new.html`: `form_values`, `errors`, `form_error_summary`, `ai_available`.
- `candidates/result.html`: `candidate`, `features_display`.
- `candidates/list.html`: `items` (mỗi dòng có `can_delete`), `pagination` (`page`, `per_page`, `total_pages`, `total_filtered`, `total_all`), `filters` (`q`, `predicted_label`, `review_status`).
- `candidates/detail.html`: `candidate`, `features_display`, `can_delete`, `review_errors`, `review_values`.
- `model_analysis.html`: `analysis`.
- `errors/<code>.html`: `error_title`, `error_message`.

---

## 5. Chuẩn Danh mục Flash Message

Toàn bộ lệnh `flash(message, category)` chỉ sử dụng đúng 4 category khớp class `.banner--<category>`:
- `"success"`: hoàn tất đăng nhập, tạo hồ sơ thành công, cập nhật xét duyệt HR, xóa hồ sơ.
- `"info"`: thông báo đăng xuất thành công.
- `"warning"`: nhắc đăng nhập khi truy cập route bảo vệ chưa có phiên hợp lệ.
- `"danger"`: cảnh báo lỗi nghiêm trọng ở cấp hệ thống nếu cần.

*(Không sử dụng `"error"` hoặc `"message"` mặc định.)*

---

## 6. Trường Biểu mẫu, Tập khóa Cho phép & Quy tắc Kiểm tra Hợp lệ

1. **Đăng nhập (`POST /login`):** chỉ cho phép `{"username", "password", "csrf_token"}`; `username.strip()` dài `3..50`, `password` dài `1..128`.
2. **Đăng xuất (`POST /logout`) & Xóa (`POST /candidates/<id>/delete`):** chỉ cho phép `{"csrf_token"}`.
3. **Tạo hồ sơ (`POST /candidates/new`):** chỉ cho phép `{"candidate_code", "display_name", "education_level", "experience_years", "previous_companies", "interview_score", "skill_score", "personality_score", "notes", "csrf_token"}`:
   - `candidate_code`: trim, không chứa NUL (`\x00`), khớp `[A-Za-z0-9_-]{3,20}` (ASCII), duy nhất `COLLATE NOCASE`.
   - `display_name`: trim, không `\x00`, độ dài `2..100` (tên giả lập phi PII).
   - 6 thuộc tính số nguyên `int64` (`[0-9]+` ASCII sau trim, tối đa 20 ký tự, từ chối số âm, dấu `+`, số thực, `1e2`, `NaN`, `Infinity`):
     - `education_level`: `[1, 4]` (giữ mã gốc `"Mã 1"`..`"Mã 4"`)
     - `experience_years`: `[0, 15]`
     - `previous_companies`: `[1, 5]`
     - `interview_score`: `[0, 100]`
     - `skill_score`: `[0, 100]`
     - `personality_score`: `[0, 100]`
   - `notes`: tùy chọn, trim, không `\x00`, `<= 1000` ký tự.
4. **Cập nhật xét duyệt (`POST /candidates/<id>/review`):** chỉ cho phép `{"review_status", "notes", "csrf_token"}`:
   - `review_status`: bắt buộc thuộc `{"pending_review", "reviewed", "shortlisted", "rejected_manual"}`.
   - `notes`: tùy chọn, trim, không `\x00`, `<= 1000` ký tự.
5. **Lọc danh sách (`GET /candidates`):** chỉ cho phép query keys `{"q", "predicted_label", "review_status", "page"}`:
   - `q`: trim, không `\x00`, `<= 100` ký tự.
   - `predicted_label`: `""`, `"0"`, hoặc `"1"`.
   - `review_status`: `""` hoặc một trong 4 trạng thái hợp lệ.
   - `page`: mặc định `1`; nếu có và khác rỗng phải là số nguyên dương `[1, 100000]`.

Mọi trường lặp (`len(getlist(k)) > 1`) hoặc khóa ngoài danh sách đều bị từ chối với HTTP `400`.

---

## 7. Giao diện CSRF Thống nhất & Thứ tự Bảo vệ (Guard Ordering)

- **Lưu trữ & Sinh token:** `session["_csrf_token"]` chỉ được khởi tạo bởi `get_csrf_token()` (expose sang Jinja là `csrf_token()`) qua `secrets.token_urlsafe(32)` khi render HTML; **tuyệt đối không** tự tạo token khi đang xác thực `POST`.
- **Xác thực:** `validate_csrf_token()` kiểm tra tồn tại đúng 1 giá trị `csrf_token` từ `request.form`, cả hai token đều là chuỗi ASCII khác rỗng, so khớp bằng `hmac.compare_digest(submitted, session_token)`.
- **Xoay vòng phiên:** Khi `POST /login` thành công, gọi `session.clear()`, bật `session.permanent = True`, gán `session["user_id"]` và cấp `session["_csrf_token"]` mới. Khi `POST /logout`, gọi `session.clear()`.
- **Thứ tự Guard:**
  - `before_request`: truy vấn lại `users` theo `session["user_id"]`; nếu user không tồn tại hoặc `is_active != 1`, xóa phiên (`g.current_user = None`).
  - Route bảo vệ (`@login_required` trước, `@csrf_required` sau): chưa đăng nhập trả `302 -> /login`; đã đăng nhập nhưng sai/thiếu CSRF trả `403`.
  - `POST /login`: `@csrf_required` chạy **đầu tiên** (`403`) → kiểm tra tập khóa (`400`) → `authenticate_user` (`401` không tiết lộ tài khoản).
  - `POST /candidates/<id>/review`: Auth (`302`) → CSRF (`403`) → Tồn tại hồ sơ (`404`) → Validation (`400`) → Cập nhật (`302`).
  - `POST /candidates/<id>/delete`: Auth (`302`) → CSRF (`403`) → Kiểm tra khóa form (`400`) → Tồn tại (`404`) → Phân quyền `admin` hoặc `created_by == current_user.id` (`403`) → Xóa (`302`).

---

## 8. Xử lý Lỗi (`400/401/403/404/500/503`) & Header Bảo mật

- Đăng ký error handler cho `400`, `401`, `403`, `404`, `500`, `503` render `errors/<code>.html` bằng tiếng Việt sạch, **không** rò rỉ stack trace, đường dẫn máy chủ hay câu lệnh SQL. Handler `500` rollback giao dịch SQLite đang mở nếu `conn.in_transaction`.
- `config.py` tắt debugger (`DEBUG = False`) ở mọi môi trường; `app.py` chỉ lắng nghe `127.0.0.1`.
  - `ProductionConfig`: bắt buộc `SECRET_KEY` từ biến môi trường dài `>= 32` ký tự (fail-fast `RuntimeError`).
  - `DevelopmentConfig`: đọc `SECRET_KEY` từ env; nếu thiếu/`< 32` ký tự, tạo khóa tạm thời trong RAM bằng `secrets.token_hex(32)` và ghi cảnh báo logger (không dùng chuỗi tĩnh fallback).
- Hook `after_request` gắn trên mọi phản hồi:
  - `X-Content-Type-Options: nosniff`
  - `X-Frame-Options: DENY`
  - `Referrer-Policy: same-origin`
  - `Content-Security-Policy: default-src 'self'; img-src 'self'; style-src 'self'; script-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'`
  - Trên mọi phản hồi không phải `/static`: `Cache-Control: no-store, no-cache, must-revalidate, private`, `Pragma: no-cache`, `Expires: 0`.

---

### Quy ước đã kiểm định ngày 19/12/2026

- Phiên đăng nhập gia hạn 8 giờ theo mỗi request làm mới cookie phiên thường trực, kể cả request tài nguyên tĩnh có cookie. Logout xóa phiên trên trình duyệt hiện tại. Flask cookie mặc định không cung cấp thu hồi tập trung.
- Testing yêu cầu đường dẫn tuyệt đối chuẩn hóa dạng `Path(tmpdir).resolve() / "case" / "test.db"` trong TemporaryDirectory. Factory tạo độc quyền thư mục con chưa tồn tại trước khi fixture khởi tạo schema và seed. Không được trùng DB_PATH hoặc DB mặc định. Không thay đổi TESTING qua test_config.
- Từ chối NUL và ký tự điều khiển C0/C1, DEL trước trim ở trường hồ sơ, xét duyệt và bộ lọc. Ghi chú cho phép tab, CR, LF. Mật khẩu demo khi seed tối đa 128 ký tự, không NUL, không toàn khoảng trắng.
- Dependency chạy web ở `requirements.txt`, bộ kiểm thử ở `requirements-dev.txt`.

## 9. Giao diện Dự đoán Giai đoạn 13 (`ai_service`) & Hành vi Development vs Testing

- Trong Giai đoạn 11–12, `DevelopmentConfig` và `ProductionConfig` đặt `AI_INTEGRATION_ENABLED = False` và `app.extensions["ai_predictor"] = None` (**không** gọi `ai_model.load_model()` nạp `.pkl`).
- Khi vào `GET /candidates/new`, biến `ai_available = is_ai_available(current_app)` được truyền xuống template để hiển thị `#aiUnavailableBanner` ở chế độ Development.
- Khi gửi `POST /candidates/new` trong Development (chưa có `predictor`), `ai_service.predict_candidate()` ném `PredictorUnavailableError` → route trả **HTTP `503`** (`errors/503.html`) và **không** ghi bất kỳ bản ghi giả lập nào vào DB.
- Trong `TestingConfig`, cho phép truyền hàm `predictor` qua `create_app("testing", test_config={"DATABASE_PATH": ...}, predictor=...)` (hoặc `test_config["PREDICTOR"]`) **chỉ khi** `TESTING=True` và DB là tệp tạm hợp lệ khác `DEFAULT_RUNTIME_DB_PATH`. Ở Giai đoạn 13, chỉ cần gắn `ai_model.predict` với mô hình đã nạp singleton qua `ai_model.load_model()` vào `app.extensions["ai_predictor"]` mà không phải thay đổi logic nghiệp vụ `candidate_service` hay `routes/`.

---

## 10. Phân quyền Sở hữu Tệp Độc lập & Ranh giới Đóng băng AI/Thiết kế

| Thành viên | Phạm vi tệp sở hữu độc quyền (Giai đoạn 11–12) |
|---|---|
| **M1 — Backend & Security** | `config.py`, `app.py`, `services/*.py`, `routes/*.py`, `docs/web_implementation/00_IMPLEMENTATION_CONTRACT.md` |
| **M2 — Database Engineer** | `database/__init__.py`, `database/db.py`, `database/repositories.py`, `database/seed.py` |
| **M3 — Frontend Developer** | `templates/**/*.html`, `static/css/tokens.css`, `static/css/app.css`, `static/js/app.js`, các ảnh sao chép `static/images/{learning_curve.png,ty_le_nhan.png,favicon.svg}` |
| **Test Writer** | `tests/*.py` |

**Ranh giới Đóng băng AI & Thiết kế (tuyệt đối không chỉnh sửa):**
- `ai_model.py`, `models/decision_tree_entropy_sk172.pkl`, `models/model_metadata.json`, `data/`, `notebooks/`, `reports/`, `docs/web_design/`, `prototype/web/`, sáu phiên bản AI trong `requirements.txt`, `static/images/cay_quyet_dinh.png`, `static/images/muc_do_quan_trong.png`.
- Không sử dụng `simulateUiFlowPrediction`, `DTProtoData`, `localStorage`, không tính `% phù hợp` / `predict_proba()`, không ánh xạ `EducationLevel` sang tên bằng cấp, và không đưa PII (`email`, `phone`, CCCD, CV) hay `candidate_code`/`display_name`/`notes` vào mô hình AI.
