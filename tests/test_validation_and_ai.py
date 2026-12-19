"""Kiểm thử validation chặt đầu vào, giao diện AI Phase 13 và Development 503."""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

import ai_model
from app import create_app
from database.db import open_connection
from services import ai_service
from tests.conftest import (
    DEMO_HR_PW,
    create_isolated_db,
    extract_csrf,
    login_as,
)


def _base_form(csrf_token: str, **overrides) -> dict:
    data = {
        "candidate_code": "UV-VAL-01",
        "display_name": "Ứng viên Kiểm thử",
        "education_level": "2",
        "experience_years": "5",
        "previous_companies": "2",
        "interview_score": "75",
        "skill_score": "80",
        "personality_score": "70",
        "notes": "Hợp lệ",
        "csrf_token": csrf_token,
    }
    data.update(overrides)
    return data


def _db_counts(db_path: str) -> tuple[int, int]:
    conn = open_connection(db_path)
    try:
        c = conn.execute("SELECT COUNT(*) FROM candidates;").fetchone()[0]
        p = conn.execute("SELECT COUNT(*) FROM predictions;").fetchone()[0]
        return int(c), int(p)
    finally:
        conn.close()


@pytest.mark.parametrize(
    "code,edu,exp,prev,interview,skill,personality",
    [
        ("UV-MIN", "1", "0", "1", "0", "0", "0"),
        ("UV-MAX", "4", "15", "5", "100", "100", "100"),
    ],
)
def test_candidate_valid_boundaries(
    client,
    code: str,
    edu: str,
    exp: str,
    prev: str,
    interview: str,
    skill: str,
    personality: str,
) -> None:
    login_as(client, "hr_demo", DEMO_HR_PW)
    csrf = extract_csrf(client.get("/candidates/new").get_data(as_text=True))
    resp = client.post(
        "/candidates/new",
        data=_base_form(
            csrf,
            candidate_code=code,
            education_level=edu,
            experience_years=exp,
            previous_companies=prev,
            interview_score=interview,
            skill_score=skill,
            personality_score=personality,
        ),
        follow_redirects=False,
    )
    assert resp.status_code == 302
    assert "/result" in resp.headers["Location"]


@pytest.mark.parametrize(
    "overrides",
    [
        {"notes": "QA\x01test"},
        {"display_name": "QA\x7ftest"},
        {"skill_score": "\x1f5"},
        {"education_level": "0"},
        {"education_level": "5"},
        {"experience_years": "-1"},
        {"experience_years": "16"},
        {"previous_companies": "0"},
        {"previous_companies": "6"},
        {"interview_score": "-1"},
        {"interview_score": "101"},
        {"skill_score": "1.5"},
        {"skill_score": "NaN"},
        {"skill_score": "Infinity"},
        {"skill_score": "1e2"},
        {"skill_score": "1e100"},
        {"skill_score": "+50"},
        {"personality_score": "101"},
        {"candidate_code": "uv-0001"},  # duplicate case-insensitive
        {"candidate_code": "AB"},  # too short
        {"candidate_code": "A" * 21},  # too long
        {"candidate_code": "UV 0099"},  # space forbidden
        {"candidate_code": "UV.0099"},  # dot forbidden
        {"display_name": "A"},  # too short
        {"display_name": "N" * 101},  # too long
        {"notes": "X" * 1001},  # > 1000
    ],
)
def test_candidate_invalid_inputs_return_400(app, client, overrides: dict) -> None:
    login_as(client, "hr_demo", DEMO_HR_PW)
    csrf = extract_csrf(client.get("/candidates/new").get_data(as_text=True))
    before_counts = _db_counts(app.config["DATABASE_PATH"])

    resp = client.post(
        "/candidates/new", data=_base_form(csrf, **overrides), follow_redirects=False
    )
    assert resp.status_code == 400
    assert _db_counts(app.config["DATABASE_PATH"]) == before_counts


