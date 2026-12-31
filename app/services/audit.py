"""Audit logging helper."""

from datetime import datetime, timezone

from flask import has_request_context, request

from app.extensions import db
from app.models import AuditLog


def record_audit(action, user=None, entity_type=None, entity_id=None,
                 details=None):
    """Add an audit record to the current database transaction."""
    entry = AuditLog(
        user_id=user.id if user is not None else None,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id is not None else None,
        details=details or {},
        ip_address=request.remote_addr if has_request_context() else None,
        user_agent=(
            request.headers.get("User-Agent", "")[:500]
            if has_request_context()
            else None
        ),
        created_at=datetime.now(timezone.utc),
    )
    db.session.add(entry)
    return entry
