"""Lớp tích hợp AI (Adapter cho ai_model.py — Tích hợp Decision Tree V1 Giai đoạn 13)."""
from __future__ import annotations

import logging
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

import ai_model

logger = logging.getLogger(__name__)


class PredictorUnavailableError(RuntimeError):
    """Ném ra khi bộ dự đoán AI chưa khả dụng hoặc đã tắt (HTTP 503)."""


class PredictionInferenceError(RuntimeError):
    """Ném ra khi quá trình gọi hàm dự đoán gặp lỗi thực thi (HTTP 500)."""


class PredictionContractError(RuntimeError):
    """Ném ra khi đầu vào DataFrame hoặc đầu ra nhãn/xác suất vi phạm hợp đồng ai_model (HTTP 500)."""


FEATURE_COLUMN_MAP: list[tuple[str, str]] = [
    ("education_level", "EducationLevel"),
    ("experience_years", "ExperienceYears"),
    ("previous_companies", "PreviousCompanies"),
    ("interview_score", "InterviewScore"),
    ("skill_score", "SkillScore"),
    ("personality_score", "PersonalityScore"),
]

_LABEL_TO_INT: dict[str, int] = {
    label_text: int(code) for code, label_text in ai_model.META["labels"].items()
}
_VALID_LABELS: frozenset[str] = frozenset(("Not Hired", "Hired"))


def build_feature_frame(features_dict: dict) -> pd.DataFrame:
    """Tạo DataFrame 1 dòng đúng thứ tự 6 cột trong ai_model.META['features'] với dtype int64."""
    if not isinstance(features_dict, dict):
        raise PredictionContractError("Dữ liệu đầu vào dự đoán phải là dict hợp lệ.")

    row: dict[str, int] = {}
    for snake_key, meta_col in FEATURE_COLUMN_MAP:
        if snake_key not in features_dict:
            raise PredictionContractError(f"Thiếu thuộc tính đầu vào bắt buộc: {snake_key}.")
        val = features_dict[snake_key]
        if not isinstance(val, int) or isinstance(val, bool):
            raise PredictionContractError(f"Thuộc tính {snake_key} phải là số nguyên.")
        row[meta_col] = val

    try:
        frame = pd.DataFrame([row], columns=ai_model.META["features"], dtype="int64")
        ai_model.validate(frame)
    except Exception as exc:
        raise PredictionContractError(
            f"Dữ liệu đầu vào không đạt kiểm tra hợp đồng ai_model.validate(): {exc}"
        ) from exc

    return frame


def _validate_per_class_probabilities(raw_probs: Any) -> dict[str, float] | None:
    """Xác thực per_class_probabilities: None hoặc dict hợp lệ trong [0.0, 1.0]."""
    if raw_probs is None:
        return None
    if not isinstance(raw_probs, dict):
        raise PredictionContractError("per_class_probabilities phải là dict hoặc None.")
    if not set(raw_probs.keys()).issubset(_VALID_LABELS):
        raise PredictionContractError(
            "per_class_probabilities chứa nhãn lớp không hợp lệ."
        )

    cleaned: dict[str, float] = {}
    for label_key, prob_val in raw_probs.items():
        if isinstance(prob_val, bool) or not isinstance(
            prob_val, (int, float, np.integer, np.floating)
        ):
            raise PredictionContractError(
                "Giá trị xác suất lớp phải là số thực hợp lệ (không phải bool)."
            )
        prob_float = float(prob_val)
        if not math.isfinite(prob_float) or prob_float < 0.0 or prob_float > 1.0:
            raise PredictionContractError(
                "Giá trị xác suất lớp phải hữu hạn và nằm trong [0.0, 1.0]."
            )
        cleaned[str(label_key)] = prob_float
    return cleaned


def _resolve_model_metadata_field(structured: Any, attr_name: str, default_val: str) -> str:
    raw = getattr(structured, attr_name, None)
    if isinstance(raw, str) and raw.strip():
        return raw.strip()
    return default_val


