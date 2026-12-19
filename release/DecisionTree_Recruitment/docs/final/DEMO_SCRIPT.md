# Kịch bản Trình diễn Hệ thống (10–15 phút) — `DecisionTree_Recruitment`

> **Mục tiêu trình diễn:** Giới thiệu toàn diện luồng vận hành thực tế của đồ án `DecisionTree_Recruitment` từ khâu khởi tạo CSDL/tài khoản demo, đăng nhập `HR`, nhập hồ sơ 6 thuộc tính và chạy suy luận mô hình AI `V1` đóng băng (`KEEP V1 · CONDITIONAL READY`), xét duyệt độc lập của HR (`Human-in-the-loop`), cho đến góc nhìn giám sát & minh bạch mô hình của `Admin`.  
> **Thời lượng dự kiến:** `10–15` phút (`14` bước).  
> **Nguyên tắc bắt buộc khi trình bày:**
> - Toàn bộ dữ liệu `UV-0001`..`UV-0010` từ `flask seed-demo` và hồ sơ tạo trực tiếp đều là **dữ liệu mô phỏng học thuật** (phi PII), tuyệt đối không trình bày như kết quả tuyển dụng thật.
> - Đây là hệ thống **hỗ trợ quyết định**, **không phải** hệ thống tuyển dụng tự động.
> - Giá trị `predict_proba` dạng thập phân (`0.0000`–`1.0000`) là **tỷ lệ lớp tại nút lá** của cây quyết định, **không** gọi là độ chính xác dự đoán, điểm tin cậy hay tỷ lệ phù hợp ứng viên.

---

## Chuẩn bị trước buổi trình diễn (Pre-flight, ~2 phút trước giờ G)

1. Mở PowerShell tại `<project_root>` và kích hoạt môi trường ảo Python 3.12 (`.\venv\Scripts\Activate.ps1`).
2. Nạp biến môi trường sạch cho phiên demo (sử dụng DB tạm/demo riêng và mật khẩu demo cục bộ):
   ```powershell
   $env:FLASK_APP = "app:create_app"
   $env:APP_ENV = "development"
   $env:SECRET_KEY = .\venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
   $env:DB_PATH = "database/recruitment_demo.db"
   $env:AI_INTEGRATION_ENABLED = "1"
   $env:MODEL_PATH = "models/decision_tree_entropy_sk172.pkl"
   ```
3. Mở sẵn trình duyệt Chrome/Edge trống ở chế độ phóng to (`1440×900` hoặc toàn màn hình) để chia sẻ màn hình mượt mà.

---

## Kịch bản Trình diễn Chi tiết (14 Bước)

### Bước 1: Giới thiệu bài toán, phạm vi học thuật & xác minh toàn vẹn mô hình V1

- **Thao tác thực hiện:**
  Mở cửa sổ PowerShell tại `<project_root>`, chạy lệnh kiểm tra SHA-256 của tệp mô hình đóng băng:
  ```powershell
  Get-FileHash models\decision_tree_entropy_sk172.pkl -Algorithm SHA256
  ```
- **Kết quả mong đợi:**
  Lệnh trả về chuỗi SHA-256 khớp chính xác `A5CA4E3107223C05F02075975ABAD4991ECE4559195B67CC3076249BE191490F`.
- **Nội dung giải thích khi trình bày:**
  Giới thiệu ngắn gọn đề tài sử dụng thuật toán `DecisionTreeClassifier` tiêu chí `Entropy` (độ sâu 7, 72 lá) trên bộ dữ liệu tổng hợp `1.500` mẫu. Nhấn mạnh mô hình `V1` được giữ nguyên vẹn trạng thái **`KEEP V1 · CONDITIONAL READY`** với cơ chế kiểm tra SHA-256 trước khi nạp pickle, và hệ thống web đóng vai trò **hỗ trợ quyết định học thuật**, không phải công cụ tuyển dụng tự động.

### Bước 2: Khởi tạo schema SQLite và nạp dữ liệu mẫu bằng `seed-demo`

- **Thao tác thực hiện:**
  Chạy hai lệnh CLI khởi tạo CSDL và nạp dữ liệu mô phỏng chuẩn:
  ```powershell
  .\venv\Scripts\python.exe -m flask --app app:create_app init-db
  .\venv\Scripts\python.exe -m flask --app app:create_app seed-demo
  ```
  *(Nhập mật khẩu cho `hr_demo` và `admin_demo` qua prompt ẩn nếu chưa đặt `DEMO_HR_PASSWORD` / `DEMO_ADMIN_PASSWORD`.)*
