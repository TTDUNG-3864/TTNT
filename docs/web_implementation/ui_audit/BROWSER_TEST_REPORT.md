# Báo cáo Kiểm thử Trình duyệt & Kiểm định Giao diện (E2E Visual Audit)

> **Dự án:** `DecisionTree_Recruitment` — Giai đoạn 11–12 (Flask + SQLite + Jinja2)  
> **Kịch bản kiểm thử:** `tests/browser_flask_test.py` (chuyển thể từ `docs/web_design/codex_review/browser_retest.py`, loại bỏ hoàn toàn `DTProtoData` / `localStorage` mocks)  
> **Kết luận:** **ĐẠT 18/18 LUỒNG NGƯỜI DÙNG** trên cả Desktop (`1440×900`) và Mobile (`390×844`), `0` lỗi ngoài ý muốn, `23/23` ảnh chụp màn hình sạch sau 2 vòng kiểm tra.

---

## 1. Môi trường & Cấu hình Kiểm thử

| Thành phần | Giá trị xác nhận |
|---|---|
| Python Runtime | `C:\Python312\python.exe` (Python `3.12.10`) |
| Web Stack | Flask `3.1.3`, Werkzeug `3.1.3`, Jinja2 `3.1.6`, SQLite `3.49.1` |
| Trình duyệt tự động | Playwright `1.64.1`, Chrome `159.0.8154.59` (headless) |
| Máy chủ thử nghiệm | Werkzeug WSGI server cục bộ (`make_server("127.0.0.1", 0, ...)` — cổng tạm, đóng sạch qua `try ... finally` với `server.shutdown()`, `server.server_close()`, `worker.join()`) |
| Viewport kiểm thử | Desktop (`1440×900`) và Mobile (`390×844`), bật `reduced_motion="reduce"` |
| Cơ sở dữ liệu cô lập | SQLite tạm trong `tempfile.TemporaryDirectory` (được seed 10 hồ sơ `UV-0001..UV-0010` bằng `database.seed.seed_demo_data`, tách biệt hoàn toàn khỏi DB runtime) |
| Cấu hình ứng dụng | Flows 1–17 dùng `TestingConfig` + `e2e_predictor`; Flow 18 dùng `DevelopmentConfig` (`AI_INTEGRATION_ENABLED=False`, `predictor=None`) |

---

## 2. Nhật ký 2 Vòng Kiểm định Giao diện (UI Inspection Rounds)

| Vòng | Kết quả kỹ thuật | Phát hiện kiểm định trực quan (Visual Audit) | Hành động xử lý |
|---|---|---|---|
| **Vòng 1** | Đạt `18/18` luồng trên Desktop & Mobile (`0` lỗi console/page/request/HTTP ngoài dự kiến, `0` request ra ngoài `127.0.0.1`, `0` tràn ngang). | Khi kiểm tra ảnh `model_analysis_desktop.png` và `model_analysis_mobile.png`, phát hiện lỗi trình bày nhẹ ở chú thích 4 biểu đồ PNG: hiển thị lặp số thứ tự (`1. 1. Tỷ lệ nhãn...`, `2. 2. Mức độ quan trọng...`, `3. 3. Đường học...`, `4. 4. Cấu trúc cây...`) do `model_analysis.html` ghép `{{ loop.index }}. ` trước `fig.title` vốn đã có sẵn `"1. "`..`"4. "` từ `services/model_analysis_service.py`. | Sửa `templates/model_analysis.html` dòng 193 từ `<strong>{{ loop.index }}. {{ fig.title }}</strong>` thành `<strong>{{ fig.title }}</strong>`. |
| **Vòng 2 (Chốt)** | Chạy lại `C:\Python312\python.exe -B -X utf8 tests\browser_flask_test.py` (`exit 0`), đạt `18/18` luồng trên Desktop & Mobile, làm mới toàn bộ `23` ảnh PNG trong `screenshots/`. | Kiểm tra trực quan `model_analysis_desktop.png` xác nhận tiêu đề 4 biểu đồ hiển thị sạch (`1. Tỷ lệ nhãn...` đến `4. Cấu trúc cây...`), không lặp số, bố cục lưới 2 cột (Desktop) / 1 cột (Mobile) cân đối. | Nghiệm thu giao diện Giai đoạn 11–12. |

---

## 3. Kết quả Chi tiết 18 Luồng Người dùng (Desktop & Mobile)

