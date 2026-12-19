"""Dịch vụ xác thực người dùng nội bộ (HR / Admin) qua Werkzeug + SQLite."""
from __future__ import annotations

import sqlite3

from werkzeug.security import check_password_hash

from database.repositories import UserRepository

AUTH_GENERIC_ERROR_MESSAGE = (
    "Tên đăng nhập hoặc mật khẩu không hợp lệ, hoặc tài khoản đã bị vô hiệu hóa."
)


class AuthError(Exception):
    """Lỗi xác thực không tiết lộ thông tin tồn tại tài khoản (HTTP 401)."""

    def __init__(self, message: str = AUTH_GENERIC_ERROR_MESSAGE) -> None:
        super().__init__(message)
        self.message = message


def authenticate_user(conn: sqlite3.Connection, username: str, password: str) -> dict:
    """Xác thực username + password và trạng thái is_active == 1."""
    if not isinstance(username, str) or not isinstance(password, str):
        raise AuthError()
    if "\x00" in username or "\x00" in password:
        raise AuthError()

    cleaned_username = username.strip()
    if not (3 <= len(cleaned_username) <= 50):
        raise AuthError()
    if not (1 <= len(password) <= 128):
        raise AuthError()

    user = UserRepository.get_by_username(conn, cleaned_username)
    if user is None:
        raise AuthError()

    if not check_password_hash(user["password_hash"], password):
        raise AuthError()

    if user.get("is_active") != 1:
        raise AuthError()

    return user


_SQLITE_INT64_MAX = 9223372036854775807


def get_active_user_by_id(conn: sqlite3.Connection, user_id: int) -> dict | None:
    """Tải tài khoản theo ID và chỉ trả về khi tài khoản đang hoạt động (is_active == 1)."""
    if (
        not isinstance(user_id, int)
        or isinstance(user_id, bool)
        or user_id < 1
        or user_id > _SQLITE_INT64_MAX
    ):
        return None
    user = UserRepository.get_by_id(conn, user_id)
    if user is None or user.get("is_active") != 1:
        return None
    return user