- **Kết quả mong đợi:**
  - `init-db` in `Đã khởi tạo schema CSDL tại: ...` dựa trên `docs/web_design/database/schema.sql`.
  - `seed-demo` in `Seed demo hoàn tất: users_created=2, candidates_created=10, predictions_created=10.` (tạo 2 tài khoản `hr_demo`, `admin_demo` và 10 hồ sơ mô phỏng `UV-0001`..`UV-0010`).
- **Nội dung giải thích khi trình bày:**
  Giải thích cơ chế seed idempotent (chạy lại không tạo trùng lặp), bảo đảm không lưu sẵn mật khẩu rõ trong mã nguồn mà dùng `werkzeug.security` hash tại thời điểm khởi tạo cục bộ. Đồng thời chỉ rõ mọi bản ghi `UV-0001`..`UV-0010` đều là dữ liệu mô phỏng phi định danh (Non-PII) để phục vụ demo và đối chiếu biên.

### Bước 3: Khởi chạy máy chủ Flask với AI V1 thời gian thực

- **Thao tác thực hiện:**
  Khởi chạy ứng dụng web từ PowerShell:
  ```powershell
  .\venv\Scripts\python.exe app.py
  ```
  Sau đó mở trình duyệt tới `http://127.0.0.1:5000`.
- **Kết quả mong đợi:**
  Server khởi động sạch trên `http://127.0.0.1:5000` (`DEBUG=False`), nạp thành công singleton `DecisionTreePredictor` một lần duy nhất trong `create_app()`. Trình duyệt tự động chuyển hướng `302` tới `/login`.
- **Nội dung giải thích khi trình bày:**
  Nêu rõ mô hình V1 chỉ được nạp một lần vào `app.extensions["ai_predictor"]` khi khởi động server để mọi yêu cầu suy luận đạt độ trễ thấp (~`2,3 ms`/lần), và mọi route chức năng đều được bảo vệ bắt buộc phải đăng nhập (`@login_required`).

### Bước 4: Kiểm chứng xác thực an toàn & Đăng nhập bằng tài khoản HR (`hr_demo`)

- **Thao tác thực hiện:**
  1. Thử nhập sai mật khẩu cho `hr_demo` và nhấn **Đăng nhập vào Dashboard HR** (tùy chọn nhanh 10 giây) để minh họa thông báo lỗi bảo mật, hoặc đăng nhập trực tiếp với `hr_demo` và mật khẩu vừa seed.
  2. Đăng nhập thành công với tài khoản `hr_demo`.
- **Kết quả mong đợi:**
  - Nếu sai mật khẩu: trả về `401` kèm thông báo chung trong `#loginErrorBox` (không tiết lộ tài khoản có tồn tại hay không).
  - Khi đúng thông tin: chuyển hướng tới `/dashboard`, thanh bên trái hiển thị `hr_demo` cùng nhãn vai trò `HR`.
- **Nội dung giải thích khi trình bày:**
  Giải thích cơ chế xác thực qua mật khẩu băm, xoay vòng session & CSRF token khi đăng nhập để chống Session Fixation, và áp dụng CSP `default-src 'self'` cùng `Cache-Control: no-store`.

### Bước 5: Quan sát Bảng điều khiển tổng quan (`/dashboard`)

- **Thao tác thực hiện:**
  Dừng lại 20–30 giây tại trang `/dashboard`, cuộn qua 4 thẻ KPI, 2 biểu đồ phân bố thanh ngang và bảng `5 Hồ sơ mô phỏng gần nhất`.
- **Kết quả mong đợi:**
  Hiển thị `Tổng hồ sơ mô phỏng: 10`, phân bố nhãn `Hired (1)` / `Not Hired (0)`, 4 trạng thái xét duyệt HR (`Chờ HR xem xét`, `Đã xem xét`, `Đạt vòng sơ tuyển`, `Không tiếp tục`) và banner tuyên bố phạm vi học thuật.
- **Nội dung giải thích khi trình bày:**
  Chỉ rõ hai biểu đồ song song thể hiện triết lý thiết kế của hệ thống: phân bố nhãn dự đoán mô phỏng của AI được tách biệt hoàn toàn với tiến độ xét duyệt thủ công của nhân sự HR.

### Bước 6: Mở biểu mẫu Nhập hồ sơ & Kiểm tra quy tắc đầu vào (`/candidates/new`)

- **Thao tác thực hiện:**
  Nhấn **Nhập hồ sơ & Dự đoán** trên thanh điều hướng bên trái để mở `/candidates/new`. Chỉ ra 3 phần của biểu mẫu và thử nhập một giá trị sai biên (ví dụ `InterviewScore = 150`) rồi rời ô nhập (`blur`) để thấy phản hồi kiểm tra ngay lập tức, sau đó chỉnh lại cho đúng.
