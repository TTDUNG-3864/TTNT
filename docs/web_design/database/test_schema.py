"""
Kiểm thử độc lập schema & dữ liệu hạt giống SQLite cho DecisionTree_Recruitment.
Chạy trực tiếp: python -B docs/web_design/database/test_schema.py
Sử dụng CSDL trong bộ nhớ (:memory:), không tạo tệp CSDL tạm trong repository.
"""

from __future__ import annotations

import re
import sqlite3
import sys
from pathlib import Path

DB_DIR = Path(__file__).resolve().parent
SCHEMA_PATH = DB_DIR / "schema.sql"
SEED_PATH = DB_DIR / "seed_demo.sql"

EXPECTED_SHA256 = "a5ca4e3107223c05f02075975abad4991ece4559195b67cc3076249be191490f"
ISO_UTC_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")


def create_seeded_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    fk_status = conn.execute("PRAGMA foreign_keys;").fetchone()[0]
    assert fk_status == 1, f"PRAGMA foreign_keys phải bằng 1, thực tế={fk_status}"

    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    seed_sql = SEED_PATH.read_text(encoding="utf-8")
    conn.executescript(schema_sql)
    with conn:
        conn.executescript(seed_sql)
    assert not conn.in_transaction
    # executescript() có thể tự COMMIT; đảm bảo FK vẫn bật cho mọi truy vấn tiếp theo
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def assert_integrity_error(conn: sqlite3.Connection, sql: str, params: tuple = (), label: str = "") -> None:
    try:
        conn.execute(sql, params)
    except sqlite3.IntegrityError:
        conn.rollback()
        return
    raise AssertionError(f"Kỳ vọng sqlite3.IntegrityError nhưng câu lệnh lại thành công: {label or sql}")


def test_schema_objects_and_no_pii_or_triggers() -> None:
    conn = create_seeded_connection()
    try:
        tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';"
            ).fetchall()
        }
        assert tables == {"users", "candidates", "predictions"}, f"Bảng không khớp: {tables}"

        indexes = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='index' AND name NOT LIKE 'sqlite_autoindex_%';"
            ).fetchall()
        }
        expected_indexes = {
            "idx_candidates_review_status",
            "idx_candidates_created_at",
            "idx_predictions_predicted_label",
            "idx_predictions_predicted_at",
        }
        assert indexes == expected_indexes, f"Index không khớp: {indexes}"

        trigger_count = conn.execute(
            "SELECT count(*) FROM sqlite_master WHERE type='trigger';"
        ).fetchone()[0]
        assert trigger_count == 0, f"Không được phép có TRIGGER, hiện có {trigger_count}"

        forbidden_cols = {"email", "phone", "cccd", "address", "confidence_score", "age", "gender"}
        for table in tables:
            cols = {row["name"].lower() for row in conn.execute(f"PRAGMA table_info({table});").fetchall()}
            overlap = cols & forbidden_cols
            assert not overlap, f"Bảng {table} chứa cột cấm/PII: {overlap}"
    finally:
        conn.close()


