# KIẾN TRÚC HỆ THỐNG WEBSITE DEMO (`02_SYSTEM_ARCHITECTURE.md`)

> **Dự án:** `DecisionTree_Recruitment` — Hệ thống Web Demo Học thuật Dự đoán Nhãn Tuyển dụng (Dữ liệu Mô phỏng)  
> **Vai trò biên soạn:** Software Architect (`M2`) — Giai đoạn 07–10  
> **Hợp đồng tham chiếu:** `docs/web_design/00_SHARED_CONTRACT.md` (Single Source of Truth)  
> **Trạng thái mô hình kế thừa:** `KEEP V1 · CONDITIONAL READY` (`ai_model.py`, `models/decision_tree_entropy_sk172.pkl`, `models/model_metadata.json`)

> **LƯU Ý PHẠM VI GIAI ĐOẠN 07–10:**  
> Tài liệu này **chỉ thiết kế kiến trúc** làm chuẩn thống nhất cho **Giai đoạn lập trình 11–15**. Trong Giai đoạn 07–10, toàn bộ mã nguồn ứng dụng hiện hữu (`app.py`, `config.py`, `templates/`, `static/`) và toàn bộ tài sản nghiên cứu AI (`ai_model.py`, `models/`, `data/`, `notebooks/`, `reports/`) **giữ nguyên trạng, không chỉnh sửa, không chạy code Flask production**.

---

## 1. Tổng quan Kiến trúc & Công nghệ Mục tiêu (Giai đoạn 11–15)

Hệ thống được thiết kế theo mô hình **Web Application nguyên khối phân lớp gọn (Modular Monolith)** chạy cục bộ trên máy chủ phát triển/demo (`127.0.0.1`), tối ưu cho tính ổn định, dễ kiểm thử, minh bạch học thuật và kế thừa trực tiếp thư viện Python đã kiểm thử của mô hình Decision Tree V1.

### 1.1. Ngăn xếp Công nghệ Mục tiêu (Target Tech Stack)

| Thành phần | Công nghệ / Phiên bản mục tiêu | Vai trò trong Giai đoạn 11–15 | Ghi chú ràng buộc |
|---|---|---|---|
| **Runtime** | Python `3.12.10` | Môi trường thực thi backend & AI | Khớp `models/model_metadata.json` (`"python": "3.12.10"`) |
| **Web Framework** | Flask (`3.x` tương thích Python 3.12) | Định tuyến HTTP, Session, Request/Response lifecycle | Server-side rendered (SSR); không tách SPA/API rời |
| **Template Engine** | Jinja2 (tích hợp cùng Flask) | Render HTML phía server, tự động escape chống XSS | Kế thừa layout `base.html` |
| **Frontend** | HTML5 + CSS3 (Custom Properties) + Vanilla JS (ES6+) | Giao diện Modern Enterprise HR Light Theme, validation khi rời ô số và gửi form | **Không** dùng React, Next.js, Vue, Angular hay framework CSS nặng |
| **Cơ sở dữ liệu** | SQLite (`sqlite3` thư viện chuẩn Python) | Lưu `users`, `candidates`, `predictions` cục bộ | Bật `PRAGMA foreign_keys = ON;`; **không** dùng PostgreSQL/MySQL |
| **Lõi suy luận AI** | `ai_model.py` + `models/decision_tree_entropy_sk172.pkl` | Nạp và kiểm tra SHA-256 mô hình, validate 6 trường, chạy `predict()` | Đóng băng hoàn toàn (`scikit-learn==1.7.2`, `joblib==1.5.2`, `pandas==2.3.3`, `numpy==2.2.6`) |
| **Bảo mật Web** | `werkzeug.security`, `secrets`, `hmac` | Băm mật khẩu (scrypt/PBKDF2), token CSRF ngẫu nhiên, cookie session ký số | Không dùng secret/mật khẩu hardcoded trong mã nguồn |

### 1.2. Các lựa chọn kiến trúc ngoài phạm vi (Out of Scope)

- **Không** sử dụng React, Next.js, Vue, Django, FastAPI hoặc PostgreSQL.
- **Không** tách Backend REST API + Frontend SPA riêng biệt (giảm độ phức tạp CORS, JWT và build pipeline không cần thiết cho demo học thuật).
- **Không** thiết lập cổng ứng viên công khai, đăng ký tự do, upload CV, gửi email hoặc tác vụ nền/hàng đợi (Celery/Redis).
- **Không** tái huấn luyện mô hình hay tạo module dự đoán thay thế `ai_model.py`.

---

## 2. Kiến trúc Phân lớp Gọn (5 Layers)

Hệ thống tổ chức theo **5 lớp tách biệt trách nhiệm (Separation of Concerns)** với luồng phụ thuộc một chiều từ trên xuống dưới:

`Presentation Layer` → `Routing / Controller Layer` → `Service Layer` → `Data Access Layer` & `AI Integration Layer`

```text
+-------------------------------------------------------------------+
| 1. Presentation Layer (Jinja2 Templates + Static CSS/Vanilla JS)  |
+-------------------------------------------------------------------+
                                 |
                                 v
+-------------------------------------------------------------------+
| 2. Routing / Controller Layer (Flask Blueprints, Auth/CSRF Hooks) |
+-------------------------------------------------------------------+
                                 |
                                 v
+-------------------------------------------------------------------+
| 3. Service Layer (Auth, Validation, Candidate/Review, Analysis)   |
+-------------------------------------------------------------------+
                 |                                 |
                 v                                 v
+---------------------------------+  +------------------------------+
| 4. Data Access Layer (SQLite)   |  | 5. AI Integration Layer      |
| - PRAGMA foreign_keys = ON      |  | - Singleton load_model()     |
| - Parameterized SQL (?)         |  | - 1-row int64 DataFrame      |
| - Explicit updated_at & Tx      |  | - Gọi ai_model.predict()     |
+---------------------------------+  +------------------------------+
```

### 2.1. Lớp 1 — Presentation Layer (`templates/` + `static/`)

- **Thành phần:** Các mẫu Jinja2 (`base.html`, `login.html`, `dashboard.html`, `candidates/new.html`, `candidates/result.html`, `candidates/list.html`, `candidates/detail.html`, `model_analysis.html`, `errors/400.html`, `errors/403.html`, `errors/404.html`, `errors/500.html`), stylesheet CSS (`static/css/tokens.css` và `static/css/app.css` dùng CSS Custom Properties chuẩn trong `00_SHARED_CONTRACT.md` §6), và Vanilla JS (`static/js/app.js`).
- **Trách nhiệm:**
  - Hiển thị giao diện tiếng Việt nhất quán, thân thiện, hỗ trợ điều hướng bàn phím và responsive.
  - Gắn `<input type="hidden" name="csrf_token" value="{{ csrf_token() }}">` vào mọi form `POST`.
  - Thực hiện **client-side validation bổ trợ** (min/max HTML5, kiểm tra số nguyên bằng JS khi rời ô và gửi form) nhằm cải thiện UX, nhưng không thay thế server-side validation.
  - Hiển thị **cảnh báo học thuật bắt buộc** tại `/candidates/<id>/result` và `/candidates/<id>`: nhãn `0` (`Not Hired`) hoặc `1` (`Hired`) chỉ là nhãn phân loại mô phỏng, **tuyệt đối không** hiển thị `"% phù hợp"` hay tự động quyết định tuyển/loại.
  - Giữ nguyên mã số `EducationLevel` (`Mã 1` .. `Mã 4`) kèm ghi chú chưa xác minh tên bằng cấp.
- **Ràng buộc lớp:** Không truy cập trực tiếp `sqlite3`, không gọi `ai_model.py`, không bật `|safe` lên dữ liệu người dùng nhập (`candidate_code`, `display_name`, `notes`, `q`).

### 2.2. Lớp 2 — Routing / Controller Layer (Flask Blueprints & Decorators)

