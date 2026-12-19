# DecisionTree_Recruitment

> **Trạng thái mô hình AI V1:** `KEEP V1 · CONDITIONAL READY` (bảo toàn nguyên vẹn tệp `models/decision_tree_entropy_sk172.pkl`, SHA-256 `a5ca4e3107223c05f02075975abad4991ece4559195b67cc3076249be191490f`)  
> **Phạm vi:** Hệ thống web nội bộ **hỗ trợ quyết định** học thuật (Academic Decision-Support Demo) sử dụng dữ liệu mô phỏng phi định danh (Non-PII). Tuyệt đối **không** dùng để đánh giá, xếp hạng hay ra quyết định tuyển dụng ứng viên thật.

---

## 1. Giới thiệu dự án

`DecisionTree_Recruitment` là đồ án nghiên cứu và xây dựng ứng dụng web hỗ trợ phân tích hồ sơ ứng viên mô phỏng dựa trên thuật toán Cây quyết định (`DecisionTreeClassifier` tiêu chí `entropy`). Hệ thống kết hợp hai phần:

- **Phần nghiên cứu & đóng băng mô hình AI V1:** Khảo sát, huấn luyện, tối ưu và đối chứng mô hình trên tập dữ liệu tổng hợp `Predicting Hiring Decisions in Recruitment Data` (`1.500` dòng mô phỏng), chọn cấu hình `V1` ổn định nhất làm mô hình chuẩn đóng băng (`ai_model.py` + `models/decision_tree_entropy_sk172.pkl` + `models/model_metadata.json`).
- **Phần ứng dụng web Flask + SQLite + Jinja2:** Giao diện nội bộ dành cho vai trò `HR` và `Admin`, hỗ trợ nhập 6 thuộc tính số nguyên `int64`, chạy suy luận AI V1 theo thời gian thực, lưu trữ nguyên tử vào SQLite, và tách biệt hoàn toàn nhãn AI chỉ đọc khỏi quy trình xét duyệt độc lập của HR.

> **Nguyên tắc học thuật & đạo đức bắt buộc:**
> - Đây là công cụ **hỗ trợ quyết định** trên dữ liệu mô phỏng, **không phải** hệ thống tuyển dụng tự động.
> - Hồ sơ mới luôn khởi tạo ở trạng thái `pending_review` (`Chờ HR xem xét`). Nhãn AI `Hired (1)` / `Not Hired (0)` không bao giờ tự động tuyển dụng hay loại bỏ ứng viên.
> - Giá trị `predict_proba` (dạng thập phân `0.0000`–`1.0000`) là **tỷ lệ phân bố lớp thực nghiệm tại nút lá** của cây quyết định trên dữ liệu huấn luyện (có áp dụng `class_weight='balanced'`), **không phải** độ chính xác dự đoán, không phải điểm tin cậy và không phải tỷ lệ phù hợp của ứng viên.

---

## 2. Mục tiêu

1. Minh họa trực quan cách mô hình Cây quyết định phân loại nhị phân (`0: Not Hired`, `1: Hired`) từ 6 thuộc tính số nguyên đầu vào không chứa thông tin định danh cá nhân (Non-PII).
2. Tích hợp mô hình V1 đóng băng vào ứng dụng web 3 tầng (`routes/` → `services/` → `database/`) với kiểm tra toàn vẹn SHA-256 trước khi giải tuần tự hóa `.pkl` và kiểm tra chặt kiểu `int64` / miền quan sát.
3. Bảo đảm nguyên tắc **Human-in-the-loop**: mọi hồ sơ sau khi có nhãn dự đoán mô phỏng đều do nhân sự HR tự xem xét, ghi chú và quyết định trạng thái xét duyệt độc lập (`reviewed`, `shortlisted`, `rejected_manual`).
4. Cung cấp trang minh bạch mô hình (`/model-analysis`) trình bày trung thực cấu hình, ma trận nhầm lẫn, chỉ số 5-Fold Outer CV vs Historical Test, đối chứng `V2`/`FS08` và các giới hạn dữ liệu.

