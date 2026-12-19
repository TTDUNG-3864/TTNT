"""Kiểm thử xác thực, quản lý phiên, CSRF và phân quyền HR/Admin."""
from __future__ import annotations

import pytest

from database.db import open_connection
from database.repositories import CandidateRepository, UserRepository
from database.seed import MODEL_SHA256
from tests.conftest import DEMO_ADMIN_PW, DEMO_HR_PW, extract_csrf, login_as


def _get_candidate_id(db_path: str, code: str) -> int:
    conn = open_connection(db_path)
    try:
        rows = CandidateRepository.list_candidates(conn, q=code)["items"]
        assert len(rows) == 1
        return int(rows[0]["id"])
    finally:
        conn.close()


def _create_null_owner_candidate(db_path: str, code: str = "UV-ORPHAN-OWNER") -> int:
    conn = open_connection(db_path)
    try:
        return CandidateRepository.create_candidate_with_prediction(
            conn,
            {
                "candidate_code": code,
                "display_name": "Hồ sơ không chủ sở hữu",
                "education_level": 2,
                "experience_years": 4,
                "previous_companies": 2,
                "interview_score": 70,
                "skill_score": 75,
                "personality_score": 65,
                "notes": "created_by NULL",
                "created_by": None,
            },
            {
                "predicted_label": 0,
                "label_text": "Not Hired",
                "model_version": "V1",
                "model_name": "decision_tree_entropy_sk172.pkl",
                "model_sha256": MODEL_SHA256,
                "predicted_by": None,
            },
        )
    finally:
        conn.close()


def test_root_and_login_redirects_for_guest_and_authenticated_user(client) -> None:
    resp_root_guest = client.get("/", follow_redirects=False)
    assert resp_root_guest.status_code == 302
    assert resp_root_guest.headers["Location"].endswith("/login")

    login_resp = login_as(client, "hr_demo", DEMO_HR_PW)
    assert login_resp.status_code == 302
    assert login_resp.headers["Location"].endswith("/dashboard")

    resp_root_auth = client.get("/", follow_redirects=False)
    assert resp_root_auth.status_code == 302
    assert resp_root_auth.headers["Location"].endswith("/dashboard")

    resp_login_auth = client.get("/login", follow_redirects=False)
    assert resp_login_auth.status_code == 302
    assert resp_login_auth.headers["Location"].endswith("/dashboard")


@pytest.mark.parametrize(
    "username,password",
    [
        ("hr_demo", DEMO_HR_PW),
        ("admin_demo", DEMO_ADMIN_PW),
    ],
)
def test_valid_login_and_logout_flow(client, username: str, password: str) -> None:
    resp = login_as(client, username, password, follow_redirects=False)
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/dashboard")

    dash = client.get("/dashboard")
    assert dash.status_code == 200
    assert username in dash.get_data(as_text=True)

    csrf_token = extract_csrf(dash.get_data(as_text=True))
    logout_resp = client.post(
        "/logout", data={"csrf_token": csrf_token}, follow_redirects=False
    )
    assert logout_resp.status_code == 302
    assert logout_resp.headers["Location"].endswith("/login")

    after_logout = client.get("/dashboard", follow_redirects=False)
    assert after_logout.status_code == 302
    assert after_logout.headers["Location"].endswith("/login")


def test_login_failures_are_401_and_non_enumerating(app, client) -> None:
    conn = open_connection(app.config["DATABASE_PATH"])
    try:
        hr = UserRepository.get_by_username(conn, "hr_demo")
        assert hr is not None
        UserRepository.create_user(
            conn, "disabled_user", hr["password_hash"], role="hr", is_active=0
        )
    finally:
        conn.close()

    wrong_pw = login_as(client, "hr_demo", "WrongPassword!123")
    missing_user = login_as(client, "nonexistent_user", "WrongPassword!123")
    inactive_user = login_as(client, "disabled_user", DEMO_HR_PW)

    assert wrong_pw.status_code == 401
    assert missing_user.status_code == 401
    assert inactive_user.status_code == 401

    expected_msg = (
        "Tên đăng nhập hoặc mật khẩu không hợp lệ, hoặc tài khoản đã bị vô hiệu hóa."
    )
    for resp in (wrong_pw, missing_user, inactive_user):
        body = resp.get_data(as_text=True)
        assert expected_msg in body
        assert "traceback" not in body.lower()


