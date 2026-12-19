"""Khởi tạo và nạp dữ liệu hạt giống mô phỏng chuẩn (idempotent) cho DecisionTree_Recruitment."""

from __future__ import annotations

import argparse
import getpass
import os
import sqlite3
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any

import click
from flask import current_app
from werkzeug.security import generate_password_hash

from database.db import init_schema, open_connection

if TYPE_CHECKING:
    from flask import Flask

MODEL_VERSION = "V1"
MODEL_NAME = "decision_tree_entropy_sk172.pkl"
MODEL_SHA256 = "a5ca4e3107223c05f02075975abad4991ece4559195b67cc3076249be191490f"
DEMO_USERS_CREATED_AT = "2026-12-18T08:00:00Z"

CODEX_SEED_CANDIDATES: list[dict[str, Any]] = [
    {
        "candidate_code": "UV-0001",
        "display_name": "Ứng viên Mô phỏng 01",
        "education_level": 1,
        "experience_years": 0,
        "previous_companies": 1,
        "interview_score": 0,
        "skill_score": 0,
        "personality_score": 0,
        "predicted_label": 0,
        "label_text": "Not Hired",
        "review_status": "pending_review",
        "notes": "Hồ sơ biên dưới mô phỏng; chờ HR xem xét.",
        "owner": "hr_demo",
        "created_at": "2026-12-18T08:05:00Z",
        "updated_at": "2026-12-18T08:05:00Z",
    },
    {
        "candidate_code": "UV-0002",
        "display_name": "Ứng viên Mô phỏng 02",
        "education_level": 4,
        "experience_years": 15,
        "previous_companies": 5,
        "interview_score": 100,
        "skill_score": 100,
        "personality_score": 100,
        "predicted_label": 1,
        "label_text": "Hired",
        "review_status": "shortlisted",
        "notes": "Hồ sơ biên trên mô phỏng; HR đưa vào danh sách sơ tuyển.",
        "owner": "hr_demo",
        "created_at": "2026-12-18T08:10:00Z",
        "updated_at": "2026-12-18T08:12:00Z",
    },
    {
        "candidate_code": "UV-0003",
        "display_name": "Ứng viên Mô phỏng 03",
        "education_level": 2,
        "experience_years": 3,
        "previous_companies": 2,
        "interview_score": 85,
        "skill_score": 90,
        "personality_score": 80,
        "predicted_label": 0,
        "label_text": "Not Hired",
        "review_status": "reviewed",
        "notes": "Điểm phỏng vấn/kỹ năng cao nhưng nhãn V1 là Not Hired; HR tự đánh giá độc lập.",
        "owner": "hr_demo",
        "created_at": "2026-12-18T08:15:00Z",
        "updated_at": "2026-12-18T08:18:00Z",
    },
    {
        "candidate_code": "UV-0004",
        "display_name": "Ứng viên Mô phỏng 04",
        "education_level": 3,
        "experience_years": 8,
        "previous_companies": 2,
        "interview_score": 82,
        "skill_score": 88,
        "personality_score": 76,
        "predicted_label": 1,
        "label_text": "Hired",
        "review_status": "pending_review",
        "notes": "Hồ sơ mô phỏng kinh nghiệm trung-cao; chờ HR rà soát.",
        "owner": "hr_demo",
        "created_at": "2026-12-18T08:20:00Z",
        "updated_at": "2026-12-18T08:20:00Z",
    },
    {
        "candidate_code": "UV-0005",
        "display_name": "Ứng viên Mô phỏng 05",
        "education_level": 4,
        "experience_years": 10,
        "previous_companies": 3,
        "interview_score": 91,
        "skill_score": 84,
        "personality_score": 70,
        "predicted_label": 1,
        "label_text": "Hired",
        "review_status": "shortlisted",
        "notes": "HR đã xem xét và chọn sơ tuyển trên dữ liệu mô phỏng.",
        "owner": "admin_demo",
        "created_at": "2026-12-18T08:25:00Z",
        "updated_at": "2026-12-18T08:27:00Z",
    },
    {
        "candidate_code": "UV-0006",
        "display_name": "Ứng viên Mô phỏng 06",
        "education_level": 1,
        "experience_years": 2,
        "previous_companies": 4,
        "interview_score": 45,
        "skill_score": 50,
        "personality_score": 40,
        "predicted_label": 0,
        "label_text": "Not Hired",
        "review_status": "rejected_manual",
        "notes": "HR đánh giá thủ công không tiếp tục vòng sau.",
        "owner": "hr_demo",
        "created_at": "2026-12-18T08:30:00Z",
        "updated_at": "2026-12-18T08:33:00Z",
    },
    {
        "candidate_code": "UV-0007",
        "display_name": "Ứng viên Mô phỏng 07",
        "education_level": 2,
        "experience_years": 5,
        "previous_companies": 1,
        "interview_score": 68,
        "skill_score": 72,
        "personality_score": 65,
        "predicted_label": 0,
        "label_text": "Not Hired",
        "review_status": "reviewed",
        "notes": "Hồ sơ mức trung bình; HR đã ghi nhận nhận xét.",
        "owner": "hr_demo",
        "created_at": "2026-12-18T08:35:00Z",
        "updated_at": "2026-12-18T08:36:00Z",
    },
    {
        "candidate_code": "UV-0008",
        "display_name": "Ứng viên Mô phỏng 08",
        "education_level": 3,
        "experience_years": 12,
        "previous_companies": 3,
        "interview_score": 75,
        "skill_score": 92,
        "personality_score": 85,
        "predicted_label": 1,
        "label_text": "Hired",
        "review_status": "pending_review",
        "notes": "Kỹ năng chuyên môn cao; chờ HR xác nhận.",
        "owner": "admin_demo",
        "created_at": "2026-12-18T08:40:00Z",
        "updated_at": "2026-12-18T08:40:00Z",
    },
    {
        "candidate_code": "UV-0009",
        "display_name": "Ứng viên Mô phỏng 09",
        "education_level": 2,
        "experience_years": 1,
        "previous_companies": 3,
        "interview_score": 30,
        "skill_score": 35,
        "personality_score": 55,
        "predicted_label": 0,
        "label_text": "Not Hired",
        "review_status": "rejected_manual",
        "notes": "HR tự quyết định không tiếp tục.",
        "owner": "hr_demo",
        "created_at": "2026-12-18T08:45:00Z",
        "updated_at": "2026-12-18T08:48:00Z",
    },
    {
        "candidate_code": "UV-0010",
        "display_name": "Ứng viên Mô phỏng 10",
        "education_level": 4,
        "experience_years": 6,
        "previous_companies": 2,
        "interview_score": 88,
        "skill_score": 79,
        "personality_score": 62,
        "predicted_label": 1,
        "label_text": "Hired",
        "review_status": "reviewed",
        "notes": "HR đã rà soát thông tin mô phỏng.",
        "owner": "admin_demo",
        "created_at": "2026-12-18T08:50:00Z",
        "updated_at": "2026-12-18T08:52:00Z",
    },
]


