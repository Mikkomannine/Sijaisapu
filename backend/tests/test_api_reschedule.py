"""Spec 005: rescheduling and cancelling a job through the API (AC-1, AC-10-AC-27)."""

from datetime import date, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import update

from app.domain.enums import JobStatus
from app.models import Job
from app.seed import scenario
from app.services.rescheduling import evaluate_reschedule_options
from tests.helpers import (
    app_session,
    cleaner_by_name,
    job_by_customer,
    record_laura_absence,
    snapshot,
)

WEDNESDAY = date(2026, 12, 9)
THURSDAY = date(2026, 12, 10)
NEXT_WEDNESDAY = date(2026, 12, 16)


def _nurmijarvi(client: TestClient) -> int:
    return job_by_customer(client, scenario.NURMIJARVI_CUSTOMER_NAME, WEDNESDAY)


def _kerava(client: TestClient) -> int:
    return job_by_customer(client, scenario.KERAVA_CUSTOMER_NAME, WEDNESDAY)


def _options(client: TestClient, job_id: int):
    return client.get(f"/api/jobs/{job_id}/reschedule-options")


def test_ac1_cancelled_next_visit_not_window_end(client: TestClient) -> None:
    record_laura_absence(client)
    job_id = _nurmijarvi(client)
    before = _options(client, job_id).json()
    next_visit = job_by_customer(client, scenario.NURMIJARVI_CUSTOMER_NAME, NEXT_WEDNESDAY)
    with app_session(client) as session:
        session.execute(
            update(Job).where(Job.id == next_visit).values(status=JobStatus.CANCELLED_COMPANY)
        )
        session.commit()

    after = _options(client, job_id).json()

    assert before["window"] == {"first_date": "2026-12-10", "last_date": "2026-12-15"}
    assert after["window"] == {"first_date": "2026-12-10", "last_date": "2026-12-18"}


def test_ac10_options_match_domain_result(client: TestClient) -> None:
    record_laura_absence(client)
    job_id = _nurmijarvi(client)
    with app_session(client) as session:
        before = snapshot(session)
        result = evaluate_reschedule_options(session, job_id)

    response = _options(client, job_id)

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"job", "window", "options"}
    assert body["job"]["id"] == job_id
    assert "original_date" in body["job"]
    assert result.window is not None
    assert body["window"] == {
        "first_date": result.window.first.isoformat(),
        "last_date": result.window.last.isoformat(),
    }
    duration = body["job"]["duration_min"]
    assert body["options"] == [
        {
            "date": o.date.isoformat(),
            "start_time": o.start_time.isoformat(),
            "end_time": (
                (datetime.combine(o.date, o.start_time) + timedelta(minutes=duration))
                .time()
                .isoformat()
            ),
            "cleaner_id": o.cleaner_id,
            "cleaner_name": o.cleaner_name,
            "is_regular_cleaner": o.is_regular,
            "travel_min": o.travel_min,
            "reason": o.reason,
        }
        for o in result.options
    ]
    with app_session(client) as session:
        assert snapshot(session) == before


def test_ac11_unknown_job_is_404(client: TestClient) -> None:
    response = _options(client, 999_999)

    assert response.status_code == 404
    assert response.json()["code"] == "JOB_NOT_FOUND"


def test_ac11_options_for_job_in_any_status(client: TestClient) -> None:
    # No absence recorded: the job is still SCHEDULED.
    response = _options(client, _nurmijarvi(client))

    assert response.status_code == 200
    assert response.json()["job"]["status"] == JobStatus.SCHEDULED


def test_ac12_nurmijarvi_three_options_first_laura(client: TestClient) -> None:
    record_laura_absence(client)
    laura_id = cleaner_by_name(client, scenario.LAURA_NAME)

    body = _options(client, _nurmijarvi(client)).json()

    options = body["options"]
    assert body["window"] == {"first_date": "2026-12-10", "last_date": "2026-12-15"}
    assert len(options) == 3
    assert (options[0]["cleaner_id"], options[0]["date"]) == (laura_id, THURSDAY.isoformat())
    assert options[0]["is_regular_cleaner"] is True
    assert all("2026-12-10" <= o["date"] <= "2026-12-15" for o in options)
    assert len({o["date"] for o in options}) == 3


def test_ac13_kerava_options_only_laura(client: TestClient) -> None:
    record_laura_absence(client)
    laura_id = cleaner_by_name(client, scenario.LAURA_NAME)

    options = _options(client, _kerava(client)).json()["options"]

    assert options
    assert all(o["cleaner_id"] == laura_id and o["is_regular_cleaner"] for o in options)