- **Thành phần:** Khởi tạo ứng dụng theo mẫu Application Factory `create_app()` trong `app.py`, đăng ký các Blueprint (`auth_bp`, `dashboard_bp`, `candidates_bp`, `analysis_bp`) cùng các Error Handlers (`400`, `403`, `404`, `500`) và Request Hooks (`before_request`, `after_request`).
- **Trách nhiệm:**
  - Tiếp nhận HTTP Request, trích xuất `form` / `args` / path params.
  - Thực thi **Authentication Guard** (`@login_required`): kiểm tra `session.get("user_id")`, truy vấn kiểm tra tài khoản còn tồn tại và `is_active = 1`. Nếu chưa đăng nhập hoặc bị vô hiệu hóa khi đang giữ session → xóa session và `302` về `/login`.
  - Thực thi **CSRF Guard** trên toàn bộ `POST` thay đổi trạng thái (`/login`, `/logout`, `/candidates/new`, `/candidates/<id>/review`, `/candidates/<id>/delete`): thiếu hoặc sai `csrf_token` → trả ngay `403 Forbidden`.
  - Thực thi **Authorization Guard**: kiểm tra `role` (`hr` hoặc `admin`) và quyền sở hữu ở route xóa (`admin` hoặc `created_by == current_user.id`) → vi phạm trả `403 Forbidden`.
  - Áp dụng mẫu **PRG (Post-Redirect-Get)** sau các thao tác ghi thành công để tránh submit lặp khi nhấn F5.
  - Ánh xạ ngoại lệ từ Service Layer sang HTTP status code chuẩn (`400`, `401`, `403`, `404`, `500`) và thông báo flash thân thiện.
- Factory đăng ký các Blueprint và cung cấp model qua `app.extensions`. Controller truyền model đã nạp xuống service cùng dữ liệu đã kiểm tra. Các module không import đối tượng ứng dụng từ `app.py`. Có thể truyền model giả trong unit test.

### 2.3. Lớp 3 — Service Layer (`services/`)

Đóng gói toàn bộ logic nghiệp vụ demo, độc lập khỏi đối tượng `request`/`session` của Flask để dễ kiểm thử đơn vị (unit test):

1. **`auth_service.py` (Auth Service):**
   - `authenticate_user(username, password)`: chuẩn hóa `username` (`strip()`), truy vấn user qua Data Access Layer, kiểm tra `check_password_hash(user["password_hash"], password)` và `user["is_active"] == 1`. Nếu sai thông tin hoặc `is_active == 0` → trả lỗi xác thực (Controller trả `401`).
   - `get_active_user_by_id(user_id)`: dùng cho mỗi request đã xác thực để đảm bảo tài khoản chưa bị khóa (`is_active = 1`).
2. **`validation_service.py` (Validation Service):**
   - `validate_candidate_input(form_data)`:
   - `candidate_code`. Sau khi bỏ khoảng trắng hai đầu, mã phải khớp toàn bộ `[A-Za-z0-9_-]{3,20}`, duy nhất không phân biệt hoa thường ASCII.
     - Kiểm tra `display_name`: `strip()`, độ dài `2..100` (lưu ý chỉ nhận tên giả lập phi PII).
     - Kiểm tra `notes`: `strip()`, độ dài `0..1000`.
     - Kiểm tra **nghiêm ngặt 6 thuộc tính đầu vào** (`education_level`, `experience_years`, `previous_companies`, `interview_score`, `skill_score`, `personality_score`): parse chuỗi số nguyên thuần túy (`int64`), từ chối rỗng, `float` (`"3.5"`), `bool`, chữ cái, `NaN/Inf`, và kiểm tra miền giá trị chính xác theo `ai_model.META["observed_ranges"]`.
   - `validate_review_input(form_data)`:
     - `review_status` phải thuộc tập đóng `{"pending_review", "reviewed", "shortlisted", "rejected_manual"}`.
     - `notes`: `strip()`, độ dài `0..1000`.
   - `validate_list_filters(query_args)`:
     - Chuẩn hóa `q` (`strip()`, giới hạn tối đa 100 ký tự), `predicted_label` (`""`, `"0"`, `"1"`), `review_status` (enum hợp lệ hoặc `""`), `page` (số nguyên dương `>= 1`, mặc định `1`).
3. **`candidate_service.py` (Candidate & Review Service):**
   - `create_and_predict_candidate(validated_data, current_user_id, model)`:
     1. Kiểm tra tính duy nhất của `candidate_code` (và bắt `IntegrityError` ở DB làm chốt chặn thứ hai).
     2. Gọi `ai_service.predict_candidate(model, validated_features)` để nhận `(predicted_label, label_text, model_meta_info)`.
     3. Gọi Data Access Layer lưu nguyên tử `candidates` (`review_status = 'pending_review'`, `created_by = current_user_id`) + `predictions` (`predicted_by = current_user_id`) trong **cùng một transaction**.
     4. Trả về `candidate_id` để Controller redirect sang `/candidates/<candidate_id>/result`.
   - `get_dashboard_summary()`: tổng hợp KPI (tổng số hồ sơ, số/tỷ lệ `Hired` và `Not Hired`, phân bố 4 trạng thái `review_status`, 5 hồ sơ mới nhất qua JOIN `1:1`).
   - `list_candidates(filters, page, per_page=15)`: truy vấn danh sách có lọc và phân trang.
   - `get_candidate_detail(candidate_id)`: trả bản ghi JOIN `1:1` (`candidates` + `predictions` + `users.username` nếu cần); trả `None` nếu không tồn tại (Controller trả `404`).
   - `update_candidate_review(candidate_id, review_status, notes)`: cập nhật độc lập trạng thái xét duyệt HR và ghi chú (không động chạm `predictions`); gán tường minh `updated_at`.
   - `delete_candidate(candidate_id, current_user)`: kiểm tra quyền (`current_user["role"] == "admin"` hoặc `candidate["created_by"] == current_user["id"]`); nếu không đủ quyền ném `PermissionError` (`403`), nếu không tồn tại trả `404`; thực hiện `DELETE FROM candidates WHERE id = ?` (tự động cascade xóa `predictions`).
4. **`model_analysis_service.py` (Model Analysis Read-Only Service):**
   - Nạp thông tin tĩnh/chỉ đọc từ `ai_model.META` (`models/model_metadata.json`) và dữ liệu đối chứng đã xác minh trong `reports/model_comparison.csv` & `reports/v2/model_comparison_v1_v2.csv` (phân tách rạch ròi Historical Test `300` mẫu vs 5-Fold Outer CV `1.200` mẫu Train vs đối chứng V2/Dummy/Baseline).
   - Cung cấp đường dẫn tài nguyên 4 ảnh nghiên cứu đã xác minh (`cay_quyet_dinh.png`, `muc_do_quan_trong.png`, `learning_curve.png`, `ty_le_nhan.png`). Tuyệt đối không kích hoạt huấn luyện lại hoặc ghi đè file báo cáo.

### 2.4. Lớp 4 — Data Access Layer (`database/db.py`)

- **Quản lý kết nối theo Request:**
  - Dùng `flask.g` để mở tối đa 1 kết nối `sqlite3.connect(db_path)` mỗi request và đóng tự động ở `teardown_appcontext`.
  - Bắt buộc cấu hình ngay khi mở kết nối:
    ```sql
    PRAGMA foreign_keys = ON;
    PRAGMA busy_timeout = 5000;
    ```
  - Thiết lập `conn.row_factory = sqlite3.Row` để truy xuất cột rõ ràng theo tên.
- **Quy tắc SQL bắt buộc (khớp `00_SHARED_CONTRACT.md` §4):**
  - **100% Parameterized Queries** dùng placeholder `?`. Tuyệt đối không f-string hay nối chuỗi giá trị người dùng vào SQL.
  - **Hợp đồng truy vấn `1:1` (`candidates` ↔ `predictions`):** Mọi truy vấn Dashboard, Danh sách và Chi tiết hồ sơ thực hiện `JOIN predictions p ON p.candidate_id = c.id` (bảo đảm bởi ràng buộc `predictions.candidate_id UNIQUE NOT NULL REFERENCES candidates(id) ON DELETE CASCADE`, không bao giờ nhân đôi dòng).
  - **Gán tường minh `updated_at`:** Mọi câu lệnh `UPDATE` trên bảng `users` hoặc `candidates` **bắt buộc** có:
    `updated_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now')`
  - **Giao dịch nguyên tử (Atomic Transaction):** Thao tác tạo hồ sơ và lưu dự đoán nằm trong khối `with conn:` (nếu `INSERT predictions` lỗi, `INSERT candidates` được rollback hoàn toàn, không để lại hồ sơ mồ côi thiếu kết quả dự đoán).
  - **Không dùng Trigger tự động xét duyệt:** Không tạo trigger cập nhật `review_status` theo `predicted_label`; không lưu `confidence_score`.

### 2.5. Lớp 5 — AI Integration Layer (`services/ai_service.py`)

Lớp tích hợp AI đóng vai trò **bộ chuyển đổi mỏng (Thin Adapter)** gọi trực tiếp `ai_model.py`, bảo toàn tuyệt đối nguyên tắc **AI Freeze**:

1. **Singleton Startup Loader (`init_ai_model(app)`):**
   - Được gọi **DUY NHẤT MỘT LẦN** trong `create_app()` khi Flask khởi động.
   - Thực thi `model = ai_model.load_model()` (hàm này tự kiểm tra `sklearn.__version__ == "1.7.2"`, đối chiếu SHA-256 của `models/decision_tree_entropy_sk172.pkl`, kiểm tra `DecisionTreeClassifier`, `get_params()`, `feature_names_in_`, `classes_` khớp `models/model_metadata.json`).
   - Lưu mô hình vào `app.extensions["ai_model"]` và tham chiếu `app.extensions["ai_meta"] = ai_model.META`.
   - Thiếu tệp, lỗi đọc/giải tuần tự, sai phiên bản, checksum hoặc cấu hình → dừng khởi động, log nội bộ. Không dùng bản thay thế.
   - Không nạp lại `.pkl` theo từng HTTP request (tránh I/O đĩa + tính SHA-256 lặp lại).
2. **`predict_candidate(model, features_dict)`:**
   - Tạo `pandas.DataFrame` đúng **1 dòng** với danh sách cột lấy trực tiếp theo thứ tự `ai_model.META["features"]`:
     ```python
     # Thứ tự bất biến: ["EducationLevel", "ExperienceYears", "PreviousCompanies",
     #                    "InterviewScore", "SkillScore", "PersonalityScore"]
     row = {
         "EducationLevel": int(features_dict["education_level"]),
         "ExperienceYears": int(features_dict["experience_years"]),
         "PreviousCompanies": int(features_dict["previous_companies"]),
         "InterviewScore": int(features_dict["interview_score"]),
         "SkillScore": int(features_dict["skill_score"]),
         "PersonalityScore": int(features_dict["personality_score"]),
     }
     frame = pd.DataFrame([row], columns=ai_model.META["features"]).astype("int64")
     ```
   - Gọi `labels = ai_model.predict(model, frame)` (bên trong đã tự gọi `ai_model.validate(frame)` kiểm tra đủ 6 cột đúng thứ tự, `dtype == "int64"` và miền quan sát).
   - Yêu cầu `isinstance(labels, list)`, `len(labels) == 1` và `labels[0]` là nhãn hợp lệ trong metadata. Lỗi suy luận hoặc sai hợp đồng → `500` chung, không ghi. Ánh xạ `label_text = labels[0]` sang mã nguyên như sau.
     - `"Not Hired"` → `predicted_label = 0`, `label_text = "Not Hired"`
     - `"Hired"` → `predicted_label = 1`, `label_text = "Hired"`
   - Đính kèm siêu dữ liệu cố định từ `ai_model.META`: `model_version = "V1"`, `model_name = "decision_tree_entropy_sk172.pkl"`, `model_sha256 = ai_model.META["sha256"]`.
3. **Các điều cấm tuyệt đối ở AI Integration Layer:**
   - **Không** tạo file dự đoán thứ hai (như `ml_predict.py` hay `predictor.py` tự load `.pkl`).
   - **Không** gọi `joblib.load()` trực tiếp bên ngoài `ai_model.py`.
   - **Không** gọi `model.predict_proba()` hoặc trả về bất kỳ giá trị phần trăm/confidence nào.
   - **Không** truyền `candidate_code`, `display_name`, `notes`, `Age`, `Gender`, `DistanceFromCompany`, hoặc `RecruitmentStrategy` vào `frame`.

---

## 3. Cấu trúc Thư mục Đề xuất cho Giai đoạn 11–15

Cấu trúc dưới đây giữ nguyên toàn bộ các thư mục và tệp nghiên cứu AI hiện hữu của repository, đồng thời bổ sung gọn gàng các module Flask cho Giai đoạn 11–15:

```text
DecisionTree_Recruitment/
├── ai_model.py                         # [AI FREEZE - GIỮ NGUYÊN] Điểm vào dự đoán duy nhất
├── app.py                              # [GĐ 11-15] Flask Application Factory create_app() & entrypoint
├── config.py                           # [GĐ 11-15] Đọc SECRET_KEY, DB_PATH, cờ môi trường
├── requirements.txt                    # [GIỮ NGUYÊN + GĐ 11 bổ sung Flask nếu tách env]
├── README.md                           # [GIỮ NGUYÊN]
│
├── data/                               # [AI FREEZE - GIỮ NGUYÊN] Dữ liệu gốc & đã xử lý
├── models/                             # [AI FREEZE - GIỮ NGUYÊN]
│   ├── decision_tree_entropy_sk172.pkl # Mô hình V1 chính thức (SHA-256 cố định)
│   └── model_metadata.json             # Metadata chuẩn V1
├── notebooks/                          # [AI FREEZE - GIỮ NGUYÊN] Script 00..12 & v2_common.py
├── reports/                            # [AI FREEZE - GIỮ NGUYÊN] Báo cáo & CSV V1/V2
│   └── v2/figures/                     # learning_curve.png, ty_le_nhan.png
│
├── routes/                             # [GĐ 11-15] Layer 2: Routing / Controller
│   ├── __init__.py                     # Đăng ký Blueprints, error handlers, security headers
│   ├── decorators.py                   # @login_required (kiểm tra is_active=1), @csrf_required, @admin_or_owner
│   ├── auth_routes.py                  # GET /, GET/POST /login, POST /logout
│   ├── dashboard_routes.py             # GET /dashboard
│   ├── candidate_routes.py             # /candidates/new, /result, /candidates, /<id>, /review, /delete
│   └── analysis_routes.py              # GET /model-analysis, dùng 4 ảnh tĩnh nội bộ
│
├── services/                           # [GĐ 11-15] Layer 3 & Layer 5
│   ├── __init__.py
│   ├── ai_service.py                   # [Layer 5] Singleton init_ai_model() + predict_candidate() gọi ai_model.py
│   ├── auth_service.py                 # [Layer 3] Xác thực mật khẩu băm & kiểm tra is_active
│   ├── validation_service.py           # [Layer 3] Validate int64, range, enum, trimmed text
│   ├── candidate_service.py            # [Layer 3] Điều phối CRUD, dự đoán, review, phân trang
│   └── model_analysis_service.py       # [Layer 3] Đọc metadata & chỉ số đã xác minh
│
├── database/                           # [GĐ 11-15] Layer 4: Data Access Layer
│   ├── __init__.py
│   ├── db.py                           # Kết nối SQLite theo request, PRAGMA foreign_keys=ON, init_db
│   ├── repositories.py                 # Các truy vấn SQL tham số hóa (users, candidates, predictions)
│   └── recruitment_demo.db             # Tệp SQLite runtime cục bộ (gitignored, tạo ở GĐ 11-15)
│
├── templates/                          # [GĐ 11-15] Layer 1: Jinja2 Templates
│   ├── base.html                       # Khung layout chung, navbar, skip-link, flash messages
│   ├── login.html
│   ├── dashboard.html
│   ├── candidates/
│   │   ├── new.html
│   │   ├── result.html
│   │   ├── list.html
│   │   └── detail.html
│   ├── model_analysis.html
│   └── errors/
│       ├── 400.html
│       ├── 403.html
│       ├── 404.html
│       └── 500.html
│
├── static/                             # [GĐ 11-15 cho css/js; GIỮ NGUYÊN ảnh gốc]
│   ├── css/
│   │   ├── tokens.css                  # CSS Custom Properties
│   │   └── app.css                     # Giao diện và responsive
│   ├── js/
│   │   └── app.js                      # Client validation & confirm modal tối giản
│   └── images/
│       ├── cay_quyet_dinh.png          # [GIỮ NGUYÊN] Ảnh cây V1 sẵn có
│       ├── muc_do_quan_trong.png       # [GIỮ NGUYÊN] Ảnh Feature Importance V1 sẵn có
│       ├── learning_curve.png          # Bản sao khi đóng gói
│       ├── ty_le_nhan.png              # Bản sao khi đóng gói
│       └── favicon.svg                 # Biểu tượng cục bộ
│
├── docs/web_design/                    # [GĐ 07-10] Bộ tài liệu thiết kế & schema/test thiết kế
│   ├── 00_SHARED_CONTRACT.md
│   ├── 01_REQUIREMENTS.md
│   ├── 02_SYSTEM_ARCHITECTURE.md       # (Tài liệu này)
│   ├── 03_DATABASE_DESIGN.md
│   ├── 04_UI_UX_DESIGN.md
│   └── database/
│       ├── schema.sql
│       ├── seed_demo.sql
│       └── test_schema.py
│
├── prototype/web/                      # [GĐ 07-10] Prototype tĩnh offline tự chứa
└── tests/                              # [GĐ 11-15] Unit/Integration test cho Flask backend
```

> Đóng gói bản sao `learning_curve.png` và `ty_le_nhan.png` từ `reports/v2/figures/` vào `static/images/` khi triển khai. Giữ nguyên tệp nghiên cứu và dùng đường dẫn tĩnh cho cả bốn ảnh.