def test_seed_counts_and_frozen_labels() -> None:
    conn = create_seeded_connection()
    try:
        assert conn.execute("SELECT count(*) FROM users;").fetchone()[0] == 2
        assert conn.execute("SELECT count(*) FROM candidates;").fetchone()[0] == 10
        assert conn.execute("SELECT count(*) FROM predictions;").fetchone()[0] == 10

        label_counts = dict(
            conn.execute(
                "SELECT label_text, count(*) FROM predictions GROUP BY label_text;"
            ).fetchall()
        )
        assert label_counts == {"Hired": 5, "Not Hired": 5}, f"Phân bố nhãn sai: {label_counts}"

        bad_meta = conn.execute(
            """
            SELECT count(*) FROM predictions
            WHERE model_version != 'V1'
               OR model_name != 'decision_tree_entropy_sk172.pkl'
               OR model_sha256 != ?;
            """,
            (EXPECTED_SHA256,),
        ).fetchone()[0]
        assert bad_meta == 0, "Có bản ghi seed sai metadata mô hình V1"

        rows = conn.execute(
            """
            SELECT c.candidate_code, p.predicted_label, p.label_text, c.review_status
            FROM candidates c
            JOIN predictions p ON p.candidate_id = c.id
            ORDER BY c.candidate_code;
            """
        ).fetchall()
        expected = [
            ("UV-0001", 0, "Not Hired", "pending_review"),
            ("UV-0002", 1, "Hired", "shortlisted"),
            ("UV-0003", 0, "Not Hired", "reviewed"),
            ("UV-0004", 1, "Hired", "pending_review"),
            ("UV-0005", 1, "Hired", "shortlisted"),
            ("UV-0006", 0, "Not Hired", "rejected_manual"),
            ("UV-0007", 0, "Not Hired", "reviewed"),
            ("UV-0008", 1, "Hired", "pending_review"),
            ("UV-0009", 0, "Not Hired", "rejected_manual"),
            ("UV-0010", 1, "Hired", "reviewed"),
        ]
        actual = [(r["candidate_code"], r["predicted_label"], r["label_text"], r["review_status"]) for r in rows]
        assert actual == expected, f"Dữ liệu hạt giống không khớp hợp đồng: {actual}"
    finally:
        conn.close()


