"""Authentication API: CSRF token, login, logout and password change."""

from datetime import datetime, timezone

from flask import Blueprint, jsonify, request
from flask_login import current_user, login_required, login_user, logout_user
from flask_wtf.csrf import generate_csrf

from app.extensions import db, limiter
from app.models import User
from app.services.audit import record_audit
from app.services.serializers import user_to_dict

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.get("/csrf")
def csrf_token():
    """Return a CSRF token for browser API requests."""
    return jsonify({"csrf_token": generate_csrf()})


@auth_bp.post("/login")
@limiter.limit("10 per minute")
def login():
    """Log in with email and password."""
    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))
    remember = bool(data.get("remember", False))

    if not email or not password:
        return jsonify({"error": "Email and password are required"}), 400

    user = User.query.filter_by(email=email).first()
    if user is None or not user.check_password(password):
        record_audit(
            "auth.login_failed",
            user=user,
            details={"email": email},
        )
        db.session.commit()
        return jsonify({"error": "Invalid email or password"}), 401

    if not user.is_active:
        record_audit("auth.login_blocked_inactive", user=user)
        db.session.commit()
        return jsonify({"error": "Account is inactive"}), 403

    login_user(user, remember=remember)
    user.last_login_at = datetime.now(timezone.utc)
    record_audit("auth.login", user=user)
    db.session.commit()
    return jsonify({"user": user_to_dict(user)})


@auth_bp.get("/me")
@login_required
def me():
    """Return the currently authenticated user."""
    return jsonify({"user": user_to_dict(current_user)})


@auth_bp.post("/logout")
@login_required
def logout():
    """Log out the current user."""
    record_audit("auth.logout", user=current_user)
    db.session.commit()
    logout_user()
    return jsonify({"message": "Logged out"})


@auth_bp.post("/change-password")
@login_required
@limiter.limit("5 per minute")
def change_password():
    """Change the current user's password."""
    data = request.get_json(silent=True) or {}
    current_password = str(data.get("current_password", ""))
    new_password = str(data.get("new_password", ""))

    if not current_user.check_password(current_password):
        return jsonify({"error": "Current password is incorrect"}), 400
    if len(new_password) < 10:
        return (
            jsonify(
                {"error": "New password must be at least 10 characters long"}
            ),
            400,
        )

    current_user.set_password(new_password)
    record_audit("auth.password_changed", user=current_user)
    db.session.commit()
    return jsonify({"message": "Password changed"})
