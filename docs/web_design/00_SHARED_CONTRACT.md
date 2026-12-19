# HỢP ĐỒNG KỸ THUẬT CHUNG — GIAI ĐOẠN 07–10 (`DecisionTree_Recruitment`)

> **Trạng thái:** **Reconciled & Finalized (Sau Pha 3 — Đối chiếu 100% với `01_REQUIREMENTS.md`, `02_SYSTEM_ARCHITECTURE.md`, `03_DATABASE_DESIGN.md`, `schema.sql`, `04_UI_UX_DESIGN.md`, và `prototype/web/`).**  
> **Phạm vi:** Thiết kế website giai đoạn 07–10 (Phân tích yêu cầu, Kiến trúc Flask, CSDL SQLite, UI/UX & Prototype HTML5/CSS3/JS tự chứa offline). **KHÔNG** triển khai backend Flask production, **KHÔNG** sửa `app.py`/`config.py`/`templates/`/`static/`/`ai_model.py`/`models/`/`data/`/`reports/`, **KHÔNG** huấn luyện lại mô hình.

---

## 1. Hợp đồng Đóng băng AI (AI Freeze & Model Contract)

Mọi tài liệu, schema, API route và giao diện bắt buộc kế thừa nguyên trạng các thành phần AI đã chốt (`KEEP V1 · CONDITIONAL READY`):

- **Điểm vào dự đoán duy nhất:** `ai_model.py` (`load_model()`, `validate(frame, meta=META)`, `predict(model, frame)`). Tuyệt đối không tạo module dự đoán thay thế hoặc nạp trực tiếp pickle cũ (`decision_tree_model.pkl`, `features.pkl`, `decision_tree_baseline.pkl`, `decision_tree_optimized.pkl`).
- **Tệp mô hình chính thức:** `models/decision_tree_entropy_sk172.pkl`
  - **SHA-256 mô hình:** `a5ca4e3107223c05f02075975abad4991ece4559195b67cc3076249be191490f`
  - **Metadata chuẩn:** `models/model_metadata.json`
  - **Dữ liệu gốc tham chiếu:** `data/raw/recruitment_data.csv` (SHA-256: `282faa349f5e6a817c347209502be41212d2eb2b4985bfd5c45ce3308221f68a`)
- **Môi trường Python mục tiêu (cho giai đoạn 11–15):** Python `3.12.10`, `scikit-learn==1.7.2`, `joblib==1.5.2`, `pandas==2.3.3`, `numpy==2.2.6`, `scipy==1.16.3`, `matplotlib==3.11.2`.
- **Cấu hình cây V1 đã khóa:** `DecisionTreeClassifier(criterion="entropy", splitter="best", max_depth=7, min_samples_split=2, min_samples_leaf=5, class_weight="balanced", random_state=42, ccp_alpha=0.0)` → Độ sâu `7`, số nút lá `72`.

### 1.1. Danh sách 6 thuộc tính đầu vào (Đúng thứ tự & kiểu `int64`)

| Thứ tự | Tên cột `ai_model.py` (`PascalCase`) | Tên trường DB / Form (`snake_case`) | Kiểu dữ liệu | Miền hợp lệ (gồm 2 đầu) | Quy tắc nhãn UI bắt buộc |
|---:|---|---|---|---:|---|
| 1 | `EducationLevel` | `education_level` | `int64` / `INTEGER` | `1 .. 4` | **Bắt buộc giữ mã số gốc `1`, `2`, `3`, `4`** (`"Mã 1"`..`"Mã 4"`). **CẤM** tự gán tên bằng cấp (THPT/Đại học/Thạc sĩ...) vì chưa xác minh từ nguồn Kaggle (`"1-4, original codes, degree names unverified"`). |
| 2 | `ExperienceYears` | `experience_years` | `int64` / `INTEGER` | `0 .. 15` | Số năm kinh nghiệm (số nguyên `0–15`). |
| 3 | `PreviousCompanies` | `previous_companies` | `int64` / `INTEGER` | `1 .. 5` | Số công ty từng làm việc (số nguyên `1–5`). |
| 4 | `InterviewScore` | `interview_score` | `int64` / `INTEGER` | `0 .. 100` | Điểm phỏng vấn (số nguyên `0–100`). |
| 5 | `SkillScore` | `skill_score` | `int64` / `INTEGER` | `0 .. 100` | Điểm kỹ năng chuyên môn (số nguyên `0–100`). |
| 6 | `PersonalityScore` | `personality_score` | `int64` / `INTEGER` | `0 .. 100` | Điểm đánh giá tính cách (số nguyên `0–100`). |