---

## 4. Sơ đồ Kiến trúc & Luồng xử lý (Mermaid)

### 4.1. System Architecture Diagram

```mermaid
flowchart TB
    User["HR / Admin Browser (Desktop & Mobile)"]

    subgraph FlaskApp["Flask Modular Monolith (Python 3.12.10)"]
        direction TB
        L1["Presentation Layer<br/>Jinja2 Templates + CSS Tokens + Vanilla JS"]
        L2["Routing / Controller Layer<br/>Blueprints + @login_required + CSRF + Role Guard + Error Handlers"]
        L3["Service Layer<br/>auth_service | validation_service | candidate_service | model_analysis_service"]
        L4["Data Access Layer<br/>database/db.py + repositories.py<br/>PRAGMA foreign_keys = ON | Parameterized SQL (?) | Atomic Tx"]
        L5["AI Integration Layer<br/>services/ai_service.py<br/>Singleton Startup Loader + 1-row int64 DataFrame"]
    end

    subgraph FrozenAI["AI Freeze Boundary (Không chỉnh sửa)"]
        AIMod["ai_model.py<br/>load_model(), validate(), predict()"]
        Meta["models/model_metadata.json<br/>6 features int64 + observed_ranges"]
        PKL["models/decision_tree_entropy_sk172.pkl<br/>SHA-256 verified V1"]
        Figs["static/images/*.png & reports/v2/figures/*.png"]
    end

    DB[("SQLite Database<br/>users | candidates | predictions (1:1)")]

    User <-->|"HTTP / Form POST + CSRF + Signed Cookie"| L2
    L2 -->|"Render HTML (auto-escaped)"| L1
    L2 --> L3
    L3 --> L4
    L3 --> L5
    L4 <-->|"SQLite3 Connection / Tx"| DB
    L5 -->|"load_model() 1 lần khi startup<br/>predict(model, frame) khi tạo hồ sơ"| AIMod
    AIMod --> Meta
    AIMod --> PKL
    L3 -.->|"Read-only metrics & figures"| Meta
    L3 -.->|"Allowlisted 4 PNG charts"| Figs
```

### 4.2. Sequence Diagram — Đăng nhập (`GET/POST /login` & Kiểm tra `Session / is_active`)

```mermaid
sequenceDiagram
    autonumber
    actor U as HR / Admin
    participant C as Auth Controller (/login)
    participant CSRF as CSRF Guard
    participant AS as auth_service
    participant DB as SQLite (users)

    U->>C: GET /login
    C->>CSRF: Lấy hoặc tạo session["_csrf_token"] khi render form
    C-->>U: 200 OK (login.html + hidden csrf_token)

    U->>C: POST /login (username, password, csrf_token)
    C->>CSRF: Kiểm tra hmac.compare_digest(form_token, session_token)
    alt Thiếu hoặc sai csrf_token
        CSRF-->>C: Invalid CSRF
        C-->>U: 403 Forbidden (errors/403.html)
    else CSRF hợp lệ
        C->>AS: authenticate_user(username, password)
        AS->>DB: SELECT id, username, password_hash, role, is_active FROM users WHERE username = ?
        DB-->>AS: User row hoặc None
        alt Không tồn tại hoặc sai password_hash
            AS-->>C: AuthFailed
            C-->>U: 401 Unauthorized + Flash lỗi chung (login.html)
        else Đúng mật khẩu nhưng is_active == 0
            AS-->>C: AccountDisabled
        C-->>U: 401 Unauthorized + Flash lỗi chung
        else Đúng mật khẩu và is_active == 1
            AS-->>C: User object
        C->>C: session.clear(), gán session["user_id"], xoay vòng session["_csrf_token"]
            C-->>U: 302 Found -> /dashboard
        end
    end

    Note over U,DB: Trên mọi request bảo vệ tiếp theo: before_request truy vấn lại is_active.<br/>Nếu is_active == 0 hoặc user bị xóa -> session.clear() + 302 -> /login.
```

### 4.3. Sequence Diagram — Nhập hồ sơ, Dự đoán AI & Lưu CSDL (`Predict + Save + Redirect /result`)

```mermaid
sequenceDiagram
    autonumber
    actor U as HR / Admin (Đã login, is_active=1)
    participant C as Candidate Controller (/candidates/new)
    participant VS as validation_service
    participant CS as candidate_service
    participant AI as ai_service (Singleton)
    participant Mod as ai_model.py (.pkl đã load sẵn)
    participant DB as SQLite (candidates + predictions)

    U->>C: POST /candidates/new (candidate_code, display_name, 6 int fields, notes, csrf_token)
    Note over C: Auth Guard (is_active=1) & CSRF Guard đã vượt qua
    C->>VS: validate_candidate_input(request.form)
    alt Lỗi kiểu int64, ngoài miền [lo, hi], thiếu trường hoặc sai độ dài text
        VS-->>C: ValidationError (danh sách lỗi theo từng trường)
        C-->>U: 400 Bad Request (render lại new.html giữ dữ liệu đã nhập + lỗi)
    else Đầu vào hợp lệ
        VS-->>C: clean_data (6 features int64 + metadata hồ sơ)
        C->>CS: create_and_predict_candidate(clean_data, current_user.id, model)
        CS->>DB: Kiểm tra tồn tại candidate_code = ?
        alt Trùng candidate_code
            CS-->>C: DuplicateCodeError
            C-->>U: 400 Bad Request (new.html + báo trùng mã hồ sơ)
        else Mã hồ sơ chưa tồn tại
            CS->>AI: predict_candidate(model, 6 int64 features)
            AI->>AI: Tạo DataFrame 1 dòng đúng thứ tự META["features"], dtype="int64"
            AI->>Mod: ai_model.predict(singleton_model, frame)
            Mod->>Mod: ai_model.validate(frame) -> model.predict(frame)
            Mod-->>AI: ["Not Hired"] hoặc ["Hired"]
            AI-->>CS: (predicted_label 0|1, label_text, model_version/name/sha256)

            CS->>DB: BEGIN TRANSACTION
            CS->>DB: INSERT INTO candidates (..., review_status='pending_review', created_by=?)
            DB-->>CS: candidate_id
            CS->>DB: INSERT INTO predictions (candidate_id, predicted_label, label_text, ..., predicted_by=?)
            alt Lỗi SQL / IntegrityError
                CS->>DB: ROLLBACK
                CS-->>C: PersistenceError / DuplicateCodeError
            else Ghi thành công cả 2 bảng
                CS->>DB: COMMIT
                CS-->>C: candidate_id
                C-->>U: 302 Found -> /candidates/{candidate_id}/result
                U->>C: GET /candidates/{candidate_id}/result
                C->>DB: SELECT c.*, p.* FROM candidates c JOIN predictions p ON p.candidate_id = c.id WHERE c.id = ?
                C-->>U: 200 OK (result.html: nhãn mô phỏng, 6 đầu vào, cảnh báo học thuật, 0% giả tạo)
            end
        end
    end
```

### 4.4. Flowchart — Luồng xử lý lỗi & Bảo mật (`400 / 401 / 403 / 404 / 500`, `CSRF`, `302`)

```mermaid
flowchart TD
    Req["HTTP Request đến Flask"] --> IsPublic{"Route công khai?<br/>(/, /login, /static)"}

    IsPublic -->|"Không (Route bảo vệ)"| HasSession{"Có session['user_id']?"}
    HasSession -->|"Không"| RedirLogin["302 Redirect -> /login"]
    HasSession -->|"Có"| CheckActive{"DB: user tồn tại &<br/>is_active == 1?"}
    CheckActive -->|"Không"| ClearRedir["session.clear()<br/>302 Redirect -> /login"]
    CheckActive -->|"Có"| IsPost

    IsPublic -->|"Có (/login POST hoặc GET)"| IsPost{"Method == POST?"}

    IsPost -->|"Có"| CheckCSRF{"csrf_token hợp lệ?<br/>(hmac.compare_digest)"}
    CheckCSRF -->|"Không"| Err403["403 Forbidden<br/>(errors/403.html)"]
    CheckCSRF -->|"Có"| CheckAuthz

    IsPost -->|"Không (GET)"| RouteExec

    CheckAuthz{"Route yêu cầu quyền đặc biệt?<br/>(VD: /delete -> admin hoặc owner)"}
    CheckAuthz -->|"Không đủ quyền"| Err403
    CheckAuthz -->|"Đủ quyền / Không yêu cầu thêm"| RouteExec["Thực thi Controller & Service"]

    RouteExec -->|"Sai login / is_active=0 ở /login"| Err401["401 Unauthorized<br/>(login.html + flash)"]
    RouteExec -->|"Sai validation int64/range/enum<br/>hoặc trùng candidate_code"| Err400["400 Bad Request<br/>(Form kèm lỗi hoặc errors/400.html)"]
    RouteExec -->|"Không tìm thấy candidate_id<br/>hoặc URL không tồn tại"| Err404["404 Not Found<br/>(errors/404.html)"]
    RouteExec -->|"Ngoại lệ hệ thống / DB / AI<br/>không mong muốn"| LogAnd500["Ghi log nội bộ đã lọc dữ liệu nhạy cảm<br/>500 Internal Server Error<br/>(errors/500.html, không lộ stack trace)"]
    RouteExec -->|"Thành công"| OKResp["200 OK (HTML) hoặc 302 Redirect (PRG)"]
```

