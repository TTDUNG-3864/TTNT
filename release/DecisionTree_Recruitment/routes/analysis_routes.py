"""Blueprint báo cáo phân tích và minh bạch mô hình Decision Tree V1."""
from __future__ import annotations

from flask import Blueprint, render_template

from routes.decorators import login_required
from services import model_analysis_service

analysis_bp = Blueprint("analysis", __name__)


@analysis_bp.route("/model-analysis", methods=["GET"])
@login_required
def model_analysis():
    """Trang chỉ đọc hiển thị thông số xác minh V1/V2 và 4 biểu đồ PNG."""
    analysis = model_analysis_service.get_model_analysis_data()
    return render_template("model_analysis.html", analysis=analysis)
