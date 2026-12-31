"""Core API tests: vehicles, events, devices and dashboard summary."""

from app.extensions import db
from app.models import Role, User
from app.services.seed import seed_rbac


def login_as(client, email, role_name):
    seed_rbac()
    role = Role.query.filter_by(name=role_name).first()
    user = User(full_name="Test User", email=email, role=role)
    user.set_password("StrongTestPassword123")
    db.session.add(user)
    db.session.commit()
    response = client.post(
        "/api/auth/login",
        json={"email": email, "password": "StrongTestPassword123"},
    )
    assert response.status_code == 200


def test_vehicle_event_device_and_summary(client):
    login_as(client, "admin@example.com", "super_admin")

    vehicle = client.post(
        "/api/vehicles",
        json={
            "registration_number": "UP-25 AB 1234",
            "category": "motorcycle",
            "colour": "black",
        },
    )
    assert vehicle.status_code == 201
    vehicle_id = vehicle.get_json()["vehicle"]["id"]
    assert (
        vehicle.get_json()["vehicle"]["registration_number"] == "UP25AB1234"
    )

    duplicate = client.post(
        "/api/vehicles",
        json={"registration_number": "UP25AB1234", "category": "car"},
    )
    assert duplicate.status_code == 409

    device = client.post(
        "/api/devices",
        json={
            "device_code": "ROAD_NODE_001",
            "name": "Demo Road Node",
            "device_type": "esp32",
        },
    )
    assert device.status_code == 201
    device_id = device.get_json()["device"]["id"]

    heartbeat = client.patch(
        f"/api/devices/{device_id}/heartbeat", json={"status": "online"}
    )
    assert heartbeat.get_json()["device"]["status"] == "online"
    assert heartbeat.get_json()["device"]["last_seen_at"] is not None

    event = client.post(
        "/api/events",
        json={
            "event_type": "HELMET_NOT_DETECTED",
            "module": "two_wheeler_compliance",
            "severity": "warning",
            "title": "Suspected helmet violation",
            "source_type": "simulated",
            "confidence": 0.91,
            "vehicle_id": vehicle_id,
            "device_id": device_id,
        },
    )
    assert event.status_code == 201
    event_id = event.get_json()["event"]["id"]
    assert event.get_json()["event"]["review_status"] == "pending"

    review = client.patch(
        f"/api/events/{event_id}/review",
        json={"review_status": "confirmed", "note": "Checked evidence"},
    )
    assert review.get_json()["event"]["review_status"] == "confirmed"
    assert review.get_json()["event"]["status"] == "closed"

    summary = client.get("/api/dashboard/summary")
    data = summary.get_json()
    assert data["vehicles"] == 1
    assert data["devices_online"] == 1
    assert data["pending_review"] == 0


def test_citizen_cannot_view_dashboard(client):
    login_as(client, "citizen@example.com", "citizen")
    assert client.get("/api/dashboard/summary").status_code == 403
    assert client.get("/api/vehicles").status_code == 403


def test_invalid_event_rejected(client):
    login_as(client, "admin2@example.com", "super_admin")
    response = client.post(
        "/api/events",
        json={
            "event_type": "TEST",
            "module": "test",
            "title": "Bad confidence",
            "confidence": 1.5,
        },
    )
    assert response.status_code == 400
