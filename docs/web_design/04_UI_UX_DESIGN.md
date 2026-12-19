# TÀI LIỆU THIẾT KẾ UI/UX & PROTOTYPE GIAO DIỆN (`04_UI_UX_DESIGN.md`)

> **Dự án:** `DecisionTree_Recruitment` — Giai đoạn thiết kế 07–10  
> **Vai trò thực hiện:** UI/UX Designer & Prototype Developer (`M4`)  
> **Hợp đồng tham chiếu:** `docs/web_design/00_SHARED_CONTRACT.md`, `models/model_metadata.json`, `reports/BAO_CAO_TONG_HOP_MO_HINH_AI.md`  
> **Sản phẩm mã nguồn giao diện mẫu:** `prototype/web/` (HTML5 + CSS3 + Vanilla JS tự chứa ngoại tuyến)

---

## 1. Định hướng Thẩm mỹ & Nguyên tắc Thiết kế

Giao diện được thiết kế theo phong cách **Modern Enterprise HR Dashboard (Nền sáng — Indigo/Navy)** hướng tới sự rõ ràng, tin cậy và nghiêm túc trong bối cảnh demo học thuật:

1. **Tự chứa ngoại tuyến 100%:** Toàn bộ prototype (`prototype/web/`) không gọi Google Fonts, không dùng CDN ngoài, không dùng thư viện frontend nặng (React/Vue/Tailwind CDN). Phông chữ sử dụng `system-ui` bản địa trên Windows/macOS/Linux.
2. **Thẩm mỹ doanh nghiệp tiết chế:** Nền chính `#F8FAFC`, bề mặt thẻ `#FFFFFF`, viền phân tách mảnh `#E2E8F0`. Tuyệt đối **không** dùng gradient sặc sỡ, glassmorphism, màu neon, hiệu ứng chuyển động thừa hay đổ bóng đậm.
3. **Ngôn ngữ 100% tiếng Việt:** Toàn bộ nhãn điều hướng, tiêu đề, thông báo lỗi, trạng thái xét duyệt và tuyên bố học thuật được trình bày thống nhất bằng tiếng Việt (giữ nguyên mã định danh kỹ thuật như `EducationLevel`, `Hired`, `Not Hired` ở dạng tham chiếu phụ).
4. **Minh bạch & Tách biệt AI khỏi quyết định HR:** Trực quan hóa rõ ranh giới giữa nhãn phân loại mô phỏng (`0` / `1`) và quy trình đánh giá thủ công của HR (`review_status`).

---

## 2. Hệ thống Thiết kế (Design System — `prototype/web/css/tokens.css`)

### 2.1. Bảng màu chuẩn (CSS Custom Properties)

| Nhóm | Token CSS | Giá trị Hex | Mục đích sử dụng |
|---|---|---:|---|
| Nền & Bề mặt | `--color-bg` | `#F8FAFC` | Nền tổng thể vùng nội dung |
| | `--color-surface` | `#FFFFFF` | Nền Card, Table, Topbar, Modal |
| | `--color-surface-alt` | `#F1F5F9` | Nền header bảng, ô thông số `kv-item` |
| | `--color-border` | `#E2E8F0` | Viền card, đường kẻ bảng |
| Chữ | `--color-text` | `#0F172A` | Văn bản chính (độ tương phản cao) |
| | `--color-text-muted` | `#475569` | Mô tả phụ, nhãn cột, footer |
| Thương hiệu | `--color-primary` | `#3730A3` | Nút hành động chính, link, mục menu active |
| | `--color-primary-hover` | `#312E81` | Trạng thái hover nút chính |
| | `--color-navy` | `#0F172A` | Nền Sidebar, viền khối xét duyệt HR |
| Nhãn AI | `--color-hired-bg` / `--color-hired-text` | `#ECFDF5` / `#065F46` | Badge `Hired (1)` |
| | `--color-not-hired-bg` / `--color-not-hired-text` | `#F1F5F9` / `#334155` | Badge `Not Hired (0)` |
| Cảnh báo & Lỗi | `--color-warning-bg` / `--color-warning-text` | `#FFFBEB` / `#92400E` | Banner tuyên bố học thuật, trạng thái `pending_review` |
| | `--color-danger` | `#B91C1C` | Lỗi validation, `[aria-invalid="true"]`, nút xóa |

