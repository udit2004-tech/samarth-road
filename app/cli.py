"""Command line commands for SAMARTH-Road administration."""

import click
from flask import Flask

from app.extensions import db
from app.models import Role, User
from app.services.audit import record_audit
from app.services.demo_seed import seed_demo
from app.services.seed import seed_rbac


def register_cli(app: Flask) -> None:
    """Register custom Flask CLI commands."""

    @app.cli.command("seed-rbac")
    def seed_rbac_command():
        """Create or update the nine roles and their permissions."""
        roles, permissions = seed_rbac()
        click.echo(f"Seeded {roles} roles and {permissions} permissions.")

    @app.cli.command("seed-demo")
    def seed_demo_command():
        """Insert clearly labelled simulated demo data."""
        result = seed_demo()
        click.echo(f"Demo data ready: {result}")

    @app.cli.command("create-admin")
    @click.option("--name", prompt="Full name")
    @click.option("--email", prompt="Email")
    @click.password_option()
    def create_admin_command(name, email, password):
        """Create the first Super Administrator account."""
        seed_rbac()
        email = email.strip().lower()
        if User.query.filter_by(email=email).first() is not None:
            raise click.ClickException("A user with this email already exists.")
        if len(password) < 10:
            raise click.ClickException(
                "Password must be at least 10 characters long."
            )
        role = Role.query.filter_by(name="super_admin").first()
        user = User(full_name=name.strip(), email=email, role=role)
        user.set_password(password)
        db.session.add(user)
        db.session.flush()
        record_audit(
            "admin.created", user=user, entity_type="user", entity_id=user.id
        )
        db.session.commit()
        click.echo(f"Super Administrator created: {email}")