### 1.2. Thuộc tính bị loại bỏ & Quy tắc đầu ra

- **Thuộc tính bị loại khỏi đầu vào mô hình:** `Age`, `Gender`, `DistanceFromCompany`, `RecruitmentStrategy`. Không thu thập, không đưa vào form dự đoán, không đưa vào `X`. (`RecruitmentStrategy` chỉ được nhắc đến ở trang Phân tích mô hình như đối chứng V2).
- **Đầu ra (`HiringDecision`):**
  - `0` → `"Not Hired"` (Nhãn hiển thị tiếng Việt: `Not Hired — Không được tuyển (Nhãn mô phỏng)`)
  - `1` → `"Hired"` (Nhãn hiển thị tiếng Việt: `Hired — Được tuyển (Nhãn mô phỏng)`)
- **Cấm tuyệt đối:**
  - Không quy đổi phân bố tại nút lá thành xác suất phù hợp. `ai_model.predict(model, frame)` gọi `validate` và trả `list[str]`, mỗi dòng một nhãn. Với một hồ sơ, yêu cầu đúng một phần tử hợp lệ. Lấy `labels[0]` làm `label_text`, tra ngược `META["labels"]` để lưu `predicted_label` kiểu INTEGER. Lỗi suy luận hoặc sai đầu ra → `500`, không mở giao dịch ghi.
  - Không tự động loại, xếp hạng, hoặc phê duyệt ứng viên thật dựa trên nhãn AI.

---

## 2. Chỉ số Xác minh Chính thức (Verified Metrics Only)

Mọi con số hiển thị trên UI/tài liệu chỉ được phép lấy từ bảng sau (nguồn: `models/model_metadata.json`, `reports/model_comparison.csv`, `reports/v2/model_comparison_v1_v2.csv`, `reports/BAO_CAO_TONG_HOP_MO_HINH_AI.md`):

### 2.1. Phân bố dữ liệu (1.500 mẫu mô phỏng)
- **Toàn bộ:** `1.500` dòng (`0` Not Hired: `1.035` = `69,0%`; `1` Hired: `465` = `31,0%`).
- **Tập Train (80%):** `1.200` dòng (`0`: `828`, `1`: `372`).
- **Tập Test lịch sử (20%):** `300` dòng (`0`: `207`, `1`: `93`).

### 2.2. Hiệu năng mô hình V1 & Đối chứng
| Bối cảnh đánh giá | Accuracy | Precision (Hired) | Recall (Hired) | F1 Hired | Balanced Accuracy | Macro F1 | Train F1 | TN / FP / FN / TP |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| **V1 — Test lịch sử (300 mẫu)** | `68,00%` | `48,39%` | `48,39%` | `48,39%` | `62,60%` | `62,60%` | `69,97%` | `159 / 48 / 48 / 45` |
| **V1 — 5-Fold Outer CV (1.200 mẫu Train)** | `64,83%` | `45,26%` | `60,77%` | `51,76% ± 3,34%` | `63,72%` | `62,02%` | `70,21%` | `552 / 276 / 146 / 226` |
| **V2 — 5-Fold Outer CV (đối chứng)** | `67,17%` | `48,26%` | `51,90%` | `49,79% ± 5,19%` | `62,96%` | `62,65%` | `66,33%` | `613 / 215 / 179 / 193` |
| **V2 Post7 — Test lịch sử (sâu 3, 6 lá)** | `69,67%` | `51,22%` | `45,16%` | `48,00%` | `62,92%` | `63,29%` | `57,99%` | `167 / 40 / 51 / 42` |
| **Dummy đa số (Test 300 mẫu)** | `69,00%` | `0,00%` | `0,00%` | `0,00%` | `50,00%` | `40,83%` | `0,00%` | `207 / 0 / 93 / 0` |
| **Baseline Entropy không giới hạn (sâu 21, 269 lá, Test)** | `68,67%` | `49,43%` | `46,24%` | `47,78%` | `62,49%` | `62,70%` | `100,00%` | `163 / 44 / 50 / 43` |

