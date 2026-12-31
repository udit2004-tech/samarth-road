# SAMARTH-Road Backend Architecture

## Stack

- Python 3.12, Flask application factory
- Flask-SQLAlchemy with SQLite locally, PostgreSQL-ready
- Flask-Migrate for schema migrations
- Flask-Login sessions with role-based access control
- Flask-WTF CSRF protection, Flask-Limiter rate limiting
- Flask-SocketIO for the real-time phase

## Core tables

roles, permissions, role_permissions, users, vehicles, events,
evidence, iot_devices, notifications, audit_logs, system_settings.

## Relationships

- A role has many users and many permissions.
- A vehicle and an IoT device can each have many events.
- An event can have many evidence records and notifications.
- A user reviews events and owns audit-log entries.

## Safety and honesty

- Government integrations are mock adapters until authorized access
  exists; payments run in a sandbox with HMAC signature verification.
- Important operations write audit-log entries.
- Hardware control is miniature/demo only and must never control real
  public signals, bollards, fuel dispensers or vehicles.
