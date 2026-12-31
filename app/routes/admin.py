"""Administration APIs: notifications, users and audit logs."""

from flask import Blueprint, jsonify
from flask_login import current_user

from app.extensions import db
from app.models import AuditLog, Notification, User
from app.security.permissions import permission_required
from app.services.serializers import user_to_dict

admin_bp = Blueprint("admin", __name__, url_prefix="/api")


@admin_bp.get("/notifications")
@permission_required("dashboard.view")
def list_notifications():
    query = Notification.query.order_by(Notification.created_at.desc())
    items = query.limit(50).all()
    return jsonify(
        {
            "items": [
                {
                    "id": item.id,
                    "title": item.title,
                    "body": item.body,
                    "channel": item.channel,
                    "status": item.status,
                    "event_id": item.event_id,
                    "created_at": item.created_at.isoformat()
                    if item.created_at
                    else None,
                }
                for item in items
            ]
        }
    )


@admin_bp.patch("/notifications/<int:notification_id>/read")
@permission_required("dashboard.view")
def mark_notification_read(notification_id):
    item = db.get_or_404(Notification, notification_id)
    item.status = "read"
    db.session.commit()
    return jsonify({"id": item.id, "status": item.status})


@admin_bp.get("/users")
@permission_required("users.view")
def list_users():
    users = User.query.order_by(User.id).all()
    return jsonify({"items": [user_to_dict(user) for user in users]})


@admin_bp.get("/audit-logs")
@permission_required("audit.view")
def list_audit_logs():
    logs = (
        AuditLog.query.order_by(AuditLog.created_at.desc()).limit(50).all()
    )
    return jsonify(
        {
            "items": [
                {
                    "id": log.id,
                    "action": log.action,
                    "entity_type": log.entity_type,
                    "entity_id": log.entity_id,
                    "user_id": log.user_id,
                    "created_at": log.created_at.isoformat()
                    if log.created_at
                    else None,
                }
                for log in logs
            ]
        }
    )
