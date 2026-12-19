"""Blueprint bảng điều khiển tổng quan HR (/dashboard)."""
from __future__ import annotations

from flask import Blueprint, render_template

from database.db import get_db
from routes.decorators import login_required
from services import candidate_service

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/dashboard", methods=["GET"])
@login_required
def index():
    """Hiển thị KPI tổng hợp, phân bố nhãn/trạng thái và 5 hồ sơ mới nhất."""
    summary = candidate_service.get_dashboard_summary(get_db())
    return render_template("dashboard.html", summary=summary)
