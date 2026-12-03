"""Spec 003: recording an absence POST /api/absences (AC-1-AC-8)."""

from collections.abc import Callable
from datetime import UTC, date, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.domain.enums import JobStatus
from app.models import Absence, Cleaner, Customer, Job
from app.seed import scenario
from app.services.candidates import evaluate_job_candidates
from tests.helpers import snapshot

MONDAY = date(2026, 12, 7)
TUESDAY = date(2026, 12, 8)  # demo date
WEDNESDAY = date(2026, 12, 9)
THURSDAY = date(2026, 12, 10)
FRIDAY = date(2026, 12, 11)
SATURDAY = date(2026, 12, 12)
SUNDAY = date(2026, 12, 13)

LAURA_JOBS = [
    (scenario.LAUTTASAARI_CUSTOMER_NAME, TUESDAY),
    (scenario.LEPPAVAARA_CUSTOMER_NAME, TUESDAY),
    (scenario.KERAVA_CUSTOMER_NAME, WEDNESDAY),
    (scenario.NURMIJARVI_CUSTOMER_NAME, WEDNESDAY),
]
ABSENCE_FIELDS = {"id", "cleaner_id", "start_date", "end_date", "recorded_at", "recorded_by"}
RESPONSE_FIELDS = {
    "cleaner_id",
    "cleaner_name",
    "start_date",
    "end_date",
    "affected_count",
    "affected_jobs",
    "absence",
}


def _session(client: TestClient) -> Session:
    return client.app.state.session_factory()


def _cleaner_id(client: TestClient, name: str) -> int:
    with _session(client) as session:
        return session.scalars(select(Cleaner.id).where(Cleaner.name == name)).one()


def _job_id(client: TestClient, customer_name: str, day: date) -> int:
    with _session(client) as session:
        return session.scalars(
            select(Job.id).join(Customer).where(Customer.name == customer_name, Job.date == day)
        ).one()


def _snapshot(client: TestClient) -> dict[str, list[tuple]]:
    with _session(client) as session:
        return snapshot(session)


def _post(client: TestClient, cleaner_id: int, start: date, end: date | None, **extra: object):
    body: dict[str, object] = {"cleaner_id": cleaner_id, "start_date": start.isoformat()}
    if end is not None:
        body["end_date"] = end.isoformat()
    body.update(extra)
    return client.post("/api/absences", json=body)


def _utc_now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def test_ac1_records_absence_with_only_dates_and_recorder(client: TestClient) -> None:
    laura_id = _cleaner_id(client, scenario.LAURA_NAME)
    before = _utc_now()

    response = _post(client, laura_id, TUESDAY, WEDNESDAY)

    after = _utc_now()
    assert response.status_code == 201
    body = response.json()
    assert set(body) == RESPONSE_FIELDS
    absence = body["absence"]
    assert set(absence) == ABSENCE_FIELDS
    assert absence["cleaner_id"] == laura_id
    assert absence["start_date"] == TUESDAY.isoformat()
    assert absence["end_date"] == WEDNESDAY.isoformat()
    assert absence["recorded_by"] == "Työnjohtaja"
    assert before <= datetime.fromisoformat(absence["recorded_at"]) <= after
    assert body["cleaner_id"] == laura_id
    assert body["cleaner_name"] == scenario.LAURA_NAME

    with _session(client) as session:
        rows = session.scalars(select(Absence)).all()
    assert len(rows) == 1
    row = rows[0]
    assert (row.id, row.cleaner_id, row.start_date, row.end_date, row.recorded_by) == (
        absence["id"],
        laura_id,
        TUESDAY,
        WEDNESDAY,
        "Työnjohtaja",
    )


def test_ac1_reason_field_is_rejected(client: TestClient) -> None:
    laura_id = _cleaner_id(client, scenario.LAURA_NAME)
    before = _snapshot(client)

    response = _post(client, laura_id, TUESDAY, WEDNESDAY, reason="flunssa")

    assert response.status_code == 422
    assert _snapshot(client) == before


