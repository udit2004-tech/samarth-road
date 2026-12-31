"""Idempotent seed data for roles and permissions."""

from app.extensions import db
from app.models import Permission, Role

PERMISSIONS = {
    "dashboard.view": "View the operations dashboard",
    "events.view": "View detected events",
    "events.review": "Review suspected events",
    "events.manage": "Create and update events",
    "vehicles.view": "View vehicle records",
    "vehicles.manage": "Create and update vehicle records",
    "challans.view": "View challans",
    "challans.manage": "Create and update challans",
    "devices.view": "View IoT devices",
    "devices.manage": "Manage IoT devices",
    "users.view": "View users",
    "users.manage": "Create and update users",
    "roles.manage": "Manage roles and permissions",
    "audit.view": "View audit logs",
    "reports.view": "View reports",
    "reports.export": "Export reports",
    "analytics.view": "View analytics",
    "settings.manage": "Manage system settings",
    "suspect_alerts.manage": "Manage hit-and-run suspect alerts",
    "grievances.create": "Submit a grievance",
    "grievances.view": "View grievances",
    "grievances.manage": "Resolve grievances",
}

ROLES = {
    "super_admin": ("Super Administrator", list(PERMISSIONS)),
    "police_commissioner": (
        "Police Commissioner",
        [
            "dashboard.view", "events.view", "events.review",
            "vehicles.view", "challans.view", "devices.view",
            "users.view", "audit.view", "reports.view",
            "reports.export", "analytics.view",
            "suspect_alerts.manage", "grievances.view",
        ],
    ),
    "traffic_superintendent": (
        "Traffic Superintendent",
        [
            "dashboard.view", "events.view", "events.review",
            "events.manage", "vehicles.view", "vehicles.manage",
            "challans.view", "challans.manage", "devices.view",
            "reports.view", "analytics.view",
            "suspect_alerts.manage", "grievances.view",
            "grievances.manage",
        ],
    ),
    "traffic_inspector": (
        "Traffic Inspector",
        [
            "dashboard.view", "events.view", "events.review",
            "vehicles.view", "challans.view", "challans.manage",
            "devices.view", "suspect_alerts.manage",
            "grievances.view",
        ],
    ),
    "police_operator": (
        "Police Operator",
        [
            "dashboard.view", "events.view", "events.manage",
            "vehicles.view", "challans.view", "devices.view",
            "grievances.view",
        ],
    ),
    "highway_operator": (
        "Highway Operator",
        [
            "dashboard.view", "events.view", "vehicles.view",
            "challans.view", "devices.view",
        ],
    ),
    "maintenance_engineer": (
        "Maintenance Engineer",
        ["dashboard.view", "events.view", "devices.view", "devices.manage"],
    ),
    "auditor": (
        "Auditor",
        [
            "dashboard.view", "events.view", "vehicles.view",
            "challans.view", "devices.view", "users.view",
            "audit.view", "reports.view", "reports.export",
            "analytics.view",
        ],
    ),
    "citizen": (
        "Citizen",
        ["grievances.create", "grievances.view"],
    ),
}


def seed_rbac() -> tuple[int, int]:
    """Create or update all roles and permissions. Safe to run repeatedly."""
    permissions = {}
    for code, description in PERMISSIONS.items():
        permission = Permission.query.filter_by(code=code).first()
        if permission is None:
            permission = Permission(code=code, description=description)
            db.session.add(permission)
        else:
            permission.description = description
        permissions[code] = permission

    for name, (display_name, codes) in ROLES.items():
        role = Role.query.filter_by(name=name).first()
        if role is None:
            role = Role(name=name, display_name=display_name)
            db.session.add(role)
        else:
            role.display_name = display_name
        role.permissions = [permissions[code] for code in codes]

    db.session.commit()
    return len(ROLES), len(PERMISSIONS)
