"""Application Factory và điểm vào Flask cho DecisionTree_Recruitment (Phase 13)."""
from __future__ import annotations

from datetime import datetime
import logging
import os
import tempfile
from pathlib import Path
from typing import Callable

from flask import Flask, g, render_template, request, session
import pandas as pd

import ai_model
from config import (
    CONFIG_MAP,
    DEFAULT_RUNTIME_DB_PATH,
    parse_bool_env,
    parse_bool_value,
    resolve_model_path,
)
from database import db as db_ext
from database import seed as db_seed
from routes import analysis_bp, auth_bp, candidates_bp, dashboard_bp
from routes.decorators import get_csrf_token
from services import auth_service
from services.candidate_service import REVIEW_STATUS_META

logger = logging.getLogger(__name__)


def is_ai_available(app: Flask) -> bool:
    """Kiểm tra bộ dự đoán AI có được bật và sẵn sàng trong app hiện tại hay không."""
    return bool(
        app.config.get("AI_INTEGRATION_ENABLED")
        and app.extensions.get("ai_predictor") is not None
    )


def _format_dt_vi(value: str | None) -> str:
    if not value or not isinstance(value, str):
        return "—"
    raw = value.strip()
    if not raw:
        return "—"
    try:
        normalized = raw[:-1] + "+00:00" if raw.endswith("Z") else raw
        dt = datetime.fromisoformat(normalized)
        return dt.strftime("%d/%m/%Y %H:%M UTC")
    except ValueError:
        return raw


def _review_status_label(value: str | None) -> str:
    if not value:
        return "—"
    return REVIEW_STATUS_META.get(str(value), str(value))


