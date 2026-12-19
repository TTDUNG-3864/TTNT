"""Gói Flask Blueprints và decorators định tuyến cho DecisionTree_Recruitment."""
from routes.analysis_routes import analysis_bp
from routes.auth_routes import auth_bp
from routes.candidate_routes import candidates_bp
from routes.dashboard_routes import dashboard_bp

__all__ = [
    "analysis_bp",
    "auth_bp",
    "candidates_bp",
    "dashboard_bp",
]
