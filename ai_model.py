"""Điểm vào duy nhất cho nạp, xác thực và suy luận mô hình Decision Tree V1."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import logging
import math
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.tree import DecisionTreeClassifier

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parent
META: dict[str, Any] = json.loads(
    (ROOT / "models/model_metadata.json").read_text(encoding="utf8")
)

# Giới hạn kích thước tệp pickle hợp lệ (10 MB) để tránh đọc tệp bất thường vào RAM.
MAX_MODEL_FILE_BYTES = 10 * 1024 * 1024


class ModelError(RuntimeError):
    """Lỗi nền tảng cho quá trình nạp hoặc suy luận mô hình AI."""


class ModelLoadError(ModelError):
    """Ném ra khi tệp mô hình bị thiếu, hỏng, sai SHA-256 hoặc không khớp metadata."""


class ModelValidationError(ValueError):
    """Ném ra khi DataFrame đầu vào vi phạm lược đồ 6 đặc trưng của mô hình V1."""


@dataclass(frozen=True)
class PredictionResult:
    """Kết quả suy luận có cấu trúc từ mô hình Decision Tree V1."""

    prediction: int
    predicted_label: str
    per_class_probabilities: dict[str, float] | None
    model_version: str | None
    model_name: str | None
    model_sha256: str | None
    prediction_status: str = "success"

    def to_dict(self) -> dict[str, Any]:
        """Chuyển kết quả suy luận sang dictionary tuần tự hóa được."""
        return {
            "prediction": self.prediction,
            "predicted_label": self.predicted_label,
            "per_class_probabilities": (
                dict(self.per_class_probabilities)
                if self.per_class_probabilities is not None
                else None
            ),
            "model_version": self.model_version,
            "model_name": self.model_name,
            "model_sha256": self.model_sha256,
            "prediction_status": self.prediction_status,
        }


def _is_non_bool_int(value: Any) -> bool:
    """Kiểm tra giá trị là số nguyên (Python int hoặc NumPy integer) và không phải bool."""
    return isinstance(value, (int, np.integer)) and not isinstance(value, (bool, np.bool_))


def _extract_class_mapping(
    model: Any,
    meta: dict[str, Any],
) -> list[tuple[int, str]]:
    """Trích xuất và xác thực ánh xạ (mã lớp, tên nhãn) theo đúng thứ tự model.classes_."""
    try:
        raw_classes = list(model.classes_)
    except (AttributeError, TypeError, ValueError) as exc:
        raise ModelLoadError("Không thể đọc thuộc tính classes_ từ mô hình.") from exc

    expected_labels = meta.get("labels")
    if not isinstance(expected_labels, dict) or len(raw_classes) != len(expected_labels):
        raise ModelLoadError("Số lượng lớp trong model.classes_ không khớp metadata.")

    mapping: list[tuple[int, str]] = []
    seen_codes: set[int] = set()
    for cls_val in raw_classes:
        if not _is_non_bool_int(cls_val):
            raise ModelLoadError(
                f"Giá trị lớp trong model.classes_ phải là số nguyên, nhận {type(cls_val).__name__}."
            )
        code = int(cls_val)
        if code in seen_codes:
            raise ModelLoadError("Thuộc tính model.classes_ chứa giá trị lớp trùng lặp.")
        code_str = str(code)
        if code_str not in expected_labels:
            raise ModelLoadError(f"Mã lớp '{code_str}' không có trong metadata labels.")
        seen_codes.add(code)
        mapping.append((code, str(expected_labels[code_str])))

    return mapping


def _resolve_raw_model_path(model_path: str | Path | None) -> Path:
    """Chuẩn hóa đường dẫn tệp mô hình truyền vào load_model/load_predictor."""
    if model_path is None:
        return ROOT / str(META["path"])
    if isinstance(model_path, Path):
        if not str(model_path).strip():
            raise ModelLoadError("Đường dẫn tệp mô hình không được để trống.")
        return model_path
    if isinstance(model_path, str):
        stripped = model_path.strip()
        if not stripped:
            raise ModelLoadError("Đường dẫn tệp mô hình không được để trống.")
        return Path(stripped)
    raise ModelLoadError("Đường dẫn tệp mô hình phải là chuỗi hoặc pathlib.Path.")


def validate(frame: pd.DataFrame, meta: dict[str, Any] = META) -> None:
    """Xác thực DataFrame đầu vào có đúng 6 cột int64, không rỗng và nằm trong miền quan sát."""
    if (
        not isinstance(frame, pd.DataFrame)
        or frame.empty
        or list(frame.columns) != meta["features"]
    ):
        raise ModelValidationError("Cần đủ sáu cột đúng thứ tự và ít nhất một dòng")
    for col in meta["features"]:
        lo, hi = meta["observed_ranges"][col]
        s = frame[col]
        if s.dtype != meta["dtype"] or not s.between(lo, hi).all():
            raise ModelValidationError(f"{col} phải là số nguyên int64 trong [{lo}, {hi}]")


def load_model(model_path: str | Path | None = None) -> DecisionTreeClassifier:
    """Nạp mô hình DecisionTreeClassifier V1 sau khi kiểm tra đường dẫn, kích thước, phiên bản và SHA-256."""
    path = _resolve_raw_model_path(model_path)

    if sklearn.__version__ != META["versions"]["sklearn"]:
        raise ModelLoadError("Phiên bản scikit-learn khác môi trường đã kiểm thử")

    try:
        if not path.is_file():
            raise ModelLoadError(f"Không tìm thấy tệp mô hình hợp lệ: {path.name}")
        file_size = path.stat().st_size
        if file_size > MAX_MODEL_FILE_BYTES:
            raise ModelLoadError(
                f"Kích thước tệp mô hình vượt quá giới hạn {MAX_MODEL_FILE_BYTES} bytes."
            )
        raw_bytes = path.read_bytes()
    except ModelLoadError:
        raise
    except OSError as exc:
        raise ModelLoadError(f"Không thể đọc tệp mô hình: {path.name}") from exc

    # Xác minh SHA-256 trước khi giải tuần tự hóa pickle để chặn tệp bị sửa đổi/không tin cậy.
    actual_sha256 = hashlib.sha256(raw_bytes).hexdigest()
    if actual_sha256 != META["sha256"]:
        raise ModelLoadError("Sai SHA-256 mô hình")

    try:
        model = joblib.load(path)
    except Exception as exc:
        raise ModelLoadError("Không thể giải tuần tự hóa (unpickle) tệp mô hình.") from exc

    try:
        if not isinstance(model, DecisionTreeClassifier):
            raise ModelLoadError("Đối tượng mô hình không phải DecisionTreeClassifier.")
        if model.get_params() != META["params"]:
            raise ModelLoadError("Tham số siêu hình (params) không khớp metadata.")
        if model.n_features_in_ != len(META["features"]):
            raise ModelLoadError("Số lượng đặc trưng n_features_in_ không khớp metadata.")
        if list(model.feature_names_in_) != META["features"]:
            raise ModelLoadError("Tên và thứ tự đặc trưng feature_names_in_ không khớp metadata.")
        if (model.get_depth(), model.get_n_leaves()) != (META["depth"], META["leaves"]):
            raise ModelLoadError("Cấu trúc cây (depth, leaves) không khớp metadata.")
        _extract_class_mapping(model, META)
    except ModelLoadError:
        raise
    except (AttributeError, TypeError, ValueError) as exc:
        raise ModelLoadError("Mô hình không khớp metadata.") from exc

    return model


def predict(model: DecisionTreeClassifier, frame: pd.DataFrame) -> list[str]:
    """Dự đoán nhãn văn bản ('Not Hired'/'Hired') cho một hoặc nhiều dòng đã qua validate()."""
    validate(frame)
    return [META["labels"][str(int(label))] for label in model.predict(frame)]


class DecisionTreePredictor:
    """Bộ dự đoán Decision Tree V1 giữ một instance mô hình duy nhất trong vòng đời ứng dụng."""

    def __init__(
        self,
        model: DecisionTreeClassifier,
        meta: dict[str, Any] = META,
        model_path: str | Path | None = None,
    ) -> None:
        self.model = model
        self.meta = meta
        self.model_path = Path(model_path) if model_path is not None else None
        try:
            if not callable(getattr(model, "predict", None)):
                raise ModelLoadError("Mô hình không cung cấp phương thức predict().")
            self.class_mapping: list[tuple[int, str]] = _extract_class_mapping(model, meta)
        except ModelLoadError:
            raise
        except (AttributeError, TypeError, ValueError) as exc:
            raise ModelLoadError("Không thể khởi tạo DecisionTreePredictor từ mô hình.") from exc

        self._code_to_label: dict[int, str] = dict(self.class_mapping)

    def __call__(self, frame: pd.DataFrame) -> list[str]:
        """Tương thích giao diện Callable[[pd.DataFrame], list[str]]."""
        return predict(self.model, frame)

    def predict_structured(self, frame: pd.DataFrame) -> PredictionResult:
        """Suy luận một hồ sơ và trả về PredictionResult kèm xác suất phân lớp theo model.classes_."""
        validate(frame, self.meta)
        if len(frame) != 1:
            raise ModelValidationError(
                "predict_structured() chỉ chấp nhận DataFrame có đúng 1 dòng."
            )

        try:
            raw_preds = self.model.predict(frame)
            pred_arr = np.asarray(raw_preds)
        except Exception as exc:
            raise ModelError("Lỗi thực thi model.predict().") from exc

        if pred_arr.shape != (1,):
            raise ModelError(f"Kích thước đầu ra predict() không hợp lệ: {pred_arr.shape}.")

        # Kiểm tra phần tử gốc trước khi ép int để chặn bool/float lọt qua.
        raw_pred_val = raw_preds[0] if not isinstance(raw_preds, np.ndarray) else pred_arr[0]
        if not _is_non_bool_int(raw_pred_val):
            raise ModelError(
                f"Nhãn dự đoán từ model.predict() phải là số nguyên, nhận {type(raw_pred_val).__name__}."
            )

        pred_code = int(raw_pred_val)
        if pred_code not in self._code_to_label:
            raise ModelError(f"Nhãn dự đoán {pred_code} không thuộc model.classes_.")
        pred_label = self._code_to_label[pred_code]

        per_class_probabilities: dict[str, float] | None = None
        if hasattr(self.model, "predict_proba"):
            try:
                raw_proba = self.model.predict_proba(frame)
            except Exception as exc:
                raise ModelError("Lỗi thực thi model.predict_proba().") from exc

            try:
                proba_arr = np.asarray(raw_proba)
            except Exception as exc:
                raise ModelError("Không thể đọc mảng xác suất từ predict_proba().") from exc

            expected_shape = (1, len(self.class_mapping))
            if proba_arr.shape != expected_shape:
                raise ModelError(
                    f"Kích thước predict_proba() không hợp lệ: nhận {proba_arr.shape}, kỳ vọng {expected_shape}."
                )

            # Ánh xạ xác suất động theo đúng thứ tự model.classes_ (không mặc định index 0 là Hired).
            probs: dict[str, float] = {}
            for idx, (_cls_code, label_text) in enumerate(self.class_mapping):
                if isinstance(raw_proba, np.ndarray):
                    raw_val = raw_proba[0, idx]
                else:
                    try:
                        raw_val = raw_proba[0][idx]
                    except (TypeError, IndexError, KeyError):
                        raw_val = proba_arr[0, idx]

                if isinstance(raw_val, (bool, np.bool_)) or not isinstance(
                    raw_val, (int, float, np.integer, np.floating)
                ):
                    raise ModelError(
                        f"Giá trị xác suất không hợp lệ cho lớp '{label_text}': {type(raw_val).__name__}."
                    )
                prob_float = float(raw_val)
                if not math.isfinite(prob_float) or not (0.0 <= prob_float <= 1.0):
                    raise ModelError(
                        f"Giá trị xác suất ngoài phạm vi [0.0, 1.0] cho lớp '{label_text}'."
                    )
                probs[label_text] = prob_float
            per_class_probabilities = probs

        raw_version = self.meta.get("model_version")
        raw_sha256 = self.meta.get("sha256")
        if self.model_path is not None:
            model_name: str | None = self.model_path.name
        elif self.meta.get("path"):
            model_name = Path(str(self.meta["path"])).name
        else:
            model_name = None

        return PredictionResult(
            prediction=pred_code,
            predicted_label=pred_label,
            per_class_probabilities=per_class_probabilities,
            model_version=str(raw_version) if raw_version is not None else None,
            model_name=model_name,
            model_sha256=str(raw_sha256) if raw_sha256 is not None else None,
            prediction_status="success",
        )


def load_predictor(model_path: str | Path | None = None) -> DecisionTreePredictor:
    """Nạp mô hình V1 và trả về DecisionTreePredictor dùng một lần cho vòng đời ứng dụng."""
    resolved_path = _resolve_raw_model_path(model_path)
    model = load_model(resolved_path)
    predictor = DecisionTreePredictor(model=model, meta=META, model_path=resolved_path)
    logger.info(
        "Đã nạp bộ dự đoán DecisionTreePredictor %s (%s).",
        META.get("model_version", "V1"),
        resolved_path.name,
    )
    return predictor