---

## 5. Hợp đồng Route Đầy đủ (Route Contract)

### 5.1. Quy tắc Chung cho Toàn bộ Routes

1. **Phân biệt Lỗi Auth vs Authz vs CSRF (khớp `00_SHARED_CONTRACT.md` §5):**
   - **Chưa đăng nhập** truy cập route bảo vệ (`GET` hoặc `POST` có session hết hạn/thiếu cookie) → `302 Found` chuyển hướng tới `/login` (kèm flash nhắc đăng nhập).
   - **Tài khoản bị vô hiệu hóa (`is_active = 0`):**
     - Nếu bị khóa khi đăng nhập → `401 Unauthorized` với cùng thông báo chung như sai mật khẩu.
     - Khi đang giữ session hợp lệ trước đó nhưng DB đã đổi `is_active = 0` → `session.clear()` + `302 Found` chuyển hướng về `/login`.
   - **Thiếu hoặc sai `csrf_token`** trên mọi `POST` thay đổi trạng thái (`/login`, `/logout`, `/candidates/new`, `/candidates/<id>/review`, `/candidates/<id>/delete`) → `403 Forbidden` (kiểm tra trước khi xử lý nghiệp vụ; ngoại lệ duy nhất: nếu người dùng chưa đăng nhập gửi `POST` vào route bảo vệ như `/logout` hay `/candidates/new`, Auth Guard chạy trước trả `302 -> /login` để tránh kẹt trang lỗi 403 khi hết phiên).
   - **Không đủ quyền (Authorization)** khi đã đăng nhập (VD: tài khoản `hr` gọi `POST /candidates/<id>/delete` của hồ sơ do người khác tạo hoặc `created_by IS NULL`) → `403 Forbidden`.
2. **Quy tắc Parsing & Server-side Validation Chuẩn (`int64`):**
   - Mọi trường số nguyên trên form được gửi dưới dạng chuỗi (`application/x-www-form-urlencoded`).
   - Hàm `parse_strict_int(raw, field, lo, hi)`:
     - Yêu cầu mỗi trường số xuất hiện đúng một lần và khớp `re.fullmatch(r"[0-9]+", raw.strip())`. Từ chối thiếu, rỗng, dấu, số thập phân, ký pháp mũ, NaN và Infinity. Lỗi chuyển đổi, kể cả chuỗi quá dài, trả `400`.
     - Ép kiểu Python `int` rồi kiểm tra `lo <= val <= hi`, cuối cùng bảo đảm biểu diễn được dưới `numpy.int64` (`-2^63 .. 2^63 - 1`) trước khi đưa vào `pandas.DataFrame(dtype="int64")`.
3. **Hợp đồng Truy vấn SQLite `1:1` & `updated_at`:**
   - `candidates c INNER JOIN predictions p ON p.candidate_id = c.id` trả tối đa một dòng mỗi hồ sơ. Giao dịch tạo cặp mới đảm bảo đủ hai dòng. Khi kiểm tra toàn vẹn phải dùng LEFT JOIN tìm `p.id IS NULL`.
   - Mọi câu lệnh `UPDATE` trên `candidates` hoặc `users` bắt buộc gán `updated_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now')`.

### 5.2. Bảng Tóm tắt Route Contract

| STT | Route | Method | Auth / Role / `is_active` | CSRF | Đầu vào chính | Đầu ra / Redirect | Mã HTTP | FR |
|---:|---|---|---|---|---|---|---|---|
| 1 | `/` | `GET` | Công khai (tự kiểm tra session + `is_active=1`) | Không | — | `302` → `/dashboard` hoặc `/login` | `302` | `FR-01` |
| 2 | `/login` | `GET`, `POST` | Công khai (`POST` kiểm tra `is_active=1` của user) | `POST`: Có | `username`, `password`, `csrf_token` | `GET`: `login.html`; `POST` đúng: `302` → `/dashboard`; sai/khóa: `401` | `200`, `302`, `401`, `403` | `FR-01` |
| 3 | `/logout` | `POST` | Có (`hr`/`admin`, `is_active=1`) | Có | `csrf_token` | Xóa session, `302` → `/login` | `302`, `403` | `FR-01` |
| 4 | `/dashboard` | `GET` | Có (`hr`/`admin`, `is_active=1`) | Không | — | Render `dashboard.html` (KPI, phân bố nhãn & review, 5 hồ sơ mới) | `200`, `302` | `FR-02` |
| 5 | `/candidates/new` | `GET`, `POST` | Có (`hr`/`admin`, `is_active=1`) | `POST`: Có | `candidate_code`, `display_name`, 6 trường int, `notes`, `csrf_token` | `GET`: `new.html`; `POST` hợp lệ: dự đoán + lưu DB nguyên tử, `302` → `/candidates/<id>/result` | `200`, `302`, `400`, `403`, `500` | `FR-03`..`FR-06` |
| 6 | `/candidates/<int:candidate_id>/result` | `GET` | Có (`hr`/`admin`, `is_active=1`) | Không | Path: `candidate_id` | Render `result.html` (nhãn `0`/`1`, cảnh báo học thuật, 6 đầu vào, không có `%`) | `200`, `302`, `404` | `FR-05` |
| 7 | `/candidates` | `GET` | Có (`hr`/`admin`, `is_active=1`) | Không | Query: `q`, `predicted_label`, `review_status`, `page` | Render `list.html` (bảng hồ sơ `1:1` có lọc & phân trang) | `200`, `302`, `400` | `FR-07` |
| 8 | `/candidates/<int:candidate_id>` | `GET` | Có (`hr`/`admin`, `is_active=1`) | Không | Path: `candidate_id` | Render `detail.html` (6 trường, nhãn AI tách biệt, form review HR) | `200`, `302`, `404` | `FR-05`, `FR-07` |
| 9 | `/candidates/<int:candidate_id>/review` | `POST` | Có (`hr`/`admin`, `is_active=1`) | Có | `review_status`, `notes`, `csrf_token` | Cập nhật `review_status`, `notes`, `updated_at`, `302` → `/candidates/<id>` | `302`, `400`, `403`, `404` | `FR-07` |
| 10 | `/candidates/<int:candidate_id>/delete` | `POST` | Có (`admin` hoặc `created_by == current_user.id`, `is_active=1`) | Có | `csrf_token` | Xóa `candidates` (cascade `predictions`), `302` → `/candidates` | `302`, `403`, `404` | `FR-07` |
| 11 | `/model-analysis` | `GET` | Có (`hr`/`admin`, `is_active=1`) | Không | — | Render `model_analysis.html` (V1/V2 metrics, Test vs CV, 4 ảnh PNG) | `200`, `302` | `FR-08` |
| 12 | Error Handlers | `*` | Toàn cục | — | — | Render `errors/400.html`, `403.html`, `404.html`, `500.html` | `400`, `403`, `404`, `500` | `FR-09` |

---

### 5.3. Đặc tả Chi tiết Từng Route

#### Route 1: `GET /` (Entry Redirect)
- **Auth / Role / `is_active`:** Công khai. Kiểm tra `session.get("user_id")`; nếu có, đối chiếu `users.is_active = 1`.
- **CSRF:** Không áp dụng (`GET`).
- **Đầu vào:** Không có.
- **Xử lý & SQL:** Nếu hợp lệ → chuyển hướng `/dashboard`; nếu chưa đăng nhập hoặc `is_active = 0` → `session.clear()` và chuyển hướng `/login`.
- **Đầu ra & Status Code:** `302 Found` (`Location: /dashboard` hoặc `/login`).

#### Route 2: `GET /login` và `POST /login`
- **Auth / Role / `is_active`:** Công khai. Nếu người dùng đã đăng nhập hợp lệ (`is_active = 1`) vào `GET /login` → `302` sang `/dashboard`.
- **CSRF:**
  - `GET /login` hiển thị form dùng `csrf_token()`, lấy hoặc tạo `session["_csrf_token"]`.
  - `POST /login`: **Bắt buộc** kiểm tra `csrf_token`; sai/thiếu → `403 Forbidden`.
