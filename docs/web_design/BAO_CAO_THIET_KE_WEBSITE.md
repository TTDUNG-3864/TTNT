# BÁO CÁO BÀN GIAO THIẾT KẾ WEBSITE — GIAI ĐOẠN 07–10 (`DecisionTree_Recruitment`)

> **Ngày lập báo cáo:** 2026-12-18  
> **Vai trò tổng hợp:** Cross-Document Reconciler & Handover Author (`M5`)  
> **Phạm vi thực hiện:** Giai đoạn 07–10 (Phân tích yêu cầu, Kiến trúc Flask, Cơ sở dữ liệu SQLite, Thiết kế UI/UX & Prototype HTML5/CSS3/JS tự chứa ngoại tuyến)  
> **Hợp đồng tham chiếu:** `docs/web_design/00_SHARED_CONTRACT.md` (Đã đối chiếu & chốt sau Pha 3)

---

## 1. Tóm tắt Điều hành & Kết luận Trạng thái Sẵn sàng

### 1.1. Kết luận Trạng thái Thiết kế
- **Trạng thái Thiết kế Website (Giai đoạn 07–10 → chuyển sang lập trình 11–15):** **`DESIGN READY`** *(Sẵn sàng thiết kế cho lập trình Giai đoạn 11–15 trong phạm vi hệ thống demo học thuật)*.
- **Trạng thái Mô hình AI kế thừa (Đóng băng từ Giai đoạn 00–06):** **`KEEP V1 · CONDITIONAL READY`** (kế thừa nguyên trạng `ai_model.py`, `models/decision_tree_entropy_sk172.pkl` và `models/model_metadata.json`).

**Lý giải ranh giới kết luận:**
1. Toàn bộ 4 nhánh thiết kế (`M1` Yêu cầu, `M2` Kiến trúc Flask, `M3` Cơ sở dữ liệu SQLite, `M4` UI/UX & Prototype tĩnh) đã được đối chiếu chéo 100% về tên trường, kiểu dữ liệu, thứ tự 6 thuộc tính đầu vào, miền giá trị, tập enum `review_status`, hợp đồng route + HTTP status code + CSRF/Auth và các chỉ số nghiên cứu V1/V2.
2. Kiểm thử schema SQLite (`test_schema.py`) đạt **5/5 bộ kiểm thử** (`exit 0`); kiểm thử trình duyệt Playwright Vòng 2 đạt **10/10 luồng E2E**, **0 lỗi Console**, **0 lỗi JS runtime**, **0 lỗi HTTP ≥ 400**, **0 tràn ngang** trên Desktop (`1440×900`) và Mobile (`390×844`), đạt **98/100 điểm** trên bảng điểm UI/UX theo trọng số.
3. Khi bước vào Giai đoạn 11–15, điều kiện kế thừa từ nhánh AI (`CONDITIONAL READY`) vẫn giữ hiệu lực: chỉ chạy trên môi trường Python `3.12.10` / `scikit-learn==1.7.2`, giữ nguyên mã `EducationLevel` `1–4` (chưa xác minh tên bằng cấp từ nguồn Kaggle), chỉ phục vụ dữ liệu mô phỏng học thuật phi PII, và tuyệt đối không tự động hóa quyết định tuyển dụng người thật.

---

## 2. Danh mục Đầy đủ Sản phẩm Bàn giao Giai đoạn 07–10

