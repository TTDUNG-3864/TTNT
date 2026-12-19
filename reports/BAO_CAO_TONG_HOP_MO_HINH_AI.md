# Dự đoán quyết định tuyển dụng bằng cây quyết định

**KEEP V1 · CONDITIONAL READY** cho demo học thuật. V1 nhận diện Hired ổn định hơn quy trình chọn V2. Toàn bộ số liệu dưới đây kế thừa [nghiên cứu V1](BAO_CAO_RA_SOAT_VA_CHOT_MO_HINH.md) và [nghiên cứu V2](v2/BAO_CAO_NANG_CAP_MO_HINH_V2.md).

## I. Giới thiệu đề tài và phạm vi nghiên cứu

Đề tài minh họa cách DecisionTreeClassifier học các quy tắc phân loại nhị phân từ hồ sơ mô phỏng. Mục tiêu là giải thích quyết định của cây và đo khả năng nhận ra lớp Hired. Người dùng dự kiến là HR trong môi trường học tập.

## II. Bộ dữ liệu và các thuộc tính

Predicting Hiring Decisions in Recruitment Data trên Kaggle gồm 1.500 dòng, 11 cột, không phát hiện thiếu hoặc trùng toàn dòng. HiringDecision có 1.035 nhãn 0 và 465 nhãn 1. Từ 10 trường mô tả, nhóm giữ sáu trường tại mục XV. Tuổi, giới và khoảng cách không dùng để dự đoán. Chiến lược tuyển chỉ dành cho đối chứng.

## III. Khảo sát và phân tích dữ liệu chuyên sâu

Trên Train, trung vị điểm phỏng vấn của lớp 0 và 1 lần lượt là 49 và 65, điểm kỹ năng là 46 và 64. Phân bố vẫn chồng lấn tương ứng 83,1% và 80,6% theo các khoảng khảo sát. Tương quan Pearson giữa kỹ năng và nhãn là 0,195. Không diễn giải mã học vấn như đại lượng liên tục.

MI giữa RecruitmentStrategy và nhãn đạt 0,1569 nat. Tỷ lệ Hired trên Train theo ba mã lần lượt 71,79%, 13,87% và 14,85%. [Bảng liên hệ](v2/association.csv) và [tỷ lệ từng nhóm](v2/label_rates.csv) cho thấy bối cảnh tuyển có tín hiệu mạnh. Chưa xác định được quy tắc sinh nhãn.

## IV. Tiền xử lý và chia dữ liệu

Chọn nguyên giá trị sáu cột, không chuẩn hóa hay sinh thêm mẫu. Chia phân tầng theo nhãn với test_size=0,2 và random_state=42. Train có 828 âm và 372 dương, Test có 207 âm và 93 dương. V2 giữ nguyên chỉ số và đối chiếu từng dòng với bốn CSV của V1.

## V. Cơ sở và phương pháp xây dựng Decision Tree

Mỗi nút chọn cột và ngưỡng làm giảm độ hỗn tạp có trọng số nhiều nhất. Gini đo mức phân tán xác suất lớp, Entropy đo độ bất định. Cây đi theo nhánh ≤ hoặc > đến lá và dự đoán lớp có trọng số lớn nhất. Cây cuối tách tại EducationLevel ≤ 2,5 ở gốc. Đây là quy tắc học được trên mã số.

## VI. Xây dựng mô hình Baseline

Cây Entropy không giới hạn độ sâu đạt 21 tầng sâu, 269 lá, F1 Train 1,0000 và F1 Test 0,4778. Chênh lệch lớn gợi ý quá khớp. Dummy luôn dự đoán 0 đạt Accuracy Test 69% nhưng bỏ sót cả 93 mẫu Hired, nên dùng F1 lớp 1 làm tiêu chí chính.

## VII. Tối ưu mô hình và so sánh Gini, Entropy

V1 thử 240 cấu hình trên 5 fold Train thông thường. Bảng này chỉ trình bày điểm CV chọn tham số, không phải Test hay đánh giá lồng nhau.

| Tiêu chí | F1 CV trung bình ± SD | Sâu / lá sau fit toàn Train |
|---|---:|---:|
|Gini|0,5122 ± 0,0338|22 / 168|
|Entropy|0,5176 ± 0,0334|7 / 72|

Entropy nhỉnh hơn và cây nhỏ hơn. Cấu hình tái lập trên sklearn 1.7.2 cho cùng 1.500 dự đoán với cách duyệt cây Optimized lưu bằng 1.10.0. [Kết quả V1](model_comparison.csv).

## VIII. Nghiên cứu lựa chọn đặc trưng

Trong [ablation cố định](v2/feature_selection.csv), bỏ InterviewScore làm F1 giảm từ 0,5176 xuống 0,4739. Xáo trộn cột trên validation làm giảm trung bình 0,0591. PreviousCompanies có tầm quan trọng thấp nhưng bỏ cột còn 0,4977. Bỏ SkillScore vẫn đạt 0,5171, song recall giảm từ 0,6077 xuống 0,5429. Giữ cả sáu cột để hạn chế bỏ sót.

## IX. Nghiên cứu Feature Engineering

[Hai cách biến đổi](v2/feature_engineering.csv) đều học trong từng fold. One-hot học vấn đạt F1 0,4800. Chia ba điểm theo năm nhóm phân vị đạt 0,5092. Cả hai thấp hơn 0,5176 của mã gốc. Không cần bộ biến đổi khi tích hợp.

## X. Cost Complexity Pruning và Learning Curve

