-- ============================================================================
-- DecisionTree_Recruitment — Dữ liệu hạt giống mô phỏng (Giai đoạn 07–10)
-- Tham chiếu hợp đồng: docs/web_design/00_SHARED_CONTRACT.md (§3)
--
-- CẢNH BÁO BẢO MẬT DEMO:
--   Các chuỗi password_hash dưới đây là GIÁ TRỊ GIỮ CHỖ (NON-PRODUCTION DEMO
--   PLACEHOLDER) chỉ dùng để kiểm thử schema/seed cục bộ. Không lưu mật khẩu
--   plaintext trong repository. Ở giai đoạn 11–15 (Flask backend), bắt buộc
--   sinh hash thật qua werkzeug.security.generate_password_hash() bằng CLI hoặc
--   biến môi trường cục bộ.
-- ============================================================================

PRAGMA foreign_keys = ON;

-- Chạy trên schema trống. Khi gặp lỗi, bên gọi phải dừng và ROLLBACK.
BEGIN TRANSACTION;

-- ----------------------------------------------------------------------------
-- 1. Tài khoản demo (2 tài khoản chuẩn: hr_demo, admin_demo)
-- ----------------------------------------------------------------------------
INSERT INTO users (id, username, password_hash, role, is_active, created_at, updated_at)
VALUES
    (
        1,
        'hr_demo',
        'pbkdf2:sha256:600000$demoSaltHr01$NON_PRODUCTION_DEMO_HASH_PLACEHOLDER_FOR_SCHEMA_TEST_ONLY',
        'hr',
        1,
        '2026-12-18T08:00:00Z',
        '2026-12-18T08:00:00Z'
    ),
    (
        2,
        'admin_demo',
        'pbkdf2:sha256:600000$demoSaltAdm2$NON_PRODUCTION_DEMO_HASH_PLACEHOLDER_FOR_SCHEMA_TEST_ONLY',
        'admin',
        1,
        '2026-12-18T08:00:00Z',
        '2026-12-18T08:00:00Z'
    );

-- ----------------------------------------------------------------------------
-- 2. 10 hồ sơ ứng viên mô phỏng chuẩn (UV-0001 .. UV-0010) — Phi PII
-- ----------------------------------------------------------------------------
INSERT INTO candidates (
    id,
    candidate_code,
    display_name,
    education_level,
    experience_years,
    previous_companies,
    interview_score,
    skill_score,
    personality_score,
    review_status,
    notes,
    created_by,
    created_at,
    updated_at
)
VALUES
    (1,  'UV-0001', 'Ứng viên Mô phỏng 01', 1,  0, 1,   0,   0,   0, 'pending_review',  'Hồ sơ biên dưới mô phỏng; chờ HR xem xét.', 1, '2026-12-18T08:05:00Z', '2026-12-18T08:05:00Z'),
    (2,  'UV-0002', 'Ứng viên Mô phỏng 02', 4, 15, 5, 100, 100, 100, 'shortlisted',     'Hồ sơ biên trên mô phỏng; HR đưa vào danh sách sơ tuyển.', 1, '2026-12-18T08:10:00Z', '2026-12-18T08:12:00Z'),
    (3,  'UV-0003', 'Ứng viên Mô phỏng 03', 2,  3, 2,  85,  90,  80, 'reviewed',        'Điểm phỏng vấn/kỹ năng cao nhưng nhãn V1 là Not Hired; HR tự đánh giá độc lập.', 1, '2026-12-18T08:15:00Z', '2026-12-18T08:18:00Z'),
    (4,  'UV-0004', 'Ứng viên Mô phỏng 04', 3,  8, 2,  82,  88,  76, 'pending_review',  'Hồ sơ mô phỏng kinh nghiệm trung-cao; chờ HR rà soát.', 1, '2026-12-18T08:20:00Z', '2026-12-18T08:20:00Z'),
    (5,  'UV-0005', 'Ứng viên Mô phỏng 05', 4, 10, 3,  91,  84,  70, 'shortlisted',     'HR đã xem xét và chọn sơ tuyển trên dữ liệu mô phỏng.', 2, '2026-12-18T08:25:00Z', '2026-12-18T08:27:00Z'),
    (6,  'UV-0006', 'Ứng viên Mô phỏng 06', 1,  2, 4,  45,  50,  40, 'rejected_manual', 'HR đánh giá thủ công không tiếp tục vòng sau.', 1, '2026-12-18T08:30:00Z', '2026-12-18T08:33:00Z'),
    (7,  'UV-0007', 'Ứng viên Mô phỏng 07', 2,  5, 1,  68,  72,  65, 'reviewed',        'Hồ sơ mức trung bình; HR đã ghi nhận nhận xét.', 1, '2026-12-18T08:35:00Z', '2026-12-18T08:36:00Z'),
    (8,  'UV-0008', 'Ứng viên Mô phỏng 08', 3, 12, 3,  75,  92,  85, 'pending_review',  'Kỹ năng chuyên môn cao; chờ HR xác nhận.', 2, '2026-12-18T08:40:00Z', '2026-12-18T08:40:00Z'),
    (9,  'UV-0009', 'Ứng viên Mô phỏng 09', 2,  1, 3,  30,  35,  55, 'rejected_manual', 'HR tự quyết định không tiếp tục.', 1, '2026-12-18T08:45:00Z', '2026-12-18T08:48:00Z'),
    (10, 'UV-0010', 'Ứng viên Mô phỏng 10', 4,  6, 2,  88,  79,  62, 'reviewed',        'HR đã rà soát thông tin mô phỏng.', 2, '2026-12-18T08:50:00Z', '2026-12-18T08:52:00Z');