| STT | Mã luồng | Mô tả kiểm thử | Cấu hình / Tài khoản | Desktop (`1440×900`) | Mobile (`390×844`) |
|---:|---|---|---|---|---|
| 1 | `flow1_entry_guest` / `flow1_entry_authenticated` | `GET /` khi chưa đăng nhập → `302` về `/login`; khi đã đăng nhập → `302` về `/dashboard`. | `TestingConfig` | Đạt | Đạt |
| 2 | `flow2_protected_redirect` | Truy cập trực tiếp `/dashboard`, `/candidates`, `/candidates/new`, `/model-analysis` khi chưa đăng nhập → `302` về `/login`. | Khách chưa đăng nhập | Đạt | Đạt |
| 3 | `flow3_invalid_login_401` | Gửi form `/login` với tên đăng nhập trống / mật khẩu sai → HTTP `401` và hiển thị `#loginErrorBox`. | `TestingConfig` | Đạt | Đạt |
| 4 | `flow4_hr_dashboard_kpis` | Đăng nhập `hr_demo` → `/dashboard`, vai trò `HR`, 4 KPI đúng (`10 / 5 / 5 / 3`), đủ `6` thanh `<progress>`. | `hr_demo` (`hr`) | Đạt | Đạt |
| 5 | `flow5_skip_link_focus` / `flow5_mobile_drawer_trap_escape` | Phím `Tab` kích hoạt `.skip-link:focus-visible`; trên Mobile mở `#appSidebar` qua `#mobileMenuBtn`, kiểm tra vòng `Shift+Tab` giữ focus (`logoutBtn`) và `Escape` trả focus về `#mobileMenuBtn`. | `hr_demo` | Đạt (Skip-link) | Đạt (Skip-link + Drawer) |
| 6 | `flow6_empty_validation`, `flow6_server_duplicate_400`, `flow6_numeric_validation` | Kiểm tra client validation (rỗng 8 trường `[aria-invalid="true"]`, `NaN`, `Infinity`, khoảng trắng, `-1`, `1.5`, `101`, `1e2`, `1e100`) và server validation trùng mã không phân biệt hoa thường (`uv-0001` → HTTP `400`, `#formErrorSummary`). | `hr_demo` | Đạt | Đạt |
| 7 | `flow7_create_and_result` | Tạo `UV-QA` với tên chứa XSS `Mẫu <b>QA</b> & A` → PRG `302` sang `/candidates/<id>/result`: HTML auto-escape (`main b` count = 0), hiển thị đủ 6 thẻ đầu vào (`Mã 4`), tuyệt đối không có `% phù hợp` / điểm tin cậy. | `hr_demo` + `e2e_predictor` | Đạt | Đạt |
| 8 | `flow8_detail_review_persistence` | Chuyển từ trang kết quả sang `/candidates/<id>`, cập nhật `review_status="reviewed"` và ghi chú `QA <b>đã xem</b>`, tải lại trang (`reload`) xác nhận bền vững trong SQLite và nhãn `Hired (1)` không đổi. | `hr_demo` | Đạt | Đạt |
| 9 | `flow9_table_actions_fit`, `flow9_mobile_table_scroll`, `flow9_pagination_6_and_5` | Danh sách phân trang `6` dòng trang 1 và `5` dòng trang 2; nút `.table-actions .btn` không tràn/co chữ; trên Mobile `.table-responsive` cuộn ngang được. | `hr_demo` | Đạt | Đạt (kèm cuộn ngang) |
| 10 | `flow10_combined_filters` | Kết hợp lọc `#filterSearch` (`UV-QA`), `#filterPredictedLabel` (`0` → 0 dòng, `1` → 1 dòng), `#filterReviewStatus` (`reviewed`) và `#applyFiltersBtn`. | `hr_demo` | Đạt | Đạt |
| 11 | `flow11_modal_escape_cancel` | Mở `#confirmModal` từ `.js-delete-btn`, kiểm tra `Tab` trap (`confirmModalAccept`) và nhấn `Escape` hủy xóa, giữ nguyên hồ sơ. | `hr_demo` | Đạt | Đạt |
| 12 | `flow12_hr_delete_own` | HR xác nhận xóa hồ sơ do chính mình tạo (`UV-QA`) qua `#confirmModalAccept` (`POST` + CSRF) → `302` về `/candidates`, không còn `UV-QA`. | `hr_demo` | Đạt | Đạt |
| 13 | `flow13_hr_authz_and_review` | Với `UV-0010` của `admin_demo`: nút trong danh sách bị `disabled` (`Khóa xóa`), trang chi tiết không có `#detailDeleteBtn`, nhưng HR vẫn cập nhật `review_status="shortlisted"` thành công. | `hr_demo` | Đạt | Đạt |
| 14 | `flow14_model_analysis` | Trang `/model-analysis`: tải đủ `4` ảnh PNG, `6` thanh `<progress>`, hiển thị đúng `48,39%`, `51,76%`, `FS08`, `82,71%`, ghi chú ảnh cây `sâu 3` (không lặp số tiêu đề ảnh sau Vòng 2). | `hr_demo` | Đạt | Đạt |
| 15 | `flow15_missing_404` | Truy cập `/candidates/999999` và `/candidates/999999/result` → HTTP `404` hiển thị trang lỗi tiếng Việt sạch (`Không tìm thấy`). | `hr_demo` | Đạt | Đạt |
| 16 | `flow16_logout_and_back` | Thực hiện `POST /logout` (có CSRF) rồi bấm nút Back của trình duyệt → tự chuyển hướng/nạp lại về `/login` nhờ `Cache-Control: no-store` và `pageshow`. | `hr_demo` | Đạt | Đạt |
| 17 | `flow17_admin_deletes_hr` | Đăng nhập `admin_demo`, tìm `UV-0001` (thuộc `hr_demo`), xóa qua `#detailDeleteBtn` + `#confirmModalAccept` → `tổng kho: 9`. | `admin_demo` (`admin`) | Đạt | Đạt |
| 18 | `flow18_development_503` | Chạy `DevelopmentConfig` (AI thật chưa tích hợp ở GĐ 11–12): `GET /candidates/new` hiển thị `#aiUnavailableBanner`; `POST /candidates/new` trả HTTP `503` (`errors/503.html`), xác minh DB giữ nguyên `10` candidates và `10` predictions (`0` bản ghi giả). | `DevelopmentConfig` + `hr_demo` | Đạt | Đạt |

