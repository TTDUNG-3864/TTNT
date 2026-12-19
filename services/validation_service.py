"""Dịch vụ kiểm tra hợp lệ đầu vào phía server (strict int64, range, enum, allowed keys)."""
from __future__ import annotations

import re

import ai_model

VALID_REVIEW_STATUSES: tuple[str, ...] = (
    "pending_review",
    "reviewed",
    "shortlisted",
    "rejected_manual",
)

VALID_PREDICTED_LABELS: tuple[str, ...] = ("0", "1")

CANDIDATE_ALLOWED_FIELDS: set[str] = {
    "candidate_code",
    "display_name",
    "education_level",
    "experience_years",
    "previous_companies",
    "interview_score",
    "skill_score",
    "personality_score",
    "notes",
    "csrf_token",
}

REVIEW_ALLOWED_FIELDS: set[str] = {
    "review_status",
    "notes",
    "csrf_token",
}

LIST_ALLOWED_QUERY_PARAMS: set[str] = {
    "q",
    "predicted_label",
    "review_status",
    "page",
}

LOGIN_ALLOWED_FIELDS: set[str] = {
    "username",
    "password",
    "csrf_token",
}

CSRF_ONLY_ALLOWED_FIELDS: set[str] = {
    "csrf_token",
}

_CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f]")
_NOTES_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]")


_CANDIDATE_CODE_RE = re.compile(r"[A-Za-z0-9_-]{3,20}", re.ASCII)
_STRICT_UINT_RE = re.compile(r"[0-9]+", re.ASCII)
_INT64_MIN = -(2**63)
_INT64_MAX = 2**63 - 1

_FEATURE_FIELD_MAP: list[tuple[str, str, str]] = [
    ("education_level", "EducationLevel", "Mã học vấn"),
    ("experience_years", "ExperienceYears", "Số năm kinh nghiệm"),
    ("previous_companies", "PreviousCompanies", "Số công ty từng làm"),
    ("interview_score", "InterviewScore", "Điểm phỏng vấn"),
    ("skill_score", "SkillScore", "Điểm kỹ năng"),
    ("personality_score", "PersonalityScore", "Điểm tính cách"),
]


class ValidationError(Exception):
    """Ngoại lệ kiểm tra hợp lệ đầu vào (HTTP 400)."""

    def __init__(
        self,
        field_errors: dict[str, str] | None = None,
        message: str = "Dữ liệu đầu vào không hợp lệ.",
        unexpected_fields: bool = False,
    ) -> None:
        super().__init__(message)
        self.field_errors: dict[str, str] = dict(field_errors or {})
        self.message: str = message
        self.unexpected_fields: bool = unexpected_fields


def validate_allowed_keys(mapping, allowed_keys: set[str]) -> None:
    """Từ chối trường lặp hoặc trường ngoài danh sách cho phép (HTTP 400)."""
    if mapping is None:
        return
    if hasattr(mapping, "getlist"):
        repeated = [key for key in mapping.keys() if len(mapping.getlist(key)) > 1]
        if repeated:
            raise ValidationError(
                field_errors={k: "Trường dữ liệu bị gửi lặp lại." for k in repeated},
                message="Yêu cầu chứa trường dữ liệu bị gửi lặp lại.",
                unexpected_fields=True,
            )
    extra = set(mapping.keys()) - allowed_keys
    if extra:
        raise ValidationError(
            field_errors={},
            message="Yêu cầu chứa tham số không nằm trong hợp đồng cho phép.",
            unexpected_fields=True,
        )