---

## 3. Chức năng chính

| Nhóm chức năng | Đường dẫn (Route) | Mô tả chi tiết |
|---|---|---|
| **Xác thực phiên nội bộ** | `/`, `/login`, `/logout` | Đăng nhập bằng `Werkzeug` password hash (`is_active == 1`), xoay vòng session & CSRF token khi đăng nhập; đăng xuất qua `POST` kèm CSRF và header `Cache-Control: no-store`. |
| **Bảng điều khiển KPI** | `/dashboard` | Thống kê tổng hồ sơ mô phỏng, phân bố nhãn `Hired (1)` / `Not Hired (0)`, tiến độ 4 trạng thái xét duyệt HR và danh sách 5 hồ sơ gần nhất. |
| **Nhập hồ sơ & Dự đoán AI V1** | `/candidates/new` | Kiểm tra hợp lệ `int64` và miền quan sát 6 thuộc tính, gọi `DecisionTreePredictor.predict_structured()`, ghi nguyên tử 1:1 vào bảng `candidates` và `predictions`, chuyển hướng PRG sang trang kết quả. |
| **Trang kết quả dự đoán** | `/candidates/<id>/result` | Hiển thị nhãn dự đoán `0/1`, `prediction_status`, phiên bản mô hình `V1`, 6 giá trị đầu vào và tỷ lệ lớp tại nút lá `predict_proba` dạng thập phân (`0.0000`–`1.0000`, chỉ đọc, không lưu SQLite). |
| **Tra cứu, lọc & phân trang** | `/candidates` | Tìm kiếm theo mã/tên giả lập (`ESCAPE '\'`), lọc theo `predicted_label` (`0`/`1`) và `review_status`, phân trang (`6` hồ sơ/trang). |
| **Chi tiết & Xét duyệt HR** | `/candidates/<id>`, `/candidates/<id>/review` | Tách biệt 2 khối: **Khối 1** (nhãn AI V1 chỉ đọc) và **Khối 2** (biểu mẫu cập nhật `review_status` & `notes` độc lập của HR). |
| **Xóa hồ sơ theo phân quyền** | `/candidates/<id>/delete` | `admin` có quyền xóa mọi hồ sơ; `hr` chỉ được xóa hồ sơ do chính mình tạo (`created_by == current_user.id`). Tự động cascade xóa dòng `predictions` tương ứng. |
| **Minh bạch mô hình AI** | `/model-analysis` | Trang chỉ đọc hiển thị siêu tham số V1, SHA-256, ma trận nhầm lẫn, bảng so sánh Historical Test vs 5-Fold Outer CV, độ quan trọng 6 thuộc tính và 4 biểu đồ PNG. |

---

## 4. Kiến trúc tổng thể

Ứng dụng tuân theo kiến trúc Flask 3 tầng kết hợp module suy luận AI độc lập và CSDL SQLite cục bộ:

```text
Trình duyệt (Jinja2 HTML + tokens.css/app.css + Vanilla JS)
   │
   ▼ HTTP (127.0.0.1, CSRF + Session Cookie + CSP)
routes/ (Presentation / Blueprints)
   ├── auth_routes.py        (/, /login, /logout)
   ├── dashboard_routes.py   (/dashboard)
   ├── candidate_routes.py   (/candidates, /candidates/new, /result, /<id>, /review, /delete)
   ├── analysis_routes.py    (/model-analysis)
   └── decorators.py         (@login_required, @csrf_required)
   │
   ▼
services/ (Business Logic & Validation)
   ├── validation_service.py (Strict ASCII uint -> int64, range checks, allowed keys)
   ├── auth_service.py       (Werkzeug hash verification, is_active check)
   ├── ai_service.py         (Adapter DataFrame 6 cột int64 -> ai_model.DecisionTreePredictor)
   ├── candidate_service.py  (Duplicate code check, atomic create+predict, RBAC delete)
   └── model_analysis_service.py (Dữ liệu minh bạch V1/V2 & 4 biểu đồ)
   │
   ├──────────────────────────┐
   ▼                          ▼
ai_model.py                database/ (Data Access Layer)
(DecisionTreePredictor     ├── db.py (WAL, PRAGMA foreign_keys=ON, busy_timeout=5000, SCHEMA_PATH)
 + SHA-256 pre-check       ├── repositories.py (UserRepository, CandidateRepository, DashboardRepository)
 + models/*.pkl & .json)   └── seed.py (CLI init-db, seed-demo, python -m database.seed)
```

