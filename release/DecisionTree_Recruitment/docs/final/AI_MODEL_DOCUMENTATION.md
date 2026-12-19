# Tài liệu Mô hình AI V1 — `DecisionTree_Recruitment`

Tài liệu đặc tả kỹ thuật, thông số xác minh, quy trình suy luận runtime và các giới hạn thống kê / đạo đức của mô hình Decision Tree V1 đã đóng băng.

---

## 1. Thông tin Đóng băng Mô hình (Frozen Model Identity)

| Thuộc tính | Giá trị chính thức |
|---|---|
| **Trạng thái nghiệm thu** | **`KEEP V1 · CONDITIONAL READY`** *(chỉ phục vụ demo học thuật)* |
| **Phiên bản mô hình (`model_version`)** | `V1` |
| **Tệp mô hình nhị phân** | `models/decision_tree_entropy_sk172.pkl` (`13.097` bytes) |
| **SHA-256 của tệp `.pkl`** | `a5ca4e3107223c05f02075975abad4991ece4559195b67cc3076249be191490f` |
| **Tệp siêu dữ liệu** | `models/model_metadata.json` (SHA-256: `eeb5bcfb127174a0af526fe0b66ddcc04d403ff532e8cd2f3ca5f94ddc779267`) |
| **Module suy luận duy nhất** | `ai_model.py` (SHA-256: `94ab66200825e74f2b47370ee019331c391fc8885880dbd70762c07a2d2ffe85`) |
| **Môi trường đóng băng** | Python `3.12.10`, `scikit-learn==1.7.2`, `joblib==1.5.2`, `pandas==2.3.3`, `numpy==2.2.6`, `scipy==1.16.3` |
| **Thuật toán & Siêu tham số** | `DecisionTreeClassifier(criterion='entropy', splitter='best', max_depth=7, min_samples_split=2, min_samples_leaf=5, class_weight='balanced', random_state=42, ccp_alpha=0.0)` |
| **Cấu trúc cây đã khớp** | Độ sâu `depth = 7`, số nút lá `leaves = 72` |

> **Nguyên tắc bất biến:** Không huấn luyện lại mô hình, không thay thế tệp `.pkl`, không thay đổi siêu tham số hoặc lược đồ 6 đặc trưng đầu vào.

---

## 2. Lược đồ 6 Đặc trưng Đầu vào (`int64`) & Độ quan trọng

Mô hình sử dụng đúng **6** cột kiểu `int64` theo thứ tự cố định trong `models/model_metadata.json`, không dùng `Age`, `Gender`, `DistanceFromCompany` hay `RecruitmentStrategy`:

| Thứ tự | Tên cột (`features`) | Kiểu | Miền quan sát hợp lệ | Độ quan trọng Entropy (`importance`) | Ghi chú ngữ nghĩa |
|---:|---|---|---:|---:|---|
| 1 | `EducationLevel` | `int64` | `[1, 4]` | `12,85%` (`0.1285`) | Mã gốc `1–4`, **chưa xác minh tên bằng cấp** từ nguồn Kaggle |
| 2 | `ExperienceYears` | `int64` | `[0, 15]` | `17,32%` (`0.1732`) | Số năm kinh nghiệm |
| 3 | `PreviousCompanies` | `int64` | `[1, 5]` | `4,85%` (`0.0485`) | Số công ty từng làm việc |
| 4 | `InterviewScore` | `int64` | `[0, 100]` | `21,68%` (`0.2168`) | Điểm phỏng vấn mô phỏng |
| 5 | `SkillScore` | `int64` | `[0, 100]` | `26,38%` (`0.2638`) | Điểm kỹ năng mô phỏng (đóng góp giảm Entropy cao nhất) |
| 6 | `PersonalityScore` | `int64` | `[0, 100]` | `16,92%` (`0.1692`) | Điểm tính cách mô phỏng |

- **Đầu ra nhãn (`HiringDecision`):** `0` → `"Not Hired"`, `1` → `"Hired"`.
- **Nút gốc của cây V1:** Tách tại `EducationLevel <= 2.5` trên mã số gốc.

