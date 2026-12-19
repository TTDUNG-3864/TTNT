"""Kiểm thử các route chức năng, PRG, phân trang, Model Analysis và trang lỗi sạch."""
from __future__ import annotations

import re

from database.db import open_connection
from tests.conftest import DEMO_HR_PW, extract_csrf, login_as


def _snapshot_db(db_path: str) -> tuple[list[tuple], list[tuple]]:
    conn = open_connection(db_path)
    try:
        cands = [
            tuple(r)
            for r in conn.execute(
                "SELECT id, candidate_code, review_status, notes, updated_at FROM candidates ORDER BY id;"
            ).fetchall()
        ]
        preds = [
            tuple(r)
            for r in conn.execute(
                "SELECT id, candidate_id, predicted_label, label_text FROM predictions ORDER BY id;"
            ).fetchall()
        ]
        return cands, preds
    finally:
        conn.close()


def test_get_routes_cause_zero_state_mutation(app, client) -> None:
    login_as(client, "hr_demo", DEMO_HR_PW)
    before = _snapshot_db(app.config["DATABASE_PATH"])

    for route in (
        "/dashboard",
        "/candidates/new",
        "/candidates",
        "/candidates?q=UV-0001&predicted_label=0&review_status=pending_review&page=1",
        "/candidates/1",
        "/candidates/1/result",
        "/model-analysis",
        "/candidates/999999",
        "/candidates/999999/result",
    ):
        client.get(route)

    assert _snapshot_db(app.config["DATABASE_PATH"]) == before


def test_candidate_result_page_content_and_no_confidence_pct(client) -> None:
    login_as(client, "hr_demo", DEMO_HR_PW)
    csrf = extract_csrf(client.get("/candidates/new").get_data(as_text=True))

    create_resp = client.post(
        "/candidates/new",
        data={
            "candidate_code": "UV-RES-01",
            "display_name": "Ứng viên <b>XSS</b> & Demo",
            "education_level": "3",
            "experience_years": "8",
            "previous_companies": "2",
            "interview_score": "85",
            "skill_score": "90",
            "personality_score": "75",
            "notes": "Kiểm tra trang kết quả",
            "csrf_token": csrf,
        },
        follow_redirects=False,
    )
    assert create_resp.status_code == 302
    result_url = create_resp.headers["Location"]
    assert "/result" in result_url

    resp = client.get(result_url)
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)

    # XSS auto-escaped
    assert "Ứng viên &lt;b&gt;XSS&lt;/b&gt; &amp; Demo" in html
    assert "<b>XSS</b>" not in html

    # 6 feature inputs + EducationLevel kept as "Mã 3"
    for expected in (
        "EducationLevel",
        "ExperienceYears",
        "PreviousCompanies",
        "InterviewScore",
        "SkillScore",
        "PersonalityScore",
        "Mã 3",
        "Hired (1)",
        "không phải",
    ):
        assert expected in html

    # Zero numeric percentage or confidence score; disclaimer explicitly rejects "% phù hợp"
    assert "<strong>không phải</strong> % phù hợp" in html.lower()
    main_section = html.split("<main", 1)[1].split("</main>", 1)[0]
    assert re.search(r"\d+\s*%", main_section) is None

    # 404 on missing ID
    assert client.get("/candidates/999999/result").status_code == 404


def test_candidate_detail_and_review_persistence(client) -> None:
    login_as(client, "hr_demo", DEMO_HR_PW)
    detail_get = client.get("/candidates/1")
    assert detail_get.status_code == 200
    csrf = extract_csrf(detail_get.get_data(as_text=True))

    post_review = client.post(
        "/candidates/1/review",
        data={
            "review_status": "shortlisted",
            "notes": "HR đánh giá đạt sơ tuyển <script>alert(1)</script>",
            "csrf_token": csrf,
        },
        follow_redirects=False,
    )
    assert post_review.status_code == 302
    assert post_review.headers["Location"].endswith("/candidates/1")

    reloaded = client.get("/candidates/1")
    assert reloaded.status_code == 200
    html = reloaded.get_data(as_text=True)
    assert "Not Hired (0)" in html  # AI label immutable
    assert "Đạt vòng sơ tuyển" in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    assert "<script>alert(1)</script>" not in html


