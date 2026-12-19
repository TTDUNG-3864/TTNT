# Hướng dẫn Sử dụng Hệ thống — `DecisionTree_Recruitment`

Tài liệu hướng dẫn thao tác cho hai vai trò người dùng nội bộ (**HR** và **Admin**) trên giao diện web `DecisionTree_Recruitment`.

> **Tuyên bố phạm vi học thuật & đạo đức:**
> - Hệ thống chỉ sử dụng **dữ liệu mô phỏng phi định danh (Non-PII)** phục vụ minh họa đồ án cây quyết định. Tuyệt đối **không** nhập họ tên thật, email, số điện thoại, CCCD hay CV thật.
> - Đây là hệ thống **hỗ trợ quyết định** (Decision-Support Demo), **không phải** công cụ tuyển dụng tự động. Nhãn dự đoán `Hired (1)` / `Not Hired (0)` không bao giờ tự động tuyển dụng hay loại bỏ ứng viên.
> - Giá trị thập phân `predict_proba` (`0.0000`–`1.0000`) là **tỷ lệ lớp thực nghiệm tại nút lá** của cây quyết định trên tập huấn luyện, **không phải** độ chính xác dự đoán, điểm tin cậy hay tỷ lệ phù hợp ứng viên.

---

## 1. Khởi tạo tài khoản demo & Đăng nhập

Hệ thống **không** mở đăng ký công khai và **không** có cổng ứng viên tự nộp hồ sơ. Hai tài khoản mẫu được tạo cục bộ qua lệnh `seed-demo`:

```powershell
.\venv\Scripts\python.exe -m flask --app app:create_app seed-demo
```

- **Tài khoản HR mẫu:** tên đăng nhập `hr_demo` (vai trò `hr`), mật khẩu do bạn cấu hình qua biến `DEMO_HR_PASSWORD` hoặc nhập qua prompt ẩn lúc seed.
- **Tài khoản Admin mẫu:** tên đăng nhập `admin_demo` (vai trò `admin`), mật khẩu do bạn cấu hình qua biến `DEMO_ADMIN_PASSWORD` hoặc nhập qua prompt ẩn lúc seed.

### Thao tác đăng nhập (`/login`)

1. Truy cập `http://127.0.0.1:5000/login`.
2. Nhập tên đăng nhập (`3`–`50` ký tự) và mật khẩu (`1`–`128` ký tự).
3. Nhấn **Đăng nhập vào Dashboard HR**.
4. Nếu sai mật khẩu, sai tên đăng nhập hoặc tài khoản bị vô hiệu hóa (`is_active = 0`), hệ thống trả HTTP `401` với thông báo chung tại `#loginErrorBox` (không tiết lộ tài khoản nào tồn tại).
5. Khi đăng nhập thành công, thanh bên trái hiển thị tên tài khoản và huy hiệu vai trò (`HR` hoặc `ADMIN`). Phiên làm việc có hiệu lực `8` giờ; khi nhấn **Đăng xuất (Về Login)**, trình duyệt gửi `POST /logout` kèm CSRF token và xóa sạch phiên.

---

## 2. Hướng dẫn sử dụng cho vai trò HR (`hr_demo`)

### 2.1. Bảng điều khiển tổng quan (`/dashboard`)

Sau khi đăng nhập, HR được chuyển hướng tới `/dashboard`:

- **4 thẻ KPI tổng hợp:**
  1. `Tổng hồ sơ mô phỏng` (số bản ghi hiện có trong SQLite; mặc định sau `seed-demo` là `10` hồ sơ `UV-0001`..`UV-0010`).
  2. `Nhãn Hired (1)` kèm tỷ lệ phần trăm trong kho dữ liệu.
  3. `Nhãn Not Hired (0)` kèm tỷ lệ phần trăm trong kho dữ liệu.
  4. `Chờ HR xem xét` (`pending_review`).
- **2 biểu đồ phân bố thanh ngang:**
  - *Phân bố nhãn dự đoán mô phỏng* (`Hired (1)` vs `Not Hired (0)`).
  - *Tiến độ xét duyệt của HR* (`Chờ HR xem xét`, `Đã xem xét`, `Đạt vòng sơ tuyển`, `Không tiếp tục`) — tách biệt 100% khỏi nhãn AI.
- **Bảng `5 Hồ sơ mô phỏng gần nhất`:** Cho phép bấm **Xem chi tiết** để mở trang xét duyệt hồ sơ.

### 2.2. Nhập hồ sơ mới & Chạy dự đoán AI V1 (`/candidates/new`)

Nhấn **Nhập hồ sơ & Dự đoán** trên thanh điều hướng (hoặc **+ Nhập hồ sơ mới**). Biểu mẫu gồm 3 phần:

