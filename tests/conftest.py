"""Fixtures dùng chung và helper kiểm thử hộp đen cho DecisionTree_Recruitment."""
from __future__ import annotations

from pathlib import Path
import re
import tempfile
from typing import Callable

import pandas as pd
import pytest

from app import create_app
from database.db import init_schema, open_connection
from database.seed import seed_demo_data

DEMO_HR_PW = "TestHrDemo!2026"
DEMO_ADMIN_PW = "TestAdminDemo!2026"

_CSRF_INPUT_RE = re.compile(
    r'<input[^>]*name=["\']csrf_token["\'][^>]*value=["\']([^"\']+)["\']',
    re.IGNORECASE,
)


def extract_csrf(html: str) -> str:
    """Trích xuất giá trị csrf_token đầu tiên từ HTML biểu mẫu."""
    match = _CSRF_INPUT_RE.search(html)
    assert match is not None, "Không tìm thấy input csrf_token trong HTML trả về."
    return match.group(1)


def extract_all_csrfs(html: str) -> list[str]:
    """Trích xuất toàn bộ csrf_token xuất hiện trong HTML."""
    return _CSRF_INPUT_RE.findall(html)


def login_as(client, username: str, password: str, follow_redirects: bool = False):
    """Đăng nhập qua GET /login -> POST /login kèm CSRF token thật."""
    get_resp = client.get("/login")
    assert get_resp.status_code == 200
    token = extract_csrf(get_resp.get_data(as_text=True))
    return client.post(
        "/login",
        data={"username": username, "password": password, "csrf_token": token},
        follow_redirects=follow_redirects,
    )


def default_test_predictor(frame: pd.DataFrame) -> list[str]:
    """Bộ dự đoán giả lập chỉ dùng cho Testing (dựa trên tổng điểm làm tín hiệu)."""
    row = frame.iloc[0]
    if int(row["SkillScore"]) >= 80 and int(row["InterviewScore"]) >= 80:
        return ["Hired"]
    return ["Not Hired"]


def create_isolated_db(db_path: Path, seeded: bool = True) -> Path:
    """Khởi tạo schema (và tùy chọn seed) trên tệp SQLite tạm cô lập."""
    conn = open_connection(str(db_path))
    try:
        init_schema(conn)
        if seeded:
            seed_demo_data(conn, DEMO_HR_PW, DEMO_ADMIN_PW)
    finally:
        conn.close()
    return db_path


@pytest.fixture
def tmp_path() -> Path:
    """Thư mục tạm độc lập cho mỗi test (tránh xung đột quyền pytest-of-* trên Windows)."""
    with tempfile.TemporaryDirectory(prefix="dt_pytest_") as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def temp_db_path(tmp_path: Path) -> Path:
    """Tệp SQLite tạm đã khởi tạo schema rỗng."""
    return create_isolated_db(tmp_path / "empty_test.db", seeded=False)


@pytest.fixture
def seeded_db_path(tmp_path: Path) -> Path:
    """Tệp SQLite tạm đã khởi tạo schema và nạp 2 user + 10 hồ sơ chuẩn."""
    return create_isolated_db(tmp_path / "seeded_test.db", seeded=True)


@pytest.fixture
def app_factory(tmp_path: Path) -> Callable[..., object]:
    """Factory tạo Flask app TestingConfig gắn tệp SQLite tạm độc lập."""
    counter = {"n": 0}

    def _build(
        seeded: bool = True,
        predictor: Callable[[pd.DataFrame], list[str]] | None = default_test_predictor,
    ):
        counter["n"] += 1
        target_db = tmp_path.resolve() / f"case_{counter['n']}" / "test.db"
        application = create_app(
            "testing",
            test_config={"DATABASE_PATH": str(target_db)},
            predictor=predictor,
        )

        create_isolated_db(target_db, seeded=seeded)
        return application

    return _build


@pytest.fixture
def app(app_factory):
    """Ứng dụng Flask mặc định cho kiểm thử với CSDL đã seed và predictor hợp lệ."""
    return app_factory(seeded=True, predictor=default_test_predictor)


@pytest.fixture
def client(app):
    """Flask test client của ứng dụng kiểm thử mặc định."""
    return app.test_client()
