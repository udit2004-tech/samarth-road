"""Main blueprint: service information and health checks."""

from flask import Blueprint, current_app, jsonify
from sqlalchemy import text

from app.extensions import db

main_bp = Blueprint("main", __name__)


@main_bp.get("/")
def index():
    """Temporary API response until the Phase 4 dashboard is built."""
    return jsonify(
        {
            "project": "SAMARTH-Road",
            "tagline": "Intelligent Roads. Safer Journeys. Smarter India.",
            "status": "backend-development",
            "dashboard": "Phase 4",
            "health": "/api/health",
        }
    )


@main_bp.get("/api/health")
def health():
    """Check that the application and database are reachable."""
    try:
        db.session.execute(text("SELECT 1"))
        database_status = "ok"
    except Exception:
        db.session.rollback()
        database_status = "error"

    healthy = database_status == "ok"
    return (
        jsonify(
            {
                "status": "ok" if healthy else "degraded",
                "database": database_status,
                "integrations": {
                    "vahan": current_app.config["VAHAN_MODE"],
                    "echallan": current_app.config["ECHALLAN_MODE"],
                    "fastag": current_app.config["FASTAG_MODE"],
                    "payment": current_app.config["PAYMENT_MODE"],
                    "hardware": current_app.config["HARDWARE_MODE"],
                },
            }
        ),
        200 if healthy else 503,
    )