**Phần 1 — Định danh hồ sơ giả lập (Không đưa vào mô hình AI):**
- `Mã hồ sơ giả lập` (`candidate_code`, bắt buộc): dài `3`–`20` ký tự, chỉ gồm chữ cái ASCII không dấu, chữ số, `-` hoặc `_` (ví dụ `UV-0011`). Kiểm tra trùng lặp không phân biệt chữ hoa/thường (ví dụ `uv-0001` bị từ chối vì trùng `UV-0001`).
- `Tên hiển thị giả lập` (`display_name`, bắt buộc): dài `2`–`100` ký tự (ví dụ `Ứng viên Mô phỏng 11`). Không nhập dữ liệu định danh cá nhân thật.

**Phần 2 — 6 thuộc tính đầu vào bắt buộc (Số nguyên `int64`, đúng thứ tự `model_metadata.json`):**

| Thứ tự | Tên trường trên form | Tên cột mô hình | Kiểu & Miền hợp lệ | Lưu ý nhập liệu |
|---:|---|---|---|---|
| 1 | `1. Mã học vấn` | `EducationLevel` | Số nguyên `1`–`4` | Chọn `Mã 1`..`Mã 4`. Giữ nguyên mã gốc vì nguồn dữ liệu không xác minh tên bằng cấp. |
| 2 | `2. Số năm kinh nghiệm` | `ExperienceYears` | Số nguyên `0`–`15` | Chỉ nhận chữ số nguyên không âm (không nhận số thập phân, số âm hay chữ). |
| 3 | `3. Số công ty từng làm` | `PreviousCompanies` | Số nguyên `1`–`5` | Số nguyên trong `[1, 5]`. |
| 4 | `4. Điểm phỏng vấn` | `InterviewScore` | Số nguyên `0`–`100` | Số nguyên trong `[0, 100]`. |
| 5 | `5. Điểm kỹ năng` | `SkillScore` | Số nguyên `0`–`100` | Số nguyên trong `[0, 100]`. |
| 6 | `6. Điểm tính cách` | `PersonalityScore` | Số nguyên `0`–`100` | Số nguyên trong `[0, 100]`. |

**Phần 3 — Ghi chú HR ban đầu (Tùy chọn):**
- `Ghi chú hồ sơ mô phỏng` (`notes`): tối đa `1.000` ký tự.

Nhấn **Lưu & Xem kết quả mô phỏng** (hoặc **Xóa trắng biểu mẫu** để nhập lại).
- Nếu AI V1 đang tắt (`AI_INTEGRATION_ENABLED=0`) hoặc lỗi tải mô hình (`ai_status="load_failed"`), banner cảnh báo xuất hiện ở đầu trang và khi gửi biểu mẫu máy chủ từ chối an toàn bằng **HTTP 503** (không ghi dữ liệu giả vào SQLite).
- Nếu hợp lệ, máy chủ suy luận qua mô hình V1 thật, ghi nguyên tử vào SQLite (`review_status` mặc định là `pending_review`) và chuyển hướng tới `/candidates/<id>/result`.

### 2.3. Đọc trang Kết quả dự đoán (`/candidates/<id>/result`)

Trang kết quả hiển thị ngay sau khi tạo hồ sơ thành công:
- **Nhãn dự đoán mô phỏng:** `Hired (1) — Được tuyển (Nhãn mô phỏng)` hoặc `Not Hired (0) — Không được tuyển (Nhãn mô phỏng)`.
- **Trạng thái xét duyệt HR hiện tại:** Luôn khởi tạo là `Chờ HR xem xét` (`pending_review`).
- **Trạng thái suy luận (`prediction_status`):** `Thành công (success)` cùng phiên bản `V1` (`decision_tree_entropy_sk172.pkl`).
- **Tỷ lệ lớp tại nút lá từ `predict_proba` (dạng thập phân):** Hiển thị hai giá trị thập phân 4 chữ số sau dấu phẩy (ví dụ `Not Hired (0): 0.2305`, `Hired (1): 0.7695`) trong khung `0.0000`–`1.0000`:
  - Đây là tỷ lệ mẫu theo lớp cân bằng tại nút lá của cây quyết định mà hồ sơ rơi vào khi duyệt từ gốc xuống lá.
  - Giá trị này chỉ tính để tham khảo chỉ đọc, **không** lưu vào CSDL SQLite, và **không** mang ý nghĩa độ chính xác dự đoán hay tỷ lệ phù hợp.
- **Tóm tắt 6 thuộc tính đầu vào:** Liệt kê lại đúng giá trị đã lưu để HR đối chiếu.

### 2.4. Tra cứu, lọc & phân trang danh sách hồ sơ (`/candidates`)