- **Schema đầu vào (`POST`, `application/x-www-form-urlencoded`) & Validation:**
  - `username`: `str`, `strip()`, độ dài `3 .. 50` (nếu rỗng hoặc ngoài biên → `401` kèm thông báo chung, không gợi ý cấu trúc tài khoản).
  - `password`: `str`, không rỗng (`len(password) >= 1`, tối đa `128` ký tự để tránh DoS băm mật khẩu quá dài).
  - `csrf_token`: `str`, bắt buộc khớp `session["_csrf_token"]`.
- **Truy vấn SQLite:**
  ```sql
  SELECT id, username, password_hash, role, is_active
  FROM users
  WHERE username = ?;
  ```
- **Xử lý & Đầu ra:**
  - `GET`: `200 OK`, render `login.html`.
  - `POST` hợp lệ (`check_password_hash` đúng và `is_active == 1`): xóa session cũ (`session.clear()` chống Session Fixation), gán `session["user_id"] = user["id"]`, xoay vòng `_csrf_token`, flash chào mừng, trả `302 Found` → `/dashboard`.
  - `POST` sai mật khẩu / không tìm thấy user / `is_active == 0`: ghi log cảnh báo bảo mật (không log mật khẩu), trả `401 Unauthorized` và render lại `login.html` với flash lỗi an toàn (giữ `username` đã trim, xóa trống trường `password`).
  - `POST` thiếu/sai CSRF: `403 Forbidden`.

#### Route 3: `POST /logout`
- **Auth / Role / `is_active`:** Bắt buộc đăng nhập (`hr` hoặc `admin`, `is_active = 1`). Chưa đăng nhập → `302` → `/login`.
- **CSRF:** **Bắt buộc** kiểm tra `csrf_token`; thiếu/sai → `403 Forbidden`.
- **Đầu vào:** `csrf_token` (`POST` form). Tuyệt đối không dùng `GET /logout` để tránh CSRF qua thẻ `<img>`/`<a>`.
- **Đầu ra & Status Code:** `session.clear()`, flash *"Đã đăng xuất khỏi hệ thống"*, `302 Found` → `/login` (hoặc `403` nếu lỗi CSRF).

#### Route 4: `GET /dashboard`
- **Auth / Role / `is_active`:** Bắt buộc (`hr`/`admin`, `is_active = 1`). Chưa đăng nhập → `302` → `/login`.
- **CSRF:** Không áp dụng (`GET`).
- **Đầu vào:** Không có.
- **Truy vấn SQLite (`1:1` JOIN chuẩn):**
  1. Tổng hợp KPI & phân bố nhãn AI:
     ```sql
     SELECT
       COUNT(c.id) AS total_candidates,
       COALESCE(SUM(CASE WHEN p.predicted_label = 1 THEN 1 ELSE 0 END), 0) AS hired_count,
       COALESCE(SUM(CASE WHEN p.predicted_label = 0 THEN 1 ELSE 0 END), 0) AS not_hired_count,
       COALESCE(SUM(CASE WHEN c.review_status = 'pending_review' THEN 1 ELSE 0 END), 0) AS pending_count,
       COALESCE(SUM(CASE WHEN c.review_status = 'reviewed' THEN 1 ELSE 0 END), 0) AS reviewed_count,
       COALESCE(SUM(CASE WHEN c.review_status = 'shortlisted' THEN 1 ELSE 0 END), 0) AS shortlisted_count,
       COALESCE(SUM(CASE WHEN c.review_status = 'rejected_manual' THEN 1 ELSE 0 END), 0) AS rejected_manual_count
     FROM candidates c
     INNER JOIN predictions p ON p.candidate_id = c.id;
     ```
  2. 5 hồ sơ mới nhất:
     ```sql
     SELECT
       c.id, c.candidate_code, c.display_name, c.education_level, c.experience_years, c.review_status, c.created_at,
       p.predicted_label, p.label_text
     FROM candidates c
     INNER JOIN predictions p ON p.candidate_id = c.id
     ORDER BY c.created_at DESC, c.id DESC
     LIMIT 5;
     ```
- **Đầu ra & Status Code:** `200 OK`, render `dashboard.html`.

#### Route 5: `GET /candidates/new` và `POST /candidates/new`
- **Auth / Role / `is_active`:** Bắt buộc (`hr`/`admin`, `is_active = 1`). Chưa đăng nhập → `302` → `/login`.
- **CSRF:** `POST` **bắt buộc** có `csrf_token` hợp lệ (`403 Forbidden` nếu thiếu/sai).
- **Schema đầu vào (`POST`, `application/x-www-form-urlencoded`) & Server-side Validation:**

  | Tên trường Form | Kiểu đích | Ràng buộc Server-side Validation | Ánh xạ cột DB / `ai_model.py` |
  |---|---|---|---|
| `candidate_code` | `str` (`TEXT`) | Sau khi bỏ khoảng trắng hai đầu, mã phải khớp toàn bộ `[A-Za-z0-9_-]{3,20}`, duy nhất không phân biệt hoa thường ASCII | `candidates.candidate_code` (không đưa vào AI) |
  | `display_name` | `str` (`TEXT`) | `strip()`, độ dài `2 .. 100`, tên giả lập phi PII | `candidates.display_name` (KHÔNG đưa vào AI) |
  | `education_level` | `int64` (`INTEGER`) | Số nguyên nghiêm ngặt trong `[1, 4]` | `candidates.education_level` → `EducationLevel` |
  | `experience_years` | `int64` (`INTEGER`) | Số nguyên nghiêm ngặt trong `[0, 15]` | `candidates.experience_years` → `ExperienceYears` |
  | `previous_companies` | `int64` (`INTEGER`) | Số nguyên nghiêm ngặt trong `[1, 5]` | `candidates.previous_companies` → `PreviousCompanies` |
  | `interview_score` | `int64` (`INTEGER`) | Số nguyên nghiêm ngặt trong `[0, 100]` | `candidates.interview_score` → `InterviewScore` |
  | `skill_score` | `int64` (`INTEGER`) | Số nguyên nghiêm ngặt trong `[0, 100]` | `candidates.skill_score` → `SkillScore` |
  | `personality_score` | `int64` (`INTEGER`) | Số nguyên nghiêm ngặt trong `[0, 100]` | `candidates.personality_score` → `PersonalityScore` |
  | `notes` | `str` (`TEXT`) | Tùy chọn, `strip()`, độ dài `0 .. 1000` (mặc định `""`) | `candidates.notes` (KHÔNG đưa vào AI) |
  | `csrf_token` | `str` | Khớp session CSRF token | — |

- **Luồng thực thi `POST /candidates/new`:**
  1. Validate dữ liệu; nếu có bất kỳ lỗi nào hoặc trùng `candidate_code` → trả **`400 Bad Request`**, render lại `candidates/new.html` kèm thông báo lỗi cụ thể theo từng trường và giữ lại dữ liệu người dùng vừa nhập.
2. `ai_service.predict_candidate(model, validated_features)` dựng một dòng theo metadata. Gọi `ai_model.predict(model, frame)` → `list[str]`. Với một hồ sơ, lấy đúng một nhãn rồi ánh xạ `Not Hired` → `0`, `Hired` → `1`. Lỗi AI trả `500` trước khi ghi.
  3. Mở giao dịch nguyên tử SQLite (`BEGIN` .. `COMMIT`):
     ```sql
     INSERT INTO candidates (
       candidate_code, display_name,
       education_level, experience_years, previous_companies,
       interview_score, skill_score, personality_score,
       review_status, notes, created_by
     ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending_review', ?, ?);

     INSERT INTO predictions (
       candidate_id, predicted_label, label_text,
       model_version, model_name, model_sha256, predicted_by
     ) VALUES (?, ?, ?, ?, ?, ?, ?);
     ```
4. Chỉ redirect `302` tới `/candidates/<int:candidate_id>/result` sau COMMIT. Bất kỳ lỗi ghi nào đều rollback, kể cả trùng mã đồng thời (`400`). Các lỗi DB khác trả `500`.
- **Mã HTTP trả về:** `GET`: `200`; `POST`: `302` (thành công), `400` (validation/trùng mã), `403` (lỗi CSRF), `500` (lỗi hệ thống bất ngờ, rollback giao dịch).

