"""Các Repository truy vấn SQLite tham số hóa hoàn toàn cho users, candidates, predictions và dashboard."""

from __future__ import annotations

import math
import sqlite3
from typing import Any

VALID_REVIEW_STATUSES = (
    "pending_review",
    "reviewed",
    "shortlisted",
    "rejected_manual",
)

DEFAULT_MODEL_VERSION = "V1"
DEFAULT_MODEL_NAME = "decision_tree_entropy_sk172.pkl"
DEFAULT_MODEL_SHA256 = (
    "a5ca4e3107223c05f02075975abad4991ece4559195b67cc3076249be191490f"
)


_SQLITE_MAX_INT = 9223372036854775807


def _is_valid_sqlite_id(value: int) -> bool:
    """Kiểm tra khóa chính SQLite dương hợp lệ (1 .. 2^63-1, loại trừ bool)."""
    return isinstance(value, int) and not isinstance(value, bool) and 1 <= value <= _SQLITE_MAX_INT


def escape_like_pattern(value: str) -> str:
    """Escape ký tự đại diện LIKE ('\\\\', '%', '_') để tìm kiếm an toàn."""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class UserRepository:
    """Truy vấn bảng users."""

    @staticmethod
    def get_by_id(conn: sqlite3.Connection, user_id: int) -> dict[str, Any] | None:
        if not _is_valid_sqlite_id(user_id):
            return None
        row = conn.execute(
            """
            SELECT id, username, password_hash, role, is_active, created_at, updated_at
            FROM users
            WHERE id = ?;
            """,
            (user_id,),
        ).fetchone()
        return dict(row) if row is not None else None

    @staticmethod
    def get_by_username(
        conn: sqlite3.Connection, username: str
    ) -> dict[str, Any] | None:
        row = conn.execute(
            """
            SELECT id, username, password_hash, role, is_active, created_at, updated_at
            FROM users
            WHERE username = ?;
            """,
            (username,),
        ).fetchone()
        return dict(row) if row is not None else None

    @staticmethod
    def create_user(
        conn: sqlite3.Connection,
        username: str,
        password_hash: str,
        role: str = "hr",
        is_active: int = 1,
    ) -> int:
        with conn:
            cur = conn.execute(
                """
                INSERT INTO users (username, password_hash, role, is_active)
                VALUES (?, ?, ?, ?);
                """,
                (username, password_hash, role, is_active),
            )
            return int(cur.lastrowid)

    @staticmethod
    def set_active_status(
        conn: sqlite3.Connection, user_id: int, is_active: int
    ) -> bool:
        if not _is_valid_sqlite_id(user_id):
            return False
        with conn:
            cur = conn.execute(
                """
                UPDATE users
                SET is_active = ?,
                    updated_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now')
                WHERE id = ?;
                """,
                (is_active, user_id),
            )
            return cur.rowcount > 0