---

## 3. Dữ liệu Huấn luyện & Kết quả Đánh giá Đã xác minh

### 3.1. Tập dữ liệu gốc (`data/raw/recruitment_data.csv`)
- **Tổng số mẫu:** `1.500` dòng dữ liệu tổng hợp (`1.035` lớp `0` Not Hired = `69,0%`; `465` lớp `1` Hired = `31,0%`).
- **Chia phân tầng 80/20 (`random_state=42`):**
  - **Tập Train:** `1.200` mẫu (`828` âm, `372` dương).
  - **Tập Test lịch sử:** `300` mẫu (`207` âm, `93` dương).

### 3.2. Bảng chỉ số xác minh (`models/model_metadata.json` & `/model-analysis`)

| Bối cảnh đánh giá | Accuracy | Precision (`Hired`) | Recall (`Hired`) | F1 (`Hired`) | Balanced Acc | Macro F1 | TN / FP / FN / TP |
|---|---:|---:|---:|---:|---:|---:|---|
| **V1 — 5-Fold Outer CV (`1.200` Train)** | `64,83%` | `45,26%` | `60,77%` | **`0,5176 ± 0,0334`** | `63,72%` | `62,02%` | `552 / 276 / 146 / 226` |
| **V1 — Test lịch sử (`300` mẫu)** | `68,00%` | `48,39%` | `48,39%` | **`0,4839`** | `62,60%` | `62,60%` | `159 / 48 / 48 / 45` |
| **V2 — 5-Fold Outer CV (đối chứng)** | `67,17%` | `48,26%` | `51,90%` | `0,4979 ± 0,0519` | `62,96%` | `62,65%` | `613 / 215 / 179 / 193` |
| **V2 Post7 — Test lịch sử (`depth=3, 6 lá`)** | `69,67%` | `51,22%` | `45,16%` | `0,4800` | `62,92%` | `63,29%` | `167 / 40 / 51 / 42` |
| **Dummy đa số (`Test 300`)** | `69,00%` | `0,00%` | `0,00%` | `0,00%` | `50,00%` | `40,83%` | `207 / 0 / 93 / 0` |
| **Baseline Entropy không giới hạn (`depth=21, 269 lá`)** | `68,67%` | `49,43%` | `46,24%` | `0,4778` | `62,49%` | `62,70%` | `163 / 44 / 50 / 43` |

### 3.3. Lưu ý về thí nghiệm đối chứng `FS08` (`82,71%`)

Thí nghiệm đối chứng `FS08` đạt F1 `0,8271 ± 0,0281` (Accuracy `88,92%`) trên 5-Fold Outer CV **vì có sử dụng thêm biến bối cảnh `RecruitmentStrategy`** (biến chiến lược tuyển có Mutual Information `0,1569` nat với nhãn). Biến này **không** được đưa vào mô hình web 6 thuộc tính; do đó **tuyệt đối không** dùng `82,71%` để quảng bá cho hiệu năng của ứng dụng web hiện tại.

### 3.4. Lý do giữ V1 (`KEEP V1`)

Dù `V2` giảm dương tính giả (`215` FP so với `276` FP của V1 trên 5-fold ngoài), `V2` lại bỏ sót thêm `33` hồ sơ `Hired` (`179` FN so với `146` FN), làm F1 ngoài fold giảm `1,97` điểm phần trăm (`0,4979` so với `0,5176`) với độ lệch chuẩn cao hơn (`0,0519` so với `0,0334`). Do mục tiêu bài toán ưu tiên nhận diện lớp `Hired` (F1/Recall), dự án giữ nguyên `V1`.

---

## 4. Hợp đồng Nạp & Suy luận Runtime (`ai_model.py` & `services/ai_service.py`)

