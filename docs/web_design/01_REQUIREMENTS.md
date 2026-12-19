# ĐẶC TẢ YÊU CẦU HỆ THỐNG (SRS) — `DecisionTree_Recruitment` (GIAI ĐOẠN 07–10)

> **Mã tài liệu:** `01_REQUIREMENTS.md`  
> **Vai trò thực hiện:** Business Analyst (`M1`)  
> **Nguồn chuẩn đối chiếu:** `docs/web_design/00_SHARED_CONTRACT.md`, `models/model_metadata.json`, `reports/BAO_CAO_TONG_HOP_MO_HINH_AI.md`, `ai_model.py`  
> **Phạm vi tài liệu:** Phân tích và đặc tả yêu cầu phần mềm cho website demo học thuật hỗ trợ nhân sự (HR) trên dữ liệu mô phỏng (giai đoạn thiết kế 07–10, làm đầu vào thống nhất cho giai đoạn lập trình 11–15). Tài liệu này **không** triển khai mã nguồn production hay huấn luyện lại mô hình AI.

---

## 1. Bối cảnh, Mục tiêu & Nguyên tắc Đóng băng AI (AI Freeze)

### 1.1. Bối cảnh & Mục tiêu dự án
`DecisionTree_Recruitment` là đồ án học thuật minh họa ứng dụng thuật toán **Cây quyết định (`DecisionTreeClassifier`)** vào bài toán phân loại nhị phân quyết định tuyển dụng (`HiringDecision`: `0` = `Not Hired`, `1` = `Hired`) trên bộ dữ liệu mô phỏng Kaggle *Predicting Hiring Decisions in Recruitment Data* (`1.500` bản ghi, `data/raw/recruitment_data.csv`).

Trong thực tế nghiên cứu (Giai đoạn 00–06), nhóm đã hoàn tất khảo sát dữ liệu, tối ưu mô hình V1, thực hiện đối chứng V2 (Nested Cross Validation, phân tích lỗi, cắt tỉa), và ban hành kết luận chính thức **`KEEP V1 · CONDITIONAL READY`** cho môi trường demo học thuật:
- **Mục tiêu nghiệp vụ của website (Giai đoạn 07–15):** Xây dựng ứng dụng web nội bộ (Flask + Jinja2 + SQLite) phục vụ nhân sự (`HR`) và quản trị viên demo (`Admin`) nhập 6 thuộc tính đầu vào của **hồ sơ mô phỏng**, chạy suy luận qua mô hình V1 đã đóng băng, hiển thị nhãn phân loại học thuật rõ ràng, lưu trữ hồ sơ kèm lịch sử dự đoán vào SQLite, và thực hiện quy trình xét duyệt thủ công hoàn toàn độc lập với nhãn AI.
- **Giới hạn học thuật bắt buộc:** Dữ liệu gốc có kích thước nhỏ (`1.500` dòng), là dữ liệu tổng hợp (synthetic), không chứa thông tin ngành nghề/vị trí tuyển dụng, và phụ thuộc mạnh vào biến ngữ cảnh `RecruitmentStrategy` (không đưa vào đầu vào web). Do đó, hệ thống chỉ phục vụ **minh họa, giảng dạy và thử nghiệm quy trình hỗ trợ sơ tuyển trên hồ sơ giả lập**, tuyệt đối không dùng để đánh giá, xếp hạng hoặc loại ứng viên thật.

### 1.2. Nguyên tắc Đóng băng AI (AI Freeze)
Toàn bộ thiết kế yêu cầu và tích hợp giai đoạn sau phải kế thừa nguyên trạng các thành phần AI đã khóa, không chỉnh sửa, không huấn luyện lại:
1. **Điểm vào suy luận duy nhất:** `ai_model.py` với 3 hàm chuẩn `load_model()`, `validate(frame, meta=META)`, và `predict(model, frame)`. Tuyệt đối không viết module dự đoán mới hoặc nạp các tệp pickle cũ (`decision_tree_model.pkl`, `features.pkl`, `decision_tree_baseline.pkl`, `decision_tree_optimized.pkl`).
2. **Tệp mô hình & Metadata chính thức:**
   - Mô hình: `models/decision_tree_entropy_sk172.pkl` (SHA-256: `a5ca4e3107223c05f02075975abad4991ece4559195b67cc3076249be191490f`).
   - Metadata chuẩn: `models/model_metadata.json`.
   - Dữ liệu gốc tham chiếu: `data/raw/recruitment_data.csv` (SHA-256: `282faa349f5e6a817c347209502be41212d2eb2b4985bfd5c45ce3308221f68a`).
   - Cấu hình cây V1 cố định: `DecisionTreeClassifier(criterion="entropy", splitter="best", max_depth=7, min_samples_split=2, min_samples_leaf=5, class_weight="balanced", random_state=42, ccp_alpha=0.0)` → **độ sâu tối đa `7`, `72` nút lá**.
3. **Môi trường Python mục tiêu:** Python `3.12.10`, `scikit-learn==1.7.2`, `joblib==1.5.2`, `pandas==2.3.3`, `numpy==2.2.6`, `scipy==1.16.3`, `matplotlib==3.11.2`.
4. **Cấm suy diễn xác suất/tỷ lệ phù hợp:** `ai_model.predict()` trả về `list[str]` gồm các nhãn `"Not Hired"` hoặc `"Hired"`. Nghiêm cấm gọi `predict_proba` hoặc quy đổi tỷ lệ mẫu tại nút lá thành `"% phù hợp"` hay `"điểm tin cậy"`.

### 1.3. Đặc tả 6 thuộc tính đầu vào & Thuộc tính bị loại bỏ
Mô hình V1 yêu cầu đầu vào `pandas.DataFrame` kiểu `int64` gồm đúng **6 cột theo thứ tự cố định** từ `models/model_metadata.json`:

| Thứ tự | Tên cột `ai_model.py` | Tên trường DB / Form | Kiểu dữ liệu | Miền hợp lệ (gồm 2 đầu) | Tầm quan trọng V1 (`importance`) | Quy tắc hiển thị & ngữ nghĩa bắt buộc |
|---:|---|---|---|---:|---:|---|
| 1 | `EducationLevel` | `education_level` | `int64` | `1 .. 4` | `0,1285` (`12,85%`) | **Giữ nguyên mã số gốc `1`, `2`, `3`, `4`** (`"Mã 1"`..`"Mã 4"`). **CẤM** tự gán tên bằng cấp (THPT/Đại học/Thạc sĩ...) vì chưa được xác minh từ nguồn Kaggle (`"1-4, original codes, degree names unverified"`). |
| 2 | `ExperienceYears` | `experience_years` | `int64` | `0 .. 15` | `0,1732` (`17,32%`) | Số năm kinh nghiệm (số nguyên `0–15`). |
| 3 | `PreviousCompanies` | `previous_companies` | `int64` | `1 .. 5` | `0,0485` (`4,85%`) | Số công ty từng làm việc (số nguyên `1–5`). |
| 4 | `InterviewScore` | `interview_score` | `int64` | `0 .. 100` | `0,2168` (`21,68%`) | Điểm phỏng vấn (số nguyên `0–100`). |
| 5 | `SkillScore` | `skill_score` | `int64` | `0 .. 100` | `0,2638` (`26,38%`) | Điểm kỹ năng chuyên môn (số nguyên `0–100`). |
| 6 | `PersonalityScore` | `personality_score` | `int64` | `0 .. 100` | `0,1692` (`16,92%`) | Điểm đánh giá tính cách (số nguyên `0–100`). |

