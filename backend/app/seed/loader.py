"""Creates the schema and loads the seed data (spec 001)."""

from dataclasses import dataclass

from sqlalchemy import Engine, delete
from sqlalchemy.orm import Session

from app.models import Absence, AuditEvent, Base, Cleaner, Customer, Job, Notification
from app.seed.generator import build_seed_data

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


def reset_demo_data(session: Session) -> SeedCounts:
    """Replaces all data with the seed data in one transaction: all or nothing."""
    try:
        for model in _DELETE_ORDER:
            session.execute(delete(model))
        objects = build_seed_data()
        session.add_all(objects)
        session.commit()
    except Exception:
        session.rollback()
        raise
    return SeedCounts(
        cleaners=sum(isinstance(o, Cleaner) for o in objects),
        customers=sum(isinstance(o, Customer) for o in objects),
        jobs=sum(isinstance(o, Job) for o in objects),
    )
