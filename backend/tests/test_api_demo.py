"""Spec 001: seed data at startup and demo reset."""

from datetime import date, datetime
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import func, inspect, select, text, update
from sqlalchemy.orm import Session

from app.config import Settings
from app.db.session import make_engine, make_session_factory
from app.domain.enums import JobStatus
from app.main import create_app
from app.models import Absence, AuditEvent, Cleaner, Customer, Job, Notification
from app.seed.loader import recreate_schema, reset_demo_data
from tests.helpers import snapshot

ALL_TABLES = {"cleaner", "customer", "job", "absence", "notification", "audit_event"}


def _expected_snapshot() -> dict[str, list[tuple]]:
    """The initial state, built in a fresh in-memory database."""
    engine = make_engine("sqlite://")
    try:
        recreate_schema(engine)
        with make_session_factory(engine)() as session:
            reset_demo_data(session)
            return snapshot(session)
    finally:
        engine.dispose()


def _file_settings(tmp_path: Path) -> Settings:
    return Settings(
        database_url=f"sqlite:///{(tmp_path / 'demo.db').as_posix()}", frontend_dist=None
    )


def _session(client: TestClient) -> Session:
    return client.app.state.session_factory()


def _count(session: Session, model: type) -> int:
    return session.scalar(select(func.count()).select_from(model))


def test_ac1_startup_creates_all_tables_with_seed_data(client: TestClient) -> None:
    with _session(client) as session:
        assert ALL_TABLES <= set(inspect(session.get_bind()).get_table_names())
        for model in (Cleaner, Customer, Job):
            assert _count(session, model) > 0, model.__tablename__
        for model in (Absence, Notification, AuditEvent):
            assert _count(session, model) == 0, model.__tablename__


def test_ac2_restart_restores_initial_data(tmp_path: Path) -> None:
    settings = _file_settings(tmp_path)

    with TestClient(create_app(settings)) as first, _session(first) as session:
        session.execute(update(Job).where(Job.id == 1).values(status=JobStatus.NEEDS_ACTION))
        session.add(
            Absence(
                cleaner_id=1,
                start_date=date(2026, 12, 8),
                end_date=None,
                recorded_at=datetime(2026, 12, 8, 7, 30),
                recorded_by="Työnjohtaja",
            )
        )
        session.commit()
        assert snapshot(session) != _expected_snapshot()

    with TestClient(create_app(settings)) as second, _session(second) as session:
        assert snapshot(session) == _expected_snapshot()


def test_e3_startup_replaces_old_schema(tmp_path: Path) -> None:
    settings = _file_settings(tmp_path)
    old_engine = make_engine(settings.database_url)
    with old_engine.begin() as connection:
        connection.execute(text("CREATE TABLE job (id INTEGER PRIMARY KEY, legacy_note TEXT)"))
        connection.execute(text("INSERT INTO job (id, legacy_note) VALUES (1, 'old version')"))
    old_engine.dispose()

    with TestClient(create_app(settings)) as client, _session(client) as session:
        assert snapshot(session) == _expected_snapshot()
