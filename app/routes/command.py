"""Hit-and-run suspect alerts, citizen grievances and analytics."""

from collections import Counter

from flask import Blueprint, jsonify, request
from flask_login import current_user

from app.extensions import db
from app.models import Event
from app.models.base import utc_now
from app.security.permissions import permission_required
from app.services.audit import record_audit
from app.services.realtime_events import publish_event
from app.services.serializers import event_to_dict

command_bp = Blueprint("command", __name__, url_prefix="/api/command")

SIMULATED_NODES = [
    "Toll Plaza Node (simulated)",
    "Side-lane Check Post (simulated)",
    "Petrol Pump Demo Node (simulated)",
    "EV Station Demo Node (simulated)",
    "Patrol Unit Demo (simulated)",
]


@command_bp.post("/suspect-alerts")
@permission_required("suspect_alerts.manage")
def create_suspect_alert():
    data = request.get_json(silent=True) or {}
    plate = "".join(
        ch for ch in (data.get("plate") or "").upper() if ch.isalnum()
    )
    if len(plate) < 6:
        return jsonify({"error": "Enter a valid vehicle plate."}), 400
    try:
        radius_km = float(data.get("radius_km") or 10)
    except (TypeError, ValueError):
        return jsonify({"error": "Radius must be a number."}), 400
    if not 1 <= radius_km <= 50:
        return jsonify({"error": "Radius must be 1-50 km."}), 400

    event = Event(
        event_type="SUSPECT_VEHICLE_ALERT",
        module="hit_and_run",
        severity="critical",
        status="open",
        title=f"Suspect vehicle alert: {plate}",
        description=(
            "Demonstration alert only. Nodes are simulated. "
            "No vehicle is immobilized or physically trapped."
        ),
        source_type="simulated",
        location_name=data.get("location") or "Demo location, Bareilly",
        review_status="pending",
        event_metadata={
            "plate": plate,
            "colour": data.get("colour") or "unknown",
            "category": data.get("category") or "unknown",
            "radius_km": radius_km,
            "notified_nodes": SIMULATED_NODES,
            "sightings": [],
        },
        occurred_at=utc_now(),
    )
    publish_event(event)
    record_audit(
        "suspect_alert.created", user=current_user,
        entity_type="event", entity_id=event.id,
        details={"plate": plate, "radius_km": radius_km},
    )
    db.session.commit()
    return jsonify(event_to_dict(event)), 201


@command_bp.post("/suspect-alerts/<int:event_id>/sighting")
@permission_required("suspect_alerts.manage")
def suspect_sighting(event_id):
    event = Event.query.filter_by(
        id=event_id, module="hit_and_run"
    ).first_or_404()
    data = request.get_json(silent=True) or {}
    metadata = dict(event.event_metadata or {})
    sightings = list(metadata.get("sightings") or [])
    sightings.append(
        {
            "node": data.get("node") or SIMULATED_NODES[0],
            "note": data.get("note") or "Simulated sighting",
            "at": utc_now().isoformat(),
        }
    )
    metadata["sightings"] = sightings
    event.event_metadata = metadata
    db.session.commit()
    publish_event(
        Event(
            event_type="SUSPECT_VEHICLE_SIGHTING",
            module="hit_and_run",
            severity="critical",
            status="open",
            title=f"Suspect vehicle sighted: {metadata.get('plate')}",
            description="Simulated node sighting for demonstration.",
            source_type="simulated",
            location_name=sightings[-1]["node"],
            review_status="pending",
            event_metadata={"alert_event_id": event.id},
            occurred_at=utc_now(),
        )
    )
    return jsonify(event_to_dict(event))


@command_bp.post("/suspect-alerts/<int:event_id>/all-clear")
@permission_required("suspect_alerts.manage")
def suspect_all_clear(event_id):
    event = Event.query.filter_by(
        id=event_id, module="hit_and_run"
    ).first_or_404()
    event.status = "closed"
    event.review_status = "confirmed"
    event.reviewed_by_id = current_user.id
    db.session.commit()
    record_audit(
        "suspect_alert.all_clear", user=current_user,
        entity_type="event", entity_id=event.id,
    )
    db.session.commit()
    return jsonify(event_to_dict(event))


@command_bp.post("/grievances")
@permission_required("grievances.create")
def create_grievance():
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    description = (data.get("description") or "").strip()
    if len(title) < 5 or len(description) < 10:
        return jsonify(
            {"error": "Title (5+ chars) and description (10+ chars) required."}
        ), 400
    event = Event(
        event_type="CITIZEN_GRIEVANCE",
        module="citizen_grievance",
        severity="info",
        status="open",
        title=title,
        description=description,
        source_type="real",
        location_name=data.get("location") or "Not provided",
        review_status="pending",
        event_metadata={
            "submitted_by": current_user.email,
            "category": data.get("category") or "general",
        },
        occurred_at=utc_now(),
    )
    publish_event(event)
    return jsonify(event_to_dict(event)), 201


@command_bp.get("/analytics")
@permission_required("analytics.view")
def analytics():
    events = Event.query.all()
    by_module = Counter(event.module for event in events)
    by_severity = Counter(event.severity for event in events)
    by_source = Counter(event.source_type for event in events)
    open_critical = sum(
        1 for event in events
        if event.status == "open" and event.severity == "critical"
    )
    open_warning = sum(
        1 for event in events
        if event.status == "open" and event.severity == "warning"
    )
    pending = sum(1 for event in events if event.review_status == "pending")
    score = max(0, 100 - open_critical * 8 - open_warning * 3 - pending)
    return jsonify(
        {
            "total_events": len(events),
            "by_module": dict(by_module),
            "by_severity": dict(by_severity),
            "by_source": dict(by_source),
            "open_critical": open_critical,
            "open_warning": open_warning,
            "pending_review": pending,
            "road_safety_score": score,
            "score_formula": (
                "100 - (open critical x 8) - (open warning x 3) "
                "- pending review, minimum 0. Demonstration score "
                "from this database only."
            ),
        }
    )
