"""Kiểm thử SQLite schema, repository, seed idempotency, transaction và tìm kiếm an toàn."""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest
from werkzeug.security import check_password_hash

from database.db import init_schema, open_connection
from database.repositories import (
    CandidateRepository,
    DashboardRepository,
    UserRepository,
    escape_like_pattern,
)
from database.seed import CODEX_SEED_CANDIDATES, MODEL_SHA256, seed_demo_data
from tests.conftest import DEMO_ADMIN_PW, DEMO_HR_PW


def test_schema_pragmas_integrity_zero_triggers_and_non_pii(temp_db_path: Path) -> None:
    conn = open_connection(temp_db_path)
    try:
        assert conn.execute("PRAGMA foreign_keys;").fetchone()[0] == 1
        assert conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
        assert conn.execute("PRAGMA busy_timeout").fetchone()[0] == 5000
        assert conn.execute("PRAGMA integrity_check;").fetchone()[0] == "ok"

        tables = {
            r[0]
            for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';"
            ).fetchall()
        }
        assert tables == {"users", "candidates", "predictions"}

        triggers = conn.execute(
            "SELECT COUNT(*) FROM sqlite_master WHERE type='trigger';"
        ).fetchone()[0]
        assert triggers == 0

        forbidden_cols = {
            "email",
            "phone",
            "cccd",
            "address",
            "confidence_score",
            "age",
            "gender",
            "distancefromcompany",
            "recruitmentstrategy",
        }
        for table in tables:
            cols = {
                row["name"].lower()
                for row in conn.execute(f"PRAGMA table_info({table});").fetchall()
            }
            assert not (cols & forbidden_cols)
    finally:
        conn.close()


def test_empty_db_dashboard_kpis_have_zero_nulls(temp_db_path: Path) -> None:
    conn = open_connection(temp_db_path)
    try:
        summary = DashboardRepository.get_dashboard_summary(conn)
        assert summary["total_candidates"] == 0
        assert summary["hired_count"] == 0
        assert summary["not_hired_count"] == 0
        assert summary["pending_count"] == 0
        assert summary["reviewed_count"] == 0
        assert summary["shortlisted_count"] == 0
        assert summary["rejected_manual_count"] == 0
        assert summary["hired_rate"] == 0.0
        assert summary["not_hired_rate"] == 0.0
        assert summary["pending_rate"] == 0.0
        assert summary["reviewed_rate"] == 0.0
        assert summary["shortlisted_rate"] == 0.0
        assert summary["rejected_manual_rate"] == 0.0
        assert summary["recent_candidates"] == []
        for val in summary.values():
            assert val is not None
    finally:
        conn.close()


def test_seed_demo_data_idempotency_owners_and_password_hashes(
    temp_db_path: Path,
) -> None:
    conn = open_connection(temp_db_path)
    try:
        with pytest.raises(ValueError):
            seed_demo_data(conn, "   ", DEMO_ADMIN_PW)
        with pytest.raises(ValueError):
            seed_demo_data(conn, DEMO_HR_PW, "")

        for invalid in ("a" * 129, "ab\x00cd"):
            with pytest.raises(ValueError):
                seed_demo_data(conn, DEMO_HR_PW, invalid)
        first = seed_demo_data(conn, DEMO_HR_PW, DEMO_ADMIN_PW)
        assert first == {
            "users_created": 2,
            "candidates_created": 10,
            "predictions_created": 10,
        }

        second = seed_demo_data(conn, DEMO_HR_PW, DEMO_ADMIN_PW)
        assert second == {
            "users_created": 0,
            "candidates_created": 0,
            "predictions_created": 0,
        }

        hr = UserRepository.get_by_username(conn, "hr_demo")
        admin = UserRepository.get_by_username(conn, "admin_demo")
        assert hr is not None and hr["role"] == "hr" and hr["is_active"] == 1
        assert admin is not None and admin["role"] == "admin" and admin["is_active"] == 1
        assert check_password_hash(hr["password_hash"], DEMO_HR_PW)
        assert not check_password_hash(hr["password_hash"], "wrong")
        assert check_password_hash(admin["password_hash"], DEMO_ADMIN_PW)
        assert hr["password_hash"] != DEMO_HR_PW
        assert admin["password_hash"] != DEMO_ADMIN_PW

        rows = conn.execute(
            """
            SELECT c.candidate_code, u.username AS owner_username, p.model_sha256
            FROM candidates c
            JOIN predictions p ON p.candidate_id = c.id
            LEFT JOIN users u ON u.id = c.created_by
            ORDER BY c.candidate_code;
            """
        ).fetchall()
        assert len(rows) == len(CODEX_SEED_CANDIDATES) == 10
        owners = {r["candidate_code"]: r["owner_username"] for r in rows}
        admin_codes = {"UV-0005", "UV-0008", "UV-0010"}
        for code, owner in owners.items():
            assert owner == ("admin_demo" if code in admin_codes else "hr_demo")
        assert all(r["model_sha256"] == MODEL_SHA256 for r in rows)
    finally:
        conn.close()


