"""Blueprint quản lý hồ sơ ứng viên mô phỏng, kết quả dự đoán và xét duyệt HR."""
from __future__ import annotations

import logging
import sqlite3

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from database.db import get_db
from routes.decorators import csrf_required, login_required
from services import ai_service, candidate_service
from services.validation_service import (
    CANDIDATE_ALLOWED_FIELDS,
    CSRF_ONLY_ALLOWED_FIELDS,
    ValidationError,
    validate_allowed_keys,
    validate_candidate_input,
    validate_list_filters,
    validate_review_input,
)

logger = logging.getLogger(__name__)

candidates_bp = Blueprint("candidates", __name__)

_SQLITE_INT64_MAX = 9223372036854775807


def _ensure_valid_candidate_id(candidate_id: int) -> None:
    if (
        not isinstance(candidate_id, int)
        or isinstance(candidate_id, bool)
        or candidate_id < 1
        or candidate_id > _SQLITE_INT64_MAX
    ):
        abort(404)


def _extract_candidate_form_values(form_data) -> dict[str, str]:
    values: dict[str, str] = {}
    for key in CANDIDATE_ALLOWED_FIELDS - {"csrf_token"}:
        raw = form_data.get(key)
        if isinstance(raw, str):
            values[key] = raw.strip()
    return values


def _resolve_prediction_context(
    candidate_id: int, candidate: dict
) -> tuple[dict[str, float] | None, str]:
    """Lấy xác suất nút lá và trạng thái suy luận từ session PRG (nếu khớp ID) hoặc tính lại chỉ đọc."""
    last_res = session.get("last_prediction_result")
    if isinstance(last_res, dict) and last_res.get("candidate_id") == candidate_id:
        raw_probs = last_res.get("per_class_probabilities")
        per_class_probabilities = (
            raw_probs if isinstance(raw_probs, dict) else None
        )
        raw_status = last_res.get("prediction_status")
        prediction_status = (
            raw_status.strip()
            if isinstance(raw_status, str) and raw_status.strip()
            else "success"
        )
        return per_class_probabilities, prediction_status

    predictor = (
        current_app.extensions.get("ai_predictor")
        if current_app.config.get("AI_INTEGRATION_ENABLED")
        else None
    )
    per_class_probabilities = ai_service.get_candidate_probabilities(
        predictor, candidate
    )
    return per_class_probabilities, "success"


