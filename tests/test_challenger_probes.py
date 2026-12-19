"""Kiểm thử hồi quy nâng cao từ Gate 2 Empirical Challenger (AI differential, concurrency, security)."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import subprocess
import sys
import threading
import time

import pytest

import ai_model
from app import create_app
from database.db import open_connection
from database.repositories import CandidateRepository, UserRepository
from database.seed import CODEX_SEED_CANDIDATES
from services import ai_service, auth_service, candidate_service, validation_service
from tests.conftest import (
    DEMO_ADMIN_PW,
    DEMO_HR_PW,
    create_isolated_db,
    extract_csrf,
    login_as,
)

ROOT = Path(__file__).resolve().parent.parent


def test_reference_differential_ai_model_matches_codex_seed_and_sql(
    app_factory,
) -> None:
    """So sánh đối chiếu trực tiếp ai_model.predict() với 10 mẫu CODEX_SEED_CANDIDATES & seed_demo.sql."""
    model = ai_model.load_model()
    seed_sql_text = (
        ROOT / "docs" / "web_design" / "database" / "seed_demo.sql"
    ).read_text(encoding="utf-8")

    for item in CODEX_SEED_CANDIDATES:
        features = {
            "education_level": item["education_level"],
            "experience_years": item["experience_years"],
            "previous_companies": item["previous_companies"],
            "interview_score": item["interview_score"],
            "skill_score": item["skill_score"],
            "personality_score": item["personality_score"],
        }
        frame = ai_service.build_feature_frame(features)
        ai_model.validate(frame)
        assert list(frame.columns) == ai_model.META["features"]
        for col in frame.columns:
            assert str(frame[col].dtype) == "int64"

        pred_list = ai_model.predict(model, frame)
        assert isinstance(pred_list, list) and len(pred_list) == 1
        pred_label_text = pred_list[0]
        pred_int = 1 if pred_label_text == "Hired" else 0
        assert pred_label_text == item["label_text"]
        assert pred_int == item["predicted_label"]
        assert f"'{item['candidate_code']}'" in seed_sql_text
        assert f"'{item['label_text']}'" in seed_sql_text

    # End-to-end TestingConfig injection with real ai_model.predict()
    app = app_factory(seeded=True, predictor=lambda df: ai_model.predict(model, df))
    client = app.test_client()
    login_as(client, "hr_demo", DEMO_HR_PW)
    csrf = extract_csrf(client.get("/candidates/new").get_data(as_text=True))

    resp_hired = client.post(
        "/candidates/new",
        data={
            "candidate_code": "UV-REAL-MAX",
            "display_name": "Real AI Max",
            "education_level": "4",
            "experience_years": "15",
            "previous_companies": "5",
            "interview_score": "100",
            "skill_score": "100",
            "personality_score": "100",
            "notes": "differential probe",
            "csrf_token": csrf,
        },
        follow_redirects=False,
    )
    assert resp_hired.status_code == 302
    assert "Hired (1)" in client.get(resp_hired.headers["Location"]).get_data(as_text=True)

    csrf2 = extract_csrf(client.get("/candidates/new").get_data(as_text=True))
    resp_not = client.post(
        "/candidates/new",
        data={
            "candidate_code": "UV-REAL-MIN",
            "display_name": "Real AI Min",
            "education_level": "1",
            "experience_years": "0",
            "previous_companies": "1",
            "interview_score": "0",
            "skill_score": "0",
            "personality_score": "0",
            "notes": "differential probe",
            "csrf_token": csrf2,
        },
        follow_redirects=False,
    )
    assert resp_not.status_code == 302
    assert "Not Hired (0)" in client.get(resp_not.headers["Location"]).get_data(as_text=True)


def test_concurrent_duplicate_candidate_code_race_in_wal_mode(
    seeded_db_path: Path,
) -> None:
    """4 luồng song song cùng tạo candidate_code khác hoa/thường trên WAL SQLite: 1 thành công, 3 DuplicateCodeError, 0 orphan."""
    conn_init = open_connection(seeded_db_path)
    try:
        assert str(conn_init.execute("PRAGMA journal_mode;").fetchone()[0]).lower() == "wal"
        assert int(conn_init.execute("PRAGMA busy_timeout;").fetchone()[0]) == 5000
        hr = UserRepository.get_by_username(conn_init, "hr_demo")
        assert hr is not None
        hr_id = int(hr["id"])
    finally:
        conn_init.close()

    barrier = threading.Barrier(4)
    codes = ["UV-RACE", "uv-race", "Uv-RaCe", "uV-rAcE"]
    base_payload = {
        "display_name": "Concurrent Race Probe",
        "education_level": 3,
        "experience_years": 6,
        "previous_companies": 2,
        "interview_score": 80,
        "skill_score": 85,
        "personality_score": 75,
        "notes": "race probe",
    }

    def _worker(code: str) -> str:
        conn = open_connection(seeded_db_path)
        try:
            barrier.wait(timeout=5)
            candidate_service.create_and_predict_candidate(
                conn,
                {**base_payload, "candidate_code": code},
                hr_id,
                lambda _df: ["Hired"],
            )
            return "OK"
        except candidate_service.DuplicateCodeError:
            return "DUP"
        finally:
            conn.close()

    with ThreadPoolExecutor(max_workers=4) as executor:
        outcomes = list(executor.map(_worker, codes))

    assert outcomes.count("OK") == 1
    assert outcomes.count("DUP") == 3

    conn_check = open_connection(seeded_db_path)
    try:
        race_count = conn_check.execute(
            "SELECT COUNT(*) FROM candidates WHERE candidate_code = 'UV-RACE' COLLATE NOCASE;"
        ).fetchone()[0]
        orphan_cands = conn_check.execute(
            "SELECT COUNT(*) FROM candidates c LEFT JOIN predictions p ON p.candidate_id = c.id WHERE p.id IS NULL;"
        ).fetchone()[0]
        orphan_preds = conn_check.execute(
            "SELECT COUNT(*) FROM predictions p LEFT JOIN candidates c ON c.id = p.candidate_id WHERE c.id IS NULL;"
        ).fetchone()[0]
        assert race_count == 1
        assert orphan_cands == 0
        assert orphan_preds == 0
    finally:
        conn_check.close()


@pytest.mark.parametrize(
    "bad_raw",
    [
        True,
        False,
        5,
        5.0,
        None,
        [5],
        {"value": "5"},
        (5,),
        "",
        "   ",
        "\u00a0\u2003\t\n",
        "\x005",
        "5\x00",
        "٢",  # Arabic-Indic digit
        "٥",
        "१",  # Devanagari digit
        "1\u200b",  # zero-width space
        "\u202e5",  # RTL override
        "1_0",
        "0x5",
        "+5",
        "-0",
        "9" * 21,
        "NaN",
        "Infinity",
        "1e2",
    ],
)
def test_parse_strict_int_rejects_adversarial_types_and_unicode(bad_raw) -> None:
    with pytest.raises(validation_service.ValidationError):
        validation_service.parse_strict_int(bad_raw, "skill_score", 0, 100)


def test_oversized_password_fast_401_and_malformed_cookies_and_id_boundaries(
    app, client
) -> None:
    login_csrf = extract_csrf(client.get("/login").get_data(as_text=True))

    # 129-char and 100KB password rejected before scrypt hashing -> fast 401
    t0 = time.perf_counter()
    r129 = client.post(
        "/login",
        data={"username": "hr_demo", "password": "A" * 129, "csrf_token": login_csrf},
    )
    r100k = client.post(
        "/login",
        data={"username": "hr_demo", "password": "A" * 100_000, "csrf_token": login_csrf},
    )
    elapsed = time.perf_counter() - t0
    assert r129.status_code == 401
    assert r100k.status_code == 401
    assert elapsed < 1.0
    assert "traceback" not in r129.get_data(as_text=True).lower()

    # NUL byte and oversized username also rejected cleanly with 401
    conn = open_connection(app.config["DATABASE_PATH"])
    try:
        for bad_user, bad_pw in [
            ("hr\x00demo", DEMO_HR_PW),
            ("hr_demo", "pw\x00123"),
            ("u" * 51, DEMO_HR_PW),
            ("ab", DEMO_HR_PW),
        ]:
            with pytest.raises(auth_service.AuthError):
                auth_service.authenticate_user(conn, bad_user, bad_pw)
    finally:
        conn.close()

    # Malformed session cookies never crash or grant access
    for bad_cookie in ("", "tampered", "eyJ1c2VyX2lkIjoxfQ.bad.sig", "x" * 3500):
        client.set_cookie("session", bad_cookie)
        resp = client.get("/dashboard", follow_redirects=False)
        assert resp.status_code == 302
        assert resp.headers["Location"].endswith("/login")

    client.delete_cookie("session")
    login_as(client, "hr_demo", DEMO_HR_PW)
    auth_csrf = extract_csrf(client.get("/candidates/new").get_data(as_text=True))

    # Boundary candidate IDs up to INT64_MAX return 404 without leaks
    for path in (
        "/candidates/0",
        "/candidates/0/result",
        "/candidates/-1",
        "/candidates/-1/result",
        "/candidates/9223372036854775807",
    ):
        r = client.get(path, follow_redirects=False)
        assert r.status_code == 404
        assert "traceback" not in r.get_data(as_text=True).lower()

    assert (
        client.post(
            "/candidates/0/review",
            data={"review_status": "reviewed", "notes": "x", "csrf_token": auth_csrf},
        ).status_code
        == 404
    )
    assert (
        client.post(
            "/candidates/0/delete",
            data={"csrf_token": auth_csrf},
        ).status_code
        == 404
    )


def test_adversarial_payloads_nul_huge_100kb_and_raw_utf8(client) -> None:
    login_as(client, "hr_demo", DEMO_HR_PW)
    csrf = extract_csrf(client.get("/candidates/new").get_data(as_text=True))

    base = {
        "candidate_code": "UV-ADV-OK",
        "display_name": "Adversarial Probe",
        "education_level": "2",
        "experience_years": "4",
        "previous_companies": "2",
        "interview_score": "75",
        "skill_score": "75",
        "personality_score": "75",
        "notes": "ok",
        "csrf_token": csrf,
    }

    for overrides in (
        {"notes": "N" * 100_000},
        {"display_name": "D" * 100_000},
        {"candidate_code": "C" * 100_000},
        {"candidate_code": "UV\x001"},
        {"display_name": "Bad\x00Name"},
        {"notes": "Bad\x00Notes"},
        {"skill_score": "50\x00"},
        {"candidate_code": "UV\u00a01"},
        {"candidate_code": "\u00a0uv-0001\u00a0"},
        {"skill_score": "٢٥"},
    ):
        resp = client.post("/candidates/new", data={**base, **overrides})
        assert resp.status_code == 400
        body = resp.get_data(as_text=True).lower()
        assert "traceback" not in body
        assert "d:\\decisiontree_recruitment" not in body

    # Non-ASCII CSRF -> 403
    assert (
        client.post(
            "/candidates/new",
            data={**base, "csrf_token": "token-tiếng-việt"},
        ).status_code
        == 403
    )

    # Raw invalid UTF-8 bytes in form/query never trigger 500
    raw_form = (
        f"candidate_code=UV-RAW-1&display_name=Bad%FF%FEName&education_level=2"
        f"&experience_years=3&previous_companies=2&interview_score=70&skill_score=75"
        f"&personality_score=65&notes=ok&csrf_token={csrf}"
    ).encode("ascii")
    raw_post = client.post(
        "/candidates/new",
        data=raw_form,
        content_type="application/x-www-form-urlencoded",
        follow_redirects=False,
    )
    assert raw_post.status_code == 302
    assert client.get("/candidates?q=abc%FF%FEdef").status_code == 200
    assert client.get("/candidates?q=" + "A" * 100_000).status_code == 400
    assert client.get("/candidates?q=abc%00def").status_code == 400


def test_cli_seed_script_idempotent_on_tmp_path(tmp_path: Path) -> None:
    db_file = tmp_path / "cli_seed_probe.db"
    run_env = {
        **os.environ,
        "PYTHONIOENCODING": "cp1252",
        "DEMO_HR_PASSWORD": DEMO_HR_PW,
        "DEMO_ADMIN_PASSWORD": DEMO_ADMIN_PW,
    }
    first = subprocess.run(
        [sys.executable, "-m", "database.seed", "--db-path", str(db_file)],
        cwd=str(ROOT),
        env=run_env,
        capture_output=True,
        text=True,
        check=True,
    )
    assert "users_created=2, candidates_created=10, predictions_created=10" in first.stdout

    second = subprocess.run(
        [sys.executable, "-m", "database.seed", "--db-path", str(db_file)],
        cwd=str(ROOT),
        env=run_env,
        capture_output=True,
        text=True,
        check=True,
    )
    assert "users_created=0, candidates_created=0, predictions_created=0" in second.stdout


@pytest.mark.parametrize(
    "overflow_id",
    [
        9223372036854775808,  # 2**63 (INT64_MAX + 1)
        999999999999999999999999999,
    ],
)
def test_sqlite_int64_overflow_candidate_and_user_ids_return_404_and_none(
    app, client, tmp_path: Path, monkeypatch, overflow_id: int
) -> None:
    """Bảo vệ biên int64 của SQLite: ID >= 2**63 phải trả 404/None/NotFoundError thay vì OverflowError 500."""
    # Direct repository & service boundary guards
    conn = open_connection(app.config["DATABASE_PATH"])
    try:
        assert auth_service.get_active_user_by_id(conn, overflow_id) is None
        assert UserRepository.get_by_id(conn, overflow_id) is None
        assert CandidateRepository.get_candidate_by_id(conn, overflow_id) is None
        assert CandidateRepository.update_candidate_review(conn, overflow_id, "reviewed", "x") is False
        assert CandidateRepository.delete_candidate(conn, overflow_id) is False
        with pytest.raises(candidate_service.NotFoundError):
            candidate_service.get_candidate_detail(conn, overflow_id)
    finally:
        conn.close()

    # TestingConfig HTTP routes
    login_as(client, "hr_demo", DEMO_HR_PW)
    test_csrf = extract_csrf(client.get("/candidates/new").get_data(as_text=True))
    for get_path in (f"/candidates/{overflow_id}", f"/candidates/{overflow_id}/result"):
        resp = client.get(get_path, follow_redirects=False)
        assert resp.status_code == 404
        assert "traceback" not in resp.get_data(as_text=True).lower()

    assert (
        client.post(
            f"/candidates/{overflow_id}/review",
            data={"review_status": "reviewed", "notes": "x", "csrf_token": test_csrf},
            follow_redirects=False,
        ).status_code
        == 404
    )
    assert (
        client.post(
            f"/candidates/{overflow_id}/delete",
            data={"csrf_token": test_csrf},
            follow_redirects=False,
        ).status_code
        == 404
    )

    # DevelopmentConfig HTTP routes (isolated tmp_path DB)
    dev_db = create_isolated_db(tmp_path / f"dev_overflow_{overflow_id}.db", seeded=True)
    monkeypatch.setenv("DB_PATH", str(dev_db))
    monkeypatch.setenv("SECRET_KEY", "dev-overflow-test-secret-key-at-least-32-chars")
    dev_app = create_app("development")
    dev_client = dev_app.test_client()
    login_as(dev_client, "hr_demo", DEMO_HR_PW)
    dev_csrf = extract_csrf(dev_client.get("/candidates/new").get_data(as_text=True))

    for get_path in (f"/candidates/{overflow_id}", f"/candidates/{overflow_id}/result"):
        resp = dev_client.get(get_path, follow_redirects=False)
        assert resp.status_code == 404
        assert "traceback" not in resp.get_data(as_text=True).lower()

    assert (
        dev_client.post(
            f"/candidates/{overflow_id}/review",
            data={"review_status": "reviewed", "notes": "x", "csrf_token": dev_csrf},
            follow_redirects=False,
        ).status_code
        == 404
    )
    assert (
        dev_client.post(
            f"/candidates/{overflow_id}/delete",
            data={"csrf_token": dev_csrf},
            follow_redirects=False,
        ).status_code
        == 404
    )


def test_failed_login_sanitizes_control_characters_in_warning_logs(
    client, caplog
) -> None:
    """Tên đăng nhập chứa CR/LF/TAB/NUL khi đăng nhập thất bại phải bị làm sạch trong log cảnh báo."""
    csrf = extract_csrf(client.get("/login").get_data(as_text=True))
    poisoned_username = "hr_demo\r\nFAKE_LOG: admin\t\x00"

    with caplog.at_level("WARNING", logger="routes.auth_routes"):
        resp = client.post(
            "/login",
            data={
                "username": poisoned_username,
                "password": "WrongPassword!123",
                "csrf_token": csrf,
            },
            follow_redirects=False,
        )

    assert resp.status_code == 401
    auth_records = [r.getMessage() for r in caplog.records if r.name == "routes.auth_routes"]
    assert len(auth_records) == 1
    logged = auth_records[0]
    assert "\r" not in logged
    assert "\n" not in logged
    assert "\t" not in logged
    assert "\x00" not in logged
    assert "?" in logged