### 2.2. Hệ thống chữ viết & Khoảng cách

- **Font stack:** `--font-sans: system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, "Noto Sans", sans-serif;` và `--font-mono` cho mã hồ sơ (`UV-0001`), SHA-256, tên cột metadata.
- **Thang kích thước:** `12px` (`--text-xs`), `14px` (`--text-sm`), `16px` (`--text-base`), `18px` (`--text-lg`), `20px` (`--text-xl`), `24px` (`--text-2xl`), `30px` (`--text-3xl` cho KPI).
- **Khoảng cách (bội số 4px):** `--space-1` (`4px`) đến `--space-12` (`48px`). Khoảng đệm thẻ chuẩn `20px` (`--space-5`), khoảng cách lưới `16px–20px`.
- **Chiều cao vùng chạm tối thiểu:** Mọi nút (`.btn`), ô nhập liệu (`.form-control`) và mục menu (`.nav-link`) có `min-height: 40px` (nút phụ trong bảng `34px`) để thao tác thuận tiện trên cả chuột và màn hình cảm ứng.

### 2.3. Trạng thái tương tác & Khả năng tiếp cận (Accessibility)

| Trạng thái / Cơ chế | Triển khai kỹ thuật trong `app.css` & `app.js` |
|---|---|
| `:hover` | Đổi màu nền/viền rõ ràng trên nút, liên kết menu và hàng bảng (`#F8FAFC`). |
| `:focus-visible` | Viền Indigo `2px solid #3730A3` + `outline-offset: 2px` + `--focus-ring` (`rgba(55, 48, 163, 0.28)`). |
| `:active` | Dịch chuyển `translateY(1px)` nhẹ và chuyển màu `--color-primary-active` (`#1E1B4B`). |
| `:disabled` / `[readonly]` | Giảm độ mờ `opacity: 0.55`, con trỏ `not-allowed`, nền `--color-surface-alt`. |
| `[aria-invalid="true"]` | Viền đỏ `#B91C1C`, focus halo đỏ nhạt, đi kèm `<p class="form-error">` liên kết qua `aria-describedby`. |
| Điều hướng bàn phím | Liên kết `.skip-link` nhảy thẳng tới `#mainContent`; `scroll-padding-top: calc(var(--topbar-height) + 20px)` tránh che nội dung dưới thanh sticky `.topbar`; `Tab`/`Enter` xuyên suốt; `Escape` đóng Drawer di động và Modal xác nhận. |
| Ẩn thông báo động | Quy tắc `[hidden] { display: none !important; }` đảm bảo các banner trạng thái/lỗi ẩn hoàn toàn (chiều cao `0px`) cho tới khi được kích hoạt. |
| Giảm chuyển động | `@media (prefers-reduced-motion: reduce)` tắt transition/animation khi người dùng bật chế độ giảm chuyển động. |

---

## 3. Kiến trúc Thông tin & Ánh xạ Trang (`prototype/web/`)

Prototype gồm **1 trang điểm vào (`index.html`) + 7 trang chức năng**, ánh xạ 1-1 sang các route Flask giai đoạn 11–15:

| Tệp Prototype (`prototype/web/`) | Route Flask mục tiêu (GĐ 11–15) | Mã FR liên quan | Vai trò truy cập |
|---|---|---|---|
| `index.html` | `GET /` | `FR-01` | Công khai (chuyển hướng sang `login.html` hoặc `dashboard.html`) |
| `login.html` | `GET/POST /login` | `FR-01` | Công khai (chọn vai trò demo `hr_demo` / `admin_demo`) |
| `dashboard.html` | `GET /dashboard` | `FR-02` | `hr`, `admin` |
| `candidate_new.html` | `GET/POST /candidates/new` | `FR-03`, `FR-04`, `FR-05`, `FR-06` | `hr`, `admin` |
| `result.html` | `GET /candidates/<id>/result` | `FR-05` | `hr`, `admin` |
| `candidates.html` | `GET /candidates` (+ xóa) | `FR-07` | `hr`, `admin` |
| `candidate_detail.html` | `GET /candidates/<id>` (+ review/xóa) | `FR-05`, `FR-07` | `hr`, `admin` |
| `model_analysis.html` | `GET /model-analysis` | `FR-08` | `hr`, `admin` |

