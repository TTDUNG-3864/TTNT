"""Kiểm thử header bảo mật, cấu hình môi trường, cô lập DB và đóng băng AI/Design Freeze."""
from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from app import create_app
from config import DEFAULT_RUNTIME_DB_PATH
from tests.conftest import DEMO_HR_PW, default_test_predictor, login_as

ROOT = Path(__file__).resolve().parent.parent

EXPECTED_CSP = (
    "default-src 'self'; "
    "img-src 'self'; "
    "style-src 'self'; "
    "script-src 'self'; "
    "object-src 'none'; "
    "frame-ancestors 'none'; "
    "base-uri 'self'; "
    "form-action 'self'"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_security_and_cache_headers_and_session_cookie_flags(app, client) -> None:
    assert app.config["DEBUG"] is False
    assert app.config["SESSION_COOKIE_HTTPONLY"] is True
    assert app.config["SESSION_COOKIE_SAMESITE"] == "Lax"

    login_page = client.get("/login")
    assert login_page.headers["X-Content-Type-Options"] == "nosniff"
    assert login_page.headers["X-Frame-Options"] == "DENY"
    assert login_page.headers["Referrer-Policy"] == "same-origin"
    assert login_page.headers["Content-Security-Policy"] == EXPECTED_CSP
    assert "no-store" in login_page.headers["Cache-Control"]
    assert login_page.headers["Pragma"] == "no-cache"
    assert login_page.headers["Expires"] == "0"

    login_resp = login_as(client, "hr_demo", DEMO_HR_PW)
    set_cookie = "\n".join(login_resp.headers.getlist("Set-Cookie"))
    assert "HttpOnly" in set_cookie
    assert "SameSite=Lax" in set_cookie

    dash = client.get("/dashboard")
    assert "no-store" in dash.headers["Cache-Control"]

    css_resp = client.get("/static/css/app.css")
    assert css_resp.status_code == 200
    assert css_resp.headers["X-Content-Type-Options"] == "nosniff"
    assert css_resp.headers["Content-Security-Policy"] == EXPECTED_CSP


def test_production_config_fail_fast_on_missing_or_short_secret_key(monkeypatch) -> None:
    monkeypatch.delenv("SECRET_KEY", raising=False)
    with pytest.raises(RuntimeError):
        create_app("production")

    monkeypatch.setenv("SECRET_KEY", "too-short-secret-key")
    with pytest.raises(RuntimeError):
        create_app("production")

    monkeypatch.setenv("SECRET_KEY", "x" * 32)
    prod_app = create_app("production")
    assert prod_app.config["DEBUG"] is False
    assert prod_app.config["AI_INTEGRATION_ENABLED"] is False
    assert prod_app.extensions["ai_predictor"] is None


def test_testing_config_rejects_memory_runtime_db_and_non_testing_predictor(
    tmp_path: Path, monkeypatch
) -> None:
    for bad_db in (
        "",
        ":memory:",
        "file::memory:?cache=shared",
        "file:memdb1?mode=memory",
        str(DEFAULT_RUNTIME_DB_PATH),
    ):
        with pytest.raises(RuntimeError):
            create_app("testing", test_config={"DATABASE_PATH": bad_db})

    monkeypatch.setenv("SECRET_KEY", "dev-secret-key-at-least-32-characters-long")
    with pytest.raises(RuntimeError):
        create_app("development", predictor=default_test_predictor)

    with pytest.raises(RuntimeError):
        create_app(
            "testing",
            test_config={"DATABASE_PATH": str(tmp_path / "bad_pred.db")},
            predictor="not-a-callable",  # type: ignore[arg-type]
        )


def test_ai_and_design_freeze_checksums_and_static_assets() -> None:
    expected_hashes = {
        ROOT / "models/decision_tree_entropy_sk172.pkl": (
            "a5ca4e3107223c05f02075975abad4991ece4559195b67cc3076249be191490f"
        ),
        ROOT / "models/model_metadata.json": (
            "eeb5bcfb127174a0af526fe0b66ddcc04d403ff532e8cd2f3ca5f94ddc779267"
        ),
        ROOT / "ai_model.py": (
            "7f8a28ce0e3d97ac1cf2fb2e9ebafe4cd306f59d6bd2849dd41b0067c2f63d18"
        ),
        ROOT / "data/raw/recruitment_data.csv": (
            "282faa349f5e6a817c347209502be41212d2eb2b4985bfd5c45ce3308221f68a"
        ),
    }
    for file_path, expected_sha in expected_hashes.items():
        assert file_path.is_file(), f"Thiếu tệp đóng băng: {file_path}"
        assert _sha256(file_path) == expected_sha

    for static_img in (
        ROOT / "static/images/cay_quyet_dinh.png",
        ROOT / "static/images/muc_do_quan_trong.png",
        ROOT / "static/images/learning_curve.png",
        ROOT / "static/images/ty_le_nhan.png",
        ROOT / "static/images/favicon.svg",
    ):
        assert static_img.is_file(), f"Thiếu tài nguyên tĩnh: {static_img}"


def test_factory_requires_fresh_workspace_and_fixed_mode(tmp_path, monkeypatch):
    root = tmp_path.resolve()
    runtime = root / "demo" / "runtime.db"
    monkeypatch.setenv("DB_PATH", str(runtime))
    previous = root / "old.db"
    previous.write_bytes(b"fixture")
    monkeypatch.chdir(root)
    for target in (runtime, previous, Path("demo/runtime.db"), root / "other" / ".." / "old.db"):
        with pytest.raises(RuntimeError):
            create_app("testing", {"DATABASE_PATH": str(target)})
    assert previous.read_bytes() == b"fixture"
    assert not runtime.parent.exists()
    fresh = {"DATABASE_PATH": str(root / "new" / "test.db")}
    for mode in ("development", "production"):
        monkeypatch.setenv("SECRET_KEY", "t" * 32)
        with pytest.raises(RuntimeError, match="TESTING"):
            create_app(mode, dict(fresh, TESTING=True), predictor=default_test_predictor)
    create_app("testing", fresh)
    with pytest.raises(RuntimeError):
        create_app("testing", fresh)


def test_sliding_session_and_protected_page_expiry(client, app, monkeypatch):
    import time

    assert app.permanent_session_lifetime.total_seconds() == 8 * 3600
    now = time.time()
    login_as(client, "hr_demo", DEMO_HR_PW)
    for hour in (7, 14):
        monkeypatch.setattr(time, "time", lambda: now + hour * 3600)
        assert client.get("/dashboard").status_code == 200
    monkeypatch.setattr(time, "time", lambda: now + 23 * 3600)
    response = client.get("/dashboard")
    assert response.status_code == 302 and response.location.endswith("/login")
