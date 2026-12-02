"""Spec 001: seed data at startup and demo reset."""

from datetime import date, datetime, time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, inspect, select, text, update
from sqlalchemy.orm import Session

from app.config import Settings
from app.db.session import make_engine, make_session_factory
from app.domain.enums import JobStatus, RecipientType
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


def _change_everything(session: Session) -> None:
    """Changes a job and adds an absence, a notification and an audit event."""
    session.execute(
        update(Job)
        .where(Job.id == 1)
        .values(status=JobStatus.REASSIGNED, assigned_cleaner_id=2, version=2)
    )
    session.add(
        Absence(
            cleaner_id=1,
            start_date=date(2026, 12, 8),
            end_date=date(2026, 12, 9),
            recorded_at=datetime(2026, 12, 8, 7, 30),
            recorded_by="Työnjohtaja",
        )
    )
    session.add(
        Notification(
            job_id=1,
            recipient_type=RecipientType.CUSTOMER,
            recipient_id=1,
            channel="DEMO",
            message="Siivoojanne vaihtuu.",
            created_at=datetime(2026, 12, 8, 7, 35),
        )
    )
    session.add(
        AuditEvent(
            occurred_at=datetime(2026, 12, 8, 7, 35),
            actor="Työnjohtaja",
            action="JOB_REASSIGNED",
            job_id=1,
            details={"from": 1, "to": 2},
        )
    )
    session.commit()


def _expected_counts(expected: dict[str, list[tuple]]) -> dict[str, int]:
    return {
        "cleaners": len(expected["cleaner"]),
        "customers": len(expected["customer"]),
        "jobs": len(expected["job"]),
    }


def test_ac10_reset_restores_initial_data(client: TestClient) -> None:
    expected = _expected_snapshot()
    with _session(client) as session:
        _change_everything(session)
        assert snapshot(session) != expected

    response = client.post("/api/demo/reset")

    assert response.status_code == 200
    assert response.json() == _expected_counts(expected)
    with _session(client) as session:
        # The reset itself is logged (spec 004 AC-22, M-1): compare without the audit log.
        assert _without_audit(snapshot(session)) == _without_audit(expected)
        for model in (Absence, Notification):
            assert _count(session, model) == 0, model.__tablename__
        actions = session.scalars(select(AuditEvent.action)).all()
    assert actions == ["DEMO_RESET"]


def _without_audit(rows: dict[str, list[tuple]]) -> dict[str, list[tuple]]:
    return {table: table_rows for table, table_rows in rows.items() if table != "audit_event"}


def test_ac10_reset_documented_in_openapi(client: TestClient) -> None:
    operation = client.get("/openapi.json").json()["paths"]["/api/demo/reset"]["post"]

    assert operation["tags"] == ["demo"]
    assert {"200", "500"} <= set(operation["responses"])


def _duplicate_cleaners() -> list[Cleaner]:
    """Two cleaners with the same id: inserting them fails half-way through the reset."""
    return [
        Cleaner(
            id=1,
            name="Testi T.",
            home_area="Kerava",
            home_lat=60.403,
            home_lon=25.105,
            workday_start=time(8, 0),
            workday_end=time(17, 0),
            max_work_minutes=480,
            no_pets=False,
            active=True,
        )
        for _ in range(2)
    ]


def test_e1_failed_reset_rolls_back(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    with _session(client) as session:
        _change_everything(session)
        changed = snapshot(session)
    monkeypatch.setattr("app.seed.loader.build_seed_data", _duplicate_cleaners)

    response = client.post("/api/demo/reset")

    assert response.status_code == 500
    assert response.json() == {"detail": "Demo reset failed"}
    with _session(client) as session:
        assert snapshot(session) == changed


def _raise_unexpected_error() -> list[Cleaner]:
    raise RuntimeError("unexpected failure while building the seed data")


def test_e1_unexpected_error_rolls_back_with_documented_500(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Any failure, not only a database error, gives the documented 500 body (M-1)."""
    with _session(client) as session:
        _change_everything(session)
        changed = snapshot(session)
    monkeypatch.setattr("app.seed.loader.build_seed_data", _raise_unexpected_error)

    response = client.post("/api/demo/reset")

    assert response.status_code == 500
    assert response.json() == {"detail": "Demo reset failed"}
    with _session(client) as session:
        assert snapshot(session) == changed


def test_e2_two_resets_give_same_state(client: TestClient) -> None:
    expected = _expected_snapshot()

    first = client.post("/api/demo/reset")
    second = client.post("/api/demo/reset")

    assert first.status_code == second.status_code == 200
    assert first.json() == second.json() == _expected_counts(expected)
    with _session(client) as session:
        # Only the second reset's event remains (spec 004 AC-22, M-1).
        assert _without_audit(snapshot(session)) == _without_audit(expected)
        actions = session.scalars(select(AuditEvent.action)).all()
    assert actions == ["DEMO_RESET"]