def test_candidate_missing_repeated_and_extra_fields_return_400(app, client) -> None:
    login_as(client, "hr_demo", DEMO_HR_PW)
    csrf = extract_csrf(client.get("/candidates/new").get_data(as_text=True))
    before_counts = _db_counts(app.config["DATABASE_PATH"])

    # Missing required field
    missing_payload = _base_form(csrf)
    del missing_payload["skill_score"]
    assert client.post("/candidates/new", data=missing_payload).status_code == 400

    # Repeated field
    assert (
        client.post(
            "/candidates/new",
            data=_base_form(csrf, skill_score=["80", "90"]),
        ).status_code
        == 400
    )

    # Extra out-of-contract field (e.g., Age, predicted_label)
    for extra in ({"Age": "25"}, {"predicted_label": "1"}, {"RecruitmentStrategy": "1"}):
        assert (
            client.post("/candidates/new", data=_base_form(csrf, **extra)).status_code
            == 400
        )

    assert _db_counts(app.config["DATABASE_PATH"]) == before_counts


def test_review_and_list_query_validation_400(client) -> None:
    login_as(client, "hr_demo", DEMO_HR_PW)
    csrf = extract_csrf(client.get("/candidates/1").get_data(as_text=True))

    # Review invalid status, over-limit notes, repeated, extra fields
    for bad_review in (
        {"review_status": "auto_hired", "notes": "", "csrf_token": csrf},
        {"review_status": "reviewed", "notes": "Z" * 1001, "csrf_token": csrf},
        {"review_status": ["reviewed", "shortlisted"], "notes": "", "csrf_token": csrf},
        {"review_status": "reviewed", "notes": "", "predicted_label": "1", "csrf_token": csrf},
    ):
        assert client.post("/candidates/1/review", data=bad_review).status_code == 400

    # List query params validation
    for query in (
        "predicted_label=2",
        "review_status=unknown",
        "page=0",
        "page=-1",
        "page=abc",
        "page=1&page=2",
        "unknown_param=1",
        f"q={'a' * 101}",
    ):
        assert client.get(f"/candidates?{query}").status_code == 400


def test_injected_predictor_receives_exact_6_int64_features_and_maps_labels(
    app_factory,
) -> None:
    captured_frames: list[pd.DataFrame] = []

    def spy_predictor(frame: pd.DataFrame) -> list[str]:
        captured_frames.append(frame.copy())
        return ["Hired"] if int(frame["SkillScore"].iloc[0]) >= 50 else ["Not Hired"]

    app = app_factory(seeded=True, predictor=spy_predictor)
    client = app.test_client()
    login_as(client, "hr_demo", DEMO_HR_PW)
    csrf = extract_csrf(client.get("/candidates/new").get_data(as_text=True))

    resp_hired = client.post(
        "/candidates/new",
        data=_base_form(csrf, candidate_code="UV-AI-HIRED", skill_score="88"),
        follow_redirects=False,
    )
    resp_not = client.post(
        "/candidates/new",
        data=_base_form(csrf, candidate_code="UV-AI-NOT", skill_score="20"),
        follow_redirects=False,
    )
    assert resp_hired.status_code == 302
    assert resp_not.status_code == 302
    assert len(captured_frames) == 2

    for frame in captured_frames:
        assert list(frame.columns) == ai_model.META["features"]
        assert len(frame) == 1
        for col in ai_model.META["features"]:
            assert str(frame[col].dtype) == "int64"
        forbidden = {
            "candidate_code",
            "display_name",
            "notes",
            "Age",
            "Gender",
            "DistanceFromCompany",
            "RecruitmentStrategy",
        }
        assert not (set(frame.columns) & forbidden)

    res1 = client.get(resp_hired.headers["Location"]).get_data(as_text=True)
    res0 = client.get(resp_not.headers["Location"]).get_data(as_text=True)
    conn = open_connection(app.config["DATABASE_PATH"])
    try:
        rows = conn.execute("""
            SELECT predicted_label, label_text, model_version, model_name,
                   model_sha256, review_status
            FROM predictions JOIN candidates ON candidates.id = predictions.candidate_id
            WHERE candidate_code IN ('UV-AI-HIRED', 'UV-AI-NOT') ORDER BY predicted_label
        """).fetchall()
        meta = ai_model.META
        assert [tuple(row) for row in rows] == [
            (label, text, meta["model_version"], Path(meta["path"]).name,
             meta["sha256"], "pending_review")
            for label, text in enumerate(("Not Hired", "Hired"))
        ]
    finally:
        conn.close()

    assert "Hired (1)" in res1
    assert "Not Hired (0)" in res0