**Các thuộc tính bị loại bỏ khỏi đầu vào mô hình và form nhập liệu:**
- `Age` (Tuổi) và `Gender` (Giới tính): Loại bỏ để hạn chế nguy cơ thiên lệch/phân biệt đối xử về nhân khẩu học.
- `DistanceFromCompany` (Khoảng cách đến công ty): Không phản ánh trực tiếp năng lực chuyên môn.
- `RecruitmentStrategy` (Chiến lược tuyển dụng): Phản ánh chính sách tuyển dụng nội bộ tại thời điểm thu thập dữ liệu thay vì năng lực cá nhân; chỉ được trích dẫn làm bối cảnh đối chứng (nhánh `FS08`) tại trang Phân tích mô hình (`FR-08`), tuyệt đối không đưa vào form dự đoán.

### 1.4. Các chỉ số hiệu năng đã xác minh (Verified Metrics Only)
Mọi số liệu trình bày trên tài liệu và trang Phân tích mô hình phải trích xuất chính xác từ bảng dưới đây (`1.500` bản ghi gốc: `1.035` nhãn `0` = `69,0%`, `465` nhãn `1` = `31,0%`; chia phân tầng `80:20` thành Train `1.200` dòng [`828` âm / `372` dương] và Test `300` dòng [`207` âm / `93` dương]):

| Bối cảnh đánh giá | Accuracy | Precision (`Hired`) | Recall (`Hired`) | F1 `Hired` | Balanced Accuracy | Macro F1 | Train F1 | TN / FP / FN / TP |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| **V1 — Test lịch sử (`300` mẫu)** | `68,00%` | `48,39%` | `48,39%` | `48,39%` | `62,60%` | `62,60%` | `69,97%` | `159 / 48 / 48 / 45` |
| **V1 — 5-Fold Outer CV (`1.200` mẫu Train)** | `64,83%` | `45,26%` | `60,77%` | `51,76% ± 3,34%` | `63,72%` | `62,02%` | `70,21%` | `552 / 276 / 146 / 226` |
| **V2 — 5-Fold Outer CV (đối chứng)** | `67,17%` | `48,26%` | `51,90%` | `49,79% ± 5,19%` | `62,96%` | `62,65%` | `66,33%` | `613 / 215 / 179 / 193` |
| **V2 Post7 — Test lịch sử (sâu `3`, `6` lá)** | `69,67%` | `51,22%` | `45,16%` | `48,00%` | `62,92%` | `63,29%` | `57,99%` | `167 / 40 / 51 / 42` |
| **Dummy đa số (Test `300` mẫu)** | `69,00%` | `0,00%` | `0,00%` | `0,00%` | `50,00%` | `40,83%` | `0,00%` | `207 / 0 / 93 / 0` |
| **Baseline Entropy không giới hạn (sâu `21`, `269` lá, Test)** | `68,67%` | `49,43%` | `46,24%` | `47,78%` | `62,49%` | `62,70%` | `100,00%` | `163 / 44 / 50 / 43` |

> **Lưu ý diễn giải bắt buộc:** Tập Test `300` mẫu đã được sử dụng qua nhiều vòng đánh giá V1 nên chỉ mang tính tham khảo lịch sử; kết quả **5-Fold Outer CV trên `1.200` mẫu Train** (`F1 Hired = 51,76% ± 3,34%`) phản ánh khả năng tổng quát hóa ngoài mẫu. Đối chứng `FS08` (`F1 = 82,71% ± 2,81%`) có sử dụng `RecruitmentStrategy`, **không** phải hiệu năng của mô hình web 6 trường.

---

## 2. Tác nhân (Actors) & Phân quyền Demo

### 2.1. Danh sách Tác nhân trong phạm vi hệ thống
Hệ thống chỉ phục vụ người dùng nội bộ trong môi trường demo học thuật:

| Tác nhân | Mã vai trò (`users.role`) | Tài khoản demo chuẩn | Mô tả vai trò & Quyền hạn |
|---|---|---|---|
| **Nhân viên Nhân sự (HR)** | `'hr'` | `hr_demo` (`is_active = 1`) | Tác nhân chính. Được phép đăng nhập/đăng xuất, xem Dashboard tổng quan, tạo hồ sơ mô phỏng mới (6 trường), chạy dự đoán mô phỏng, xem trang kết quả dự đoán, tra cứu/tìm kiếm/lọc danh sách hồ sơ, xem chi tiết hồ sơ, cập nhật `review_status` và `notes`, xem trang Phân tích mô hình (`FR-08`). Chỉ được phép **xóa** hồ sơ do chính tài khoản mình tạo (`created_by == current_user.id`). |
| **Quản trị viên Demo (Admin)** | `'admin'` | `admin_demo` (`is_active = 1`) | Kế thừa toàn bộ quyền nghiệp vụ của `hr`. Có thêm quyền **xóa bất kỳ hồ sơ mô phỏng nào** trong hệ thống (bao gồm hồ sơ không còn chủ sở hữu (`created_by IS NULL`) hoặc hồ sơ do tài khoản khác tạo) để phục vụ dọn dẹp dữ liệu demo, và xem thông tin trạng thái mô hình. |

### 2.2. Quy tắc Định danh Phi PII (Không lưu dữ liệu cá nhân thật)
Khác với bản nháp sơ khởi trong `1.txt` từng liệt kê minh họa `full_name`, `email`, `phone`, thiết kế chính thức áp dụng **nguyên tắc phi định danh (Non-PII)** tuyệt đối nhằm bảo vệ an toàn dữ liệu và đúng bản chất dữ liệu tổng hợp:
- Mỗi hồ sơ chỉ sử dụng `candidate_code` (mã giả lập duy nhất, ví dụ `UV-0001`..`UV-0010`) và `display_name` (tên giả lập phi định danh, ví dụ `"Ứng viên Mô phỏng 01"`).
- **Cấm thu thập và lưu trữ** họ tên thật, email, số điện thoại, số CCCD/CMND, địa chỉ cư trú, ảnh chân dung hoặc tệp CV.
- Tuyệt đối **không** truyền `candidate_code`, `display_name`, hoặc `notes` vào đầu vào của `ai_model.predict()`.

---

## 3. Phân loại Phạm vi MoSCoW (`Must` / `Should` / `Could` / `Out of Scope`)

### 3.1. Phân loại các Yêu cầu Chức năng chính & Bổ sung