---

## 5. Công nghệ sử dụng

| Thành phần | Công nghệ / Phiên bản kiểm chứng | Vai trò |
|---|---|---|
| **Ngôn ngữ & Runtime** | Python `3.12.10` (`>=3.12,<3.13`) | Môi trường chạy chuẩn duy nhất được kiểm chứng với mô hình đóng băng |
| **Web Framework** | Flask `3.1.3`, Werkzeug `3.1.3`, Jinja2 `3.1.6`, click `8.4.2` | Application Factory `create_app()`, routing, templating, CLI, băm mật khẩu |
| **Cơ sở dữ liệu** | SQLite (`sqlite3` tích hợp Python, chế độ `WAL`) | Lưu trữ quan hệ `users`, `candidates`, `predictions` (`1:1`, `PRAGMA foreign_keys=ON`) |
| **AI & Khoa học dữ liệu** | `scikit-learn==1.7.2`, `joblib==1.5.2`, `pandas==2.3.3`, `numpy==2.2.6`, `scipy==1.16.3`, `matplotlib==3.11.2` | Nạp và suy luận cây quyết định V1 khớp chính xác định dạng đã đóng băng |
| **Frontend** | HTML5, CSS Custom Properties (`tokens.css`, `app.css`), Vanilla JS (`app.js`) | Giao diện responsive, không dùng thư viện ngoài/CDN (tương thích CSP `default-src 'self'`) |
| **Kiểm thử (chỉ repo đầy đủ)** | `pytest==9.1.1`, `playwright==1.64.1`, Node.js (`node --check`) | Kiểm thử đơn vị, tích hợp, bảo mật và E2E trình duyệt thực |

---

## 6. Yêu cầu môi trường

- **Hệ điều hành:** Windows 10/11 (môi trường chính) hoặc Linux/macOS (tùy chọn).
- **Python:** **Bắt buộc Python `3.12.x`** (đã kiểm chứng trên `3.12.10`). Không dùng Python 3.13+ hay 3.15 vì `scikit-learn==1.7.2` và tệp `.pkl` V1 được đóng băng cho hệ sinh thái Python 3.12.
- **Công cụ tùy chọn (chỉ dùng khi phát triển/kiểm thử trên repository đầy đủ):** Google Chrome hoặc Microsoft Edge (cho Playwright E2E) và Node.js (cho `node --check static/js/app.js`).

---

## 7. Hướng dẫn cài đặt

Thực hiện các lệnh từ thư mục gốc dự án (`<project_root>`). Xem hướng dẫn chi tiết và xử lý sự cố tại [`docs/final/INSTALLATION_GUIDE.md`](docs/final/INSTALLATION_GUIDE.md).

### Trên Windows (PowerShell — khuyến nghị chính)

```powershell
# 1. Tạo môi trường ảo sạch bằng đúng Python 3.12
py -3.12 -m venv venv

# 2. Kích hoạt môi trường ảo
.\venv\Scripts\Activate.ps1

# 3. Cài đặt phụ thuộc runtime đã khóa phiên bản
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip check
```

*(Tùy chọn trên Linux / macOS — Bash):*

```bash
python3.12 -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip check
```