@candidates_bp.route("/candidates/new", methods=["GET", "POST"])
@login_required
@csrf_required
def new_candidate():
    """Trang nhập hồ sơ 6 thuộc tính và kích hoạt dự đoán mô phỏng V1."""
    ai_available = bool(
        current_app.config.get("AI_INTEGRATION_ENABLED")
        and current_app.extensions.get("ai_predictor") is not None
    )
    ai_status = current_app.extensions.get("ai_status")
    ai_load_error = current_app.extensions.get("ai_load_error")

    if request.method == "GET":
        return render_template(
            "candidates/new.html",
            form_values={},
            errors={},
            form_error_summary=None,
            ai_available=ai_available,
            ai_status=ai_status,
            ai_load_error=ai_load_error,
        )

    form_values = _extract_candidate_form_values(request.form)

    try:
        clean_data = validate_candidate_input(request.form)
    except ValidationError as exc:
        if exc.unexpected_fields:
            return (
                render_template(
                    "errors/400.html",
                    error_title="Yêu cầu tạo hồ sơ không hợp lệ (400)",
                    error_message=exc.message,
                ),
                400,
            )
        return (
            render_template(
                "candidates/new.html",
                form_values=form_values,
                errors=exc.field_errors,
                form_error_summary=exc.message,
                ai_available=ai_available,
                ai_status=ai_status,
                ai_load_error=ai_load_error,
            ),
            400,
        )

    predictor = (
        current_app.extensions.get("ai_predictor")
        if current_app.config.get("AI_INTEGRATION_ENABLED")
        else None
    )

    conn = get_db()
    try:
        new_id, prediction_result = candidate_service.create_and_predict_candidate_with_result(
            conn=conn,
            validated_data=clean_data,
            current_user_id=g.current_user["id"],
            predictor=predictor,
        )
    except candidate_service.DuplicateCodeError as exc:
        msg = str(exc)
        return (
            render_template(
                "candidates/new.html",
                form_values=form_values,
                errors={"candidate_code": msg},
                form_error_summary=msg,
                ai_available=ai_available,
                ai_status=ai_status,
                ai_load_error=ai_load_error,
            ),
            400,
        )
    except ai_service.PredictorUnavailableError as exc:
        logger.warning("Predictor unavailable on POST /candidates/new: %s", exc)
        return (
            render_template(
                "errors/503.html",
                error_title="Mô hình AI tạm chưa khả dụng (503)",
                error_message=ai_load_error or str(exc),
            ),
            503,
        )
    except (ai_service.PredictionInferenceError, ai_service.PredictionContractError) as exc:
        logger.error("AI prediction error on POST /candidates/new: %s", exc)
        return (
            render_template(
                "errors/500.html",
                error_title="Lỗi suy luận mô hình AI (500)",
                error_message=(
                    "Không thể hoàn tất dự đoán cho hồ sơ này. "
                    "Hệ thống không ghi dữ liệu dở dang vào cơ sở dữ liệu."
                ),
            ),
            500,
        )
    except sqlite3.Error as exc:
        logger.exception("Database error on POST /candidates/new: %s", exc)
        if conn.in_transaction:
            conn.rollback()
        return (
            render_template(
                "errors/500.html",
                error_title="Lỗi lưu trữ dữ liệu (500)",
                error_message=(
                    "Đã xảy ra sự cố khi lưu hồ sơ vào cơ sở dữ liệu. "
                    "Giao dịch đã được hoàn tác an toàn."
                ),
            ),
            500,
        )

    session["last_prediction_result"] = {
        "candidate_id": new_id,
        "per_class_probabilities": prediction_result.get("per_class_probabilities"),
        "prediction_status": prediction_result.get("prediction_status", "success"),
    }

    flash(
        f"Đã lưu hồ sơ {clean_data['candidate_code']} cùng nhãn dự đoán mô phỏng.",
        "success",
    )
    return redirect(url_for("candidates.candidate_result", candidate_id=new_id))


@candidates_bp.route("/candidates/<int:candidate_id>/result", methods=["GET"])
@login_required
def candidate_result(candidate_id: int):
    """Trang kết quả dự đoán mô phỏng (tuyệt đối không có % phù hợp)."""
    _ensure_valid_candidate_id(candidate_id)
    try:
        candidate = candidate_service.get_candidate_detail(get_db(), candidate_id)
    except candidate_service.NotFoundError:
        abort(404)

    features_display = candidate_service.build_features_display(candidate)
    per_class_probabilities, prediction_status = _resolve_prediction_context(
        candidate_id, candidate
    )
    return render_template(
        "candidates/result.html",
        candidate=candidate,
        features_display=features_display,
        per_class_probabilities=per_class_probabilities,
        prediction_status=prediction_status,
    )


@candidates_bp.route("/candidates", methods=["GET"])
@login_required
def list_candidates():
    """Danh sách hồ sơ có tìm kiếm, lọc theo nhãn/trạng thái và phân trang."""
    try:
        filters = validate_list_filters(request.args)
    except ValidationError as exc:
        return (
            render_template(
                "errors/400.html",
                error_title="Tham số lọc danh sách không hợp lệ (400)",
                error_message=exc.message,
            ),
            400,
        )

    result = candidate_service.list_candidates(get_db(), filters, per_page=6)
    items: list[dict] = []
    for row in result["items"]:
        item = dict(row)
        item["can_delete"] = candidate_service.can_user_delete(item, g.current_user)
        items.append(item)

    pagination = {
        "page": result["page"],
        "per_page": result["per_page"],
        "total_pages": result["total_pages"],
        "total_filtered": result["total_filtered"],
        "total_all": result["total_all"],
    }
    clean_filters = {
        "q": filters["q"],
        "predicted_label": filters["predicted_label"],
        "review_status": filters["review_status"],
    }
    return render_template(
        "candidates/list.html",
        items=items,
        pagination=pagination,
        filters=clean_filters,
    )


