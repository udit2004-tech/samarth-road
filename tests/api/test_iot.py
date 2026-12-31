"""Simulated IoT tests."""

from app.extensions import db
from app.models import Event, Role, User
from app.services.seed import seed_rbac


def login_admin(client):
    seed_rbac()
    role = Role.query.filter_by(name="super_admin").first()
    user = User(full_name="Test Admin", email="admin@example.com", role=role)
    user.set_password("StrongTestPassword123")
    db.session.add(user)
    db.session.commit()
    client.post(
        "/api/auth/login",
        json={"email": "admin@example.com", "password": "StrongTestPassword123"},
    )


def test_water_threshold_creates_simulated_alert(client):
    login_admin(client)
    response = client.post(
        "/api/iot/sensor", json={"sensor": "water_level", "value": 95}
    )
    assert response.status_code == 200
    assert response.get_json()["alert_event_id"] is not None
    event = Event.query.first()
    assert event.source_type == "simulated"
    assert event.severity == "critical"


def test_bollard_safety_interlock(client):
    login_admin(client)
    blocked = client.post(
        "/api/iot/actuator",
        json={"device": "bollard", "action": "raise", "vehicle_present": True},
    )
    assert blocked.status_code == 409
    allowed = client.post(
        "/api/iot/actuator",
        json={"device": "bollard", "action": "raise", "vehicle_present": False},
    )
    assert allowed.status_code == 200
    assert allowed.get_json()["state"]["bollard"] == "raised"
