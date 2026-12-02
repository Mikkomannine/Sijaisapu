"""Spec 001: data model and seed data."""

import re
from datetime import date, datetime, time

import pytest
from sqlalchemy import inspect, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.session import make_engine, make_session_factory
from app.models import Absence, Base, Cleaner
from app.seed.loader import recreate_schema, reset_demo_data
from tests.helpers import snapshot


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


def _fresh_seed_snapshot() -> dict[str, list[tuple]]:
    engine = make_engine("sqlite://")
    try:
        recreate_schema(engine)
        with make_session_factory(engine)() as session:
            reset_demo_data(session)
            return snapshot(session)
    finally:
        engine.dispose()


def test_ac3_seed_is_deterministic() -> None:
    first = _fresh_seed_snapshot()
    second = _fresh_seed_snapshot()

    assert first["cleaner"], "seed data must not be empty"
    assert first == second


def _cleaners(session: Session) -> list[Cleaner]:
    return list(session.scalars(select(Cleaner).order_by(Cleaner.id)))


def test_ac5_cleaners_are_twelve_with_initial_names(seeded_session: Session) -> None:
    cleaners = _cleaners(seeded_session)

    assert [c.id for c in cleaners] == list(range(1, 13))
    for cleaner in cleaners:
        assert re.fullmatch(r"[A-ZÅÄÖ][a-zåäö]+ [A-ZÅÄÖ]\.", cleaner.name), cleaner.name
    assert len({c.name for c in cleaners}) == 12


def test_ac5_cleaner_fields_are_filled(seeded_session: Session) -> None:
    cleaners = _cleaners(seeded_session)

    assert len(cleaners) == 12
    for cleaner in cleaners:
        assert cleaner.home_area
        # Capital region of Finland, roughly.
        assert 60.0 < cleaner.home_lat < 60.7
        assert 24.5 < cleaner.home_lon < 25.4
        assert cleaner.workday_start == time(8, 0)
        assert cleaner.workday_end == time(17, 0)
        assert cleaner.max_work_minutes == 480
        assert cleaner.active is True
