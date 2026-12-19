# Bàn giao AI sau hợp nhất V1 và V2

## Cấu trúc và thay đổi

Trước hợp nhất, notebooks chứa 00–12 và v2_common.py, models có năm pickle, reports có hai bộ bằng chứng, README rỗng và chưa có .gitignore. Sau hợp nhất giữ các thư mục, thêm đầu vào dự đoán chung và một bộ đặc tả tích hợp.

- Tạo .gitignore, ai_model.py, [models/model_metadata.json](../models/model_metadata.json), [báo cáo tổng hợp](BAO_CAO_TONG_HOP_MO_HINH_AI.md) và báo cáo bàn giao này.
- Sửa [README.md](../README.md), [requirements.txt](../requirements.txt) và notebooks/09_kiem_thu_mo_hinh.py để dùng chung validate với ai_model.py. Script 12 vẫn dùng kiểm tra này qua 09. v2_common.py tiếp tục quản lý cấu hình nghiên cứu. Giữ đường dẫn và seed lịch sử để bảo toàn khả năng đối chiếu. Kiểm tra tĩnh không phát hiện import thừa trong 00–12 và v2_common.
- Không di chuyển hay xóa file. Quét trong dự án, bỏ qua .git, .venv, symlink và junction. Không có cache hoặc file tạm cần dọn. **0 file, 0 byte giải phóng**.

## Mô hình và môi trường

**KEEP V1**. Dùng models/decision_tree_entropy_sk172.pkl qua ai_model.py. decision_tree_baseline.pkl và decision_tree_optimized.pkl là đối chiếu V1 cũ của 04–08. decision_tree_model.pkl và features.pkl thuộc pipeline năm trường cũ. Không có pickle FS08 riêng. Không dùng các bản cũ cho demo.

Python 3.12.10, scikit-learn 1.7.2, joblib 1.5.2, pandas 2.3.3, NumPy 2.2.6, SciPy 1.16.3, Matplotlib 3.11.2. kagglehub dùng riêng cho 00, đã khai báo nhưng chưa cài và chưa chốt phiên bản. Không tải lại CSV, cài thư viện hoặc sửa môi trường. Dùng Python đã kiểm thử thay cho .venv cũ trỏ tới máy khác.

## Kiểm tra và việc còn lại

- Kiểm tra cú pháp, đường dẫn, liên kết nội bộ, metadata và SHA-256 mô hình cùng dữ liệu. 09 và 12 đạt, gồm 20 ca sai, 1.200 dòng ngoài fold, 15 ma trận. Hàm mới khớp cả 1.500 dự đoán V1. Không chạy lại Grid Search hoặc Nested CV.
- Git còn thay đổi và file chưa theo dõi từ trước. **Cảnh báo GitHub** — data/raw/resume_posting_pairs.csv đã vắng trong thư mục làm việc nhưng HEAD và index còn blob 226.745.906 byte (216,24 MiB). .gitignore không xử lý lịch sử này. Nếu đẩy các commit đó lên GitHub, cần xử lý riêng file lớn trước. Không chỉnh index, viết lại lịch sử, commit hoặc push.
- Chưa xác minh tên các mã học vấn. Dùng mã gốc, chạy 09 và 12 trên máy đích, kiểm tra đầu vào và ghi rõ phạm vi mô phỏng. Chưa xây dựng web.

**CONDITIONAL READY**