---

## 4. Kiểm định DOM, Khả năng tiếp cận (A11y), CSP & Mạng

Mỗi lần chụp màn hình (`shot()`) thực thi kiểm tra tự động trong DOM trình duyệt:
- **Tràn ngang toàn trang (`documentElement.scrollWidth - innerWidth`):** `0` ở mọi trạng thái Desktop (`1440×900`) và Mobile (`390×844`).
- **Phần tử con tràn chiều rộng ngoài bảng/sidebar:** `0`.
- **Trùng lặp thuộc tính `id`:** `0`.
- **Số lượng thẻ `<h1>` mỗi trang:** Đúng `1` thẻ `<h1>` trên tất cả các trang (bao gồm trang lỗi `404` và `503`).
- **Nhãn biểu mẫu (`input`/`select`/`textarea` thiếu `<label>` hoặc `aria-label`):** `0`.
- **Tải ảnh (`complete && naturalWidth > 0`):** `100%` ảnh trên `/model-analysis` và favicon tải thành công.
- **CSP & Mạng nội bộ:** `0` lỗi console/warning ngoài các status âm chủ đích (`401` ở Flow 3, `400` ở Flow 6, `404` ở Flow 15, `503` ở Flow 18), `0` `pageerror`, `0` `requestfailed`, `100%` request nội bộ tới `http://127.0.0.1:<port>/`.

---

## 5. Danh mục 23 Ảnh chụp Màn hình Nghiệm thu (`screenshots/`)

| Nhóm trang / Trạng thái | Desktop (`1440×900`) | Mobile (`390×844`) |
|---|---|---|
| Đăng nhập (`/login`) | [`login_desktop.png`](screenshots/login_desktop.png) | [`login_mobile.png`](screenshots/login_mobile.png) |
| Tổng quan (`/dashboard`) | [`dashboard_desktop.png`](screenshots/dashboard_desktop.png) | [`dashboard_mobile.png`](screenshots/dashboard_mobile.png) |
| Menu Drawer di động | — | [`drawer_mobile.png`](screenshots/drawer_mobile.png) |
| Nhập hồ sơ (`TestingConfig`) | [`candidate_new_desktop.png`](screenshots/candidate_new_desktop.png) | [`candidate_new_mobile.png`](screenshots/candidate_new_mobile.png) |
| Lỗi validation biểu mẫu | [`validation_desktop.png`](screenshots/validation_desktop.png) | — |
| Nhập hồ sơ (`DevelopmentConfig` + `#aiUnavailableBanner`) | [`candidate_new_dev_banner_desktop.png`](screenshots/candidate_new_dev_banner_desktop.png) | [`candidate_new_dev_banner_mobile.png`](screenshots/candidate_new_dev_banner_mobile.png) |
| Kết quả dự đoán (`/candidates/<id>/result`) | [`result_desktop.png`](screenshots/result_desktop.png) | [`result_mobile.png`](screenshots/result_mobile.png) |
| Danh sách hồ sơ (`/candidates`) | [`candidates_desktop.png`](screenshots/candidates_desktop.png) | [`candidates_mobile.png`](screenshots/candidates_mobile.png) |
| Modal xác nhận xóa (`#confirmModal`) | — | [`confirm_mobile.png`](screenshots/confirm_mobile.png) |
| Chi tiết & Xét duyệt HR (`/candidates/<id>`) | [`candidate_detail_desktop.png`](screenshots/candidate_detail_desktop.png) | [`candidate_detail_mobile.png`](screenshots/candidate_detail_mobile.png) |
| Phân tích mô hình (`/model-analysis`, sau Vòng 2) | [`model_analysis_desktop.png`](screenshots/model_analysis_desktop.png) | [`model_analysis_mobile.png`](screenshots/model_analysis_mobile.png) |
| Trang lỗi 404 | [`error_404_desktop.png`](screenshots/error_404_desktop.png) | [`error_404_mobile.png`](screenshots/error_404_mobile.png) |
| Trang lỗi 503 (`DevelopmentConfig`) | [`error_503_desktop.png`](screenshots/error_503_desktop.png) | [`error_503_mobile.png`](screenshots/error_503_mobile.png) |
