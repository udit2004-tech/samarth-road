"""Core operational models shared by every SAMARTH-Road module."""

from datetime import date, datetime

from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db
from app.models.base import TimestampMixin


class Vehicle(TimestampMixin, db.Model):
    """A vehicle observed by the system or returned by a mock adapter."""

    __tablename__ = "vehicles"

    id: Mapped[int] = mapped_column(primary_key=True)
    registration_number: Mapped[str] = mapped_column(
        db.String(20), unique=True, index=True, nullable=False
    )
    category: Mapped[str] = mapped_column(
        db.String(50), index=True, nullable=False
    )
    make: Mapped[str | None] = mapped_column(db.String(80))
    model: Mapped[str | None] = mapped_column(db.String(80))
    colour: Mapped[str | None] = mapped_column(db.String(50))
    fuel_type: Mapped[str | None] = mapped_column(db.String(30))
    insurance_status: Mapped[str] = mapped_column(
        db.String(30), default="unknown", nullable=False
    )
    insurance_expiry: Mapped[date | None] = mapped_column(db.Date)
    puc_status: Mapped[str] = mapped_column(
        db.String(30), default="unknown", nullable=False
    )
    puc_expiry: Mapped[date | None] = mapped_column(db.Date)
    data_source: Mapped[str] = mapped_column(
        db.String(30), default="mock", nullable=False
    )

    events: Mapped[list["Event"]] = relationship(back_populates="vehicle")


class IoTDevice(TimestampMixin, db.Model):
    """A camera, sensor node, Arduino or ESP32 device."""

    __tablename__ = "iot_devices"

    id: Mapped[int] = mapped_column(primary_key=True)
    device_code: Mapped[str] = mapped_column(
        db.String(60), unique=True, index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(db.String(120), nullable=False)
    device_type: Mapped[str] = mapped_column(
        db.String(60), index=True, nullable=False
    )
    status: Mapped[str] = mapped_column(
        db.String(30), default="offline", index=True, nullable=False
    )
    location_name: Mapped[str | None] = mapped_column(db.String(160))
    latitude: Mapped[float | None] = mapped_column(db.Float)
    longitude: Mapped[float | None] = mapped_column(db.Float)
    firmware_version: Mapped[str | None] = mapped_column(db.String(50))
    last_seen_at: Mapped[datetime | None] = mapped_column(
        db.DateTime(timezone=True)
    )
    config: Mapped[dict] = mapped_column(db.JSON, default=dict, nullable=False)

    events: Mapped[list["Event"]] = relationship(back_populates="device")


class Event(TimestampMixin, db.Model):
    """A suspected event or alert requiring review where applicable."""

    __tablename__ = "events"

    id: Mapped[int] = mapped_column(primary_key=True)
    event_type: Mapped[str] = mapped_column(
        db.String(80), index=True, nullable=False
    )
    module: Mapped[str] = mapped_column(
        db.String(60), index=True, nullable=False
    )
    severity: Mapped[str] = mapped_column(
        db.String(20), default="info", index=True, nullable=False
    )
    status: Mapped[str] = mapped_column(
        db.String(30), default="open", index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(db.String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(db.Text)
    source_type: Mapped[str] = mapped_column(
        db.String(20), default="simulated", nullable=False
    )
    confidence: Mapped[float | None] = mapped_column(db.Float)
    location_name: Mapped[str | None] = mapped_column(db.String(160))
    latitude: Mapped[float | None] = mapped_column(db.Float)
    longitude: Mapped[float | None] = mapped_column(db.Float)
    vehicle_id: Mapped[int | None] = mapped_column(
        db.ForeignKey("vehicles.id"), index=True
    )
    device_id: Mapped[int | None] = mapped_column(
        db.ForeignKey("iot_devices.id"), index=True
    )
    reviewed_by_id: Mapped[int | None] = mapped_column(
        db.ForeignKey("users.id"), index=True
    )
    review_status: Mapped[str] = mapped_column(
        db.String(30), default="pending", index=True, nullable=False
    )
    event_metadata: Mapped[dict] = mapped_column(
        db.JSON, default=dict, nullable=False
    )
    occurred_at: Mapped[datetime] = mapped_column(
        db.DateTime(timezone=True), index=True, nullable=False
    )

    vehicle: Mapped[Vehicle | None] = relationship(back_populates="events")
    device: Mapped[IoTDevice | None] = relationship(back_populates="events")
    evidence: Mapped[list["Evidence"]] = relationship(
        back_populates="event", cascade="all, delete-orphan"
    )


class Evidence(TimestampMixin, db.Model):
    """Image, video, audio or document evidence linked to an event."""

    __tablename__ = "evidence"

    id: Mapped[int] = mapped_column(primary_key=True)
    event_id: Mapped[int] = mapped_column(
        db.ForeignKey("events.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    file_path: Mapped[str] = mapped_column(db.String(500), nullable=False)
    media_type: Mapped[str] = mapped_column(db.String(30), nullable=False)
    mime_type: Mapped[str | None] = mapped_column(db.String(100))
    sha256: Mapped[str | None] = mapped_column(db.String(64), index=True)
    captured_at: Mapped[datetime | None] = mapped_column(
        db.DateTime(timezone=True)
    )

    event: Mapped[Event] = relationship(back_populates="evidence")


class Notification(TimestampMixin, db.Model):
    """A dashboard, email, SMS, WhatsApp or IoT notification record."""

    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(
        db.ForeignKey("users.id"), index=True
    )
    event_id: Mapped[int | None] = mapped_column(
        db.ForeignKey("events.id"), index=True
    )
    channel: Mapped[str] = mapped_column(db.String(30), nullable=False)
    title: Mapped[str] = mapped_column(db.String(200), nullable=False)
    body: Mapped[str] = mapped_column(db.Text, nullable=False)
    status: Mapped[str] = mapped_column(
        db.String(30), default="pending", index=True, nullable=False
    )
    sent_at: Mapped[datetime | None] = mapped_column(
        db.DateTime(timezone=True)
    )


class AuditLog(db.Model):
    """Immutable record of an important user or system action."""

    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(
        db.ForeignKey("users.id"), index=True
    )
    action: Mapped[str] = mapped_column(
        db.String(100), index=True, nullable=False
    )
    entity_type: Mapped[str | None] = mapped_column(db.String(80), index=True)
    entity_id: Mapped[str | None] = mapped_column(db.String(80), index=True)
    details: Mapped[dict] = mapped_column(db.JSON, default=dict, nullable=False)
    ip_address: Mapped[str | None] = mapped_column(db.String(45))
    user_agent: Mapped[str | None] = mapped_column(db.String(500))
    created_at: Mapped[datetime] = mapped_column(
        db.DateTime(timezone=True), index=True, nullable=False
    )


class SystemSetting(TimestampMixin, db.Model):
    """A configurable system value managed from the dashboard."""

    __tablename__ = "system_settings"

    id: Mapped[int] = mapped_column(primary_key=True)
    key: Mapped[str] = mapped_column(
        db.String(120), unique=True, index=True, nullable=False
    )
    value: Mapped[dict] = mapped_column(db.JSON, default=dict, nullable=False)
    description: Mapped[str | None] = mapped_column(db.Text)
    is_public: Mapped[bool] = mapped_column(
        db.Boolean, default=False, nullable=False
    )