| Nhóm / Vai trò | Đường dẫn sản phẩm | Vai trò & Trạng thái xác minh |
|---|---|---|
| **Hợp đồng & Bàn giao (`M5`)** | `docs/web_design/00_SHARED_CONTRACT.md` | Nguồn chuẩn duy nhất (Single Source of Truth), đã đối chiếu & chốt sau Pha 3. |
| | `docs/web_design/BAO_CAO_THIET_KE_WEBSITE.md` | Báo cáo bàn giao thiết kế, ma trận truy vết & kế hoạch Giai đoạn 11–15 (tài liệu này). |
| **Phân tích Nghiệp vụ (`M1`)** | `docs/web_design/01_REQUIREMENTS.md` | MoSCoW, `FR-01`..`FR-09`, `NFR-01`..`NFR-08`, Mermaid Use Case, `UC-01`..`UC-09`, `BR-01`..`BR-11`, `AC-01`..`AC-10`. |
| **Kiến trúc Hệ thống (`M2`)** | `docs/web_design/02_SYSTEM_ARCHITECTURE.md` | Kiến trúc Flask 5 lớp, cấu trúc thư mục GĐ 11–15, 4 sơ đồ Mermaid, 11 routes + error handlers, bảo mật & validation. |
| **Cơ sở dữ liệu SQLite (`M3`)** | `docs/web_design/03_DATABASE_DESIGN.md` | ERD Mermaid, Data Dictionary 3 bảng, giải thích quan hệ `1:1` & `typeof()='integer'`, kết quả kiểm thử. |
| | `docs/web_design/database/schema.sql` | DDL SQLite (`users`, `candidates`, `predictions`, 4 non-unique indexes, 0 trigger, 0 PII). |
| | `docs/web_design/database/seed_demo.sql` | 2 tài khoản demo (`hr_demo`, `admin_demo`) + 10 hồ sơ chuẩn `UV-0001`..`UV-0010` khớp nhãn V1 đóng băng. |
| | `docs/web_design/database/test_schema.py` | Kiểm thử SQLite `:memory:` với `PRAGMA foreign_keys = ON` (**5/5 PASS**, `exit 0`). |
| **UI/UX & Prototype (`M4`)** | `docs/web_design/04_UI_UX_DESIGN.md` | Design System (Indigo/Navy nền sáng), tokens, A11y, responsive `1440×900` & `390×844`, đặc tả 8 tệp HTML. |
| | `prototype/web/index.html`, `login.html`, `dashboard.html`, `candidate_new.html`, `result.html`, `candidates.html`, `candidate_detail.html`, `model_analysis.html` | Prototype tĩnh tự chứa ngoại tuyến 100% (1 entry redirect + 7 trang chức năng). |
| | `prototype/web/css/tokens.css`, `prototype/web/css/app.css` | CSS Custom Properties, layout responsive, trạng thái `:hover`/`:focus-visible`/`:active`/`:disabled`/`[aria-invalid]`, `[hidden]`. |
| | `prototype/web/js/data.js`, `prototype/web/js/app.js` | Seed `UV-0001`..`UV-0010`, `localStorage` demo store, validation số nguyên chặt, `escapeHtml()`, modal & drawer keyboard support. |
| | `prototype/web/assets/images/{cay_quyet_dinh,muc_do_quan_trong,learning_curve,ty_le_nhan}.png` | 4 biểu đồ nghiên cứu V1/V2 sao chép cục bộ để chạy ngoại tuyến không chạm `static/`/`reports/`. |
| **Kiểm thử Trình duyệt (`M4/Audit`)** | `docs/web_design/ui_audit/BROWSER_TEST_REPORT.md` | Báo cáo kiểm thử Vòng 1 → Vòng 2 (`10/10` E2E PASS, `98/100` điểm trọng số). |
| | `docs/web_design/ui_audit/screenshots/*.png` (16 ảnh Vòng 2) | Bằng chứng trực quan cho Desktop (`1440×900`) và Mobile (`390×844`) sau sửa lỗi Vòng 2. |

---

## 3. Ma trận Truy vết Toàn diện (`FR → Use Case → Route → Database → UI`)

