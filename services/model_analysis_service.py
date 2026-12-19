"""Dịch vụ chỉ đọc cung cấp thông số xác minh của mô hình Decision Tree V1."""
from __future__ import annotations

from pathlib import Path

import ai_model

_FEATURE_LABELS_VI: dict[str, str] = {
    "SkillScore": "Điểm kỹ năng",
    "InterviewScore": "Điểm phỏng vấn",
    "ExperienceYears": "Số năm kinh nghiệm",
    "PersonalityScore": "Điểm tính cách",
    "EducationLevel": "Mã học vấn",
    "PreviousCompanies": "Số công ty từng làm",
}


def _format_pct_vi(ratio: float) -> str:
    return f"{ratio * 100:.2f}".replace(".", ",") + "%"


def get_model_analysis_data() -> dict:
    """Trả dữ liệu minh bạch mô hình V1 từ ai_model.META và 00_SHARED_CONTRACT.md §2."""
    meta = ai_model.META
    params = meta["params"]
    hist = meta["metrics"]["historical"]
    outer = meta["metrics"]["outer"]

    importance_items: list[dict] = []
    for name, raw_val in sorted(
        meta["importance"].items(), key=lambda item: item[1], reverse=True
    ):
        val = float(raw_val)
        importance_items.append(
            {
                "name": name,
                "label_vi": _FEATURE_LABELS_VI.get(name, name),
                "value": val,
                "pct": _format_pct_vi(val),
                "width_pct": round(val * 100, 2),
            }
        )

    return {
        "decision_status": "KEEP V1 · CONDITIONAL READY",
        "model_info": {
            "model_version": str(meta["model_version"]),
            "model_name": Path(str(meta["path"])).name,
            "model_path": str(meta["path"]),
            "sklearn_version": str(meta["versions"]["sklearn"]),
            "estimator": str(meta["estimator"]),
            "criterion": str(params["criterion"]),
            "max_depth": int(meta["depth"]),
            "leaves": int(meta["leaves"]),
            "min_samples_leaf": int(params["min_samples_leaf"]),
            "class_weight": str(params["class_weight"]),
            "splitter": str(params["splitter"]),
            "random_state": int(params["random_state"]),
            "sha256": str(meta["sha256"]),
        },
        "dataset_stats": {
            "total": 1500,
            "not_hired": 1035,
            "not_hired_pct": "69,0%",
            "hired": 465,
            "hired_pct": "31,0%",
            "train_total": 1200,
            "train_neg": 828,
            "train_pos": 372,
            "test_total": 300,
            "test_neg": 207,
            "test_pos": 93,
        },
        "confusion_matrix_historical": {
            "tn": int(hist["tn"]),
            "fp": int(hist["fp"]),
            "fn": int(hist["fn"]),
            "tp": int(hist["tp"]),
        },
        "confusion_matrix_outer_cv": {
            "tn": int(outer["tn"]),
            "fp": int(outer["fp"]),
            "fn": int(outer["fn"]),
            "tp": int(outer["tp"]),
            "recall_hired_pct": _format_pct_vi(float(outer["recall"])),
        },
        "comparison_rows": [
            {
                "label": "V1 — Test lịch sử (300 mẫu)",
                "is_primary": True,
                "accuracy": "68,00%",
                "precision": "48,39%",
                "recall": "48,39%",
                "f1_hired": "48,39%",
                "balanced_acc": "62,60%",
                "macro_f1": "62,60%",
                "train_f1": "69,97%",
                "cm_summary": "159 / 48 / 48 / 45",
            },
            {
                "label": "V1 — 5-Fold Outer CV (1.200 mẫu Train)",
                "is_primary": True,
                "accuracy": "64,83%",
                "precision": "45,26%",
                "recall": "60,77%",
                "f1_hired": "51,76% ± 3,34%",
                "balanced_acc": "63,72%",
                "macro_f1": "62,02%",
                "train_f1": "70,21%",
                "cm_summary": "552 / 276 / 146 / 226",
            },
            {
                "label": "V2 — 5-Fold Outer CV (đối chứng)",
                "is_primary": False,
                "accuracy": "67,17%",
                "precision": "48,26%",
                "recall": "51,90%",
                "f1_hired": "49,79% ± 5,19%",
                "balanced_acc": "62,96%",
                "macro_f1": "62,65%",
                "train_f1": "66,33%",
                "cm_summary": "613 / 215 / 179 / 193",
            },
            {
                "label": "V2 Post7 — Test lịch sử (sâu 3, 6 lá)",
                "is_primary": False,
                "accuracy": "69,67%",
                "precision": "51,22%",
                "recall": "45,16%",
                "f1_hired": "48,00%",
                "balanced_acc": "62,92%",
                "macro_f1": "63,29%",
                "train_f1": "57,99%",
                "cm_summary": "167 / 40 / 51 / 42",
            },
            {
                "label": "Dummy đa số (Test 300 mẫu)",
                "is_primary": False,
                "accuracy": "69,00%",
                "precision": "0,00%",
                "recall": "0,00%",
                "f1_hired": "0,00%",
                "balanced_acc": "50,00%",
                "macro_f1": "40,83%",
                "train_f1": "0,00%",
                "cm_summary": "207 / 0 / 93 / 0",
            },
            {
                "label": "Baseline Entropy không giới hạn (sâu 21, 269 lá)",
                "is_primary": False,
                "accuracy": "68,67%",
                "precision": "49,43%",
                "recall": "46,24%",
                "f1_hired": "47,78%",
                "balanced_acc": "62,49%",
                "macro_f1": "62,70%",
                "train_f1": "100,00%",
                "cm_summary": "163 / 44 / 50 / 43",
            },
        ],
        "fs08_note": {
            "code": "FS08",
            "f1": "82,71%",
            "note": (
                "Đối chứng FS08 (F1 82,71%) có sử dụng thuộc tính RecruitmentStrategy, "
                "không phải hiệu năng của mô hình web 6 trường hiện tại."
            ),
        },
        "feature_importance": importance_items,
        "figures": [
            {
                "filename": "images/ty_le_nhan.png",
                "title": "1. Tỷ lệ nhãn Hired theo đặc trưng (ty_le_nhan.png)",
                "caption": (
                    "Minh họa phân bố nhãn lớp 1 trên tập dữ liệu mô phỏng "
                    "(bao gồm đối chứng bối cảnh RecruitmentStrategy)."
                ),
                "alt": "Biểu đồ tỷ lệ nhãn Hired theo nhóm đặc trưng và chiến lược tuyển",
                "open_full": False,
            },
            {
                "filename": "images/muc_do_quan_trong.png",
                "title": "2. Mức độ quan trọng 6 thuộc tính V1 (muc_do_quan_trong.png)",
                "caption": (
                    "SkillScore (26,38%) và InterviewScore (21,68%) đóng góp lớn nhất "
                    "vào phân nhánh của cây Entropy."
                ),
                "alt": "Biểu đồ mức độ quan trọng của 6 đặc trưng trong mô hình V1",
                "open_full": False,
            },
            {
                "filename": "images/learning_curve.png",
                "title": "3. Đường học Learning Curve 3-Fold (learning_curve.png)",
                "caption": (
                    "Khi tăng mẫu Train từ 160 lên 800, khoảng cách F1 Train–Validation "
                    "của V1 giảm từ 0,2832 xuống 0,2128."
                ),
                "alt": "Đường học Learning Curve so sánh Train và Validation theo kích thước mẫu",
                "open_full": False,
            },
            {
                "filename": "images/cay_quyet_dinh.png",
                "title": "4. Cấu trúc cây quyết định V1 (cay_quyet_dinh.png)",
                "caption": (
                    "Ảnh chỉ hiển thị đến độ sâu 3. Cây đầy đủ sâu 7, có 72 lá. "
                    "Nút gốc tách tại EducationLevel <= 2,5 theo mã gốc."
                ),
                "alt": "Các nhánh đầu của cây Entropy V1 đến độ sâu 3",
                "open_full": True,
            },
        ],
    }
