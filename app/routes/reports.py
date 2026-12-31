"""Report export APIs."""

import csv
import io

from flask import Blueprint, Response

from app.models import Event
from app.security.permissions import permission_required

reports_bp = Blueprint("reports", __name__, url_prefix="/api/reports")


@reports_bp.get("/events.csv")
@permission_required("reports.export")
def export_events_csv():
    """Download all events as CSV. Demo rows stay labelled simulated."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "id", "event_type", "module", "severity", "status", "title",
            "source_type", "review_status", "location_name", "occurred_at",
        ]
    )
    for event in Event.query.order_by(Event.occurred_at.desc()).all():
        writer.writerow(
            [
                event.id, event.event_type, event.module, event.severity,
                event.status, event.title, event.source_type,
                event.review_status, event.location_name,
                event.occurred_at.isoformat() if event.occurred_at else "",
            ]
        )
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition": "attachment; filename=samarth-events.csv"
        },
    )
