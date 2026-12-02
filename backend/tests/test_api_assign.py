"""Spec 004: confirming a substitute POST /api/jobs/{id}/assign (AC-4-AC-11)."""

from datetime import date
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.models import Cleaner, Job
from app.seed import scenario
from tests.helpers import (
    app_session,
    cleaner_by_name,
    job_by_customer,
    record_laura_absence,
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