*Lưu ý bắt buộc khi trình bày:* Tập Test 300 mẫu đã được xem qua nhiều vòng V1 nên chỉ mang tính tham khảo; 5-Fold Outer CV phản ánh khả năng tổng quát hóa ngoài mẫu trên Train. Đối chứng FS08 (`F1 82,71%`) dùng `RecruitmentStrategy` không phải hiệu suất của mô hình web 6 trường.

### 2.3. Tầm quan trọng đặc trưng (`importance` — V1)
1. `SkillScore`: `0,2638` (`26,38%`)
2. `InterviewScore`: `0,2168` (`21,68%`)
3. `ExperienceYears`: `0,1732` (`17,32%`)
4. `PersonalityScore`: `0,1692` (`16,92%`)
5. `EducationLevel`: `0,1285` (`12,85%`)
6. `PreviousCompanies`: `0,0485` (`4,85%`)

---

## 3. Hợp đồng Nghiệp vụ, Vai trò & Trạng thái (Domain & Enum Contract)

- **Công nghệ mục tiêu (Giai đoạn 11–15):** Python `3.12.10`, Flask, Jinja2, HTML5/CSS3/Vanilla JS, SQLite, `ai_model.py`.
- **Vai trò người dùng (`users.role`):**
  - `hr` đang hoạt động xem mọi hồ sơ, xem thống kê và phân tích, tạo hồ sơ, sửa `review_status` và `notes` của mọi hồ sơ. Chỉ được xóa hồ sơ do mình tạo.
  - `admin` đang hoạt động có các quyền trên và xóa được mọi hồ sơ kể cả khi `created_by IS NULL`. Không sửa sáu đầu vào hay nhãn đã lưu.
  - **Out of Scope:** Không có cổng ứng viên, không tự đăng ký ứng tuyển, không upload CV.
- **Định danh hồ sơ phi PII (R4):**
  - Dùng `candidate_code` (ví dụ `UV-0001`) và `display_name` (tên giả lập phi định danh, ví dụ `"Ứng viên Mô phỏng 01"`).
  - **KHÔNG** lưu `email`, `phone`, số CCCD, địa chỉ hay bất kỳ thông tin cá nhân thật nào trong CSDL; tuyệt đối không đưa `candidate_code`/`display_name` vào `ai_model.py`.
- **Tài khoản Demo & 10 Hồ sơ Hạt giống Chuẩn (`seed_demo.sql` & `prototype/web/`):**
  - Tài khoản demo (chỉ dùng cho môi trường demo cục bộ; không hardcode mật khẩu thật trong mã Flask giai đoạn 11–15):
    - `hr_demo` (`role = 'hr'`, `is_active = 1`)
  - `admin_demo` (`role = 'admin'`, `is_active = 1`) tạo UV-0005, UV-0008 và UV-0010. Bảy hồ sơ còn lại thuộc `hr_demo`. Lấy `seed_demo.sql` làm chuẩn. Hash giữ chỗ chỉ phục vụ test schema.
  - 10 hồ sơ mô phỏng chuẩn (`UV-0001`..`UV-0010`), nhãn `predicted_label` được xác thực trực tiếp qua `ai_model.predict()` trên mô hình V1 đã đóng băng:

| Mã (`candidate_code`) | Tên giả lập (`display_name`) | 6 đầu vào (`Edu, Exp, Prev, Int, Skill, Pers`) | Nhãn V1 (`predicted_label`) | Trạng thái HR (`review_status`) |
|---|---|---|---|---|
| `UV-0001` | `Ứng viên Mô phỏng 01` | `1, 0, 1, 0, 0, 0` | `0` (`Not Hired`) | `pending_review` |
| `UV-0002` | `Ứng viên Mô phỏng 02` | `4, 15, 5, 100, 100, 100` | `1` (`Hired`) | `shortlisted` |
| `UV-0003` | `Ứng viên Mô phỏng 03` | `2, 3, 2, 85, 90, 80` | `0` (`Not Hired`) | `reviewed` |
| `UV-0004` | `Ứng viên Mô phỏng 04` | `3, 8, 2, 82, 88, 76` | `1` (`Hired`) | `pending_review` |
| `UV-0005` | `Ứng viên Mô phỏng 05` | `4, 10, 3, 91, 84, 70` | `1` (`Hired`) | `shortlisted` |
| `UV-0006` | `Ứng viên Mô phỏng 06` | `1, 2, 4, 45, 50, 40` | `0` (`Not Hired`) | `rejected_manual` |
| `UV-0007` | `Ứng viên Mô phỏng 07` | `2, 5, 1, 68, 72, 65` | `0` (`Not Hired`) | `reviewed` |
| `UV-0008` | `Ứng viên Mô phỏng 08` | `3, 12, 3, 75, 92, 85` | `1` (`Hired`) | `pending_review` |
| `UV-0009` | `Ứng viên Mô phỏng 09` | `2, 1, 3, 30, 35, 55` | `0` (`Not Hired`) | `rejected_manual` |
| `UV-0010` | `Ứng viên Mô phỏng 10` | `4, 6, 2, 88, 79, 62` | `1` (`Hired`) | `reviewed` |
- **Trạng thái xét duyệt HR (`candidates.review_status`) — ĐỘC LẬP 100% với nhãn AI:**

