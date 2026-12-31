"""Command centre tests."""

from app.extensions import db
from app.models import Role, User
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


def test_suspect_alert_sighting_and_all_clear(client):
    login_admin(client)
    created = client.post(
        "/api/command/suspect-alerts",
        json={"plate": "UP25AB1234", "colour": "white",
              "category": "car", "radius_km": 10},
    )
    assert created.status_code == 201
    alert_id = created.get_json()["id"]
    sighting = client.post(
        f"/api/command/suspect-alerts/{alert_id}/sighting", json={}
    )
    assert sighting.status_code == 200
    cleared = client.post(
        f"/api/command/suspect-alerts/{alert_id}/all-clear", json={}
    )
    assert cleared.get_json()["status"] == "closed"


def test_grievance_and_analytics(client):
    login_admin(client)
    grievance = client.post(
        "/api/command/grievances",
        json={
            "title": "Waterlogging near school",
            "location": "Demo road, Bareilly",
            "description": "Water is collecting near the school gate.",
        },
    )
    assert grievance.status_code == 201
    analytics = client.get("/api/command/analytics")
    assert analytics.status_code == 200
    assert "road_safety_score" in analytics.get_json()