#### Route 6: `GET /candidates/<int:candidate_id>/result`
- **Auth / Role / `is_active`:** Bắt buộc (`hr`/`admin`, `is_active = 1`). Chưa đăng nhập → `302` → `/login`.
- **CSRF:** Không áp dụng (`GET`).
- **Đầu vào:** Path parameter `candidate_id` (`int > 0`; kiểu không phải số nguyên bị Flask router từ chối `404`).
- **Truy vấn SQLite (`1:1` JOIN chuẩn):**
  ```sql
  SELECT
    c.id, c.candidate_code, c.display_name,
    c.education_level, c.experience_years, c.previous_companies,
    c.interview_score, c.skill_score, c.personality_score,
    c.review_status, c.notes, c.created_at,
    p.predicted_label, p.label_text, p.model_version, p.model_name, p.model_sha256, p.predicted_at
  FROM candidates c
  INNER JOIN predictions p ON p.candidate_id = c.id
  WHERE c.id = ?;
  ```
- **Đầu ra & Status Code:**
  - Tồn tại: `200 OK`, render `candidates/result.html` gồm: nhãn phân loại mô phỏng (`0 — Not Hired` hoặc `1 — Hired`), banner cảnh báo học thuật bắt buộc, bảng tóm tắt 6 thuộc tính đã nhập, liên kết chuyển tiếp sang `/candidates/<id>` (chi tiết & xét duyệt HR) và `/candidates/new` (nhập hồ sơ mới). **Tuyệt đối không hiển thị `% phù hợp`**.
  - Không tồn tại: `404 Not Found` (`errors/404.html`).

#### Route 7: `GET /candidates`
- **Auth / Role / `is_active`:** Bắt buộc (`hr`/`admin`, `is_active = 1`). Chưa đăng nhập → `302` → `/login`.
- **CSRF:** Không áp dụng (`GET`).
- **Query Parameters & Validation:**
  - `q` tùy chọn, trim, tối đa 100 ký tự. Tìm chuỗi con trên mã hoặc tên bằng `LIKE ?` có `ESCAPE` cho dấu gạch chéo ngược, `%` và `_`. Để so khớp tiếng Việt không phân biệt hoa thường, chuẩn hóa hai phía bằng cùng hàm `str.lower` đăng ký trên kết nối SQLite. Không dựa vào NOCASE cho Unicode.
  - `predicted_label`: tùy chọn, chỉ nhận `""`, `"0"`, `"1"`. Nếu giá trị khác → `400 Bad Request` (hoặc chuẩn hóa an toàn; theo hợp đồng route chuẩn chặt, giá trị giả mạo ngoài tập hợp lệ trả `400`).
  - `review_status`: tùy chọn, chỉ nhận `""` hoặc một trong `{"pending_review", "reviewed", "shortlisted", "rejected_manual"}`. Giá trị ngoài enum → `400 Bad Request`.
  - `page`: tùy chọn, số nguyên dương `>= 1` (mặc định `1`, `per_page = 6`). Nếu không phải số nguyên dương hợp lệ → `400 Bad Request`.
- **Truy vấn SQLite (`1:1` JOIN + đếm tổng phân trang):**
  - Mệnh đề `WHERE` lắp ghép từ điều kiện tĩnh đã xác thực, toàn bộ giá trị truyền qua `?`.
  - Sắp xếp mặc định: `ORDER BY c.created_at DESC, c.id DESC LIMIT ? OFFSET ?`.
- **Đầu ra & Status Code:** `200 OK`, render `candidates/list.html`; `400 Bad Request` nếu tham số lọc/trang sai định dạng; `302` nếu chưa đăng nhập.

#### Route 8: `GET /candidates/<int:candidate_id>`
- **Auth / Role / `is_active`:** Bắt buộc (`hr`/`admin`, `is_active = 1`). Chưa đăng nhập → `302` → `/login`.
- **CSRF** — GET không yêu cầu token. Dùng `csrf_token()` cho hai form POST tới `/candidates/<int:candidate_id>/review` và `/candidates/<int:candidate_id>/delete`.
- **Đầu vào:** Path parameter `candidate_id`.
- **Truy vấn SQLite (`1:1` JOIN chuẩn kèm tên người tạo):**
  ```sql
  SELECT
    c.*, u.username AS created_by_username,
    p.predicted_label, p.label_text, p.model_version, p.model_name, p.model_sha256, p.predicted_at
  FROM candidates c
  INNER JOIN predictions p ON p.candidate_id = c.id
  LEFT JOIN users u ON u.id = c.created_by
  WHERE c.id = ?;
  ```
- **Đầu ra & Status Code:**
  - `200 OK`: render `candidates/detail.html` (hiển thị tách biệt khối **Kết quả mô phỏng AI chỉ đọc** và khối **Form xét duyệt độc lập của HR**; chỉ hiển thị nút Xóa nếu `current_user.role == 'admin'` hoặc `c.created_by == current_user.id`).
  - `404 Not Found`: nếu `candidate_id` không tồn tại.

#### Route 9: `POST /candidates/<int:candidate_id>/review`
- **Auth / Role / `is_active`:** Bắt buộc (`hr`/`admin`, `is_active = 1`). Chưa đăng nhập → `302` → `/login`.
- **CSRF:** **Bắt buộc** kiểm tra `csrf_token`; thiếu/sai → `403 Forbidden`.
- **Schema đầu vào & Validation:**
  - Path: `candidate_id` (`int`).
  - `review_status`: bắt buộc, thuộc `{"pending_review", "reviewed", "shortlisted", "rejected_manual"}`.
  - `notes`: tùy chọn, `strip()`, độ dài `0 .. 1000`.
  - `csrf_token`: bắt buộc khớp session.
- **Truy vấn SQLite (Gán tường minh `updated_at`):**
  1. Kiểm tra tồn tại `SELECT id FROM candidates WHERE id = ?;` (nếu không có → `404`).
  2. Cập nhật độc lập với `predictions`:
     ```sql
     UPDATE candidates
     SET review_status = ?,
         notes = ?,
         updated_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now')
     WHERE id = ?;
     ```
- **Đầu ra & Status Code:**
  - Thành công: flash xác nhận, `302 Found` → `/candidates/<candidate_id>`.
  - Sai enum `review_status` hoặc `notes > 1000` ký tự: `400 Bad Request` (render lại `detail.html` kèm lỗi hoặc `errors/400.html`).
  - Thiếu/sai CSRF: `403 Forbidden`.
  - Không tồn tại `candidate_id`: `404 Not Found`.

#### Route 10: `POST /candidates/<int:candidate_id>/delete`
- **Auth / Role / `is_active`:** Bắt buộc đăng nhập (`is_active = 1`). **Kiểm tra quyền sở hữu/vai trò:** chỉ cho phép khi `current_user.role == 'admin'` **HOẶC** (`candidate.created_by is not None` và `candidate.created_by == current_user.id`).
- **CSRF:** **Bắt buộc** kiểm tra `csrf_token`; thiếu/sai → `403 Forbidden`.
- **Đầu vào:** Path `candidate_id`, Form `csrf_token`.
- **Thứ tự kiểm tra & SQLite:**
  1. Auth Guard (`302` → `/login` nếu chưa login/`is_active=0`).
  2. CSRF Guard (`403` nếu sai/thiếu token).
  3. Truy vấn `SELECT id, candidate_code, created_by FROM candidates WHERE id = ?;` → nếu không tồn tại trả **`404 Not Found`**.
  4. Kiểm tra quyền: nếu `current_user.role != 'admin'` và `row["created_by"] != current_user.id` → trả **`403 Forbidden`**.
  5. Thực thi xóa (với `PRAGMA foreign_keys = ON;`, bản ghi `predictions` liên kết bị xóa theo `ON DELETE CASCADE`):
     ```sql
     DELETE FROM candidates WHERE id = ?;
     ```
- **Đầu ra & Status Code:** Flash xác nhận đã xóa hồ sơ, `302 Found` → `/candidates`; `403` nếu không đủ quyền/sai CSRF; `404` nếu không tồn tại.

#### Route 11: `GET /model-analysis`
- **Auth / Role / `is_active`:** Bắt buộc (`hr`/`admin`, `is_active = 1`). Chưa đăng nhập → `302` → `/login`.
- **CSRF:** Không áp dụng (`GET`).
- **Đầu vào:** Không có.
- **Xử lý (Read-only):**
  - Đọc thông số cấu hình từ `ai_model.META` (`depth=7`, `leaves=72`, `criterion="entropy"`, `class_weight="balanced"`, `sha256`, `importance`).
  - Cung cấp bảng chỉ số đã xác minh từ `00_SHARED_CONTRACT.md` §2 (tách biệt **Historical Test 300 mẫu**, **5-Fold Outer CV 1.200 mẫu Train**, **V2 đối chứng**, **Dummy**, **Baseline**, kèm ghi chú FS08 dùng `RecruitmentStrategy` không thuộc form web).
  - Liên kết 4 biểu đồ PNG (`cay_quyet_dinh.png`, `muc_do_quan_trong.png`, `learning_curve.png`, `ty_le_nhan.png`).
