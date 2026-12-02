"""Spec 003: day view GET /api/day (AC-12-AC-14, AC-19)."""

from datetime import date, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.domain.enums import JobStatus
from app.models import Absence, Cleaner, Customer, Job
from app.seed import scenario

TUESDAY = date(2026, 12, 8)  # demo date
WEDNESDAY = date(2026, 12, 9)
FRIDAY = date(2026, 12, 11)
SATURDAY = date(2026, 12, 12)
MONDAY_NEXT = date(2026, 12, 14)
PLAN_END = date(2026, 12, 18)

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
CLEANER_FIELDS = {"id", "name", "workday_start", "workday_end", "absent", "jobs"}


def _session(client: TestClient) -> Session:
    return client.app.state.session_factory()


def _get_day(client: TestClient, day: date | None = None) -> dict:
    params = {"date": day.isoformat()} if day else {}
    response = client.get("/api/day", params=params)
    assert response.status_code == 200
    return response.json()


def _cleaner_id(session: Session, name: str) -> int:
    return session.scalars(select(Cleaner.id).where(Cleaner.name == name)).one()


def _add_absence(client: TestClient, name: str, start: date, end: date | None) -> None:
    with _session(client) as session:
        session.add(
            Absence(
                cleaner_id=_cleaner_id(session, name),
                start_date=start,
                end_date=end,
                recorded_at=datetime(2026, 12, 8, 6, 45),
                recorded_by="Työnjohtaja",
            )
        )
        session.commit()


def test_ac12_day_lists_all_active_cleaners_sorted_with_absence_flag(
    client: TestClient,
) -> None:
    body = _get_day(client, TUESDAY)

    with _session(client) as session:
        expected = session.execute(
            select(Cleaner.id, Cleaner.name).where(Cleaner.active).order_by(Cleaner.name)
        ).all()
    assert len(expected) == 12
    cleaners = body["cleaners"]
    assert [(c["id"], c["name"]) for c in cleaners] == [tuple(row) for row in expected]
    assert all(set(c) == CLEANER_FIELDS for c in cleaners)
    assert all(c["absent"] is False for c in cleaners)
    # Ville E. has no jobs on Wednesday, but is listed.
    wednesday = {c["name"]: c for c in _get_day(client, WEDNESDAY)["cleaners"]}
    assert wednesday["Ville E."]["jobs"] == []

    with _session(client) as session:
        session.execute(update(Cleaner).where(Cleaner.name == "Ville E.").values(active=False))
        session.commit()
    names = [c["name"] for c in _get_day(client, TUESDAY)["cleaners"]]
    assert "Ville E." not in names
    assert len(names) == 11


@pytest.mark.parametrize(
    ("start", "end", "absent_on"),
    [
        (TUESDAY, WEDNESDAY, {TUESDAY: True, WEDNESDAY: True, FRIDAY: False}),
        (WEDNESDAY, WEDNESDAY, {TUESDAY: False, WEDNESDAY: True, FRIDAY: False}),
        (WEDNESDAY, None, {TUESDAY: False, WEDNESDAY: True, FRIDAY: True}),
    ],
)
def test_ac12_absent_flag_follows_absence_dates(
    client: TestClient, start: date, end: date | None, absent_on: dict[date, bool]
) -> None:
    _add_absence(client, scenario.LAURA_NAME, start, end)

    for day, expected in absent_on.items():
        cleaners = {c["name"]: c for c in _get_day(client, day)["cleaners"]}
        assert cleaners[scenario.LAURA_NAME]["absent"] is expected
        assert not any(c["absent"] for name, c in cleaners.items() if name != scenario.LAURA_NAME)


def test_ac13_day_jobs_sorted_with_fields(client: TestClient) -> None:
    body = _get_day(client, TUESDAY)

    with _session(client) as session:
        rows = session.execute(
            select(Job, Customer, Cleaner.name)
            .join(Customer, Job.customer_id == Customer.id)
            .join(Cleaner, Job.assigned_cleaner_id == Cleaner.id)
            .where(Job.date == TUESDAY)
        ).all()
    expected = {
        job.id: {
            "id": job.id,
            "date": job.date.isoformat(),
            "start_time": job.start_time.isoformat(),
            "end_time": (
                datetime.combine(job.date, job.start_time) + timedelta(minutes=job.duration_min)
            )
            .time()
            .isoformat(),
            "duration_min": job.duration_min,
            "status": job.status.value,
            "version": job.version,
            "customer_id": customer.id,
            "customer_name": customer.name,
            "municipality": customer.municipality,
            "area": customer.area,
            "access_type": customer.access_type.value,
            "assigned_cleaner_id": job.assigned_cleaner_id,
            "assigned_cleaner_name": cleaner_name,
        }
        for job, customer, cleaner_name in rows
    }

    seen: list[int] = []
    for cleaner in body["cleaners"]:
        jobs = cleaner["jobs"]
        starts = [j["start_time"] for j in jobs]
        assert starts == sorted(starts)
        for job in jobs:
            assert set(job) == JOB_FIELDS
            assert job == expected[job["id"]]
            assert job["assigned_cleaner_id"] == cleaner["id"]
            seen.append(job["id"])
    assert sorted(seen) == sorted(expected)

    laura = next(c for c in body["cleaners"] if c["name"] == scenario.LAURA_NAME)
    assert [(j["customer_name"], j["start_time"], j["end_time"]) for j in laura["jobs"]] == [
        (scenario.LAUTTASAARI_CUSTOMER_NAME, "09:00:00", "11:30:00"),
        (scenario.LEPPAVAARA_CUSTOMER_NAME, "12:30:00", "15:30:00"),
    ]