def test_ac2_jobs_in_range_move_to_needs_action(client: TestClient) -> None:
    laura_id = _cleaner_id(client, scenario.LAURA_NAME)
    expected_ids = [_job_id(client, name, day) for name, day in LAURA_JOBS]

    response = _post(client, laura_id, TUESDAY, WEDNESDAY)

    assert response.status_code == 201
    body = response.json()
    assert [j["id"] for j in body["affected_jobs"]] == expected_ids
    assert body["affected_count"] == len(body["affected_jobs"]) == 4
    assert all(j["status"] == "NEEDS_ACTION" for j in body["affected_jobs"])
    with _session(client) as session:
        statuses = session.scalars(select(Job.status).where(Job.id.in_(expected_ids))).all()
    assert statuses == [JobStatus.NEEDS_ACTION] * 4


def test_ac2_reassigned_job_is_affected(client: TestClient) -> None:
    sari_id = _cleaner_id(client, scenario.SARI_NAME)
    with _session(client) as session:
        job = session.scalars(
            select(Job)
            .where(Job.assigned_cleaner_id == sari_id, Job.date > TUESDAY)
            .order_by(Job.date, Job.start_time)
            .limit(1)
        ).one()
        job_id, day = job.id, job.date
        session.execute(update(Job).where(Job.id == job_id).values(status=JobStatus.REASSIGNED))
        session.commit()

    response = _post(client, sari_id, day, day)

    assert response.status_code == 201
    assert job_id in [j["id"] for j in response.json()["affected_jobs"]]
    with _session(client) as session:
        assert session.get(Job, job_id).status == JobStatus.NEEDS_ACTION


def test_api_absence_moves_rescheduled_job_to_queue(client: TestClient) -> None:
    """Spec 005 M-3. The job is set to RESCHEDULED directly, as there is no move API yet."""
    laura_id = _cleaner_id(client, scenario.LAURA_NAME)
    with _session(client) as session:
        job = session.scalars(
            select(Job)
            .where(Job.assigned_cleaner_id == laura_id, Job.date == THURSDAY)
            .order_by(Job.start_time)
            .limit(1)
        ).one()
        job_id = job.id
        session.execute(update(Job).where(Job.id == job_id).values(status=JobStatus.RESCHEDULED))
        session.commit()

    response = _post(client, laura_id, THURSDAY, THURSDAY)

    assert response.status_code == 201
    assert job_id in [j["id"] for j in response.json()["affected_jobs"]]
    with _session(client) as session:
        job = session.get(Job, job_id)
        assert (job.status, job.assigned_cleaner_id) == (JobStatus.NEEDS_ACTION, laura_id)


def test_ac3_other_jobs_unchanged(client: TestClient) -> None:
    laura_id = _cleaner_id(client, scenario.LAURA_NAME)
    before = _snapshot(client)

    response = _post(client, laura_id, TUESDAY, WEDNESDAY)

    assert response.status_code == 201
    affected = {j["id"] for j in response.json()["affected_jobs"]}
    after = _snapshot(client)
    assert [r for r in after["job"] if r[0] not in affected] == [
        r for r in before["job"] if r[0] not in affected
    ]
    # Laura's later and earlier jobs, including history in DONE, are among the unchanged.
    with _session(client) as session:
        laura_statuses = set(
            session.scalars(
                select(Job.status).where(
                    Job.assigned_cleaner_id == laura_id, Job.id.not_in(affected)
                )
            )
        )
    assert {JobStatus.SCHEDULED, JobStatus.DONE} <= laura_statuses
    assert JobStatus.NEEDS_ACTION not in laura_statuses
    for table in before:
        # The absence event is checked in spec 004 (M-4).
        if table not in {"job", "absence", "audit_event"}:
            assert after[table] == before[table], table


