"""Core model and health endpoint tests."""

from datetime import datetime, timezone

from app.extensions import db
from app.models import Event, Evidence, Permission, Role, User, Vehicle


def test_health_endpoint(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"


def test_user_password_and_permission(app):
    role = Role(name="police_operator", display_name="Police Operator")
    permission = Permission(code="events.review")
    role.permissions.append(permission)
    user = User(
        full_name="Test Operator",
        email="operator@example.com",
        role=role,
    )
    user.set_password("StrongTestPassword123")
    db.session.add(user)
    db.session.commit()

    assert user.check_password("StrongTestPassword123")
    assert not user.check_password("wrong-password")
    assert user.has_permission("events.review")
    assert not user.has_permission("users.manage")


def test_vehicle_event_evidence_relationship(app):
    vehicle = Vehicle(
        registration_number="UP25AB1234",
        category="motorcycle",
        data_source="mock",
    )
    event = Event(
        event_type="HELMET_NOT_DETECTED",
        module="two_wheeler_compliance",
        severity="warning",
        title="Suspected helmet violation",
        source_type="simulated",
        confidence=0.91,
        vehicle=vehicle,
        occurred_at=datetime.now(timezone.utc),
    )
    evidence = Evidence(
        event=event,
        file_path="evidence/test-frame.jpg",
        media_type="image",
        mime_type="image/jpeg",
    )
    db.session.add_all([vehicle, event, evidence])
    db.session.commit()

    assert event.vehicle.registration_number == "UP25AB1234"
    assert event.evidence[0].media_type == "image"
    assert event.review_status == "pending"