def test_mid_session_deactivation_clears_session_and_redirects(app, client) -> None:
    login_resp = login_as(client, "hr_demo", DEMO_HR_PW)
    assert login_resp.status_code == 302

    assert client.get("/dashboard").status_code == 200

    conn = open_connection(app.config["DATABASE_PATH"])
    try:
        hr = UserRepository.get_by_username(conn, "hr_demo")
        assert hr is not None
        UserRepository.set_active_status(conn, hr["id"], 0)
    finally:
        conn.close()

    next_resp = client.get("/candidates", follow_redirects=False)
    assert next_resp.status_code == 302
    assert next_resp.headers["Location"].endswith("/login")

    with client.session_transaction() as sess:
        assert "user_id" not in sess


@pytest.mark.parametrize(
    "method,path",
    [
        ("GET", "/dashboard"),
        ("GET", "/candidates"),
        ("GET", "/candidates/new"),
        ("POST", "/candidates/new"),
        ("GET", "/candidates/1"),
        ("GET", "/candidates/1/result"),
        ("POST", "/candidates/1/review"),
        ("POST", "/candidates/1/delete"),
        ("GET", "/model-analysis"),
        ("POST", "/logout"),
    ],
)
def test_unauthenticated_access_redirects_before_csrf_or_handler(
    client, method: str, path: str
) -> None:
    if method == "GET":
        resp = client.get(path, follow_redirects=False)
    else:
        # Missing CSRF on protected POST must still redirect 302 -> /login (Auth Guard first)
        resp = client.post(path, data={}, follow_redirects=False)
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/login")


