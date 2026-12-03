"""Spec 004: confirming a substitute POST /api/jobs/{id}/assign (AC-4-AC-15)."""

from datetime import date, time
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.domain.enums import JobStatus
from app.domain.texts import format_duration
from app.models import Cleaner, Job
from app.seed import scenario
from tests.helpers import (
    app_session,
    cleaner_by_name,
    job_by_customer,
    record_laura_absence,
    snapshot,
)

TUESDAY = date(2026, 12, 8)
WEDNESDAY = date(2026, 12, 9)

DETAIL_FIELDS = {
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
    "original_cleaner_id",
    "original_start_time",
    "original_date",
    "door_confirmed_at",
    "messages_sent_at",
}


def _assign(client: TestClient, job_id: int, cleaner_id: int, **extra: Any):
    return client.post(f"/api/jobs/{job_id}/assign", json={"cleaner_id": cleaner_id, **extra})


def _lauttasaari(client: TestClient) -> int:
    return job_by_customer(client, scenario.LAUTTASAARI_CUSTOMER_NAME, TUESDAY)


def _leppavaara(client: TestClient) -> int:
    return job_by_customer(client, scenario.LEPPAVAARA_CUSTOMER_NAME, TUESDAY)


def _assert_error(response, status: int, code: str) -> str:
    assert response.status_code == status, response.text
    body = response.json()
    assert set(body) == {"code", "detail"}
    assert body["code"] == code
    return body["detail"]


def test_ac4_assign_moves_job_to_substitute(client: TestClient) -> None:
    record_laura_absence(client)
    job_id = _lauttasaari(client)
    sari_id = cleaner_by_name(client, scenario.SARI_NAME)
    laura_id = cleaner_by_name(client, scenario.LAURA_NAME)

    response = _assign(client, job_id, sari_id)

    assert response.status_code == 200, response.text
    job = response.json()
    assert set(job) == DETAIL_FIELDS
    assert job["id"] == job_id
    assert job["status"] == "REASSIGNED"
    assert (job["assigned_cleaner_id"], job["assigned_cleaner_name"]) == (
        sari_id,
        scenario.SARI_NAME,
    )
    assert job["original_cleaner_id"] == laura_id
    assert job["version"] == 3  # 1 at seed, 2 after the absence
    assert job["messages_sent_at"] is None
    with app_session(client) as session:
        row = session.get(Job, job_id)
        assert (row.status, row.assigned_cleaner_id, row.original_cleaner_id, row.version) == (
            "REASSIGNED",
            sari_id,
            laura_id,
            3,
        )

    assert job_id not in [j["id"] for j in client.get("/api/queue").json()]
    day = {c["name"]: c for c in client.get("/api/day").json()["cleaners"]}
    assert job_id in [j["id"] for j in day[scenario.SARI_NAME]["jobs"]]
    assert job_id not in [j["id"] for j in day[scenario.LAURA_NAME]["jobs"]]


def test_ac5_late_start_moves_job_start_time(client: TestClient) -> None:
    record_laura_absence(client)
    job_id = _leppavaara(client)

    response = _assign(
        client, job_id, cleaner_by_name(client, scenario.MARKO_NAME), door_confirmed=True
    )

    assert response.status_code == 200, response.text
    job = response.json()
    assert (job["start_time"], job["end_time"], job["duration_min"]) == (
        "13:15:00",
        "16:15:00",
        180,
    )
    assert job["original_start_time"] == "12:30:00"


def test_ac5_on_time_start_unchanged(client: TestClient) -> None:
    record_laura_absence(client)

    job = _assign(client, _lauttasaari(client), cleaner_by_name(client, scenario.SARI_NAME)).json()

    assert job["start_time"] == "09:00:00"
    assert job["original_start_time"] is None