@pytest.mark.parametrize(
    "status",
    [
        JobStatus.DONE,
        JobStatus.CANCELLED_COMPANY,
        JobStatus.NEEDS_ACTION,
    ],
)
def test_ac3_jobs_in_other_statuses_unchanged(client: TestClient, status: JobStatus) -> None:
    laura_id = _cleaner_id(client, scenario.LAURA_NAME)
    job_ids = [_job_id(client, name, day) for name, day in LAURA_JOBS]
    other_id, affected_ids = job_ids[0], job_ids[1:]
    with _session(client) as session:
        session.execute(update(Job).where(Job.id == other_id).values(status=status))
        session.commit()
        version = session.get(Job, other_id).version

    response = _post(client, laura_id, TUESDAY, WEDNESDAY)

    assert response.status_code == 201
    assert [j["id"] for j in response.json()["affected_jobs"]] == affected_ids
    with _session(client) as session:
        job = session.get(Job, other_id)
        assert (job.status, job.version) == (status, version)


def test_ac4_assignee_kept_and_version_incremented(client: TestClient) -> None:
    laura_id = _cleaner_id(client, scenario.LAURA_NAME)
    job_ids = [_job_id(client, name, day) for name, day in LAURA_JOBS]
    with _session(client) as session:
        before = {
            j.id: (j.assigned_cleaner_id, j.original_cleaner_id, j.version)
            for j in session.scalars(select(Job).where(Job.id.in_(job_ids)))
        }

    response = _post(client, laura_id, TUESDAY, WEDNESDAY)

    assert response.status_code == 201
    with _session(client) as session:
        after = {
            j.id: (j.assigned_cleaner_id, j.original_cleaner_id, j.version)
            for j in session.scalars(select(Job).where(Job.id.in_(job_ids)))
        }
    for job_id, (assigned, original, version) in before.items():
        assert assigned == laura_id
        assert after[job_id] == (assigned, original, version + 1)
    for job in response.json()["affected_jobs"]:
        assert job["version"] == before[job["id"]][2] + 1
        assert job["assigned_cleaner_id"] == laura_id
        assert job["assigned_cleaner_name"] == scenario.LAURA_NAME


@pytest.mark.parametrize(
    ("start", "end", "code", "detail"),
    [
        (TUESDAY, None, "ABSENCE_END_REQUIRED", "Loppupäivä puuttuu."),
        (WEDNESDAY, TUESDAY, "ABSENCE_END_BEFORE_START", "Loppupäivä on ennen alkupäivää."),
        (
            MONDAY,
            TUESDAY,
            "ABSENCE_START_IN_PAST",
            "Alkupäivä ei voi olla ennen demopäivää ti 8.12.2026.",
        ),
    ],
)
def test_ac5_invalid_dates_rejected(
    client: TestClient, start: date, end: date | None, code: str, detail: str
) -> None:
    laura_id = _cleaner_id(client, scenario.LAURA_NAME)
    before = _snapshot(client)

    response = _post(client, laura_id, start, end)

    assert response.status_code == 422
    assert response.json() == {"code": code, "detail": detail}
    assert _snapshot(client) == before


@pytest.mark.parametrize(
    ("case", "code", "detail"),
    [
        ("unknown", "CLEANER_NOT_FOUND", "Siivoojaa ei löydy."),
        ("inactive", "CLEANER_INACTIVE", "Siivooja Ville E. ei ole aktiivinen."),
    ],
)
def test_ac6_unknown_or_inactive_cleaner_rejected(
    client: TestClient, case: str, code: str, detail: str
) -> None:
    if case == "unknown":
        with _session(client) as session:
            cleaner_id = session.scalar(select(func.max(Cleaner.id))) + 1
    else:
        cleaner_id = _cleaner_id(client, "Ville E.")
        with _session(client) as session:
            session.execute(update(Cleaner).where(Cleaner.id == cleaner_id).values(active=False))
            session.commit()
    before = _snapshot(client)

    response = _post(client, cleaner_id, TUESDAY, WEDNESDAY)

    assert response.status_code == 422
    assert response.json() == {"code": code, "detail": detail}
    assert _snapshot(client) == before


