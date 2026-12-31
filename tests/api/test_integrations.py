"""Mock integration and demo seed tests."""

from app.extensions import db
from app.integrations.mock_services import (
    create_payment_order,
    vahan_lookup,
    verify_payment_signature,
)
from app.models import Event, Role, User
from app.services.demo_seed import seed_demo
from app.services.seed import seed_rbac


def test_mock_vahan_is_labelled():
    result = vahan_lookup("UP-25 AB 1234")
    assert result["mode"] == "mock"
    assert result["registration_number"] == "UP25AB1234"
    assert "Demonstration data" in result["note"]


def test_sandbox_payment_signature():
    order = create_payment_order(1000, "challan_payment")
    assert order["mode"] == "sandbox"
    assert verify_payment_signature(
        order["order_id"], 1000, "challan_payment", order["signature"]
    )
    assert not verify_payment_signature(
        order["order_id"], 1000, "challan_payment", "bad-signature"
    )


def test_demo_seed_is_labelled_and_idempotent(app):
    first = seed_demo()
    second = seed_demo()
    assert first["events_created"] == 4
    assert second["events_created"] == 0
    events = Event.query.all()
    assert len(events) == 4
    assert all(event.source_type == "simulated" for event in events)


def test_integration_api_requires_permission(client):
    assert client.get("/api/integrations/vahan/UP25AB1234").status_code == 401
    seed_rbac()
    role = Role.query.filter_by(name="super_admin").first()
    user = User(full_name="Test Admin", email="admin@example.com", role=role)
    user.set_password("StrongTestPassword123")
    db.session.add(user)
    db.session.commit()
    client.post(
        "/api/auth/login",
        json={
            "email": "admin@example.com",
            "password": "StrongTestPassword123",
        },
    )
    response = client.get("/api/integrations/vahan/UP25AB1234")
    assert response.status_code == 200
    assert response.get_json()["mode"] == "mock"
