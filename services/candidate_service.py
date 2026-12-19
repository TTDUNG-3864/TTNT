"""Dịch vụ nghiệp vụ quản lý hồ sơ ứng viên mô phỏng, dashboard và xét duyệt HR."""
from __future__ import annotations

import sqlite3

from database.repositories import CandidateRepository, DashboardRepository
from services import ai_service


class DuplicateCodeError(Exception):
    """Ném ra khi candidate_code bị trùng không phân biệt hoa thường (HTTP 400)."""


class NotFoundError(Exception):
    """Ném ra khi hồ sơ không tồn tại trong SQLite (HTTP 404)."""


class ForbiddenError(Exception):
    """Ném ra khi tài khoản hiện tại không đủ quyền thực hiện thao tác (HTTP 403)."""


REVIEW_STATUS_META: dict[str, str] = {
    "pending_review": "Chờ HR xem xét",
    "reviewed": "Đã xem xét",
    "shortlisted": "Đạt vòng sơ tuyển",
    "rejected_manual": "Không tiếp tục",
}

_FEATURE_DISPLAY_SPECS: list[tuple[str, str, str]] = [
    ("education_level", "EducationLevel", "Mã học vấn"),
    ("experience_years", "ExperienceYears", "Số năm kinh nghiệm"),
    ("previous_companies", "PreviousCompanies", "Số công ty từng làm"),
    ("interview_score", "InterviewScore", "Điểm phỏng vấn"),
    ("skill_score", "SkillScore", "Điểm kỹ năng"),
    ("personality_score", "PersonalityScore", "Điểm tính cách"),
]


def build_features_display(candidate: dict) -> list[dict]:
    """Chuẩn bị 6 thuộc tính đầu vào đúng thứ tự metadata để render result/detail."""
    items: list[dict] = []
    for key, meta_name, label_vi in _FEATURE_DISPLAY_SPECS:
        value = int(candidate[key])
        display_value = f"Mã {value}" if key == "education_level" else str(value)
        items.append(
            {
                "key": key,
                "meta_name": meta_name,
                "label_vi": label_vi,
                "value": value,
                "display_value": display_value,
            }
        )
    return items


def can_user_delete(candidate: dict, current_user: dict | None) -> bool:
    """Kiểm tra quyền xóa hồ sơ: admin xóa mọi hồ sơ; hr chỉ xóa hồ sơ do mình tạo."""
    if not candidate or not current_user:
        return False
    if current_user.get("is_active") != 1:
        return False
    if current_user.get("role") == "admin":
        return True
    created_by = candidate.get("created_by")
    return created_by is not None and created_by == current_user.get("id")


def create_and_predict_candidate_with_result(
    conn: sqlite3.Connection,
    validated_data: dict,
    current_user_id: int,
    predictor,
) -> tuple[int, dict]:
    """Kiểm tra trùng mã -> gọi AI dự đoán trước -> lưu nguyên tử candidates + predictions -> trả (id, result)."""
    if CandidateRepository.candidate_code_exists(conn, validated_data["candidate_code"]):
        raise DuplicateCodeError(
            "Mã hồ sơ đã tồn tại trong hệ thống (không phân biệt chữ hoa/thường)."
        )

    prediction = ai_service.predict_candidate(predictor, validated_data)

    candidate_data = {
        "candidate_code": validated_data["candidate_code"],
        "display_name": validated_data["display_name"],
        "education_level": validated_data["education_level"],
        "experience_years": validated_data["experience_years"],
        "previous_companies": validated_data["previous_companies"],
        "interview_score": validated_data["interview_score"],
        "skill_score": validated_data["skill_score"],
        "personality_score": validated_data["personality_score"],
        "notes": validated_data["notes"],
        "created_by": current_user_id,
    }
    prediction_data = {
        "predicted_label": prediction["predicted_label"],
        "label_text": prediction["label_text"],
        "model_version": prediction["model_version"],
        "model_name": prediction["model_name"],
        "model_sha256": prediction["model_sha256"],
        "predicted_by": current_user_id,
    }

    try:
        candidate_id = CandidateRepository.create_candidate_with_prediction(
            conn, candidate_data, prediction_data
        )
    except sqlite3.IntegrityError as exc:
        if CandidateRepository.candidate_code_exists(conn, validated_data["candidate_code"]):
            raise DuplicateCodeError(
                "Mã hồ sơ đã tồn tại trong hệ thống (không phân biệt chữ hoa/thường)."
            ) from exc
        raise

    return candidate_id, prediction