| Nhóm MoSCoW | Mã / Hạng mục | Phân loại & Đánh giá chi tiết |
|---|---|---|
| **Must Have** *(Bắt buộc cho MVP Demo)* | `FR-01` — Đăng nhập & Đăng xuất hệ thống | Xác thực `hr`/`admin` qua session + mật khẩu băm; kiểm tra `is_active = 1`; đăng xuất bằng `POST /logout` có CSRF. |
| **Must Have** | `FR-02` — Tổng quan hệ thống (Dashboard) | Hiển thị tổng số hồ sơ mô phỏng, tỷ lệ nhãn `Hired`/`Not Hired`, phân bố 4 trạng thái `review_status`, bảng 5 hồ sơ mới nhất. |
| **Must Have** | `FR-03` — Nhập hồ sơ mô phỏng & 6 thuộc tính | Form nhập `candidate_code`, `display_name`, `notes` và đúng 6 trường `int64` theo thứ tự metadata kèm ghi chú `EducationLevel` 1–4. |
| **Must Have** | `FR-04` — Kiểm tra hợp lệ đầu vào | Kiểm tra HTML5/JS phía client và kiểm tra nghiêm ngặt phía server (kiểu số nguyên `int64`, miền `[lo, hi]`, không thiếu/thừa/sai thứ tự cột, không trùng `candidate_code`). |
| **Must Have** | `FR-05` — Mô phỏng dự đoán & Hiển thị kết quả | Gọi `ai_model.predict(model, frame)` → `list[str]`. Với một hồ sơ, lấy đúng một nhãn rồi ánh xạ `Not Hired` → `0`, `Hired` → `1` và hiển thị tại trang kết quả riêng (`/candidates/<id>/result`) kèm banner cảnh báo học thuật; không hiển thị `% phù hợp`. |
| **Must Have** | `FR-06` — Lưu trữ hồ sơ & Lịch sử dự đoán | Lưu nguyên tử bản ghi vào bảng `candidates` (mặc định `review_status = 'pending_review'`) và `predictions` trong cùng giao dịch SQLite. |
| **Must Have** | `FR-07` — Quản lý, tìm kiếm, lọc, xem & xét duyệt hồ sơ | Danh sách phân trang có tìm kiếm (`candidate_code`/`display_name`), lọc (`predicted_label`, `review_status`), xem chi tiết, cập nhật độc lập `review_status`/`notes`, và xóa hồ sơ đúng quyền. |
| **Must Have** | `FR-09` — Xử lý lỗi & An toàn dữ liệu demo | Trang lỗi thân thiện `400`, `403`, `404`, `500` (không lộ stack trace); bảo vệ CSRF, XSS auto-escaping, parameterized SQL. |
| **Should Have** *(Nên có trong phạm vi demo)* | `FR-08` — Phân tích & Minh bạch mô hình AI | Trang chỉ đọc (`/model-analysis`) trình bày cấu hình V1, phân tách Test (`300`) và 5-Fold Outer CV (`1.200`), đối chứng V2/Dummy/Baseline, Feature Importance, ma trận nhầm lẫn và 4 biểu đồ PNG (`cay_quyet_dinh.png`, `muc_do_quan_trong.png`, `learning_curve.png`, `ty_le_nhan.png`). |
| **Could Have** *(Cân nhắc bổ sung sau giai đoạn 15 nếu còn thời gian, không bắt buộc trong V1 web)* | Xuất danh sách hồ sơ ra CSV (`Export CSV`) | *Đánh giá:* Hữu ích cho giảng viên/HR xuất bảng hồ sơ mô phỏng để báo cáo. Tuy nhiên chưa thuộc 8 chức năng bắt buộc và không có route trong hợp đồng giai đoạn 07–10; xếp mức `Could` (để dành mở rộng sau). |
| **Could Have** | Dự đoán hàng loạt từ file CSV (`Batch Prediction`) | *Đánh giá:* `ai_model.predict()` vốn hỗ trợ DataFrame nhiều dòng, nhưng giao diện nhập hàng loạt làm tăng độ phức tạp kiểm lỗi từng dòng và xung đột với quy trình tạo từng hồ sơ `candidate_code` gắn `review_status`; xếp mức `Could` ngoài bản chốt hiện tại. |
| **Could Have** | Giao diện quản trị tài khoản (`Admin User Management`) | *Đánh giá:* Trong phạm vi demo học thuật chỉ cần 2 tài khoản hạt giống (`hr_demo`, `admin_demo`) nạp từ `seed_demo.sql`. Chức năng tạo/khóa tài khoản qua UI chưa cần thiết ở giai đoạn đầu; xếp `Could`. |

### 3.2. Danh sách Ngoài Phạm vi (**Out of Scope**)
Các hạng mục sau bị **loại bỏ hoàn toàn** khỏi giai đoạn 07–15 để đảm bảo đúng mục tiêu học thuật và nguyên tắc AI Freeze:
1. **Cổng ứng viên (Candidate Portal) & Tự đăng ký ứng tuyển:** Không cho phép ứng viên truy cập, tự tạo tài khoản hay nộp hồ sơ.
2. **Tải lên và phân tích CV (CV Upload / Resume Parsing):** Không nhận file PDF/DOCX, không OCR/NLP trích xuất thông tin.
3. **Tự động tuyển dụng hoặc loại ứng viên thật:** Không gửi email mời nhận việc/từ chối tự động, không tạo trigger tự đổi `review_status` theo `predicted_label`.
4. **Huấn luyện lại hoặc tinh chỉnh mô hình trên web:** Không chạy `fit()`, `GridSearchCV`, Nested CV hay cập nhật tệp `.pkl` từ dữ liệu người dùng nhập.
5. **Thay đổi kiến trúc sang hệ thống doanh nghiệp (Production ATS):** Không dùng React/Next.js/Vue, Django/FastAPI, PostgreSQL, không tích hợp SSO/LDAP, và không triển khai lên Internet công cộng.

---

## 4. Sơ đồ Use Case (Mermaid)

Sơ đồ dưới đây mô tả ranh giới hệ thống và tương tác của hai tác nhân `HR` và `Admin` với 9 Use Case tương ứng `FR-01`..`FR-09`:

```mermaid
flowchart LR
    HR(["Nhân viên HR (role = hr)"])
    ADMIN(["Quản trị viên Demo (role = admin)"])

    subgraph SYS["Hệ thống Web Demo Hỗ trợ Sơ tuyển — DecisionTree_Recruitment"]
        direction TB
        UC01["UC-01: Đăng nhập & Đăng xuất (FR-01)"]
        UC02["UC-02: Xem Tổng quan Dashboard (FR-02)"]
        UC03["UC-03: Nhập hồ sơ mô phỏng & 6 thuộc tính (FR-03, FR-04)"]
        UC05["UC-05: Chạy dự đoán mô phỏng & Xem kết quả (FR-05, FR-06)"]
        UC07["UC-07: Tra cứu, Lọc & Xem chi tiết hồ sơ (FR-07)"]
        UC08["UC-08: Cập nhật trạng thái xét duyệt HR & Ghi chú (FR-07)"]
        UC09["UC-09: Xóa hồ sơ mô phỏng (FR-07)"]
        UC04["UC-04: Xem Phân tích & Minh bạch mô hình AI (FR-08)"]
        UC06["UC-06: Xử lý lỗi & Bảo vệ an toàn hệ thống (FR-09)"]
    end

    HR --> UC01
    HR --> UC02
    HR --> UC03
    HR --> UC07
    HR --> UC08
    HR --> UC09
    HR --> UC04

    ADMIN -.->|"Kế thừa toàn bộ quyền HR + Xóa mọi hồ sơ"| HR
    ADMIN --> UC09

    UC03 -.->|"«include» Validate & Gọi ai_model.predict() + Lưu SQLite"| UC05
    UC07 -.->|"«extend» Xem kết quả dự đoán hoặc chuyển xét duyệt"| UC08
    UC03 -.->|"«extend» Đầu vào sai / Lỗi CSRF / 400-403-500"| UC06
    UC09 -.->|"«extend» Không đủ quyền (403) / Không tìm thấy (404)"| UC06
```

---

## 5. Đặc tả Use Case Chi tiết

> **Quy ước chung.** Trừ `/`, `/login` và trang lỗi, phải kiểm tra phiên và tài khoản đang hoạt động trước. Thiếu phiên hoặc bị khóa → `302` về `/login`. Mọi POST sau bước này, kể cả đăng nhập, phải có `csrf_token` từ helper `csrf_token()` khớp `session["_csrf_token"]`, nếu sai trả `403`.

