"""Blueprint xác thực: điều hướng trang chủ (/), đăng nhập (/login), đăng xuất (/logout)."""
from __future__ import annotations

import logging
import secrets

from flask import (
    Blueprint,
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
from services import auth_service
from services.validation_service import (
    CSRF_ONLY_ALLOWED_FIELDS,
    LOGIN_ALLOWED_FIELDS,
    ValidationError,
    validate_allowed_keys,
)

logger = logging.getLogger(__name__)

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/", methods=["GET"])
def index():
    """Điểm vào ứng dụng: chuyển hướng sang /dashboard nếu đã đăng nhập, ngược lại /login."""
    if g.get("current_user") is not None:
        return redirect(url_for("dashboard.index"))
    session.clear()
    return redirect(url_for("auth.login"))


@auth_bp.route("/login", methods=["GET", "POST"])
@csrf_required
def login():
    """Đăng nhập tài khoản nội bộ HR / Admin bằng mật khẩu băm + CSRF."""
    if request.method == "GET":
        if g.get("current_user") is not None:
            return redirect(url_for("dashboard.index"))
        return render_template("login.html", username_value="", error_message=None)

    try:
        validate_allowed_keys(request.form, LOGIN_ALLOWED_FIELDS)
    except ValidationError as exc:
        return (
            render_template(
                "errors/400.html",
                error_title="Yêu cầu đăng nhập không hợp lệ (400)",
                error_message=exc.message,
            ),
            400,
        )

    raw_username = request.form.get("username", "")
    raw_password = request.form.get("password", "")
    username_value = raw_username.strip() if isinstance(raw_username, str) else ""

    try:
        user = auth_service.authenticate_user(get_db(), raw_username, raw_password)
    except auth_service.AuthError as exc:
        safe_username = "".join(
            ch if ch.isprintable() and ch not in "\r\n\t" else "?"
            for ch in username_value[:50]
        )
        logger.warning("Đăng nhập thất bại cho tài khoản '%s'.", safe_username)
        return (
            render_template(
                "login.html",
                username_value=username_value,
                error_message=exc.message,
            ),
            401,
        )

    session.clear()
    session.permanent = True
    session["user_id"] = user["id"]
    session["_csrf_token"] = secrets.token_urlsafe(32)
    flash(f"Đăng nhập thành công với tài khoản {user['username']}.", "success")
    return redirect(url_for("dashboard.index"))


@auth_bp.route("/logout", methods=["POST"])
@login_required
@csrf_required
def logout():
    """Đăng xuất an toàn qua POST có CSRF; xóa toàn bộ session."""
    try:
        validate_allowed_keys(request.form, CSRF_ONLY_ALLOWED_FIELDS)
    except ValidationError as exc:
        return (
            render_template(
                "errors/400.html",
                error_title="Yêu cầu không hợp lệ (400)",
                error_message=exc.message,
            ),
            400,
        )

    session.clear()
    flash("Đã đăng xuất khỏi hệ thống.", "info")
    return redirect(url_for("auth.login"))