@pytest.mark.parametrize("case", ["unknown", "inactive"])
def test_ac7_unknown_or_inactive_cleaner_rejected(client: TestClient, case: str) -> None:
    record_laura_absence(client)
    if case == "unknown":
        cleaner_id, code, detail = 999_999, "CLEANER_NOT_FOUND", "Siivoojaa ei löydy."
    else:
        cleaner_id = cleaner_by_name(client, scenario.SARI_NAME)
        with app_session(client) as session:
            session.get(Cleaner, cleaner_id).active = False
            session.commit()
        code, detail = "CLEANER_INACTIVE", "Siivooja Sari T. ei ole aktiivinen."

    response = _assign(client, _lauttasaari(client), cleaner_id)

    assert _assert_error(response, 422, code) == detail


def test_ac7_current_assignee_rejected(client: TestClient) -> None:
    record_laura_absence(client)

    response = _assign(client, _lauttasaari(client), cleaner_by_name(client, scenario.LAURA_NAME))

    assert _assert_error(response, 422, "CLEANER_ALREADY_ASSIGNED") == (
        "Laura K. on jo keikan tekijä."
    )


def test_ac8_job_not_in_queue_rejected(client: TestClient) -> None:
    job_id = _lauttasaari(client)
    sari_id = cleaner_by_name(client, scenario.SARI_NAME)

    # Without the absence the job is SCHEDULED.
    scheduled = _assign(client, job_id, sari_id)
    assert _assert_error(scheduled, 409, "JOB_NOT_ACTIONABLE") == (
        "Keikka ei ole työjonossa. Päivitä näkymä."
    )

    record_laura_absence(client)
    assert _assign(client, job_id, sari_id).status_code == 200
    second = _assign(client, job_id, sari_id)  # E4: a double click
    _assert_error(second, 409, "JOB_NOT_ACTIONABLE")


def test_ac8_unknown_job_is_404(client: TestClient) -> None:
    response = _assign(client, 999_999, cleaner_by_name(client, scenario.SARI_NAME))

    assert _assert_error(response, 404, "JOB_NOT_FOUND") == "Keikkaa ei löydy."


@pytest.mark.parametrize("extra", [{}, {"door_confirmed": False}], ids=["missing", "false"])
def test_ac9_leppavaara_without_door_confirmation_rejected(
    client: TestClient, extra: dict[str, Any]
) -> None:
    record_laura_absence(client)

    response = _assign(
        client, _leppavaara(client), cleaner_by_name(client, scenario.MARKO_NAME), **extra
    )

    detail = _assert_error(response, 422, "DOOR_CONFIRMATION_REQUIRED")
    assert "45 min" in detail
    assert "30 min" in detail
    assert "klo 13.15" in detail


def test_ac9_no_confirmation_needed_when_on_time(client: TestClient) -> None:
    record_laura_absence(client)

    response = _assign(client, _lauttasaari(client), cleaner_by_name(client, scenario.SARI_NAME))

    assert response.status_code == 200, response.text


def test_ac10_door_confirmation_stored(client: TestClient) -> None:
    record_laura_absence(client)
    job_id = _leppavaara(client)

    response = _assign(
        client, job_id, cleaner_by_name(client, scenario.MARKO_NAME), door_confirmed=True
    )

    assert response.status_code == 200, response.text
    confirmed_at = response.json()["door_confirmed_at"]
    assert confirmed_at is not None and confirmed_at.endswith("Z")
    with app_session(client) as session:
        assert session.get(Job, job_id).door_confirmed_at is not None
    [event, _absence] = client.get("/api/events").json()
    assert event["action"] == "JOB_ASSIGNED"
    assert event["details"]["door_confirmed"] is True
    assert event["details"]["door_confirmed_at"] is not None


def test_ac10_unneeded_confirmation_ignored(client: TestClient) -> None:
    record_laura_absence(client)
    job_id = _lauttasaari(client)

    response = _assign(
        client, job_id, cleaner_by_name(client, scenario.SARI_NAME), door_confirmed=True
    )

    assert response.status_code == 200, response.text
    assert response.json()["door_confirmed_at"] is None
    with app_session(client) as session:
        assert session.get(Job, job_id).door_confirmed_at is None
    event = client.get("/api/events").json()[0]
    assert event["details"]["door_confirmed"] is False
    assert event["details"]["door_confirmed_at"] is None


