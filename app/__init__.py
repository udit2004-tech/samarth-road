"""SAMARTH-Road application factory."""

import os
from pathlib import Path

from flask import Flask, jsonify, request

from app.extensions import csrf, db, limiter, login_manager, migrate, socketio
from config import CONFIGS, ProductionConfig


def create_app(config_name: str | None = None) -> Flask:
    """Create and configure the Flask application."""
    app = Flask(__name__, instance_relative_config=True)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)

    selected = config_name or os.getenv("FLASK_ENV", "development")
    config_class = CONFIGS.get(selected, CONFIGS["development"])
    app.config.from_object(config_class)
    if selected == "production":
        ProductionConfig.validate()

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)
    socketio.init_app(app)

    from app import models  # noqa: F401
    from app.models import User
    from app.routes.admin import admin_bp
    from app.routes.auth import auth_bp
    from app.routes.core import core_bp
    from app.routes.integrations import integrations_bp
    from app.routes.main import main_bp
    from app.routes.pages import pages_bp
    from app.routes.reports import reports_bp
    from app.routes.simulations import simulations_bp
    from app.routes.ai import ai_bp
    from app.routes.iot import iot_bp
    from app.routes.command import command_bp
    from app.realtime import register_realtime

    @login_manager.user_loader
    def load_user(user_id: str):
        return db.session.get(User, int(user_id))

    app.register_blueprint(main_bp)
    app.register_blueprint(pages_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(simulations_bp)
    app.register_blueprint(ai_bp)
    app.register_blueprint(iot_bp)
    app.register_blueprint(command_bp)
    register_realtime(socketio)
    app.register_blueprint(admin_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(core_bp)
    app.register_blueprint(integrations_bp)

    @login_manager.unauthorized_handler
    def unauthorized():
        return jsonify({"error": "Authentication required"}), 401

    from app.cli import register_cli

    register_cli(app)

    @app.after_request
    def add_security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "SAMEORIGIN"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = (
            "camera=(), microphone=(), geolocation=()"
        )
        return response

    @app.errorhandler(404)
    def not_found(error):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Not found"}), 404
        return "Page not found", 404

    @app.errorhandler(500)
    def server_error(error):
        db.session.rollback()
        if request.path.startswith("/api/"):
            return jsonify({"error": "Internal server error"}), 500
        return "Internal server error", 500

    return app