> **Lưu ý kiểm thử (chỉ dành cho repository đầy đủ):** Nếu cần chạy `pytest` và `tests/browser_flask_test.py` trên repository đầy đủ, cài thêm `python -m pip install -r requirements-dev.txt`. Người dùng cài đặt từ gói phát hành (`release/DecisionTree_Recruitment/`) chỉ cần `requirements.txt`.

---

## 8. Hướng dẫn cấu hình

> **Quan trọng:** `app.py` và `config.py` đọc trực tiếp từ `os.environ` (**không** dùng `python-dotenv`). Việc sao chép `.env.example` sang `.env` chỉ giúp lưu cấu hình cục bộ tham chiếu — bạn **phải nạp biến môi trường vào phiên shell** trước khi chạy lệnh CLI hoặc khởi động Flask.

Tham khảo đầy đủ trong `.env.example`:

| Biến môi trường | Giá trị mẫu / Mặc định | Ý nghĩa |
|---|---|---|
| `APP_ENV` | `development` | Chế độ chạy của `create_app()`: `development` \| `testing` \| `production`. |
| `SECRET_KEY` | Chuỗi hex ngẫu nhiên `>= 32` ký tự | Khóa ký session Flask. `production` bắt buộc `>= 32` ký tự (thiếu sẽ báo `RuntimeError`). `development` tự tạo khóa tạm trong RAM nếu thiếu. |
| `DB_PATH` | `database/recruitment_demo.db` | Đường dẫn tệp SQLite runtime (tương đối theo gốc dự án hoặc tuyệt đối). |
| `SESSION_COOKIE_SECURE` | `0` (`development`), `1` (`production`) | Đặt `1` khi chạy sau HTTPS production; đặt `0` khi chạy HTTP `127.0.0.1` cục bộ. |
| `PORT` | `5000` | Cổng lắng nghe khi chạy `python app.py` trên `127.0.0.1`. |
| `AI_INTEGRATION_ENABLED` | `1` | `1`/`true` để bật AI V1; `0`/`false` để tắt an toàn (`POST /candidates/new` trả HTTP `503`). |
| `MODEL_PATH` | `models/decision_tree_entropy_sk172.pkl` | Đường dẫn tệp mô hình AI V1 đóng băng. |
| `DEMO_HR_PASSWORD` | *(tự thiết lập cục bộ)* | Mật khẩu khởi tạo cho tài khoản `hr_demo` khi chạy `seed-demo` / `python -m database.seed`. |
| `DEMO_ADMIN_PASSWORD` | *(tự thiết lập cục bộ)* | Mật khẩu khởi tạo cho tài khoản `admin_demo` khi chạy `seed-demo` / `python -m database.seed`. |

Ví dụ nạp biến môi trường nhanh trên Windows PowerShell:

```powershell
$env:FLASK_APP = "app:create_app"
$env:APP_ENV = "development"
$env:SECRET_KEY = .\venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
$env:DB_PATH = "database/recruitment_demo.db"
$env:AI_INTEGRATION_ENABLED = "1"
$env:MODEL_PATH = "models/decision_tree_entropy_sk172.pkl"
```

---

## 9. Hướng dẫn khởi tạo database

Tệp cấu trúc bảng chuẩn nằm tại `docs/web_design/database/schema.sql` (được `database/db.py` nạp qua `SCHEMA_PATH`).

```powershell
# Khởi tạo schema SQLite (tạo bảng users, candidates, predictions & 4 index nếu chưa có)
.\venv\Scripts\python.exe -m flask --app app:create_app init-db

# Nạp idempotent 2 tài khoản demo (hr_demo, admin_demo) và 10 hồ sơ mô phỏng (UV-0001..UV-0010)
.\venv\Scripts\python.exe -m flask --app app:create_app seed-demo
```

Hoặc chạy trực tiếp module `database.seed` (hỗ trợ `--db-path`):