| Mã FR | Use Case | Flask Route (Method & HTTP Status) | Bảng / Cột / Ràng buộc Database | Trang UI & Tệp Prototype (`prototype/web/`) |
|---|---|---|---|---|
| **FR-01** *(Must)* | `UC-01`: Đăng nhập & Đăng xuất | `GET /` (`302`), `GET/POST /login` (`200`, `302`, `401`, `403`), `POST /logout` (`302`, `403`) | `users`: `id`, `username` (`UNIQUE`, `trim 3..50`), `password_hash`, `role` (`'hr'\|'admin'`), `is_active` (`0\|1`) | `index.html`, `login.html`, nút `#logoutBtn` trên sidebar |
| **FR-02** *(Must)* | `UC-02`: Xem Tổng quan Dashboard | `GET /dashboard` (`200`, `302`) | `candidates` (`id`, `review_status`, `created_at`) `INNER JOIN` `predictions` (`candidate_id UNIQUE`, `predicted_label`, `label_text`) | `dashboard.html` (4 KPI, 2 biểu đồ phân bố, bảng 5 hồ sơ mới) |
| **FR-03** *(Must)* | `UC-03`: Nhập hồ sơ & 6 thuộc tính | `GET /candidates/new` (`200`, `302`) | `candidates`: `candidate_code` (`trim 3..20`), `display_name` (`trim 2..100`), 6 cột `INTEGER` đúng thứ tự (`education_level` `1..4`, `experience_years` `0..15`, `previous_companies` `1..5`, `interview_score`/`skill_score`/`personality_score` `0..100`), `notes` (`<=1000`) | `candidate_new.html` (form phi PII, ghi chú mã `EducationLevel` 1–4) |
| **FR-04** *(Must)* | `UC-03`: Kiểm tra hợp lệ đầu vào | `POST /candidates/new` (`400`), `GET /candidates` (`400`), `POST /candidates/<id>/review` (`400`) | Mọi `CHECK` ở `candidates` (`typeof(col)='integer'`, miền `[lo, hi]`, `length(trim(...))`, `review_status` enum, `UNIQUE(candidate_code)`) | `candidate_new.html` (`#formErrorSummary`, `[aria-invalid="true"]`), `candidate_detail.html` (`#err-reviewNotes`) |
| **FR-05** *(Must)* | `UC-05`: Mô phỏng dự đoán & Kết quả | `POST /candidates/new` (`302`), `GET /candidates/<int:candidate_id>/result` (`200`, `404`), `GET /candidates/<int:candidate_id>` (`200`) | `predictions`: `predicted_label` (`0\|1`), `label_text` (`'Not Hired'\|'Hired'`), `CHECK` chéo nhãn, `model_version='V1'`, `model_name`, `model_sha256` | `result.html` (nhãn mô phỏng, banner học thuật, không hiển thị tỷ lệ phù hợp) & khối AI chỉ đọc tại `candidate_detail.html` |
| **FR-06** *(Must)* | `UC-05`: Lưu trữ nguyên tử hồ sơ & dự đoán | `POST /candidates/new` (`302`, `500` rollback) | Giao dịch nguyên tử ghi `candidates` (`review_status='pending_review'`, `created_by`) + `predictions` (`candidate_id UNIQUE`, `predicted_by`), `PRAGMA foreign_keys = ON` | `candidate_new.html` → lưu `localStorage` → `result.html?code=...` |
| **FR-07** *(Must)* | `UC-07`, `UC-08`, `UC-09`: Quản lý, lọc, xét duyệt & xóa | `GET /candidates` (`200`), `GET /candidates/<id>` (`200`, `404`), `POST /candidates/<id>/review` (`302`, `400`, `403`, `404`), `POST /candidates/<id>/delete` (`302`, `403`, `404`) | `candidates` + `predictions` (`1:1`), `idx_candidates_review_status`, `idx_candidates_created_at`, `idx_predictions_predicted_label`; `UPDATE` gán tường minh `updated_at`; `ON DELETE CASCADE` trên `predictions.candidate_id` | `candidates.html` (tìm kiếm/lọc/phân trang/xóa + modal) & `candidate_detail.html` (khối HR review độc lập) |
| **FR-08** *(Should)* | `UC-04`: Phân tích & Minh bạch mô hình | `GET /model-analysis` (`200`, `302`) | Chỉ đọc (không ghi DB); đối chiếu metadata `V1` (`models/model_metadata.json`) & CSV đối chứng V1/V2 | `model_analysis.html` (Test `300` vs 5-Fold Outer CV `1.200`, Feature Importance, 4 ảnh PNG) |
| **FR-09** *(Must)* | `UC-06`: Xử lý lỗi & An toàn hệ thống | Error Handlers `400`, `403`, `404`, `500`; CSRF Guard (`403`); Auth Guard (`302`) | `users.is_active = 1`, `PRAGMA foreign_keys = ON`, parameterized SQL (`?`), `ON DELETE SET NULL` cho `created_by`/`predicted_by` | Trạng thái trống/không tìm thấy trên `result.html`, `candidate_detail.html`, escaping XSS `escapeHtml()` trong `app.js` |

---

## 4. Tổng hợp Đối chiếu Chéo, Xử lý Xung đột & Bằng chứng Kiểm thử