def create_and_predict_candidate(
    conn: sqlite3.Connection,
    validated_data: dict,
    current_user_id: int,
    predictor,
) -> int:
    """Giữ hợp đồng trả về candidate_id; ủy quyền cho create_and_predict_candidate_with_result()."""
    candidate_id, _prediction = create_and_predict_candidate_with_result(
        conn, validated_data, current_user_id, predictor
    )
    return candidate_id


def get_dashboard_summary(conn: sqlite3.Connection) -> dict:
    """Trả dữ liệu KPI tổng hợp và 5 hồ sơ mới nhất cho Dashboard."""
    return DashboardRepository.get_dashboard_summary(conn)


def list_candidates(
    conn: sqlite3.Connection,
    filters: dict,
    per_page: int = 6,
) -> dict:
    """Truy vấn danh sách hồ sơ theo bộ lọc và phân trang."""
    return CandidateRepository.list_candidates(
        conn,
        q=filters.get("q", ""),
        predicted_label=filters.get("predicted_label", ""),
        review_status=filters.get("review_status", ""),
        page=filters.get("page", 1),
        per_page=per_page,
    )


_SQLITE_INT64_MAX = 9223372036854775807


def _is_valid_sqlite_id(value: int) -> bool:
    return (
        isinstance(value, int)
        and not isinstance(value, bool)
        and 1 <= value <= _SQLITE_INT64_MAX
    )


def get_candidate_detail(conn: sqlite3.Connection, candidate_id: int) -> dict:
    """Lấy chi tiết hồ sơ JOIN 1:1 với dự đoán; ném NotFoundError nếu không tồn tại."""
    if not _is_valid_sqlite_id(candidate_id):
        raise NotFoundError("Không tìm thấy hồ sơ ứng viên mô phỏng.")
    candidate = CandidateRepository.get_candidate_by_id(conn, candidate_id)
    if candidate is None:
        raise NotFoundError("Không tìm thấy hồ sơ ứng viên mô phỏng.")
    return candidate


def update_candidate_review(
    conn: sqlite3.Connection,
    candidate_id: int,
    review_status: str,
    notes: str,
) -> None:
    """Cập nhật độc lập trạng thái xét duyệt HR và ghi chú (không sửa predictions)."""
    if not _is_valid_sqlite_id(candidate_id):
        raise NotFoundError("Không tìm thấy hồ sơ ứng viên mô phỏng.")
    updated = CandidateRepository.update_candidate_review(
        conn, candidate_id, review_status, notes
    )
    if not updated:
        raise NotFoundError("Không tìm thấy hồ sơ ứng viên mô phỏng.")


def delete_candidate(
    conn: sqlite3.Connection,
    candidate_id: int,
    current_user: dict,
) -> str:
    """Kiểm tra tồn tại + quyền xóa rồi xóa hồ sơ (cascade predictions)."""
    if not _is_valid_sqlite_id(candidate_id):
        raise NotFoundError("Không tìm thấy hồ sơ ứng viên mô phỏng.")
    candidate = CandidateRepository.get_candidate_by_id(conn, candidate_id)
    if candidate is None:
        raise NotFoundError("Không tìm thấy hồ sơ ứng viên mô phỏng.")
    if not can_user_delete(candidate, current_user):
        raise ForbiddenError("Bạn không có quyền xóa hồ sơ do người khác tạo.")
    deleted = CandidateRepository.delete_candidate(conn, candidate_id)
    if not deleted:
        raise NotFoundError("Không tìm thấy hồ sơ ứng viên mô phỏng.")
    return str(candidate["candidate_code"])
