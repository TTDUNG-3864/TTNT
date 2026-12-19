# Rà soát và chốt mô hình DecisionTree_Recruitment

**18/12/2026 · CONDITIONAL READY · Chỉ dùng dữ liệu mô phỏng**

## I. Tóm tắt điều hành

Nhóm đã có quy trình từ CSV đến cây Entropy và hai hình minh họa. Trở ngại chính là môi trường cũ không khởi động được, ba pickle mô hình không tải trực tiếp được trên máy kiểm thử và chưa có đối chứng Gini hay lớp đa số. Đã tái lập quy trình, đối chiếu cây cũ, chạy so sánh và lưu riêng bản tương thích. Giữ cấu hình Entropy sâu 7, 72 lá. Trên Test, cây nhận ra 45/93 mẫu Hired và phân loại sai 96/300 mẫu. Chỉ nên dùng để minh họa thuật toán.

## II. Định hướng dự án

Đã đọc toàn bộ [1.txt](../1.txt). HR/Admin nhập sáu giá trị sau khi có điểm đánh giá, xem dự đoán và giữ quyền xem xét riêng. Không có cổng ứng viên hoặc tải CV. Định hướng dự kiến Flask và SQLite sau khi chốt cây. Tiến độ thực đã vượt mô tả “tiếp theo cần tiền xử lý”. Nhóm tách bước tối ưu, phân tích và vẽ hình thành 05–07. Tên model ví dụ trong tài liệu trùng với một pipeline thuộc bài toán cũ. Không dùng file đó cho sáu trường mới.

## III. Cấu trúc và tiến độ dự án

| Vị trí | Kết quả khảo sát trước thay đổi |
|---|---|
| data/raw | Có recruitment_data.csv. Git ghi nhận resume_posting_pairs.csv đã bị xóa từ trước |
| data/processed | CSV bảy cột, bốn tập X/y, bảng 120 cấu hình và bảng tầm quan trọng |
| notebooks | 00–07 có mã thực thi. Hai script 01, 04 đã sửa và ba script cũ 02, 03, 05 đã xóa trong trạng thái Git ban đầu |
| models | 04 lưu baseline, 05 đọc baseline và lưu optimized, 06–07 đọc optimized. Hai bản này chưa được Git theo dõi |
| models/decision_tree_model.pkl và features.pkl | 04 trong HEAD tạo pipeline SimpleImputer và cây cùng danh sách years_required, years_resume, skills_required, skill_coverage, cosine. Đọc được danh sách và trạng thái pipeline. Không trùng với hai cây mới, không còn được 00–07 sử dụng |
| static/images | Hai PNG đã kiểm tra trực quan. templates và database chưa có tệp triển khai |
| Gốc | README.md, config.py, app.py rỗng. Không có .gitignore. requirements.txt ghim scikit-learn 1.10.0 và joblib 1.6.0, thiếu kagglehub của bước 00 |

Không khôi phục, xóa, stage, commit hoặc push thay đổi của nhóm. Dữ liệu hiện tại, nhiều script và kết quả vẫn nằm ngoài Git. Clone HEAD sẽ chưa tái lập được đợt chạy này.

## IV. Kết quả kiểm tra dữ liệu

