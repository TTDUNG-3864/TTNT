# DecisionTree_Recruitment | Báo cáo nâng cấp AI V2

**18/12/2026 · KEEP V1 · CONDITIONAL READY cho demo học thuật**

## I. Tóm tắt điều hành

Giữ cây Entropy V1 và sáu trường hiện có. Trên 1.200 dự đoán ngoài fold, quy trình V2 giảm 61 dương tính giả nhưng bỏ sót thêm 33 mẫu Hired. Accuracy tăng 2,33 điểm phần trăm, trong khi F1 Hired giảm 1,97 điểm và dao động giữa các fold tăng. Cây V2 khóa trên toàn Train chỉ có 6 lá, rất dễ trình bày, song quy trình lựa chọn không nhất quán qua các fold.

Phát hiện quan trọng nhất là sự liên hệ giữa chiến lược tuyển và nhãn mô phỏng. Thêm mã chiến lược vào cây đối chứng đưa F1 từ 0,5176 lên 0,8271. Đây là thông tin về bối cảnh tuyển, không đo năng lực cá nhân. Mã này chỉ xuất hiện trong đối chứng.

## II. Mục tiêu và phạm vi nâng cấp

Thử giảm quá khớp và kiểm tra giá trị của từng đầu vào bằng DecisionTreeClassifier. Dùng nguyên 1.500 dòng, 11 cột của recruitment_data.csv, gồm 1.035 nhãn 0 và 465 nhãn 1. Đối chiếu SHA-256 với [metadata V1](../model_metadata.json), khôi phục chỉ số bằng phép chia phân tầng 80/20 seed 42 và so chính xác cả bốn CSV X/y. Train có 828/372, Test có 207/93 mẫu theo thứ tự 0/1. Không thêm, loại hay đổi nhãn mẫu. Không chạy lại 00–09 hoặc thay thư viện.

Các mục III–VIII mô tả trên Train hoặc so sánh cấu hình định sẵn. Chỉ mục IX–XI đánh giá quy trình lựa chọn. Ngoại lệ là tỷ lệ chiến lược toàn bộ dữ liệu được kiểm lại sau khi khóa mô hình. Không dùng bảng mô tả hay điểm ngoài fold để sửa danh sách ứng viên.

## III. Phân tích dữ liệu chuyên sâu

| Thuộc tính | Trung vị 0 / 1 | Khoảng tứ phân vị 0 / 1 | Pearson / Spearman với nhãn | Chồng lấn |
|---|---:|---|---:|---:|
| ExperienceYears |7 / 9|3–11 / 6–12|0,133 / 0,132|86,8%|
| PreviousCompanies |3 / 3|2–4 / 2–4|0,054 / 0,054|93,5%|
| InterviewScore |49 / 65|24–70 / 32,75–83|0,160 / 0,166|83,1%|
| SkillScore |46 / 64|22–74 / 40–82|0,195 / 0,194|80,6%|
| PersonalityScore |45 / 64,5|21–69,25 / 30,75–84|0,189 / 0,188|77,1%|

Chồng lấn là tổng phần nhỏ hơn của hai tần suất chuẩn hóa theo lớp tại từng khoảng trong [bảng tỷ lệ](label_rates.csv). Chỉ số phụ thuộc cách chia khoảng. EducationLevel chồng lấn 75,0%. Không tính tương quan số cho mã học vấn, giới hay chiến lược. Giữa các biến số, trị tuyệt đối tương quan lớn nhất chỉ 0,0462 nếu làm tròn lên. Chưa thấy dư thừa tuyến tính rõ ràng. Age và khoảng cách có tương quan Pearson với nhãn lần lượt 0,005 và −0,040. MI của Gender chỉ 0,00019 nat.

![Tỷ lệ Hired theo mã và khoảng điểm trên Train](figures/ty_le_nhan.png)

