# THIẾT KẾ CƠ SỞ DỮ LIỆU SQLITE — GIAI ĐOẠN 07–10 (`DecisionTree_Recruitment`)

> **Vai trò thực hiện:** Database Engineer (`M3`)  
> **Tài liệu tham chiếu chuẩn:** `docs/web_design/00_SHARED_CONTRACT.md` (§1, §3, §4) và `models/model_metadata.json`  
> **Các tệp DDL/Seed/Kiểm thử đi kèm:**
> - `docs/web_design/database/schema.sql`
> - `docs/web_design/database/seed_demo.sql`
> - `docs/web_design/database/test_schema.py`

---

## 1. Mục tiêu & Nguyên tắc Thiết kế

Cơ sở dữ liệu SQLite được thiết kế gọn nhẹ cho môi trường demo học thuật trên Flask (Giai đoạn 11–15), tuân thủ tuyệt đối hợp đồng kỹ thuật chung (`00_SHARED_CONTRACT.md`) và nguyên tắc **AI Freeze**:

1. **Tối giản đúng 3 bảng:** `users`, `candidates`, `predictions`. Không mở rộng bảng dư thừa ngoài phạm vi demo.
2. **Phi dữ liệu cá nhân thật (Non-PII, R4):** Hồ sơ ứng viên chỉ dùng mã định danh giả lập (`candidate_code`, ví dụ `UV-0001`) và tên hiển thị giả lập (`display_name`, ví dụ `Ứng viên Mô phỏng 01`). Tuyệt đối **không** có các cột `email`, `phone`, số CCCD, địa chỉ hay bất kỳ thông tin cá nhân thật nào; không đưa `candidate_code` hoặc `display_name` vào đầu vào `ai_model.py`.
3. **Kế thừa nguyên trạng 6 thuộc tính đầu vào của mô hình V1 (R2):**
   - Đúng 6 cột số nguyên theo thứ tự chuẩn của `models/model_metadata.json`: `education_level` (`1..4`), `experience_years` (`0..15`), `previous_companies` (`1..5`), `interview_score` (`0..100`), `skill_score` (`0..100`), `personality_score` (`0..100`).
   - Trường `education_level` giữ nguyên mã gốc `1..4` (chưa xác minh tên bằng cấp từ nguồn Kaggle, không tự ánh xạ nhãn bằng cấp trong CSDL).
   - Không lưu `Age`, `Gender`, `DistanceFromCompany`, `RecruitmentStrategy`.
4. **Độc lập giữa nhãn AI và quy trình xét duyệt HR:**
   - Bảng `predictions` lưu nhãn phân loại mô phỏng học thuật `0` (`Not Hired`) hoặc `1` (`Hired`) cùng dấu vết toàn vẹn mô hình (`model_version`, `model_name`, `model_sha256`).
   - **Không** lưu `confidence_score` (vì `ai_model.py` không cung cấp xác suất và cấm quy đổi thành `% phù hợp`).
   - **Không** tạo `TRIGGER` hay quy tắc tự động cập nhật `candidates.review_status` theo `predictions.predicted_label`. HR cập nhật `review_status` và `notes` hoàn toàn thủ công.
5. **Bắt buộc bật khóa ngoại & cập nhật `updated_at` tường minh:**
   - Mọi kết nối SQLite bắt buộc chạy `PRAGMA foreign_keys = ON;`.
   - Do `DEFAULT` trong SQLite chỉ áp dụng khi `INSERT`, mọi câu lệnh `UPDATE` trên `users` và `candidates` phải gán tường minh `updated_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now')`.

---

## 2. Sơ đồ Quan hệ Thực thể (Mermaid ERD)