V2 so bảy mức alpha ở hai chế độ cắt sau và kết hợp giới hạn trước. Với alpha 0,006, cây kết hợp còn trung bình 25,6 lá, F1 0,5188 nhưng SD 0,0611 cao hơn 0,0334 của V1. Không chọn lại theo quan sát này.

Trên [đường học ba fold](v2/figures/learning_curve.png), tăng 160 lên 800 mẫu giúp chênh F1 Train và validation của V1 giảm từ 0,2832 xuống 0,2128. Post7 giảm từ 0,5408 xuống 0,0469. Cắt tỉa giảm quá khớp nhưng chưa chứng minh tổng quát hóa tốt hơn. [Kết quả cắt tỉa](v2/pruning_results.csv).

## XI. Phương pháp đánh giá và Nested Cross Validation

V2 dùng 5 fold ngoài, 3 fold trong phân tầng, shuffle và seed 42. Vòng trong chọn từ 27 ứng viên trên 960 mẫu của từng vòng ngoài. Vòng ngoài chấm 240 mẫu còn lại, đồng thời fit lại cấu hình V1 cố định trên cùng phần huấn luyện. FS08 chứa chiến lược tuyển không tham gia chọn. Cả nghiên cứu V2 trước đây dùng 656 lượt fit. [Từng fold](v2/nested_cv_results.csv).

## XII. Phân tích lỗi và giới hạn dữ liệu

Trên 1.200 dự đoán ngoài fold, V1 có 276 FP và 146 FN. V2 có 215 FP và 179 FN. V2 giảm 61 lần báo Hired sai nhưng bỏ sót thêm 33 Hired. Trong 146 FN của V1 có 120 mẫu thuộc chiến lược 1. Tỷ lệ khác nhãn với mẫu gần nhất là 33,25% theo sáu trường và 14,5% nếu xét thêm chiến lược. Không thể quy tất cả lỗi cho nhiễu nhãn. [Lỗi từng mẫu](v2/error_analysis.csv).

## XIII. So sánh kết quả V1 và V2

**Trung bình năm fold ngoài**. BA là trung bình recall hai lớp. V2 là quy trình chọn cấu hình trong từng fold.

| Phương án | Accuracy | Precision | Recall | F1 Hired ± SD | BA |
|---|---:|---:|---:|---:|---:|
|V1 cố định|0,6483|0,4526|0,6077|0,5176 ± 0,0334|0,6372|
|V2|0,6717|0,4826|0,5190|0,4979 ± 0,0519|0,6296|
|FS08 đối chứng|0,8892|0,8002|0,8574|0,8271 ± 0,0281|0,8804|

**Test lịch sử 300 mẫu sau khóa cấu hình**. Post7 là ứng viên chọn trên toàn Train, sâu 3 và 6 lá.

| Cây | Accuracy | Precision | Recall | F1 Hired | BA | TN / FP / FN / TP |
|---|---:|---:|---:|---:|---:|---|
|V1|0,6800|0,4839|0,4839|0,4839|0,6260|159 / 48 / 48 / 45|
|Post7|0,6967|0,5122|0,4516|0,4800|0,6292|167 / 40 / 51 / 42|

[CSV so sánh](v2/model_comparison_v1_v2.csv). Test đã được xem trong V1, chỉ dùng tham khảo.

## XIV. Lựa chọn mô hình chính thức

**KEEP V1.** V2 cho thấy có thể đơn giản hóa cây và giúp giải thích giới hạn của sáu trường. Tuy nhiên F1 ngoài fold giảm 1,97 điểm phần trăm, thấp hơn ở 4/5 fold và biến động mạnh hơn. Không lấy điểm của đối chứng làm hiệu suất demo. Không ghép mô hình.

## XV. Đặc tả kỹ thuật phục vụ tích hợp

[Metadata chính thức](../models/model_metadata.json) trỏ tới models/decision_tree_entropy_sk172.pkl. Entropy, best, max_depth 7, min_samples_split 2, min_samples_leaf 5, balanced, seed 42, ccp_alpha 0.

DataFrame int64 đúng thứ tự EducationLevel (1–4), ExperienceYears (0–15), PreviousCompanies (1–5), InterviewScore, SkillScore, PersonalityScore (ba điểm 0–100). Miền quan sát gồm hai đầu. Không gán tên bằng cấp khi chưa có bảng mã. Đầu ra 0 Not Hired hoặc 1 Hired. [Hàm dùng chung](../ai_model.py) kiểm tra phiên bản, checksum và dữ liệu đầu vào.

## XVI. Kiểm thử và khả năng tái lập

Dùng Python 3.12.10 và [requirements.txt](../requirements.txt). Chạy 09 và 12 với tùy chọn -B theo [README](../README.md). Kiểm tra lại hai SHA-256, 20 ca đầu vào sai, 15 ma trận ngoài fold và 1.500 dự đoán. Không huấn luyện mới. Metadata lịch sử trong reports và reports/v2 phục vụ đối chiếu.

## XVII. Hạn chế và phạm vi sử dụng

Dữ liệu mô phỏng nhỏ, thiếu ngành nghề và có thể chứa thiên lệch gián tiếp. V1 đã được tối ưu trên cùng Train nên so sánh có thể thuận lợi cho V1. Năm fold không chứng minh ý nghĩa thống kê. Không sử dụng cho tuyển dụng thật.

## XVIII. Kết luận và định hướng xây dựng website

**CONDITIONAL READY** cho demo. Trước khi kết nối, xác nhận môi trường trên máy đích và chạy kiểm thử nhanh. Giai đoạn kế tiếp dự kiến có Flask cho HR, kiểm tra đầu vào và SQLite lưu nhãn mô phỏng tách biệt với xét duyệt. Chưa triển khai website.