### UC-01: Đăng nhập & Đăng xuất hệ thống (`FR-01`)
- **Tác nhân:** `HR`, `Admin`.
- **Tiền điều kiện:** Người dùng có tài khoản trong bảng `users` với `is_active = 1`.
- **Luồng chính (Đăng nhập):**
  1. Người dùng truy cập `/` hoặc `/login` (`GET /login`).
  2. Hệ thống hiển thị biểu mẫu đăng nhập gồm `username`, `password` và `csrf_token` ẩn (trên prototype tĩnh gắn nhãn *"Prototype giao diện tĩnh — không xác thực backend thật"*).
  3. Người dùng nhập thông tin và gửi `POST /login`.
  4. Hệ thống kiểm tra CSRF, đối chiếu `username` và kiểm chứng mật khẩu bằng hàm băm (`Werkzeug` PBKDF2/scrypt) cùng điều kiện `is_active = 1`.
5. Xóa phiên cũ, lưu `user_id`, tạo `_csrf_token` mới và chuyển hướng `302` tới `/dashboard`. Đọc vai trò và tình trạng tài khoản từ DB theo request.
- **Luồng chính (Đăng xuất):**
  1. Người dùng đã đăng nhập nhấn nút Đăng xuất gửi `POST /logout` kèm `csrf_token`.
  2. Hệ thống hủy session hiện tại và trả về `302` chuyển hướng tới `/login`.
- **Luồng rẽ nhánh / Ngoại lệ:**
  - *E1 — Sai tên đăng nhập, sai mật khẩu, hoặc `is_active = 0`:* Hệ thống không tạo session, trả mã `401 Unauthorized` và hiển thị thông báo chung (*"Tên đăng nhập hoặc mật khẩu không hợp lệ, hoặc tài khoản đã bị vô hiệu hóa"*, không tiết lộ trường nào sai).
  - *E2 — Thiếu/sai `csrf_token`:* Trả về `403 Forbidden`.
  - *E3 — Người dùng đang giữ session nhưng bị vô hiệu hóa (`is_active = 0`):* Hủy session ở tầng kiểm tra trước request và chuyển hướng `302` về `/login`.
- **Hậu điều kiện:** Phiên làm việc được thiết lập an toàn hoặc bị xóa sạch khi đăng xuất.

---

### UC-02: Xem Tổng quan hệ thống — Dashboard (`FR-02`)
- **Tác nhân:** `HR`, `Admin`.
- **Tiền điều kiện:** Đã đăng nhập (`is_active = 1`).
- **Luồng chính:**
  1. Người dùng truy cập `GET /dashboard` (hoặc được chuyển hướng sau đăng nhập).
  2. Hệ thống truy vấn SQLite tổng hợp các chỉ số:
     - Tổng số hồ sơ mô phỏng hiện có trong `candidates`.
     - Số lượng và tỷ lệ phân bố nhãn dự đoán `Hired` (`1`) vs `Not Hired` (`0`) từ `predictions`.
     - Số lượng theo 4 trạng thái `review_status` (`pending_review`, `reviewed`, `shortlisted`, `rejected_manual`).
     - Danh sách tối đa 5 hồ sơ mới nhất (kèm `candidate_code`, `display_name`, `predicted_label`, `review_status`, `created_at`).
  3. Hệ thống trả về `200 OK` hiển thị giao diện Dashboard cùng các liên kết nhanh tới `/candidates/new`, `/candidates`, `/model-analysis`.
- **Luồng rẽ nhánh / Ngoại lệ:**
  - *E1 — CSDL chưa có hồ sơ nào:* Hiển thị các KPI ở mức `0` và trạng thái rỗng thân thiện kèm nút kêu gọi tạo hồ sơ mô phỏng đầu tiên.
- **Hậu điều kiện:** Người dùng nắm được bức tranh tổng quan hồ sơ và trạng thái xét duyệt hiện tại.

---

### UC-03: Nhập hồ sơ mô phỏng & Kiểm tra hợp lệ đầu vào (`FR-03`, `FR-04`)
- **Tác nhân:** `HR`, `Admin`.
- **Tiền điều kiện:** Đã đăng nhập (`is_active = 1`).
- **Luồng chính:**
  1. Người dùng truy cập `GET /candidates/new`.
  2. Hệ thống hiển thị form nhập gồm:
     - Thông tin định danh phi PII: `candidate_code` (`3..20` ký tự), `display_name` (`2..100` ký tự), `notes` (tùy chọn, tối đa `1.000` ký tự).
     - Đúng **6 thuộc tính đầu vào mô hình**: `education_level` (`1..4`, hiển thị rõ mã `1..4` kèm ghi chú chưa xác minh tên bằng cấp), `experience_years` (`0..15`), `previous_companies` (`1..5`), `interview_score` (`0..100`), `skill_score` (`0..100`), `personality_score` (`0..100`).
3. Kiểm tra sáu số khi rời ô và trước khi gửi. Sau khi bỏ khoảng trắng hai đầu, mã phải khớp toàn bộ `[A-Za-z0-9_-]{3,20}`, duy nhất không phân biệt hoa thường ASCII.
  4. Người dùng nhấn nút **"Chạy dự đoán & Lưu hồ sơ"** gửi `POST /candidates/new` kèm `csrf_token`.
  5. Server thực hiện kiểm tra hợp lệ nghiêm ngặt: trim chuỗi, kiểm tra độ dài `candidate_code`/`display_name`/`notes`, kiểm tra tính duy nhất `candidate_code`, ép kiểu và kiểm tra 6 trường là số nguyên nằm đúng miền `[lo, hi]` theo `models/model_metadata.json`, sau đó đóng gói `pandas.DataFrame` đúng thứ tự 6 cột `int64` và gọi `ai_model.validate()`.
  6. Chuyển tiếp sang `UC-05` để chạy dự đoán và lưu giao dịch.
- **Luồng rẽ nhánh / Ngoại lệ:**
  - *E1 — Sai định dạng, ngoài miền `[lo, hi]`, không phải số nguyên, hoặc thiếu trường:* Server từ chối, không gọi mô hình, không ghi DB, trả `400 Bad Request` và render lại form kèm dữ liệu đã nhập và thông báo lỗi cụ thể tại từng trường.
  - *E2 — Trùng `candidate_code` đã tồn tại:* Trả `400 Bad Request` và thông báo mã hồ sơ đã tồn tại.
  - *E3 — Thiếu/sai `csrf_token`:* Trả `403 Forbidden`.
- **Hậu điều kiện:** Dữ liệu đầu vào sạch, đúng schema và sẵn sàng cho suy luận V1.

---

### UC-04: Xem Phân tích & Minh bạch mô hình AI (`FR-08`)
- **Tác nhân:** `HR`, `Admin`.
- **Tiền điều kiện:** Đã đăng nhập (`is_active = 1`).
- **Luồng chính:**
  1. Người dùng truy cập `GET /model-analysis`.
  2. Hệ thống hiển thị trang chỉ đọc gồm:
     - Thông tin phiên bản mô hình chốt (`V1 — KEEP V1`, `decision_tree_entropy_sk172.pkl`, `criterion="entropy"`, `max_depth=7`, `min_samples_leaf=5`, `class_weight="balanced"`, `72` nút lá).
     - Bảng so sánh minh bạch giữa **Tập Test lịch sử (`300` mẫu)** và **5-Fold Outer CV (`1.200` mẫu Train)**, cùng đối chứng `V2`, `Post7`, `Dummy`, `Baseline`, và giải thích rõ vai trò đối chứng `FS08` (có `RecruitmentStrategy`, không dùng cho web).
     - Tầm quan trọng 6 thuộc tính (`SkillScore` `26,38%` .. `PreviousCompanies` `4,85%`).
     - Ma trận nhầm lẫn và 4 biểu đồ nghiên cứu PNG (`cay_quyet_dinh.png`, `muc_do_quan_trong.png`, `learning_curve.png`, `ty_le_nhan.png`).
     - Mục hạn chế học thuật & nguyên tắc không tự động hóa quyết định tuyển dụng.