| Giá trị DB (`review_status`) | Nhãn UI tiếng Việt | Ý nghĩa nghiệp vụ |
|---|---|---|
| `pending_review` | `Chờ HR xem xét` | Giá trị mặc định khi tạo hồ sơ mới. |
| `reviewed` | `Đã xem xét` | HR đã kiểm tra hồ sơ và ghi nhận đánh giá. |
| `shortlisted` | `Đạt vòng sơ tuyển` | HR quyết định đưa hồ sơ vào vòng tiếp theo (mô phỏng). |
| `rejected_manual` | `Không tiếp tục` | HR tự đánh giá không tiếp tục (không tự động từ AI). |

### 3.1. Danh sách Yêu cầu Chức năng chuẩn (`FR-01` .. `FR-09`)

| Mã FR | Tên chức năng | Mức độ | Mô tả tóm tắt |
|---|---|---|---|
| `FR-01` | Đăng nhập & Đăng xuất hệ thống | Must | Xác thực tài khoản `hr`/`admin` bằng mật khẩu băm + session; đăng xuất qua `POST /logout` có CSRF. |
| `FR-02` | Tổng quan hệ thống (Dashboard) | Must | Thống kê tổng số hồ sơ mô phỏng, tỷ lệ nhãn `Hired`/`Not Hired`, phân bố `review_status`, bảng hồ sơ mới nhất. |
| `FR-03` | Nhập hồ sơ mô phỏng & 6 thuộc tính | Must | Form nhập `candidate_code`, `display_name`, `notes` và 6 trường số nguyên đúng thứ tự + ghi chú `EducationLevel` 1–4. |
| `FR-04` | Kiểm tra hợp lệ đầu vào | Must | Ràng buộc HTML5/JS khi rời ô số và gửi form + Server-side validation (kiểu số nguyên `int64`, miền giá trị, chống thiếu/thừa/sai thứ tự cột). |
| `FR-05` | Mô phỏng dự đoán & Hiển thị kết quả | Must | Gọi `ai_model.predict(model, frame)` → `list[str]`. Với một hồ sơ, lấy đúng một nhãn rồi ánh xạ `Not Hired` → `0`, `Hired` → `1` kèm banner học thuật; không hiển thị `% phù hợp`. |
| `FR-06` | Lưu trữ hồ sơ & Lịch sử dự đoán | Must | Lưu nguyên tử `candidates` + `predictions` vào SQLite trong cùng giao dịch (`review_status` mặc định `pending_review`). |
| `FR-07` | Quản lý, tìm kiếm, lọc, xem & xét duyệt hồ sơ | Must | Danh sách có tìm kiếm (`candidate_code`/`display_name`), lọc (`predicted_label`, `review_status`), xem chi tiết, cập nhật `review_status`/`notes`, xóa hồ sơ. |
| `FR-08` | Phân tích & minh bạch mô hình AI | Should | Trang chỉ đọc trình bày cấu hình V1, phân tách Test (300) vs 5-Fold Outer CV (1.200), Feature Importance, ma trận nhầm lẫn và 4 biểu đồ PNG. |
| `FR-09` | Xử lý lỗi & An toàn dữ liệu demo | Must | Trang lỗi `400`, `403`, `404`, `500` thân thiện; bảo vệ CSRF, escaping XSS, parameterized SQL, không rò rỉ stack trace. |

---

## 4. Hợp đồng Cơ sở dữ liệu SQLite (`docs/web_design/database/schema.sql`)