```mermaid
erDiagram
    users {
        INTEGER id PK "AUTOINCREMENT"
        TEXT username UK "NOT NULL, length(trim) 3..50"
        TEXT password_hash "NOT NULL, length(trim) > 0"
        TEXT role "NOT NULL, 'hr' | 'admin', DEFAULT 'hr'"
        INTEGER is_active "NOT NULL, 0 | 1, DEFAULT 1"
        TEXT created_at "NOT NULL, ISO-8601 UTC"
        TEXT updated_at "NOT NULL, ISO-8601 UTC"
    }

    candidates {
        INTEGER id PK "AUTOINCREMENT"
        TEXT candidate_code UK "NOT NULL, length(trim) 3..20"
        TEXT display_name "NOT NULL, length(trim) 2..100"
        INTEGER education_level "NOT NULL, int 1..4"
        INTEGER experience_years "NOT NULL, int 0..15"
        INTEGER previous_companies "NOT NULL, int 1..5"
        INTEGER interview_score "NOT NULL, int 0..100"
        INTEGER skill_score "NOT NULL, int 0..100"
        INTEGER personality_score "NOT NULL, int 0..100"
        TEXT review_status "NOT NULL, enum, DEFAULT 'pending_review'"
        TEXT notes "NOT NULL, length <= 1000, DEFAULT ''"
        INTEGER created_by FK "NULLABLE -> users.id (SET NULL)"
        TEXT created_at "NOT NULL, ISO-8601 UTC"
        TEXT updated_at "NOT NULL, ISO-8601 UTC"
    }

    predictions {
        INTEGER id PK "AUTOINCREMENT"
        INTEGER candidate_id FK,UK "NOT NULL -> candidates.id (CASCADE)"
        INTEGER predicted_label "NOT NULL, 0 | 1"
        TEXT label_text "NOT NULL, 'Not Hired' | 'Hired'"
        TEXT model_version "NOT NULL, DEFAULT 'V1'"
        TEXT model_name "NOT NULL, DEFAULT 'decision_tree_entropy_sk172.pkl'"
        TEXT model_sha256 "NOT NULL, SHA-256 V1"
        INTEGER predicted_by FK "NULLABLE -> users.id (SET NULL)"
        TEXT predicted_at "NOT NULL, ISO-8601 UTC"
    }

    users ||--o{ candidates : "created_by (0..N, ON DELETE SET NULL)"
    users ||--o{ predictions : "predicted_by (0..N, ON DELETE SET NULL)"
    candidates ||--o| predictions : "0..1 theo FK và UNIQUE, CASCADE khi xóa"
```

---

## 3. Từ điển Dữ liệu (Data Dictionary)

Từ điển dữ liệu dưới đây khớp **100%** với `docs/web_design/database/schema.sql`.

### 3.1. Bảng `users` — Tài khoản nội bộ demo (HR / Admin)

| Cột | Kiểu SQLite | Ràng buộc & Mặc định | Mô tả nghiệp vụ |
|---|---|---|---|
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Khóa chính tự tăng. |
| `username` | `TEXT` | `NOT NULL UNIQUE`, `CHECK (length(trim(username)) BETWEEN 3 AND 50)` | Tên đăng nhập không rỗng, độ dài sau cắt khoảng trắng hai đầu từ 3–50 ký tự. |
| `password_hash` | `TEXT` | `NOT NULL`, `CHECK (length(trim(password_hash)) > 0)` | Chuỗi mật khẩu đã băm (PBKDF2/scrypt từ Werkzeug ở giai đoạn 11–15). |
| `role` | `TEXT` | `NOT NULL DEFAULT 'hr'`, `CHECK (role IN ('hr', 'admin'))` | Vai trò phân quyền nội bộ demo (`hr` hoặc `admin`). |
| `is_active` | `INTEGER` | `NOT NULL DEFAULT 1`, `CHECK (typeof(is_active) = 'integer' AND is_active IN (0, 1))` | Trạng thái hoạt động (`1`: đang bật, `0`: vô hiệu hóa). |
| `created_at` | `TEXT` | `NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))` | Thời điểm tạo tài khoản theo chuẩn ISO-8601 UTC. |
| `updated_at` | `TEXT` | `NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))` | Thời điểm cập nhật gần nhất theo chuẩn ISO-8601 UTC (gán tường minh khi `UPDATE`). |

### 3.2. Bảng `candidates` — Hồ sơ mô phỏng phi PII & 6 thuộc tính đầu vào V1