- **Kết quả mong đợi:**
  Biểu mẫu hiển thị thông báo lỗi inline rõ ràng ở trường ngoài khoảng `[0, 100]` mà không gửi dữ liệu rác lên máy chủ.
- **Nội dung giải thích khi trình bày:**
  Nhấn mạnh hai lớp kiểm tra: Vanilla JS ở trình duyệt và `validation_service.py` + `ai_model.validate()` ở server (ép kiểu `int64` nghiêm ngặt, đúng thứ tự 6 cột, loại bỏ các trường nhạy cảm `Age`, `Gender`, `DistanceFromCompany`, `RecruitmentStrategy`). Đặc biệt lưu ý `EducationLevel` giữ nguyên nhãn `Mã 1`..`Mã 4` vì dữ liệu gốc không xác minh tên bằng cấp.

### Bước 7: Tạo hồ sơ mô phỏng mới & Chạy dự đoán AI V1 trực tiếp

- **Thao tác thực hiện:**
  Điền thông tin hồ sơ mô phỏng mới (không chứa dữ liệu cá nhân thật) trên `/candidates/new`:
  - `Mã hồ sơ giả lập`: `UV-0011`
  - `Tên hiển thị giả lập`: `Ứng viên Mô phỏng 11`
  - `1. Mã học vấn (EducationLevel)`: chọn `Mã 4 (EducationLevel = 4)`
  - `2. Số năm kinh nghiệm (ExperienceYears)`: `6`
  - `3. Số công ty từng làm (PreviousCompanies)`: `2`
  - `4. Điểm phỏng vấn (InterviewScore)`: `88`
  - `5. Điểm kỹ năng (SkillScore)`: `79`
  - `6. Điểm tính cách (PersonalityScore)`: `62`
  - `Ghi chú hồ sơ mô phỏng`: `Hồ sơ mô phỏng trình diễn trực tiếp trên mô hình V1.`
  Nhấn **Lưu & Xem kết quả mô phỏng**.
- **Kết quả mong đợi:**
  Máy chủ thực thi `DecisionTreePredictor.predict_structured()`, lưu nguyên tử vào 2 bảng `candidates` và `predictions`, sau đó chuyển hướng PRG (`302` → `200`) sang `/candidates/<id>/result`.
- **Nội dung giải thích khi trình bày:**
  Giải thích toàn bộ luồng backend xảy ra trong vài mili-giây: xác thực đầu vào → suy luận mô hình V1 thật → nếu suy luận lỗi sẽ không ghi bản ghi dở dang vào CSDL → ghi giao dịch nguyên tử 1:1 kèm `review_status = 'pending_review'`.

### Bước 8: Giải thích Trang Kết quả dự đoán & Tỷ lệ nút lá `predict_proba` (`/candidates/<id>/result`)

- **Thao tác thực hiện:**
  Trên trang kết quả của `UV-0011`, chỉ vào từng vùng: nhãn kết quả, trạng thái xét duyệt HR, trạng thái suy luận, hai ô `predict_proba` và bảng 6 thuộc tính đầu vào.
- **Kết quả mong đợi:**
  - Nhãn hiển thị: **`Hired (1) — Được tuyển (Nhãn mô phỏng)`**.
  - Trạng thái xét duyệt HR: **`Chờ HR xem xét`** (`pending_review`).
  - Trạng thái suy luận: **`Thành công (success)`**, mô hình `V1` (`decision_tree_entropy_sk172.pkl`).
  - Tỷ lệ lớp tại nút lá từ `predict_proba` (dạng thập phân): `Not Hired (0): 0.2305`, `Hired (1): 0.7695`.
- **Nội dung giải thích khi trình bày:**
  Đây là điểm nhấn học thuật quan trọng nhất của buổi trình diễn:
  - Giải thích rõ `0.2305` và `0.7695` là **tỷ lệ phân bố lớp thực nghiệm tại nút lá** của cây quyết định (có áp dụng `class_weight='balanced'`), hiển thị ở thang thập phân `0.0000`–`1.0000` và chỉ đọc (không lưu trong SQLite).
  - Khẳng định lại: con số này **không phải** độ chính xác dự đoán, không phải điểm tin cậy và không phải tỷ lệ phần trăm phù hợp của ứng viên; nhãn `Hired (1)` cũng **không** tự động tuyển dụng ứng viên vì trạng thái HR vẫn là `Chờ HR xem xét`.

