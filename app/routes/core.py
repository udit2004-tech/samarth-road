"""Core APIs: dashboard summary, vehicles, events and IoT devices."""

import re
from datetime import datetime, timezone

from flask import Blueprint, jsonify, request
from flask_login import current_user

from app.extensions import db
from app.models import Event, IoTDevice, Vehicle
from app.security.permissions import permission_required
from app.services.audit import record_audit
from app.services.serializers import (
    device_to_dict,
    event_to_dict,
    vehicle_to_dict,
)

core_bp = Blueprint("core", __name__, url_prefix="/api")

SEVERITIES = {"info", "warning", "critical"}
SOURCE_TYPES = {"real", "simulated", "planned"}
REVIEW_STATUSES = {"pending", "confirmed", "dismissed"}
DEVICE_STATUSES = {"online", "offline", "maintenance", "fault"}


def pagination():
    page = max(request.args.get("page", 1, type=int), 1)
    per_page = min(max(request.args.get("per_page", 20, type=int), 1), 100)
    return page, per_page


def page_response(query, serializer):
    page, per_page = pagination()
    result = query.paginate(page=page, per_page=per_page, error_out=False)
    return jsonify(
        {
            "items": [serializer(item) for item in result.items],
            "page": result.page,
            "per_page": result.per_page,
            "total": result.total,
            "pages": result.pages,
        }
    )


@core_bp.get("/dashboard/summary")
@permission_required("dashboard.view")
def dashboard_summary():
    """Real counts from the database; never fabricated statistics."""
    recent = (
        Event.query.order_by(Event.occurred_at.desc()).limit(5).all()
    )
    return jsonify(
        {
            "vehicles": Vehicle.query.count(),
            "open_events": Event.query.filter_by(status="open").count(),
            "critical_events": Event.query.filter_by(
                severity="critical", status="open"
            ).count(),
            "pending_review": Event.query.filter_by(
                review_status="pending"
            ).count(),
            "devices_online": IoTDevice.query.filter_by(
                status="online"
            ).count(),
            "devices_offline": IoTDevice.query.filter_by(
                status="offline"
            ).count(),
            "recent_events": [event_to_dict(event) for event in recent],
        }
    )


@core_bp.get("/vehicles")
@permission_required("vehicles.view")
def list_vehicles():
    query = Vehicle.query
    search = request.args.get("q", "").strip().upper()
    if search:
        query = query.filter(
            Vehicle.registration_number.ilike(f"%{search}%")
        )
    category = request.args.get("category", "").strip()
    if category:
        query = query.filter_by(category=category)
    return page_response(
        query.order_by(Vehicle.created_at.desc()), vehicle_to_dict
    )


@core_bp.post("/vehicles")
@permission_required("vehicles.manage")
def create_vehicle():
    data = request.get_json(silent=True) or {}
    registration = re.sub(
        r"[^A-Z0-9]", "", str(data.get("registration_number", "")).upper()
    )
    category = str(data.get("category", "")).strip()
    if not registration or not category:
        return (
            jsonify(
                {"error": "registration_number and category are required"}
            ),
            400,
        )
    if Vehicle.query.filter_by(
        registration_number=registration
    ).first():
        return jsonify({"error": "Vehicle already exists"}), 409

    vehicle = Vehicle(
        registration_number=registration,
        category=category,
        make=data.get("make"),
        model=data.get("model"),
        colour=data.get("colour"),
        fuel_type=data.get("fuel_type"),
        data_source=data.get("data_source", "mock"),
    )
    db.session.add(vehicle)
    db.session.flush()
    record_audit(
        "vehicle.created",
        user=current_user,
        entity_type="vehicle",
        entity_id=vehicle.id,
    )
    db.session.commit()
    return jsonify({"vehicle": vehicle_to_dict(vehicle)}), 201


@core_bp.get("/vehicles/<int:vehicle_id>")
@permission_required("vehicles.view")
def get_vehicle(vehicle_id):
    vehicle = db.session.get(Vehicle, vehicle_id)
    if vehicle is None:
        return jsonify({"error": "Vehicle not found"}), 404
    return jsonify({"vehicle": vehicle_to_dict(vehicle)})


@core_bp.get("/events")
@permission_required("events.view")
def list_events():
    query = Event.query
    for field in ("module", "severity", "status", "review_status"):
        value = request.args.get(field, "").strip()
        if value:
            query = query.filter_by(**{field: value})
    return page_response(
        query.order_by(Event.occurred_at.desc()), event_to_dict
    )