def test_search_unicode_like_wildcards_filters_and_pagination(
    seeded_db_path: Path,
) -> None:
    conn = open_connection(seeded_db_path)
    try:
        # Unicode case-insensitive search via py_lower()
        res_vi = CandidateRepository.list_candidates(conn, q="mô phỏng 05")
        assert [item["candidate_code"] for item in res_vi["items"]] == ["UV-0005"]

        # Create records containing LIKE wildcard characters %, _, \
        hr = UserRepository.get_by_username(conn, "hr_demo")
        assert hr is not None
        for idx, (code, name) in enumerate(
            [
                ("UV-PCT1", "Ứng viên 100% đạt"),
                ("UV-UND1", "Ứng viên A_B"),
                ("UV-BSL1", "Ứng viên X\\Y"),
            ],
            start=1,
        ):
            CandidateRepository.create_candidate_with_prediction(
                conn,
                {
                    "candidate_code": code,
                    "display_name": name,
                    "education_level": 2,
                    "experience_years": 4,
                    "previous_companies": 2,
                    "interview_score": 70 + idx,
                    "skill_score": 75,
                    "personality_score": 70,
                    "notes": "",
                    "created_by": hr["id"],
                },
                {
                    "predicted_label": 0,
                    "label_text": "Not Hired",
                    "model_version": "V1",
                    "model_name": "decision_tree_entropy_sk172.pkl",
                    "model_sha256": MODEL_SHA256,
                    "predicted_by": hr["id"],
                },
            )

        assert escape_like_pattern(r"a%b_c\d") == r"a\%b\_c\\d"
        assert [
            i["candidate_code"]
            for i in CandidateRepository.list_candidates(conn, q="%")["items"]
        ] == ["UV-PCT1"]
        assert [
            i["candidate_code"]
            for i in CandidateRepository.list_candidates(conn, q="A_B")["items"]
        ] == ["UV-UND1"]
        assert [
            i["candidate_code"]
            for i in CandidateRepository.list_candidates(conn, q="X\\Y")["items"]
        ] == ["UV-BSL1"]

        # Filters & pagination (13 records total, per_page=6 -> 3 pages)
        page1 = CandidateRepository.list_candidates(conn, page=1, per_page=6)
        page2 = CandidateRepository.list_candidates(conn, page=2, per_page=6)
        page_clamped = CandidateRepository.list_candidates(conn, page=999, per_page=6)
        assert page1["total_all"] == 13
        assert page1["total_pages"] == 3
        assert len(page1["items"]) == 6
        assert len(page2["items"]) == 6
        assert page_clamped["page"] == 3
        assert len(page_clamped["items"]) == 1

        filtered = CandidateRepository.list_candidates(
            conn, predicted_label="1", review_status="pending_review"
        )
        assert {i["candidate_code"] for i in filtered["items"]} == {"UV-0004", "UV-0008"}

        with pytest.raises(ValueError):
            CandidateRepository.list_candidates(conn, predicted_label="2")
        with pytest.raises(ValueError):
            CandidateRepository.list_candidates(conn, review_status="auto_hired")
    finally:
        conn.close()


def test_review_update_explicit_updated_at_and_immutable_prediction(
    seeded_db_path: Path,
) -> None:
    conn = open_connection(seeded_db_path)
    try:
        listed = CandidateRepository.list_candidates(conn, q="UV-0001")
        cand_id = listed["items"][0]["id"]
        before = CandidateRepository.get_candidate_by_id(conn, cand_id)
        assert before is not None
        assert before["predicted_label"] == 0
        assert before["updated_at"] == "2026-12-18T08:05:00Z"

        updated = CandidateRepository.update_candidate_review(
            conn, cand_id, "shortlisted", "Ghi chú mới từ HR"
        )
        assert updated is True

        after = CandidateRepository.get_candidate_by_id(conn, cand_id)
        assert after is not None
        assert after["review_status"] == "shortlisted"
        assert after["notes"] == "Ghi chú mới từ HR"
        assert after["predicted_label"] == 0
        assert after["label_text"] == "Not Hired"
        assert after["updated_at"] != before["updated_at"]
    finally:
        conn.close()


def test_cascade_delete_and_atomic_rollback_on_prediction_failure(
    seeded_db_path: Path,
) -> None:
    conn = open_connection(seeded_db_path)
    try:
        hr = UserRepository.get_by_username(conn, "hr_demo")
        assert hr is not None

        # 1. Atomic rollback when predictions insert fails (mismatched label_text)
        with pytest.raises(sqlite3.IntegrityError):
            CandidateRepository.create_candidate_with_prediction(
                conn,
                {
                    "candidate_code": "UV-ROLLBACK",
                    "display_name": "Rollback Test",
                    "education_level": 1,
                    "experience_years": 0,
                    "previous_companies": 1,
                    "interview_score": 0,
                    "skill_score": 0,
                    "personality_score": 0,
                    "notes": "",
                    "created_by": hr["id"],
                },
                {
                    "predicted_label": 0,
                    "label_text": "Hired",  # violates CHECK consistency
                    "model_version": "V1",
                    "model_name": "decision_tree_entropy_sk172.pkl",
                    "model_sha256": MODEL_SHA256,
                    "predicted_by": hr["id"],
                },
            )
        assert not conn.in_transaction
        assert not CandidateRepository.candidate_code_exists(conn, "UV-ROLLBACK")
        assert conn.execute("SELECT COUNT(*) FROM candidates;").fetchone()[0] == 10
        assert conn.execute("SELECT COUNT(*) FROM predictions;").fetchone()[0] == 10

        # 2. Cascade delete removes predictions row
        uv1 = CandidateRepository.list_candidates(conn, q="UV-0001")["items"][0]
        assert CandidateRepository.delete_candidate(conn, uv1["id"]) is True
        assert CandidateRepository.get_candidate_by_id(conn, uv1["id"]) is None
        assert (
            conn.execute(
                "SELECT COUNT(*) FROM predictions WHERE candidate_id = ?;",
                (uv1["id"],),
            ).fetchone()[0]
            == 0
        )
    finally:
        conn.close()


