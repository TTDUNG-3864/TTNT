"""Các decorator bảo vệ xác thực, phân quyền và CSRF cho Flask routes."""
from __future__ import annotations

import functools
import hmac
import secrets

from flask import abort, flash, g, redirect, request, session, url_for


def get_csrf_token() -> str:
    """Lấy CSRF token trong session hoặc khởi tạo khi render biểu mẫu."""
    token = session.get("_csrf_token")
    if not isinstance(token, str) or not token or not token.isascii():
        token = secrets.token_urlsafe(32)
        session["_csrf_token"] = token
    return token


def validate_csrf_token() -> bool:
    """Kiểm tra chặt CSRF token trên POST (không tự tạo token khi kiểm tra)."""
    session_token = session.get("_csrf_token")
    if not isinstance(session_token, str) or not session_token or not session_token.isascii():
        return False

    submitted_list = request.form.getlist("csrf_token")
    if len(submitted_list) != 1:
        return False

    submitted = submitted_list[0]
    if not isinstance(submitted, str) or not submitted or not submitted.isascii():
        return False

    return hmac.compare_digest(submitted, session_token)


def login_required(view):
    """Yêu cầu phiên đăng nhập hợp lệ với tài khoản đang hoạt động (is_active == 1)."""

    @functools.wraps(view)
    def wrapped(*args, **kwargs):
        if g.get("current_user") is None:
            flash("Vui lòng đăng nhập để truy cập chức năng hệ thống.", "warning")
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)

    return wrapped


def csrf_required(view):
    """Kiểm tra CSRF token hợp lệ trên mọi HTTP POST; vi phạm trả 403 Forbidden."""

    @functools.wraps(view)
    def wrapped(*args, **kwargs):
        if request.method == "POST" and not validate_csrf_token():
            abort(403)
        return view(*args, **kwargs)

    return wrapped