- Bắt buộc bật `PRAGMA foreign_keys = ON;` trên mọi kết nối SQLite.
- **Quan hệ hồ sơ và dự đoán** — FK + UNIQUE bảo đảm mỗi hồ sơ có 0 hoặc 1 dự đoán. Để đạt đúng 1 trong nghiệp vụ, sau suy luận phải ghi cả hai bản ghi trong cùng giao dịch và rollback toàn bộ nếu lỗi. Kiểm tra thiếu dự đoán bằng LEFT JOIN, vì INNER JOIN sẽ bỏ qua các hồ sơ đó.
- Không tạo `TRIGGER` tự động cập nhật `review_status` theo `predicted_label`. Không lưu `confidence_score`.
- **Quy tắc cập nhật `updated_at`:** Vì SQLite `DEFAULT` chỉ áp dụng khi `INSERT`, mọi câu lệnh SQL `UPDATE` trên `users` và `candidates` **bắt buộc** gán tường minh `updated_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now')`.

| Bảng | Cột | Kiểu & Ràng buộc | Ghi chú |
|---|---|---|---|
| `users` | `id` | `INTEGER PRIMARY KEY AUTOINCREMENT` | Khóa chính |
| `users` | `username` | `TEXT NOT NULL UNIQUE CHECK (length(trim(username)) BETWEEN 3 AND 50)` | Tên đăng nhập không rỗng |
| `users` | `password_hash` | `TEXT NOT NULL CHECK (length(trim(password_hash)) > 0)` | Chuỗi hash (Werkzeug PBKDF2/scrypt) |
| `users` | `role` | `TEXT NOT NULL DEFAULT 'hr' CHECK (role IN ('hr', 'admin'))` | Phân quyền |
| `users` | `is_active` | `INTEGER NOT NULL DEFAULT 1 CHECK (typeof(is_active) = 'integer' AND is_active IN (0, 1))` | Trạng thái tài khoản |
| `users` | `created_at`, `updated_at` | `TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))` | ISO-8601 UTC |
| `candidates` | `id` | `INTEGER PRIMARY KEY AUTOINCREMENT` | Khóa chính |
| `candidates` | `candidate_code` | `TEXT NOT NULL COLLATE NOCASE UNIQUE`, CHECK ký tự và độ dài | Sau khi bỏ khoảng trắng hai đầu, mã phải khớp toàn bộ `[A-Za-z0-9_-]{3,20}`, duy nhất không phân biệt hoa thường ASCII. |
| `candidates` | `display_name` | `TEXT NOT NULL CHECK (length(trim(display_name)) BETWEEN 2 AND 100)` | Tên giả lập phi PII |
| `candidates` | `education_level` | `INTEGER NOT NULL CHECK (typeof(education_level) = 'integer' AND education_level BETWEEN 1 AND 4)` | Tương ứng `EducationLevel` |
| `candidates` | `experience_years` | `INTEGER NOT NULL CHECK (typeof(experience_years) = 'integer' AND experience_years BETWEEN 0 AND 15)` | Tương ứng `ExperienceYears` |
| `candidates` | `previous_companies` | `INTEGER NOT NULL CHECK (typeof(previous_companies) = 'integer' AND previous_companies BETWEEN 1 AND 5)` | Tương ứng `PreviousCompanies` |
| `candidates` | `interview_score` | `INTEGER NOT NULL CHECK (typeof(interview_score) = 'integer' AND interview_score BETWEEN 0 AND 100)` | Tương ứng `InterviewScore` |
| `candidates` | `skill_score` | `INTEGER NOT NULL CHECK (typeof(skill_score) = 'integer' AND skill_score BETWEEN 0 AND 100)` | Tương ứng `SkillScore` |
| `candidates` | `personality_score` | `INTEGER NOT NULL CHECK (typeof(personality_score) = 'integer' AND personality_score BETWEEN 0 AND 100)` | Tương ứng `PersonalityScore` |
| `candidates` | `review_status` | `TEXT NOT NULL DEFAULT 'pending_review' CHECK (review_status IN ('pending_review', 'reviewed', 'shortlisted', 'rejected_manual'))` | Độc lập với AI |
| `candidates` | `notes` | `TEXT NOT NULL DEFAULT '' CHECK (length(notes) <= 1000)` | Ghi chú HR |
| `candidates` | `created_by` | `INTEGER REFERENCES users(id) ON DELETE SET NULL` | Người tạo |
| `candidates` | `created_at`, `updated_at` | `TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))` | ISO-8601 UTC |
| `predictions` | `id` | `INTEGER PRIMARY KEY AUTOINCREMENT` | Khóa chính |
| `predictions` | `candidate_id` | `INTEGER NOT NULL UNIQUE REFERENCES candidates(id) ON DELETE CASCADE` | Tối đa một dự đoán cho mỗi hồ sơ |
| `predictions` | `predicted_label` | `INTEGER NOT NULL CHECK (typeof(predicted_label) = 'integer' AND predicted_label IN (0, 1))` | `0` hoặc `1` (ép kiểu số nguyên SQLite) |
| `predictions` | `label_text` | `TEXT NOT NULL CHECK (label_text IN ('Not Hired', 'Hired'))` + `CHECK` chéo `0↔'Not Hired'`, `1↔'Hired'` | Nhãn văn bản khớp tuyệt đối |
| `predictions` | `model_version` | `TEXT NOT NULL DEFAULT 'V1'` | Phiên bản chốt |
| `predictions` | `model_name` | `TEXT NOT NULL DEFAULT 'decision_tree_entropy_sk172.pkl'` | Tên tệp mô hình |
| `predictions` | `model_sha256` | `TEXT NOT NULL DEFAULT 'a5ca4e3107223c05f02075975abad4991ece4559195b67cc3076249be191490f'` | Toàn vẹn mô hình |
| `predictions` | `predicted_by` | `INTEGER REFERENCES users(id) ON DELETE SET NULL` | Người kích hoạt |
| `predictions` | `predicted_at` | `TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))` | ISO-8601 UTC |

