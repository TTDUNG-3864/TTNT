"""Kết nối SQLite và quản lý vòng đời CSDL theo request/app-context cho DecisionTree_Recruitment."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import TYPE_CHECKING

from flask import current_app, g

if TYPE_CHECKING:
    from flask import Flask

SCHEMA_PATH = (
    Path(__file__).resolve().parent.parent
    / "docs"
    / "web_design"
    / "database"
    / "schema.sql"
)


def _is_memory_db(db_path: str) -> bool:
    return (
        db_path == ":memory:"
        or db_path.startswith("file::memory:")
        or "mode=memory" in db_path
    )


def open_connection(db_path: str | Path) -> sqlite3.Connection:
    """Mở kết nối SQLite với PRAGMA foreign_keys=ON, busy_timeout=5000 và py_lower()."""
    path_str = str(db_path)
    is_uri = path_str.startswith("file:")
    is_memory = _is_memory_db(path_str)

    if not is_memory and not is_uri:
        Path(path_str).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(path_str, detect_types=0, uri=is_uri)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA busy_timeout = 5000;")
    if not is_memory:
        conn.execute("PRAGMA journal_mode = WAL;")

    conn.create_function(
        "py_lower",
        1,
        lambda val: val.lower() if isinstance(val, str) else val,
    )
    return conn


def get_db() -> sqlite3.Connection:
    """Lấy hoặc khởi tạo kết nối SQLite gắn với flask.g trong phạm vi request/app context."""
    if "db" not in g:
        g.db = open_connection(current_app.config["DATABASE_PATH"])
    return g.db


def close_db(e: BaseException | None = None) -> None:
    """Đóng kết nối SQLite gắn với flask.g khi kết thúc app context."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_schema(conn: sqlite3.Connection) -> None:
    """Áp dụng schema.sql lên kết nối hiện tại mà không xóa hay đặt lại dữ liệu đã có."""
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    conn.executescript(schema_sql)
    conn.execute("PRAGMA foreign_keys = ON;")


def init_app(app: Flask) -> None:
    """Đăng ký teardown_appcontext đóng kết nối SQLite tự động."""
    app.teardown_appcontext(close_db)
