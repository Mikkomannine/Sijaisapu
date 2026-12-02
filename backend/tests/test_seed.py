"""Spec 001: data model and seed data."""

from datetime import date, datetime

import pytest
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Absence, Base


@pytest.fixture
def schema_session(db_session: Session) -> Session:
    """A fresh in-memory database with all tables created and no rows."""
    Base.metadata.create_all(db_session.get_bind())
    return db_session


def test_ac4_absence_table_has_no_reason_field(schema_session: Session) -> None:
    columns = {c["name"]: c for c in inspect(schema_session.get_bind()).get_columns("absence")}

    assert set(columns) == {
        "id",
        "cleaner_id",
        "start_date",
        "end_date",
        "recorded_at",
        "recorded_by",
    }
    assert columns["end_date"]["nullable"] is True


def test_sqlite_foreign_keys_enabled(schema_session: Session) -> None:
    """P-019: a reference to a missing cleaner is rejected."""
    schema_session.add(
        Absence(
            cleaner_id=999,
            start_date=date(2026, 12, 8),
            end_date=None,
            recorded_at=datetime(2026, 12, 8, 7, 30),
            recorded_by="Työnjohtaja",
        )
    )

    with pytest.raises(IntegrityError):
        schema_session.commit()