class CandidateRepository:
    """Truy vấn và giao dịch nguyên tử trên candidates & predictions (1:1)."""

    @staticmethod
    def candidate_code_exists(conn: sqlite3.Connection, candidate_code: str) -> bool:
        row = conn.execute(
            "SELECT 1 FROM candidates WHERE candidate_code = ? COLLATE NOCASE LIMIT 1;",
            (candidate_code,),
        ).fetchone()
        return row is not None

    @staticmethod
    def create_candidate_with_prediction(
        conn: sqlite3.Connection,
        candidate_data: dict[str, Any],
        prediction_data: dict[str, Any],
    ) -> int:
        """Ghi nguyên tử candidate (review_status='pending_review') + prediction trong 1 transaction."""
        with conn:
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
                    created_by
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending_review', ?, ?);
                """,
                (
                    candidate_data["candidate_code"],
                    candidate_data["display_name"],
                    candidate_data["education_level"],
                    candidate_data["experience_years"],
                    candidate_data["previous_companies"],
                    candidate_data["interview_score"],
                    candidate_data["skill_score"],
                    candidate_data["personality_score"],
                    candidate_data.get("notes", ""),
                    candidate_data.get("created_by"),
                ),
            )
            candidate_id = int(cur.lastrowid)
            conn.execute(
                """
                INSERT INTO predictions (
                    candidate_id,
                    predicted_label,
                    label_text,
                    model_version,
                    model_name,
                    model_sha256,
                    predicted_by
                ) VALUES (?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    candidate_id,
                    prediction_data["predicted_label"],
                    prediction_data["label_text"],
                    prediction_data.get("model_version", DEFAULT_MODEL_VERSION),
                    prediction_data.get("model_name", DEFAULT_MODEL_NAME),
                    prediction_data.get("model_sha256", DEFAULT_MODEL_SHA256),
                    prediction_data.get("predicted_by"),
                ),
            )
        return candidate_id

    @staticmethod
    def list_candidates(
        conn: sqlite3.Connection,
        q: str = "",
        predicted_label: str = "",
        review_status: str = "",
        page: int = 1,
        per_page: int = 6,
    ) -> dict[str, Any]:
        safe_per_page = min(max(1, int(per_page)), _SQLITE_MAX_INT)
        requested_page = int(page)

        where_clauses: list[str] = []
        params: list[Any] = []

        q_clean = q.strip() if isinstance(q, str) else ""
        if q_clean:
            pattern = f"%{escape_like_pattern(q_clean)}%"
            where_clauses.append(
                "(py_lower(c.candidate_code) LIKE py_lower(?) ESCAPE '\\' "
                "OR py_lower(c.display_name) LIKE py_lower(?) ESCAPE '\\')"
            )
            params.extend([pattern, pattern])

        pred_clean = (
            str(predicted_label).strip() if predicted_label is not None else ""
        )
        if pred_clean in ("0", "1"):
            where_clauses.append("p.predicted_label = ?")
            params.append(int(pred_clean))
        elif pred_clean != "":
            raise ValueError(f"Giá trị predicted_label không hợp lệ: {predicted_label!r}")

        status_clean = review_status.strip() if isinstance(review_status, str) else ""
        if status_clean:
            if status_clean not in VALID_REVIEW_STATUSES:
                raise ValueError(f"Giá trị review_status không hợp lệ: {review_status!r}")
            where_clauses.append("c.review_status = ?")
            params.append(status_clean)

        where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

        total_all = int(
            conn.execute(
                """
                SELECT COUNT(*)
                FROM candidates c
                INNER JOIN predictions p ON p.candidate_id = c.id;
                """
            ).fetchone()[0]
        )

        total_filtered = int(
            conn.execute(
                f"""
                SELECT COUNT(*)
                FROM candidates c
                INNER JOIN predictions p ON p.candidate_id = c.id
                {where_sql};
                """,
                tuple(params),
            ).fetchone()[0]
        )

        total_pages = max(1, math.ceil(total_filtered / safe_per_page))
        safe_page = max(1, min(requested_page, total_pages))
        offset = (safe_page - 1) * safe_per_page

        rows = conn.execute(
            f"""
            SELECT
                c.id,
                c.candidate_code,
                c.display_name,
                c.education_level,
                c.experience_years,
                c.previous_companies,
                c.interview_score,
                c.skill_score,
                c.personality_score,
                c.review_status,
                c.notes,
                c.created_by,
                u.username AS created_by_username,
                c.created_at,
                c.updated_at,
                p.predicted_label,
                p.label_text
            FROM candidates c
            INNER JOIN predictions p ON p.candidate_id = c.id
            LEFT JOIN users u ON u.id = c.created_by
            {where_sql}
            ORDER BY c.created_at DESC, c.id DESC
            LIMIT ? OFFSET ?;
            """,
            tuple([*params, safe_per_page, offset]),
        ).fetchall()

        return {
            "items": [dict(row) for row in rows],
            "total_filtered": total_filtered,
            "total_all": total_all,
            "page": safe_page,
            "per_page": safe_per_page,
            "total_pages": total_pages,
        }

    @staticmethod
    def get_candidate_by_id(
        conn: sqlite3.Connection, candidate_id: int
    ) -> dict[str, Any] | None:
        if not _is_valid_sqlite_id(candidate_id):
            return None
        row = conn.execute(
            """
            SELECT
                c.id,
                c.candidate_code,
                c.display_name,
                c.education_level,
                c.experience_years,
                c.previous_companies,
                c.interview_score,
                c.skill_score,
                c.personality_score,
                c.review_status,
                c.notes,
                c.created_by,
                u.username AS created_by_username,
                c.created_at,
                c.updated_at,
                p.predicted_label,
                p.label_text,
                p.model_version,
                p.model_name,
                p.model_sha256,
                p.predicted_at,
                p.predicted_by,
                pu.username AS predicted_by_username
            FROM candidates c
            INNER JOIN predictions p ON p.candidate_id = c.id
            LEFT JOIN users u ON u.id = c.created_by
            LEFT JOIN users pu ON pu.id = p.predicted_by
            WHERE c.id = ?;
            """,
            (candidate_id,),
        ).fetchone()
        return dict(row) if row is not None else None

    @staticmethod
    def update_candidate_review(
        conn: sqlite3.Connection,
        candidate_id: int,
        review_status: str,
        notes: str,
    ) -> bool:
        """Cập nhật review_status, notes và updated_at; tuyệt đối không sửa predictions."""
        if not _is_valid_sqlite_id(candidate_id):
            return False
        with conn:
            cur = conn.execute(
                """
                UPDATE candidates
                SET review_status = ?,
                    notes = ?,
                    updated_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now')
                WHERE id = ?;
                """,
                (review_status, notes, candidate_id),
            )
            return cur.rowcount > 0

    @staticmethod
    def delete_candidate(conn: sqlite3.Connection, candidate_id: int) -> bool:
        """Xóa candidate (predictions tự xóa theo ON DELETE CASCADE)."""
        if not _is_valid_sqlite_id(candidate_id):
            return False
        with conn:
            cur = conn.execute(
                "DELETE FROM candidates WHERE id = ?;",
                (candidate_id,),
            )
            return cur.rowcount > 0