Script 00 trỏ đến [bộ Kaggle của Rabie El Kharoua](https://www.kaggle.com/datasets/rabieelkharoua/predicting-hiring-decisions-in-recruitment-data). Trang nguồn không trả phần mô tả đọc được khi kiểm tra. Chưa đối chiếu checksum với bản phát hành, từ điển mã bằng cấp hay quy tắc sinh nhãn gốc. Đã ghi SHA-256 CSV cục bộ trong metadata. Phạm vi mô phỏng theo 1.txt.

CSV có **1.500 dòng × 11 cột**, không thiếu, không trùng toàn dòng, không trùng tổ hợp sáu đầu vào. 01 không phát hiện điểm ngoài hàng rào 1,5 IQR trên từng cột. IQR không kiểm chứng ý nghĩa mã phân loại. Mười cột int64 gồm sáu trường mục X, Age 20–50, Gender 0/1, RecruitmentStrategy 1–3 và HiringDecision 0/1. DistanceFromCompany là float64, khoảng 1,0314–50,9925. Không tự cắt giá trị trên 50.

02 chỉ chiếu sáu cột và nhãn, loại tuổi, giới, khoảng cách và chiến lược. Không chuẩn hóa, điền thiếu hoặc học thống kê từ Test. Đã so từng giá trị và thứ tự với CSV gốc. 03 dùng test_size=0.2, random_state=42, stratify=y. Chia lại độc lập khớp cả bốn CSV và thứ tự X/y, không giao chỉ số hay trùng bộ sáu giá trị giữa hai tập.

| Tập | Tổng | 0 | 1 | Tỷ lệ 0 / 1 |
|---|---:|---:|---:|---:|
| Toàn bộ |1500|1035|465|69% / 31%|
| Train |1200|828|372|69% / 31%|
| Test |300|207|93|69% / 31%|

Chênh lệch khoảng 2,23 lần. Tỷ lệ Hired quan sát theo mã chiến lược 1/2/3 lần lượt 71,69%, 13,64%, 14,39%. Sự liên hệ này gợi ý nhãn có thể phụ thuộc quy tắc mô phỏng ngoài sáu trường. Không chứng minh được công thức sinh nhãn. Giữ nguyên sáu trường, tránh đưa chính sách tuyển dụng vào cây.

## V. Kết quả rà soát mã nguồn

- 00 dòng 9, 22 tải và sao chép mọi CSV. 01 dòng 13 yêu cầu đúng một CSV. Dùng bản sẵn có, không gọi tải lại.
- 02 dòng 90 ghi sau khi in thống kê. 03 dòng 60, 90–94 phân tầng và ghi bốn tập. 08 bổ sung kiểm tra tự động trên dữ liệu thực trước khi chấp nhận kết quả.
- 04 dòng 148 lưu bằng joblib. Baseline Entropy seed 42, không chặn độ sâu, split 2, leaf 1, không cân trọng số. 05 dòng 64, 98 chỉ tối ưu Entropy, fit trên Train. Dòng 218, 230 ghi đè đầu ra khi gọi trực tiếp. 08 chạy trong thư mục tạm.
- 06 dòng 97, 107 lấy mức giảm độ hỗn tạp chuẩn hóa. Bảng cũ khớp tính lại từ các nút có trọng số. SkillScore 26,38%, InterviewScore 21,68%, ExperienceYears 17,32%, PersonalityScore 16,92%, EducationLevel 12,85%, PreviousCompanies 4,85%. Đây là đóng góp vào phân chia của cây, không suy ra nguyên nhân hay năng lực thực.
- 07 dòng 50, 82. [Hình cây](../static/images/cay_quyet_dinh.png) khớp gốc EducationLevel ≤ 2,5, tiếp theo bên trái là SkillScore ≤ 44,5, bên phải là PersonalityScore ≤ 51,5. Hình chỉ hiện độ sâu 0–3. Ô xám là nhánh ẩn. Tỷ lệ lớp tại nút dùng trọng số nên gốc xấp xỉ 50/50. Khi in nên phóng to từng nhánh. [Biểu đồ cột](../static/images/muc_do_quan_trong.png) đúng thứ tự, dễ đọc, giữ nguyên.
- Ví dụ đường đi tới lá thật cho mẫu có cả sáu trường ở mức nhỏ nhất. Đi nhánh ≤ lần lượt qua EducationLevel 2,5 → SkillScore 44,5 → PersonalityScore 66,5 → InterviewScore 76,5 → InterviewScore 63,5 → PersonalityScore 58,5 → SkillScore 18,5. Lá dự đoán 0. Nhãn lá lấy lớp có tổng trọng số lớn nhất.

## VI. Danh sách vấn đề phát hiện

| Mã | File | Vấn đề | Mức | Nguyên nhân | Xử lý | Trạng thái |
|---|---|---|---|---|---|---|
|01|.venv, models/*.pkl|Không chạy được bản cũ|Critical|Đường dẫn Python 3.15 mất, định dạng cây khác phiên bản|Huấn luyện lại riêng, đối chiếu cấu trúc và dự đoán|Đã xử lý cho bản demo 1.7.2|
|02|features.pkl, decision_tree_model.pkl|Có thể nạp nhầm 5 trường|High|Còn pipeline cũ|Dùng đường dẫn, hash và schema riêng|Đã tách|
|03|05|Thiếu Gini và Dummy|Medium|Cố định Entropy|08 dùng chung fold|Đã xử lý|
|04|04–06|Test đã được xem nhiều lần|Medium|Dùng chung tập đánh giá|Tách lựa chọn bằng CV, công bố hạn chế|Còn tồn tại|
|05|02, 04–07|Có thể ghi đè kết quả|High|Đường dẫn cố định|08 chạy bản gốc trong thư mục tạm|Đã cô lập khi chạy 08|
|06|02, models|Sai miền đầu vào có thể vẫn dự đoán|High|Cây chỉ so ngưỡng|09 kiểm tra schema, kiểu và miền|Cần dùng khi tích hợp|
|07|1.txt, CSV|Chưa xác nhận tên bằng cấp|Medium|Thiếu từ điển mã nguồn|Giữ nguyên mã số|Chờ xác minh|
|08|00, requirements.txt|Thiếu phụ thuộc tải dữ liệu|Low|Không liệt kê kagglehub|Dùng CSV sẵn có|Chưa thử tải mới|
|09|07|Khó đọc lá khi thu nhỏ|Low|Hình cắt tầng|Bổ sung đường đi thật ở mục V|Đã chú thích|

## VII. Kết quả thực nghiệm

**Cách đọc.** P, R, F1 dùng Hired làm lớp dương. Accuracy là phần dự đoán đúng. P là tỷ lệ đúng trong nhóm dự đoán Hired, R là tỷ lệ tìm thấy trong nhóm thực sự mang nhãn 1. F1 là trung bình điều hòa P và R. Balanced Accuracy (BA) lấy trung bình recall hai lớp, Macro F1 lấy trung bình F1 hai lớp. Ma trận ghi TN, FP, FN, TP theo hàng thật 0/1 và cột dự đoán 0/1. Dummy không dự đoán dương nên quy ước P bằng 0.

| Mô hình | Accuracy | P | R | F1 | BA | Macro F1 | TN / FP / FN / TP |
|---|---:|---:|---:|---:|---:|---:|---|
| Dummy đa số |0,6900|0|0|0|0,5000|0,4083|207 / 0 / 93 / 0|
| Baseline tái lập |0,6867|0,4943|0,4624|0,4778|0,6249|0,6270|163 / 44 / 50 / 43|
| Optimized cũ, đọc nút |0,6800|0,4839|0,4839|0,4839|0,6260|0,6260|159 / 48 / 48 / 45|
| Gini tốt nhất theo CV |0,6433|0,4352|0,5054|0,4677|0,6053|0,5997|146 / 61 / 46 / 47|
| Entropy tái lập = Optimized mới = Final |0,6800|0,4839|0,4839|0,4839|0,6260|0,6260|159 / 48 / 48 / 45|

| Mô hình | Accuracy Train | F1 Train | F1 Test | F1 CV ± độ lệch chuẩn | Sâu / lá | P / R / F1 lớp 0 trên Test |
|---|---:|---:|---:|---|---|---|
| Dummy |0,6900|0|0|0 ± 0|—|0,6900 / 1 / 0,8166|
| Baseline |1|1|0,4778|0,4930 ± 0,0754|21 / 269|0,7653 / 0,7874 / 0,7762|
| Optimized lưu trước |0,8083|0,6997|0,4839|0,5165 ± 0,0358|7 / 72|0,7681 / 0,7681 / 0,7681|
| Gini |0,8833|0,8329|0,4677|0,5122 ± 0,0338|22 / 168|0,7604 / 0,7053 / 0,7318|
| Entropy / Final |0,8083|0,6997|0,4839|0,5176 ± 0,0334|7 / 72|0,7681 / 0,7681 / 0,7681|

**Nguồn số liệu.** Chỉ điểm CV lịch sử lấy từ ket_qua_toi_uu_mo_hinh.csv. Hai dòng mô hình có hậu tố _archive trong [bảng chi tiết](model_comparison.csv) dùng cách duyệt trực tiếp các nút số đã lưu để tính lại Train/Test. Đối chiếu toàn bộ cột chia, ngưỡng, con trái/phải và 1.500 dự đoán đều khớp bản huấn luyện lại tương ứng. Không gọi predict trực tiếp được trên pickle 1.10.0 ở máy này. CV cũ và mới chênh khoảng 0,0011 với Optimized. Chưa cô lập nguyên nhân chênh lệch. Bảng CSV có từng fold và báo cáo phân loại hai lớp cho cả hai tập.

**Diễn giải.** So với Dummy, cây cuối tìm thêm 45 dương tính nhưng dự đoán nhầm 48 âm tính, giảm 3 lần đúng, tương ứng 1 điểm phần trăm Accuracy. Baseline cũng mất 1 lần đúng và Gini mất 14. Cây có tín hiệu phân biệt hai lớp nhưng bỏ sót 48/93 mẫu Hired. So với Baseline, cây cuối giảm khoảng cách F1 Train–Test từ 0,5222 xuống 0,2159, vẫn có dấu hiệu quá khớp. F1 lớp 1 tăng 0,0061 trong khi F1 lớp 0 giảm 0,0081. Không có cải thiện đồng đều.

## VIII. Các thay đổi đã thực hiện

Chỉ thêm sáu file trong dự án. Không thay mã hoặc kết quả cũ.

| File | Mục đích và kiểm tra |
|---|---|
| [08_ra_soat_mo_hinh.py](../notebooks/08_ra_soat_mo_hinh.py) | Tái chạy 01–07 trong thư mục tạm, đối chiếu dữ liệu và cây, thêm Dummy, Gini, xuất kết quả |
| [09_kiem_thu_mo_hinh.py](../notebooks/09_kiem_thu_mo_hinh.py) | Kiểm tra tải, SHA-256, đặc tả, ma trận và dữ liệu lỗi |
| models/decision_tree_entropy_sk172.pkl | Bản Entropy riêng cho máy thử, tải lại và so dự đoán |
| [model_metadata.json](model_metadata.json) | Phiên bản, SHA-256 dữ liệu và cây, tham số, miền và thứ tự cột |
| [model_comparison.csv](model_comparison.csv) | 16 dòng gồm 8 vai trò × 2 tập, có vai trò dùng chung một cấu hình |
| BAO_CAO_RA_SOAT_VA_CHOT_MO_HINH.md | Tổng hợp bằng chứng và giới hạn |

## IX. Mô hình nghiên cứu cuối cùng

Chốt **models/decision_tree_entropy_sk172.pkl**. DecisionTreeClassifier, criterion entropy, splitter best, random_state 42, max_depth 7, min_samples_split 2, min_samples_leaf 5, class_weight balanced, max_features None, ccp_alpha 0. Tham số đầy đủ trong JSON. Giữ models/decision_tree_optimized.pkl nguyên trạng làm bản đối chiếu.

GridSearchCV chấm F1 nhãn 1 trên 1.200 mẫu Train, StratifiedKFold 5 phần, shuffle=True và seed 42. Hai tiêu chí dùng chung chỉ số fold. Mỗi tiêu chí thử độ sâu 3/5/7/9/None, split 2/5/10, leaf 1/2/5/10 và trọng số None/balanced. Tổng 240 cấu hình, 1.200 lượt đánh giá trước refit. Giữ cả sáu biến tại mỗi lần tìm ngưỡng, giới hạn độ sâu và kích thước lá đã kiểm soát độ phức tạp nên chưa mở rộng sang cắt tỉa theo alpha.

Ba giá trị split đồng hạng ở Entropy vì leaf 5 đã đòi ít nhất 10 mẫu để tách. Grid chọn 2 như pickle cũ. Gini tốt nhất dùng balanced, độ sâu không giới hạn, split 10, leaf 1. Entropy hơn 0,0054 F1 CV, nhỏ so với dao động giữa fold, đồng thời ít hơn 96 lá. Chọn theo CV và độ đơn giản, không khẳng định khác biệt có ý nghĩa thống kê. Không dùng Test để xếp hạng.

## X. Đặc tả mô hình phục vụ tích hợp

Môi trường đã thử trên Windows x64 với Python 3.12.10, scikit-learn 1.7.2, joblib 1.5.2, pandas 2.3.3, NumPy 2.2.6, SciPy 1.16.3 và Matplotlib 3.11.2. Dùng DataFrame int64 đúng tên và thứ tự, mỗi hàng một mẫu. Không chuẩn hóa, không thêm chỉ mục hoặc nhãn.

| Vị trí | Cột | Kiểu | Miền quan sát, gồm hai đầu | Cách nhập |
|---|---|---|---|---|
|1|EducationLevel|int64|1, 2, 3, 4|Mã gốc, tần số 307, 740, 317, 136|
|2|ExperienceYears|int64|0–15|Số năm|
|3|PreviousCompanies|int64|1–5|Số công ty|
|4|InterviewScore|int64|0–100|Điểm phỏng vấn|
|5|SkillScore|int64|0–100|Điểm kỹ năng|
|6|PersonalityScore|int64|0–100|Điểm tính cách|

Các miền này là rào kiểm tra cho demo. Chưa xác minh riêng miền hợp lệ do nhà phát hành quy định. Không tự gán tên bằng cấp hay đổi mã từ 0. Cây dùng ngưỡng số trên mã học vấn, nên ý nghĩa thứ tự cần được kiểm tra trước khi diễn giải. HiringDecision chỉ có 0 và 1, classes_ theo [0, 1], 04 và 07 khớp 1.txt về 0 = Not Hired (không được tuyển), 1 = Hired (được tuyển). CSV tự nó không chứng minh ngữ nghĩa. Kết quả là nhãn mô phỏng.

## XI. Kết quả kiểm thử

Từ thư mục gốc với Python ở mục X, chạy lần lượt

```powershell
$env:PYTHONUTF8 = "1"
python notebooks/08_ra_soat_mo_hinh.py
python notebooks/09_kiem_thu_mo_hinh.py
```

- Lệnh `.venv\Scripts\python.exe -c "import sklearn;print(sklearn.__version__)"` thất bại với “did not find executable” tại Python315 của tài khoản TRUONG GIANG. py -0p chỉ liệt kê Python 3.12. Không sửa môi trường cũ.
- Thử joblib.load với baseline, optimized và model gốc trên Python 3.12 cho TypeError “__cinit__() takes exactly 3 positional arguments (4 given)”. features.pkl đọc được. 08 dùng NumpyUnpickler của joblib 1.5.2 đọc trạng thái để đối chiếu ngoại tuyến, phụ thuộc định dạng nội bộ. Chỉ dùng với bản lưu tin cậy của nhóm. Không dùng bộ đọc này khi tích hợp.
- Đã chạy python notebooks/01_khao_sat_du_lieu.py và chạy lần lượt 01–07 bằng Python trong thư mục tạm với MPLBACKEND=Agg. Tất cả hoàn thành, sinh đủ CSV, hai cây và hình. Bước 00 chỉ đọc mã, không tải lại dữ liệu.
- Khi phát triển 08, kiểm tra split_kind ban đầu tính cả lá có mã −1, sau đó xuất JSON lỗi int64. Đã giới hạn kiểm tra cho nút chia và chuyển số đếm về int. Chạy lại 08 thành công, xác nhận SHA-256 của bản huấn luyện lại trùng lần lưu trước. Không phát hiện lỗi import, cú pháp hay đường dẫn trong 01–09 ở môi trường thử.
- 09 chạy độc lập, kiểm tra get_params, feature_names_in_, n_features_in_=6, classes_, độ sâu, số lá, hash và ma trận đúng [[159,48],[48,45]]. Cả tám ca lỗi đều bị hàm validate chặn.

| Đầu vào theo thứ tự mục X | Hành vi predict trực tiếp |
|---|---|
| [1,0,1,0,0,0], [4,15,5,100,100,100], [2,3,2,85,90,80] | Lần lượt 0, 1, 0 |
| Đảo thứ tự, thiếu hoặc thừa cột | ValueError tên cột |
| SkillScore bằng abc hoặc không có hàng | ValueError chuyển kiểu hoặc số mẫu |
| SkillScore bằng 101 hoặc NaN | Vẫn trả 0, 1, 0 cho ba dòng đã thay trường |
| ExperienceYears bằng 1,5 | Vẫn trả 0, 0, 0 |

## XII. Hạn chế và rủi ro

Dữ liệu mô phỏng nhỏ, mất cân bằng, thiếu ngành nghề và mã nhận dạng để kiểm tra cùng người qua nhiều hồ sơ. Không thấy nhãn lẫn vào X hoặc Test tham gia fit trong các script đã đọc. Các bước 04–06 đều xem Test, vì vậy 300 mẫu này không còn là một lần đánh giá hoàn toàn độc lập. CV dùng để chọn cấu hình cũng có thể lạc quan vì thử nhiều phương án. Muốn ước lượng độc lập hơn cần đánh giá trên dữ liệu mới hoặc dùng CV lồng nhau.

Chưa chứng minh tính công bằng giữa các nhóm. Loại Age và Gender vẫn để lại nguy cơ thiên lệch gián tiếp qua học vấn và điểm chủ quan. Điểm phỏng vấn chỉ có sau phỏng vấn, nên không thể dùng ở bước lọc CV ban đầu. Không suy rộng sang doanh nghiệp, vị trí, ngành khác hoặc dùng để ra quyết định với người thật.

## XIII. Kết luận và hướng đi tiếp theo

**CONDITIONAL READY.** Có thể bắt đầu thiết kế website minh họa sau đợt rà soát. Trước khi kết nối, dùng đúng bản sk172 cùng môi trường đã kiểm thử, chạy 09 trên máy đích, kiểm tra đầu vào trước predict và giữ mã học vấn dạng số cho tới khi xác nhận được bảng mã. Hiển thị rõ đây là kết quả mô phỏng và tách khỏi trạng thái xét duyệt của HR. Thống nhất bộ file cần chia sẻ với nhóm vì HEAD đang thiếu dữ liệu và mã hiện hành. Đợt này dừng ở mô hình, chưa triển khai Flask, giao diện, đăng nhập hoặc SQLite.

