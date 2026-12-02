"""Test helpers shared by several test modules."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Base


def snapshot(session: Session) -> dict[str, list[tuple]]:
    """All rows of every table, ordered by id. Equal snapshots mean equal data."""
    return {
        table.name: [tuple(row) for row in session.execute(select(table).order_by(table.c.id))]
        for table in Base.metadata.sorted_tables
    }