def test_ac11_key_not_available_rejected(client: TestClient) -> None:
    record_laura_absence(client)
    job_id = job_by_customer(client, scenario.KERAVA_CUSTOMER_NAME, WEDNESDAY)
    candidates = client.get(f"/api/jobs/{job_id}/candidates").json()["candidates"]
    candidate = next(c for c in candidates if not c["key_available"])

    response = _assign(client, job_id, candidate["cleaner_id"])

    detail = _assert_error(response, 422, "KEY_NOT_AVAILABLE")
    assert "Laura K." in detail
    assert candidate["name"] in detail


def test_assign_request_rejects_unknown_fields(client: TestClient) -> None:
    record_laura_absence(client)

    response = _assign(
        client, _lauttasaari(client), cleaner_by_name(client, scenario.SARI_NAME), note="x"
    )

    assert response.status_code == 422
    assert isinstance(response.json()["detail"], list)  # FastAPI's validation error


# T7: recheck, no change on rejection and scenarios (AC-6, AC-12-AC-15)

NEXT_TUESDAY = date(2026, 12, 15)


def _post_absence(client: TestClient, name: str, start: date, end: date) -> None:
    response = client.post(
        "/api/absences",
        json={
            "cleaner_id": cleaner_by_name(client, name),
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
        },
    )
    assert response.status_code == 201, response.text


def _add_helper_job(client: TestClient) -> int:
    """An extra job at Koti Saarela on Tue 9.00 for 60 min, Laura's and in the work queue."""
    customer_job = _lauttasaari(client)
    laura_id = cleaner_by_name(client, scenario.LAURA_NAME)
    with app_session(client) as session:
        customer_id = session.get(Job, customer_job).customer_id
        job = Job(
            customer_id=customer_id,
            date=TUESDAY,
            start_time=time(9, 0),
            duration_min=60,
            assigned_cleaner_id=laura_id,
            original_cleaner_id=laura_id,
            status=JobStatus.NEEDS_ACTION,
            version=1,
        )
        session.add(job)
        session.commit()
        return job.id


def _snapshot(client: TestClient) -> dict[str, list[tuple]]:
    with app_session(client) as session:
        return snapshot(session)


def _names(candidates: list[dict]) -> list[str]:
    return [c["name"] for c in candidates]


def test_ac6_excluded_cleaner_rejected_with_reasons(client: TestClient) -> None:
    record_laura_absence(client)
    _post_absence(client, scenario.SARI_NAME, TUESDAY, TUESDAY)
    before = _snapshot(client)

    response = _assign(client, _lauttasaari(client), cleaner_by_name(client, scenario.SARI_NAME))

    detail = _assert_error(response, 409, "CANDIDATE_NOT_AVAILABLE")
    assert detail == "Sari T. ei enää sovi keikalle: Poissa."
    assert _snapshot(client) == before


def test_ac6_recheck_uses_current_schedule(client: TestClient) -> None:
    record_laura_absence(client)
    lauttasaari_id = _lauttasaari(client)  # before the helper job makes the name ambiguous
    helper_id = _add_helper_job(client)
    sari_id = cleaner_by_name(client, scenario.SARI_NAME)
    assert _assign(client, lauttasaari_id, sari_id).status_code == 200

    response = _assign(client, helper_id, sari_id)

    detail = _assert_error(response, 409, "CANDIDATE_NOT_AVAILABLE")
    assert detail.startswith("Sari T. ei enää sovi keikalle: ")


def _case_excluded(client: TestClient) -> tuple[int, int, dict[str, Any]]:
    _post_absence(client, scenario.SARI_NAME, TUESDAY, TUESDAY)
    return _lauttasaari(client), cleaner_by_name(client, scenario.SARI_NAME), {}


def _case_unknown_cleaner(client: TestClient) -> tuple[int, int, dict[str, Any]]:
    return _lauttasaari(client), 999_999, {}


def _case_inactive_cleaner(client: TestClient) -> tuple[int, int, dict[str, Any]]:
    sari_id = cleaner_by_name(client, scenario.SARI_NAME)
    with app_session(client) as session:
        session.get(Cleaner, sari_id).active = False
        session.commit()
    return _lauttasaari(client), sari_id, {}