*(Lưu ý đối chiếu `schema.sql`: các cột `INTEGER` đầu vào `education_level`, `experience_years`, `previous_companies`, `interview_score`, `skill_score`, `personality_score` và `users.is_active` đều bổ sung `typeof(col) = 'integer'` trong mệnh đề `CHECK` để chặn số thực như `2.5` ngay ở tầng SQLite.)*

**Indexes chuẩn:** `idx_candidates_review_status`, `idx_candidates_created_at`, `idx_predictions_predicted_label`, `idx_predictions_predicted_at` (cộng thêm chỉ mục UNIQUE tự động trên `predictions(candidate_id)`).

---

## 5. Hợp đồng Route Flask (`docs/web_design/02_SYSTEM_ARCHITECTURE.md`)

- **Phân biệt lỗi Auth vs Authz vs CSRF:**
  - Chưa đăng nhập truy cập route bảo vệ (`GET` hoặc `POST` có session hết hạn) → `302` chuyển hướng tới `/login`.
  - Người dùng có `is_active = 0` bị từ chối ở `POST /login` (`401`) và bị hủy session + chuyển hướng `302` về `/login` nếu bị vô hiệu hóa khi đang giữ session.
  - Đã đăng nhập nhưng không đủ quyền (VD: tài khoản `hr` xóa hồ sơ do người khác tạo hoặc `created_by IS NULL`) → `403 Forbidden`.
  - Hàm Jinja `csrf_token()` lấy hoặc khởi tạo `session["_csrf_token"]` bằng `secrets.token_urlsafe(32)` khi render. Tên trường ẩn là `csrf_token`. Kiểm tra phiên trước trên route bảo vệ. Mọi POST còn lại, kể cả đăng nhập, phải có đúng một token khớp phiên, sai hoặc thiếu trả `403`. Xóa phiên cũ và cấp token mới sau đăng nhập, xóa phiên khi đăng xuất.
  - Sau khi bỏ khoảng trắng hai đầu, mã phải khớp toàn bộ `[A-Za-z0-9_-]{3,20}`, duy nhất không phân biệt hoa thường ASCII. Trùng mã kể cả khi hai yêu cầu ghi đồng thời → rollback và `400`. Sáu số nhận từ form phải khớp toàn bộ `[0-9]+` sau trim, sau đó kiểm tra miền trước khi tạo DataFrame. Chỉ nhận mỗi trường một lần, bỏ trống ghi chú được phép.
  - Route dùng `<id>` trong ví dụ là cách viết ngắn của `<int:candidate_id>`. Lỗi nội bộ bất ngờ trả `500` chung, không lộ dữ liệu hệ thống.