def test_candidates_list_pagination_search_and_filters(client) -> None:
    login_as(client, "hr_demo", DEMO_HR_PW)

    page1 = client.get("/candidates").get_data(as_text=True)
    page2 = client.get("/candidates?page=2").get_data(as_text=True)
    assert page1.count('class="code-chip"') == 6
    assert page2.count('class="code-chip"') == 4

    filtered = client.get(
        "/candidates?q=UV-000&predicted_label=1&review_status=pending_review"
    ).get_data(as_text=True)
    tbody = filtered.split("<tbody", 1)[1].split("</tbody>", 1)[0]
    assert "UV-0004" in tbody
    assert "UV-0008" in tbody
    assert "UV-0001" not in tbody


def test_model_analysis_page_metrics_and_four_images(client) -> None:
    login_as(client, "hr_demo", DEMO_HR_PW)
    resp = client.get("/model-analysis")
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)

    for marker in (
        "KEEP V1",
        "48,39%",
        "51,76%",
        "FS08",
        "82,71%",
        "Test lịch sử (300 mẫu)",
        "5-Fold Outer CV (1.200 mẫu Train)",
        "ty_le_nhan.png",
        "muc_do_quan_trong.png",
        "learning_curve.png",
        "cay_quyet_dinh.png",
    ):
        assert marker in html

    for img in (
        "/static/images/ty_le_nhan.png",
        "/static/images/muc_do_quan_trong.png",
        "/static/images/learning_curve.png",
        "/static/images/cay_quyet_dinh.png",
    ):
        img_resp = client.get(img)
        assert img_resp.status_code == 200


def test_error_pages_400_401_403_404_500_503_have_no_tracebacks_or_paths(
    app_factory,
) -> None:
    # 400, 401, 403, 404, 500 on testing app
    app_500 = app_factory(
        seeded=True,
        predictor=lambda _f: (_ for _ in ()).throw(RuntimeError("sensitive_internal_err")),
    )
    c = app_500.test_client()

    r401 = c.post(
        "/login",
        data={
            "username": "hr_demo",
            "password": "wrong",
            "csrf_token": extract_csrf(c.get("/login").get_data(as_text=True)),
        },
    )
    assert r401.status_code == 401

    r403 = c.post("/login", data={"username": "hr_demo", "password": "wrong"})
    assert r403.status_code == 403

    login_as(c, "hr_demo", DEMO_HR_PW)
    r400 = c.get("/candidates?page=invalid")
    assert r400.status_code == 400

    r404 = c.get("/candidates/999999")
    assert r404.status_code == 404

    csrf = extract_csrf(c.get("/candidates/new").get_data(as_text=True))
    r500 = c.post(
        "/candidates/new",
        data={
            "candidate_code": "UV-ERR500",
            "display_name": "Lỗi 500",
            "education_level": "2",
            "experience_years": "5",
            "previous_companies": "2",
            "interview_score": "75",
            "skill_score": "80",
            "personality_score": "70",
            "notes": "",
            "csrf_token": csrf,
        },
    )
    assert r500.status_code == 500

    # 503 on Testing app with predictor=None
    app_503 = app_factory(seeded=True, predictor=None)
    c503 = app_503.test_client()
    login_as(c503, "hr_demo", DEMO_HR_PW)
    csrf503 = extract_csrf(c503.get("/candidates/new").get_data(as_text=True))
    r503 = c503.post(
        "/candidates/new",
        data={
            "candidate_code": "UV-ERR503",
            "display_name": "Lỗi 503",
            "education_level": "2",
            "experience_years": "5",
            "previous_companies": "2",
            "interview_score": "75",
            "skill_score": "80",
            "personality_score": "70",
            "notes": "",
            "csrf_token": csrf503,
        },
    )
    assert r503.status_code == 503

    for resp in (r400, r401, r403, r404, r500, r503):
        body = resp.get_data(as_text=True)
        lowered = body.lower()
        assert "traceback" not in lowered
        assert "DecisionTree_Recruitment" in body
        assert "d:\\decisiontree_recruitment" not in lowered
        assert "c:\\python312" not in lowered
        assert "sensitive_internal_err" not in body