| Cột | Kiểu SQLite | Ràng buộc & Mặc định | Mô tả nghiệp vụ |
|---|---|---|---|
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Khóa chính tự tăng. |
| `candidate_code` | `TEXT` | `NOT NULL COLLATE NOCASE UNIQUE`, CHECK độ dài 3–20, chữ ASCII, số, gạch nối hoặc gạch dưới, cấm NUL | Trim ở ứng dụng, duy nhất không phân biệt hoa thường. |
| `display_name` | `TEXT` | `NOT NULL`, `CHECK (length(trim(display_name)) BETWEEN 2 AND 100)` | Tên hiển thị giả lập phi PII (ví dụ `Ứng viên Mô phỏng 01`). |
| `education_level` | `INTEGER` | `NOT NULL`, `CHECK (typeof(education_level) = 'integer' AND education_level BETWEEN 1 AND 4)` | Thuộc tính #1 `EducationLevel` (mã gốc `1..4`, không suy đoán tên bằng cấp). |
| `experience_years` | `INTEGER` | `NOT NULL`, `CHECK (typeof(experience_years) = 'integer' AND experience_years BETWEEN 0 AND 15)` | Thuộc tính #2 `ExperienceYears` (số năm kinh nghiệm nguyên `0..15`). |
| `previous_companies` | `INTEGER` | `NOT NULL`, `CHECK (typeof(previous_companies) = 'integer' AND previous_companies BETWEEN 1 AND 5)` | Thuộc tính #3 `PreviousCompanies` (số công ty trước đây `1..5`). |
| `interview_score` | `INTEGER` | `NOT NULL`, `CHECK (typeof(interview_score) = 'integer' AND interview_score BETWEEN 0 AND 100)` | Thuộc tính #4 `InterviewScore` (`0..100`). |
| `skill_score` | `INTEGER` | `NOT NULL`, `CHECK (typeof(skill_score) = 'integer' AND skill_score BETWEEN 0 AND 100)` | Thuộc tính #5 `SkillScore` (`0..100`). |
| `personality_score` | `INTEGER` | `NOT NULL`, `CHECK (typeof(personality_score) = 'integer' AND personality_score BETWEEN 0 AND 100)` | Thuộc tính #6 `PersonalityScore` (`0..100`). |
| `review_status` | `TEXT` | `NOT NULL DEFAULT 'pending_review'`, `CHECK (review_status IN ('pending_review', 'reviewed', 'shortlisted', 'rejected_manual'))` | Trạng thái xét duyệt thủ công của HR, độc lập 100% với kết quả AI. |
| `notes` | `TEXT` | `NOT NULL DEFAULT ''`, `CHECK (length(notes) <= 1000)` | Ghi chú nhận xét của HR (tối đa 1.000 ký tự). |
| `created_by` | `INTEGER` | `REFERENCES users(id) ON DELETE SET NULL` | ID tài khoản tạo hồ sơ (`NULL` nếu tài khoản bị xóa). |
| `created_at` | `TEXT` | `NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))` | Thời điểm tạo hồ sơ (ISO-8601 UTC). |
| `updated_at` | `TEXT` | `NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))` | Thời điểm cập nhật hồ sơ gần nhất (ISO-8601 UTC, gán tường minh khi `UPDATE`). |

### 3.3. Bảng `predictions` — Kết quả phân loại mô phỏng học thuật (V1)

| Cột | Kiểu SQLite | Ràng buộc & Mặc định | Mô tả nghiệp vụ |
|---|---|---|---|
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Khóa chính tự tăng. |
| `candidate_id` | `INTEGER` | `NOT NULL UNIQUE REFERENCES candidates(id) ON DELETE CASCADE` | Mỗi dự đoán thuộc một hồ sơ. Xóa hồ sơ xóa cả dự đoán. |
| `predicted_label` | `INTEGER` | `NOT NULL`, `CHECK (typeof(predicted_label) = 'integer' AND predicted_label IN (0, 1))` | Nhãn số đầu ra mô phỏng từ mô hình V1 (`0` hoặc `1`). |
| `label_text` | `TEXT` | `NOT NULL`, `CHECK (label_text IN ('Not Hired', 'Hired'))` + `CHECK` chéo với `predicted_label` | Nhãn văn bản khớp 1-1 với `predicted_label` (`0` ↔ `'Not Hired'`, `1` ↔ `'Hired'`). |
| `model_version` | `TEXT` | `NOT NULL DEFAULT 'V1'` | Phiên bản mô hình đã đóng băng (`V1`). |
| `model_name` | `TEXT` | `NOT NULL DEFAULT 'decision_tree_entropy_sk172.pkl'` | Tên tệp mô hình chính thức trong `models/`. |
| `model_sha256` | `TEXT` | `NOT NULL DEFAULT 'a5ca4e3107223c05f02075975abad4991ece4559195b67cc3076249be191490f'` | Hàm băm SHA-256 của mô hình `V1` để truy vết toàn vẹn. |
| `predicted_by` | `INTEGER` | `REFERENCES users(id) ON DELETE SET NULL` | ID tài khoản kích hoạt dự đoán (`NULL` nếu tài khoản bị xóa). |
| `predicted_at` | `TEXT` | `NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))` | Thời điểm ghi nhận kết quả dự đoán (ISO-8601 UTC). |

