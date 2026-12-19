"""Gói truy cập dữ liệu SQLite cho DecisionTree_Recruitment."""

from __future__ import annotations

from typing import Any

from database.db import SCHEMA_PATH, close_db, get_db, init_app, init_schema, open_connection
from database.repositories import (
    VALID_REVIEW_STATUSES,
    CandidateRepository,
    DashboardRepository,
    UserRepository,
    escape_like_pattern,
)

__all__ = [
    "SCHEMA_PATH",
    "open_connection",
    "get_db",
    "close_db",
    "init_schema",
    "init_app",
    "escape_like_pattern",
    "VALID_REVIEW_STATUSES",
    "UserRepository",
    "CandidateRepository",
    "DashboardRepository",
    "CODEX_SEED_CANDIDATES",
    "seed_demo_data",
    "register_cli_commands",
]

_SEED_EXPORTS = {"CODEX_SEED_CANDIDATES", "seed_demo_data", "register_cli_commands"}


def __getattr__(name: str) -> Any:
    if name in _SEED_EXPORTS:
        from database import seed as _seed

        return getattr(_seed, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