- **Luồng rẽ nhánh / Ngoại lệ:**
  - *E1 — Thiếu tệp ảnh tĩnh (nếu có sự cố triển khai):* Hiển thị văn bản mô tả thay thế (`alt`) mà không làm hỏng bố cục trang.
- **Hậu điều kiện:** Người dùng hiểu rõ cơ chế cây quyết định và giới hạn khoa học của mô hình V1.

---

### UC-05: Mô phỏng dự đoán, Lưu trữ nguyên tử & Xem trang Kết quả (`FR-05`, `FR-06`)
- **Tác nhân:** `HR`, `Admin`.
- **Tiền điều kiện:** Đầu vào từ `UC-03` vượt qua bước kiểm tra hợp lệ và đối tượng mô hình V1 đã được nạp thành công qua `ai_model.load_model()`.
- **Luồng chính:**
  1. Hệ thống tạo `DataFrame` 1 dòng đúng 6 cột `int64` (`EducationLevel`, `ExperienceYears`, `PreviousCompanies`, `InterviewScore`, `SkillScore`, `PersonalityScore`) và gọi `ai_model.predict(model, frame)`.
2. Gọi `ai_model.predict(model, frame)` → `list[str]`. Với một hồ sơ, lấy đúng một nhãn rồi ánh xạ `Not Hired` → `0`, `Hired` → `1`. Sai số phần tử hoặc nhãn ngoài metadata → `500`, không ghi.
  3. Hệ thống mở **1 giao dịch SQLite nguyên tử (`BEGIN ... COMMIT`)**:
     - `INSERT` bản ghi vào `candidates` với `review_status = 'pending_review'` (mặc định), `created_by = current_user.id`.
     - `INSERT` bản ghi vào `predictions` với `candidate_id`, `predicted_label` (`0` hoặc `1`), `label_text` (`'Not Hired'` hoặc `'Hired'`), `model_version = 'V1'`, `model_name`, `model_sha256`, `predicted_by = current_user.id`.
  4. Hệ thống trả về `302` chuyển hướng tới trang kết quả riêng `GET /candidates/<int:candidate_id>/result`.
  5. Khi nhận `GET /candidates/<int:candidate_id>/result`, hệ thống trả `200 OK` hiển thị:
     - Nhãn mô phỏng (`Hired — Được tuyển (Nhãn mô phỏng)` hoặc `Not Hired — Không được tuyển (Nhãn mô phỏng)`).
     - Banner cảnh báo học thuật nêu rõ kết quả chỉ mang tính tham khảo trên dữ liệu mô phỏng, **không** hiển thị `% phù hợp` hay khuyến nghị tuyển/loại tự động.
     - Tóm tắt 6 thông số đầu vào đã nhập và trạng thái hiện tại `Chờ HR xem xét` (`pending_review`).
     - Các nút điều hướng tới `/candidates/<id>` (để xét duyệt HR) hoặc `/candidates/new` (nhập hồ sơ tiếp theo).
- **Luồng rẽ nhánh / Ngoại lệ:**
- *E1 — Lỗi ghi SQLite.* Rollback cả hai bản ghi. Nếu xung đột duy nhất của mã hồ sơ, trả `400` kể cả lúc ghi đồng thời. Lỗi nội bộ khác trả `500` và ghi log an toàn.
  - *E2 — Truy cập `/candidates/<id>/result` với `id` không tồn tại:* Trả về `404 Not Found`.
- **Hậu điều kiện:** Hồ sơ mô phỏng và kết quả dự đoán V1 được lưu nhất quán 1:1 trong SQLite; kết quả hiển thị minh bạch, tách biệt với xét duyệt HR.

---

### UC-06: Xử lý lỗi & Bảo vệ an toàn dữ liệu (`FR-09`)
- **Tác nhân:** Hệ thống (phản hồi cho `HR`, `Admin`, hoặc yêu cầu không hợp lệ).
- **Tiền điều kiện:** Phát sinh ngoại lệ trong quá trình xử lý request HTTP.
- **Luồng chính:**
  1. Hệ thống bắt các mã lỗi chuẩn (`400 Bad Request`, `403 Forbidden`, `404 Not Found`, `500 Internal Server Error`).
  2. Hệ thống ghi log kỹ thuật ở phía server (không xuất ra giao diện người dùng).
  3. Hệ thống render trang lỗi HTML sạch theo đúng Design System, hiển thị mã lỗi, thông điệp tiếng Việt dễ hiểu và nút quay về `/dashboard` hoặc `/login`.
- **Luồng rẽ nhánh / Ngoại lệ:** Không có (đây là luồng xử lý ngoại lệ cuối).
- **Hậu điều kiện:** Không rò rỉ stack trace, truy vấn SQL, đường dẫn máy chủ hay bí mật cấu hình ra trình duyệt.

---

### UC-07: Tra cứu, Lọc danh sách & Xem chi tiết hồ sơ (`FR-07`)
- **Tác nhân:** `HR`, `Admin`.
- **Tiền điều kiện:** Đã đăng nhập (`is_active = 1`).
- **Luồng chính (Danh sách & Lọc):**
  1. Người dùng truy cập `GET /candidates` kèm các tham số truy vấn tùy chọn: `q` (tìm theo `candidate_code` hoặc `display_name`), `predicted_label` (`0` hoặc `1`), `review_status` (`pending_review`, `reviewed`, `shortlisted`, `rejected_manual`), `page` (phân trang).
  2. Hệ thống thực thi truy vấn SQL tham số hóa (JOIN `candidates` và `predictions`), trả `200 OK` hiển thị bảng hồ sơ có cột tách biệt rõ giữa **Nhãn AI (`predicted_label`)** và **Trạng thái HR (`review_status`)**.
- **Luồng chính (Xem chi tiết):**
  1. Người dùng chọn một hồ sơ để truy cập `GET /candidates/<int:candidate_id>`.
  2. Hệ thống truy vấn thông tin hồ sơ + bản ghi `predictions` gắn kèm, trả `200 OK` hiển thị đầy đủ 6 thuộc tính, nhãn AI (chỉ đọc), siêu dữ liệu mô hình (`V1`, tên tệp, thời điểm dự đoán) và khối form **Xét duyệt của HR** độc lập.
- **Luồng rẽ nhánh / Ngoại lệ:**
  - *E1 — Không có bản ghi khớp bộ lọc:* Hiển thị thông báo không tìm thấy dữ liệu và nút đặt lại bộ lọc (`200 OK`).
  - *E2 — `candidate_id` không tồn tại:* Trả về `404 Not Found`.
- **Hậu điều kiện:** Người dùng xem được chính xác dữ liệu hồ sơ và kết quả dự đoán đã lưu.

---