### 4.1. Xử lý các điểm xung đột tiềm ẩn trước và trong Pha 2–3
1. **Trang `Kết quả` chuyên biệt (`result.html` & `/candidates/<id>/result`):** Bổ sung tường minh route `GET /candidates/<int:candidate_id>/result` và tệp `prototype/web/result.html` để đáp ứng trọn vẹn 7 trang chức năng trong Yêu cầu R5 (cộng `index.html` làm điểm vào chuyển hướng), tách bạch luồng ngay sau khi dự đoán (`POST /candidates/new` → `302` → `result.html`) với trang quản lý/xét duyệt lâu dài (`candidate_detail.html`).
2. **Quan hệ hồ sơ và dự đoán** — UNIQUE giới hạn 0..1, tránh nhân đôi dòng khi JOIN. Giao dịch ghi nguyên tử bảo đảm mỗi hồ sơ mới có một dự đoán sau commit.
3. **Loại bỏ PII so với bản nháp `1.txt`:** Bản nháp sơ khởi `1.txt` từng liệt kê ví dụ `full_name`, `email`, `phone`; thiết kế chính thức thống nhất loại bỏ hoàn toàn các trường PII này (thay bằng `candidate_code` + `display_name` phi định danh) để tuân thủ nghiêm ngặt R4.
4. **Dữ liệu hạt giống `UV-0001`..`UV-0010` khớp 100% mô hình V1 đóng băng:** Toàn bộ 10 bộ 6 thông số hạt giống đã được đối chiếu qua `ai_model.load_model()` và `ai_model.predict()` (`5 Hired`, `5 Not Hired`), đồng bộ tuyệt đối giữa `00_SHARED_CONTRACT.md`, `seed_demo.sql`, `test_schema.py`, và `prototype/web/js/data.js`.
   - *Cập nhật sau kiểm định.* SQL là chuẩn. JS đã đồng bộ UV-0010 về `admin_demo` cùng UV-0005 và UV-0008, gồm cả ghi chú và mốc thời gian. Xem [báo cáo độc lập](codex_review/BAO_CAO_KIEM_DINH_DOC_LAP.md) cho kết quả mới. Điểm và số lượng kiểm thử Antigravity dưới đây là kết quả lịch sử.
5. **Khép kín Auth/CSRF/Validation/Timestamp:** Đồng bộ mã trạng thái giữa `01_REQUIREMENTS.md` và `02_SYSTEM_ARCHITECTURE.md`: chưa đăng nhập hoặc `is_active = 0` khi giữ session → `302` về `/login`; `is_active = 0` khi `POST /login` → `401`; sau bước kiểm tra phiên, thiếu/sai trường `csrf_token` so với `session["_csrf_token"]` trên mọi `POST` hoặc `hr` xóa hồ sơ không phải của mình → `403`; query lọc sai định dạng tại `/candidates` → `400`; mọi `UPDATE` trên `users`/`candidates` gán tường minh `updated_at`.

### 4.2. Kết quả Kiểm thử Schema & Browser Visual Audit (Vòng 1 → Vòng 2)
- **Kiểm thử Schema (`docs/web_design/database/test_schema.py`):** Chạy lại xác nhận lần cuối sau Pha 2 cho kết quả **`5/5` suites PASS (`exit 0`)** trên `Python 3.12.10 | SQLite 3.49.1` với `PRAGMA foreign_keys = ON`.
- **Kiểm thử Trình duyệt & Đánh giá UI/UX (`docs/web_design/ui_audit/BROWSER_TEST_REPORT.md`):**
  - Thực thi qua HTTP server cục bộ `127.0.0.1` với Playwright Chromium trên Desktop (`1440×900`) và Mobile (`390×844`).
  - Khắc phục triệt để 5 lỗi phát hiện ở Vòng 1 (`[hidden] { display: none !important; }`, vừa khít bảng `candidates` 1440px, `.kv-grid--2` trên `model_analysis.html` ở 390px, nhúng SVG favicon loại bỏ 404 Console, bổ sung `scroll-padding-top`).
  - **Kết quả Vòng 2:** `10/10` luồng E2E **PASS**, `0` console error, `0` JS `pageerror`, `0` HTTP `>= 400`, `0` request ra ngoài `127.0.0.1`, `0` tràn ngang trên `7/7` trang ở cả 2 viewport; tổng điểm UI/UX theo trọng số tăng từ **`90/100` (Vòng 1) → `98/100` (Vòng 2)**.

---

## 5. Kiểm chứng Nguyên tắc AI Freeze & Toàn vẹn Repository

Đối chiếu `git status -s` trước và sau toàn bộ quá trình thực thi Giai đoạn 07–10 xác nhận:
1. Chỉ phát sinh mới hai thư mục **`docs/web_design/`** và **`prototype/web/`**.
2. Toàn bộ tài sản AI và mã gốc repository được bảo toàn nguyên vẹn (`0` chỉnh sửa):
   - `ai_model.py`, `models/decision_tree_entropy_sk172.pkl`, `models/model_metadata.json`, `models/*.pkl`
   - `data/raw/recruitment_data.csv`, `data/processed/*`
   - `notebooks/00..12`, `notebooks/v2_common.py`
   - `reports/BAO_CAO_*`, `reports/*.csv`, `reports/v2/*`
   - `static/images/*`, `templates/*`, `app.py`, `config.py`, `README.md`, `requirements.txt`, `.gitignore`, lịch sử Git.

