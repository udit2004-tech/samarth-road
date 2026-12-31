"""Simulated IoT sensors and actuators.

Hardware is not connected yet. Every reading and action here is
labelled simulated and uses the same event pipeline real devices
will use later through serial/Wi-Fi JSON messages.
"""

from flask import Blueprint, jsonify, request
from flask_login import current_user

from app.extensions import db
from app.models import Event, SystemSetting
from app.models.base import utc_now
from app.security.permissions import permission_required
from app.services.audit import record_audit
from app.services.realtime_events import publish_event

iot_bp = Blueprint("iot", __name__, url_prefix="/api/iot")

DEFAULT_STATE = {
    "water_level_percent": 20,
    "glare_ldr": 300,
    "blindspot_distance_cm": 250,
    "bollard": "lowered",
    "toll_barrier": "closed",
    "signal_mode": "normal",
    "mode": "simulated",
}


def load_state():
    setting = SystemSetting.query.filter_by(key="iot_simulation").first()
    if setting is None:
        setting = SystemSetting(
            key="iot_simulation",
            value=dict(DEFAULT_STATE),
            description="Simulated IoT state until hardware is connected.",
            is_public=False,
        )
        db.session.add(setting)
        db.session.commit()
    state = dict(DEFAULT_STATE)
    state.update(setting.value or {})
    return setting, state


def save_state(setting, state):
    setting.value = state
    db.session.commit()


def emit_iot_event(event_type, module, severity, title, description, value):
    event = Event(
        event_type=event_type,
        module=module,
        severity=severity,
        status="open",
        title=title,
        description=description,
        source_type="simulated",
        location_name="Demo location, Bareilly",
        review_status="pending",
        event_metadata={"simulated_iot": True, "sensor_value": value},
        occurred_at=utc_now(),
    )
    publish_event(event)
    return event


@iot_bp.get("/state")
@permission_required("devices.view")
def get_state():
    _setting, state = load_state()
    return jsonify(state)


@iot_bp.post("/sensor")
@permission_required("devices.manage")
def sensor_reading():
    data = request.get_json(silent=True) or {}
    sensor = data.get("sensor")
    try:
        value = float(data.get("value"))
    except (TypeError, ValueError):
        return jsonify({"error": "Sensor value must be a number."}), 400

    setting, state = load_state()
    alert = None
    if sensor == "water_level":
        if not 0 <= value <= 100:
            return jsonify({"error": "Water level must be 0-100 percent."}), 400
        state["water_level_percent"] = value
        if value >= 90:
            alert = emit_iot_event(
                "WATER_LEVEL_CRITICAL", "waterlogging", "critical",
                "Waterlogging critical (simulated sensor)",
                "VMS advice: ROUTE BLOCKED: WATERLOGGING AHEAD.",
                value,
            )
        elif value >= 70:
            alert = emit_iot_event(
                "WATER_LEVEL_WARNING", "waterlogging", "warning",
                "Waterlogging warning (simulated sensor)",
                "Water level crossed the warning threshold.",
                value,
            )
    elif sensor == "glare":
        if not 0 <= value <= 1023:
            return jsonify({"error": "LDR value must be 0-1023."}), 400
        state["glare_ldr"] = value
        if value >= 800:
            alert = emit_iot_event(
                "HIGH_BEAM_GLARE", "glare_detection", "warning",
                "High-beam glare suspected (simulated LDR)",
                "VMS advice: DIM YOUR LIGHTS - DRIVE SAFELY. "
                "LDR alone is not conclusive evidence.",
                value,
            )
    elif sensor == "blindspot":
        if not 2 <= value <= 400:
            return jsonify({"error": "Distance must be 2-400 cm."}), 400
        state["blindspot_distance_cm"] = value
        if value < 100:
            alert = emit_iot_event(
                "BLINDSPOT_VEHICLE", "blindspot_safety", "warning",
                "Vehicle approaching blind spot (simulated)",
                "VMS advice: VEHICLE APPROACHING - SLOW DOWN.",
                value,
            )
    else:
        return jsonify({"error": "Unknown sensor."}), 400

    save_state(setting, state)
    record_audit(
        "iot.sensor_reading", user=current_user,
        entity_type="iot_simulation", details={"sensor": sensor, "value": value},
    )
    db.session.commit()
    return jsonify(
        {"state": state, "alert_event_id": alert.id if alert else None}
    )


@iot_bp.post("/actuator")
@permission_required("devices.manage")
def actuator():
    data = request.get_json(silent=True) or {}
    device = data.get("device")
    action = data.get("action")
    setting, state = load_state()

    if device == "bollard":
        if action == "raise":
            if data.get("vehicle_present"):
                return jsonify(
                    {
                        "error": (
                            "Safety interlock: bollard cannot rise while "
                            "a vehicle is in the path."
                        )
                    }
                ), 409
            state["bollard"] = "raised"
        elif action in ("lower", "emergency_release"):
            state["bollard"] = "lowered"
        else:
            return jsonify({"error": "Unknown bollard action."}), 400
    elif device == "toll_barrier":
        if action not in ("open", "close"):
            return jsonify({"error": "Unknown barrier action."}), 400
        state["toll_barrier"] = "open" if action == "open" else "closed"
    elif device == "signal":
        if action not in ("normal", "emergency_green"):
            return jsonify({"error": "Unknown signal action."}), 400
        state["signal_mode"] = action
        if action == "emergency_green":
            emit_iot_event(
                "EMERGENCY_GREEN_CORRIDOR", "emergency_corridor", "critical",
                "Emergency green corridor activated (simulated signal)",
                "Miniature signal simulation only. No public signal "
                "is controlled.",
                action,
            )
    else:
        return jsonify({"error": "Unknown device."}), 400

    save_state(setting, state)
    record_audit(
        "iot.actuator", user=current_user,
        entity_type="iot_simulation",
        details={"device": device, "action": action},
    )
    db.session.commit()
    return jsonify({"state": state})
