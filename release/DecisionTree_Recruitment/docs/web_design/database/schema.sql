-- ============================================================================
-- DecisionTree_Recruitment — SQLite Schema (Giai đoạn 07–10)
-- Tham chiếu hợp đồng: docs/web_design/00_SHARED_CONTRACT.md (§1, §3, §4)
-- Lưu ý: KHÔNG lưu dữ liệu cá nhân thật (PII), KHÔNG dùng TRIGGER tự động
--        cập nhật review_status theo AI, KHÔNG lưu confidence_score.
-- ============================================================================

PRAGMA foreign_keys = ON;

-- ----------------------------------------------------------------------------
-- 1. Bảng users: Tài khoản nội bộ demo (HR / Admin)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT    NOT NULL UNIQUE
                          CHECK (length(trim(username)) BETWEEN 3 AND 50),
    password_hash TEXT    NOT NULL
                          CHECK (length(trim(password_hash)) > 0),
    role          TEXT    NOT NULL DEFAULT 'hr'
                          CHECK (role IN ('hr', 'admin')),
    is_active     INTEGER NOT NULL DEFAULT 1
                          CHECK (typeof(is_active) = 'integer' AND is_active IN (0, 1)),
    created_at    TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    updated_at    TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

-- ----------------------------------------------------------------------------
-- 2. Bảng candidates: Hồ sơ ứng viên mô phỏng phi PII & 6 thuộc tính đầu vào V1
-- Thứ tự 6 thuộc tính khớp models/model_metadata.json:
--   1. education_level    -> EducationLevel    (1..4, mã gốc chưa ánh xạ bằng cấp)
--   2. experience_years   -> ExperienceYears   (0..15)
--   3. previous_companies -> PreviousCompanies (1..5)
--   4. interview_score    -> InterviewScore    (0..100)
--   5. skill_score        -> SkillScore        (0..100)
--   6. personality_score  -> PersonalityScore  (0..100)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS candidates (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    candidate_code     TEXT    NOT NULL COLLATE NOCASE UNIQUE
                               CHECK (length(candidate_code) BETWEEN 3 AND 20
                                AND candidate_code NOT GLOB '*[^A-Za-z0-9_-]*'
                                AND instr(candidate_code, char(0)) = 0),
    display_name       TEXT    NOT NULL
                               CHECK (length(trim(display_name)) BETWEEN 2 AND 100),
    education_level    INTEGER NOT NULL
                               CHECK (typeof(education_level) = 'integer' AND education_level BETWEEN 1 AND 4),
    experience_years   INTEGER NOT NULL
                               CHECK (typeof(experience_years) = 'integer' AND experience_years BETWEEN 0 AND 15),
    previous_companies INTEGER NOT NULL
                               CHECK (typeof(previous_companies) = 'integer' AND previous_companies BETWEEN 1 AND 5),
    interview_score    INTEGER NOT NULL
                               CHECK (typeof(interview_score) = 'integer' AND interview_score BETWEEN 0 AND 100),
    skill_score        INTEGER NOT NULL
                               CHECK (typeof(skill_score) = 'integer' AND skill_score BETWEEN 0 AND 100),
    personality_score  INTEGER NOT NULL
                               CHECK (typeof(personality_score) = 'integer' AND personality_score BETWEEN 0 AND 100),
    review_status      TEXT    NOT NULL DEFAULT 'pending_review'
                               CHECK (review_status IN ('pending_review', 'reviewed', 'shortlisted', 'rejected_manual')),
    notes              TEXT    NOT NULL DEFAULT ''
                               CHECK (length(notes) <= 1000),
    created_by         INTEGER REFERENCES users(id) ON DELETE SET NULL,
    created_at         TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    updated_at         TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

-- ----------------------------------------------------------------------------
-- 3. Bảng predictions: Kết quả phân loại mô phỏng học thuật từ mô hình V1
-- UNIQUE giới hạn 0..1 dự đoán. Giao dịch tạo hồ sơ phải ghi đủ cả hai dòng.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS predictions (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    candidate_id    INTEGER NOT NULL UNIQUE
                            REFERENCES candidates(id) ON DELETE CASCADE,
    predicted_label INTEGER NOT NULL
                            CHECK (typeof(predicted_label) = 'integer' AND predicted_label IN (0, 1)),
    label_text      TEXT    NOT NULL
                            CHECK (label_text IN ('Not Hired', 'Hired')),
    model_version   TEXT    NOT NULL DEFAULT 'V1',
    model_name      TEXT    NOT NULL DEFAULT 'decision_tree_entropy_sk172.pkl',
    model_sha256    TEXT    NOT NULL DEFAULT 'a5ca4e3107223c05f02075975abad4991ece4559195b67cc3076249be191490f',
    predicted_by    INTEGER REFERENCES users(id) ON DELETE SET NULL,
    predicted_at    TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    CHECK (
        (predicted_label = 0 AND label_text = 'Not Hired')
        OR
        (predicted_label = 1 AND label_text = 'Hired')
    )
);

-- ----------------------------------------------------------------------------
-- 4. Chỉ mục (Indexes) phục vụ Dashboard, Lọc danh sách và Sắp xếp thời gian
-- (predictions.candidate_id đã có chỉ mục UNIQUE tự động từ SQLite)
-- ----------------------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_candidates_review_status
    ON candidates(review_status);

CREATE INDEX IF NOT EXISTS idx_candidates_created_at
    ON candidates(created_at);

CREATE INDEX IF NOT EXISTS idx_predictions_predicted_label
    ON predictions(predicted_label);

CREATE INDEX IF NOT EXISTS idx_predictions_predicted_at
    ON predictions(predicted_at);
