"""SQLAlchemy models (spec 001)."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


# Imported after Base so that the tables register in Base.metadata.
from app.models.tables import (  # noqa: E402
    Absence,
    AuditEvent,
    Cleaner,
    Customer,
    Job,
    Notification,
)

__all__ = ["Absence", "AuditEvent", "Base", "Cleaner", "Customer", "Job", "Notification"]