def parse_strict_int(raw, field_name: str, lo: int, hi: int) -> int:
    """Chỉ nhận str ASCII toàn chữ số [0-9]+, kiểm tra biên [lo, hi] và int64."""
    if not isinstance(raw, str):
        raise ValidationError(
            field_errors={field_name: "Giá trị phải là chuỗi số nguyên hợp lệ."},
            message=f"Trường {field_name} không hợp lệ.",
        )
    if _CONTROL.search(raw):
        raise ValidationError(
            field_errors={field_name: "Giá trị chứa ký tự không hợp lệ."},
            message=f"Trường {field_name} chứa ký tự không hợp lệ.",
        )

    s = raw.strip()
    if not s:
        raise ValidationError(
            field_errors={field_name: "Trường này là bắt buộc."},
            message=f"Thiếu giá trị cho trường {field_name}.",
        )

    if len(s) > 20 or not _STRICT_UINT_RE.fullmatch(s):
        raise ValidationError(
            field_errors={
                field_name: f"Phải là số nguyên không âm trong khoảng [{lo}, {hi}]."
            },
            message=f"Trường {field_name} phải là số nguyên hợp lệ.",
        )

    val = int(s)
    if val < lo or val > hi or val < _INT64_MIN or val > _INT64_MAX:
        raise ValidationError(
            field_errors={
                field_name: f"Giá trị phải là số nguyên từ {lo} đến {hi}."
            },
            message=f"Trường {field_name} nằm ngoài miền [{lo}, {hi}].",
        )

    return val


def validate_candidate_input(form_data) -> dict:
    """Kiểm tra toàn bộ đầu vào tạo hồ sơ mô phỏng + 6 thuộc tính V1."""
    validate_allowed_keys(form_data, CANDIDATE_ALLOWED_FIELDS)

    field_errors: dict[str, str] = {}

    raw_code = form_data.get("candidate_code")
    candidate_code = ""
    if not isinstance(raw_code, str) or _CONTROL.search(raw_code):
        field_errors["candidate_code"] = "Mã hồ sơ không hợp lệ."
    else:
        candidate_code = raw_code.strip()
        if not candidate_code:
            field_errors["candidate_code"] = "Vui lòng nhập mã hồ sơ (3–20 ký tự)."
        elif not _CANDIDATE_CODE_RE.fullmatch(candidate_code):
            field_errors["candidate_code"] = (
                "Mã hồ sơ phải dài 3–20 ký tự và chỉ gồm chữ cái ASCII, chữ số, '_' hoặc '-'."
            )

    raw_name = form_data.get("display_name")
    display_name = ""
    if not isinstance(raw_name, str) or _CONTROL.search(raw_name):
        field_errors["display_name"] = "Tên hiển thị mô phỏng không hợp lệ."
    else:
        display_name = raw_name.strip()
        if not (2 <= len(display_name) <= 100):
            field_errors["display_name"] = (
                "Tên hiển thị mô phỏng phải dài từ 2 đến 100 ký tự."
            )

    feature_values: dict[str, int] = {}
    observed_ranges = ai_model.META["observed_ranges"]
    for snake_key, meta_col, _label_vi in _FEATURE_FIELD_MAP:
        lo, hi = observed_ranges[meta_col]
        raw_val = form_data.get(snake_key)
        if raw_val is None:
            field_errors[snake_key] = f"Vui lòng nhập số nguyên từ {lo} đến {hi}."
            continue
        try:
            feature_values[snake_key] = parse_strict_int(raw_val, snake_key, int(lo), int(hi))
        except ValidationError as exc:
            field_errors[snake_key] = exc.field_errors.get(
                snake_key, f"Giá trị phải là số nguyên từ {lo} đến {hi}."
            )

    raw_notes = form_data.get("notes", "")
    notes = ""
    if not isinstance(raw_notes, str) or _NOTES_CONTROL.search(raw_notes):
        field_errors["notes"] = "Ghi chú chứa dữ liệu không hợp lệ."
    else:
        notes = raw_notes.strip()
        if len(notes) > 1000:
            field_errors["notes"] = "Ghi chú không được vượt quá 1.000 ký tự."

    if field_errors:
        raise ValidationError(
            field_errors=field_errors,
            message=f"Có {len(field_errors)} trường thông tin chưa hợp lệ. Vui lòng kiểm tra lại.",
            unexpected_fields=False,
        )

    return {
        "candidate_code": candidate_code,
        "display_name": display_name,
        **feature_values,
        "notes": notes,
    }