def _ensure_user(
    conn: sqlite3.Connection,
    username: str,
    password: str,
    role: str,
) -> tuple[int, bool]:
    row = conn.execute(
        "SELECT id FROM users WHERE username = ? LIMIT 1;",
        (username,),
    ).fetchone()
    if row is not None:
        return int(row["id"]), False

    password_hash = generate_password_hash(password)
    cur = conn.execute(
        """
        INSERT INTO users (username, password_hash, role, is_active, created_at, updated_at)
        VALUES (?, ?, ?, 1, ?, ?);
        """,
        (username, password_hash, role, DEMO_USERS_CREATED_AT, DEMO_USERS_CREATED_AT),
    )
    return int(cur.lastrowid), True


def seed_demo_data(
    conn: sqlite3.Connection, hr_password: str, admin_password: str
) -> dict[str, int]:
    """Nạp idempotent 2 tài khoản demo và 10 hồ sơ mô phỏng chuẩn trong 1 transaction."""
    if not isinstance(hr_password, str) or not hr_password.strip():
        raise ValueError("Mật khẩu hr_demo không được rỗng hoặc chỉ chứa khoảng trắng.")
    if not isinstance(admin_password, str) or not admin_password.strip():
        raise ValueError("Mật khẩu admin_demo không được rỗng hoặc chỉ chứa khoảng trắng.")

    if any(len(pw) > 128 or "\x00" in pw for pw in (hr_password, admin_password)):
        raise ValueError("Mật khẩu demo tối đa 128 ký tự và không chứa NUL.")

    users_created = 0
    candidates_created = 0
    predictions_created = 0

    with conn:
        hr_id, hr_inserted = _ensure_user(conn, "hr_demo", hr_password, "hr")
        if hr_inserted:
            users_created += 1

        admin_id, admin_inserted = _ensure_user(
            conn, "admin_demo", admin_password, "admin"
        )
        if admin_inserted:
            users_created += 1

        user_ids = {"hr_demo": hr_id, "admin_demo": admin_id}

        for item in CODEX_SEED_CANDIDATES:
            existing = conn.execute(
                "SELECT id FROM candidates WHERE candidate_code = ? COLLATE NOCASE LIMIT 1;",
                (item["candidate_code"],),
            ).fetchone()
            if existing is not None:
                continue

            owner_id = user_ids[item["owner"]]
            cur = conn.execute(
                """
                INSERT INTO candidates (
                    candidate_code,
                    display_name,
                    education_level,
                    experience_years,
                    previous_companies,
                    interview_score,
                    skill_score,
                    personality_score,
                    review_status,
                    notes,
                    created_by,
                    created_at,
                    updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    item["candidate_code"],
                    item["display_name"],
                    item["education_level"],
                    item["experience_years"],
                    item["previous_companies"],
                    item["interview_score"],
                    item["skill_score"],
                    item["personality_score"],
                    item["review_status"],
                    item["notes"],
                    owner_id,
                    item["created_at"],
                    item["updated_at"],
                ),
            )
            candidate_id = int(cur.lastrowid)
            candidates_created += 1

            conn.execute(
                """
                INSERT INTO predictions (
                    candidate_id,
                    predicted_label,
                    label_text,
                    model_version,
                    model_name,
                    model_sha256,
                    predicted_by,
                    predicted_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    candidate_id,
                    item["predicted_label"],
                    item["label_text"],
                    MODEL_VERSION,
                    MODEL_NAME,
                    MODEL_SHA256,
                    owner_id,
                    item["created_at"],
                ),
            )
            predictions_created += 1

    return {
        "users_created": users_created,
        "candidates_created": candidates_created,
        "predictions_created": predictions_created,
    }


