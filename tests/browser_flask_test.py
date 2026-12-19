"""Kiểm thử E2E bằng Playwright trên trình duyệt Chrome thật đối với ứng dụng Flask + SQLite."""
from __future__ import annotations

from contextlib import contextmanager
import os
from pathlib import Path
import re
import sys
import tempfile
from threading import Thread

from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import create_app
from database.db import init_schema, open_connection
from database.seed import seed_demo_data

SCREENSHOT_DIR = ROOT / "docs" / "web_implementation" / "codex_review" / "ui_audit" / "screenshots"
TEST_HR_PASSWORD = "PlaywrightHr!2026"
TEST_ADMIN_PASSWORD = "PlaywrightAdmin!2026"


def e2e_predictor(frame):
    """Bộ dự đoán kiểm thử chỉ dùng cho TestingConfig E2E (Flows 1–17)."""
    row = frame.iloc[0]
    if int(row["SkillScore"]) >= 80 and int(row["InterviewScore"]) >= 80:
        return ["Hired"]
    return ["Not Hired"]


def create_seeded_temp_db(db_path: Path) -> Path:
    conn = open_connection(str(db_path))
    try:
        init_schema(conn)
        seed_demo_data(conn, TEST_HR_PASSWORD, TEST_ADMIN_PASSWORD)
    finally:
        conn.close()
    return db_path


@contextmanager
def running_flask_server(flask_app):
    """Khởi chạy Werkzeug WSGI server trên 127.0.0.1 cổng tạm (0) và dọn sạch khi thoát."""
    server = make_server("127.0.0.1", 0, flask_app, threaded=True)
    port = server.server_port
    worker = Thread(target=server.serve_forever, daemon=True)
    worker.start()
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        server.shutdown()
        server.server_close()
        worker.join(timeout=5)