def create_app(
    config_name: str | None = None,
    test_config: dict | None = None,
    predictor: Callable[[pd.DataFrame], list[str]] | None = None,
) -> Flask:
    """Khởi tạo ứng dụng Flask theo môi trường với kiểm soát cô lập DB và AI V1."""
    resolved_name = (
        config_name or os.environ.get("APP_ENV") or "development"
    ).strip().lower()
    if resolved_name not in CONFIG_MAP:
        raise ValueError(
            f"Cấu hình không hợp lệ: '{resolved_name}'. "
            f"Các giá trị cho phép: {', '.join(CONFIG_MAP.keys())}."
        )

    config_cls = CONFIG_MAP[resolved_name]

    app = Flask(__name__, instance_relative_config=False)
    app.config.from_object(config_cls)

    if resolved_name in ("development", "production"):
        app.config["DATABASE_PATH"] = os.environ.get("DB_PATH") or str(
            DEFAULT_RUNTIME_DB_PATH
        )
        default_secure = "1" if resolved_name == "production" else "0"
        app.config["SESSION_COOKIE_SECURE"] = (
            os.environ.get("SESSION_COOKIE_SECURE", default_secure) == "1"
        )

    app.config["SECRET_KEY"] = config_cls.resolve_secret_key()

    config_overrides = dict(test_config or {})
    config_predictor = config_overrides.pop("PREDICTOR", None)
    load_real_model_raw = config_overrides.pop("LOAD_REAL_MODEL", False)
    load_real_model = (
        False
        if load_real_model_raw is None
        else parse_bool_value(load_real_model_raw, "LOAD_REAL_MODEL")
    )
    effective_predictor = predictor if predictor is not None else config_predictor
    if config_overrides.get("TESTING", config_cls.TESTING) is not config_cls.TESTING:
        raise RuntimeError("Không thể đổi chế độ TESTING qua test_config.")

    has_ai_override = "AI_INTEGRATION_ENABLED" in config_overrides
    if has_ai_override:
        config_overrides["AI_INTEGRATION_ENABLED"] = parse_bool_value(
            config_overrides["AI_INTEGRATION_ENABLED"],
            "AI_INTEGRATION_ENABLED",
        )

    has_model_path_override = "MODEL_PATH" in config_overrides
    if has_model_path_override:
        if config_overrides["MODEL_PATH"] is None:
            raise RuntimeError("MODEL_PATH không được là None.")
        config_overrides["MODEL_PATH"] = resolve_model_path(
            config_overrides["MODEL_PATH"]
        )

    if config_overrides:
        app.config.update(config_overrides)

    if not has_ai_override:
        if resolved_name in ("development", "production"):
            app.config["AI_INTEGRATION_ENABLED"] = parse_bool_env(
                "AI_INTEGRATION_ENABLED",
                True,
            )
        else:
            app.config["AI_INTEGRATION_ENABLED"] = bool(
                app.config.get("AI_INTEGRATION_ENABLED", True)
            )

    if not has_model_path_override:
        raw_model_path = os.environ.get("MODEL_PATH") or app.config.get("MODEL_PATH")
        app.config["MODEL_PATH"] = resolve_model_path(raw_model_path)

    model_path = str(app.config["MODEL_PATH"])

    if app.config.get("TESTING"):
        db_path = str(app.config.get("DATABASE_PATH") or "").strip()
        if (
            not db_path
            or db_path == ":memory:"
            or db_path.startswith("file::memory:")
            or (db_path.startswith("file:") and "mode=memory" in db_path.lower())
        ):
            raise RuntimeError(
                "TestingConfig yêu cầu DATABASE_PATH là đường dẫn tệp tạm hợp lệ "
                "(không cho phép ':memory:')."
            )
        target = Path(db_path)
        runtime = Path(os.environ.get("DB_PATH") or DEFAULT_RUNTIME_DB_PATH)
        temp_root = Path(tempfile.gettempdir()).resolve()
        resolved = target.resolve()
        if (
            not target.is_absolute()
            or resolved in {DEFAULT_RUNTIME_DB_PATH.resolve(), runtime.resolve()}
            or not resolved.parent.is_relative_to(temp_root)
            or resolved.parent == temp_root
            or resolved != target
            or ":" in target.name
        ):
            raise RuntimeError("TestingConfig yêu cầu đường dẫn riêng trong vùng tạm.")

    if effective_predictor is not None:
        if not app.config.get("TESTING"):
            raise RuntimeError(
                "Chỉ được phép truyền predictor khi TESTING=True và dùng cơ sở dữ liệu tạm."
            )
        if not callable(effective_predictor):
            raise RuntimeError("Predictor được truyền vào phải là một callable.")
        if load_real_model:
            raise RuntimeError(
                "Không thể truyền đồng thời predictor và LOAD_REAL_MODEL=True trong TestingConfig."
            )

    if app.config.get("TESTING"):
        # Chỉ tiếp nhận thư mục mới, do fixture cha quản lý và dọn dẹp.
        try:
            resolved.parent.mkdir(mode=0o700, exist_ok=False)
        except OSError as exc:
            raise RuntimeError("Thư mục DB kiểm thử phải mới và thuộc fixture tạm.") from exc
        app.config["DATABASE_PATH"] = str(resolved)
        if effective_predictor is not None:
            app.extensions["ai_predictor"] = effective_predictor
            app.extensions["ai_status"] = "ready"
            app.extensions["ai_load_error"] = None
        elif load_real_model and app.config["AI_INTEGRATION_ENABLED"]:
            app.extensions["ai_predictor"] = ai_model.load_predictor(model_path)
            app.extensions["ai_status"] = "ready"
            app.extensions["ai_load_error"] = None
        else:
            app.extensions["ai_predictor"] = None
            app.extensions["ai_status"] = (
                "unavailable" if app.config["AI_INTEGRATION_ENABLED"] else "disabled"
            )
            app.extensions["ai_load_error"] = None
    elif not app.config["AI_INTEGRATION_ENABLED"]:
        app.extensions["ai_predictor"] = None
        app.extensions["ai_status"] = "disabled"
        app.extensions["ai_load_error"] = None
        logger.info("Tích hợp mô hình AI V1 đang tắt theo cấu hình AI_INTEGRATION_ENABLED.")
    elif resolved_name == "production":
        # Production fail-fast: không khởi động hoặc suy luận giả khi nạp mô hình thất bại.
        try:
            app.extensions["ai_predictor"] = ai_model.load_predictor(model_path)
            app.extensions["ai_status"] = "ready"
            app.extensions["ai_load_error"] = None
        except Exception as exc:
            logger.exception("Không thể nạp mô hình AI V1 trong môi trường production.")
            raise RuntimeError(
                "ProductionConfig không thể khởi động vì nạp mô hình AI V1 thất bại."
            ) from exc
    else:
        # Development: ghi log lỗi và chuyển sang trạng thái load_failed (HTTP 503 khi POST).
        try:
            app.extensions["ai_predictor"] = ai_model.load_predictor(model_path)
            app.extensions["ai_status"] = "ready"
            app.extensions["ai_load_error"] = None
        except Exception:
            logger.exception("Không thể nạp mô hình AI V1 trong môi trường development.")
            app.extensions["ai_predictor"] = None
            app.extensions["ai_status"] = "load_failed"
            app.extensions["ai_load_error"] = (
                "Không thể tải mô hình Decision Tree V1. Kiểm tra tệp mô hình và cấu hình môi trường."
            )

    app.extensions["ai_meta"] = ai_model.META

    db_ext.init_app(app)
    db_seed.register_cli_commands(app)

    app.jinja_env.globals["csrf_token"] = get_csrf_token
    app.add_template_filter(_format_dt_vi, name="format_dt_vi")
    app.add_template_filter(_review_status_label, name="review_status_label")

    @app.context_processor
    def inject_shared_context() -> dict:
        return {
            "current_user": g.get("current_user"),
            "REVIEW_STATUS_META": REVIEW_STATUS_META,
        }

    @app.before_request
    def load_current_user() -> None:
        if request.endpoint == "static":
            g.current_user = None
            return

        user_id = session.get("user_id")
        if user_id is None:
            g.current_user = None
            return

        if not isinstance(user_id, int) or isinstance(user_id, bool):
            session.clear()
            g.current_user = None
            return

        user = auth_service.get_active_user_by_id(db_ext.get_db(), user_id)
        if user is None:
            session.clear()
            g.current_user = None
            return

        g.current_user = user

    @app.after_request
    def apply_security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "img-src 'self'; "
            "style-src 'self'; "
            "script-src 'self'; "
            "object-src 'none'; "
            "frame-ancestors 'none'; "
            "base-uri 'self'; "
            "form-action 'self'"
        )
        if request.endpoint != "static":
            response.headers["Cache-Control"] = (
                "no-store, no-cache, must-revalidate, private"
            )
            response.headers["Pragma"] = "no-cache"
            response.headers["Expires"] = "0"
        return response

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(candidates_bp)
    app.register_blueprint(analysis_bp)

    @app.errorhandler(400)
    def handle_400(_error):
        return (
            render_template(
                "errors/400.html",
                error_title="Yêu cầu không hợp lệ (400)",
                error_message="Dữ liệu hoặc tham số gửi lên không đúng định dạng yêu cầu.",
            ),
            400,
        )

    @app.errorhandler(401)
    def handle_401(_error):
        return (
            render_template(
                "errors/401.html",
                error_title="Chưa xác thực hợp lệ (401)",
                error_message="Thông tin đăng nhập không hợp lệ hoặc phiên đã hết hạn.",
            ),
            401,
        )

    @app.errorhandler(403)
    def handle_403(_error):
        return (
            render_template(
                "errors/403.html",
                error_title="Truy cập bị từ chối (403)",
                error_message="Bạn không có quyền thực hiện thao tác này hoặc mã CSRF không hợp lệ.",
            ),
            403,
        )

    @app.errorhandler(404)
    def handle_404(_error):
        return (
            render_template(
                "errors/404.html",
                error_title="Không tìm thấy trang hoặc hồ sơ (404)",
                error_message="Đường dẫn hoặc mã hồ sơ bạn yêu cầu không tồn tại trong hệ thống.",
            ),
            404,
        )

    @app.errorhandler(500)
    def handle_500(error):
        logger.exception("Lỗi hệ thống nội bộ (500): %s", error)
        conn = g.get("db")
        if conn is not None and getattr(conn, "in_transaction", False):
            conn.rollback()
        return (
            render_template(
                "errors/500.html",
                error_title="Lỗi xử lý nội bộ (500)",
                error_message="Đã xảy ra sự cố ngoài dự kiến trên máy chủ. Vui lòng thử lại sau.",
            ),
            500,
        )

    @app.errorhandler(503)
    def handle_503(_error):
        return (
            render_template(
                "errors/503.html",
                error_title="Dịch vụ tạm chưa khả dụng (503)",
                error_message="Chức năng dự đoán AI hiện đang tắt hoặc chưa sẵn sàng.",
            ),
            503,
        )

    return app


if __name__ == "__main__":
    flask_app = create_app()
    port = int(os.environ.get("PORT", 5000))
    flask_app.run(host="127.0.0.1", port=port, debug=False)