def _resolve_cli_password(
    cli_value: str | None, env_name: str, label: str, use_click: bool
) -> str:
    candidate = cli_value if cli_value is not None else os.environ.get(env_name)
    if candidate is not None and candidate.strip():
        return candidate
    if sys.stdin.isatty():
        if use_click:
            entered = click.prompt(label, hide_input=True, confirmation_prompt=True)
        else:
            entered = getpass.getpass(f"{label}: ")
        if entered and entered.strip():
            return entered
        msg = f"{label} không được rỗng."
        raise click.ClickException(msg) if use_click else ValueError(msg)
    msg = (
        f"Thiếu {label}. Cung cấp qua tùy chọn CLI hoặc biến môi trường {env_name}."
    )
    raise click.ClickException(msg) if use_click else ValueError(msg)


def register_cli_commands(app: Flask) -> None:
    """Đăng ký các lệnh Flask CLI (`flask init-db`, `flask seed-demo`)."""

    @app.cli.command("init-db")
    def init_db_command() -> None:
        """Khởi tạo schema SQLite nếu chưa tồn tại (không xóa dữ liệu hiện có)."""
        db_path = current_app.config["DATABASE_PATH"]
        conn = open_connection(db_path)
        try:
            init_schema(conn)
        finally:
            conn.close()
        click.echo(f"Đã khởi tạo schema CSDL tại: {db_path}")

    @app.cli.command("seed-demo")
    @click.option(
        "--hr-password",
        default=None,
        help="Mật khẩu cho tài khoản hr_demo (mặc định đọc DEMO_HR_PASSWORD).",
    )
    @click.option(
        "--admin-password",
        default=None,
        help="Mật khẩu cho tài khoản admin_demo (mặc định đọc DEMO_ADMIN_PASSWORD).",
    )
    def seed_demo_command(
        hr_password: str | None, admin_password: str | None
    ) -> None:
        """Nạp idempotent 2 tài khoản demo và 10 hồ sơ mô phỏng chuẩn."""
        hr_pw = _resolve_cli_password(
            hr_password, "DEMO_HR_PASSWORD", "Mật khẩu hr_demo", use_click=True
        )
        admin_pw = _resolve_cli_password(
            admin_password,
            "DEMO_ADMIN_PASSWORD",
            "Mật khẩu admin_demo",
            use_click=True,
        )
        db_path = current_app.config["DATABASE_PATH"]
        conn = open_connection(db_path)
        try:
            init_schema(conn)
            counts = seed_demo_data(conn, hr_pw, admin_pw)
        except ValueError as exc:
            raise click.ClickException(str(exc)) from exc
        finally:
            conn.close()

        click.echo(
            "Seed demo hoàn tất: "
            f"users_created={counts['users_created']}, "
            f"candidates_created={counts['candidates_created']}, "
            f"predictions_created={counts['predictions_created']}."
        )


