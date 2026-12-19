# Báo cáo Kiểm thử Trình duyệt, Tương tác E2E & Đánh giá UI/UX (Vòng 1 → Vòng 2)

- **Dự án:** `DecisionTree_Recruitment` (Giai đoạn 07–10: Thiết kế Database, UI/UX & Prototype tĩnh)
- **Đối tượng kiểm thử:** `prototype/web/` và `docs/web_design/database/test_schema.py`
- **Ngày kiểm thử:** 2026-12-18 (Vòng 1 & Vòng 2 Fix-Verify)
- **Vai trò thực hiện:** Dedicated Tester (`teamwork_test_writer`)

---

## 1. Kiểm thử Schema CSDL (`M3`)

Lệnh thực thi tại thư mục gốc `d:\DecisionTree_Recruitment`:

```powershell
$env:PYTHONUTF8 = "1"
python -B docs/web_design/database/test_schema.py
```

- **Kết quả:** Exit code `0` — Toàn bộ **5/5 bộ kiểm thử schema** (`Schema objects, indexes, zero triggers & non-PII`, `Seed counts & frozen V1 labels`, `CRUD transactions, CASCADE & SET NULL`, `Negative constraints`, `Dashboard KPI & filter/LIKE queries`) đều **PASS**.

---

## 2. Môi trường & Giám sát kỹ thuật Vòng 2 (`M4`)

- **Máy chủ cục bộ:** Python `ThreadingHTTPServer` bind cố định trên `127.0.0.1` (cổng ephemeral `63445`), phục vụ `d:\DecisionTree_Recruitment\prototype\web\`, tự động tắt sau khi kết thúc.
- **Trình duyệt tự động:** Playwright (Chromium headless, Google Chrome channel).
- **Hai kích thước màn hình kiểm thử:**
  - **Desktop:** `1440×900`
  - **Mobile:** `390×844`
- **So sánh giám sát Runtime & Mạng (Vòng 1 vs Vòng 2):**

| Chỉ số giám sát | Vòng 1 | Vòng 2 (Sau sửa lỗi) | Trạng thái |
|---|---:|---:|---|
| `console` errors (`error`) | 1 (`/favicon.ico` 404) | **0** | **PASS** |
| `pageerror` (lỗi JS chưa bắt) | 0 | **0** | **PASS** |
| HTTP Status `>= 400` | 0 (trong response listener) | **0** | **PASS** |
| `requestfailed` | 0 | **0** | **PASS** |
| Request ngoài `127.0.0.1` | 0 | **0** | **PASS** |

---

## 3. Kết quả kiểm thử tương tác E2E (Vòng 2 — 10/10 luồng PASS)

| Mã luồng | Trang / Phạm vi | Kịch bản đã thực thi & xác minh | Vòng 1 | Vòng 2 |
|---|---|---|---|---|
| **a** | `index.html` | Truy cập khi chưa có phiên đăng nhập -> tự động chuyển hướng sang `login.html`. | PASS | **PASS** |
| **b** | `login.html` | Banner cảnh báo prototype tĩnh hiển thị; tài khoản sai bị chặn với `aria-invalid="true"`; nút điền nhanh `hr_demo` + đăng nhập -> vào `dashboard.html` với `hr_demo (HR)`. | PASS | **PASS** |
| **c** | `dashboard.html` | Đủ 4 KPI cards (`10` tổng hồ sơ, `5` Hired, `5` Not Hired, `3` Chờ HR), 2 biểu đồ phân bố (AI Output & HR Review), bảng 5 hồ sơ gần nhất và banner tuyên bố học thuật. | PASS | **PASS** |
| **d** | `candidate_new.html` | `EducationLevel` giữ nguyên mã `1–4` (không bịa tên bằng cấp); nhập sai (`UV-0001` trùng, `ExperienceYears=16`, `InterviewScore=-1`) bị chặn kèm `aria-invalid="true"` và lỗi inline; nhập `UV-0099` (`3, 7, 2, 85, 88, 75`) -> chuyển tới `result.html?code=UV-0099`. | PASS | **PASS** |
| **e** | `result.html` | Nhãn mô phỏng `Hired (1) — Được tuyển (Nhãn mô phỏng)`, đủ 6 thuộc tính đầu vào đúng thứ tự metadata, cảnh báo học thuật, **tuyệt đối không có `% phù hợp`**, đủ 3 nút điều hướng. | PASS | **PASS** |
| **f** | `candidates.html` | `UV-0099` hiển thị đầu bảng; tìm kiếm `UV-0099`, `UV-0001` chính xác; lọc `predicted_label=0` (5 hồ sơ) và `review_status=shortlisted` (2 hồ sơ); ở `1440×900` toàn bộ 7 cột & nút `"Khóa xóa"` hiển thị trọn vẹn không tràn (`scrollWidth === clientWidth === 1088`); điều hướng sang `candidate_detail.html?code=UV-0099`. | PASS | **PASS** |
| **g** | `candidate_detail.html` | Khối 1 (`Nhãn AI mô phỏng - Chỉ đọc`) tách biệt hoàn toàn Khối 2 (`Xét duyệt của HR`); cập nhật `shortlisted` + `notes`, lưu -> reload trang giữ nguyên dữ liệu trong `localStorage`. | PASS | **PASS** |
| **h** | `model_analysis.html` | Xác nhận `KEEP V1 · CONDITIONAL READY`, tách bạch bảng Historical Test (300 mẫu) vs 5-Fold Outer CV (1.200 mẫu Train) và đối chứng V2, 6 thanh Feature Importance, **4/4 ảnh PNG** (`ty_le_nhan.png`, `muc_do_quan_trong.png`, `learning_curve.png`, `cay_quyet_dinh.png`) có `complete === true && naturalWidth > 0`. | PASS | **PASS** |
| **i** | Mobile `390×844` | `#mobileMenuBtn` mở `#appSidebar.is-open`, `#sidebarCloseBtn` & phím `Escape` đóng drawer; `.kv-grid--2` trên `model_analysis.html` gập thành 1 cột (`cols: 1`), `DecisionTreeClassifier` không bị cắt (`clipped: false`). | PASS | **PASS** |
| **j** | Xóa & Khôi phục mẫu | `hr_demo` bị khóa xóa `UV-0005` (của `admin_demo`) nhưng xóa được `UV-0099`; `admin_demo` xóa được `UV-0005` (còn 9); nút **"Khôi phục dữ liệu mẫu"** đưa về đúng 10 hồ sơ chuẩn `UV-0001..UV-0010`. | PASS | **PASS** |