```powershell
.\venv\Scripts\python.exe -m database.seed
```

---

## 10. Hướng dẫn chạy ứng dụng

### Chế độ Development / Demo cục bộ

```powershell
$env:APP_ENV = "development"
$env:AI_INTEGRATION_ENABLED = "1"
$env:MODEL_PATH = "models/decision_tree_entropy_sk172.pkl"
.\venv\Scripts\python.exe app.py
```

- Truy cập trên trình duyệt: `http://127.0.0.1:5000` (tự chuyển hướng `/login` nếu chưa đăng nhập).
- Nếu tệp mô hình bị thiếu, sai SHA-256 hoặc lỗi phiên bản `scikit-learn` ở `development`, ứng dụng vẫn mở để xem dữ liệu cũ (`ai_status="load_failed"`), hiển thị cảnh báo trên `/candidates/new` và trả **HTTP 503** khi gửi `POST /candidates/new`.

### Chế độ Production (Fail-Fast + WSGI)

- Bắt buộc `SECRET_KEY` dài `>= 32` ký tự và nạp thành công mô hình AI V1 (nếu `AI_INTEGRATION_ENABLED=1`), nếu không `create_app("production")` dừng ngay với `RuntimeError`.
- Không dùng máy chủ phát triển tích hợp của Flask cho môi trường sản xuất; sử dụng WSGI server như **Waitress** (Windows) hoặc **Gunicorn** (Linux) sau reverse proxy HTTPS (`SESSION_COOKIE_SECURE=1`).

---

## 11. Tài khoản demo

Hệ thống **không** lưu sẵn mật khẩu dạng rõ hay cơ sở dữ liệu có sẵn mật khẩu trong mã nguồn hay gói phát hành. Hai tài khoản mẫu được tạo cục bộ khi bạn chạy `flask --app app:create_app seed-demo` (hoặc `python -m database.seed`):

| Tên đăng nhập | Vai trò (`role`) | Nguồn mật khẩu khi seed | Quyền hạn chính |
|---|---|---|---|
| `hr_demo` | `hr` | Đọc từ `DEMO_HR_PASSWORD`, cờ `--hr-password`, hoặc nhập qua prompt ẩn tương tác | Xem Dashboard, tạo hồ sơ & dự đoán AI V1, xem/lọc danh sách, cập nhật đánh giá HR, chỉ xóa hồ sơ do mình tạo, xem `/model-analysis`. |
| `admin_demo` | `admin` | Đọc từ `DEMO_ADMIN_PASSWORD`, cờ `--admin-password`, hoặc nhập qua prompt ẩn tương tác | Toàn bộ quyền như HR, cộng thêm quyền xóa bất kỳ hồ sơ nào (của HR, Admin hoặc `created_by IS NULL`). |

> **Lưu ý bảo mật:** Khi chạy `seed-demo` trong terminal tương tác mà chưa đặt `DEMO_HR_PASSWORD` / `DEMO_ADMIN_PASSWORD`, hệ thống sẽ bật prompt ẩn nhập mật khẩu có xác nhận (`click.prompt(..., hide_input=True)`). Tránh truyền mật khẩu trực tiếp qua cờ CLI để không lưu lại trong lịch sử lệnh shell.

---

## 12. Hướng dẫn sử dụng HR

1. Đăng nhập tại `/login` bằng tài khoản `hr_demo` (mật khẩu bạn đã thiết lập lúc `seed-demo`).
2. Trên **Tổng quan hệ thống** (`/dashboard`), theo dõi số liệu tổng hợp và tiến độ xét duyệt.
3. Mở **Nhập hồ sơ & Dự đoán** (`/candidates/new`), nhập định danh phi PII (`candidate_code` 3–20 ký tự `[A-Za-z0-9_-]`, `display_name` 2–100 ký tự) và đủ 6 thuộc tính số nguyên `int64`:
   - `EducationLevel`: `1`–`4` (giữ nguyên nhãn `Mã 1`..`Mã 4`, không gán tên bằng cấp).
   - `ExperienceYears`: `0`–`15`.
   - `PreviousCompanies`: `1`–`5`.
   - `InterviewScore`: `0`–`100`.
   - `SkillScore`: `0`–`100`.
   - `PersonalityScore`: `0`–`100`.