def test_csrf_all_five_post_flows_and_rejection_cases(app, client) -> None:
    # 1. Public /login CSRF rejections: missing, wrong, repeated
    login_page = client.get("/login")
    pre_login_csrf = extract_csrf(login_page.get_data(as_text=True))

    assert (
        client.post(
            "/login", data={"username": "hr_demo", "password": DEMO_HR_PW}
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/login",
            data={
                "username": "hr_demo",
                "password": DEMO_HR_PW,
                "csrf_token": "invalid-token",
            },
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/login",
            data={
                "username": "hr_demo",
                "password": DEMO_HR_PW,
                "csrf_token": [pre_login_csrf, pre_login_csrf],
            },
        ).status_code
        == 403
    )

    # Valid login rotates CSRF token
    login_ok = client.post(
        "/login",
        data={
            "username": "hr_demo",
            "password": DEMO_HR_PW,
            "csrf_token": pre_login_csrf,
        },
        follow_redirects=False,
    )
    assert login_ok.status_code == 302

    # Stale pre-login token must be rejected after login rotation
    assert (
        client.post(
            "/logout", data={"csrf_token": pre_login_csrf}, follow_redirects=False
        ).status_code
        == 403
    )

    # Protected POST endpoints: /candidates/new, /review, /delete, /logout
    new_page = client.get("/candidates/new")
    active_csrf = extract_csrf(new_page.get_data(as_text=True))
    assert active_csrf != pre_login_csrf

    valid_payload = {
        "candidate_code": "UV-CSRF-1",
        "display_name": "Ứng viên CSRF",
        "education_level": "4",
        "experience_years": "8",
        "previous_companies": "2",
        "interview_score": "85",
        "skill_score": "90",
        "personality_score": "80",
        "notes": "Test CSRF",
    }

    for bad_csrf_data in (
        dict(valid_payload),
        {**valid_payload, "csrf_token": "bad"},
        {**valid_payload, "csrf_token": [active_csrf, active_csrf]},
    ):
        assert client.post("/candidates/new", data=bad_csrf_data).status_code == 403

    created_resp = client.post(
        "/candidates/new",
        data={**valid_payload, "csrf_token": active_csrf},
        follow_redirects=False,
    )
    assert created_resp.status_code == 302
    cand_id = _get_candidate_id(app.config["DATABASE_PATH"], "UV-CSRF-1")

    # /review CSRF checks
    assert (
        client.post(
            f"/candidates/{cand_id}/review",
            data={"review_status": "reviewed", "notes": "no csrf"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/candidates/{cand_id}/review",
            data={
                "review_status": "reviewed",
                "notes": "ok",
                "csrf_token": active_csrf,
            },
            follow_redirects=False,
        ).status_code
        == 302
    )

    # /delete CSRF checks
    assert client.post(f"/candidates/{cand_id}/delete", data={}).status_code == 403
    assert (
        client.post(
            f"/candidates/{cand_id}/delete",
            data={"csrf_token": active_csrf},
            follow_redirects=False,
        ).status_code
        == 302
    )

    # /logout CSRF checks
    assert client.post("/logout", data={"csrf_token": "wrong"}).status_code == 403
    assert (
        client.post(
            "/logout", data={"csrf_token": active_csrf}, follow_redirects=False
        ).status_code
        == 302
    )


def test_authorization_delete_ownership_and_immutable_ai_features(app, client) -> None:
    db_path = app.config["DATABASE_PATH"]
    hr_owned_id = _get_candidate_id(db_path, "UV-0001")
    admin_owned_id = _get_candidate_id(db_path, "UV-0005")
    null_owned_id = _create_null_owner_candidate(db_path, "UV-NULL-OWN")

    # Login as HR
    login_as(client, "hr_demo", DEMO_HR_PW)
    csrf_hr = extract_csrf(client.get("/candidates").get_data(as_text=True))

    # HR cannot delete admin-owned or created_by IS NULL via direct POST
    assert (
        client.post(
            f"/candidates/{admin_owned_id}/delete", data={"csrf_token": csrf_hr}
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/candidates/{null_owned_id}/delete", data={"csrf_token": csrf_hr}
        ).status_code
        == 403
    )

    # HR cannot inject feature or label edits through /review (strict allowed keys -> 400)
    assert (
        client.post(
            f"/candidates/{hr_owned_id}/review",
            data={
                "review_status": "reviewed",
                "notes": "try tamper",
                "predicted_label": "1",
                "csrf_token": csrf_hr,
            },
        ).status_code
        == 400
    )
    assert (
        client.post(
            f"/candidates/{hr_owned_id}/review",
            data={
                "review_status": "reviewed",
                "notes": "try tamper",
                "skill_score": "100",
                "csrf_token": csrf_hr,
            },
        ).status_code
        == 400
    )

    # HR can delete own record
    del_hr_resp = client.post(
        f"/candidates/{hr_owned_id}/delete",
        data={"csrf_token": csrf_hr},
        follow_redirects=False,
    )
    assert del_hr_resp.status_code == 302

    # Switch to Admin
    client.post("/logout", data={"csrf_token": csrf_hr})
    login_as(client, "admin_demo", DEMO_ADMIN_PW)
    csrf_admin = extract_csrf(client.get("/candidates").get_data(as_text=True))

    hr_owned_id_2 = _get_candidate_id(db_path, "UV-0002")
    assert (
        client.post(
            f"/candidates/{hr_owned_id_2}/delete",
            data={"csrf_token": csrf_admin},
            follow_redirects=False,
        ).status_code
        == 302
    )
    assert (
        client.post(
            f"/candidates/{null_owned_id}/delete",
            data={"csrf_token": csrf_admin},
            follow_redirects=False,
        ).status_code
        == 302
    )
    # Admin also cannot mutate AI label via /review
    assert (
        client.post(
            f"/candidates/{admin_owned_id}/review",
            data={
                "review_status": "reviewed",
                "notes": "admin tamper",
                "label_text": "Not Hired",
                "csrf_token": csrf_admin,
            },
        ).status_code
        == 400
    )
