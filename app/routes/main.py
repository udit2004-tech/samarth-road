"""Main system routes."""

from flask import Blueprint, current_app, jsonify
from sqlalchemy import text

from app.extensions import db

main_bp = Blueprint("main", __name__)


@main_bp.get("/api/health")
def health():
    """Return database and integration-mode health."""
    try:
        db.session.execute(text("SELECT 1"))
        database = "ok"
    except Exception:
        database = "error"
    return jsonify(
        {
            "status": "ok" if database == "ok" else "error",
            "database": database,
            "integrations": {
                "vahan": current_app.config["VAHAN_MODE"],
                "echallan": current_app.config["ECHALLAN_MODE"],
                "fastag": current_app.config["FASTAG_MODE"],
                "payment": current_app.config["PAYMENT_MODE"],
                "hardware": current_app.config["HARDWARE_MODE"],
            },
        }
    )