4. Nhấn **Lưu & Xem kết quả mô phỏng** để xem trang `/candidates/<id>/result`:
   - Nhãn phân loại mô phỏng (`Hired (1)` hoặc `Not Hired (0)`).
   - Trạng thái xét duyệt HR luôn khởi tạo là **Chờ HR xem xét** (`pending_review`).
   - Hai giá trị thập phân `0.0000`–`1.0000` từ `predict_proba` (hiển thị chỉ đọc, **không** lưu SQLite): đây là **tỷ lệ lớp tại nút lá**, không phải độ chính xác hay tỷ lệ phù hợp.
5. Chuyển tới **Xem chi tiết & Xét duyệt HR** (`/candidates/<id>`) để cập nhật độc lập trạng thái (`Đã xem xét`, `Đạt vòng sơ tuyển`, `Không tiếp tục`) và ghi chú chuyên môn. Việc cập nhật này không bao giờ làm thay đổi nhãn dự đoán AI đã lưu.
6. Vào **Danh sách hồ sơ** (`/candidates`) để tìm kiếm, lọc theo nhãn/trạng thái hoặc xóa các hồ sơ do `hr_demo` tạo.

Xem hướng dẫn chi tiết theo từng màn hình tại [`docs/final/USER_GUIDE.md`](docs/final/USER_GUIDE.md).

---

## 13. Hướng dẫn sử dụng Admin

1. Đăng nhập tại `/login` bằng tài khoản `admin_demo`.
2. Theo dõi bức tranh toàn cục trên `/dashboard` (bao gồm các hồ sơ của cả HR, Admin hoặc `created_by IS NULL`).
3. Truy cập **Phân tích mô hình AI** (`/model-analysis`) để đối chiếu cấu hình V1 đóng băng, ma trận nhầm lẫn Historical Test vs 5-Fold Outer CV, bảng so sánh đối chứng `V2`/`Post7`/`Dummy`/`Baseline`, mức độ quan trọng 6 đặc trưng và 4 biểu đồ nghiên cứu.
4. Tại `/candidates` hoặc `/candidates/<id>`, Admin có nút **Xóa hồ sơ** hoạt động trên **mọi** hồ sơ trong hệ thống (qua modal xác nhận gửi `POST` có CSRF token).
5. **Lưu ý phạm vi:** Hệ thống không bao gồm màn hình `/admin/*` quản lý CRUD người dùng (mục `Could Have` nằm ngoài phạm vi bàn giao). Truy cập `/admin/users` trả về HTTP `404`.

---

## 14. Mô tả quy trình dự đoán AI

Chi tiết kỹ thuật mô hình xem tại [`docs/final/AI_MODEL_DOCUMENTATION.md`](docs/final/AI_MODEL_DOCUMENTATION.md). Quy trình suy luận thời gian thực gồm 5 bước:

1. **Nạp đơn bản khi khởi động (`create_app`):** `ai_model.load_predictor()` kiểm tra phiên bản `scikit-learn == 1.7.2`, kích thước tệp `<= 10 MiB`, đối chiếu SHA-256 trước khi giải tuần tự hóa `models/decision_tree_entropy_sk172.pkl`, đồng thời kiểm tra `params`, `n_features_in_ == 6`, `feature_names_in_`, `(depth=7, leaves=72)` và `classes_`.
2. **Xác thực đầu vào (`validation_service.py`):** Chỉ chấp nhận chuỗi chữ số ASCII `[0-9]+`, ép kiểu `int64` và kiểm tra biên theo `models/model_metadata.json`.
3. **Đóng gói DataFrame (`ai_service.build_feature_frame`):** Tạo `pandas.DataFrame` 1 dòng, đúng thứ tự 6 cột `["EducationLevel", "ExperienceYears", "PreviousCompanies", "InterviewScore", "SkillScore", "PersonalityScore"]` với `dtype="int64"`, xác thực lại qua `ai_model.validate()`.
4. **Suy luận có cấu trúc (`DecisionTreePredictor.predict_structured`):** Thực thi `model.predict(frame)` và `model.predict_proba(frame)` ánh xạ động theo thứ tự `model.classes_`, trả về `PredictionResult` (`prediction`, `predicted_label`, `per_class_probabilities`, `model_version`, `model_name`, `model_sha256`, `prediction_status`).
5. **Lưu trữ & hiển thị tách biệt:** Chỉ lưu `predicted_label`, `label_text` và metadata mô hình (`V1`, tên tệp, SHA-256) vào bảng `predictions` trong cùng giao dịch nguyên tử với bảng `candidates` (`review_status='pending_review'`). Giá trị `predict_proba` chỉ dùng để hiển thị chỉ đọc ở phiên PRG (`/result`) hoặc tính lại chỉ đọc khi mở trang chi tiết, tuyệt đối không lưu vào SQLite.

---

## 15. Hướng dẫn kiểm thử

Phải phân biệt rõ hai bối cảnh kiểm thử:

### A. Kiểm thử toàn diện trên Repository đầy đủ (Full-Repository Verification)

Áp dụng khi làm việc trên repository đầy đủ (có sẵn `tests/`, `notebooks/`, `requirements-dev.txt`, `docs/web_design/database/test_schema.py`):

```powershell
# 1. Cài đặt thêm gói kiểm thử nếu chưa có
.\venv\Scripts\python.exe -m pip install -r requirements-dev.txt

# 2. Kiểm thử ràng buộc SQLite schema (8/8 suite PASS)
.\venv\Scripts\python.exe -B -X utf8 docs\web_design\database\test_schema.py

# 3. Kiểm tra cú pháp JavaScript (exit code 0)
node --check static/js/app.js

# 4. Kiểm thử unit & integration bằng pytest (147 passed)
.\venv\Scripts\python.exe -m pytest -v tests --ignore=tests/browser_flask_test.py

# 5. Kiểm thử nhất quán mô hình AI V1 đóng băng & đối chứng V2
.\venv\Scripts\python.exe -B notebooks/09_kiem_thu_mo_hinh.py
.\venv\Scripts\python.exe -B notebooks/12_kiem_thu_v2.py

# 6. Kiểm thử E2E trình duyệt thực Playwright Chrome (19/19 luồng Desktop & Mobile)
#    (Nếu máy chưa cài Chrome/Edge, chạy trước: .\venv\Scripts\python.exe -m playwright install chromium)
.\venv\Scripts\python.exe -B -X utf8 tests\browser_flask_test.py
```

### B. Kiểm tra nhanh vận hành trên Gói phát hành (Release-Package Runtime Smoke Checks)

Gói phát hành (`release/DecisionTree_Recruitment/`) đã loại bỏ `tests/`, `notebooks/`, `requirements-dev.txt` và `test_schema.py` để giữ gọn nhẹ cho người dùng cuối. Sau khi cài đặt từ gói phát hành, kiểm tra nhanh theo các bước sau:

```powershell
# 1. Kiểm tra tính nhất quán thư viện
.\venv\Scripts\python.exe -m pip check

# 2. Xác minh SHA-256 mô hình V1 đóng băng (phải khớp a5ca4e3107223c05f02075975abad4991ece4559195b67cc3076249be191490f)
Get-FileHash models\decision_tree_entropy_sk172.pkl -Algorithm SHA256

# 3. Khởi tạo schema & nạp dữ liệu demo vào DB tạm/cục bộ
.\venv\Scripts\python.exe -m flask --app app:create_app init-db
.\venv\Scripts\python.exe -m flask --app app:create_app seed-demo

# 4. Kiểm tra factory ở cả development và production (fail-fast)
.\venv\Scripts\python.exe -c "from app import create_app; app = create_app('development'); print('dev ai_status:', app.extensions['ai_status'])"

# 5. Khởi chạy server (`.\venv\Scripts\python.exe app.py`), mở trình duyệt tới http://127.0.0.1:5000/login
#    và kiểm tra thủ công: đăng nhập -> /candidates/new -> tạo hồ sơ -> /result -> /detail -> /model-analysis
```

---

## 16. Các giới hạn và lưu ý

1. **Hiệu năng và giới hạn học thuật của mô hình (`KEEP V1 · CONDITIONAL READY`):**
   - Tập dữ liệu gốc chỉ có `1.500` dòng tổng hợp (1.200 Train / 300 Test), không có thông tin ngành nghề hay bối cảnh doanh nghiệp.
   - Chỉ số 5-Fold Outer CV của V1 đạt F1 lớp `Hired` `0,5176 ± 0,0334` (Accuracy `64,83%`, Recall `60,77%`, Precision `45,26%`); trên Test lịch sử 300 mẫu đạt Accuracy `68,00%`, F1 `0,4839`.
   - Đối chứng `FS08` (`F1 82,71%`) có sử dụng trường `RecruitmentStrategy` (không đưa vào ứng dụng web 6 trường) và không phản ánh hiệu năng của mô hình web.
2. **Mã học vấn chưa ánh xạ bằng cấp:** `EducationLevel` chỉ chấp nhận mã gốc `1`–`4` (`Mã 1`..`Mã 4`), không tự ý quy đổi thành Trung cấp / Cao đẳng / Đại học / Thạc sĩ vì nguồn dữ liệu gốc không cung cấp bảng ánh xạ.
3. **Diễn giải xác suất nút lá (`predict_proba`):** Chỉ phản ánh tỷ lệ mẫu cân bằng tại nút lá của cây trên dữ liệu huấn luyện; tuyệt đối không hiểu là độ chính xác, độ tin cậy hoặc phần trăm phù hợp ứng viên.
4. **Không tự động hóa tuyển dụng & không lưu PII:** Hệ thống chỉ là bản demo hỗ trợ quyết định; cấm nhập email, số điện thoại, CCCD hay hồ sơ ứng viên thật.
5. **Giới hạn kỹ thuật SQLite & WSGI:** SQLite ở chế độ WAL sử dụng khóa ghi đơn (single-writer lock), phù hợp cho demo học thuật cục bộ (`<= 20–50` request đồng thời), không phù hợp cho tải ghi cao đa máy chủ. Phiên bản `python app.py` sử dụng Werkzeug trên `127.0.0.1`; triển khai sản xuất cần WSGI server chuyên dụng và HTTPS.

---

## Bộ tài liệu bàn giao chi tiết (`docs/final/`)

- [Hướng dẫn cài đặt (`INSTALLATION_GUIDE.md`)](docs/final/INSTALLATION_GUIDE.md)
- [Hướng dẫn sử dụng HR & Admin (`USER_GUIDE.md`)](docs/final/USER_GUIDE.md)
- [Tài liệu kỹ thuật hệ thống (`TECHNICAL_DOCUMENTATION.md`)](docs/final/TECHNICAL_DOCUMENTATION.md)
- [Tài liệu mô hình AI V1 (`AI_MODEL_DOCUMENTATION.md`)](docs/final/AI_MODEL_DOCUMENTATION.md)
- [Báo cáo bàn giao dự án (`PROJECT_HANDOVER.md`)](docs/final/PROJECT_HANDOVER.md)
- [Kịch bản trình diễn 14 bước (`DEMO_SCRIPT.md`)](docs/final/DEMO_SCRIPT.md)
