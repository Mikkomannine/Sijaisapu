"""Spec 003: work queue GET /api/queue (AC-16, AC-17)."""

from datetime import date

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Cleaner
from app.seed import scenario

TUESDAY = date(2026, 12, 8)
WEDNESDAY = date(2026, 12, 9)

JOB_FIELDS = {
    "id",
    "date",
    "start_time",
    "end_time",
    "duration_min",
    "status",
    "version",
    "customer_id",
    "customer_name",
    "municipality",
    "area",
    "access_type",
    "assigned_cleaner_id",
    "assigned_cleaner_name",
}


def _session(client: TestClient) -> Session:
    return client.app.state.session_factory()


def _cleaner_id(client: TestClient, name: str) -> int:
    with _session(client) as session:
        return session.scalars(select(Cleaner.id).where(Cleaner.name == name)).one()


def _record(client: TestClient, name: str, start: date, end: date) -> list[dict]:
    response = client.post(
        "/api/absences",
        json={
            "cleaner_id": _cleaner_id(client, name),
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
        },
    )
    assert response.status_code == 201
    return response.json()["affected_jobs"]


def _queue(client: TestClient) -> list[dict]:
    response = client.get("/api/queue")
    assert response.status_code == 200
    return response.json()


def test_ac16_queue_sorted_with_fields(client: TestClient) -> None:
    laura_jobs = _record(client, scenario.LAURA_NAME, TUESDAY, WEDNESDAY)
    sari_jobs = _record(client, scenario.SARI_NAME, TUESDAY, WEDNESDAY)
    recorded = {job["id"]: job for job in laura_jobs + sari_jobs}

    queue = _queue(client)

    assert sorted(job["id"] for job in queue) == sorted(recorded)
    keys = [(job["date"], job["start_time"], job["id"]) for job in queue]
    assert keys == sorted(keys)
    # The two cleaners' jobs interleave: the queue is not grouped by cleaner.
    names = [job["assigned_cleaner_name"] for job in queue]
    changes = sum(1 for a, b in zip(names, names[1:], strict=False) if a != b)
    assert changes > 1
    for job in queue:
        assert set(job) == JOB_FIELDS
        assert job == recorded[job["id"]]
        assert job["status"] == "NEEDS_ACTION"
        assert job["assigned_cleaner_name"] in {scenario.LAURA_NAME, scenario.SARI_NAME}


def test_ac16_empty_queue_is_empty_list(client: TestClient) -> None:
    assert _queue(client) == []


def test_ac17_laura_scenario_queue_order(client: TestClient) -> None:
    recorded = _record(client, scenario.LAURA_NAME, TUESDAY, WEDNESDAY)

    assert len(recorded) == 4
    queue = _queue(client)
    assert [(j["customer_name"], j["date"], j["start_time"]) for j in queue] == [
        (scenario.LAUTTASAARI_CUSTOMER_NAME, "2026-12-08", "09:00:00"),
        (scenario.LEPPAVAARA_CUSTOMER_NAME, "2026-12-08", "12:30:00"),
        (scenario.KERAVA_CUSTOMER_NAME, "2026-12-09", "09:00:00"),
        (scenario.NURMIJARVI_CUSTOMER_NAME, "2026-12-09", "13:00:00"),
    ]
    assert [j["id"] for j in queue] == [j["id"] for j in recorded]
    assert all(j["assigned_cleaner_name"] == scenario.LAURA_NAME for j in queue)