def test_crud_transactions_cascade_and_set_null() -> None:
    conn = create_seeded_connection()
    try:
        # 1. INSERT nguyên tử candidate + prediction bằng DEFAULT values
        with conn:
            cur = conn.execute(
                """
                INSERT INTO candidates (
                    candidate_code, display_name,
                    education_level, experience_years, previous_companies,
                    interview_score, skill_score, personality_score,
                    created_by
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                ("UV-0011", "Ứng viên Mô phỏng 11", 3, 7, 2, 80, 85, 75, 1),
            )
            new_cid = cur.lastrowid
            conn.execute(
                """
                INSERT INTO predictions (candidate_id, predicted_label, label_text, predicted_by)
                VALUES (?, ?, ?, ?);
                """,
                (new_cid, 1, "Hired", 1),
            )

        # 2. SELECT JOIN kiểm tra DEFAULT
        joined = conn.execute(
            """
            SELECT c.id, c.review_status, c.notes, c.created_at, c.updated_at,
                   p.predicted_label, p.label_text, p.model_version, p.model_name, p.model_sha256, p.predicted_at,
                   u.username AS creator_username
            FROM candidates c
            JOIN predictions p ON p.candidate_id = c.id
            LEFT JOIN users u ON u.id = c.created_by
            WHERE c.candidate_code = 'UV-0011';
            """
        ).fetchone()
        assert joined is not None
        assert joined["review_status"] == "pending_review"
        assert joined["notes"] == ""
        assert joined["model_version"] == "V1"
        assert joined["model_name"] == "decision_tree_entropy_sk172.pkl"
        assert joined["model_sha256"] == EXPECTED_SHA256
        assert joined["creator_username"] == "hr_demo"
        assert ISO_UTC_RE.match(joined["created_at"])
        assert ISO_UTC_RE.match(joined["updated_at"])
        assert ISO_UTC_RE.match(joined["predicted_at"])

        # 3. UPDATE review_status & notes + tường minh updated_at; kiểm tra predicted_label bất biến
        with conn:
            conn.execute(
                """
                UPDATE candidates
                SET review_status = ?,
                    notes = ?,
                    updated_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now')
                WHERE id = ?;
                """,
                ("shortlisted", "Đã rà soát hồ sơ mô phỏng UV-0011.", new_cid),
            )
        updated = conn.execute(
            """
            SELECT c.review_status, c.notes, p.predicted_label
            FROM candidates c
            JOIN predictions p ON p.candidate_id = c.id
            WHERE c.id = ?;
            """,
            (new_cid,),
        ).fetchone()
        assert updated["review_status"] == "shortlisted"
        assert updated["notes"] == "Đã rà soát hồ sơ mô phỏng UV-0011."
        assert updated["predicted_label"] == 1

        # 4. DELETE candidate -> ON DELETE CASCADE xóa prediction tương ứng
        with conn:
            conn.execute("DELETE FROM candidates WHERE id = ?;", (new_cid,))
        assert conn.execute("SELECT count(*) FROM candidates WHERE id = ?;", (new_cid,)).fetchone()[0] == 0
        assert conn.execute("SELECT count(*) FROM predictions WHERE candidate_id = ?;", (new_cid,)).fetchone()[0] == 0

        # 5. DELETE user id=1 -> ON DELETE SET NULL trên created_by và predicted_by
        count_created_by_1 = conn.execute("SELECT count(*) FROM candidates WHERE created_by = 1;").fetchone()[0]
        count_predicted_by_1 = conn.execute("SELECT count(*) FROM predictions WHERE predicted_by = 1;").fetchone()[0]
        assert count_created_by_1 > 0 and count_predicted_by_1 > 0

        with conn:
            conn.execute("DELETE FROM users WHERE id = 1;")

        assert conn.execute("SELECT count(*) FROM candidates;").fetchone()[0] == 10
        assert conn.execute("SELECT count(*) FROM predictions;").fetchone()[0] == 10
        assert conn.execute("SELECT count(*) FROM candidates WHERE created_by = 1;").fetchone()[0] == 0
        assert conn.execute("SELECT count(*) FROM predictions WHERE predicted_by = 1;").fetchone()[0] == 0
        assert conn.execute("SELECT count(*) FROM candidates WHERE created_by IS NULL;").fetchone()[0] == count_created_by_1
        assert conn.execute("SELECT count(*) FROM predictions WHERE predicted_by IS NULL;").fetchone()[0] == count_predicted_by_1
    finally:
        conn.close()


def test_negative_constraints() -> None:
    conn = create_seeded_connection()
    try:
        base_candidate_sql = """
            INSERT INTO candidates (
                candidate_code, display_name,
                education_level, experience_years, previous_companies,
                interview_score, skill_score, personality_score
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?);
        """

        # 1. Kiểm tra biên dưới/trên và kiểu số nguyên cho TẤT CẢ 6 thuộc tính
        feature_violations = [
            ("EducationLevel=0",       ("UV-ERR1", "Test", 0,  5, 2, 50, 50, 50)),
            ("EducationLevel=5",       ("UV-ERR2", "Test", 5,  5, 2, 50, 50, 50)),
            ("EducationLevel=2.5",     ("UV-ERR3", "Test", 2.5, 5, 2, 50, 50, 50)),
            ("ExperienceYears=-1",     ("UV-ERR4", "Test", 2, -1, 2, 50, 50, 50)),
            ("ExperienceYears=16",     ("UV-ERR5", "Test", 2, 16, 2, 50, 50, 50)),
            ("ExperienceYears=3.5",    ("UV-ERR6", "Test", 2, 3.5, 2, 50, 50, 50)),
            ("PreviousCompanies=0",    ("UV-ERR7", "Test", 2,  5, 0, 50, 50, 50)),
            ("PreviousCompanies=6",    ("UV-ERR8", "Test", 2,  5, 6, 50, 50, 50)),
            ("PreviousCompanies=1.5",  ("UV-ERR9", "Test", 2,  5, 1.5, 50, 50, 50)),
            ("InterviewScore=-1",      ("UV-ERR10", "Test", 2, 5, 2, -1, 50, 50)),
            ("InterviewScore=101",     ("UV-ERR11", "Test", 2, 5, 2, 101, 50, 50)),
            ("SkillScore=-1",          ("UV-ERR12", "Test", 2, 5, 2, 50, -1, 50)),
            ("SkillScore=101",         ("UV-ERR13", "Test", 2, 5, 2, 50, 101, 50)),
            ("PersonalityScore=-1",    ("UV-ERR14", "Test", 2, 5, 2, 50, 50, -1)),
            ("PersonalityScore=101",   ("UV-ERR15", "Test", 2, 5, 2, 50, 50, 101)),
        ]
        for label, params in feature_violations:
            assert_integrity_error(conn, base_candidate_sql, params, label)

        # 2. Kiểm tra text rỗng/khoảng trắng/độ dài và enum
        assert_integrity_error(conn, "INSERT INTO users (username, password_hash) VALUES ('', 'hash');", (), "username empty")
        assert_integrity_error(conn, "INSERT INTO users (username, password_hash) VALUES ('   ', 'hash');", (), "username spaces")
        assert_integrity_error(conn, "INSERT INTO users (username, password_hash) VALUES ('ab', 'hash');", (), "username too short")
        assert_integrity_error(conn, "INSERT INTO users (username, password_hash) VALUES (?, 'hash');", ("u" * 51,), "username too long")
        assert_integrity_error(conn, "INSERT INTO users (username, password_hash) VALUES ('usr_ok', '   ');", (), "password_hash spaces")
        assert_integrity_error(conn, "INSERT INTO users (username, password_hash, role) VALUES ('usr_role', 'hash', 'superadmin');", (), "invalid role")
        assert_integrity_error(conn, "INSERT INTO users (username, password_hash, is_active) VALUES ('usr_act', 'hash', 2);", (), "invalid is_active")

        assert_integrity_error(conn, base_candidate_sql, ("   ", "Test", 2, 5, 2, 50, 50, 50), "candidate_code spaces")
        assert_integrity_error(conn, base_candidate_sql, ("UV", "Test", 2, 5, 2, 50, 50, 50), "candidate_code too short")
        assert_integrity_error(conn, base_candidate_sql, ("C" * 21, "Test", 2, 5, 2, 50, 50, 50), "candidate_code too long")
        assert_integrity_error(conn, base_candidate_sql, ("UV-SP", "   ", 2, 5, 2, 50, 50, 50), "display_name spaces")
        assert_integrity_error(conn, base_candidate_sql, ("UV-1C", "A", 2, 5, 2, 50, 50, 50), "display_name too short")
        assert_integrity_error(conn, base_candidate_sql, ("UV-LN", "N" * 101, 2, 5, 2, 50, 50, 50), "display_name too long")

        assert_integrity_error(
            conn,
            """
            INSERT INTO candidates (
                candidate_code, display_name,
                education_level, experience_years, previous_companies,
                interview_score, skill_score, personality_score,
                review_status
            ) VALUES ('UV-RS', 'Test', 2, 5, 2, 50, 50, 50, 'auto_hired');
            """,
            (),
            "invalid review_status",
        )
        assert_integrity_error(
            conn,
            """
            INSERT INTO candidates (
                candidate_code, display_name,
                education_level, experience_years, previous_companies,
                interview_score, skill_score, personality_score,
                notes
            ) VALUES ('UV-NT', 'Test', 2, 5, 2, 50, 50, 50, ?);
            """,
            ("N" * 1001,),
            "notes > 1000",
        )

        # 3. Kiểm tra UNIQUE
        assert_integrity_error(
            conn,
            "INSERT INTO users (username, password_hash) VALUES ('hr_demo', 'hash');",
            (),
            "duplicate username",
        )
        assert_integrity_error(
            conn,
            base_candidate_sql,
            ("UV-0001", "Duplicate Code", 2, 5, 2, 50, 50, 50),
            "duplicate candidate_code",
        )
        assert_integrity_error(
            conn,
            "INSERT INTO predictions (candidate_id, predicted_label, label_text) VALUES (1, 0, 'Not Hired');",
            (),
            "duplicate predictions.candidate_id (1:1)",
        )

        # 4. Kiểm tra predicted_label, label_text và tính nhất quán chéo
        with conn:
            c12 = conn.execute(base_candidate_sql, ("UV-0012", "Ứng viên 12", 2, 5, 2, 50, 50, 50)).lastrowid
        assert_integrity_error(
            conn,
            "INSERT INTO predictions (candidate_id, predicted_label, label_text) VALUES (?, 2, 'Hired');",
            (c12,),
            "invalid predicted_label=2",
        )
        assert_integrity_error(
            conn,
            "INSERT INTO predictions (candidate_id, predicted_label, label_text) VALUES (?, 0, 'Hired');",
            (c12,),
            "mismatched label 0 vs Hired",
        )
        assert_integrity_error(
            conn,
            "INSERT INTO predictions (candidate_id, predicted_label, label_text) VALUES (?, 1, 'Not Hired');",
            (c12,),
            "mismatched label 1 vs Not Hired",
        )

        # 5. Kiểm tra FOREIGN KEY
        assert_integrity_error(
            conn,
            "INSERT INTO predictions (candidate_id, predicted_label, label_text) VALUES (9999, 1, 'Hired');",
            (),
            "FK predictions.candidate_id missing",
        )
        assert_integrity_error(
            conn,
            """
            INSERT INTO candidates (
                candidate_code, display_name,
                education_level, experience_years, previous_companies,
                interview_score, skill_score, personality_score,
                created_by
            ) VALUES ('UV-FK1', 'Test FK', 2, 5, 2, 50, 50, 50, 9999);
            """,
            (),
            "FK candidates.created_by missing",
        )
        assert_integrity_error(
            conn,
            "INSERT INTO predictions (candidate_id, predicted_label, label_text, predicted_by) VALUES (?, 1, 'Hired', 9999);",
            (c12,),
            "FK predictions.predicted_by missing",
        )
    finally:
        conn.close()


def test_dashboard_and_filter_queries() -> None:
    conn = create_seeded_connection()
    try:
        kpi = conn.execute(
            """
            SELECT
                count(*) AS total_candidates,
                sum(CASE WHEN p.predicted_label = 1 THEN 1 ELSE 0 END) AS hired_count,
                sum(CASE WHEN p.predicted_label = 0 THEN 1 ELSE 0 END) AS not_hired_count
            FROM candidates c
            JOIN predictions p ON p.candidate_id = c.id;
            """
        ).fetchone()
        assert (kpi["total_candidates"], kpi["hired_count"], kpi["not_hired_count"]) == (10, 5, 5)

        status_breakdown = dict(
            conn.execute(
                "SELECT review_status, count(*) FROM candidates GROUP BY review_status;"
            ).fetchall()
        )
        assert status_breakdown == {
            "pending_review": 3,
            "reviewed": 3,
            "shortlisted": 2,
            "rejected_manual": 2,
        }, f"Thống kê review_status sai: {status_breakdown}"

        like_code = [
            r["candidate_code"]
            for r in conn.execute(
                """
                SELECT candidate_code FROM candidates
                WHERE candidate_code LIKE ? OR display_name LIKE ?
                ORDER BY candidate_code;
                """,
                ("%0003%", "%0003%"),
            ).fetchall()
        ]
        assert like_code == ["UV-0003"]

        like_name = [
            r["candidate_code"]
            for r in conn.execute(
                """
                SELECT candidate_code FROM candidates
                WHERE candidate_code LIKE ? OR display_name LIKE ?
                ORDER BY candidate_code;
                """,
                ("%Mô phỏng 05%", "%Mô phỏng 05%"),
            ).fetchall()
        ]
        assert like_name == ["UV-0005"]

        combined = [
            r["candidate_code"]
            for r in conn.execute(
                """
                SELECT c.candidate_code
                FROM candidates c
                JOIN predictions p ON p.candidate_id = c.id
                WHERE p.predicted_label = ? AND c.review_status = ?
                ORDER BY c.candidate_code;
                """,
                (1, "pending_review"),
            ).fetchall()
        ]
        assert combined == ["UV-0004", "UV-0008"]
    finally:
        conn.close()


def test_seed_rollback_on_invalid_prediction() -> None:
    conn = sqlite3.connect(":memory:")
    try:
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        seed = SEED_PATH.read_text(encoding="utf-8")
        invalid_seed = seed.replace("'Not Hired'", "'Hired'", 1)
        try:
            with conn:
                conn.executescript(invalid_seed)
        except sqlite3.IntegrityError as exc:
            assert exc.sqlite_errorname == "SQLITE_CONSTRAINT_CHECK"
        else:
            raise AssertionError("Inconsistent prediction accepted in seed")
        for table in ("users", "candidates", "predictions"):
            assert conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 0
        assert not conn.in_transaction
    finally:
        conn.close()


def test_failed_prediction_rolls_back_candidate() -> None:
    conn = create_seeded_connection()
    try:
        assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        try:
            with conn:
                candidate_id = conn.execute("""
                    INSERT INTO candidates (
                        candidate_code, display_name, education_level, experience_years,
                        previous_companies, interview_score, skill_score, personality_score
                    ) VALUES ('UV-TX', 'Test', 1, 0, 1, 0, 0, 0)
                """).lastrowid
                assert conn.in_transaction and candidate_id
                conn.execute("""
                    INSERT INTO predictions (candidate_id, predicted_label, label_text)
                    VALUES (?, 0, 'Hired')
                """, (candidate_id,))
        except sqlite3.IntegrityError as exc:
            assert exc.sqlite_errorname == "SQLITE_CONSTRAINT_CHECK"
        else:
            raise AssertionError("Prediction with mismatched labels accepted")
        assert not conn.in_transaction
        assert conn.execute("SELECT COUNT(*) FROM candidates").fetchone()[0] == 10
        assert conn.execute("SELECT COUNT(*) FROM predictions").fetchone()[0] == 10
        assert not conn.execute("""
            SELECT c.id FROM candidates c LEFT JOIN predictions p ON p.candidate_id = c.id
            WHERE p.id IS NULL OR c.candidate_code = 'UV-TX'
        """).fetchall()
        assert not conn.execute("PRAGMA foreign_key_check").fetchall()
    finally:
        conn.close()


def test_affinity_codes_and_owners() -> None:
    conn = create_seeded_connection()
    try:
        sql = "UPDATE candidates SET education_level = ? WHERE id = 1"
        for value in (2, 2.0, "2", " 2 ", "2.0", "2e0"):
            with conn:
                conn.execute(sql, (value,))
                row = conn.execute("""
                    SELECT education_level, typeof(education_level) FROM candidates WHERE id = 1
                """).fetchone()
                assert tuple(row) == (2, "integer")
        for value in (None, "", "   ", "NaN", "Infinity", "2.5", "5"):
            assert_integrity_error(conn, sql, (value,), repr(value))
        for code in ("uv-0002", "UV 99", "UV.99", "UV-99\x00"):
            assert_integrity_error(conn, "UPDATE candidates SET candidate_code=? WHERE id=1",
                                   (code,), repr(code))
        for row in conn.execute("""
            SELECT c.id, c.created_by, p.predicted_by, u.username, u.role, u.is_active
            FROM candidates c JOIN predictions p ON p.candidate_id=c.id
            LEFT JOIN users u ON u.id=c.created_by
        """):
            admin = row["id"] in (5, 8, 10)
            role = "admin" if admin else "hr"
            assert row["created_by"] == row["predicted_by"] == (2 if admin else 1)
            assert (row["username"], row["role"], row["is_active"]) == (role + "_demo", role, 1)
    finally:
        conn.close()


def main() -> int:
    tests = [
        ("Schema objects, indexes, zero triggers & non-PII", test_schema_objects_and_no_pii_or_triggers),
        ("Seed counts & frozen V1 labels", test_seed_counts_and_frozen_labels),
        ("CRUD transactions, CASCADE & SET NULL", test_crud_transactions_cascade_and_set_null),
        ("Negative constraints (bounds, types, enums, UNIQUE, FK)", test_negative_constraints),
        ("Dashboard KPI & filter/LIKE queries", test_dashboard_and_filter_queries),
        ("Atomic seed on prediction failure", test_seed_rollback_on_invalid_prediction),
        ("Rollback on prediction failure & no orphans", test_failed_prediction_rolls_back_candidate),
        ("SQLite affinity, code uniqueness & seed owners", test_affinity_codes_and_owners),
    ]
    print(f"Python {sys.version.split()[0]} | SQLite {sqlite3.sqlite_version}")
    for name, fn in tests:
        fn()
        print(f"[PASS] {name}")
    print(f"All {len(tests)} schema verification suites passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