### Bước 9: Thực hiện Xét duyệt Độc lập của HR (`Human-in-the-loop`) trên trang Chi tiết (`/candidates/<id>`)

- **Thao tác thực hiện:**
  1. Nhấn nút **Xem chi tiết & Xét duyệt HR** để mở `/candidates/<id>`.
  2. Tại **Khối 2: Xét duyệt của HR (Độc lập)**, đổi `Trạng thái xét duyệt HR` từ `Chờ HR xem xét` sang **`Không tiếp tục`** (hoặc **`Đã xem xét`**) để chứng minh HR có quyền quyết định độc lập kể cả khi khác với nhãn AI `Hired (1)`.
  3. Nhập ghi chú: `HR rà soát độc lập bổ sung yếu tố phỏng vấn chuyên sâu; giữ nguyên nhãn AI để đối chiếu.`
  4. Nhấn **Lưu đánh giá HR**.
- **Kết quả mong đợi:**
  Trang tải lại với thông báo thành công; huy hiệu ở Khối 2 đổi thành **`Không tiếp tục`** (hoặc `Đã xem xét`), trong khi **Khối 1: Nhãn AI mô phỏng (Chỉ đọc)** vẫn giữ nguyên `Hired (1)` bất biến.
- **Nội dung giải thích khi trình bày:**
  Chứng minh nguyên tắc tách biệt 100% giữa AI và con người: trong thiết kế CSDL không có trigger nào tự động đổi trạng thái HR theo nhãn AI, và thao tác xét duyệt HR cũng không bao giờ ghi đè nhãn AI trong bảng `predictions`.

### Bước 10: Tra cứu, Lọc danh sách & Minh họa Phân quyền Xóa của HR (`/candidates`)

- **Thao tác thực hiện:**
  1. Chuyển sang **Danh sách hồ sơ** (`/candidates`), thử tìm `UV-0011` hoặc lọc theo `Nhãn AI mô phỏng = Hired (1)` và xem phân trang (`6` hồ sơ/trang).
  2. Nhấn **Đặt lại lọc**, chỉ vào nút **Xóa** bên cạnh `UV-0011` (hoặc `UV-0001` của `hr_demo`) và nút **Khóa xóa** (vô hiệu hóa) bên cạnh `UV-0005` / `UV-0008` / `UV-0010` (do `admin_demo` tạo).
- **Kết quả mong đợi:**
  Bộ lọc trả đúng kết quả; bảng hiển thị rõ nút **Xóa** cho hồ sơ thuộc sở hữu `hr_demo` và **Khóa xóa** cho hồ sơ thuộc sở hữu của Admin.
- **Nội dung giải thích khi trình bày:**
  Giải thích cơ chế phân quyền sở hữu (RBAC): tài khoản `hr_demo` chỉ được xóa hồ sơ do chính mình tạo, tránh xóa nhầm dữ liệu của tài khoản khác; truy vấn tìm kiếm sử dụng SQL tham số hóa và escape ký tự đại diện `LIKE`.

### Bước 11: Đăng xuất an toàn & Đăng nhập bằng tài khoản Admin (`admin_demo`)

- **Thao tác thực hiện:**
  1. Nhấn **Đăng xuất (Về Login)** ở cuối thanh điều hướng bên trái.
  2. *(Tùy chọn nhanh)* Bấm nút **Back** của trình duyệt để chứng minh không xem lại được trang nội bộ sau khi đã đăng xuất (`Cache-Control: no-store`).
  3. Đăng nhập với tài khoản `admin_demo`.
- **Kết quả mong đợi:**
  Đăng xuất xóa session và quay về `/login`; đăng nhập `admin_demo` chuyển tới `/dashboard` với huy hiệu vai trò `ADMIN` ở thanh bên.
- **Nội dung giải thích khi trình bày:**
  Nêu rõ phiên làm việc được bảo vệ sau khi đăng xuất và chuyển sang vai trò Quản trị viên (`ADMIN`) để theo dõi toàn cục và phân tích sâu mô hình AI.

### Bước 12: Kiểm tra Dashboard cập nhật & Toàn quyền Admin trên Danh sách hồ sơ

- **Thao tác thực hiện:**
  1. Trên `/dashboard`, chỉ ra `Tổng hồ sơ mô phỏng` đã tăng từ `10` lên `11` và `UV-0011` xuất hiện ở dòng đầu bảng `5 Hồ sơ mô phỏng gần nhất`.
  2. Vào **Danh sách hồ sơ** (`/candidates`), chỉ vào nút **Xóa** đang mở trên cả hồ sơ của `hr_demo` (`UV-0001`, `UV-0011`) lẫn `admin_demo` (`UV-0005`).
  3. Mở modal xác nhận xóa cho `UV-0011` (xóa hồ sơ test vừa tạo để giữ kho demo gọn `10` hồ sơ chuẩn hoặc giữ lại nếu muốn đối chiếu thêm) và nhấn **Xóa hồ sơ**.
