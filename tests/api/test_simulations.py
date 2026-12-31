"""Real-time simulation tests."""

from app.extensions import db
from app.models import Event, Notification, Role, User
from app.services.seed import seed_rbac


def login_admin(client):
    seed_rbac()
    role = Role.query.filter_by(name="super_admin").first()
    user = User(full_name="Test Admin", email="admin@example.com", role=role)
    user.set_password("StrongTestPassword123")
    db.session.add(user)
    db.session.commit()
    return client.post(
        "/api/auth/login",
        json={"email": "admin@example.com", "password": "StrongTestPassword123"},
    )


def test_simulated_event_is_labelled_and_notified(client):
    login_admin(client)
    response = client.post("/api/simulations/event", json={})
    assert response.status_code == 201
    data = response.get_json()
    assert data["source_type"] == "simulated"
    assert data["review_status"] == "pending"
    assert Event.query.count() == 1
    assert Notification.query.count() == 1


def test_simulation_requires_login(client):
    response = client.post("/api/simulations/event", json={})
    assert response.status_code == 401
