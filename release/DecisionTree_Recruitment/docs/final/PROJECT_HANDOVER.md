# Báo cáo Bàn giao Dự án — `DecisionTree_Recruitment`

Tài liệu tổng hợp phạm vi bàn giao, danh mục sản phẩm chuyển giao, trạng thái đóng băng kỹ thuật, kết quả nghiệm thu nền và danh sách kiểm tra tiếp nhận cho đồ án `DecisionTree_Recruitment`.

---

## 1. Tóm tắt Phạm vi Dự án

`DecisionTree_Recruitment` là hệ thống phần mềm demo học thuật gồm:
1. **Mô hình AI phân loại nhị phân (`V1`):** Cây quyết định `DecisionTreeClassifier` (`criterion='entropy'`, `max_depth=7`, `72` lá) dự đoán nhãn mô phỏng `0 (Not Hired)` / `1 (Hired)` từ 6 thuộc tính số nguyên `int64` phi định danh (Non-PII).
2. **Ứng dụng Web nội bộ Flask + SQLite + Jinja2:** Cho phép người dùng `HR` và `Admin` đăng nhập, nhập hồ sơ giả lập, chạy suy luận AI V1 thời gian thực, lưu nguyên tử vào SQLite, xét duyệt độc lập trạng thái HR (`pending_review` → `reviewed` / `shortlisted` / `rejected_manual`) và theo dõi báo cáo minh bạch mô hình (`/model-analysis`).

> **Nguyên tắc bàn giao cốt lõi:** Hệ thống đóng vai trò **hỗ trợ quyết định** trên dữ liệu mô phỏng, tuyệt đối không phải hệ thống tuyển dụng tự động; mọi hồ sơ mới luôn ở trạng thái `Chờ HR xem xét` (`pending_review`) và giá trị `predict_proba` chỉ là tỷ lệ lớp tại nút lá phục vụ tham khảo.

---

## 2. Danh mục Sản phẩm Bàn giao (Deliverables Matrix)

Phân tách rành mạch 3 nhóm thành phần để tránh nhầm lẫn khi cài đặt và lưu trữ:

### 2.1. Repository Đầy đủ (`<project_root>`)
Chứa toàn bộ mã nguồn ứng dụng, tài liệu thiết kế/triển khai, dữ liệu nghiên cứu, kịch bản notebook, bộ kiểm thử tự động và gói phát hành:
- Lõi web & AI: `app.py`, `config.py`, `ai_model.py`, `routes/`, `services/`, `database/`, `templates/`, `static/`.
- Mô hình & Dữ liệu: `models/` (`V1` đóng băng + metadata + 4 file `.pkl` nghiên cứu cũ GĐ 04–08), `data/` (`raw/` & `processed/`).
- Nghiên cứu & Prototype: `notebooks/` (`00`–`12`, `v2_common.py`), `prototype/web/`, `1.txt`.
- Kiểm thử: `tests/` (`10` tệp test pytest + `conftest.py` + `browser_flask_test.py`), `requirements-dev.txt`, `docs/web_design/database/test_schema.py`.
- Tài liệu & Báo cáo: `README.md`, `docs/final/` (6 tài liệu), `docs/web_design/`, `docs/web_implementation/`, `reports/` (V1, V2, GĐ14, GĐ15).

### 2.2. Gói Phát hành Sạch (`release/DecisionTree_Recruitment/` & `release/DecisionTree_Recruitment_Final.zip`)
Chỉ gồm các thành phần cần thiết để người cài đặt triển khai và vận hành ứng dụng web + AI V1:
- `app.py`, `config.py`, `ai_model.py`, `requirements.txt`, `.env.example`, `README.md`
- `routes/` (`6` tệp), `services/` (`6` tệp), `database/` (`__init__.py`, `db.py`, `repositories.py`, `seed.py`)
- `models/` (`decision_tree_entropy_sk172.pkl` và `model_metadata.json`)
- `docs/web_design/database/schema.sql` *(giữ đúng vị trí tương đối theo `SCHEMA_PATH` của `database/db.py`)*
- `docs/final/` (`USER_GUIDE.md`, `INSTALLATION_GUIDE.md`, `TECHNICAL_DOCUMENTATION.md`, `AI_MODEL_DOCUMENTATION.md`, `PROJECT_HANDOVER.md`, `DEMO_SCRIPT.md`)
- `templates/` (`14` tệp HTML), `static/` (`css/`, `js/`, `images/` gồm `favicon.svg` + 4 biểu đồ PNG)
- **Đã loại trừ hoàn toàn:** `.venv/`, `venv/`, `__pycache__/`, `.pytest_cache/`, `.git/`, `.github/`, `.env`, `*.db`, `*.log`, `static/uploads/*`, ảnh chụp test, `tests/`, `notebooks/`, `data/`, `prototype/`, `reports/`.

### 2.3. Kiểm chứng Toàn vẹn (`release/SHA256SUMS.txt` & Báo cáo GĐ 14–15)
- `release/SHA256SUMS.txt`: Bảng checksum chuẩn của 5 thành phần lõi đóng băng và tệp nén `DecisionTree_Recruitment_Final.zip`.
- `reports/phase_14/*` & `reports/phase_15/*`: Bằng chứng kiểm toán, nghiệm thu hệ thống, kiểm thử cài đặt độc lập trên trình duyệt thực và báo cáo bàn giao cuối cùng.