def test_persistence_across_db_reconnects(tmp_path: Path) -> None:
    db_file = tmp_path / "persist.db"
    conn1 = open_connection(db_file)
    try:
        init_schema(conn1)
        seed_demo_data(conn1, DEMO_HR_PW, DEMO_ADMIN_PW)
        hr = UserRepository.get_by_username(conn1, "hr_demo")
        assert hr is not None
        cid = CandidateRepository.create_candidate_with_prediction(
            conn1,
            {
                "candidate_code": "UV-PERSIST",
                "display_name": "Hồ sơ bền vững",
                "education_level": 3,
                "experience_years": 7,
                "previous_companies": 2,
                "interview_score": 82,
                "skill_score": 84,
                "personality_score": 78,
                "notes": "Lưu qua reconnect",
                "created_by": hr["id"],
            },
            {
                "predicted_label": 1,
                "label_text": "Hired",
                "model_version": "V1",
                "model_name": "decision_tree_entropy_sk172.pkl",
                "model_sha256": MODEL_SHA256,
                "predicted_by": hr["id"],
            },
        )
    finally:
        conn1.close()

    conn2 = open_connection(db_file)
    try:
        loaded = CandidateRepository.get_candidate_by_id(conn2, cid)
        assert loaded is not None
        assert loaded["candidate_code"] == "UV-PERSIST"
        assert loaded["predicted_label"] == 1
        assert loaded["notes"] == "Lưu qua reconnect"
    finally:
        conn2.close()


def test_seed_partial_failure_and_reseed_preserves_edits(temp_db_path):
    conn = open_connection(temp_db_path)
    try:
        conn.execute("""CREATE TEMP TRIGGER fail_seed BEFORE INSERT ON predictions
                        WHEN NEW.candidate_id=5 BEGIN SELECT RAISE(ABORT,'fixture'); END""")
        with pytest.raises(sqlite3.IntegrityError, match="fixture"):
            seed_demo_data(conn, DEMO_HR_PW, DEMO_ADMIN_PW)
        for table in ("users", "candidates", "predictions"):
            assert conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0] == 0
        conn.execute("DROP TRIGGER fail_seed")
        seed_demo_data(conn, DEMO_HR_PW, DEMO_ADMIN_PW)
        with conn:
            conn.execute("UPDATE candidates SET notes='edited' WHERE id=1")
            conn.execute("UPDATE users SET role='admin' WHERE username='hr_demo'")
        before = list(conn.iterdump())
        seed_demo_data(conn, "another-hr", "another-admin")
        assert list(conn.iterdump()) == before
    finally:
        conn.close()


def test_seed_commit_failure_rolls_back(temp_db_path):
    conn = open_connection(temp_db_path)
    try:
        conn.execute("""CREATE TEMP TABLE commit_check (
                        id INTEGER REFERENCES missing_row(id) DEFERRABLE INITIALLY DEFERRED)""")
        conn.execute("CREATE TEMP TABLE missing_row(id INTEGER PRIMARY KEY)")
        conn.execute("""CREATE TEMP TRIGGER defer_failure AFTER INSERT ON predictions
                        BEGIN INSERT INTO commit_check VALUES(1); END""")
        with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
            seed_demo_data(conn, DEMO_HR_PW, DEMO_ADMIN_PW)
        assert not conn.in_transaction
        for table in ("users", "candidates", "predictions"):
            assert conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0] == 0
    finally:
        conn.close()


def test_flask_cli_on_empty_database(tmp_path, monkeypatch):
    from app import create_app

    db = tmp_path / "cli.db"
    monkeypatch.setenv("DB_PATH", str(db))
    monkeypatch.setenv("DEMO_HR_PASSWORD", DEMO_HR_PW)
    monkeypatch.setenv("DEMO_ADMIN_PASSWORD", DEMO_ADMIN_PW)
    app = create_app("development")
    assert not db.exists()
    runner = app.test_cli_runner()
    assert runner.invoke(args=["init-db"]).exit_code == 0
    for expected in ("2, candidates_created=10, predictions_created=10",
                     "0, candidates_created=0, predictions_created=0"):
        result = runner.invoke(args=["seed-demo"])
        assert result.exit_code == 0 and "users_created=" + expected in result.output
