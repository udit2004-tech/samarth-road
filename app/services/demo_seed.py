"""Clearly labelled demonstration data for dashboard development."""

from datetime import datetime, timedelta, timezone

from app.extensions import db
from app.models import Event, IoTDevice, Notification, Vehicle

DEMO_VEHICLES = [
    ("UP25AB1234", "motorcycle", "black"),
    ("UP25CD5678", "car", "white"),
    ("UP25EF9012", "auto_rickshaw", "green"),
]

DEMO_DEVICES = [
    ("ROAD_NODE_001", "Demo Junction Node", "esp32", "online"),
    ("CAMERA_001", "Demo ANPR Camera", "camera", "online"),
    ("ROAD_NODE_002", "Demo Rural Node", "arduino", "offline"),
]

DEMO_EVENTS = [
    (
        "HELMET_NOT_DETECTED",
        "two_wheeler_compliance",
        "warning",
        "Suspected helmet violation (demo)",
    ),
    (
        "ANIMAL_ON_ROAD",
        "animal_detection",
        "critical",
        "Cattle detected on road (demo)",
    ),
    (
        "WATER_LEVEL_WARNING",
        "waterlogging",
        "warning",
        "Waterlogging warning (demo)",
    ),
    (
        "EMERGENCY_VEHICLE",
        "emergency_corridor",
        "critical",
        "Ambulance approaching (demo)",
    ),
]


def seed_demo() -> dict:
    """Insert demo records once. Every record is labelled simulated/demo."""
    now = datetime.now(timezone.utc)
    vehicles = {}
    for registration, category, colour in DEMO_VEHICLES:
        vehicle = Vehicle.query.filter_by(
            registration_number=registration
        ).first()
        if vehicle is None:
            vehicle = Vehicle(
                registration_number=registration,
                category=category,
                colour=colour,
                data_source="demo",
            )
            db.session.add(vehicle)
        vehicles[registration] = vehicle

    devices = {}
    for code, name, device_type, status in DEMO_DEVICES:
        device = IoTDevice.query.filter_by(device_code=code).first()
        if device is None:
            device = IoTDevice(
                device_code=code,
                name=name,
                device_type=device_type,
                status=status,
                location_name="Demo location, Bareilly",
                last_seen_at=now if status == "online" else None,
                config={"mode": "simulated"},
            )
            db.session.add(device)
        devices[code] = device
    db.session.flush()

    created_events = 0
    for index, (event_type, module, severity, title) in enumerate(DEMO_EVENTS):
        exists = Event.query.filter_by(
            event_type=event_type, title=title
        ).first()
        if exists is None:
            event = Event(
                event_type=event_type,
                module=module,
                severity=severity,
                title=title,
                description="Simulated demonstration event.",
                source_type="simulated",
                confidence=0.9,
                location_name="Demo location, Bareilly",
                vehicle_id=vehicles["UP25AB1234"].id if index == 0 else None,
                device_id=devices["ROAD_NODE_001"].id,
                event_metadata={"demo": True},
                occurred_at=now - timedelta(minutes=15 * index),
            )
            db.session.add(event)
            db.session.flush()
            db.session.add(
                Notification(
                    event_id=event.id,
                    channel="dashboard",
                    title=title,
                    body="Simulated demonstration notification.",
                    status="pending",
                )
            )
            created_events += 1

    db.session.commit()
    return {
        "vehicles": len(DEMO_VEHICLES),
        "devices": len(DEMO_DEVICES),
        "events_created": created_events,
    }
