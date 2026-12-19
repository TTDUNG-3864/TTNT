# Kiểm thử lại prototype trên Chrome

Ngày 19/12/2026 · Giai đoạn 07–10 · Kết quả cuối **30/30 điểm kiểm tra desktop, 32/32 mobile**.

Từ thư mục gốc, chạy `python -B -X utf8 docs/web_design/codex_review/browser_retest.py` bằng Python có Playwright và Chrome. Script cần chạy ở chế độ bật assert, dùng hồ sơ trình duyệt tạm và thay ảnh trong thư mục `screenshots` của báo cáo này. Không ghi vào `ui_audit`. Script tự mở và dừng HTTP server giới hạn tại `127.0.0.1`, chọn cổng trống, chỉ phục vụ `prototype/web`. Không cần Flask hoặc mô hình để chạy.

## Môi trường và kết quả

Python 3.12.10, Playwright 1.64.1, Google Chrome 159.0.8154.59 headless trên Windows. Hai browser context độc lập, tỷ lệ điểm ảnh 1, giảm chuyển động. Mobile là viewport Chrome, thao tác qua chuột và bàn phím, chưa thử màn cảm ứng thật. Header CSP do server kiểm thử áp dụng theo mục 6.6 kiến trúc, chỉ cho phép nguồn nội bộ, không nới inline.

| Chỉ tiêu lần cuối | 1440 × 900 | 390 × 844 |
|---|---:|---:|
| Điểm kiểm tra có tên đạt | 30 | 32 |
| Request do Playwright ghi nhận | 178 | 178 |
| HTTP ≥ 400 / request thất bại / ngoài localhost | 0 / 0 / 0 | 0 / 0 / 0 |
| Console error / warning / pageerror | 0 / 0 / 0 | 0 / 0 / 0 |
| Tràn ngang toàn trang ở trạng thái chụp | 0 px | 0 px |
| Ảnh cuối | 8 | 9 |

Một điểm kiểm tra có thể gồm nhiều thao tác hoặc assert. 30 điểm chung được thực hiện lại trên mobile, cộng thêm kiểm tra drawer và cuộn trong vùng bảng. Không cộng thành 62 luồng nghiệp vụ độc lập.

## Phạm vi đạt trên cả hai kích thước

| Nhóm | Điểm chung | Xác nhận |
|---|---:|---|
| Vào trang và đăng nhập | 4 | Trang gốc chuyển đúng, truy cập trực tiếp khi chưa có phiên quay về login, tên trống bị chặn, vào HR bằng nút điền mẫu. |
| Dashboard và bàn phím | 2 | 10 hồ sơ, 5 nhãn mỗi loại, 3 chờ xét, 6 thanh. Tab tới liên kết bỏ qua điều hướng có focus. |
| Nhập và xem kết quả | 5 | 8 ô bắt buộc, mã trùng khác hoa thường, số sai, thêm đúng một hồ sơ, hiển thị đủ 6 giá trị. Tên chứa `<b>QA</b>` hiện nguyên văn. |
| Chi tiết và xét duyệt | 2 | Nguồn JS rõ ràng, lưu trạng thái và ghi chú, tải lại giữ nguyên nhãn. |
| Danh sách | 4 | Nút không co chữ, HR không được reset, sang trang 2 thấy 5/11 dòng, kết hợp tìm theo mã và hai bộ lọc. |
| Thao tác với hồ sơ | 5 | Shift+Tab và Escape trong modal, hủy xóa, HR xóa của mình, khóa xóa UV-0010 nhưng vẫn được xét duyệt, Admin xóa hồ sơ HR. |
| Phân tích và ngoại lệ | 2 | 4 ảnh, 6 thanh, Test/CV, FS08. Mã lạ và thiếu mã không tự chọn hồ sơ khác. |
| Phiên và bộ nhớ | 5 | Logout rồi Back, reset của Admin, dữ liệu hỏng và khôi phục, từ chối ghi, phiên sai cấu trúc. |
| Mạng và lỗi trình duyệt | 1 | Kiểm tra toàn bộ request, phản hồi, console và lỗi trang trong lượt chạy. |