### UC-08: Cập nhật trạng thái xét duyệt HR & Ghi chú (`FR-07`)
- **Tác nhân:** `HR`, `Admin`.
- **Tiền điều kiện:** Đã đăng nhập (`is_active = 1`); hồ sơ `candidate_id` tồn tại trong DB.
- **Luồng chính:**
  1. Tại trang chi tiết `/candidates/<id>`, người dùng chọn giá trị mới cho `review_status` (`pending_review`, `reviewed`, `shortlisted`, `rejected_manual`), chỉnh sửa `notes` (`0..1000` ký tự) và gửi `POST /candidates/<int:candidate_id>/review` kèm `csrf_token`.
  2. Server kiểm tra `csrf_token`, kiểm tra `candidate_id` tồn tại, kiểm tra `review_status` thuộc tập enum hợp lệ và `length(notes) <= 1000`.
  3. Server cập nhật `review_status`, `notes` và gán tường minh `updated_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now')` trên bảng `candidates`. **Tuyệt đối không sửa đổi bảng `predictions` hoặc chạy lại AI.**
  4. Hệ thống trả về `302` chuyển hướng về `/candidates/<id>` kèm thông báo cập nhật thành công.
- **Luồng rẽ nhánh / Ngoại lệ:**
  - *E1 — `review_status` ngoài enum hoặc `notes` vượt quá `1000` ký tự:* Trả `400 Bad Request` và không ghi DB.
  - *E2 — Thiếu/sai `csrf_token`:* Trả `403 Forbidden`.
  - *E3 — `candidate_id` không tồn tại:* Trả `404 Not Found`.
- **Hậu điều kiện:** Quyết định đánh giá của con người (`review_status`, `notes`) được lưu độc lập hoàn toàn với nhãn dự đoán AI.

---

### UC-09: Xóa hồ sơ mô phỏng (`FR-07`)
- **Tác nhân:** `HR` (chỉ xóa hồ sơ do mình tạo), `Admin` (xóa mọi hồ sơ).
- **Tiền điều kiện:** Đã đăng nhập (`is_active = 1`); hồ sơ `candidate_id` tồn tại.
- **Luồng chính:**
  1. Từ danh sách `/candidates` hoặc chi tiết `/candidates/<id>`, người dùng nhấn nút Xóa và xác nhận trên hộp thoại xác nhận (tránh bấm nhầm).
  2. Trình duyệt gửi `POST /candidates/<int:candidate_id>/delete` kèm `csrf_token`.
  3. Server kiểm tra `csrf_token`, kiểm tra hồ sơ tồn tại, và kiểm tra quyền sở hữu: `current_user.role == 'admin'` **HOẶC** `candidate.created_by == current_user.id`.
  4. Server thực hiện xóa bản ghi trong `candidates`; nhờ `PRAGMA foreign_keys = ON` và `ON DELETE CASCADE`, bản ghi tương ứng trong `predictions` được xóa tự động theo.
  5. Hệ thống trả về `302` chuyển hướng về `/candidates` kèm thông báo đã xóa hồ sơ.
- **Luồng rẽ nhánh / Ngoại lệ:**
  - *E1 — Tài khoản `hr` cố xóa hồ sơ do người khác tạo hoặc hồ sơ không còn chủ sở hữu (`created_by IS NULL`):* Server từ chối và trả về `403 Forbidden`.
  - *E2 — Thiếu/sai `csrf_token`:* Trả `403 Forbidden`.
  - *E3 — `candidate_id` không tồn tại:* Trả `404 Not Found`.
- **Hậu điều kiện:** Hồ sơ và kết quả dự đoán liên quan được gỡ bỏ khỏi SQLite một cách an toàn.

---

## 6. Quy tắc Nghiệp vụ (Business Rules)

| Mã BR | Tên quy tắc | Nội dung quy định bắt buộc |
|---|---|---|
| **BR-01** | Đóng băng mô hình V1 (AI Freeze) | Mọi dự đoán trên web bắt buộc đi qua `ai_model.load_model()` và `ai_model.predict()` sử dụng `models/decision_tree_entropy_sk172.pkl` (khớp SHA-256 và `models/model_metadata.json`). Không huấn luyện lại, không thay đổi siêu tham số, không dùng tệp pickle cũ. |
| **BR-02** | Giữ nguyên mã gốc `EducationLevel` 1–4 | Trường `EducationLevel` chỉ nhận và hiển thị mã số nguyên `1`, `2`, `3`, `4` (`"Mã 1"`..`"Mã 4"`). Cấm gán nhãn tên bằng cấp (THPT/Cử nhân/Thạc sĩ/Tiến sĩ) vì chưa có tài liệu nguồn xác minh. |
| **BR-03** | Đúng 6 thuộc tính & Thứ tự metadata | Đầu vào mô hình luôn gồm đúng 6 trường `int64` theo thứ tự: `EducationLevel` (`1..4`), `ExperienceYears` (`0..15`), `PreviousCompanies` (`1..5`), `InterviewScore` (`0..100`), `SkillScore` (`0..100`), `PersonalityScore` (`0..100`). Loại bỏ `Age`, `Gender`, `DistanceFromCompany`, `RecruitmentStrategy`. |
| **BR-04** | Tách biệt 100% Nhãn AI & Trạng thái HR | `predictions.predicted_label` (`0`/`1`) và `candidates.review_status` (`pending_review`, `reviewed`, `shortlisted`, `rejected_manual`) là hai khái niệm độc lập. Cấm tạo trigger hoặc logic tự động gán `review_status` dựa trên `predicted_label`. |
| **BR-05** | Không tự động loại/tuyển & Không `% phù hợp` | Nhãn `0` (`Not Hired`) hoặc `1` (`Hired`) chỉ là nhãn phân loại mô phỏng học thuật. Cấm tự động từ chối/phê duyệt ứng viên, cấm xếp hạng theo AI, và cấm hiển thị `"% phù hợp"` hay `"điểm tin cậy"`. |
| **BR-06** | Phi định danh cá nhân (Zero Real PII) | Hồ sơ chỉ dùng `candidate_code` (`3..20` ký tự) và `display_name` giả lập (`2..100` ký tự). Không thu thập/lưu email, số điện thoại, CCCD, địa chỉ, CV; không đưa `candidate_code`/`display_name`/`notes` vào mô hình AI. |
| **BR-07** | Trạng thái khởi tạo mặc định khi lưu | Mọi hồ sơ mới tạo qua `/candidates/new` đều có `review_status` mặc định là `'pending_review'` (`Chờ HR xem xét`), bất kể mã nhãn sau ánh xạ. |
| **BR-08** | Lưu nguyên tử Hồ sơ & Dự đoán | Việc tạo bản ghi `candidates` và bản ghi `predictions` (quan hệ 1:1) phải nằm trong cùng 1 giao dịch SQLite; nếu một bước lỗi thì rollback toàn bộ. |
| **BR-09** | Phân quyền xóa hồ sơ | Tài khoản `admin` được xóa mọi hồ sơ; tài khoản `hr` chỉ được xóa hồ sơ có `created_by == current_user.id`. Các thao tác xem, thêm, tìm kiếm, xét duyệt dùng chung cho cả `hr` và `admin` có `is_active = 1`. |
| **BR-10** | Cập nhật tường minh `updated_at` | Mọi câu lệnh `UPDATE` trên `users` và `candidates` phải gán tường minh `updated_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now')` (UTC ISO-8601). |
| **BR-11** | Trung thực số liệu nghiên cứu | Mọi số liệu đánh giá hiển thị trên giao diện phải trích đúng từ `00_SHARED_CONTRACT.md` / `model_metadata.json`, luôn phân tách rõ Test lịch sử (`300` mẫu) và 5-Fold Outer CV (`1.200` mẫu). |

