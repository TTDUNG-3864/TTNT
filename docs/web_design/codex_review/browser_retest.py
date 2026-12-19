"""Run with Python -B, Playwright and installed Chrome. Only serves prototype/web."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
WEB = HERE.parents[2] / "prototype/web"
CSP = ("default-src 'self'; img-src 'self'; style-src 'self'; script-src 'self'; "
       "object-src 'none'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'")


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def end_headers(self):
        self.send_header("Content-Security-Policy", CSP)
        super().end_headers()


def run(browser, base, mode, width, height):
    ctx = browser.new_context(viewport=dict(width=width, height=height), reduced_motion="reduce")
    p = ctx.new_page()
    p.set_default_timeout(5000)
    errors, requests, completed = [], [], []
    p.on("console", lambda m: errors.append((m.type, m.text)) if m.type in ("error", "warning") else None)
    p.on("pageerror", lambda exc: errors.append(str(exc)))
    p.on("request", lambda req: requests.append(req.url))
    p.on("requestfailed", lambda req: errors.append((req.url, req.failure)))
    p.on("response", lambda res: errors.append((res.status, res.url)) if res.status >= 400 else None)
    loc, click, fill, select = p.locator, p.click, p.fill, p.select_option
    mobile = mode == "mobile"

    def at(name):
        p.wait_for_url("**/" + name + ".html*")
        p.wait_for_load_state("load")

    def goto(path):
        p.goto(base + path, wait_until="domcontentloaded")

    def nav(name):
        if mobile:
            click("#mobileMenuBtn")
        click('.sidebar a[href="' + name + '.html"]')
        at(name)

    def logout():
        if mobile:
            click("#mobileMenuBtn")
        click("#logoutBtn")
        at("login")

    def check(title, passed):
        assert passed, title
        completed.append(title)

    def shot(name):
        p.evaluate("window.scrollTo(0,0)")
        p.wait_for_timeout(110)
        stats = p.evaluate("""() => {
          const all = Array.from(document.querySelectorAll('*'));
          const ids = all.filter(x=>x.id).map(x=>x.id);
          const bad = all.filter(x=>x.clientWidth && x.scrollWidth>x.clientWidth+2 &&
            !x.closest('.table-responsive, .sidebar') &&
            !x.matches('input,select,textarea,.sr-only,.skip-link') &&
            getComputedStyle(x).display!=='inline').map(x=>[x.tagName,x.className,x.scrollWidth-x.clientWidth]);
          return [document.documentElement.scrollWidth-innerWidth,ids.length-new Set(ids).size,
            document.querySelectorAll('h1').length,
            all.filter(x=>x.labels && !x.labels.length && !x.ariaLabel && x.matches('input,select,textarea')).length,
            bad,Array.from(document.images).every(x=>x.complete && x.naturalWidth>0)];
        }""")
        print(mode, name, stats, flush=True)
        p.screenshot(path=HERE / "screenshots" / f"{name}_{mode}.png", full_page=name not in ("drawer", "confirm"), animations="disabled")
        assert stats[:4] == [0, 0, 1, 0] and not stats[4] and stats[5], stats

    try:
        goto("")
        at("login")
        check("entry", loc("#loginForm").is_visible())
        shot("login")
        goto("dashboard.html")
        at("login")
        check("direct access", loc("#loginForm").is_visible())
        fill("#loginUsername", "   ")
        click("#loginForm button[type=submit]")
        check("invalid login", loc("#loginErrorBox").is_visible())
        click("#fillHrBtn")
        click("#loginForm button[type=submit]")
        at("dashboard")
        check("HR login", p.inner_text("#sidebarUserRole") == "HR")
        check("KPI", [p.inner_text("#kpi"+x) for x in ("Total", "Hired", "NotHired", "Pending")]
              == ["10", "5", "5", "3"] and loc("progress").count() == 6)
        shot("dashboard")
        p.keyboard.press("Tab")
        check("skip link focus", p.evaluate("document.activeElement.matches('.skip-link:focus-visible')"))
        if mobile:
            click("#mobileMenuBtn")
            shot("drawer")
            p.keyboard.press("Shift+Tab")
            focus = p.evaluate("document.activeElement.id")
            p.keyboard.press("Escape")
            check("drawer", focus == "logoutBtn" and p.evaluate("document.activeElement.id") == "mobileMenuBtn")
        nav("candidate_new")
        shot("candidate_new")
        submit = "#candidateNewForm button[type=submit]"
        fill("#candidate_code", "   ")
        fill("#display_name", "  ")
        click(submit)
        check("empty", loc('[aria-invalid="true"]').count() == 8)
        if not mobile:
            shot("validation")
        click("#resetFormBtn")
        for bad in ("NaN", "Infinity", "   "):
            loc("#skill_score").press_sequentially(bad)
            click(submit)
            assert loc("#skill_score").get_attribute("aria-invalid") == "true"
            click("#resetFormBtn")
        fill("#candidate_code", "uv-0001")
        fill("#display_name", "Mẫu <b>QA</b> & A")
        select("#education_level", "4")
        for k, v in dict(experience_years=15, previous_companies=5, interview_score=100,
                         skill_score=100, personality_score=100).items():
            fill("#"+k, str(v))
        click(submit)
        check("duplicate code", loc("#candidate_code").get_attribute("aria-invalid") == "true")
        fill("#candidate_code", "UV-QA")
        for bad in ("-1", "1.5", "101", "1e2", "1e100"):
            fill("#skill_score", bad)
            click(submit)
            assert loc("#skill_score").get_attribute("aria-invalid") == "true", bad
        check("numeric validation", loc("#formErrorSummary").is_visible())
        fill("#skill_score", "100")
        fill("#notes", "Mẫu thử")
        click(submit)
        at("result")
        check("single record", p.evaluate("DTProtoData.loadCandidates().length") == 11)
        check("create and result", "UV-QA" in p.url and "Mẫu <b>QA</b>" in p.inner_text("main")
              and loc("main b").count() == 0 and loc(".kv-grid > *").count() == 6)
        shot("result")
        click('main a[href*="candidate_detail"]')
        at("candidate_detail")
        check("detail", "Minh họa JS" in p.inner_text("main"))
        shot("candidate_detail")
        select("#reviewStatusSelect", "reviewed")
        fill("#reviewNotesInput", "QA <b>đã xem</b>")
        click("#hrReviewForm button[type=submit]")
        p.reload()
        check("review and reload", p.input_value("#reviewStatusSelect") == "reviewed"
              and p.input_value("#reviewNotesInput") == "QA <b>đã xem</b>"
              and "Hired (1)" in p.inner_text("main"))
        nav("candidates")
        shot("candidates")
        check("table actions fit", loc(".table-actions .btn").evaluate_all(
            "buttons => buttons.length > 0 && buttons.every(b=>b.offsetHeight<=44 && b.scrollWidth<=b.offsetWidth)"))
        if mobile:
            check("scroll table", loc(".table-responsive").evaluate(
                "el=>{el.scrollLeft=el.scrollWidth; return el.scrollLeft>0}"))
        check("HR reset restricted", not loc("#resetSeedBtn").is_visible() and not p.evaluate("DTProtoData.resetSeedData()"))
        click("#nextPageBtn")
        check("pagination", loc("#candidatesTableBody tr").count() == 5)
        click("#prevPageBtn")
        fill("#filterSearch", "UV-QA")
        select("#filterPredictedLabel", "0")
        assert not loc("#candidatesTableBody a").count()
        select("#filterPredictedLabel", "1")
        select("#filterReviewStatus", "reviewed")
        check("combined filters", loc("#candidatesTableBody a").count() == 1 and "UV-QA" in p.inner_text("tbody"))
        click(".js-delete-btn")
        p.keyboard.press("Shift+Tab")
        assert p.evaluate("document.activeElement.id") == "confirmModalAccept"
        if mobile:
            shot("confirm")
        p.keyboard.press("Escape")
        check("cancel", loc(".js-delete-btn").is_visible() and not loc("#confirmModal").is_visible())
        click(".js-delete-btn")
        click("#confirmModalAccept")
        check("HR delete own", not loc("#candidatesTableBody a").count())
        click("#clearFiltersBtn")
        fill("#filterSearch", "UV-0010")
        assert loc("tbody button").is_disabled()
        click("tbody a")
        at("candidate_detail")
        check("HR cannot delete admin", not loc("#detailDeleteBtn").count() and "admin_demo" in p.inner_text("main"))
        select("#reviewStatusSelect", "shortlisted")
        click("#hrReviewForm button[type=submit]")
        check("shared review", loc("#detailFeedback").is_visible())
        nav("model_analysis")
        check("analysis", loc("main img").count() == 4 and loc("progress").count() == 6
              and all(x in p.inner_text("main") for x in ("48,39%", "51,76%", "FS08", "82,71%")))
        shot("model_analysis")
        for path in ("candidate_detail.html?code=UNKNOWN", "result.html"):
            goto(path)
            assert "Không tìm thấy" in p.inner_text("main")
        check("missing records", True)
        logout()
        p.go_back(wait_until="domcontentloaded")
        at("login")
        check("logout and Back", loc("#loginForm").is_visible())
        click("#fillAdminBtn")
        click("#loginForm button[type=submit]")
        at("dashboard")
        goto("candidate_detail.html?code=UV-0001")
        click("#detailDeleteBtn")
        click("#confirmModalAccept")
        at("candidates")
        check("admin deletes HR", p.evaluate("DTProtoData.loadCandidates().length") == 9)
        click("#resetSeedBtn")
        click("#confirmModalAccept")
        check("reset", p.evaluate("DTProtoData.loadCandidates().length") == 10)
        # Isolated local demo data, never a real account or a server session.
        for broken in ("{", "{}", "[null]", '[{"candidate_code":"BAD"}]'):
            p.evaluate("v=>localStorage.setItem(DTProtoData.candidatesKey,v)", broken)
            p.reload()
            assert loc("#demoProblem").is_visible()
            assert p.evaluate("localStorage.getItem(DTProtoData.candidatesKey)") == broken
        click("#resetSeedBtn")
        click("#confirmModalAccept")
        check("malformed store recovery", not loc("#demoProblem").count() and loc("tbody tr").count() == 6)
        goto("candidate_detail.html?code=UV-0001")
        p.evaluate("""() => { Storage.prototype.setItem = () => { throw new DOMException('QuotaExceededError'); }; }""")
        select("#reviewStatusSelect", "shortlisted")
        click("#hrReviewForm button[type=submit]")
        check("storage write failure", loc("#demoProblem").is_visible() and not loc("#detailFeedback").is_visible())
        p.reload()
        assert p.input_value("#reviewStatusSelect") == "pending_review"
        logout()
        p.evaluate("localStorage.setItem(DTProtoData.sessionKey, '{}')")
        goto("model_analysis.html")
        at("login")
        check("malformed demo session", loc("#loginForm").is_visible())
        check("network", all(url.startswith(base) for url in requests) and not errors)
    finally:
        print(mode, len(completed), completed, "requests", len(requests), "errors", errors, flush=True)
        ctx.close()


def main():
    assert WEB.is_dir()
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=str(WEB))) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(channel="chrome", headless=True)
                print("Chrome", browser.version, "localhost", server.server_port, flush=True)
                for args in [("desktop", 1440, 900), ("mobile", 390, 844)]:
                    run(browser, f"http://127.0.0.1:{server.server_port}/", *args)
                browser.close()
        finally:
            server.shutdown()
            worker.join()


if __name__ == "__main__":
    main()