def test_ac8_absence_without_jobs_is_recorded(client: TestClient) -> None:
    laura_id = _cleaner_id(client, scenario.LAURA_NAME)
    before = _snapshot(client)

    response = _post(client, laura_id, SATURDAY, SUNDAY)

    assert response.status_code == 201
    body = response.json()
    assert body["affected_count"] == 0
    assert body["affected_jobs"] == []
    after = _snapshot(client)
    assert after["job"] == before["job"]
    assert len(after["absence"]) == len(before["absence"]) + 1
    with _session(client) as session:
        row = session.get(Absence, body["absence"]["id"])
    assert (row.cleaner_id, row.start_date, row.end_date) == (laura_id, SATURDAY, SUNDAY)


def test_ac7_overlapping_absence_rejected(client: TestClient) -> None:
    laura_id = _cleaner_id(client, scenario.LAURA_NAME)
    assert _post(client, laura_id, TUESDAY, WEDNESDAY).status_code == 201
    before = _snapshot(client)

    response = _post(client, laura_id, WEDNESDAY, THURSDAY)

    assert response.status_code == 409
    assert response.json() == {
        "code": "ABSENCE_OVERLAP",
        "detail": "Siivoojalla Laura K. on jo poissaolo ti 8.12.2026–ke 9.12.2026.",
    }
    assert _snapshot(client) == before


def test_ac7_consecutive_absences_allowed(client: TestClient) -> None:
    laura_id = _cleaner_id(client, scenario.LAURA_NAME)
    assert _post(client, laura_id, TUESDAY, WEDNESDAY).status_code == 201

    response = _post(client, laura_id, THURSDAY, FRIDAY)

    assert response.status_code == 201
    with _session(client) as session:
        periods = session.execute(
            select(Absence.start_date, Absence.end_date)
            .where(Absence.cleaner_id == laura_id)
            .order_by(Absence.id)
        ).all()
    assert [tuple(p) for p in periods] == [(TUESDAY, WEDNESDAY), (THURSDAY, FRIDAY)]


def test_ac7_other_cleaners_absence_does_not_overlap(client: TestClient) -> None:
    laura_id = _cleaner_id(client, scenario.LAURA_NAME)
    sari_id = _cleaner_id(client, scenario.SARI_NAME)
    assert _post(client, laura_id, TUESDAY, WEDNESDAY).status_code == 201

    assert _post(client, sari_id, TUESDAY, WEDNESDAY).status_code == 201


def test_ac10_same_absence_twice_second_rejected(client: TestClient) -> None:
    laura_id = _cleaner_id(client, scenario.LAURA_NAME)
    first = _post(client, laura_id, TUESDAY, WEDNESDAY)
    assert first.status_code == 201
    assert first.json()["affected_count"] == 4
    before = _snapshot(client)

    second = _post(client, laura_id, TUESDAY, WEDNESDAY)

    assert second.status_code == 409
    assert second.json()["code"] == "ABSENCE_OVERLAP"
    after = _snapshot(client)
    assert after["job"] == before["job"]
    assert after == before


def _preview(client: TestClient, cleaner_id: int, start: date, end: date | None):
    body: dict[str, object] = {"cleaner_id": cleaner_id, "start_date": start.isoformat()}
    if end is not None:
        body["end_date"] = end.isoformat()
    return client.post("/api/absences/preview", json=body)