@pytest.mark.parametrize(
    "bad_predictor,expected_status",
    [
        (lambda _f: None, 500),
        (lambda _f: "Hired", 500),
        (lambda _f: [], 500),
        (lambda _f: ["Hired", "Not Hired"], 500),
        (lambda _f: ["Maybe"], 500),
        (lambda _f: (_ for _ in ()).throw(RuntimeError("boom")), 500),
        (None, 503),
    ],
)
def test_predictor_failures_and_unavailable_leave_zero_db_writes(
    app_factory, bad_predictor, expected_status: int
) -> None:
    app = app_factory(seeded=True, predictor=bad_predictor)
    client = app.test_client()
    login_as(client, "hr_demo", DEMO_HR_PW)
    csrf = extract_csrf(client.get("/candidates/new").get_data(as_text=True))

    before_counts = _db_counts(app.config["DATABASE_PATH"])
    resp = client.post(
        "/candidates/new",
        data=_base_form(csrf, candidate_code="UV-FAIL-AI"),
        follow_redirects=False,
    )
    assert resp.status_code == expected_status
    assert _db_counts(app.config["DATABASE_PATH"]) == before_counts
    body = resp.get_data(as_text=True)
    assert "traceback" not in body.lower()


def test_ai_service_unit_contracts() -> None:
    with pytest.raises(ai_service.PredictorUnavailableError):
        ai_service.predict_candidate(
            None,
            {
                "education_level": 2,
                "experience_years": 5,
                "previous_companies": 2,
                "interview_score": 70,
                "skill_score": 70,
                "personality_score": 70,
            },
        )
    with pytest.raises(ai_service.PredictionContractError):
        ai_service.build_feature_frame({"education_level": 2})


def test_development_config_shows_banner_and_returns_503_with_zero_writes(
    tmp_path: Path, monkeypatch
) -> None:
    dev_db = create_isolated_db(tmp_path / "dev_isolated.db", seeded=True)
    monkeypatch.setenv("DB_PATH", str(dev_db))
    monkeypatch.setenv("SECRET_KEY", "dev-test-secret-key-at-least-32-chars-ok")

    dev_app = create_app("development")
    assert dev_app.config["AI_INTEGRATION_ENABLED"] is False
    assert dev_app.extensions["ai_predictor"] is None

    client = dev_app.test_client()
    login_as(client, "hr_demo", DEMO_HR_PW)

    get_new = client.get("/candidates/new")
    assert get_new.status_code == 200
    html = get_new.get_data(as_text=True)
    assert 'id="aiUnavailableBanner"' in html

    csrf = extract_csrf(html)
    before_counts = _db_counts(str(dev_db))
    post_new = client.post(
        "/candidates/new",
        data=_base_form(csrf, candidate_code="UV-DEV-503"),
        follow_redirects=False,
    )
    assert post_new.status_code == 503
    assert _db_counts(str(dev_db)) == before_counts


def test_prediction_write_failure_and_busy_database(app, client):
    from database.db import get_db

    login_as(client, "hr_demo", DEMO_HR_PW)
    csrf = extract_csrf(client.get("/candidates/new").get_data(as_text=True))
    path = app.config["DATABASE_PATH"]
    before = _db_counts(path)
    writer = open_connection(path)
    try:
        with app.app_context():
            db = get_db()
            db.execute("PRAGMA busy_timeout = 25")
            writer.execute("BEGIN IMMEDIATE")
            try:
                response = client.post("/candidates/new", data=_base_form(csrf))
                assert response.status_code == 500
            finally:
                writer.rollback()
            assert _db_counts(path) == before
            db.execute("""CREATE TEMP TRIGGER fail_prediction BEFORE INSERT ON predictions
                          BEGIN SELECT RAISE(ABORT,'fixture'); END""")
            response = client.post("/candidates/new", data=_base_form(csrf))
            assert response.status_code == 500
            assert not db.in_transaction
            assert _db_counts(path) == before
    finally:
        writer.close()