---

## 6. Kế hoạch Triển khai Chi tiết cho Giai đoạn Lập trình 11–15

| Giai đoạn | Hạng mục triển khai chính | Tệp đích dự kiến | Nguồn thiết kế tham chiếu | Tiêu chí kiểm chứng hoàn thành |
|---|---|---|---|---|
| **Giai đoạn 11** *(Cấu hình & Môi trường)* | Thiết lập `config.py` đọc `SECRET_KEY` từ biến môi trường (fail-fast khi thiếu ở production, không hardcode secret), `DB_PATH`, cấu hình cookie `HttpOnly` + `SameSite=Lax`; xác nhận Python `3.12.10` + `requirements.txt` + thêm `Flask` vào môi trường đích; chạy `09` và `12`. | `config.py`, `app.py` (skeleton `create_app`) | `02_SYSTEM_ARCHITECTURE.md` (§3, §6.2, §6.7) | `09_kiem_thu_mo_hinh.py` và `12_kiem_thu_v2.py` pass; khởi động fail-fast khi thiếu `SECRET_KEY` ở mode strict. |
| **Giai đoạn 12** *(CSDL SQLite & DAL)* | Viết `database/db.py` (`PRAGMA foreign_keys = ON`, `WAL`, `busy_timeout`), `database/repositories.py` (100% SQL tham số hóa `?`, gán tường minh `updated_at`), lệnh CLI `init-db` nạp `schema.sql` + tạo `hr_demo`/`admin_demo` băm qua `werkzeug.security` từ biến môi trường + nạp 10 hồ sơ `UV-0001`..`UV-0010`. | `database/__init__.py`, `database/db.py`, `database/repositories.py` | `03_DATABASE_DESIGN.md`, `schema.sql`, `seed_demo.sql` | Unit test DAL kiểm chứng giao dịch nguyên tử, rollback, `CASCADE`, `SET NULL`, escaping `LIKE`. |
| **Giai đoạn 13** *(Lõi AI & Validation Service)* | Cài đặt `services/ai_service.py` (gọi `ai_model.load_model()` đúng 1 lần khi startup, dựng DataFrame 1 dòng `int64` đúng 6 cột metadata cho `ai_model.predict()`) và `services/validation_service.py` (strict int parsing, range check, text bounds). | `services/ai_service.py`, `services/validation_service.py`, `services/model_analysis_service.py` | `00_SHARED_CONTRACT.md` (§1–§2), `02_SYSTEM_ARCHITECTURE.md` (§2.3, §2.5) | Khớp 100% kết quả dự đoán trên 10 hồ sơ `UV-0001`..`UV-0010`; chặn toàn bộ 20+ ca đầu vào lỗi (`400`). |
| **Giai đoạn 14** *(Routes, Auth/CSRF & Templates Jinja2)* | Cài đặt Blueprints (`routes/*.py`), decorators (`@login_required` kiểm tra `is_active=1`, `@csrf_required`), error handlers `400/403/404/500`, chuyển `prototype/web/` sang Jinja2 (`templates/base.html`, `login.html`, `dashboard.html`, `candidates/*`, `model_analysis.html`, `errors/*`) và CSS/JS sang `static/` mà không sửa 2 ảnh gốc V1. | `routes/*.py`, `services/auth_service.py`, `services/candidate_service.py`, `templates/**`, `static/css/`, `static/js/` | `02_SYSTEM_ARCHITECTURE.md` (§5, §6), `04_UI_UX_DESIGN.md`, `prototype/web/` | Toàn bộ 11 routes + 4 error handlers hoạt động đúng HTTP status, CSRF và auto-escaping XSS. |
| **Giai đoạn 15** *(Kiểm thử Tích hợp, Bảo mật & Bàn giao)* | Viết bộ `tests/` (pytest unit + integration Flask test client + Playwright E2E trên Flask `127.0.0.1`), kiểm tra không lộ stack trace, kiểm tra toàn vẹn AI Freeze cuối cùng, cập nhật tài liệu hướng dẫn chạy demo cục bộ. | `tests/test_auth.py`, `tests/test_candidates.py`, `tests/test_ai_freeze.py`, `tests/test_security.py` | `01_REQUIREMENTS.md` (`AC-01`..`AC-10`), `00_SHARED_CONTRACT.md` | 100% `AC-01`..`AC-10` PASS; `09` & `12` PASS; sẵn sàng trình diễn bảo vệ đồ án. |
