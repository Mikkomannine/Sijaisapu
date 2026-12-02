"""Creates the schema and loads the seed data (spec 001)."""

import datetime as dt
from dataclasses import dataclass

from sqlalchemy import Engine, delete
from sqlalchemy.orm import Session

from app.domain.events import AuditAction
from app.models import Absence, AuditEvent, Base, Cleaner, Customer, Job, Notification
from app.seed.generator import build_seed_data
from app.services.audit import add_event

# Children before parents, so that foreign keys hold during the deletes (P-019).
_DELETE_ORDER = (AuditEvent, Notification, Absence, Job, Customer, Cleaner)


@dataclass(frozen=True)
class SeedCounts:
    cleaners: int
    customers: int
    jobs: int


def recreate_schema(engine: Engine) -> None:
    """Drops the known tables and creates them again, so an old schema never blocks startup."""
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)


def reset_demo_data(session: Session, *, reset_at: dt.datetime | None = None) -> SeedCounts:
    """Replaces all data with the seed data in one transaction: all or nothing.

    With `reset_at` the reset is logged in the same transaction (spec 004 AC-22). Startup
    gives no time, so the log is empty after startup (spec 001 AC-1).
    """
    try:
        for model in _DELETE_ORDER:
            session.execute(delete(model))
        objects = build_seed_data()
        session.add_all(objects)
        if reset_at is not None:
            add_event(session, AuditAction.DEMO_RESET, now=reset_at)
        session.commit()
    except Exception:
        session.rollback()
        raise
    return SeedCounts(
        cleaners=sum(isinstance(o, Cleaner) for o in objects),
        customers=sum(isinstance(o, Customer) for o in objects),
        jobs=sum(isinstance(o, Job) for o in objects),
    )
