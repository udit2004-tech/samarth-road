"""Report export tests."""

from app.extensions import db
from app.models import Role, User
from app.services.demo_seed import seed_demo
from app.services.seed import seed_rbac


def test_events_csv_export(client):
    seed_rbac()
    seed_demo()
    role = Role.query.filter_by(name="super_admin").first()
    user = User(full_name="Test Admin", email="admin@example.com", role=role)
    user.set_password("StrongTestPassword123")
    db.session.add(user)
    db.session.commit()
    client.post(
        "/api/auth/login",
        json={"email": "admin@example.com", "password": "StrongTestPassword123"},
    )
    response = client.get("/api/reports/events.csv")
    assert response.status_code == 200
    assert b"source_type" in response.data
    assert b"simulated" in response.data