---

## 3. Hiện vật Đóng băng & Đường cơ sở Kiểm thử (Baseline)

### 3.1. SHA-256 Thành phần Đóng băng

| Thành phần | Đường dẫn | SHA-256 |
|---|---|---|
| Mô hình AI V1 | `models/decision_tree_entropy_sk172.pkl` | `a5ca4e3107223c05f02075975abad4991ece4559195b67cc3076249be191490f` |
| Metadata mô hình | `models/model_metadata.json` | `eeb5bcfb127174a0af526fe0b66ddcc04d403ff532e8cd2f3ca5f94ddc779267` |
| Dữ liệu thô gốc | `data/raw/recruitment_data.csv` | `282faa349f5e6a817c347209502be41212d2eb2b4985bfd5c45ce3308221f68a` |
| Hợp đồng suy luận AI | `ai_model.py` | `94ab66200825e74f2b47370ee019331c391fc8885880dbd70762c07a2d2ffe85` |
| Schema SQLite | `docs/web_design/database/schema.sql` | `87af092a60f5af82dcd41337af6faf57ecd50176d185b5e585070d18dc8e858c` |

### 3.2. Kết quả Kiểm thử Nền đã Xác minh (Giai đoạn 14)

- **Nghiệm thu chức năng & bảo mật (`reports/phase_14/`):** `58/58` ca nghiệm thu PASS (`16/16` HR, `7/7` Admin & biên DB rỗng/120 dòng, `10/10` toàn vẹn SQLite, `4/4` kịch bản tải `1`/`10`/`20`/`50` đồng thời với `0` lỗi, `15/15` bảo mật & đầu vào bất thường).
- **Bộ kiểm thử tự động trong repository:**
  - `pytest` (`tests/` trừ `browser_flask_test.py`): `147/147` PASS.
  - `docs/web_design/database/test_schema.py`: `8/8` suites PASS.
  - `tests/browser_flask_test.py` (Playwright Chrome Desktop & Mobile): `19/19` PASS.
  - `notebooks/09_kiem_thu_mo_hinh.py` & `notebooks/12_kiem_thu_v2.py`: PASS.
  - `node --check static/js/app.js`: exit `0`.

---

## 4. Giới hạn Đã biết & Lưu ý Vận hành / Bảo trì

1. **Ràng buộc phiên bản Python & `scikit-learn`:** Luôn giữ đúng Python `3.12.x` và `scikit-learn==1.7.2`. Không nâng cấp `scikit-learn` trên môi trường runtime nếu không có quy trình đánh giá và đóng băng phiên bản mới, vì `ai_model.load_model()` sẽ từ chối nạp mô hình khi lệch phiên bản hoặc sai SHA-256.
2. **Không dùng `python-dotenv`:** Mọi biến môi trường (`APP_ENV`, `SECRET_KEY`, `DB_PATH`, `AI_INTEGRATION_ENABLED`, `MODEL_PATH`, `DEMO_HR_PASSWORD`, `DEMO_ADMIN_PASSWORD`) phải được nạp vào shell trước khi chạy CLI/Flask.
3. **Giữ nguyên đường dẫn `docs/web_design/database/schema.sql`:** `database/db.py` đọc file schema từ vị trí tương đối này.
4. **Giới hạn phạm vi chức năng:**
   - Không có `/admin/*` quản lý CRUD tài khoản người dùng (tạo tài khoản mẫu qua `flask seed-demo` / `python -m database.seed`).
   - Không có khóa brute-force trên `/login` do phạm vi chạy nội bộ `127.0.0.1`.
   - SQLite WAL phù hợp tải demo học thuật cục bộ, không dùng cho triển khai đa máy chủ ghi đồng thời cường độ cao.
5. **Giới hạn học thuật mô hình V1:** Chỉ sử dụng cho demo học thuật (`KEEP V1 · CONDITIONAL READY`), không dùng đánh giá ứng viên thật.

---

## 5. Danh sách Kiểm tra Tiếp nhận Bàn giao (Handover Checklist)

Người tiếp nhận hệ thống cần kiểm tra đủ các mục sau khi nhận bàn giao:

- [ ] Xác minh SHA-256 của `models/decision_tree_entropy_sk172.pkl` khớp `a5ca4e3107223c05f02075975abad4991ece4559195b67cc3076249be191490f`.
- [ ] Giải nén/cài đặt thành công trên Python `3.12` sạch từ `requirements.txt` (`pip check` sạch).
- [ ] Cấu hình biến môi trường từ `.env.example` (tạo `SECRET_KEY` mới, không dùng lại khóa mẫu).
- [ ] Chạy thành công `flask --app app:create_app init-db` và `flask --app app:create_app seed-demo` tạo `hr_demo`, `admin_demo` và `10` hồ sơ `UV-0001`..`UV-0010`.
- [ ] Đăng nhập `hr_demo` và `admin_demo`, tạo thử một hồ sơ 6 thuộc tính, xác minh kết quả `0/1`, `predict_proba` dạng thập phân (không có `%` phù hợp), trạng thái ban đầu `pending_review`, cập nhật xét duyệt HR độc lập và kiểm tra trang `/model-analysis`.
- [ ] Xác nhận gói bàn giao không chứa `.env`, tệp `.db` có dữ liệu thật, `.venv/`/`venv/` hoặc bí mật cá nhân.
