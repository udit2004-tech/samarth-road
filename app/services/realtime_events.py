"""Publish events to the database, notifications and live clients."""

from app.extensions import db, socketio
from app.models import Event, Notification
from app.services.serializers import event_to_dict


def publish_event(event):
    """Save an event, create a dashboard notification and emit it live."""
    db.session.add(event)
    db.session.flush()
    notification = Notification(
        event_id=event.id,
        channel="dashboard",
        title=event.title,
        body=(
            f"{event.module} | {event.severity} | "
            f"source: {event.source_type} | human review required"
        ),
        status="pending",
    )
    db.session.add(notification)
    db.session.commit()
    socketio.emit("event_created", event_to_dict(event))
    socketio.emit(
        "notification_created",
        {
            "id": notification.id,
            "title": notification.title,
            "body": notification.body,
            "channel": notification.channel,
            "status": notification.status,
            "event_id": notification.event_id,
        },
    )
    return event
