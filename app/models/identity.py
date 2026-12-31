"""Identity and role-based access control models."""

from flask_login import UserMixin
from sqlalchemy.orm import Mapped, mapped_column, relationship
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db
from app.models.base import TimestampMixin

role_permissions = db.Table(
    "role_permissions",
    db.Column(
        "role_id", db.Integer, db.ForeignKey("roles.id"), primary_key=True
    ),
    db.Column(
        "permission_id",
        db.Integer,
        db.ForeignKey("permissions.id"),
        primary_key=True,
    ),
)


class Role(TimestampMixin, db.Model):
    """A system role such as Police Operator or Auditor."""

    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(
        db.String(60), unique=True, index=True, nullable=False
    )
    display_name: Mapped[str] = mapped_column(db.String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(db.Text)

    users: Mapped[list["User"]] = relationship(back_populates="role")
    permissions: Mapped[list["Permission"]] = relationship(
        secondary=role_permissions, back_populates="roles"
    )


class Permission(TimestampMixin, db.Model):
    """A single capability, for example events.review."""

    __tablename__ = "permissions"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(
        db.String(100), unique=True, index=True, nullable=False
    )
    description: Mapped[str | None] = mapped_column(db.Text)

    roles: Mapped[list[Role]] = relationship(
        secondary=role_permissions, back_populates="permissions"
    )


class User(UserMixin, TimestampMixin, db.Model):
    """An authenticated system user."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(db.String(120), nullable=False)
    email: Mapped[str] = mapped_column(
        db.String(255), unique=True, index=True, nullable=False
    )
    phone: Mapped[str | None] = mapped_column(db.String(20))
    password_hash: Mapped[str] = mapped_column(db.String(255), nullable=False)
    role_id: Mapped[int] = mapped_column(
        db.ForeignKey("roles.id"), index=True, nullable=False
    )
    is_active: Mapped[bool] = mapped_column(
        db.Boolean, default=True, nullable=False
    )
    last_login_at: Mapped[object | None] = mapped_column(
        db.DateTime(timezone=True)
    )

    role: Mapped[Role] = relationship(back_populates="users")

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def has_permission(self, code: str) -> bool:
        if self.is_active is False:
            return False
        if self.role.name == "super_admin":
            return True
        return any(permission.code == code for permission in self.role.permissions)

