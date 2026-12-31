"""Authentication and permission API tests."""

from flask import jsonify

from app.extensions import db
from app.models import AuditLog, Role, User
from app.security.permissions import permission_required
from app.services.seed import seed_rbac


def make_user(email, role_name, password="StrongTestPassword123"):
    seed_rbac()
    role = Role.query.filter_by(name=role_name).first()
    user = User(full_name="Test User", email=email, role=role)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    return user


def test_login_me_logout_flow(client):
    make_user("admin@example.com", "super_admin")

    wrong = client.post(
        "/api/auth/login",
        json={"email": "admin@example.com", "password": "wrong-password"},
    )
    assert wrong.status_code == 401

    response = client.post(
        "/api/auth/login",
        json={
            "email": "admin@example.com",
            "password": "StrongTestPassword123",
        },
    )
    assert response.status_code == 200
    assert response.get_json()["user"]["role"] == "super_admin"
    assert "password_hash" not in response.get_json()["user"]

    me = client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.get_json()["user"]["email"] == "admin@example.com"

    assert client.post("/api/auth/logout").status_code == 200
    assert client.get("/api/auth/me").status_code == 401
    actions = [entry.action for entry in AuditLog.query.all()]
    assert "auth.login_failed" in actions
    assert "auth.login" in actions
    assert "auth.logout" in actions


def test_permission_required_blocks_citizen(app, client):
    @app.get("/api/test-admin-only")
    @permission_required("users.manage")
    def admin_only():
        return jsonify({"ok": True})

    assert client.get("/api/test-admin-only").status_code == 401

    make_user("citizen@example.com", "citizen")
    client.post(
        "/api/auth/login",
        json={
            "email": "citizen@example.com",
            "password": "StrongTestPassword123",
        },
    )
    assert client.get("/api/test-admin-only").status_code == 403


def test_change_password(client):
    make_user("operator@example.com", "police_operator")
    client.post(
        "/api/auth/login",
        json={
            "email": "operator@example.com",
            "password": "StrongTestPassword123",
        },
    )
    response = client.post(
        "/api/auth/change-password",
        json={
            "current_password": "StrongTestPassword123",
            "new_password": "NewStrongPassword456",
        },
    )
    assert response.status_code == 200
    client.post("/api/auth/logout")
    relogin = client.post(
        "/api/auth/login",
        json={
            "email": "operator@example.com",
            "password": "NewStrongPassword456",
        },
    )
    assert relogin.status_code == 200