- Tỷ lệ Hired theo mã học vấn 1–4 là 22,6%, 23,8%, 44,0%, 61,1%. Với 8–11 và 12–15 năm kinh nghiệm, tỷ lệ gần như đi ngang ở 36,1% và 36,7%.
- InterviewScore từ 61–80 lên 81–100 đi kèm tỷ lệ tăng từ 29,2% lên 49,8%. PersonalityScore từ 41–60 lên 61–80 tăng từ 23,2% lên 45,5%. Xu hướng có dạng bậc và không luôn tăng. Các mốc mô tả này không phải ngưỡng quyết định.
- Khi phỏng vấn 0–20, tỷ lệ Hired là 4/49 với kỹ năng 0–20 và 15/42 với kỹ năng 61–80. Khi phỏng vấn 81–100, hai tỷ lệ là 20/50 và 35/54. Các ô nhỏ, chưa đủ kết luận về tương tác nhân quả.
- Khoảng cách giữa hai mẫu là trung bình sáu thành phần. Mã học vấn tính khác/giống bằng 1/0, năm kinh nghiệm, số công ty và điểm chia chênh lệch tuyệt đối cho 15, 4 và 100. Bỏ chính mẫu đang xét. Với hàng xóm gần nhất, 399/1.200 mẫu khác nhãn (33,25%). Trung vị khoảng cách 0,0628. Đây là lượt so sánh có hướng, không phải số cặp duy nhất.
- Ví dụ hai chỉ số gốc 227 và 1431, tính từ 0, đều có mã học vấn 2, kinh nghiệm 9 năm, 4 công ty và chiến lược 2. Ba điểm lần lượt (30,70,50) và (29,71,47) nhưng nhãn là 0 và 1. Có thể do ngưỡng, biến ẩn hoặc ngẫu nhiên. Không đủ bằng chứng xác định nhãn sai.

Xem [thống kê theo lớp](data_analysis.csv), [tương quan](correlations.csv), [tương tác](interactions.csv) và [hàng xóm](neighbors.csv).

## IV. Phân tích RecruitmentStrategy

| Mã | Train 0 / 1 | Hired trên Train | Hired toàn bộ, kiểm lại V1 |
|---|---:|---:|---:|
|1|99 / 252|71,79%|71,69%|
|2|534 / 86|13,87%|13,64%|
|3|195 / 34|14,85%|14,39%|

MI thực nghiệm của chiến lược với nhãn là 0,1569 nat, khoảng 25,3% entropy biên của nhãn (0,6191 nat). Không cộng các MI riêng để ước lượng thông tin chung. Ngay trong nhóm học vấn mã 2, tỷ lệ Hired theo ba chiến lược là 64,0%, 7,8% và 7,4%. Khi hai hàng xóm theo sáu trường có cùng chiến lược, 11,9% khác nhãn, so với 45,8% nếu khác chiến lược. Thêm một thành phần khoảng cách giống/khác chiến lược và tìm lại hàng xóm làm tỷ lệ khác nhãn còn 14,5%.

**Đối chứng FS08** dùng cùng cấu hình V1, thứ tự sáu trường cũ rồi thêm mã chiến lược gốc. Accuracy 0,8892, BA 0,8804, F1 0,8271 ± 0,0281, hơn V1 30,95 điểm F1. Có thể nhãn phụ thuộc mạnh vào chính sách hoặc quy tắc mô phỏng. Chưa có mã tạo dữ liệu để kết luận nguồn gốc hoặc xác định rò rỉ nhãn. FS08 không vào vòng chọn. Age, Gender và DistanceFromCompany cũng không vào cây.

## V. Feature Selection

Mỗi dòng dùng nguyên tham số V1 trên năm fold ngoài. MDI là tỷ lệ giảm độ hỗn tạp trên cây V1. Perm là mức giảm F1 trung bình khi xáo trộn cột trên validation, tám lần mỗi fold. MI tính bằng nat trên Train, trừ trung bình 50 lần hoán vị nhãn để đối chiếu thiên lệch do nhiều mức điểm. Đây là ước lượng mô tả. Khoảng cách đến công ty được chia khoảng khi tính MI, các cột khác dùng mức gốc.

| Mã | Cột bỏ | MDI | Perm | MI trừ nền | F1 ± SD | BA | Recall |
|---|---|---:|---:|---:|---:|---:|---:|
| FS01 | Giữ cả sáu |—|—|—|0,5176 ± 0,0334|0,6372|0,6077|
| FS02 | PreviousCompanies |0,0390|0,0103|0,0007|0,4977 ± 0,0520|0,6273|0,5649|
| FS03 | PersonalityScore |0,1924|0,0588|0,0299|0,4828 ± 0,0504|0,6117|0,5593|
| FS04 | EducationLevel |0,1262|0,0429|0,0335|0,4976 ± 0,0280|0,6160|0,6101|
| FS05 | ExperienceYears |0,1696|0,0266|0,0137|0,5024 ± 0,0490|0,6261|0,5723|
| FS06 | InterviewScore |0,2258|0,0591|0,0314|0,4739 ± 0,0663|0,6005|0,5778|
| FS07 | SkillScore |0,2470|0,0449|0,0172|0,5171 ± 0,0307|0,6459|0,5429|