class DashboardRepository:
    """Truy vấn thống kê KPI và danh sách hồ sơ gần nhất cho Dashboard."""

    @staticmethod
    def _calc_rate(count: int, total: int) -> float:
        if total <= 0:
            return 0.0
        return round((count * 100.0) / total, 1)

    @classmethod
    def get_dashboard_summary(
        cls, conn: sqlite3.Connection, recent_limit: int = 5
    ) -> dict[str, Any]:
        row = conn.execute(
            """
            SELECT
                COUNT(*) AS total_candidates,
                COALESCE(SUM(CASE WHEN p.predicted_label = 1 THEN 1 ELSE 0 END), 0) AS hired_count,
                COALESCE(SUM(CASE WHEN p.predicted_label = 0 THEN 1 ELSE 0 END), 0) AS not_hired_count,
                COALESCE(SUM(CASE WHEN c.review_status = 'pending_review' THEN 1 ELSE 0 END), 0) AS pending_count,
                COALESCE(SUM(CASE WHEN c.review_status = 'reviewed' THEN 1 ELSE 0 END), 0) AS reviewed_count,
                COALESCE(SUM(CASE WHEN c.review_status = 'shortlisted' THEN 1 ELSE 0 END), 0) AS shortlisted_count,
                COALESCE(SUM(CASE WHEN c.review_status = 'rejected_manual' THEN 1 ELSE 0 END), 0) AS rejected_manual_count
            FROM candidates c
            INNER JOIN predictions p ON p.candidate_id = c.id;
            """
        ).fetchone()

        total = int(row["total_candidates"])
        hired = int(row["hired_count"])
        not_hired = int(row["not_hired_count"])
        pending = int(row["pending_count"])
        reviewed = int(row["reviewed_count"])
        shortlisted = int(row["shortlisted_count"])
        rejected_manual = int(row["rejected_manual_count"])

        recent_rows = conn.execute(
            """
            SELECT
                c.id,
                c.candidate_code,
                c.display_name,
                c.education_level,
                c.experience_years,
                c.review_status,
                c.created_at,
                p.predicted_label,
                p.label_text
            FROM candidates c
            INNER JOIN predictions p ON p.candidate_id = c.id
            ORDER BY c.created_at DESC, c.id DESC
            LIMIT ?;
            """,
            (min(max(0, int(recent_limit)), _SQLITE_MAX_INT),),
        ).fetchall()

        return {
            "total_candidates": total,
            "hired_count": hired,
            "not_hired_count": not_hired,
            "pending_count": pending,
            "reviewed_count": reviewed,
            "shortlisted_count": shortlisted,
            "rejected_manual_count": rejected_manual,
            "hired_rate": cls._calc_rate(hired, total),
            "not_hired_rate": cls._calc_rate(not_hired, total),
            "pending_rate": cls._calc_rate(pending, total),
            "reviewed_rate": cls._calc_rate(reviewed, total),
            "shortlisted_rate": cls._calc_rate(shortlisted, total),
            "rejected_manual_rate": cls._calc_rate(rejected_manual, total),
            "recent_candidates": [dict(r) for r in recent_rows],
        }