---

## 7. Yêu cầu Chức năng (`FR-01` .. `FR-09`) & Phi Chức năng (`NFR-01` .. `NFR-08`)

### 7.1. Yêu cầu Chức năng (`FR-01` .. `FR-09`)

| Mã FR | Mức độ | Mô tả chi tiết & Ràng buộc đối chiếu `00_SHARED_CONTRACT.md` | Route liên quan |
|---|---|---|---|
| **FR-01** | Must | **Đăng nhập & Đăng xuất:** Hỗ trợ đăng nhập bằng `username` + `password` (kiểm tra `password_hash` và `is_active = 1`), duy trì session cookie an toàn; đăng xuất qua `POST /logout` có `csrf_token`. Chưa đăng nhập truy cập route bảo vệ sẽ chuyển hướng `302` tới `/login`. | `GET /`, `GET/POST /login`, `POST /logout` |
| **FR-02** | Must | **Dashboard tổng quan:** Hiển thị các thẻ KPI (tổng hồ sơ mô phỏng, số/tỷ lệ `Hired` vs `Not Hired`, phân bố 4 trạng thái `review_status`) và bảng 5 hồ sơ tạo gần nhất. | `GET /dashboard` |
| **FR-03** | Must | **Nhập hồ sơ mô phỏng & 6 thuộc tính:** Cung cấp form nhập `candidate_code`, `display_name`, `notes` và đúng 6 trường số nguyên theo thứ tự metadata (`education_level`, `experience_years`, `previous_companies`, `interview_score`, `skill_score`, `personality_score`), có ghi chú rõ mã `EducationLevel` 1–4. | `GET /candidates/new` |
| **FR-04** | Must | **Kiểm tra hợp lệ đầu vào:** Kiểm tra khi rời ô số và khi gửi ở client (HTML5 `type="number"`, `step="1"`, `min`/`max`, `required`) và bắt buộc kiểm tra lại toàn bộ ở server: không rỗng, khớp toàn bộ `[0-9]+` sau trim, nằm đúng miền `[1,4]`, `[0,15]`, `[1,5]`, `[0,100]`, `[0,100]`, `[0,100]`, kiểm tra độ dài `candidate_code` (`3..20`), `display_name` (`2..100`), `notes` (`0..1000`), kiểm tra trùng `candidate_code`, và kiểm tra `ai_model.validate()`. Lỗi trả `400`. | `POST /candidates/new`, `POST /candidates/<id>/review` |
| **FR-05** | Must | **Mô phỏng dự đoán & Hiển thị kết quả:** Gọi `ai_model.predict(model, frame)` bằng mô hình V1 đã nạp sẵn một lần khi khởi động; chuyển hướng tới trang kết quả riêng hiển thị nhãn `0` (`Not Hired — Không được tuyển (Nhãn mô phỏng)`) hoặc `1` (`Hired — Được tuyển (Nhãn mô phỏng)`), tóm tắt 6 đầu vào và banner học thuật; không hiển thị `% phù hợp`. | `POST /candidates/new`, `GET /candidates/<id>/result`, `GET /candidates/<id>` |
| **FR-06** | Must | **Lưu trữ hồ sơ & Lịch sử dự đoán:** Lưu nguyên tử 1 bản ghi `candidates` (`review_status = 'pending_review'`) và 1 bản ghi `predictions` (lưu `predicted_label`, `label_text`, `model_version='V1'`, `model_name`, `model_sha256`, `predicted_by`, `predicted_at`) vào SQLite. | `POST /candidates/new` |
| **FR-07** | Must | **Quản lý, tìm kiếm, lọc, xem & xét duyệt hồ sơ:** Danh sách `/candidates` hỗ trợ tìm theo `q` (`candidate_code`/`display_name`), lọc theo `predicted_label` (`0`/`1`) và `review_status`, phân trang; trang `/candidates/<id>` xem chi tiết và cho phép cập nhật `review_status` + `notes` qua `POST /candidates/<id>/review`; hỗ trợ xóa hồ sơ qua `POST /candidates/<id>/delete` đúng quyền (`admin` hoặc `created_by == current_user.id`). | `GET /candidates`, `GET /candidates/<id>`, `POST /candidates/<id>/review`, `POST /candidates/<id>/delete` |
| **FR-08** | Should | **Phân tích & Minh bạch mô hình AI:** Trang chỉ đọc hiển thị thông số V1 đã khóa, bảng so sánh Test (`300`) vs 5-Fold Outer CV (`1.200`) vs đối chứng V2/Dummy/Baseline, Feature Importance 6 thuộc tính, ma trận nhầm lẫn và 4 hình PNG nghiên cứu. | `GET /model-analysis` |
| **FR-09** | Must | **Xử lý lỗi & An toàn dữ liệu demo:** Cung cấp error handlers chuẩn cho `400`, `403`, `404`, `500`; thực thi kiểm tra CSRF trên mọi `POST` thay đổi trạng thái; không để lộ thông tin nhạy cảm khi xảy ra lỗi. | Error handlers `*` |

### 7.2. Yêu cầu Phi Chức năng (`NFR-01` .. `NFR-08`)

| Mã NFR | Nhóm chất lượng | Đặc tả yêu cầu cụ thể |
|---|---|---|
| **NFR-01** | **Bảo mật (Security)** | Mật khẩu người dùng phải băm bằng thuật toán an toàn (`Werkzeug` PBKDF2/scrypt); `SECRET_KEY` đọc từ biến môi trường (không hardcode trong code); cookie session bật `HttpOnly` và `SameSite=Lax`; mọi `POST` thay đổi trạng thái đều phải xác thực `csrf_token`. |
| **NFR-02** | **An toàn truy vấn & Đầu ra** | 100% truy vấn SQLite dùng parameterized SQL (`?` placeholders), tuyệt đối không nối chuỗi SQL; toàn bộ dữ liệu hiển thị qua Jinja2 bật auto-escaping chống XSS. |
| **NFR-03** | **Toàn vẹn AI (AI Integrity)** | Khi ứng dụng Flask khởi động, gọi `ai_model.load_model()` đúng 1 lần để xác minh phiên bản `scikit-learn==1.7.2`, SHA-256 của `.pkl`, tên/thứ tự 6 cột và siêu tham số; nếu sai lệch thì dừng khởi tạo hoặc báo lỗi rõ ràng, không suy đoán thay thế. |
| **NFR-04** | **Tính nhất quán dữ liệu (Data Integrity)** | Bắt buộc bật `PRAGMA foreign_keys = ON;` trên mọi kết nối SQLite; ràng buộc `CHECK`, `UNIQUE`, `NOT NULL`, `ON DELETE CASCADE`/`SET NULL` thực thi ở tầng DB song song với validation tầng ứng dụng. |
| **NFR-05** | **Hiệu năng cục bộ (Performance)** | Trên môi trường `localhost`, thời gian phản hồi tải trang Dashboard/Danh sách/Chi tiết `< 300 ms` và thời gian suy luận 1 hồ sơ qua mô hình đã nạp sẵn trong bộ nhớ `< 100 ms`. |
| **NFR-06** | **Tính khả dụng & Trải nghiệm (Usability & A11y)** | Giao diện tiếng Việt chuẩn xác, phong cách Enterprise HR nền sáng (Indigo/Navy), phân biệt màu sắc và nhãn văn bản rõ ràng giữa `Hired`/`Not Hired` và `review_status`; hỗ trợ điều hướng bàn phím (`skip-link`, `Tab`, `focus-visible`), hiển thị responsive chuẩn trên Desktop (`1440×900`) và Mobile (`390×844`). |
| **NFR-07** | **Khả năng bảo trì (Maintainability)** | Thiết kế theo kiến trúc Flask phân lớp rõ ràng (Presentation / Routing / Service / Data Access / AI Integration), tách biệt prototype tĩnh (`prototype/web/`) khỏi tài nguyên production dự kiến (`templates/`, `static/`). |
| **NFR-08** | **Vận hành offline & Tự chứa** | Prototype giai đoạn 07–10 (`prototype/web/`) và ứng dụng Flask giai đoạn 11–15 chạy hoàn toàn cục bộ trên `127.0.0.1` (`localhost`), không phụ thuộc CDN hay dịch vụ bên ngoài. |