def _case_current_assignee(client: TestClient) -> tuple[int, int, dict[str, Any]]:
    return _lauttasaari(client), cleaner_by_name(client, scenario.LAURA_NAME), {}


def _case_scheduled_job(client: TestClient) -> tuple[int, int, dict[str, Any]]:
    job_id = job_by_customer(client, scenario.LAUTTASAARI_CUSTOMER_NAME, NEXT_TUESDAY)
    with app_session(client) as session:
        assert session.get(Job, job_id).status == JobStatus.SCHEDULED
    return job_id, cleaner_by_name(client, scenario.SARI_NAME), {}


def _case_unknown_job(client: TestClient) -> tuple[int, int, dict[str, Any]]:
    return 999_999, cleaner_by_name(client, scenario.SARI_NAME), {}


def _case_door_missing(client: TestClient) -> tuple[int, int, dict[str, Any]]:
    return _leppavaara(client), cleaner_by_name(client, scenario.MARKO_NAME), {}


def _case_door_false(client: TestClient) -> tuple[int, int, dict[str, Any]]:
    marko_id = cleaner_by_name(client, scenario.MARKO_NAME)
    return _leppavaara(client), marko_id, {"door_confirmed": False}


def _case_key(client: TestClient) -> tuple[int, int, dict[str, Any]]:
    job_id = job_by_customer(client, scenario.KERAVA_CUSTOMER_NAME, WEDNESDAY)
    candidates = client.get(f"/api/jobs/{job_id}/candidates").json()["candidates"]
    return job_id, candidates[0]["cleaner_id"], {}


@pytest.mark.parametrize(
    ("setup", "status", "code"),
    [
        pytest.param(_case_excluded, 409, "CANDIDATE_NOT_AVAILABLE", id="ac6_excluded"),
        pytest.param(_case_unknown_cleaner, 422, "CLEANER_NOT_FOUND", id="ac7_unknown_cleaner"),
        pytest.param(_case_inactive_cleaner, 422, "CLEANER_INACTIVE", id="ac7_inactive_cleaner"),
        pytest.param(
            _case_current_assignee, 422, "CLEANER_ALREADY_ASSIGNED", id="ac7_current_assignee"
        ),
        pytest.param(_case_scheduled_job, 409, "JOB_NOT_ACTIONABLE", id="ac8_scheduled_job"),
        pytest.param(_case_unknown_job, 404, "JOB_NOT_FOUND", id="ac8_unknown_job"),
        pytest.param(_case_door_missing, 422, "DOOR_CONFIRMATION_REQUIRED", id="ac9_door_missing"),
        pytest.param(_case_door_false, 422, "DOOR_CONFIRMATION_REQUIRED", id="ac9_door_false"),
        pytest.param(_case_key, 422, "KEY_NOT_AVAILABLE", id="ac11_key"),
    ],
)
def test_ac12_rejected_assign_changes_nothing(
    client: TestClient, setup: Any, status: int, code: str
) -> None:
    record_laura_absence(client)
    job_id, cleaner_id, extra = setup(client)
    before = _snapshot(client)
    assert before["audit_event"]  # the absence event is there to be kept

    response = _assign(client, job_id, cleaner_id, **extra)

    _assert_error(response, status, code)
    assert _snapshot(client) == before  # jobs, notifications and the audit log included


def test_ac13_assigned_job_counts_in_substitute_day(client: TestClient) -> None:
    record_laura_absence(client)
    lauttasaari_id = _lauttasaari(client)  # before the helper job makes the name ambiguous
    helper_id = _add_helper_job(client)
    sari_id = cleaner_by_name(client, scenario.SARI_NAME)

    before = client.get(f"/api/jobs/{helper_id}/candidates").json()
    assert scenario.SARI_NAME in _names(before["candidates"])

    assert _assign(client, lauttasaari_id, sari_id).status_code == 200

    after = client.get(f"/api/jobs/{helper_id}/candidates").json()
    assert scenario.SARI_NAME not in _names(after["candidates"])
    assert scenario.SARI_NAME in _names(after["excluded"])