---

## 4. Đặc tả Bố cục & Luồng Nghiệp vụ Từng Trang

### 4.1. `index.html` — Trang điểm vào
- `js/app.js` điều hướng theo phiên demo. Sáu trang bảo vệ yêu cầu phiên demo hợp lệ kể cả khi quay lại sau đăng xuất. Đây chỉ là mô phỏng bằng `localStorage`.
- Cung cấp sẵn các nút liên kết dự phòng (`login.html`, `dashboard.html`, `model_analysis.html`) để không bao giờ gặp trang trắng hoặc lỗi 404 tại `/`.

### 4.2. `login.html` — Đăng nhập Demo (`FR-01`)
- Bố cục thẻ đơn trung tâm (`max-width: 460px`), nền `#F8FAFC`.
- **Banner cảnh báo bắt buộc:** *"Prototype giao diện tĩnh — Không phải xác thực backend thật"* (làm rõ việc xác thực bằng password hash + CSRF thuộc giai đoạn 11–15).
- Hỗ trợ 2 nút điền nhanh tài khoản vai trò mẫu (`hr_demo` và `admin_demo`), không lưu mật khẩu thật.

### 4.3. `dashboard.html` — Tổng quan hệ thống (`FR-02`)
- **Banner học thuật:** Khẳng định dữ liệu tổng hợp (phi PII) và nhãn AI không tự động tuyển/loại ứng viên thật.
- **Lưới 4 KPI Cards:** Tổng hồ sơ mô phỏng, số lượng & tỷ lệ `Hired (1)`, số lượng & tỷ lệ `Not Hired (0)`, số hồ sơ `Chờ HR xem xét` (`pending_review`).
- Hai nhóm thanh `progress` hiển thị tỷ lệ nhãn và trạng thái HR. Dashboard và danh sách phân biệt mẫu V1 với hồ sơ mới chạy quy tắc JS.
- **Bảng 5 hồ sơ gần nhất:** Kèm liên kết nhanh sang `candidate_detail.html?code=...` và CTA `+ Nhập hồ sơ mới`.

### 4.4. `candidate_new.html` — Nhập hồ sơ & 6 thuộc tính (`FR-03`, `FR-04`, `FR-06`)
- **Banner Non-PII:** Nhắc không nhập email/SĐT/CCCD; liệt kê 4 trường đã loại bỏ (`Age`, `Gender`, `DistanceFromCompany`, `RecruitmentStrategy`).
- **Định danh** — `candidate_code` khớp toàn bộ `[A-Za-z0-9_-]{3,20}` sau trim, duy nhất không phân biệt hoa thường. `display_name` giả lập dài 2–100 ký tự.
- **Phần 2 (6 thuộc tính số nguyên `int64` đúng thứ tự `model_metadata.json`):**
  1. `EducationLevel` (`education_level`, chọn `1..4`) — kèm ghi chú bắt buộc: *"Giữ mã gốc 1–4 vì tên bằng cấp chưa được xác minh từ nguồn dữ liệu."*
  2. `ExperienceYears` (`experience_years`, `0..15`)
  3. `PreviousCompanies` (`previous_companies`, `1..5`)
  4. `InterviewScore` (`interview_score`, `0..100`)
  5. `SkillScore` (`skill_score`, `0..100`)
  6. `PersonalityScore` (`personality_score`, `0..100`)
- **Phần 3:** `notes` (tối đa 1.000 ký tự).
- Khi hợp lệ, chỉ chuyển tới `result.html?code=<candidate_code>` sau khi ghi thành công. Trạng thái mới là `pending_review`. Lỗi đọc thì báo và chặn ghi, lỗi ghi thì giữ nguyên trang. Thiếu mã hoặc mã không tồn tại ở trang kết quả/chi tiết phải báo không tìm thấy.

