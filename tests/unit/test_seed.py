"""RBAC seed tests."""

from app.extensions import db
from app.models import Permission, Role, User
from app.services.seed import seed_rbac


def test_seed_rbac_is_idempotent(app):
    assert seed_rbac() == (9, 22)
    assert seed_rbac() == (9, 22)
    assert Role.query.count() == 9
    assert Permission.query.count() == 22


def test_citizen_cannot_manage_users(app):
    seed_rbac()
    citizen_role = Role.query.filter_by(name="citizen").first()
    citizen = User(
        full_name="Test Citizen",
        email="citizen@example.com",
        role=citizen_role,
        password_hash="not-used-in-this-test",
    )
    db.session.add(citizen)
    db.session.commit()
    assert citizen.has_permission("grievances.create")
    assert not citizen.has_permission("users.manage")

