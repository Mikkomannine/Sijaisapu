"""Database tables of the data model (spec 001, plan chapter 6)."""

import datetime as dt
from typing import Any

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.enums import AccessType, JobStatus, RecipientType
from app.models import Base


def _enum_column(enum_class: type) -> Enum:
    # Stored as plain strings; the stored value equals the member name.
    return Enum(enum_class, native_enum=False, validate_strings=True)


class Cleaner(Base):
    __tablename__ = "cleaner"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String)
    home_area: Mapped[str] = mapped_column(String)
    home_lat: Mapped[float]
    home_lon: Mapped[float]
    workday_start: Mapped[dt.time]
    workday_end: Mapped[dt.time]
    max_work_minutes: Mapped[int]
    no_pets: Mapped[bool] = mapped_column(default=False)
    active: Mapped[bool] = mapped_column(default=True)


class Customer(Base):
    __tablename__ = "customer"
    __table_args__ = (
        CheckConstraint("visits_per_month IN (1, 2, 4)", name="ck_customer_visits_per_month"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String)
    street_address: Mapped[str] = mapped_column(String)
    postal_code: Mapped[str] = mapped_column(String)
    area: Mapped[str] = mapped_column(String)
    municipality: Mapped[str] = mapped_column(String)
    lat: Mapped[float]
    lon: Mapped[float]
    access_type: Mapped[AccessType] = mapped_column(_enum_column(AccessType))
    # Set only when access_type is KEY_WITH_CLEANER.
    key_holder_id: Mapped[int | None] = mapped_column(ForeignKey("cleaner.id"))
    # None means the home has no pets.
    pets: Mapped[str | None] = mapped_column(String)
    has_alarm: Mapped[bool] = mapped_column(default=False)
    instructions: Mapped[str] = mapped_column(String, default="")
    regular_cleaner_id: Mapped[int] = mapped_column(ForeignKey("cleaner.id"))
    visits_per_month: Mapped[int]


class Job(Base):
    __tablename__ = "job"
    __table_args__ = (
        CheckConstraint("duration_min > 0", name="ck_job_duration_min"),
        CheckConstraint("version >= 1", name="ck_job_version"),
        Index("ix_job_assigned_cleaner_id_date", "assigned_cleaner_id", "date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customer.id"))
    date: Mapped[dt.date] = mapped_column(index=True)
    start_time: Mapped[dt.time]
    duration_min: Mapped[int]
    # None e.g. for a cancelled job (later specs).
    assigned_cleaner_id: Mapped[int | None] = mapped_column(ForeignKey("cleaner.id"))
    # Regular cleaner at the time the job was created.
    original_cleaner_id: Mapped[int] = mapped_column(ForeignKey("cleaner.id"))
    status: Mapped[JobStatus] = mapped_column(_enum_column(JobStatus))
    door_confirmed_at: Mapped[dt.datetime | None] = mapped_column(DateTime)
    # Start time before the first move; None if the time was never moved (spec 004, P-027).
    original_start_time: Mapped[dt.time | None]
    # Date before the first move; None if the job was never moved to another day (spec 005,
    # P-030).
    original_date: Mapped[dt.date | None] = mapped_column(default=None)
    # When the messages of the confirmed substitute were sent (UTC); reset by a new assignment.
    messages_sent_at: Mapped[dt.datetime | None] = mapped_column(DateTime)
    version: Mapped[int] = mapped_column(default=1)


class Absence(Base):
    """Only dates are stored, never a reason or diagnosis (P-009)."""

    __tablename__ = "absence"

    id: Mapped[int] = mapped_column(primary_key=True)
    cleaner_id: Mapped[int] = mapped_column(ForeignKey("cleaner.id"))
    start_date: Mapped[dt.date]
    end_date: Mapped[dt.date | None]
    recorded_at: Mapped[dt.datetime] = mapped_column(DateTime)
    recorded_by: Mapped[str] = mapped_column(String)


class Notification(Base):
    __tablename__ = "notification"

    id: Mapped[int] = mapped_column(primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("job.id"))
    recipient_type: Mapped[RecipientType] = mapped_column(_enum_column(RecipientType))
    recipient_id: Mapped[int]
    channel: Mapped[str] = mapped_column(String)
    message: Mapped[str] = mapped_column(Text)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime)


class AuditEvent(Base):
    __tablename__ = "audit_event"

    id: Mapped[int] = mapped_column(primary_key=True)
    occurred_at: Mapped[dt.datetime] = mapped_column(DateTime)
    actor: Mapped[str] = mapped_column(String)
    action: Mapped[str] = mapped_column(String)
    job_id: Mapped[int | None] = mapped_column(ForeignKey("job.id"))
    details: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