---

## 4. Giải thích SQL Schema, Quan hệ & Dữ liệu Hạt giống

### 4.1. Lý do chuẩn hóa quan hệ `1:1` (`candidates` ↔ `predictions`) và lộ trình mở rộng `1:N`

- **V1** — `UNIQUE(candidate_id)` chặn dự đoán thứ hai. CSDL vẫn cho phép một hồ sơ chưa có dự đoán. Giao dịch tạo hồ sơ phải ghi đủ cả hai dòng. Truy vấn kiểm tra `SELECT c.id FROM candidates c LEFT JOIN predictions p ON p.candidate_id=c.id WHERE p.id IS NULL` phải rỗng sau cả thành công lẫn rollback. INNER JOIN không phát hiện hồ sơ thiếu dự đoán.
- **Lộ trình mở rộng tương lai (`1:N`):** Nếu các giai đoạn sau cho phép chỉnh sửa 6 thuộc tính hoặc chạy lại dự đoán với phiên bản mô hình mới (`V2`, `V3`...), chỉ cần gỡ bỏ ràng buộc `UNIQUE` trên `predictions(candidate_id)` (thay bằng index thường `idx_predictions_candidate_id`) và truy vấn bản ghi mới nhất bằng `ORDER BY predicted_at DESC, id DESC LIMIT 1`.

### 4.2. Ép kiểu số nguyên chặt chẽ trong SQLite (`typeof(...) = 'integer'`)

SQLite kiểm tra `typeof` sau khi áp dụng affinity. Cột INTEGER lưu `2`, `2.0`, `" 2 "`, `"2.0"` và `"2e0"` thành cùng số nguyên 2. CHECK chặn `2.5` và chữ, NOT NULL chặn NULL. Backend chỉ nhận chuỗi chữ số ASCII sau trim, kiểm tra miền trước chuyển sang int64. Với văn bản, `trim` SQLite mặc định chỉ bỏ dấu cách thông thường. Phải strip ở backend, kiểm tra độ dài, từ chối trường bắt buộc toàn khoảng trắng và ký tự NUL.

### 4.3. Ràng buộc nhất quán chéo nhãn & Chính sách xóa khóa ngoại

- **Nhất quán nhãn đầu ra:** Mệnh đề cấp bảng `CHECK ((predicted_label = 0 AND label_text = 'Not Hired') OR (predicted_label = 1 AND label_text = 'Hired'))` ngăn chặn triệt để tình trạng lệch giữa mã `0`/`1` và chuỗi `'Not Hired'`/`'Hired'`.
- **Chính sách xóa dữ liệu:**
  - `predictions.candidate_id` dùng `ON DELETE CASCADE`: xóa một hồ sơ ứng viên mô phỏng sẽ tự động dọn sạch bản ghi dự đoán gắn kèm, không để lại dữ liệu mồ côi.
  - `candidates.created_by` và `predictions.predicted_by` dùng `ON DELETE SET NULL`: nếu tài khoản nhân sự demo bị xóa, lịch sử hồ sơ mô phỏng vẫn được bảo toàn với tham chiếu người tạo là `NULL`.

### 4.4. Chỉ mục (Indexes)

Ngoài chỉ mục `UNIQUE` tự động do SQLite tạo cho `users(username)`, `candidates(candidate_code)` và `predictions(candidate_id)`, `schema.sql` tạo tường minh 4 chỉ mục phục vụ truy vấn thực tế:

| Tên chỉ mục | Bảng & Cột | Mục đích sử dụng |
|---|---|---|
| `idx_candidates_review_status` | `candidates(review_status)` | Lọc danh sách theo trạng thái HR và thống kê phân bố trên Dashboard. |
| `idx_candidates_created_at` | `candidates(created_at)` | Sắp xếp 5 hồ sơ mới nhất trên Dashboard và phân trang `/candidates`. |
| `idx_predictions_predicted_label` | `predictions(predicted_label)` | Thống kê tỷ lệ `Hired` / `Not Hired` và lọc danh sách theo nhãn AI. |
| `idx_predictions_predicted_at` | `predictions(predicted_at)` | Sắp xếp/truy vết thời gian dự đoán. |

### 4.5. Dữ liệu hạt giống mô phỏng (`seed_demo.sql`)

- **2 tài khoản demo:** `hr_demo` (`role='hr'`, `is_active=1`) và `admin_demo` (`role='admin'`, `is_active=1`). Trường `password_hash` dùng chuỗi giữ chỗ có nhãn rõ ràng `NON_PRODUCTION_DEMO_HASH_PLACEHOLDER_FOR_SCHEMA_TEST_ONLY` để kiểm thử schema cục bộ mà không lưu mật khẩu plaintext trong repo. Ở giai đoạn 11–15, script khởi tạo CSDL sẽ sinh hash thật bằng `werkzeug.security.generate_password_hash()` từ biến môi trường/CLI.
- **10 hồ sơ chuẩn `UV-0001`..`UV-0010`:** Đầy đủ 6 thuộc tính nguyên, `review_status` đa dạng (`pending_review`: 3, `reviewed`: 3, `shortlisted`: 2, `rejected_manual`: 2) và nhãn V1 đã xác thực trực tiếp qua `ai_model.predict()` (`5` `Hired`: `UV-0002`, `UV-0004`, `UV-0005`, `UV-0008`, `UV-0010`; `5` `Not Hired`: `UV-0001`, `UV-0003`, `UV-0006`, `UV-0007`, `UV-0009`). Lưu ý trường hợp `UV-0003` (`85, 90, 80` nhưng mô hình V1 trả `Not Hired` và HR đánh dấu `reviewed`) minh họa rõ sự độc lập giữa mô hình và đánh giá của HR.
- `admin_demo` sở hữu UV-0005, UV-0008, UV-0010. Bảy hồ sơ còn lại thuộc `hr_demo`. Người dự đoán trùng người tạo. Không dùng placeholder để đăng nhập Flask. CLI khởi tạo Flask phải tạo tài khoản bằng hash thật và nạp riêng các dòng hồ sơ, dự đoán với ID người dùng đã ánh xạ. Không chạy nguyên script chứa placeholder sau khi đã tạo tài khoản.
---

## 5. Kết quả Kiểm thử Schema Thực tế (`test_schema.py`)

Kịch bản `docs/web_design/database/test_schema.py` chạy hoàn toàn trong bộ nhớ (`:memory:`) với `PRAGMA foreign_keys = ON;`, không tạo tệp rác trong repository.

- **Lệnh thực thi:** `python -B docs/web_design/database/test_schema.py`
- **Môi trường thực tế:** `Python 3.12.10 | SQLite 3.49.1`
- **Kết quả gốc của Antigravity** — 5/5 bộ kiểm thử đạt. Ba bộ bổ sung được ghi trong báo cáo kiểm định độc lập.

```text
Python 3.12.10 | SQLite 3.49.1
[PASS] Schema objects, indexes, zero triggers & non-PII
[PASS] Seed counts & frozen V1 labels
[PASS] CRUD transactions, CASCADE & SET NULL
[PASS] Negative constraints (bounds, types, enums, UNIQUE, FK)
[PASS] Dashboard KPI & filter/LIKE queries
All 5 schema verification suites passed.
```