### 4.5. `result.html` — Kết quả dự đoán mô phỏng (`FR-05`)
- Tương ứng route `/candidates/<id>/result`.
- **Banner minh họa luồng:** Nêu rõ JS prototype chạy quy tắc minh họa luồng UI cục bộ, còn suy luận thật qua `models/decision_tree_entropy_sk172.pkl` (`ai_model.py`) chạy ở Flask Backend giai đoạn 11–15.
- **Khối kết quả chính:** Chỉ hiển thị nhãn nhị phân `Hired (1) — Được tuyển (Nhãn mô phỏng)` hoặc `Not Hired (0) — Không được tuyển (Nhãn mô phỏng)`, kèm trạng thái HR hiện tại (`Chờ HR xem xét`).
- **Cấm tuyệt đối trên giao diện:** Không hiển thị `"% phù hợp"`, không hiển thị điểm tin cậy, không đưa ra nút hay lời khuyên tự động tuyển/loại.
- **Tóm tắt 6 thuộc tính đã nhập** theo đúng thứ tự metadata và 3 nút điều hướng (`Danh sách hồ sơ`, `Nhập hồ sơ mới khác`, `Xem chi tiết & Xét duyệt HR`).

### 4.6. `candidates.html` — Danh sách hồ sơ (`FR-07`)
- Thanh lọc đa điều kiện: tìm kiếm theo `candidate_code` / `display_name`, lọc `predicted_label` (`0`/`1`), lọc `review_status` (4 trạng thái), nút `Đặt lại lọc`.
- Danh sách mới nhất trước, 6 dòng/trang. Cả hai vai trò xem và xét duyệt mọi hồ sơ. Chỉ Admin được khôi phục 10 mẫu sau xác nhận vì thao tác này thay thế toàn bộ dữ liệu cục bộ. Không có route reset trong Flask.
- **Minh họa phân quyền xóa:** `admin_demo` xóa được mọi hồ sơ; `hr_demo` xóa được hồ sơ do `hr_demo` tạo và thấy nút `Khóa xóa` (disabled) với hồ sơ của `admin_demo` (`UV-0005`, `UV-0008`). Mọi thao tác xóa đều mở Modal xác nhận chuẩn `role="dialog"`.

### 4.7. `candidate_detail.html` — Chi tiết hồ sơ & Xét duyệt HR (`FR-05`, `FR-07`)
- Hiển thị thông tin định danh phi PII, người tạo, thời gian cập nhật, và lưới 6 thuộc tính đầu vào.
- **Tách biệt trực quan thành 2 panel đối xứng (`.grid-2`):**
- **Nhãn chỉ đọc** — ghi rõ nguồn Mẫu V1 hoặc Minh họa JS. Nhãn độc lập với xét duyệt thủ công.
  - **Khối 2 (`.hr-review-panel`, viền trái Navy):** Form cập nhật độc lập `review_status` (dropdown 4 giá trị) và `notes` (`<= 1000` ký tự), khi lưu sẽ cập nhật `localStorage` và `updated_at` ngay lập tức.

### 4.8. `model_analysis.html` — Phân tích & Minh bạch mô hình (`FR-08`)
- Khẳng định trạng thái **`KEEP V1 · CONDITIONAL READY`**.
- Trình bày cấu hình V1 (`DecisionTreeClassifier`, `entropy`, `max_depth=7`, `72` nút lá, `min_samples_leaf=5`, `class_weight=balanced`, `random_state=42`).
- **Tách biệt rõ bối cảnh đánh giá trong bảng so sánh:**
  - `V1 — Test lịch sử (300 mẫu)`: Accuracy `68,00%`, Precision/Recall/F1 Hired `48,39%`, BA `62,60%`, `TN=159, FP=48, FN=48, TP=45`.
  - `V1 — 5-Fold Outer CV (1.200 mẫu Train)`: Accuracy `64,83%`, Precision `45,26%`, Recall `60,77%`, F1 Hired `51,76% ± 3,34%`, BA `63,72%`, `TN=552, FP=276, FN=146, TP=226`.
  - Đối chứng `V2 — 5-Fold Outer CV` (`F1 49,79% ± 5,19%`), `V2 Post7` (sâu 3, 6 lá), `Dummy đa số` (`Accuracy 69,00%`, `F1 0,00%`), `Baseline Entropy không giới hạn` (sâu 21, 269 lá).
  - Ghi chú tường minh về đối chứng FS08 (`F1 82,71%`) dùng `RecruitmentStrategy` không phải hiệu năng mô hình web 6 trường.