@core_bp.post("/events")
@permission_required("events.manage")
def create_event():
    data = request.get_json(silent=True) or {}
    event_type = str(data.get("event_type", "")).strip()
    module = str(data.get("module", "")).strip()
    title = str(data.get("title", "")).strip()
    if not event_type or not module or not title:
        return (
            jsonify({"error": "event_type, module and title are required"}),
            400,
        )

    severity = data.get("severity", "info")
    if severity not in SEVERITIES:
        return jsonify({"error": "Invalid severity"}), 400
    source_type = data.get("source_type", "simulated")
    if source_type not in SOURCE_TYPES:
        return jsonify({"error": "Invalid source_type"}), 400
    confidence = data.get("confidence")
    if confidence is not None and not 0 <= float(confidence) <= 1:
        return jsonify({"error": "confidence must be between 0 and 1"}), 400

    vehicle_id = data.get("vehicle_id")
    if vehicle_id is not None and db.session.get(Vehicle, vehicle_id) is None:
        return jsonify({"error": "Vehicle not found"}), 404
    device_id = data.get("device_id")
    if device_id is not None and db.session.get(IoTDevice, device_id) is None:
        return jsonify({"error": "Device not found"}), 404

    occurred_at = datetime.now(timezone.utc)
    if data.get("occurred_at"):
        try:
            occurred_at = datetime.fromisoformat(
                str(data["occurred_at"]).replace("Z", "+00:00")
            )
        except ValueError:
            return jsonify({"error": "Invalid occurred_at"}), 400

    event = Event(
        event_type=event_type,
        module=module,
        severity=severity,
        title=title,
        description=data.get("description"),
        source_type=source_type,
        confidence=confidence,
        location_name=data.get("location_name"),
        latitude=data.get("latitude"),
        longitude=data.get("longitude"),
        vehicle_id=vehicle_id,
        device_id=device_id,
        event_metadata=data.get("metadata") or {},
        occurred_at=occurred_at,
    )
    db.session.add(event)
    db.session.flush()
    record_audit(
        "event.created",
        user=current_user,
        entity_type="event",
        entity_id=event.id,
        details={"source_type": source_type},
    )
    db.session.commit()
    return jsonify({"event": event_to_dict(event)}), 201


@core_bp.patch("/events/<int:event_id>/review")
@permission_required("events.review")
def review_event(event_id):
    event = db.session.get(Event, event_id)
    if event is None:
        return jsonify({"error": "Event not found"}), 404
    data = request.get_json(silent=True) or {}
    review_status = data.get("review_status")
    if review_status not in REVIEW_STATUSES:
        return jsonify({"error": "Invalid review_status"}), 400

    event.review_status = review_status
    event.reviewed_by_id = current_user.id
    event.status = "open" if review_status == "pending" else "closed"
    metadata = dict(event.event_metadata or {})
    if data.get("note"):
        metadata["review_note"] = str(data["note"])
    event.event_metadata = metadata
    record_audit(
        "event.reviewed",
        user=current_user,
        entity_type="event",
        entity_id=event.id,
        details={"review_status": review_status},
    )
    db.session.commit()
    return jsonify({"event": event_to_dict(event)})


@core_bp.get("/devices")
@permission_required("devices.view")
def list_devices():
    query = IoTDevice.query
    status = request.args.get("status", "").strip()
    if status:
        query = query.filter_by(status=status)
    return page_response(
        query.order_by(IoTDevice.created_at.desc()), device_to_dict
    )


@core_bp.post("/devices")
@permission_required("devices.manage")
def create_device():
    data = request.get_json(silent=True) or {}
    device_code = str(data.get("device_code", "")).strip()
    name = str(data.get("name", "")).strip()
    device_type = str(data.get("device_type", "")).strip()
    if not device_code or not name or not device_type:
        return (
            jsonify(
                {"error": "device_code, name and device_type are required"}
            ),
            400,
        )
    if IoTDevice.query.filter_by(device_code=device_code).first():
        return jsonify({"error": "Device already exists"}), 409

    device = IoTDevice(
        device_code=device_code,
        name=name,
        device_type=device_type,
        location_name=data.get("location_name"),
        latitude=data.get("latitude"),
        longitude=data.get("longitude"),
        firmware_version=data.get("firmware_version"),
        config=data.get("config") or {},
    )
    db.session.add(device)
    db.session.flush()
    record_audit(
        "device.created",
        user=current_user,
        entity_type="iot_device",
        entity_id=device.id,
    )
    db.session.commit()
    return jsonify({"device": device_to_dict(device)}), 201


@core_bp.patch("/devices/<int:device_id>/heartbeat")
@permission_required("devices.manage")
def device_heartbeat(device_id):
    device = db.session.get(IoTDevice, device_id)
    if device is None:
        return jsonify({"error": "Device not found"}), 404
    data = request.get_json(silent=True) or {}
    status = data.get("status", "online")
    if status not in DEVICE_STATUSES:
        return jsonify({"error": "Invalid status"}), 400
    device.status = status
    device.last_seen_at = datetime.now(timezone.utc)
    db.session.commit()
    return jsonify({"device": device_to_dict(device)})