---

## 4. Xác minh khắc phục 5 lỗi từ Vòng 1 → Vòng 2

| STT | Lỗi phát hiện ở Vòng 1 | Cách `M4` khắc phục | Bằng chứng xác minh Vòng 2 |
|---:|---|---|---|
| 1 | `[Cao]` `.banner { display: flex; }` ghi đè `[hidden]`, hiện dải rỗng trên 4 trang (`login`, `candidate_new`, `candidates`, `candidate_detail`). | Bổ sung `[hidden] { display: none !important; }` trong `prototype/web/css/app.css`. | Đo DOM tất cả banner ẩn (`#loginErrorBox`, `#formErrorSummary`, `#listFeedback`, `#detailFeedback`) trên cả Desktop & Mobile đều có `height: 0` và `display: none`; kiểm tra trực quan `login_desktop.png`, `candidates_desktop.png`, `candidate_detail_desktop.png`, `candidate_new_mobile.png` sạch hoàn toàn. |
| 2 | `[Trung bình]` Bảng `candidates.html` ở `1440×900` bị cắt nút `"Khóa xóa"` ở mép phải. | Tinh chỉnh padding bảng & badge gọn hơn trên `candidates.html` / `app.css`. | Trên `1440×900`, `.table-responsive` có `scrollWidth === 1088 === clientWidth` (`internalOverflow: false`), nút `"Khóa xóa"` nằm trọn bên trong (`btnRight: 1371 <= wrapRight: 1395`), thấy rõ trong `candidates_desktop.png`. |
| 3 | `[Trung bình]` `model_analysis.html` dòng 98 ép 2 cột bằng inline style gây cắt chữ `DecisionTreeClassifier` ở `390×844`. | Thay bằng class `.kv-grid--2` gập 1 cột dưới `600px` + `overflow-wrap: anywhere;`. | Trên `390×844`, `.kv-grid--2` đo được `cols: 1`, `clipped: false`, chuỗi `DecisionTreeClassifier · entropy` hiển thị đầy đủ trong `model_analysis_mobile.png`. |
| 4 | `[Thấp]` Thiếu `/favicon.ico` gây 1 lỗi `404` trên Console. | Nhúng `<link rel="icon" type="image/svg+xml" href="data:image/svg+xml,..." />` nội tuyến ở cả 8 tệp HTML. | `console_errors: 0`, `http_errors: 0`, `external_requests: 0` trên toàn bộ hành trình Vòng 2. |
| 5 | `[Thấp]` Thiếu `scroll-padding-top` cho sticky `.topbar`. | Thêm `scroll-padding-top: calc(var(--topbar-height) + 20px);` trên `html` trong `app.css`. | Đã xác nhận trong `app.css`; ảnh chụp `candidate_new_validation_desktop.png` và `candidate_detail_desktop.png` hiển thị đầy đủ không bị che khuất. |

---

## 5. Kiểm tra Layout & Responsive toàn diện (Vòng 2)

- **Desktop (`1440×900`):** `7/7` trang có `scrollWidth === 1440 === clientWidth` (`overflowX: false`); `3/3` bảng (`dashboard`, `candidates`, `model_analysis`) có `internalOverflow: false`.
- **Mobile (`390×844`):** `7/7` trang có `scrollWidth === 390 === clientWidth` (`overflowX: false`); các bảng nhiều cột cuộn gọn trong `.table-responsive` mà không đẩy tràn khung trang.
- **4 ảnh nghiên cứu trên `model_analysis.html`:**
  - `assets/images/ty_le_nhan.png` (`1500×900`, `complete: true`)
  - `assets/images/muc_do_quan_trong.png` (`2965×1769`, `complete: true`)
  - `assets/images/learning_curve.png` (`1200×675`, `complete: true`)
  - `assets/images/cay_quyet_dinh.png` (`8370×4170`, `complete: true`)

