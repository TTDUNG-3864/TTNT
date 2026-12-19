"""Cấu hình môi trường cho ứng dụng Flask DecisionTree_Recruitment."""
from __future__ import annotations

from datetime import timedelta
import logging
import os
from pathlib import Path
import secrets

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_RUNTIME_DB_PATH = BASE_DIR / "database" / "recruitment_demo.db"
DEFAULT_MODEL_PATH = BASE_DIR / "models" / "decision_tree_entropy_sk172.pkl"

_TRUE_VALUES = frozenset({"1", "true", "yes", "on"})
_FALSE_VALUES = frozenset({"0", "false", "no", "off"})


def parse_bool_value(raw: object, name: str) -> bool:
    """Chuẩn hóa giá trị boolean cấu hình; ném RuntimeError nếu sai định dạng."""
    if isinstance(raw, bool):
        return raw
    if isinstance(raw, str):
        normalized = raw.strip().lower()
        if normalized in _TRUE_VALUES:
            return True
        if normalized in _FALSE_VALUES:
            return False
    raise RuntimeError(
        f"Giá trị cấu hình boolean không hợp lệ cho '{name}'; "
        "chấp nhận bool hoặc '1'/'0'/'true'/'false'/'yes'/'no'/'on'/'off'."
    )


def parse_bool_env(name: str, default: bool) -> bool:
    """Đọc biến môi trường boolean theo tên, dùng giá trị mặc định nếu chưa khai báo."""
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return default
    return parse_bool_value(raw, name)


def resolve_model_path(raw_path: str | Path | None) -> str:
    """Chuẩn hóa MODEL_PATH, phân giải đường dẫn tương đối theo BASE_DIR và chặn chuỗi rỗng."""
    if raw_path is None:
        return str(DEFAULT_MODEL_PATH)
    if isinstance(raw_path, Path):
        text = str(raw_path).strip()
    elif isinstance(raw_path, str):
        text = raw_path.strip()
    else:
        raise RuntimeError("MODEL_PATH phải là đường dẫn chuỗi hoặc pathlib.Path hợp lệ.")

    if not text:
        raise RuntimeError("MODEL_PATH không được để trống.")

    candidate = Path(text)
    if not candidate.is_absolute():
        candidate = BASE_DIR / candidate
    return str(candidate.resolve())


class Config:
    """Cấu hình nền dùng chung cho các môi trường."""

    DEBUG = False
    TESTING = False
    SECRET_KEY: str | None = None
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "0") == "1"
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    SESSION_REFRESH_EACH_REQUEST = True
    AI_INTEGRATION_ENABLED = True
    MODEL_PATH = resolve_model_path(os.environ.get("MODEL_PATH") or DEFAULT_MODEL_PATH)
    DATABASE_PATH = os.environ.get("DB_PATH") or str(DEFAULT_RUNTIME_DB_PATH)

    @classmethod
    def resolve_secret_key(cls) -> str:
        raise NotImplementedError("Subclasses must implement resolve_secret_key().")


class DevelopmentConfig(Config):
    """Cấu hình phát triển/demo cục bộ với tích hợp mô hình Decision Tree V1."""

    DEBUG = False
    TESTING = False
    AI_INTEGRATION_ENABLED = True

    @classmethod
    def resolve_secret_key(cls) -> str:
        secret = os.environ.get("SECRET_KEY", "")
        if len(secret) >= 32:
            return secret
        logger.warning(
            "SECRET_KEY chưa được cấu hình hoặc ngắn hơn 32 ký tự trong môi trường "
            "development; tạo khóa tạm thời trong RAM (session sẽ mất hiệu lực khi "
            "khởi động lại tiến trình)."
        )
        return secrets.token_hex(32)


class TestingConfig(Config):
    """Cấu hình kiểm thử tự động (chỉ nhận DB tệp tạm và test predictor inject)."""

    DEBUG = False
    TESTING = True
    AI_INTEGRATION_ENABLED = True
    SESSION_COOKIE_SECURE = False
    DATABASE_PATH = ""

    @classmethod
    def resolve_secret_key(cls) -> str:
        test_secret = os.environ.get("TEST_SECRET_KEY", "")
        if test_secret:
            return test_secret
        return secrets.token_hex(32)


class ProductionConfig(Config):
    """Cấu hình chạy chặt (yêu cầu SECRET_KEY >= 32 ký tự và nạp AI fail-fast khi bật)."""

    DEBUG = False
    TESTING = False
    AI_INTEGRATION_ENABLED = True
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "1") == "1"

    @classmethod
    def resolve_secret_key(cls) -> str:
        secret = os.environ.get("SECRET_KEY", "")
        if len(secret) < 32:
            raise RuntimeError(
                "ProductionConfig yêu cầu biến môi trường SECRET_KEY có độ dài tối thiểu 32 ký tự."
            )
        return secret


CONFIG_MAP: dict[str, type[Config]] = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