def test_ac11_preview_matches_record_and_writes_nothing(client: TestClient) -> None:
    laura_id = _cleaner_id(client, scenario.LAURA_NAME)
    expected_ids = [_job_id(client, name, day) for name, day in LAURA_JOBS]
    before = _snapshot(client)

    preview = _preview(client, laura_id, TUESDAY, WEDNESDAY)

    assert preview.status_code == 200
    impact = preview.json()
    assert set(impact) == RESPONSE_FIELDS - {"absence"}
    assert impact["cleaner_id"] == laura_id
    assert impact["cleaner_name"] == scenario.LAURA_NAME
    assert (impact["start_date"], impact["end_date"]) == (
        TUESDAY.isoformat(),
        WEDNESDAY.isoformat(),
    )
    assert [j["id"] for j in impact["affected_jobs"]] == expected_ids
    assert impact["affected_count"] == 4
    assert all(j["status"] == "SCHEDULED" for j in impact["affected_jobs"])
    assert _snapshot(client) == before

    recorded = _post(client, laura_id, TUESDAY, WEDNESDAY)

    assert recorded.status_code == 201
    body = recorded.json()
    assert [j["id"] for j in body["affected_jobs"]] == [j["id"] for j in impact["affected_jobs"]]
    assert body["affected_count"] == impact["affected_count"]


def _deactivate_ville(client: TestClient) -> int:
    cleaner_id = _cleaner_id(client, "Ville E.")
    with _session(client) as session:
        session.execute(update(Cleaner).where(Cleaner.id == cleaner_id).values(active=False))
        session.commit()
    return cleaner_id


def _unknown_cleaner(client: TestClient) -> int:
    with _session(client) as session:
        return session.scalar(select(func.max(Cleaner.id))) + 1


def _laura_with_absence(client: TestClient) -> int:
    laura_id = _cleaner_id(client, scenario.LAURA_NAME)
    assert _post(client, laura_id, TUESDAY, WEDNESDAY).status_code == 201
    return laura_id


def _laura(client: TestClient) -> int:
    return _cleaner_id(client, scenario.LAURA_NAME)


@pytest.mark.parametrize(
    ("setup", "start", "end", "status", "code"),
    [
        (_laura, TUESDAY, None, 422, "ABSENCE_END_REQUIRED"),
        (_laura, WEDNESDAY, TUESDAY, 422, "ABSENCE_END_BEFORE_START"),
        (_laura, MONDAY, TUESDAY, 422, "ABSENCE_START_IN_PAST"),
        (_unknown_cleaner, TUESDAY, WEDNESDAY, 422, "CLEANER_NOT_FOUND"),
        (_deactivate_ville, TUESDAY, WEDNESDAY, 422, "CLEANER_INACTIVE"),
        (_laura_with_absence, WEDNESDAY, THURSDAY, 409, "ABSENCE_OVERLAP"),
    ],
    ids=["end_missing", "end_before_start", "start_in_past", "unknown", "inactive", "overlap"],
)
def test_ac11_preview_returns_same_errors(
    client: TestClient,
    setup: Callable[[TestClient], int],
    start: date,
    end: date | None,
    status: int,
    code: str,
) -> None:
    cleaner_id = setup(client)
    before = _snapshot(client)

    preview = _preview(client, cleaner_id, start, end)

    assert preview.status_code == status
    assert preview.json()["code"] == code
    assert _snapshot(client) == before
    recorded = _post(client, cleaner_id, start, end)
    assert (recorded.status_code, recorded.json()) == (preview.status_code, preview.json())


def test_ac9_recorded_absence_excludes_cleaner_from_candidates(client: TestClient) -> None:
    sari_id = _cleaner_id(client, scenario.SARI_NAME)
    job_id = _job_id(client, scenario.LAUTTASAARI_CUSTOMER_NAME, TUESDAY)
    with _session(client) as session:
        before = evaluate_job_candidates(session, job_id)
    assert sari_id in [c.cleaner_id for c in before.candidates]

    assert _post(client, sari_id, TUESDAY, TUESDAY).status_code == 201

    with _session(client) as session:
        result = evaluate_job_candidates(session, job_id)
    assert sari_id not in [c.cleaner_id for c in result.candidates]
    sari = next(e for e in result.excluded if e.cleaner_id == sari_id)
    assert [r.text for r in sari.reasons] == ["Poissa"]