Các ca cố ý gồm khoảng trắng, số âm, thập phân, vượt giới hạn, ký pháp mũ, gõ NaN/Infinity vào ô number, JSON hỏng, mảng chứa bản ghi thiếu trường và mô phỏng lỗi ghi. Ô number có thể tự chặn ký tự trước khi JS đọc giá trị. Đã kiểm tra kết quả bị từ chối ở UI. Máy chủ tĩnh không trả mã lỗi nghiệp vụ Flask.

## Quan sát ảnh cuối

Ảnh chụp toàn trang giữ chiều rộng viewport và có thể dài hơn chiều cao màn hình. Drawer và modal chụp đúng khung nhìn. Tên giả lập chứa dấu ngoặc nhọn là dữ liệu kiểm tra hiển thị văn bản.

| Trang | Desktop | Mobile | Nhận xét |
|---|---|---|---|
| Đăng nhập | [Ảnh](screenshots/login_desktop.png) | [Ảnh](screenshots/login_mobile.png) | Form và cảnh báo nằm trong thẻ, nút tài khoản xếp dọc trên mobile. |
| Dashboard | [Ảnh](screenshots/dashboard_desktop.png) | [Ảnh](screenshots/dashboard_mobile.png) | KPI 4 cột chuyển thành một cột. Hai nhóm thanh giữ số và màu, bảng có hướng dẫn cuộn. |
| Tạo hồ sơ | [Ảnh](screenshots/candidate_new_desktop.png) | [Ảnh](screenshots/candidate_new_mobile.png) | Nhãn, miền, gợi ý và thông báo lỗi tách dòng. [Trạng thái 8 lỗi](screenshots/validation_desktop.png). |
| Kết quả | [Ảnh](screenshots/result_desktop.png) | [Ảnh](screenshots/result_mobile.png) | Cảnh báo rõ, nút xếp dọc trên mobile. Có lặp nhãn lớn và badge. |
| Chi tiết | [Ảnh](screenshots/candidate_detail_desktop.png) | [Ảnh](screenshots/candidate_detail_mobile.png) | Khối đọc nhãn và khối xét duyệt tách biệt. Trang dài trên mobile. |
| Danh sách | [Ảnh](screenshots/candidates_desktop.png) | [Ảnh](screenshots/candidates_mobile.png) | Bộ lọc xếp dọc. Các cột cuối cần cuộn ngang trong bảng. Nút sau cuộn đọc được trên [ảnh xác nhận](screenshots/confirm_mobile.png). |
| Phân tích | [Ảnh](screenshots/model_analysis_desktop.png) | [Ảnh](screenshots/model_analysis_mobile.png) | Bảng chỉ số rộng, cuộn cục bộ. Cây thu nhỏ khó đọc chi tiết, có liên kết ảnh lớn. |
| Điều hướng | Sidebar cố định theo bố cục | [Drawer](screenshots/drawer_mobile.png) | Lớp phủ, nút đóng và đăng xuất trong khung nhìn. Escape trả focus. |

Đối chiếu với ảnh gốc dashboard desktop và danh sách mobile. Bố cục và màu chính được giữ. Tiêu đề mobile trước bị rút gọn, nay xuống dòng. HR không còn nút thay thế toàn bộ dữ liệu. Không thấy chữ đè nhau hoặc cắt mất thao tác ở các ảnh cuối. Chưa đo toàn bộ cặp tương phản hoặc kiểm định WCAG.

## Ba vòng kiểm tra

1. Sau sửa tĩnh, đạt 26 điểm desktop và 27 mobile. Ảnh modal cho thấy chữ ở cột thao tác xếp dọc dù độ tràn toàn trang bằng 0. Sửa CSS giữ độ rộng nút, thêm hướng dẫn và phép kiểm kích thước.
2. Desktop qua 30 điểm. Mobile dừng sau 6 điểm vì skip link đang focus che nút menu. Đây là lỗi tương tác thật, không phải lỗi HTTP. Di chuyển liên kết khi focus xuống dưới thanh đầu trang, giữ nguyên thao tác click.
3. Chạy lại từ đầu, đạt 30 và 32 điểm. Xem lại ảnh danh sách, drawer, modal, Dashboard và phân tích. Ba server đều đã dừng trong khối dọn dẹp.

Kết quả áp dụng cho prototype tĩnh. Không suy ra mã HTTP, CSRF, phiên Flask, phân quyền backend, hiệu năng máy chủ hay tích hợp SQLite từ các điểm này.