PreviousCompanies yếu theo cả ba cách đo nhưng bỏ đi giảm 1,99 điểm F1. InterviewScore và PersonalityScore quan trọng cả khi xáo trộn lẫn khi bỏ cột. SkillScore đứng đầu MDI nhưng khi huấn luyện lại không có cột này, cây có thể dùng ngưỡng khác. FS07 là phương án rút gọn đáng chú ý, đổi lại recall giảm 6,48 điểm. Không lấy kết quả này để chọn lại sau khi xem fold ngoài. Khi chọn trên ba fold toàn Train, nhóm FS chọn FS03. Quy trình chọn FS đạt 0,4795 ở vòng ngoài, chưa có căn cứ bỏ cột.

[Đối chiếu từng bộ](feature_selection.csv) · [Tầm quan trọng từng fold](importance_folds.csv) · [MI, nền hoán vị và chồng lấn](association.csv)

## VI. Feature Engineering

| Biểu diễn | F1 ± SD | BA | Lá trung bình | Chênh F1 Train và validation |
|---|---:|---:|---:|---:|
| Mã số gốc |0,5176 ± 0,0334|0,6372|66,2|0,1845|
| OneHot học vấn |0,4800 ± 0,0711|0,6136|53,6|0,2091|
| Bins cho ba điểm |0,5092 ± 0,0312|0,6291|71,6|0,1622|

OneHot tách riêng mã, loại giả định các mã liên tiếp phải cùng nhánh. Bins dùng năm nhóm phân vị cho mỗi điểm để giảm số ngưỡng dễ khớp nhiễu. Pipeline học mã hoặc biên trên phần huấn luyện từng fold. Không tạo điểm tổng hợp. Cây tự biểu diễn tương tác qua các tầng. Quy trình chọn giữa hai cách đạt F1 0,5037. Giữ mã số gốc, chưa có từ điển xác nhận tên và thứ tự bằng cấp. [Chi tiết](feature_engineering.csv).

## VII. Nâng cấp thuật toán Decision Tree

So sánh cây giới hạn trước V1 với Post (sâu không giới hạn, lá tối thiểu 1, sau đó cắt theo chi phí độ phức tạp) và Both (giữ giới hạn V1 rồi cắt). Cố định bảy alpha từ đầu nên không cần suy ra đường cắt tỉa từ dữ liệu. Giữ Entropy, balanced, splitter best, split tối thiểu 2 và seed 42.

| Alpha | Post F1 | Post số lá | Post chênh F1 | Both F1 | Both số lá | Both chênh F1 |
|---|---:|---:|---:|---:|---:|---:|
|0,001|0,4647|212,4|0,5353|0,5131|61,6|0,1887|
|0,0025|0,4760|180,8|0,4825|0,5097|57,0|0,1873|
|0,004|0,4980|89,8|0,2963|0,5039|43,6|0,1728|
|0,006|0,5065|31,4|0,1392|0,5188|25,6|0,1006|
|0,008|0,5073|16,8|0,0823|0,5048|16,2|0,0810|
|0,012|0,5061|9,2|0,0641|0,5061|9,2|0,0641|
|0,016|0,5041|6,2|0,0561|0,5041|6,2|0,0561|

Cắt mạnh giảm chênh lệch Train và validation, nhưng F1 không tăng đều. Both4 đạt 0,5188, hơn V1 0,12 điểm phần trăm, SD 0,0611 gần gấp đôi V1. Đây là quan sát sau đánh giá, không dùng đổi cấu hình. Thử riêng sâu 5, lá tối thiểu 10, Gini và sâu 6 kèm lá 8 lần lượt đạt 0,4866, 0,4932, 0,5080 và 0,4963. [Độ sâu, BA, độ phân tán và các cấu hình](pruning_results.csv).

## VIII. Learning Curve và Overfitting

![Đường học cho V1 và cấu hình V2 được khóa trên Train](figures/learning_curve.png)