@candidates_bp.route("/candidates/<int:candidate_id>", methods=["GET"])
@login_required
def candidate_detail(candidate_id: int):
    """Trang chi tiết hồ sơ tách biệt nhãn AI chỉ đọc và biểu mẫu xét duyệt HR."""
    _ensure_valid_candidate_id(candidate_id)
    try:
        candidate = candidate_service.get_candidate_detail(get_db(), candidate_id)
    except candidate_service.NotFoundError:
        abort(404)

    features_display = candidate_service.build_features_display(candidate)
    can_delete = candidate_service.can_user_delete(candidate, g.current_user)
    per_class_probabilities, prediction_status = _resolve_prediction_context(
        candidate_id, candidate
    )
    review_values = {
        "review_status": candidate["review_status"],
        "notes": candidate["notes"],
    }
    return render_template(
        "candidates/detail.html",
        candidate=candidate,
        features_display=features_display,
        can_delete=can_delete,
        per_class_probabilities=per_class_probabilities,
        prediction_status=prediction_status,
        review_errors={},
        review_values=review_values,
    )


@candidates_bp.route("/candidates/<int:candidate_id>/review", methods=["POST"])
@login_required
@csrf_required
def review_candidate(candidate_id: int):
    """Cập nhật độc lập trạng thái xét duyệt HR và ghi chú."""
    _ensure_valid_candidate_id(candidate_id)
    conn = get_db()
    try:
        candidate = candidate_service.get_candidate_detail(conn, candidate_id)
    except candidate_service.NotFoundError:
        abort(404)

    try:
        clean_review = validate_review_input(request.form)
    except ValidationError as exc:
        if exc.unexpected_fields:
            return (
                render_template(
                    "errors/400.html",
                    error_title="Yêu cầu xét duyệt không hợp lệ (400)",
                    error_message=exc.message,
                ),
                400,
            )
        features_display = candidate_service.build_features_display(candidate)
        can_delete = candidate_service.can_user_delete(candidate, g.current_user)
        per_class_probabilities, prediction_status = _resolve_prediction_context(
            candidate_id, candidate
        )
        raw_status = request.form.get("review_status", "")
        raw_notes = request.form.get("notes", "")
        review_values = {
            "review_status": raw_status.strip() if isinstance(raw_status, str) else "",
            "notes": raw_notes.strip() if isinstance(raw_notes, str) else "",
        }
        return (
            render_template(
                "candidates/detail.html",
                candidate=candidate,
                features_display=features_display,
                can_delete=can_delete,
                per_class_probabilities=per_class_probabilities,
                prediction_status=prediction_status,
                review_errors=exc.field_errors,
                review_values=review_values,
            ),
            400,
        )

    try:
        candidate_service.update_candidate_review(
            conn=conn,
            candidate_id=candidate_id,
            review_status=clean_review["review_status"],
            notes=clean_review["notes"],
        )
    except candidate_service.NotFoundError:
        abort(404)

    flash("Đã cập nhật trạng thái xét duyệt HR và ghi chú cho hồ sơ.", "success")
    return redirect(url_for("candidates.candidate_detail", candidate_id=candidate_id))


@candidates_bp.route("/candidates/<int:candidate_id>/delete", methods=["POST"])
@login_required
@csrf_required
def delete_candidate(candidate_id: int):
    """Xóa hồ sơ theo phân quyền sở hữu/admin (cascade xóa predictions)."""
    _ensure_valid_candidate_id(candidate_id)
    try:
        validate_allowed_keys(request.form, CSRF_ONLY_ALLOWED_FIELDS)
    except ValidationError as exc:
        return (
            render_template(
                "errors/400.html",
                error_title="Yêu cầu xóa không hợp lệ (400)",
                error_message=exc.message,
            ),
            400,
        )

    try:
        deleted_code = candidate_service.delete_candidate(
            get_db(), candidate_id, g.current_user
        )
    except candidate_service.NotFoundError:
        abort(404)
    except candidate_service.ForbiddenError:
        abort(403)

    flash(f"Đã xóa hồ sơ {deleted_code} khỏi hệ thống.", "success")
    return redirect(url_for("candidates.list_candidates"))