def test_ac13_needs_action_job_stays_on_assignee_row(client: TestClient) -> None:
    with _session(client) as session:
        job_id = session.scalars(
            select(Job.id)
            .join(Customer)
            .where(Customer.name == scenario.LAUTTASAARI_CUSTOMER_NAME, Job.date == TUESDAY)
        ).one()
        session.execute(update(Job).where(Job.id == job_id).values(status=JobStatus.NEEDS_ACTION))
        session.commit()

    laura = next(
        c for c in _get_day(client, TUESDAY)["cleaners"] if c["name"] == scenario.LAURA_NAME
    )
    statuses = {j["id"]: j["status"] for j in laura["jobs"]}
    assert statuses[job_id] == "NEEDS_ACTION"


def test_ac14_day_defaults_to_demo_date(client: TestClient) -> None:
    body = _get_day(client)

    assert body["date"] == TUESDAY.isoformat()
    assert body == _get_day(client, TUESDAY)


@pytest.mark.parametrize("value", ["2026-13-40", "eilen", "8.12.2026"])
def test_ac14_invalid_date_is_422(client: TestClient, value: str) -> None:
    response = client.get("/api/day", params={"date": value})

    assert response.status_code == 422


def test_ac14_weekend_returns_cleaners_without_jobs(client: TestClient) -> None:
    body = _get_day(client, SATURDAY)

    assert body["date"] == SATURDAY.isoformat()
    assert len(body["cleaners"]) == 12
    assert all(c["jobs"] == [] for c in body["cleaners"])


@pytest.mark.parametrize(
    ("day", "previous", "following"),
    [
        (TUESDAY, None, WEDNESDAY),
        (WEDNESDAY, TUESDAY, date(2026, 12, 10)),
        (FRIDAY, date(2026, 12, 10), MONDAY_NEXT),
        (SATURDAY, FRIDAY, MONDAY_NEXT),
        (PLAN_END, date(2026, 12, 17), None),
    ],
)
def test_day_navigation_dates(
    client: TestClient, day: date, previous: date | None, following: date | None
) -> None:
    body = _get_day(client, day)

    assert body["previous_date"] == (previous.isoformat() if previous else None)
    assert body["next_date"] == (following.isoformat() if following else None)


def test_day_cleaner_workday_times(client: TestClient) -> None:
    body = _get_day(client, TUESDAY)

    with _session(client) as session:
        workdays = {
            c.id: (c.workday_start, c.workday_end) for c in session.scalars(select(Cleaner))
        }
    for cleaner in body["cleaners"]:
        start, end = workdays[cleaner["id"]]
        assert (cleaner["workday_start"], cleaner["workday_end"]) == (
            start.isoformat(),
            end.isoformat(),
        )


def test_ac15_laura_absent_on_tuesday_with_needs_action_jobs(client: TestClient) -> None:
    with _session(client) as session:
        laura_id = _cleaner_id(session, scenario.LAURA_NAME)
    response = client.post(
        "/api/absences",
        json={
            "cleaner_id": laura_id,
            "start_date": TUESDAY.isoformat(),
            "end_date": WEDNESDAY.isoformat(),
        },
    )
    assert response.status_code == 201

    cleaners = {c["name"]: c for c in _get_day(client, TUESDAY)["cleaners"]}

    laura = cleaners[scenario.LAURA_NAME]
    assert laura["absent"] is True
    assert [(j["customer_name"], j["start_time"], j["status"]) for j in laura["jobs"]] == [
        (scenario.LAUTTASAARI_CUSTOMER_NAME, "09:00:00", "NEEDS_ACTION"),
        (scenario.LEPPAVAARA_CUSTOMER_NAME, "12:30:00", "NEEDS_ACTION"),
    ]
    assert not any(c["absent"] for name, c in cleaners.items() if name != scenario.LAURA_NAME)