Mỗi mức dùng ba fold phân tầng, validation 400 mẫu, lấy phần Train phân tầng cùng seed. Tái sử dụng mức 800 từ vòng chọn toàn Train. V1 tăng từ 160 đến 800 mẫu làm chênh lệch F1 giảm 0,2832 xuống 0,2128 nhưng F1 validation dao động 0,4785–0,5085. Vẫn có quá khớp. Post7 giảm chênh từ 0,5408 xuống 0,0469, F1 validation tăng từ 0,4273 lên 0,5215, có một lần giảm ở 480. Cây nhỏ hạn chế quá khớp nhưng có thể bỏ qua một số tương tác. Không thể suy ra trần hiệu suất hay kết luận chắc chắn thiếu khớp. Đây là [đường học mô tả](learning_curve.csv) cho ứng viên được chọn trên chính Train.

## IX. Nested Cross Validation

Dùng StratifiedKFold, shuffle=True, seed 42. Năm vòng ngoài chia 960/240. Trong mỗi phần 960, ba fold chia 640/320 để chọn giữa 27 ứng viên cố định (7 FS, 2 FE, 14 cắt tỉa, 4 biến thể). FS08 và Dummy chỉ làm đối chứng. Với từng nhóm hoặc toàn bộ danh sách, lấy ứng viên cách F1 trung bình tốt nhất tối đa 0,005, ưu tiên ít lá, ít trường, không cần biến đổi, BA cao, SD thấp rồi F1 cao. Ngưỡng này là quy ước ưu tiên đơn giản, không phải kiểm định thống kê.

Chỉ dùng điểm trong để chọn. Cùng một lần fit ở vòng ngoài được dùng cho bảng cấu hình cố định và quy trình đã chọn. V1 được fit lại trên đúng 960 dòng tương ứng. SD dùng mẫu số 5. Điểm outer đánh giá quy trình, không đồng nhất với điểm của một cây duy nhất.

| Fold | Ứng viên V2 | F1 V1 | F1 V2 | BA V1 | BA V2 | Lá V1 / V2 |
|---|---|---:|---:|---:|---:|---:|
|1|Leaf10|0,5556|0,5342|0,6727|0,6630|73 / 56|
|2|FS03|0,4881|0,3977|0,6158|0,5388|63 / 68|
|3|Both6|0,5525|0,5390|0,6662|0,6694|65 / 11|
|4|Bins|0,4725|0,5185|0,5948|0,6452|67 / 68|
|5|FS03|0,5193|0,5000|0,6368|0,6317|63 / 62|
|Trung bình ± SD| |0,5176 ± 0,0334|0,4979 ± 0,0519|0,6372 ± 0,0295|0,6296 ± 0,0473|66,2 / 53,0|

Áp dụng lại cùng quy tắc ba fold trên toàn Train trước khi chấm Test. Các nhóm FS, FE và cắt tỉa chọn FS03, OneHot và Post7. Toàn bộ chọn Post7, hòa Both7 ở F1 0,5215 và 6,67 lá trung bình. Chọn theo thứ tự cố định. Tất cả dùng sáu trường trừ các biến thể bỏ cột.

**Ngân sách thực tế 656 lượt fit** gồm 27 × 3 × 6 = 486 vòng trong kể cả khóa toàn Train, 29 × 5 = 145 vòng ngoài, 24 cho đường học và 1 huấn luyện Post7 cuối. Không tính các lần predict, hoán vị hoặc tải mô hình là fit.

[Điểm trong](inner_selection.csv) · [Điểm ngoài](nested_cv_results.csv) · [Từng ứng viên cố định](candidate_folds.csv)

## X. Error Analysis

Phân tích [1.200 dự đoán ngoài fold](error_analysis.csv), mỗi mẫu đúng một lần. FP là dự đoán Hired sai, FN là bỏ sót Hired. Cột row là chỉ số gốc từ 0. Hai điều kiện đầu của cây được lưu để kiểm tra nhánh, không phải toàn bộ đường đi.

- V2 sửa 188 lỗi của V1 (149 FP, 39 FN) và tạo 160 lỗi mới (88 FP, 72 FN). Có 618 mẫu cả hai đúng, 234 mẫu cả hai sai. Giảm tổng số lỗi nhưng dịch về bỏ sót Hired.
- Nhánh EducationLevel ≤ 2,5 và SkillScore > 44,5 xuất hiện trên 206 mẫu ngoài fold. V1 có 54 FP và 27 FN, V2 có 31 FP và 40 FN. Các fold có thể dùng ngưỡng khác nên chỉ gộp khi hai điều kiện trùng nhau.
- Với phỏng vấn 0–40, V1 bỏ sót 57/114 và V2 bỏ sót 64/114 mẫu Hired. Với 81–100, số tương ứng là 27/115 và 33/115. Trong vùng có 2–3 Hired trên 5 hàng xóm, V1 sai 198/431 và V2 sai 178/431. Phân tích hàng xóm dùng toàn Train sau dự đoán, không đưa vào mô hình.
- Trong 146 FN của V1, 120 thuộc chiến lược 1. V2 có 141/179 FN thuộc mã này. Đối chứng dự đoán đúng 116 FN của V1 và 145 FN của V2. Điều này củng cố giả thuyết thiếu biến bối cảnh nhưng chưa giải thích hết sai số.