def main(argv: list[str] | None = None) -> int:
    default_db = os.environ.get("DB_PATH") or str(
        Path(__file__).resolve().parent / "recruitment_demo.db"
    )
    parser = argparse.ArgumentParser(
        description="Khởi tạo schema và nạp dữ liệu demo cho DecisionTree_Recruitment."
    )
    parser.add_argument(
        "--db-path",
        default=default_db,
        help="Đường dẫn tệp SQLite (mặc định đọc DB_PATH hoặc database/recruitment_demo.db).",
    )
    parser.add_argument(
        "--hr-password",
        default=None,
        help="Mật khẩu cho hr_demo (mặc định đọc DEMO_HR_PASSWORD).",
    )
    parser.add_argument(
        "--admin-password",
        default=None,
        help="Mật khẩu cho admin_demo (mặc định đọc DEMO_ADMIN_PASSWORD).",
    )
    args = parser.parse_args(argv)

    try:
        hr_pw = _resolve_cli_password(
            args.hr_password,
            "DEMO_HR_PASSWORD",
            "Mật khẩu hr_demo",
            use_click=False,
        )
        admin_pw = _resolve_cli_password(
            args.admin_password,
            "DEMO_ADMIN_PASSWORD",
            "Mật khẩu admin_demo",
            use_click=False,
        )
    except ValueError as exc:
        print(f"Lỗi: {exc}", file=sys.stderr)
        return 1

    conn = open_connection(args.db_path)
    try:
        init_schema(conn)
        counts = seed_demo_data(conn, hr_pw, admin_pw)
    except ValueError as exc:
        print(f"Lỗi: {exc}", file=sys.stderr)
        return 1
    finally:
        conn.close()

    print(
        "Seed demo OK: "
        f"users_created={counts['users_created']}, "
        f"candidates_created={counts['candidates_created']}, "
        f"predictions_created={counts['predictions_created']}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