def validate_review_input(form_data) -> dict:
    """Kiểm tra đầu vào cập nhật trạng thái xét duyệt HR và ghi chú."""
    validate_allowed_keys(form_data, REVIEW_ALLOWED_FIELDS)

    field_errors: dict[str, str] = {}

    raw_status = form_data.get("review_status")
    review_status = ""
    if not isinstance(raw_status, str) or _CONTROL.search(raw_status):
        field_errors["review_status"] = "Trạng thái xét duyệt không hợp lệ."
    else:
        review_status = raw_status.strip()
        if review_status not in VALID_REVIEW_STATUSES:
            field_errors["review_status"] = (
                "Trạng thái xét duyệt phải thuộc danh sách chuẩn của hệ thống."
            )

    raw_notes = form_data.get("notes", "")
    notes = ""
    if not isinstance(raw_notes, str) or _NOTES_CONTROL.search(raw_notes):
        field_errors["notes"] = "Ghi chú HR chứa ký tự không hợp lệ."
    else:
        notes = raw_notes.strip()
        if len(notes) > 1000:
            field_errors["notes"] = "Ghi chú HR không được vượt quá 1.000 ký tự."

    if field_errors:
        raise ValidationError(
            field_errors=field_errors,
            message="Thông tin cập nhật xét duyệt HR chưa hợp lệ.",
            unexpected_fields=False,
        )

    return {
        "review_status": review_status,
        "notes": notes,
    }


def validate_list_filters(query_args) -> dict:
    """Kiểm tra tham số truy vấn lọc và phân trang danh sách hồ sơ (GET /candidates)."""
    validate_allowed_keys(query_args, LIST_ALLOWED_QUERY_PARAMS)

    raw_q = query_args.get("q", "")
    if not isinstance(raw_q, str) or _CONTROL.search(raw_q):
        raise ValidationError(
            field_errors={"q": "Từ khóa tìm kiếm không hợp lệ."},
            message="Từ khóa tìm kiếm không hợp lệ.",
        )
    q = raw_q.strip()
    if len(q) > 100:
        raise ValidationError(
            field_errors={"q": "Từ khóa tìm kiếm tối đa 100 ký tự."},
            message="Từ khóa tìm kiếm vượt quá 100 ký tự.",
        )

    raw_label = query_args.get("predicted_label", "")
    if not isinstance(raw_label, str) or _CONTROL.search(raw_label):
        raise ValidationError(
            field_errors={"predicted_label": "Bộ lọc nhãn dự đoán không hợp lệ."},
            message="Bộ lọc nhãn dự đoán không hợp lệ.",
        )
    predicted_label = raw_label.strip()
    if predicted_label not in ("", *VALID_PREDICTED_LABELS):
        raise ValidationError(
            field_errors={"predicted_label": "Giá trị nhãn dự đoán phải là 0 hoặc 1."},
            message="Bộ lọc nhãn dự đoán không hợp lệ.",
        )

    raw_status = query_args.get("review_status", "")
    if not isinstance(raw_status, str) or _CONTROL.search(raw_status):
        raise ValidationError(
            field_errors={"review_status": "Bộ lọc trạng thái xét duyệt không hợp lệ."},
            message="Bộ lọc trạng thái xét duyệt không hợp lệ.",
        )
    review_status = raw_status.strip()
    if review_status not in ("", *VALID_REVIEW_STATUSES):
        raise ValidationError(
            field_errors={"review_status": "Trạng thái xét duyệt lọc không hợp lệ."},
            message="Bộ lọc trạng thái xét duyệt không hợp lệ.",
        )

    page = 1
    if "page" in query_args:
        raw_page = query_args.get("page", "")
        if not isinstance(raw_page, str) or _CONTROL.search(raw_page):
            raise ValidationError(
                field_errors={"page": "Số trang không hợp lệ."},
                message="Tham số phân trang không hợp lệ.",
            )
        if raw_page.strip() != "":
            page = parse_strict_int(raw_page, "page", 1, 100_000)

    return {
        "q": q,
        "predicted_label": predicted_label,
        "review_status": review_status,
        "page": page,
    }
