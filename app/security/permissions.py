"""Permission-based access control for API routes."""

from functools import wraps

from flask import jsonify
from flask_login import current_user


def permission_required(code: str):
    """Require an authenticated user with the given permission."""

    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated:
                return jsonify({"error": "Authentication required"}), 401
            if not current_user.has_permission(code):
                return jsonify({"error": "Permission denied"}), 403
            return view(*args, **kwargs)

        return wrapped

    return decorator