---

## 6. Bảng điểm đánh giá UI/UX theo trọng số (So sánh Vòng 1 → Vòng 2)

| Hạng mục đánh giá | Trọng số | Vòng 1 | Vòng 2 | Tối đa | Nhận xét căn cứ bằng chứng Vòng 2 |
|---|---:|---:|---:|---:|---|
| 1. Tính nhất quán Design System (Màu sắc, Typography, Tokens) | 20% | 17 | **20** | 20 | Palette Indigo/Navy đồng bộ; `[hidden]` chuẩn `0px`; favicon SVG nội tuyến triệt tiêu 404 Console. |
| 2. Phân cấp thông tin & Khả năng đọc (KPI, Bảng, Biểu đồ, Badge) | 20% | 18 | **19** | 20 | KPI, bảng `candidates` 1440px không cắt chữ, 4 ảnh PNG sắc nét, `.kv-grid--2` mobile dễ đọc; trừ 1 điểm nhỏ do tiêu đề topbar `candidates.html` trên 390px rút gọn dấu `...` cạnh nút `+ Thêm hồ sơ`. |
| 3. Luồng nghiệp vụ & Tách biệt AI / HR | 20% | 20 | **20** | 20 | 10/10 luồng E2E PASS; khối AI chỉ đọc tách biệt hoàn toàn với khối xét duyệt HR; lưu/tải lại/phân quyền xóa/reset chuẩn xác. |
| 4. Responsive Desktop (`1440×900`) & Mobile (`390×844`) | 15% | 12 | **14** | 15 | 7/7 trang `scrollWidth === clientWidth` ở cả hai viewport; bảng desktop vừa khít `1088px`; `.kv-grid--2` gập 1 cột mượt; trừ 1 điểm do tiêu đề topbar hẹp ở 390px. |
| 5. Trạng thái tương tác, Accessibility & Bàn phím | 15% | 13 | **15** | 15 | `aria-invalid="true"`, skip-link, `scroll-padding-top`, modal & mobile drawer đóng bằng `Esc` + trả focus đầy đủ. |
| 6. Tuân thủ AI Freeze & Cảnh báo học thuật / Non-PII | 10% | 10 | **10** | 10 | Tuyệt đối không có `% phù hợp`, giữ mã `EducationLevel` 1–4, tách bạch Test (300) vs 5-Fold Outer CV (1.200) và `KEEP V1`, Non-PII đầy đủ. |
| **TỔNG ĐIỂM** | **100%** | **90** | **98** | **100** | **Đạt chuẩn phát hành giai đoạn thiết kế 07–10 (0 lỗi JS, 0 lỗi 404, 0 tràn trang).** |

---

## 7. Danh sách ảnh chụp màn hình Vòng 2 (`docs/web_design/ui_audit/screenshots/`)

- **Desktop (`1440×900`):**
  - `d:\DecisionTree_Recruitment\docs\web_design\ui_audit\screenshots\login_desktop.png`
  - `d:\DecisionTree_Recruitment\docs\web_design\ui_audit\screenshots\dashboard_desktop.png`
  - `d:\DecisionTree_Recruitment\docs\web_design\ui_audit\screenshots\candidate_new_validation_desktop.png`
  - `d:\DecisionTree_Recruitment\docs\web_design\ui_audit\screenshots\candidate_new_desktop.png`
  - `d:\DecisionTree_Recruitment\docs\web_design\ui_audit\screenshots\result_desktop.png`
  - `d:\DecisionTree_Recruitment\docs\web_design\ui_audit\screenshots\candidates_desktop.png`
  - `d:\DecisionTree_Recruitment\docs\web_design\ui_audit\screenshots\candidate_detail_desktop.png`
  - `d:\DecisionTree_Recruitment\docs\web_design\ui_audit\screenshots\model_analysis_desktop.png`
- **Mobile (`390×844`):**
  - `d:\DecisionTree_Recruitment\docs\web_design\ui_audit\screenshots\login_mobile.png`
  - `d:\DecisionTree_Recruitment\docs\web_design\ui_audit\screenshots\dashboard_mobile.png`
  - `d:\DecisionTree_Recruitment\docs\web_design\ui_audit\screenshots\drawer_open_mobile.png`
  - `d:\DecisionTree_Recruitment\docs\web_design\ui_audit\screenshots\candidate_new_mobile.png`
  - `d:\DecisionTree_Recruitment\docs\web_design\ui_audit\screenshots\result_mobile.png`
  - `d:\DecisionTree_Recruitment\docs\web_design\ui_audit\screenshots\candidates_mobile.png`
  - `d:\DecisionTree_Recruitment\docs\web_design\ui_audit\screenshots\candidate_detail_mobile.png`
  - `d:\DecisionTree_Recruitment\docs\web_design\ui_audit\screenshots\model_analysis_mobile.png`