1. **Xác minh toàn vẹn trước `joblib.load()` (`ai_model.load_model`):**
   - Kiểm tra `sklearn.__version__ == "1.7.2"`.
   - Kiểm tra tệp tồn tại và dung lượng `<= 10 MiB` (`MAX_MODEL_FILE_BYTES`).
   - Đọc byte và đối chiếu SHA-256 phải khớp tuyệt đối `a5ca4e3107223c05f02075975abad4991ece4559195b67cc3076249be191490f` **trước khi** giải tuần tự hóa pickle.
   - Kiểm tra sau khi nạp: `isinstance(model, DecisionTreeClassifier)`, `get_params() == META["params"]`, `n_features_in_ == 6`, `list(feature_names_in_) == META["features"]`, `(get_depth(), get_n_leaves()) == (7, 72)`, và `_extract_class_mapping(model, META)`.
2. **Xác thực DataFrame (`ai_model.validate`):**
   - Đủ 6 cột đúng thứ tự `META["features"]`, `dtype == "int64"`, không rỗng, mọi giá trị nằm trong `observed_ranges`.
3. **Suy luận có cấu trúc (`DecisionTreePredictor.predict_structured`):**
   - Chấp nhận DataFrame đúng 1 dòng.
   - Trả về `PredictionResult`: `prediction` (`0`/`1`), `predicted_label` (`"Not Hired"`/`"Hired"`), `per_class_probabilities` (ánh xạ động theo `model.classes_`, nằm trong `[0.0, 1.0]`), `model_version`, `model_name`, `model_sha256`, `prediction_status="success"`.
4. **Hành vi khi lỗi nạp/tắt AI:**
   - Ở `production`: ứng dụng dừng ngay lúc khởi động (`RuntimeError`).
   - Ở `development`: ứng dụng đánh dấu `ai_status="load_failed"` (hoặc `"disabled"` nếu `AI_INTEGRATION_ENABLED=0`) và trả HTTP `503` khi nhận `POST /candidates/new`.

---

## 5. Diễn giải `predict_proba` & Các Giới hạn Đạo đức / Thống kê

1. **Ý nghĩa thực sự của `predict_proba`:**
   - Khi một hồ sơ đi qua cây quyết định từ nút gốc xuống một nút lá cụ thể, `model.predict_proba(frame)` trả về hai số thập phân trong `[0.0000, 1.0000]` có tổng bằng `1.0000` (ví dụ cho hồ sơ `EducationLevel=4, ExperienceYears=6, PreviousCompanies=2, InterviewScore=88, SkillScore=79, PersonalityScore=62`: `Not Hired = 0.2305`, `Hired = 0.7695`).
   - Hai con số này là **tỷ lệ phân bố lớp thực nghiệm tại nút lá đó** được tính từ các mẫu huấn luyện rơi vào lá (có nhân trọng số cân bằng lớp `class_weight='balanced'`).
   - **Tuyệt đối không** diễn giải `predict_proba` là: *"độ chính xác dự đoán"*, *"mức độ tin cậy của mô hình"*, hay *"tỷ lệ % phù hợp của ứng viên"*.
   - Giá trị này chỉ hiển thị chỉ đọc trên giao diện và **không** được lưu vào bảng `predictions` của SQLite.
2. **Giới hạn thống kê & phạm vi sử dụng:**
   - Dữ liệu gốc `1.500` dòng là dữ liệu tổng hợp học thuật, không phản ánh thị trường lao động thật hay bất kỳ ngành nghề cụ thể nào.
   - `EducationLevel` `1–4` chưa được xác minh nhãn bằng cấp thực tế.
   - Tập Test `300` mẫu đã được quan sát qua nhiều vòng thử nghiệm V1 nên chỉ mang tính tham khảo; ngay cả trên 5-Fold Outer CV, khoảng 39% hồ sơ `Hired` vẫn bị bỏ sót và Precision lớp `Hired` chỉ đạt `45,26%`.
   - Vì vậy, mô hình **chỉ đạt chuẩn `CONDITIONAL READY` cho mục tiêu demo học thuật có nhân sự HR xem xét lại (`pending_review`)**, tuyệt đối không dùng cho quyết định tuyển dụng tự động ngoài thực tế.