**Phạm vi đã xác minh tự động:**
1. Tồn tại đúng 3 bảng (`users`, `candidates`, `predictions`), 4 chỉ mục tường minh, `0` trigger, `0` cột PII/cấm (`email`, `phone`, `cccd`, `address`, `confidence_score`, `age`, `gender`).
2. Seed chính xác `2` users, `10` candidates, `10` predictions (`5` Hired, `5` Not Hired), khớp từng mã `UV-0001`..`UV-0010` và metadata mô hình `V1`.
3. CRUD đầy đủ: `INSERT` nguyên tử kiểm tra giá trị `DEFAULT` + định dạng ISO-8601 UTC; `SELECT JOIN`; `UPDATE` `review_status`/`notes` kèm gán `updated_at` tường minh (nhãn AI bất biến); `DELETE candidate` kích hoạt `ON DELETE CASCADE`; `DELETE user` kích hoạt `ON DELETE SET NULL`.
4. Kiểm thử âm (tất cả đều ném `sqlite3.IntegrityError`): vi phạm biên dưới/trên và kiểu số thực cho **cả 6 thuộc tính**; sai enum `predicted_label`, `label_text`, lệch chéo `(predicted_label, label_text)`, sai `review_status`, `role`, `is_active`; chuỗi rỗng/khoảng trắng hoặc vượt độ dài ở `username`, `password_hash`, `candidate_code`, `display_name`, `notes`; trùng khóa `UNIQUE` (`username`, `candidate_code`, `predictions.candidate_id`); vi phạm khóa ngoại (`candidate_id`, `created_by`, `predicted_by` không tồn tại).
5. Truy vấn thống kê Dashboard KPI, phân bố `review_status`, tìm kiếm `LIKE` theo `candidate_code`/`display_name` và lọc kết hợp.
6. Bổ sung kiểm tra lỗi CHECK khi INSERT dự đoán và rollback hồ sơ, LEFT JOIN tìm hồ sơ thiếu dự đoán.
7. Bổ sung kiểm tra affinity, mã không phân biệt hoa thường và chủ sở hữu cả 10 hồ sơ.
8. Làm sai một nhãn trên bản seed trong RAM, kiểm tra rollback cả ba bảng. Script seed tự mở giao dịch và commit cuối tệp trên schema trống. Bên gọi phải dừng khi có lỗi và rollback, ví dụ chạy `executescript` trong `with conn:` ở chế độ mặc định của Python 3.12.
---

## 6. Lưu ý Tích hợp Flask (Giai đoạn 11–15)

1. **Helper kết nối SQLite (`db.py`):**
   - Mỗi khi mở kết nối cho request (`g.db`), bắt buộc thực thi ngay `conn.execute("PRAGMA foreign_keys = ON;")` và `conn.execute("PRAGMA busy_timeout = 5000;")`, đặt `conn.row_factory = sqlite3.Row`.
   - Đóng kết nối an toàn trong `@app.teardown_appcontext`.
2. **Giao dịch nguyên tử khi tạo hồ sơ & dự đoán (`POST /candidates/new`):**
   - Sau dự đoán hợp lệ, dùng một kết nối có giao dịch ghi (không autocommit từng câu lệnh). Trong `with conn:` ghi hồ sơ, lấy `lastrowid` và ghi dự đoán. Để ngoại lệ thoát khỏi khối để rollback rồi xử lý bên ngoài. Chỉ commit khi cả hai thành công. Trùng mã → `400`, lỗi lưu khác → `500`. Chỉ lấy thông tin phiên bản từ metadata đã kiểm tra, DEFAULT trong schema không xác thực mô hình.
3. **Truy vấn tham số hóa & tìm kiếm an toàn:**
   - Mọi câu lệnh SQL dùng placeholder `?` (tuyệt đối không nối chuỗi f-string vào SQL).
   - Tìm kiếm `LIKE` với tham số, escape dấu gạch chéo ngược trước rồi `%` và `_`. Dùng cùng hàm lowercase Unicode cho tên và từ khóa như mục route 7 của kiến trúc.
4. **Cập nhật tường minh `updated_at`:**
   - Mọi `UPDATE` trên `candidates` (route `POST /candidates/<id>/review`) và `users` bắt buộc kèm `updated_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now')`.
5. **Khởi tạo CSDL & tài khoản demo an toàn:**
   - Đọc `schema.sql` qua `conn.executescript(...)`, còn tài khoản `hr_demo` và `admin_demo` trong môi trường chạy thật được nạp qua lệnh CLI (ví dụ `flask init-db`) đọc mật khẩu từ biến môi trường (`DEMO_HR_PASSWORD`, `DEMO_ADMIN_PASSWORD`) và băm bằng `werkzeug.security.generate_password_hash()`, sau đó mới nạp 10 hồ sơ mô phỏng chuẩn `UV-0001`..`UV-0010`.