## XI. So sánh V1 và V2

Chỉ số trung bình theo fold, P/R/F1 tính trên lớp 1. BA là trung bình recall hai lớp. Macro F1 cho hai lớp trọng số bằng nhau. Ma trận là tổng theo thứ tự TN/FP/FN/TP. Dummy có precision quy ước 0.

| Quy trình | Accuracy | P | R | F1 ± SD | BA | Macro F1 | Sâu / lá | Ma trận |
|---|---:|---:|---:|---:|---:|---:|---|---|
|Dummy|0,6900|0|0|0 ± 0|0,5000|0,4083|—|828/0/372/0|
|V1|0,6483|0,4526|0,6077|0,5176 ± 0,0334|0,6372|0,6202|7 / 66,2|552/276/146/226|
|Chọn FS|0,6492|0,4504|0,5188|0,4795 ± 0,0409|0,6132|0,6068|7 / 63,6|586/242/179/193|
|Chọn FE|0,6733|0,4797|0,5380|0,5037 ± 0,0592|0,6362|0,6294|7 / 56,6|608/220/172/200|
|Chọn cắt tỉa|0,6542|0,4648|0,5918|0,5057 ± 0,0745|0,6371|0,6159|6,2 / 22,6|565/263/152/220|
|V2 toàn quy trình|0,6717|0,4826|0,5190|0,4979 ± 0,0519|0,6296|0,6265|6,4 / 53,0|613/215/179/193|
|Đối chứng riêng FS08|0,8892|0,8002|0,8574|0,8271 ± 0,0281|0,8804|0,8727|7 / 57,4|748/80/53/319|

V2 tăng 3,00 điểm phần trăm precision và 0,64 điểm Macro F1, giảm 8,87 điểm recall và 0,76 điểm BA. Chênh F1 Train và validation giảm từ 0,1845 còn 0,1654. Điểm F1 tăng ở duy nhất fold 4, giảm mạnh nhất ở fold 2 khi chọn bỏ PersonalityScore. Cả hai cây chính có Accuracy ngoài fold thấp hơn Dummy do FP nhiều hơn TP. Dummy bỏ sót toàn bộ Hired.

**Kiểm tra sau khi khóa trên 300 mẫu lịch sử**

| Cây | Accuracy | P | R | F1 | BA | Macro F1 | F1 Train | Sâu / lá | TN/FP/FN/TP |
|---|---:|---:|---:|---:|---:|---:|---:|---|---|
|V1|0,6800|0,4839|0,4839|0,4839|0,6260|0,6260|0,6997|7 / 72|159/48/48/45|
|Post7|0,6967|0,5122|0,4516|0,4800|0,6292|0,6329|0,5799|3 / 6|167/40/51/42|

Post7 tăng Accuracy 1,67 điểm nhưng giảm F1 0,39 điểm và nhận ra ít hơn 3 Hired. Test đã dùng nhiều lần thời V1, không độc lập hoàn toàn. Không điều chỉnh sau khi xem. [CSV tổng hợp, gồm SD các chỉ số](model_comparison_v1_v2.csv).

## XII. Mô hình cuối cùng và đặc tả đầu vào

Dùng **models/decision_tree_entropy_sk172.pkl** đã có. Không lưu thêm pickle V2. [Metadata](model_metadata_v2.json) ghi selected là bản demo và locked.V2 là ứng viên nghiên cứu. V1 dùng DecisionTreeClassifier, entropy, best, max_depth=7, min_samples_leaf=5, min_samples_split=2, class_weight=balanced, ccp_alpha=0, random_state=42. Cây bắt đầu bằng EducationLevel ≤ 2,5. Mỗi nút đi theo ngưỡng, lá lấy lớp có tổng trọng số lớn hơn. Không diễn giải tầm quan trọng thành quan hệ nhân quả.