def run_flows_1_to_17(browser, db_path: Path, mode: str, width: int, height: int) -> None:
    flask_app = create_app(
        "testing",
        test_config={"DATABASE_PATH": str(db_path)},
        predictor=e2e_predictor,
    )
    create_seeded_temp_db(db_path)
    with running_flask_server(flask_app) as base:
        ctx = browser.new_context(
            viewport={"width": width, "height": height},
            reduced_motion="reduce",
        )
        p = ctx.new_page()
        p.set_default_timeout(7000)

        unexpected_errors: list = []
        requests: list[str] = []
        completed: list[str] = []
        allowed_http_errors: list[tuple[int, str]] = []

        def on_console(msg):
            if msg.type in ("error", "warning"):
                if msg.type == "error" and any(
                    f"status of {code}" in msg.text
                    for code, _ in allowed_http_errors
                ):
                    return
                unexpected_errors.append(("console", msg.type, msg.text))

        def on_response(res):
            if res.status >= 400:
                matched = any(
                    res.status == code and path_part in res.url
                    for code, path_part in allowed_http_errors
                )
                if not matched:
                    unexpected_errors.append(("http", res.status, res.url))

        p.on("console", on_console)
        p.on("pageerror", lambda exc: unexpected_errors.append(("pageerror", str(exc))))
        p.on("request", lambda req: requests.append(req.url))
        p.on(
            "requestfailed",
            lambda req: unexpected_errors.append(("requestfailed", req.url, req.failure)),
        )
        p.on("response", on_response)

        @contextmanager
        def allow_http(status_code: int, path_substr: str):
            token = (status_code, path_substr)
            allowed_http_errors.append(token)
            try:
                yield
            finally:
                allowed_http_errors.remove(token)

        loc, click, fill, select = p.locator, p.click, p.fill, p.select_option
        mobile = mode == "mobile"

        def at(path_pattern: str):
            p.wait_for_url(f"{base}{path_pattern}")
            p.wait_for_load_state("load")

        def goto(path: str):
            p.goto(f"{base}{path}", wait_until="domcontentloaded")

        def nav(href_path: str):
            if mobile:
                click("#mobileMenuBtn")
            click(f'.sidebar a[href="{href_path}"]')
            at(f"{href_path}*")

        def logout():
            if mobile:
                click("#mobileMenuBtn")
            click("#logoutBtn")
            at("/login*")

        def check(title: str, passed: bool):
            assert passed, f"[{mode}] Kiểm tra thất bại: {title}"
            completed.append(title)

        def shot(name: str):
            p.evaluate("window.scrollTo(0, 0)")
            p.wait_for_timeout(120)
            stats = p.evaluate(
                """() => {
                  const all = Array.from(document.querySelectorAll('*'));
                  const ids = all.filter(x => x.id).map(x => x.id);
                  const bad = all.filter(x => x.clientWidth && x.scrollWidth > x.clientWidth + 2 &&
                    !x.closest('.table-responsive, .sidebar') &&
                    !x.matches('input,select,textarea,.sr-only,.skip-link') &&
                    getComputedStyle(x).display !== 'inline')
                    .map(x => [x.tagName, x.className, x.scrollWidth - x.clientWidth]);
                  return [
                    document.documentElement.scrollWidth - innerWidth,
                    ids.length - new Set(ids).size,
                    document.querySelectorAll('h1').length,
                    all.filter(x => x.labels && !x.labels.length && !x.ariaLabel && x.matches('input,select,textarea')).length,
                    bad,
                    Array.from(document.images).every(x => x.complete && x.naturalWidth > 0)
                  ];
                }"""
            )
            print(f"[{mode}] shot={name} stats={stats}", flush=True)
            p.screenshot(
                path=str(SCREENSHOT_DIR / f"{name}_{mode}.png"),
                full_page=name not in ("drawer", "confirm"),
                animations="disabled",
            )
            assert stats[:4] == [0, 0, 1, 0] and not stats[4] and stats[5], (
                f"[{mode}] Layout/DOM lỗi ở {name}: {stats}"
            )

        try:
            # Flow 1: Entry redirect (logged out -> /login)
            goto("/")
            at("/login*")
            check("flow1_entry_guest", loc("#loginForm").is_visible())
            shot("login")

            # Flow 2: Unauthenticated access to protected routes -> /login
            for protected in (
                "/dashboard",
                "/candidates",
                "/candidates/new",
                "/model-analysis",
            ):
                goto(protected)
                at("/login*")
            check("flow2_protected_redirect", loc("#loginForm").is_visible())

            # Flow 3: Invalid login -> HTTP 401 + #loginErrorBox
            with allow_http(401, "/login"):
                fill("#loginUsername", "   ")
                fill("#loginPassword", "wrong-password")
                click("#loginForm button[type=submit]")
                p.wait_for_selector("#loginErrorBox:not([hidden])")
            check("flow3_invalid_login_401", loc("#loginErrorBox").is_visible())

            # Flow 4: Valid hr_demo login -> /dashboard (HR role, KPIs 10/5/5/3, 6 progress bars)
            fill("#loginUsername", "hr_demo")
            fill("#loginPassword", TEST_HR_PASSWORD)
            click("#loginForm button[type=submit]")
            at("/dashboard*")
            check(
                "flow4_hr_dashboard_kpis",
                p.inner_text("#sidebarUserRole").strip() == "HR"
                and [
                    p.inner_text("#kpi" + k).strip()
                    for k in ("Total", "Hired", "NotHired", "Pending")
                ]
                == ["10", "5", "5", "3"]
                and loc("progress").count() == 6,
            )
            shot("dashboard")

            # Flow 1 (part 2): Entry redirect when logged in -> /dashboard
            goto("/")
            at("/dashboard*")
            check("flow1_entry_authenticated", p.url.startswith(f"{base}/dashboard"))

            # Flow 5: Keyboard skip-link focus + Mobile drawer Tab trap / Escape
            p.keyboard.press("Tab")
            check(
                "flow5_skip_link_focus",
                p.evaluate("document.activeElement.matches('.skip-link:focus-visible')"),
            )
            if mobile:
                click("#mobileMenuBtn")
                shot("drawer")
                p.keyboard.press("Shift+Tab")
                focus_id = p.evaluate("document.activeElement.id")
                p.keyboard.press("Escape")
                check(
                    "flow5_mobile_drawer_trap_escape",
                    focus_id == "logoutBtn"
                    and p.evaluate("document.activeElement.id") == "mobileMenuBtn",
                )
            else:
                completed.append("flow5_desktop_skip_link_only")

            # Flow 6: Client & server validation on /candidates/new
            nav("/candidates/new")
            shot("candidate_new")
            submit = "#candidateNewForm button[type=submit]"
            fill("#candidate_code", "   ")
            fill("#display_name", "  ")
            click(submit)
            check(
                "flow6_empty_validation",
                loc('[aria-invalid="true"]').count() == 8
                and loc("#formErrorSummary").is_visible(),
            )
            if not mobile:
                shot("validation")

            click("#resetFormBtn")
            for bad_seq in ("NaN", "Infinity", "   "):
                loc("#skill_score").press_sequentially(bad_seq)
                click(submit)
                assert loc("#skill_score").get_attribute("aria-invalid") == "true"
                click("#resetFormBtn")

            # Server-side duplicate case-insensitive uv-0001 -> HTTP 400
            fill("#candidate_code", "uv-0001")
            fill("#display_name", "Mẫu <b>QA</b> & A")
            select("#education_level", "4")
            for key, val in dict(
                experience_years=15,
                previous_companies=5,
                interview_score=100,
                skill_score=100,
                personality_score=100,
            ).items():
                fill(f"#{key}", str(val))
            with allow_http(400, "/candidates/new"):
                click(submit)
                p.wait_for_selector('#candidate_code[aria-invalid="true"]')
            check(
                "flow6_server_duplicate_400",
                loc("#candidate_code").get_attribute("aria-invalid") == "true"
                and loc("#formErrorSummary").is_visible(),
            )

            # Client-side numeric edge cases
            fill("#candidate_code", "UV-QA")
            for bad_num in ("-1", "1.5", "101", "1e2", "1e100"):
                fill("#skill_score", bad_num)
                click(submit)
                assert (
                    loc("#skill_score").get_attribute("aria-invalid") == "true"
                ), bad_num
            check("flow6_numeric_validation", loc("#formErrorSummary").is_visible())

            # Flow 7: Valid creation -> PRG 302 -> /candidates/<id>/result (XSS escaped, 6 cards, 0 %)
            fill("#skill_score", "100")
            fill("#notes", "QA\x01test")
            click(submit)
            check("flow6_notes_control", loc("#notes").get_attribute("aria-invalid") == "true")
            fill("#notes", "Mẫu thử Playwright")
            click(submit)
            at("/candidates/*/result*")
            main_text = p.inner_text("main")
            check(
                "flow7_create_and_result",
                "UV-QA" in main_text
                and "Mẫu <b>QA</b> & A" in main_text
                and loc("main b").count() == 0
                and loc(".kv-grid > *").count() == 6
                and "Mã 4" in main_text
                and "không phải % phù hợp" in main_text.lower()
                and re.search(r"\d+\s*%", main_text) is None,
            )
            shot("result")

            # Flow 8: Result -> Detail & independent HR review update + reload persistence
            click('main a:has-text("Xem chi tiết")')
            at("/candidates/*")
            shot("candidate_detail")
            select("#reviewStatusSelect", "reviewed")
            fill("#reviewNotesInput", "QA <b>đã xem</b>")
            click("#hrReviewForm button[type=submit]")
            p.wait_for_load_state("load")
            p.reload(wait_until="load")
            check(
                "flow8_detail_review_persistence",
                p.input_value("#reviewStatusSelect") == "reviewed"
                and p.input_value("#reviewNotesInput") == "QA <b>đã xem</b>"
                and "Hired (1)" in p.inner_text("main"),
            )

            # Flow 9: Candidates list pagination (6 page 1, 5 page 2), button fit, mobile scroll
            nav("/candidates")
            shot("candidates")
            check(
                "flow9_table_actions_fit",
                loc(".table-actions .btn").evaluate_all(
                    "btns => btns.length > 0 && btns.every(b => b.offsetHeight <= 44 && b.scrollWidth <= b.offsetWidth)"
                ),
            )
            if mobile:
                check(
                    "flow9_mobile_table_scroll",
                    loc(".table-responsive").evaluate(
                        "el => { el.scrollLeft = el.scrollWidth; return el.scrollLeft > 0; }"
                    ),
                )
            assert loc("#candidatesTableBody tr").count() == 6
            click("#nextPageBtn")
            at("/candidates*page=2*")
            check(
                "flow9_pagination_6_and_5",
                loc("#candidatesTableBody tr").count() == 5,
            )
            click("#prevPageBtn")
            at("/candidates*page=1*")

            # Flow 10: Combined search + label + status filtering
            fill("#filterSearch", "UV-QA")
            click("#applyFiltersBtn")
            at("/candidates*q=UV-QA*")
            select("#filterPredictedLabel", "0")
            at("/candidates*predicted_label=0*")
            assert loc("#candidatesTableBody a").count() == 0
            select("#filterPredictedLabel", "1")
            at("/candidates*predicted_label=1*")
            select("#filterReviewStatus", "reviewed")
            at("/candidates*review_status=reviewed*")
            check(
                "flow10_combined_filters",
                loc("#candidatesTableBody a").count() == 1
                and "UV-QA" in p.inner_text("tbody"),
            )

            # Flow 11: Delete modal Escape cancels & preserves record
            click(".js-delete-btn")
            p.keyboard.press("Shift+Tab")
            assert p.evaluate("document.activeElement.id") == "confirmModalAccept"
            if mobile:
                shot("confirm")
            p.keyboard.press("Escape")
            check(
                "flow11_modal_escape_cancel",
                loc(".js-delete-btn").is_visible()
                and not loc("#confirmModal").is_visible(),
            )

            # Flow 12: HR deletes own record (UV-QA) via #confirmModal
            click(".js-delete-btn")
            click("#confirmModalAccept")
            at("/candidates*")
            check(
                "flow12_hr_delete_own",
                "UV-QA" not in p.inner_text("tbody"),
            )

            # Flow 13: HR cannot delete Admin-owned UV-0010, but can update review
            click("#clearFiltersBtn")
            at("/candidates")
            fill("#filterSearch", "UV-0010")
            click("#applyFiltersBtn")
            at("/candidates*q=UV-0010*")
            assert loc("tbody button").is_disabled()
            click("tbody a")
            at("/candidates/*")
            assert (
                loc("#detailDeleteBtn").count() == 0
                and "admin_demo" in p.inner_text("main")
            )
            select("#reviewStatusSelect", "shortlisted")
            click("#hrReviewForm button[type=submit]")
            p.wait_for_selector(".banner--success")
            check("flow13_hr_authz_and_review", loc(".banner--success").is_visible())

            # Flow 14: Model Analysis page
            nav("/model-analysis")
            analysis_text = p.inner_text("main")
            check(
                "flow14_model_analysis",
                loc("main img").count() == 4
                and loc("progress").count() == 6
                and all(
                    token in analysis_text
                    for token in ("48,39%", "51,76%", "FS08", "82,71%", "sâu 3")
                ),
            )
            shot("model_analysis")

            # Flow 15: Missing records -> 404 clean page
            for idx, missing_path in enumerate(
                ("/candidates/999999", "/candidates/999999/result")
            ):
                with allow_http(404, missing_path):
                    goto(missing_path)
                assert "Không tìm thấy" in p.inner_text("main")
                if idx == 0:
                    shot("error_404")
            check("flow15_missing_404", True)

            # Flow 16: POST /logout + browser Back -> /login
            goto("/dashboard")
            at("/dashboard*")
            logout()
            p.go_back(wait_until="domcontentloaded")
            at("/login*")
            check("flow16_logout_and_back", loc("#loginForm").is_visible())

            # Flow 17: admin_demo login & delete HR-owned UV-0001
            fill("#loginUsername", "admin_demo")
            fill("#loginPassword", TEST_ADMIN_PASSWORD)
            click("#loginForm button[type=submit]")
            at("/dashboard*")
            nav("/candidates")
            fill("#filterSearch", "UV-0001")
            click("#applyFiltersBtn")
            at("/candidates*q=UV-0001*")
            click("tbody a")
            at("/candidates/*")
            click("#detailDeleteBtn")
            click("#confirmModalAccept")
            at("/candidates*")
            check(
                "flow17_admin_deletes_hr",
                "tổng kho: 9" in p.inner_text("#candidatesCountInfo"),
            )
            logout()

            check(
                "network_and_console_clean",
                all(url.startswith(base) for url in requests)
                and not unexpected_errors,
            )
        finally:
            print(
                f"[{mode}] completed={len(completed)} requests={len(requests)} errors={unexpected_errors}",
                flush=True,
            )
            ctx.close()