- **Đầu ra & Status Code:** `200 OK`, render `model_analysis.html`.

#### Error Handlers Toàn cục (`400`, `403`, `404`, `500`)
- **`400 Bad Request`:** Render `errors/400.html` (HTTP `400`) khi tham số đầu vào/query không hợp lệ ở các route không gắn form hoặc payload hỏng.
- **`403 Forbidden`:** Render `errors/403.html` (HTTP `403`) khi vi phạm CSRF hoặc phân quyền xóa hồ sơ.
- **`404 Not Found`:** Render `errors/404.html` (HTTP `404`) khi URL không khớp hoặc `candidate_id` không tồn tại.
- **`500 Internal Server Error`:** Ghi full traceback vào server logger nội bộ, rollback kết nối DB hiện hành nếu còn mở giao dịch, trả HTTP `500` với `errors/500.html` hoàn toàn sạch (**tuyệt đối không** hiển thị traceback, câu lệnh SQL, đường dẫn file server hay biến môi trường).

---

## 6. Thiết kế Bảo mật Tối thiểu & Vận hành Cục bộ

Dù là ứng dụng demo học thuật chạy cục bộ, kiến trúc Giai đoạn 11–15 bắt buộc áp dụng đầy đủ các lớp phòng vệ tối thiểu sau:

### 6.1. Băm Mật khẩu (Password Hashing)
- Sử dụng `werkzeug.security.generate_password_hash()` (thuật toán mặc định `scrypt` hoặc `pbkdf2:sha256` kèm salt ngẫu nhiên) và `werkzeug.security.check_password_hash()`.
- CSDL chỉ lưu `password_hash`, tuyệt đối không lưu mật khẩu thô.
- **Không hardcode mật khẩu thật hoặc mật khẩu tài khoản seed trong mã nguồn Flask (`app.py`/`config.py`/`routes/`).** Khi khởi tạo tài khoản demo (`hr_demo`, `admin_demo`) trong Giai đoạn 11–15, sử dụng script CLI khởi tạo cục bộ đọc mật khẩu từ biến môi trường (`DEMO_HR_PASSWORD`, `DEMO_ADMIN_PASSWORD`) hoặc nhập tương tác/sinh ngẫu nhiên khi dev.

### 6.2. Xác thực Session & Kiểm tra `is_active = 1` Liên tục
- Sử dụng Flask signed cookie session kết hợp kiểm tra phía server:
  - `SESSION_COOKIE_HTTPONLY = True` (chống JS đọc cookie qua `document.cookie`).
  - `SESSION_COOKIE_SAMESITE = "Lax"` (giảm thiểu CSRF liên trang).
  - `SESSION_COOKIE_SECURE = True` khi chạy sau HTTPS (cấu hình mặc định `False` chỉ khi chạy HTTP `127.0.0.1` cục bộ thông qua biến môi trường `SESSION_COOKIE_SECURE`).
  - `session.permanent = True` sau đăng nhập, `PERMANENT_SESSION_LIFETIME = timedelta(hours=8)`, `SESSION_REFRESH_EACH_REQUEST = True`. Kiểm thử thời hạn khi triển khai.
- Dữ liệu xác thực trong session chỉ gồm `user_id` và `_csrf_token`. Tra vai trò từ DB mỗi request bảo vệ.
- `before_request` nạp `g.current_user` từ DB theo `user_id`. Phiên không hợp lệ phải được xóa. Chỉ chuyển hướng tới `/login` trên route bảo vệ để tránh vòng lặp ở trang đăng nhập.

### 6.3. Bảo vệ CSRF (Cross-Site Request Forgery)
- Helper lấy `session["_csrf_token"]`, chỉ tạo bằng `secrets.token_urlsafe(32)` khi chưa có lúc render. Không tự tạo token khi kiểm tra POST.
- Cung cấp hàm Jinja2 global `csrf_token()` để chèn vào `<input type="hidden" name="csrf_token" ...>` trong mọi form `POST`:
  1. `POST /login`
  2. `POST /logout`
  3. `POST /candidates/new`
  4. `POST /candidates/<int:candidate_id>/review`
  5. `POST /candidates/<int:candidate_id>/delete`
- Sau kiểm tra phiên trên route bảo vệ, yêu cầu đúng một trường `csrf_token`. Hai token phải là chuỗi ASCII không rỗng. Thiếu, sai định dạng hoặc `hmac.compare_digest` không khớp đều trả `403` trước nghiệp vụ. Đăng nhập thành công tạo lại token trong phiên mới. Đăng xuất xóa phiên.

### 6.4. Chống SQL Injection (Parameterized SQL)
- Toàn bộ thao tác `SELECT`, `INSERT`, `UPDATE`, `DELETE` trong `database/repositories.py` dùng **parameterized SQL (`?`)** của `sqlite3`.
- Các tham số lọc danh sách (`review_status`, `predicted_label`) được kiểm tra qua tập hằng số hợp lệ (whitelist) trước khi ghép điều kiện tĩnh; chuỗi tìm kiếm `q` truyền hoàn toàn qua tham số `?` với ký tự wildcard `%` thoát (`ESCAPE '\'`).

### 6.5. Server-side Validation Khớp `ai_model.validate()`
- Không bao giờ tin tưởng ràng buộc HTML5 (`min`, `max`, `type="number"`) hoặc JS phía trình duyệt.
- `validation_service.py` đọc trực tiếp miền giá trị `ai_model.META["observed_ranges"]` và thứ tự cột `ai_model.META["features"]`, ép kiểu số nguyên nghiêm ngặt `int64` trước khi tạo `DataFrame`.
- Trường bắt buộc rỗng, ngoài miền, lặp hoặc sai kiểu trả `400`. Ghi chú tùy chọn, tối đa 1.000 ký tự. Không nhận cột AI ngoài hợp đồng, nhãn và chủ sở hữu do máy chủ xác định.

### 6.6. Chống XSS & Security Headers
- Kích hoạt mặc định cơ chế auto-escaping của Jinja2 cho mọi biến `{{ ... }}` render ra HTML; cấm dùng filter `|safe` với mọi trường do người dùng nhập.
- Hook `after_request` bổ sung các HTTP Security Headers tối thiểu:
  - `X-Content-Type-Options: nosniff`
  - `X-Frame-Options: DENY`
  - `Referrer-Policy: same-origin`
  - `Content-Security-Policy: default-src 'self'; img-src 'self'; style-src 'self'; script-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'` (cho phép vận hành hoàn toàn offline không CDN).

### 6.7. Quản lý `SECRET_KEY` & Bí mật Môi trường (`config.py`)
- `SECRET_KEY` **bắt buộc** đọc từ biến môi trường `os.environ.get("SECRET_KEY")`.
- Tuyệt đối **không** đặt fallback chuỗi cố định (như `or "dev-secret"`) trong mã nguồn:
  - Khi chạy ở chế độ chặt/production (`APP_ENV=production` hoặc `FLASK_DEBUG=0` không bật cờ dev): nếu thiếu `SECRET_KEY` hoặc độ dài `< 32` ký tự → ném `RuntimeError` ngay khi khởi động (**fail-fast**).
  - Khi chạy demo/dev cục bộ (`APP_ENV=development` và không có `SECRET_KEY`): `config.py` có thể sinh khóa tạm thời trong RAM bằng `secrets.token_hex(32)` và ghi log cảnh báo rõ ràng (phiên cookie tự mất hiệu lực khi khởi động lại tiến trình).

### 6.8. Xử lý Lỗi An toàn & Vận hành Cục bộ
- **Không lộ Stack Trace:** Tắt `DEBUG=True` và tắt Werkzeug interactive debugger khi trình diễn demo; ngoại lệ chưa bắt đi qua handler `500`, ghi traceback vào file log/console phía server và chỉ hiển thị mã tham chiếu/thông báo chung cho người dùng.
- **Vận hành SQLite cục bộ:**
  - Khởi chạy Flask lắng nghe mặc định trên `127.0.0.1:5000` (không bind `0.0.0.0` ra mạng ngoài khi không cần thiết).
  - Bật `PRAGMA foreign_keys = ON;`, `PRAGMA journal_mode = WAL;`, `PRAGMA busy_timeout = 5000;` để giảm lỗi khóa file `database is locked` khi trình duyệt gửi các request đồng thời (ví dụ chuyển hướng và tải tài nguyên tĩnh).
  - Không lưu thông tin định danh cá nhân (PII) và giữ nguyên thông điệp minh bạch rằng đây là hệ thống mô phỏng học thuật sử dụng mô hình Decision Tree V1 đã đóng băng.