| Route | Method | Auth | CSRF | Đầu vào / Tham số | Đầu ra & Status Code | FR |
|---|---|---|---|---|---|---|
| `/` | `GET` | Không | Không | — | `302` → `/dashboard` (đã login & `is_active=1`) hoặc `/login` | `FR-01` |
| `/login` | `GET`, `POST` | Không | `POST`: Có | `username`, `password`, `csrf_token` | `GET`: `200`; `POST` đúng & `is_active=1`: `302` → `/dashboard`; sai thông tin hoặc `is_active=0`: `401` + flash; thiếu CSRF: `403` | `FR-01` |
| `/logout` | `POST` | Có (`hr`/`admin`, `is_active=1`) | Có | `csrf_token` | Xóa session, `302` → `/login` (`403` nếu thiếu CSRF) | `FR-01` |
| `/dashboard` | `GET` | Có (`hr`/`admin`, `is_active=1`) | Không | — | `200` (KPI tổng hợp, phân bố nhãn & `review_status`, 5 hồ sơ mới) | `FR-02` |
| `/candidates/new` | `GET`, `POST` | Có (`hr`/`admin`, `is_active=1`) | `POST`: Có | `candidate_code`, `display_name`, 6 trường int, `notes`, `csrf_token` | `GET`: `200`; `POST` hợp lệ: gọi `ai_model.predict()`, lưu `candidates` + `predictions` nguyên tử, `302` → `/candidates/<id>/result`; lỗi validate/trùng mã: `400`; thiếu CSRF: `403`; lỗi AI/DB khác: `500` | `FR-03`, `FR-04`, `FR-05`, `FR-06` |
| `/candidates/<int:candidate_id>/result` | `GET` | Có (`hr`/`admin`, `is_active=1`) | Không | Path: `candidate_id` | `200` (trang **Kết quả dự đoán mô phỏng**: nhãn `0`/`1`, cảnh báo học thuật, tóm tắt 6 đầu vào, tuyệt đối không có `% phù hợp`, liên kết tới `/candidates/<id>` và `/candidates/new`); `404` nếu thiếu | `FR-05` |
| `/candidates` | `GET` | Có (`hr`/`admin`, `is_active=1`) | Không | Query: `q`, `predicted_label` (`0`/`1`), `review_status`, `page` | `200` (bảng hồ sơ mới nhất trước, 6 dòng/trang + bộ lọc); `400` nếu tham số lọc/trang sai định dạng | `FR-07` |
| `/candidates/<int:candidate_id>` | `GET` | Có (`hr`/`admin`, `is_active=1`) | Không | Path: `candidate_id` | `200` (chi tiết 6 trường, nhãn AI, form xét duyệt độc lập); `404` nếu không tồn tại | `FR-05`, `FR-07` |
| `/candidates/<int:candidate_id>/review` | `POST` | Có (`hr`/`admin`, `is_active=1`) | Có | `review_status`, `notes`, `csrf_token` | Cập nhật `review_status`, `notes` và `updated_at`, `302` → `/candidates/<id>`; `400` nếu enum/độ dài sai; `403` nếu thiếu CSRF; `404` nếu thiếu | `FR-07` |
| `/candidates/<int:candidate_id>/delete` | `POST` | Có (`admin` hoặc `created_by == current_user.id`, `is_active=1`) | Có | `csrf_token` | Xóa hồ sơ (cascade `predictions`), `302` → `/candidates`; `403` nếu sai quyền hoặc thiếu CSRF; `404` nếu thiếu | `FR-07` |
| `/model-analysis` | `GET` | Có (`hr`/`admin`, `is_active=1`) | Không | — | `200` (chỉ số V1/V2 xác minh, Test vs CV, 4 ảnh nghiên cứu) | `FR-08` |
| Error Handlers | `*` | — | — | — | Render trang lỗi sạch `400`, `403`, `404`, `500` | `FR-09` |

---

## 6. Hợp đồng UI/UX & Prototype Offline (`prototype/web/`)