def _sari_workload(client: TestClient, job_id: int) -> dict:
    candidates = client.get(f"/api/jobs/{job_id}/candidates").json()["candidates"]
    sari = next(c for c in candidates if c["name"] == scenario.SARI_NAME)
    return next(f for f in sari["factors"] if f["key"] == "WORKLOAD")


def test_ac13_assigned_job_adds_to_substitute_workload(client: TestClient) -> None:
    record_laura_absence(client)
    lauttasaari_id = _lauttasaari(client)
    laura_id = cleaner_by_name(client, scenario.LAURA_NAME)
    sari_id = cleaner_by_name(client, scenario.SARI_NAME)
    # An early job at the same home that Sari can do both before and after the assignment:
    # her day starts earlier, and the job ends before Lauttasaari at 9.00.
    with app_session(client) as session:
        sari = session.get(Cleaner, sari_id)
        sari.workday_start = time(6, 0)
        max_work_minutes = sari.max_work_minutes
        lauttasaari = session.get(Job, lauttasaari_id)
        duration = lauttasaari.duration_min
        # Sari's own jobs that day, read from the data instead of assuming a duration.
        booked_before = sum(
            session.scalars(
                select(Job.duration_min).where(
                    Job.assigned_cleaner_id == sari_id, Job.date == TUESDAY
                )
            )
        )
        early = Job(
            customer_id=lauttasaari.customer_id,
            date=TUESDAY,
            start_time=time(7, 0),
            duration_min=60,
            assigned_cleaner_id=laura_id,
            original_cleaner_id=laura_id,
            status=JobStatus.NEEDS_ACTION,
            version=1,
        )
        session.add(early)
        session.commit()
        early_id = early.id

    before = _sari_workload(client, early_id)
    assert before["reason"] == f"Päivällä jo {format_duration(booked_before)} keikkoja"

    assert _assign(client, lauttasaari_id, sari_id).status_code == 200

    after = _sari_workload(client, early_id)
    booked = booked_before + duration
    assert after["reason"] == f"Päivällä jo {format_duration(booked)} keikkoja"
    assert before["points"] - after["points"] == pytest.approx(
        after["max_points"] * duration / max_work_minutes, abs=0.01
    )


def test_ac14_leppavaara_after_sari_needs_door_confirmation(client: TestClient) -> None:
    record_laura_absence(client)
    sari_id = cleaner_by_name(client, scenario.SARI_NAME)
    assert _assign(client, _lauttasaari(client), sari_id).status_code == 200
    job_id = _leppavaara(client)

    best = client.get(f"/api/jobs/{job_id}/candidates").json()["candidates"][0]

    assert best["name"] == scenario.MARKO_NAME
    assert (best["start_time"], best["lateness_min"]) == ("13:15:00", 45)
    assert best["door_confirmation_required"] is True

    without = _assign(client, job_id, best["cleaner_id"])
    _assert_error(without, 422, "DOOR_CONFIRMATION_REQUIRED")

    confirmed = _assign(client, job_id, best["cleaner_id"], door_confirmed=True)
    assert confirmed.status_code == 200, confirmed.text
    assert confirmed.json()["start_time"] == "13:15:00"
    assert confirmed.json()["status"] == "REASSIGNED"


def test_ac15_kerava_any_candidate_rejected(client: TestClient) -> None:
    record_laura_absence(client)
    job_id = job_by_customer(client, scenario.KERAVA_CUSTOMER_NAME, WEDNESDAY)
    candidates = client.get(f"/api/jobs/{job_id}/candidates").json()["candidates"]
    assert candidates  # spec 002 M-2: at least one suitable candidate

    for candidate in candidates:
        response = _assign(client, job_id, candidate["cleaner_id"])
        detail = _assert_error(response, 422, "KEY_NOT_AVAILABLE")
        assert scenario.LAURA_NAME in detail

    assert job_id in [j["id"] for j in client.get("/api/queue").json()]