- Thanh trực quan **Feature Importance V1** (`SkillScore 26,38%` → `PreviousCompanies 4,85%`).
- Bốn PNG nghiên cứu trong `prototype/web/assets/images/`. Ảnh cây chỉ vẽ đến độ sâu 3, có liên kết xem ảnh lớn. Mô hình đầy đủ sâu 7, 72 lá.

---

## 5. Chiến lược Responsive (Desktop `1440×900` & Mobile `390×844`)

| Breakpoint | Thay đổi bố cục | Mục tiêu kiểm soát |
|---|---|---|
| `> 1080px` (Desktop `1440×900`) | Sidebar cố định `260px` bên trái; KPI 4 cột; biểu đồ/panel 2 cột; lưới nhập 6 thuộc tính 3 cột. | Tối ưu mật độ thông tin doanh nghiệp, không thừa khoảng trống. |
| `<= 1080px` | KPI thu về 2 cột; thanh lọc thu về 2 cột; lưới bất đối xứng chuyển 1 cột. | Tránh bóp hẹp bảng và thẻ thông số. |
| `<= 900px` | Sidebar chuyển thành **Off-canvas Drawer** ẩn mặc định, mở qua nút `#mobileMenuBtn`, đóng bằng nút `&times;`, backdrop hoặc phím `Escape`. Các khối 2 cột/3 cột thu về 1 cột. | Giữ toàn bộ chiều rộng màn hình cho nội dung chính. |
| `<= 640px` (Mobile `390×844`) | KPI, `.kv-grid`, `.kv-grid--2`, lưới 6 thuộc tính, bộ lọc thu về 1 cột; `.kv-value` hỗ trợ `overflow-wrap: anywhere`; cụm nút hành động xếp dọc toàn chiều rộng; bảng nằm trong `.table-responsive` (`overflow-x: auto`). | Đảm bảo **0 tràn ngang toàn trang** (`documentElement.scrollWidth <= documentElement.clientWidth`). |

---

## 6. Quy tắc Validation & Bảo mật Giao diện (Frontend)

1. **Số nguyên** — kiểm tra khi rời ô và khi gửi, dùng `/^[0-9]+$/` sau trim, `Number.isSafeInteger` và kiểm tra miền. Phải kiểm tra lại ở máy chủ.
2. **Focus & Thông báo lỗi chuẩn ARIA:** Khi submit có lỗi, hộp tóm tắt `#formErrorSummary` (`role="alert"`) hiển thị tổng số trường lỗi, từng input lỗi nhận `aria-invalid="true"`, và con trỏ tự động focus vào trường lỗi đầu tiên.
3. **Chống XSS ở lớp JS Prototype:** Mọi chuỗi do người dùng nhập (`candidate_code`, `display_name`, `notes`) đều đi qua hàm `escapeHtml()` trước khi chèn vào DOM; không dùng `eval()` hay chèn HTML thô chưa thoát ký tự.
4. **CSP** — dùng CSS và JS ngoài, favicon SVG cục bộ, không dùng thuộc tính style hoặc sự kiện inline. Bảng có thể cuộn ngang bằng bàn phím và cảm ứng. Tab trong hộp xác nhận và menu di động giữ focus bên trong. Escape đóng và trả focus.

---

## 7. Hướng dẫn Chạy Prototype & Chuyển giao Giai đoạn 11–15

- **Chạy kiểm thử cục bộ (chỉ bind `127.0.0.1`):**
  ```powershell
  python -m http.server 8080 --bind 127.0.0.1 --directory d:\DecisionTree_Recruitment\prototype\web
  ```
  Sau đó mở `http://127.0.0.1:8080/login.html` trên trình duyệt.
- **Chuyển giao sang Flask + Jinja2 (Giai đoạn 11–15):**
  - Tách khung `sidebar` + `topbar` + `footer` + `#confirmModal` thành `templates/base.html` kế thừa bằng Jinja2 `{% block content %}`.
  - Chuyển `tokens.css`, `app.css` và 4 ảnh nghiên cứu sang `static/` của ứng dụng Flask; thay lưu trữ `localStorage` và `simulateUiFlowPrediction()` bằng API/form `POST` có `csrf_token` gọi `ai_model.predict()` và SQLite.
