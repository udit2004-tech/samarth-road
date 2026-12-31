"""Administration API tests."""

from app.extensions import db
from app.models import Notification, Role, User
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
    return user


def test_notifications_list_and_mark_read(client):
    login_admin(client)
    note = Notification(
        channel="dashboard", title="Demo alert", body="Simulated.", status="pending"
    )
    db.session.add(note)
    db.session.commit()
    response = client.get("/api/notifications")
    assert response.status_code == 200
    assert len(response.get_json()["items"]) == 1
    response = client.patch(f"/api/notifications/{note.id}/read")
    assert response.get_json()["status"] == "read"


def test_users_list_hides_password_hash(client):
    login_admin(client)
    response = client.get("/api/users")
    assert response.status_code == 200
    item = response.get_json()["items"][0]
    assert item["email"] == "admin@example.com"
    assert "password" not in str(item).lower() or "password_hash" not in item


def test_audit_logs_list(client):
    login_admin(client)
    response = client.get("/api/audit-logs")
    assert response.status_code == 200
    actions = [item["action"] for item in response.get_json()["items"]]
    assert "auth.login" in actions