def run_flow_18_development_503(
    browser, dev_db_path: Path, mode: str, width: int, height: int
) -> None:
    """Flow 18: DevelopmentConfig hiển thị #aiUnavailableBanner và trả HTTP 503 khi POST."""
    prev_db = os.environ.get("DB_PATH")
    prev_secret = os.environ.get("SECRET_KEY")
    os.environ["DB_PATH"] = str(dev_db_path)
    os.environ["SECRET_KEY"] = "playwright-dev-secret-key-at-least-32-chars"
    try:
        dev_app = create_app("development")
    finally:
        if prev_db is None:
            os.environ.pop("DB_PATH", None)
        else:
            os.environ["DB_PATH"] = prev_db
        if prev_secret is None:
            os.environ.pop("SECRET_KEY", None)
        else:
            os.environ["SECRET_KEY"] = prev_secret

    assert dev_app.config["AI_INTEGRATION_ENABLED"] is False

    with running_flask_server(dev_app) as base:
        ctx = browser.new_context(
            viewport={"width": width, "height": height},
            reduced_motion="reduce",
        )
        p = ctx.new_page()
        p.set_default_timeout(7000)

        unexpected_errors: list = []
        allow_503 = False

        def on_console_18(msg):
            if msg.type in ("error", "warning"):
                if allow_503 and msg.type == "error" and "status of 503" in msg.text:
                    return
                unexpected_errors.append(("console", msg.type, msg.text))

        p.on("console", on_console_18)
        p.on("pageerror", lambda exc: unexpected_errors.append(("pageerror", str(exc))))
        p.on(
            "requestfailed",
            lambda req: unexpected_errors.append(("requestfailed", req.url, req.failure)),
        )

        def on_response(res):
            if res.status >= 400:
                if allow_503 and res.status == 503 and "/candidates/new" in res.url:
                    return
                unexpected_errors.append(("http", res.status, res.url))

        p.on("response", on_response)

        try:
            p.goto(f"{base}/login", wait_until="domcontentloaded")
            p.fill("#loginUsername", "hr_demo")
            p.fill("#loginPassword", TEST_HR_PASSWORD)
            p.click("#loginForm button[type=submit]")
            p.wait_for_url(f"{base}/dashboard*")

            p.goto(f"{base}/candidates/new", wait_until="domcontentloaded")
            assert p.locator("#aiUnavailableBanner").is_visible()
            p.screenshot(
                path=str(SCREENSHOT_DIR / f"candidate_new_dev_banner_{mode}.png"),
                full_page=True,
                animations="disabled",
            )

            p.fill("#candidate_code", "UV-DEV503")
            p.fill("#display_name", "Ứng viên Dev 503")
            p.select_option("#education_level", "3")
            p.fill("#experience_years", "6")
            p.fill("#previous_companies", "2")
            p.fill("#interview_score", "80")
            p.fill("#skill_score", "85")
            p.fill("#personality_score", "75")

            allow_503 = True
            with p.expect_response(
                lambda r: "/candidates/new" in r.url and r.request.method == "POST"
            ) as resp_info:
                p.click("#candidateNewForm button[type=submit]")
            assert resp_info.value.status == 503
            p.wait_for_load_state("load")
            assert "503" in p.inner_text("main")
            p.screenshot(
                path=str(SCREENSHOT_DIR / f"error_503_{mode}.png"),
                full_page=True,
                animations="disabled",
            )

            # Confirm zero fake candidates or predictions written to DB
            conn = open_connection(str(dev_db_path))
            try:
                cand_count = conn.execute("SELECT COUNT(*) FROM candidates;").fetchone()[0]
                pred_count = conn.execute("SELECT COUNT(*) FROM predictions;").fetchone()[0]
                assert cand_count == 10 and pred_count == 10
            finally:
                conn.close()

            assert not unexpected_errors, f"[{mode}] Flow 18 errors: {unexpected_errors}"
            print(f"[{mode}] flow18_development_503 PASS (10/10 rows intact)", flush=True)
        finally:
            ctx.close()


def main() -> int:
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="dt_flask_e2e_") as tmpdir:
        tmp_root = Path(tmpdir)
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel="chrome", headless=True)
            try:
                print(f"Playwright Chrome {browser.version}", flush=True)
                for mode, width, height in (("desktop", 1440, 900), ("mobile", 390, 844)):
                    test_db = tmp_root.resolve() / mode / "test.db"
                    run_flows_1_to_17(browser, test_db, mode, width, height)

                    dev_db = create_seeded_temp_db(tmp_root / f"dev503_{mode}.db")
                    run_flow_18_development_503(browser, dev_db, mode, width, height)
            finally:
                browser.close()
    print("All 18 Playwright Flask E2E flows passed on desktop & mobile.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