def predict_candidate(
    predictor: Any,
    features_dict: dict,
) -> dict[str, Any]:
    """Thực thi dự đoán một hồ sơ qua DecisionTreePredictor hoặc callable kiểm thử."""
    if predictor is None:
        raise PredictorUnavailableError(
            "Mô hình AI V1 hiện chưa khả dụng hoặc đã tắt."
        )

    frame = build_feature_frame(features_dict)

    default_version = str(ai_model.META["model_version"])
    default_name = Path(str(ai_model.META["path"])).name
    default_sha256 = str(ai_model.META["sha256"])

    if hasattr(predictor, "predict_structured"):
        model_validation_err = getattr(ai_model, "ModelValidationError", ValueError)
        try:
            structured = predictor.predict_structured(frame)
        except (ValueError, model_validation_err) as exc:
            raise PredictionContractError(
                "Đầu vào hoặc hợp đồng dữ liệu mô hình AI không hợp lệ."
            ) from exc
        except Exception as exc:
            raise PredictionInferenceError(
                "Lỗi trong quá trình thực thi suy luận mô hình AI."
            ) from exc

        raw_prediction = getattr(structured, "prediction", None)
        if (
            isinstance(raw_prediction, bool)
            or not isinstance(raw_prediction, (int, np.integer))
            or int(raw_prediction) not in (0, 1)
        ):
            raise PredictionContractError(
                "Trường prediction từ mô hình phải là số nguyên 0 hoặc 1."
            )
        predicted_label = int(raw_prediction)

        label_text = getattr(structured, "predicted_label", None)
        if not isinstance(label_text, str) or label_text not in _VALID_LABELS:
            raise PredictionContractError(
                "Trường predicted_label phải là 'Not Hired' hoặc 'Hired'."
            )
        if _LABEL_TO_INT[label_text] != predicted_label:
            raise PredictionContractError(
                "Trường prediction và predicted_label không nhất quán với metadata."
            )

        per_class_probabilities = _validate_per_class_probabilities(
            getattr(structured, "per_class_probabilities", None)
        )

        raw_status = getattr(structured, "prediction_status", None)
        if not isinstance(raw_status, str) or not raw_status.strip():
            raise PredictionContractError(
                "Trường prediction_status phải là chuỗi không rỗng."
            )

        return {
            "predicted_label": predicted_label,
            "label_text": label_text,
            "per_class_probabilities": per_class_probabilities,
            "prediction_status": raw_status.strip(),
            "model_version": _resolve_model_metadata_field(
                structured, "model_version", default_version
            ),
            "model_name": _resolve_model_metadata_field(
                structured, "model_name", default_name
            ),
            "model_sha256": _resolve_model_metadata_field(
                structured, "model_sha256", default_sha256
            ),
        }

    try:
        result = predictor(frame)
    except Exception as exc:
        raise PredictionInferenceError(
            "Lỗi trong quá trình thực thi suy luận mô hình AI."
        ) from exc

    if (
        not isinstance(result, list)
        or len(result) != 1
        or not isinstance(result[0], str)
        or result[0] not in _VALID_LABELS
    ):
        raise PredictionContractError(
            "Đầu ra dự đoán phải là list gồm đúng 1 nhãn ('Not Hired' hoặc 'Hired')."
        )

    label_text = result[0]
    predicted_label = _LABEL_TO_INT[label_text]

    return {
        "predicted_label": predicted_label,
        "label_text": label_text,
        "per_class_probabilities": None,
        "prediction_status": "success",
        "model_version": default_version,
        "model_name": default_name,
        "model_sha256": default_sha256,
    }


def get_candidate_probabilities(
    predictor: Any,
    candidate: dict,
) -> dict[str, float] | None:
    """Tính lại chỉ đọc tỷ lệ lớp tại nút lá cho hồ sơ khớp SHA-256 mô hình hiện tại."""
    if predictor is None or not hasattr(predictor, "predict_structured"):
        return None
    if not isinstance(candidate, dict):
        return None
    if candidate.get("model_sha256") != str(ai_model.META["sha256"]):
        return None

    try:
        raw_saved_label = candidate.get("predicted_label")
        if (
            isinstance(raw_saved_label, bool)
            or not isinstance(raw_saved_label, (int, np.integer))
            or int(raw_saved_label) not in (0, 1)
        ):
            return None
        saved_label = int(raw_saved_label)

        frame = build_feature_frame(candidate)
        structured = predictor.predict_structured(frame)

        raw_prediction = getattr(structured, "prediction", None)
        if (
            isinstance(raw_prediction, bool)
            or not isinstance(raw_prediction, (int, np.integer))
            or int(raw_prediction) != saved_label
        ):
            return None

        return _validate_per_class_probabilities(
            getattr(structured, "per_class_probabilities", None)
        )
    except Exception as exc:
        logger.warning(
            "Không thể tính lại phân bố lớp chỉ đọc cho hồ sơ: %s",
            type(exc).__name__,
        )
        return None