- **Tìm kiếm (`q`):** Tìm không phân biệt hoa/thường theo `Mã hồ sơ` hoặc `Tên hiển thị giả lập` (tối đa `100` ký tự; các ký tự `%`, `_`, `\` được escape an toàn).
- **Lọc nhãn AI mô phỏng (`predicted_label`):** `Tất cả nhãn (0 & 1)`, `Hired (1)`, `Not Hired (0)`.
- **Lọc trạng thái HR (`review_status`):** `Tất cả trạng thái`, `Chờ HR xem xét`, `Đã xem xét`, `Đạt vòng sơ tuyển`, `Không tiếp tục`.
- **Phân trang:** Mỗi trang hiển thị `6` hồ sơ, sắp xếp hồ sơ mới nhất lên đầu (`created_at DESC, id DESC`). Dùng nút **Trang trước** / **Trang sau** hoặc **Đặt lại lọc**.
- **Quyền xóa trên danh sách:** Tài khoản `hr_demo` chỉ có nút **Xóa** (mở modal xác nhận gửi `POST` có CSRF) đối với hồ sơ do chính `hr_demo` tạo; hồ sơ do `admin_demo` hoặc hệ thống tạo sẽ hiển thị nút **Khóa xóa** (vô hiệu hóa).

### 2.5. Chi tiết hồ sơ & Xét duyệt độc lập của HR (`/candidates/<id>`)

Trang chi tiết chia rành mạch thành **2 khối độc lập**:
- **Khối 1 — Nhãn AI mô phỏng (Chỉ đọc):** Hiển thị nhãn `0/1`, trạng thái suy luận, tỷ lệ nút lá `predict_proba` (tính lại chỉ đọc khi mô hình V1 đang sẵn sàng) và tuyên bố hệ thống không tự đổi trạng thái xét duyệt theo nhãn AI.
- **Khối 2 — Xét duyệt của HR (Độc lập):**
  1. Chọn `Trạng thái xét duyệt HR`:
     - `Chờ HR xem xét` (`pending_review`)
     - `Đã xem xét` (`reviewed`)
     - `Đạt vòng sơ tuyển` (`shortlisted`)
     - `Không tiếp tục` (`rejected_manual`)
  2. Nhập `Ghi chú chuyên môn của HR` (tối đa `1.000` ký tự).
  3. Nhấn **Lưu đánh giá HR**.
  - Lưu ý: Dù HR chọn `Không tiếp tục` trên hồ sơ có nhãn AI `Hired (1)` hay chọn `Đạt vòng sơ tuyển` trên hồ sơ có nhãn AI `Not Hired (0)`, nhãn AI trong bảng `predictions` luôn được giữ nguyên bất biến để phục vụ đối chiếu minh bạch.

---

## 3. Hướng dẫn sử dụng cho vai trò Admin (`admin_demo`)

Tài khoản `admin_demo` kế thừa toàn bộ chức năng nhập, xem, lọc và xét duyệt hồ sơ như HR, đồng thời có các điểm khác biệt và trách nhiệm giám sát sau:

1. **Giám sát KPI toàn hệ thống (`/dashboard`):** Theo dõi tổng số hồ sơ giả lập trên toàn bộ người tạo (`hr_demo`, `admin_demo`, và hồ sơ có `created_by IS NULL`).
2. **Xem và giải thích trang Minh bạch mô hình (`/model-analysis`):**
   - Kiểm tra trạng thái đóng băng **`KEEP V1 · CONDITIONAL READY`**, cấu hình siêu tham số (`Entropy`, `max_depth = 7`, `72` nút lá, `min_samples_leaf = 5`, `class_weight = balanced`, `random_state = 42`) và SHA-256 của mô hình.
   - Xem ma trận nhầm lẫn trên `Test lịch sử (300 mẫu)` và `5-Fold Outer CV (1.200 mẫu Train)`.
   - Đối chiếu bảng so sánh giữa V1 với `V2`, `V2 Post7`, `Dummy đa số` và `Baseline Entropy không giới hạn`, cùng ghi chú đối chứng `FS08` (`F1 82,71%` do có thêm `RecruitmentStrategy`, không phải hiệu năng mô hình web 6 trường).
   - Quan sát biểu đồ mức độ quan trọng 6 thuộc tính (`SkillScore` `26,38%`, `InterviewScore` `21,68%`, `ExperienceYears` `17,32%`, `PersonalityScore` `16,92%`, `EducationLevel` `12,85%`, `PreviousCompanies` `4,85%`) và 4 hình PNG trực quan (`ty_le_nhan.png`, `muc_do_quan_trong.png`, `learning_curve.png`, `cay_quyet_dinh.png` — có nút **Mở ảnh lớn** cho sơ đồ cây độ sâu 3).
3. **Toàn quyền xóa hồ sơ (`/candidates` & `/candidates/<id>`):**
   - Khác với HR, Admin có thể xóa **bất kỳ** hồ sơ nào (kể cả hồ sơ do `hr_demo` tạo hoặc không có người tạo) qua nút **Xóa** / **Xóa hồ sơ** và hộp thoại xác nhận `#confirmModal`. Khi xóa hồ sơ trong bảng `candidates`, bản ghi 1:1 trong `predictions` tự động được xóa theo (`ON DELETE CASCADE`).
4. **Phạm vi ngoài thiết kế (`/admin/*`):**
   - Phiên bản hiện tại **không** có giao diện quản trị CRUD tài khoản người dùng (`/admin/users` trả về HTTP `404`). Việc khởi tạo tài khoản mẫu được thực hiện qua CLI `flask seed-demo` / `python -m database.seed`.