---

## 8. Tiêu chí Chấp nhận & Phân biệt Kết quả AI với Quản lý Hồ sơ

### 8.1. Tiêu chí Chấp nhận (Acceptance Criteria)

| Mã AC | Liên kết FR/BR | Tiêu chí kiểm chứng cụ thể |
|---|---|---|
| **AC-01** | `FR-01`, `NFR-01` | Truy cập `/dashboard`, `/candidates`, `/candidates/new`, `/model-analysis` khi chưa đăng nhập đều chuyển hướng `302` về `/login`. Đăng nhập đúng `hr_demo`/`admin_demo` vào được `/dashboard`; sai mật khẩu hoặc `is_active = 0` trả `401`; `POST /logout` thiếu CSRF trả `403`, đủ CSRF hủy session và về `/login`. |
| **AC-02** | `FR-03`, `FR-04`, `BR-02`, `BR-03` | Form `/candidates/new` hiển thị đủ 6 trường số nguyên đúng thứ tự metadata, `EducationLevel` chỉ hiển thị mã `1..4` kèm ghi chú chưa xác minh tên bằng cấp, không có trường PII (`email`/`phone`) và không có 4 thuộc tính bị loại (`Age`, `Gender`, `DistanceFromCompany`, `RecruitmentStrategy`). Nhập số thực, chữ, hoặc giá trị ngoài biên (`EducationLevel=5`, `SkillScore=101`, `PreviousCompanies=0`) đều bị chặn và trả `400`. |
| **AC-03** | `FR-05`, `BR-01`, `BR-05` | Gửi 10 bộ thông số hạt giống `UV-0001`..`UV-0010` qua `ai_model.predict()` trả về nhãn khớp 100% bảng chuẩn trong `00_SHARED_CONTRACT.md`. Trang `/candidates/<id>/result` hiển thị rõ nhãn mô phỏng, banner cảnh báo học thuật và **không** có bất kỳ `% phù hợp` nào. |
| **AC-04** | `FR-06`, `BR-07`, `BR-08` | Sau khi tạo hồ sơ hợp lệ, SQLite có đúng 1 dòng mới trong `candidates` với `review_status = 'pending_review'` và 1 dòng tương ứng trong `predictions` (`model_version = 'V1'`). Nếu mô phỏng lỗi khi ghi `predictions`, dòng trong `candidates` không được tồn tại (rollback). |
| **AC-05** | `FR-07`, `BR-04`, `BR-10` | Cập nhật `review_status` sang `shortlisted` hoặc `rejected_manual` qua `POST /candidates/<id>/review` làm thay đổi `review_status`, `notes`, `updated_at` trong `candidates`, đồng thời giữ nguyên 100% `predicted_label` và `predicted_at` trong `predictions`. |
| **AC-06** | `FR-07`, `BR-09` | Tài khoản `hr` xóa hồ sơ do chính mình tạo thành công (`302` → `/candidates`, cascade xóa `predictions`), nhưng bị từ chối `403` khi xóa hồ sơ của người khác hoặc hồ sơ không còn chủ sở hữu (`created_by IS NULL`). Tài khoản `admin` xóa được mọi hồ sơ. |
| **AC-07** | `FR-02`, `FR-07` | Dashboard tính đúng tổng số hồ sơ, tỷ lệ nhãn và phân bố `review_status`; trang `/candidates` tìm kiếm `q` và lọc kết hợp `predicted_label` + `review_status` trả đúng tập con và phân trang chính xác. |
| **AC-08** | `FR-08`, `BR-11` | Trang `/model-analysis` hiển thị đúng toàn bộ chỉ số Test (`300`), 5-Fold Outer CV (`1.200`), Feature Importance và 4 ảnh PNG; có chú thích rõ `FS08` chỉ là đối chứng và Test `300` mang tính tham khảo lịch sử. |
| **AC-09** | `FR-09`, `NFR-01`, `NFR-02` | Sau kiểm tra phiên trên route bảo vệ, mọi `POST` thiếu/sai CSRF trả `403`; nhập `<script>alert(1)</script>` vào `display_name`/`notes` bị escape an toàn khi render; truy cập ID không tồn tại trả `404` sạch sẽ. |
| **AC-10** | Phạm vi Out of Scope | Không tồn tại route/giao diện đăng ký ứng viên, upload CV, huấn luyện lại mô hình hay trigger tự động gán `review_status` theo kết quả AI. |

### 8.2. Bảng Phân biệt Kết quả Dự đoán AI và Quản lý Hồ sơ HR

| Tiêu chí so sánh | Kết quả Dự đoán AI (`predictions`) | Quản lý & Xét duyệt Hồ sơ HR (`candidates`) |
|---|---|---|
| **Bản chất nghiệp vụ** | Nhãn phân loại học thuật do cây quyết định V1 suy luận từ 6 con số đầu vào. | Quy trình theo dõi, đánh giá và ra quyết định nhân sự của con người (HR). |
| **Bảng & Cột lưu trữ** | Bảng `predictions`: `predicted_label` (`0`/`1`), `label_text` (`Not Hired`/`Hired`), `model_version`, `model_sha256`, `predicted_at`. | Bảng `candidates`: `review_status` (`pending_review`, `reviewed`, `shortlisted`, `rejected_manual`), `notes`, `updated_at`. |
| **Giá trị hợp lệ** | Nhị phân cứng: `0` (`Not Hired`) hoặc `1` (`Hired`). | 4 trạng thái quy trình: `Chờ HR xem xét`, `Đã xem xét`, `Đạt vòng sơ tuyển`, `Không tiếp tục`. |
| **Ai tạo / cập nhật** | Hệ thống tự động sinh 1 lần khi tạo hồ sơ qua `ai_model.predict()`; chỉ đọc trên các màn hình sau. | Người dùng `HR` / `Admin` chủ động cập nhật bất kỳ lúc nào qua `POST /candidates/<id>/review`. |
| **Quan hệ ràng buộc** | **Độc lập 100%:** Thay đổi `review_status` không chạy lại AI; nhãn AI (`0` hay `1`) tuyệt đối không tự động ép `review_status` thành `shortlisted` hay `rejected_manual`. | Có thể `shortlisted` dù AI dự đoán `Not Hired` (hoặc ngược lại `rejected_manual` dù AI dự đoán `Hired`) dựa trên đánh giá chuyên môn và ghi chú của HR. |
| **Cách hiển thị trên UI** | Gắn huy hiệu nhãn mô phỏng + banner cảnh báo học thuật; không có `% phù hợp` hay từ ngữ phán quyết tuyển dụng. | Hiển thị thành cột/thẻ trạng thái riêng biệt và khối biểu mẫu xét duyệt thủ công kèm ô ghi chú `notes`. |