- **Kết quả mong đợi:**
  Admin xóa thành công hồ sơ của HR qua modal xác nhận gửi `POST` kèm CSRF token; SQLite tự động `ON DELETE CASCADE` xóa bản ghi `predictions` tương ứng mà không để lại bản ghi mồ côi. *(Cũng có thể giải thích ngắn rằng hệ thống không mở `/admin/*` CRUD người dùng theo đúng phạm vi bàn giao.)*
- **Nội dung giải thích khi trình bày:**
  Làm rõ khác biệt phân quyền của `admin_demo` và tính toàn vẹn khóa ngoại `1:1` trong SQLite (`candidates` ↔ `predictions`).

### Bước 13: Trình bày Trang Minh bạch Mô hình AI (`/model-analysis`)

- **Thao tác thực hiện:**
  Nhấn **Phân tích mô hình AI** trên thanh bên để mở `/model-analysis`. Cuộn lần lượt qua 5 khối nội dung:
  1. Banner giới hạn dữ liệu & lưu ý `FS08`.
  2. Thẻ cấu hình mô hình `V1` đóng băng + SHA-256.
  3. Ma trận nhầm lẫn Test lịch sử (`300` mẫu) & ghi chú 5-Fold Outer CV (`1.200` mẫu Train).
  4. Bảng so sánh `Historical Test vs 5-Fold Outer CV` (`V1`, `V2`, `Post7`, `Dummy`, `Baseline Entropy`) và biểu đồ `Feature Importance`.
  5. 4 hình PNG trực quan (`ty_le_nhan.png`, `muc_do_quan_trong.png`, `learning_curve.png`, `cay_quyet_dinh.png` — nhấn **Mở ảnh lớn** nếu cần phóng to cây độ sâu 3).
- **Kết quả mong đợi:**
  Toàn bộ số liệu, bảng so sánh và 4 biểu đồ PNG hiển thị rõ nét, không có lỗi ảnh hay sai lệch số liệu so với `models/model_metadata.json`.
- **Nội dung giải thích khi trình bày:**
  Trình bày trung thực về chất lượng mô hình:
  - Trên 5-Fold Outer CV, `V1` đạt F1 lớp `Hired` là `51,76% ± 3,34%` (Recall `60,77%`), cao hơn quy trình `V2` (`49,79% ± 5,19%`) vì `V2` bỏ sót nhiều `Hired` hơn.
  - Trên Test lịch sử `300` mẫu (đã xem qua nhiều vòng V1), `V1` đạt Accuracy `68,00%` và F1 `48,39%`.
  - Giải thích rõ `FS08` (`F1 82,71%`) chỉ là thí nghiệm đối chứng có thêm `RecruitmentStrategy`, không phải hiệu năng của mô hình web 6 trường hiện tại.

### Bước 14: Tổng kết giá trị đồ án, giới hạn & Hỏi đáp

- **Thao tác thực hiện:**
  Quay lại tab terminal hoặc giữ trang `/model-analysis`, tổng kết lại 3 điểm cốt lõi và dừng server gọn gàng sau khi kết thúc demo (`Ctrl + C`).
- **Kết quả mong đợi:**
  Server dừng sạch không để lại tiến trình treo; toàn bộ kịch bản demo khép lại mạch lạc trong khung 10–15 phút.
- **Nội dung giải thích khi trình bày:**
  1. **Về kỹ thuật:** Hoàn thiện hệ thống web 3 tầng Flask + SQLite + AI V1 đóng băng với cơ chế bảo mật CSRF, CSP, kiểm tra SHA-256 trước khi nạp pickle, và đầu vào `int64` chặt chẽ.
  2. **Về học thuật & đạo đức AI:** Minh họa đầy đủ nguyên tắc **Human-in-the-loop** (`pending_review`), giải thích đúng bản chất xác suất nút lá `predict_proba`, và công khai toàn bộ giới hạn dữ liệu (`1.500` mẫu tổng hợp, `EducationLevel` 1–4 chưa ánh xạ bằng cấp, không dùng cho tuyển dụng thật).
  3. **Sẵn sàng Hỏi đáp (Q&A):** Mời hội đồng/người xem đặt câu hỏi về thuật toán Cây quyết định, quy trình đối chứng V1/V2 hoặc kiến trúc hệ thống.