- **Thư mục tự chứa:** Toàn bộ prototype nằm trong `prototype/web/`, chạy qua HTTP server cục bộ (`http://127.0.0.1:<port>/`), **không** gọi CDN, **không** dùng tài nguyên ngoài Internet, **không** gửi dữ liệu ra ngoài.
- **Tài nguyên ảnh nghiên cứu:** Sao chép 4 ảnh vào `prototype/web/assets/images/` (`cay_quyet_dinh.png`, `muc_do_quan_trong.png`, `learning_curve.png`, `ty_le_nhan.png`). Không sửa file gốc trong `static/images/` hoặc `reports/v2/figures/`.
- **Danh sách trang HTML chuẩn (`prototype/web/` — 7 trang chức năng + 1 entry `index.html`):**
  1. `index.html` — Điểm vào gọn (chuyển hướng/liên kết tới `login.html` và `dashboard.html` để tránh 404 tại `/`).
  2. `login.html` — Đăng nhập HR/Admin demo (`FR-01`), gắn nhãn rõ ràng *"Prototype giao diện tĩnh — không xác thực backend thật"*, hỗ trợ tài khoản demo `hr_demo` / `admin_demo`.
  3. `dashboard.html` — Tổng quan KPI, biểu đồ/thanh tỷ lệ nhãn & trạng thái xét duyệt, danh sách hồ sơ gần đây (`FR-02`).
  4. `candidate_new.html` — Nhập hồ sơ & 6 thuộc tính (`FR-03`, `FR-04`, `FR-05`, `FR-06`) kèm validation min/max, ghi chú `EducationLevel` 1–4 chưa xác minh tên bằng cấp, lưu vào `localStorage` và điều hướng sang `result.html`.
  5. `result.html` — Trang **Kết quả dự đoán mô phỏng** (`FR-05`, tương ứng `/candidates/<id>/result`): hiển thị nhãn mô phỏng `Hired`/`Not Hired`, tóm tắt 6 thuộc tính đã nhập, banner minh họa học thuật (làm rõ JS prototype mô phỏng luồng tương tác cục bộ — suy luận thật bằng `decision_tree_entropy_sk172.pkl` chạy ở Flask Backend giai đoạn 11–15), không có `% phù hợp` hay khuyến nghị tuyển/loại, nút chuyển sang `candidate_detail.html` hoặc `candidate_new.html`.
  6. `candidates.html` — Danh sách hồ sơ, tìm kiếm `candidate_code`/`display_name`, lọc `predicted_label` & `review_status`, xóa hồ sơ (`FR-07`).
  7. `candidate_detail.html` — Chi tiết hồ sơ, nhãn mô phỏng tách biệt hoàn toàn khỏi khối cập nhật `review_status` & `notes` (`FR-05`, `FR-07`).
  8. `model_analysis.html` — Thông tin mô hình V1 (`KEEP V1`), tách biệt Historical Test (300) vs 5-Fold Outer CV (1.200), so sánh V2, Feature Importance, ma trận nhầm lẫn và 4 biểu đồ PNG (`FR-08`).
- **Quy tắc mô phỏng dự đoán trong JS Prototype (`prototype/web/`):**
  - 10 hồ sơ hạt giống `UV-0001`..`UV-0010` khởi tạo với nhãn V1 chính xác từ Bảng mục 3.
  - Khi HR nhập hồ sơ mới trên `candidate_new.html`, JS chỉ chạy quy tắc minh họa cục bộ gọn nhẹ để phản hồi luồng UI (tuyệt đối không tự tạo `% phù hợp` hay thay thế `ai_model.py`), đồng thời hiển thị banner rõ ràng: *"Kết quả minh họa luồng giao diện trên prototype tĩnh; mô hình `models/decision_tree_entropy_sk172.pkl` sẽ được gọi qua `ai_model.py` ở giai đoạn Flask 11–15."*
- **Design System (CSS Custom Properties — Modern Enterprise HR Light Theme, Indigo/Navy):**
  - Bảng màu chuẩn: `--color-bg: #F8FAFC`, `--color-surface: #FFFFFF`, `--color-surface-alt: #F1F5F9`, `--color-border: #E2E8F0`, `--color-text: #0F172A`, `--color-text-muted: #475569`, `--color-primary: #3730A3`, `--color-primary-hover: #312E81`, `--color-navy: #0F172A`, `--color-hired-bg: #ECFDF5`, `--color-hired-text: #065F46`, `--color-not-hired-bg: #F1F5F9`, `--color-not-hired-text: #334155`, `--color-warning-bg: #FFFBEB`, `--color-warning-text: #92400E`, `--color-danger: #B91C1C`.
  - Hỗ trợ đầy đủ `:hover`, `:focus-visible`, `:active`, `:disabled`, `[aria-invalid="true"]`, điều hướng bàn phím (`skip-link`, `Tab`, `Escape`), responsive Desktop (`1440×900`) và Mobile (`390×844`). Không lạm dụng gradient, glassmorphism, animation hay màu neon.