-- ----------------------------------------------------------------------------
-- 3. 10 bản ghi dự đoán mô phỏng tương ứng (5 Hired, 5 Not Hired)
-- Nhãn đã xác thực trên mô hình V1 đóng băng (decision_tree_entropy_sk172.pkl)
-- ----------------------------------------------------------------------------
INSERT INTO predictions (
    id,
    candidate_id,
    predicted_label,
    label_text,
    model_version,
    model_name,
    model_sha256,
    predicted_by,
    predicted_at
)
VALUES
    (1,  1,  0, 'Not Hired', 'V1', 'decision_tree_entropy_sk172.pkl', 'a5ca4e3107223c05f02075975abad4991ece4559195b67cc3076249be191490f', 1, '2026-12-18T08:05:00Z'),
    (2,  2,  1, 'Hired',     'V1', 'decision_tree_entropy_sk172.pkl', 'a5ca4e3107223c05f02075975abad4991ece4559195b67cc3076249be191490f', 1, '2026-12-18T08:10:00Z'),
    (3,  3,  0, 'Not Hired', 'V1', 'decision_tree_entropy_sk172.pkl', 'a5ca4e3107223c05f02075975abad4991ece4559195b67cc3076249be191490f', 1, '2026-12-18T08:15:00Z'),
    (4,  4,  1, 'Hired',     'V1', 'decision_tree_entropy_sk172.pkl', 'a5ca4e3107223c05f02075975abad4991ece4559195b67cc3076249be191490f', 1, '2026-12-18T08:20:00Z'),
    (5,  5,  1, 'Hired',     'V1', 'decision_tree_entropy_sk172.pkl', 'a5ca4e3107223c05f02075975abad4991ece4559195b67cc3076249be191490f', 2, '2026-12-18T08:25:00Z'),
    (6,  6,  0, 'Not Hired', 'V1', 'decision_tree_entropy_sk172.pkl', 'a5ca4e3107223c05f02075975abad4991ece4559195b67cc3076249be191490f', 1, '2026-12-18T08:30:00Z'),
    (7,  7,  0, 'Not Hired', 'V1', 'decision_tree_entropy_sk172.pkl', 'a5ca4e3107223c05f02075975abad4991ece4559195b67cc3076249be191490f', 1, '2026-12-18T08:35:00Z'),
    (8,  8,  1, 'Hired',     'V1', 'decision_tree_entropy_sk172.pkl', 'a5ca4e3107223c05f02075975abad4991ece4559195b67cc3076249be191490f', 2, '2026-12-18T08:40:00Z'),
    (9,  9,  0, 'Not Hired', 'V1', 'decision_tree_entropy_sk172.pkl', 'a5ca4e3107223c05f02075975abad4991ece4559195b67cc3076249be191490f', 1, '2026-12-18T08:45:00Z'),
    (10, 10, 1, 'Hired',     'V1', 'decision_tree_entropy_sk172.pkl', 'a5ca4e3107223c05f02075975abad4991ece4559195b67cc3076249be191490f', 2, '2026-12-18T08:50:00Z');

COMMIT;