| Thứ tự | Cột int64 | Khoảng demo gồm hai đầu |
|---|---|---|
|1|EducationLevel|1–4, giữ mã gốc|
|2|ExperienceYears|0–15|
|3|PreviousCompanies|1–5|
|4|InterviewScore|0–100|
|5|SkillScore|0–100|
|6|PersonalityScore|0–100|

Không thêm nhãn, không chuẩn hóa. 0 là Not Hired, 1 là Hired theo quy ước dự án. Miền trên lấy từ dữ liệu quan sát. Python 3.12.10, sklearn 1.7.2, joblib 1.5.2, pandas 2.3.3, NumPy 2.2.6, SciPy 1.16.3, Matplotlib 3.11.2. requirements.txt ở gốc dùng phiên bản khác. SHA-256 mô hình và dữ liệu lần lượt là

- `a5ca4e3107223c05f02075975abad4991ece4559195b67cc3076249be191490f`
- `282faa349f5e6a817c347209502be41212d2eb2b4985bfd5c45ce3308221f68a`

Ví dụ chạy từ gốc dự án với pickle tin cậy và dòng đầu CSV Test đã có.

```python
import hashlib, json, runpy
from pathlib import Path
import joblib, pandas as pd

meta = json.loads(Path("reports/v2/model_metadata_v2.json").read_text(encoding="utf8"))
path = Path(meta["path"])
if hashlib.sha256(path.read_bytes()).hexdigest() != meta["sha256"]:
    raise ValueError("Sai checksum")
x = pd.read_csv("data/processed/X_test.csv", nrows=1)
runpy.run_path("notebooks/09_kiem_thu_mo_hinh.py")["validate"](x, meta)
print(joblib.load(path).predict(x))
```

Tái lập từ thư mục gốc với [mã dùng chung](../../notebooks/v2_common.py). Chỉ cần lệnh cuối để kiểm thử bản đã chốt.

```powershell
$env:PYTHONUTF8 = "1"
python -B notebooks/10_phan_tich_du_lieu_chuyen_sau.py
python -B notebooks/11_danh_gia_v2.py
python -B notebooks/12_kiem_thu_v2.py
```

Ba script đã chạy thành công. Script 12 xác nhận tên, thứ tự, kiểu, mã, tham số, nhãn, ma trận Test, 1.500 dự đoán nhất quán sau lưu và tải lại trong bộ nhớ. Hàm validate từ 09 chặn đủ 20 ca sai gồm thiếu, thừa, đảo cột, sai kiểu, NaN, rỗng, dưới và trên miền mỗi cột. Đã đối chiếu 1.200 chỉ số ngoài fold và tính lại 15 ma trận, F1 cho V1, V2 và đối chứng. Không có biến đổi bổ sung trong bản được giữ.

## XIII. Hạn chế và kết luận

**KEEP V1.** Quy tắc đặt trước cho phép BA giảm tối đa 0,01 và yêu cầu một trong hai lợi ích. Một là F1 tăng ít nhất 0,01 với SD tăng tối đa 0,015. Hai là F1 giảm tối đa 0,005 kèm giảm ít nhất 25% số lá và giảm chênh F1 ít nhất 0,03. Đây là quy ước nghiên cứu do người thực hiện chọn. V2 không đạt cả hai trên vòng ngoài. Dù Post7 rất gọn, không dùng riêng điểm Test để thay đổi quyết định.

Năm fold chưa đủ để tuyên bố ý nghĩa thống kê. V1 từng được tối ưu trên cùng Train và cùng cách chia năm fold nên có thể được lợi khi so sánh. Nested CV kiểm soát việc chọn V2 trong đợt này, không xóa lịch sử lựa chọn V1. Cần thận trọng với nhiễu, mã học vấn chưa xác minh, biến đại diện gián tiếp và dữ liệu thiếu ngành nghề. Chưa kiểm chứng công bằng hoặc giá trị ngoài bộ mô phỏng.

**CONDITIONAL READY.** Có thể chuyển sang thiết kế demo khi dùng đúng môi trường, chạy script 12 tại máy đích, giữ kiểm tra đầu vào trước predict và chỉ hiện mã học vấn đến khi xác minh. Các điểm phỏng vấn phải có sẵn. Chỉ minh họa dữ liệu mô phỏng, không áp dụng vào tuyển dụng thật. Chưa triển khai web hoặc cơ sở dữ liệu.

