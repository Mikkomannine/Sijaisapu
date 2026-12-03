"""Spec 005: rescheduling and cancelling a job through the API (AC-1, AC-10-AC-27)."""

from collections.abc import Iterator
from datetime import date, datetime, time, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, update

from app.api.jobs import get_notification_sender
from app.config import OFFICE_AREA
from app.domain.enums import JobStatus, RecipientType
from app.domain.messages import (
    VisitInfo,
    cancelled_customer_message,
    cleaner_message,
    rescheduled_customer_message,
)
from app.models import Cleaner, Customer, Job, Notification
from app.seed import scenario
from app.services.assignment import _visit_info
from app.services.rescheduling import evaluate_reschedule_options
from tests.helpers import (
    RecordingSender,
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


# Rescheduling POST /api/jobs/{id}/reschedule (AC-14-AC-17, AC-20, AC-26).


def _first_option(client: TestClient, job_id: int) -> dict[str, Any]:
    return _options(client, job_id).json()["options"][0]


def _request(option: dict[str, Any], **changes: Any) -> dict[str, Any]:
    body = {
        "date": option["date"],
        "start_time": option["start_time"],
        "cleaner_id": option["cleaner_id"],
    }
    return {**body, **changes}


def _reschedule(client: TestClient, job_id: int, body: dict[str, Any]):
    return client.post(f"/api/jobs/{job_id}/reschedule", json=body)


def _assert_error(response, status: int, code: str) -> None:
    assert response.status_code == status, response.text
    assert response.json()["code"] == code


def _day_jobs(client: TestClient, day: date) -> dict[str, list[int]]:
    cleaners = client.get("/api/day", params={"date": day.isoformat()}).json()["cleaners"]
    return {c["name"]: [j["id"] for j in c["jobs"]] for c in cleaners}


def _snapshot(client: TestClient) -> dict[str, list[tuple]]:
    with app_session(client) as session:
        return snapshot(session)


def test_ac14_reschedule_moves_job(client: TestClient) -> None:
    record_laura_absence(client)
    job_id = _nurmijarvi(client)
    laura_id = cleaner_by_name(client, scenario.LAURA_NAME)
    with app_session(client) as session:
        before = session.get(Job, job_id)
        duration, version = before.duration_min, before.version
    option = _first_option(client, job_id)

    response = _reschedule(client, job_id, _request(option))

    assert response.status_code == 200, response.text
    job = response.json()
    assert (job["date"], job["start_time"]) == (option["date"], option["start_time"])
    assert job["assigned_cleaner_id"] == laura_id == option["cleaner_id"]
    assert job["status"] == JobStatus.RESCHEDULED
    assert (job["duration_min"], job["original_cleaner_id"]) == (duration, laura_id)
    assert job["version"] == version + 1
    assert job["original_date"] == WEDNESDAY.isoformat()
    assert job["original_start_time"] == "13:00:00"  # the option moves the time to 14.00
    assert job_id not in [j["id"] for j in client.get("/api/queue").json()]
    assert all(job_id not in ids for ids in _day_jobs(client, WEDNESDAY).values())
    assert job_id in _day_jobs(client, THURSDAY)[scenario.LAURA_NAME]


def test_ac15_taken_slot_rejected(client: TestClient) -> None:
    record_laura_absence(client)
    job_id = _nurmijarvi(client)
    laura_id = cleaner_by_name(client, scenario.LAURA_NAME)
    option = _first_option(client, job_id)
    with app_session(client) as session:
        nurmijarvi = session.get(Job, job_id)
        session.add(
            Job(
                customer_id=nurmijarvi.customer_id,
                date=THURSDAY,
                start_time=time.fromisoformat(option["start_time"]),
                duration_min=60,
                assigned_cleaner_id=laura_id,
                original_cleaner_id=laura_id,
                status=JobStatus.SCHEDULED,
                version=1,
            )
        )
        session.commit()
    before = _snapshot(client)

    response = _reschedule(client, job_id, _request(option))

    _assert_error(response, 409, "RESCHEDULE_OPTION_NOT_AVAILABLE")
    assert _snapshot(client) == before


def test_ac15_rescheduled_job_blocks_slot(client: TestClient) -> None:
    """M-1: a job moved to Laura on Thursday keeps her busy there."""
    record_laura_absence(client)
    nurmijarvi_id = _nurmijarvi(client)
    laura_id = cleaner_by_name(client, scenario.LAURA_NAME)
    stale = _first_option(client, nurmijarvi_id)
    assert (stale["cleaner_id"], stale["date"]) == (laura_id, THURSDAY.isoformat())
    kerava_id = _kerava(client)
    kerava_option = _first_option(client, kerava_id)
    assert (kerava_option["cleaner_id"], kerava_option["date"]) == (laura_id, THURSDAY.isoformat())
    assert _reschedule(client, kerava_id, _request(kerava_option)).status_code == 200

    response = _reschedule(client, nurmijarvi_id, _request(stale))

    _assert_error(response, 409, "RESCHEDULE_OPTION_NOT_AVAILABLE")
    fresh = _options(client, nurmijarvi_id).json()["options"]
    assert not any(o["cleaner_id"] == laura_id and o["date"] == THURSDAY.isoformat() for o in fresh)


def _deactivate(client: TestClient, cleaner_id: int) -> None:
    with app_session(client) as session:
        session.get(Cleaner, cleaner_id).active = False
        session.commit()


@pytest.mark.parametrize("case", ["wrong_time", "unknown_cleaner", "inactive_cleaner"])
def test_ac15_not_an_option_rejected(client: TestClient, case: str) -> None:
    record_laura_absence(client)
    job_id = _nurmijarvi(client)
    option = _first_option(client, job_id)
    body = _request(option)
    if case == "wrong_time":
        body = _request(option, start_time="10:15:00")
    elif case == "unknown_cleaner":
        body = _request(option, cleaner_id=999_999)
    else:
        _deactivate(client, option["cleaner_id"])

    response = _reschedule(client, job_id, body)

    _assert_error(response, 409, "RESCHEDULE_OPTION_NOT_AVAILABLE")
    assert response.json()["detail"] == (
        "Valittu siirtoaika ei ole enää saatavilla. Valitse uusi aika päivitetyistä ehdotuksista."
    )


def test_ac16_reschedule_needs_actionable_job(client: TestClient) -> None:
    record_laura_absence(client)
    job_id = _kerava(client)
    option = _first_option(client, job_id)
    assert _reschedule(client, job_id, _request(option)).status_code == 200
    # Next week's Nurmijärvi job is not affected by the absence and stays SCHEDULED.
    scheduled_id = job_by_customer(client, scenario.NURMIJARVI_CUSTOMER_NAME, NEXT_WEDNESDAY)

    second = _reschedule(client, job_id, _request(option))
    scheduled = _reschedule(client, scheduled_id, _request(_first_option(client, scheduled_id)))

    _assert_error(second, 409, "JOB_NOT_ACTIONABLE")
    assert second.json()["detail"] == "Keikka ei ole työjonossa. Päivitä näkymä."
    _assert_error(scheduled, 409, "JOB_NOT_ACTIONABLE")


def test_ac16_unknown_job_is_404(client: TestClient) -> None:
    body = {"date": "2026-12-10", "start_time": "13:00:00", "cleaner_id": 1}

    _assert_error(_reschedule(client, 999_999, body), 404, "JOB_NOT_FOUND")


def _rescheduled_event(client: TestClient) -> dict[str, Any]:
    [event, absence] = client.get("/api/events").json()
    assert absence["action"] == "ABSENCE_RECORDED"
    assert event["action"] == "JOB_RESCHEDULED"
    return event


def test_ac17_reschedule_event_keeps_previous_date_and_time(client: TestClient) -> None:
    record_laura_absence(client)
    job_id = _nurmijarvi(client)
    option = _first_option(client, job_id)

    assert _reschedule(client, job_id, _request(option)).status_code == 200

    details = _rescheduled_event(client)["details"]
    assert (details["previous_date"], details["previous_start_time"]) == (
        WEDNESDAY.isoformat(),
        "13:00:00",
    )
    assert (details["date"], details["start_time"]) == (option["date"], option["start_time"])


def test_ac26_reschedule_event_details(client: TestClient) -> None:
    record_laura_absence(client)
    job_id = _nurmijarvi(client)
    laura_id = cleaner_by_name(client, scenario.LAURA_NAME)
    option = _first_option(client, job_id)

    assert _reschedule(client, job_id, _request(option)).status_code == 200

    event = _rescheduled_event(client)
    assert event["job_id"] == job_id
    assert event["details"] == {
        "customer_name": scenario.NURMIJARVI_CUSTOMER_NAME,
        "area": "Rajamäki",
        "previous_date": WEDNESDAY.isoformat(),
        "previous_start_time": "13:00:00",
        "date": option["date"],
        "start_time": option["start_time"],
        "cleaner_id": laura_id,
        "cleaner_name": scenario.LAURA_NAME,
        "is_regular_cleaner": True,
        "previous_cleaner_id": laura_id,
        "previous_cleaner_name": scenario.LAURA_NAME,
        "original_cleaner_id": laura_id,
    }
    assert event["description"] == (
        "Siivous siirretty: Koti Nurminen (Rajamäki) ke 9.12.2026 klo 13.00 "
        "→ to 10.12.2026 klo 14.00, Laura K."
    )


def _case_inactive_cleaner(client: TestClient) -> tuple[int, dict[str, Any] | None]:
    job_id = _nurmijarvi(client)
    option = _first_option(client, job_id)
    _deactivate(client, option["cleaner_id"])
    return job_id, _request(option)


def _case_wrong_time(client: TestClient) -> tuple[int, dict[str, Any] | None]:
    job_id = _nurmijarvi(client)
    return job_id, _request(_first_option(client, job_id), start_time="10:15:00")


def _case_scheduled_job(client: TestClient) -> tuple[int, dict[str, Any] | None]:
    job_id = job_by_customer(client, scenario.NURMIJARVI_CUSTOMER_NAME, NEXT_WEDNESDAY)
    return job_id, _request(_first_option(client, job_id))


def _case_unknown_job(client: TestClient) -> tuple[int, dict[str, Any] | None]:
    return 999_999, {"date": "2026-12-10", "start_time": "13:00:00", "cleaner_id": 1}


# Cancelling POST /api/jobs/{id}/cancel (AC-18, AC-19, AC-26).


def _cancel(client: TestClient, job_id: int):
    return client.post(f"/api/jobs/{job_id}/cancel")


def test_ac18_cancel_marks_job_cancelled(client: TestClient) -> None:
    record_laura_absence(client)
    job_id = _nurmijarvi(client)
    laura_id = cleaner_by_name(client, scenario.LAURA_NAME)
    with app_session(client) as session:
        before = session.get(Job, job_id)
        start, version = before.start_time.isoformat(), before.version

    response = _cancel(client, job_id)

    assert response.status_code == 200, response.text
    job = response.json()
    assert job["status"] == JobStatus.CANCELLED_COMPANY
    assert job["version"] == version + 1
    assert (job["date"], job["start_time"]) == (WEDNESDAY.isoformat(), start)
    assert (job["assigned_cleaner_id"], job["original_cleaner_id"]) == (laura_id, laura_id)
    assert job["original_date"] is None
    assert job_id not in [j["id"] for j in client.get("/api/queue").json()]
    day = client.get("/api/day", params={"date": WEDNESDAY.isoformat()}).json()
    laura = next(c for c in day["cleaners"] if c["name"] == scenario.LAURA_NAME)
    assert {"id": job_id, "status": "CANCELLED_COMPANY"}.items() <= next(
        j for j in laura["jobs"] if j["id"] == job_id
    ).items()


def test_ac19_cancel_needs_actionable_job(client: TestClient) -> None:
    record_laura_absence(client)
    job_id = _nurmijarvi(client)
    assert _cancel(client, job_id).status_code == 200
    scheduled_id = job_by_customer(client, scenario.NURMIJARVI_CUSTOMER_NAME, NEXT_WEDNESDAY)

    second = _cancel(client, job_id)
    scheduled = _cancel(client, scheduled_id)

    _assert_error(second, 409, "JOB_NOT_ACTIONABLE")
    assert second.json()["detail"] == "Keikka ei ole työjonossa. Päivitä näkymä."
    _assert_error(scheduled, 409, "JOB_NOT_ACTIONABLE")


def test_ac19_unknown_job_is_404(client: TestClient) -> None:
    _assert_error(_cancel(client, 999_999), 404, "JOB_NOT_FOUND")


def test_ac26_cancel_event_details(client: TestClient) -> None:
    record_laura_absence(client)
    job_id = _nurmijarvi(client)
    laura_id = cleaner_by_name(client, scenario.LAURA_NAME)

    assert _cancel(client, job_id).status_code == 200

    [event, absence] = client.get("/api/events").json()
    assert absence["action"] == "ABSENCE_RECORDED"
    assert (event["action"], event["job_id"]) == ("JOB_CANCELLED", job_id)
    assert event["details"] == {
        "customer_name": scenario.NURMIJARVI_CUSTOMER_NAME,
        "area": "Rajamäki",
        "date": WEDNESDAY.isoformat(),
        "start_time": "13:00:00",
        "cleaner_id": laura_id,
        "cleaner_name": scenario.LAURA_NAME,
        "charged": False,
    }
    assert event["description"] == (
        "Siivous peruttu yrityksen syystä: Koti Nurminen (Rajamäki) ke 9.12.2026 "
        "klo 13.00. Ei veloitusta."
    )


# A rejected reschedule or cancel changes nothing (AC-20). The setup returns the job and the
# reschedule request, or None for a cancel.


def _case_cancel_scheduled(client: TestClient) -> tuple[int, dict[str, Any] | None]:
    return job_by_customer(client, scenario.NURMIJARVI_CUSTOMER_NAME, NEXT_WEDNESDAY), None


def _case_cancel_twice(client: TestClient) -> tuple[int, dict[str, Any] | None]:
    job_id = _nurmijarvi(client)
    assert _cancel(client, job_id).status_code == 200
    return job_id, None


def _case_cancel_unknown(client: TestClient) -> tuple[int, dict[str, Any] | None]:
    return 999_999, None


@pytest.mark.parametrize(
    ("setup", "status", "code"),
    [
        pytest.param(
            _case_inactive_cleaner,
            409,
            "RESCHEDULE_OPTION_NOT_AVAILABLE",
            id="ac15_inactive_cleaner",
        ),
        pytest.param(_case_wrong_time, 409, "RESCHEDULE_OPTION_NOT_AVAILABLE", id="ac15_time"),
        pytest.param(_case_scheduled_job, 409, "JOB_NOT_ACTIONABLE", id="ac16_scheduled"),
        pytest.param(_case_unknown_job, 404, "JOB_NOT_FOUND", id="ac16_unknown"),
        pytest.param(_case_cancel_scheduled, 409, "JOB_NOT_ACTIONABLE", id="ac19_scheduled"),
        pytest.param(_case_cancel_twice, 409, "JOB_NOT_ACTIONABLE", id="ac19_cancelled"),
        pytest.param(_case_cancel_unknown, 404, "JOB_NOT_FOUND", id="ac19_unknown"),
    ],
)
def test_ac20_rejected_action_changes_nothing(
    client: TestClient, setup: Any, status: int, code: str
) -> None:
    record_laura_absence(client)
    job_id, body = setup(client)
    before = _snapshot(client)
    assert before["audit_event"]  # the absence event is there to be kept

    response = _cancel(client, job_id) if body is None else _reschedule(client, job_id, body)

    _assert_error(response, status, code)
    assert _snapshot(client) == before  # jobs, notifications and the audit log included


# Messages of a rescheduled and a cancelled job (AC-21-AC-25, M-2).

TUESDAY = date(2026, 12, 8)


@pytest.fixture
def recording(client: TestClient) -> Iterator[RecordingSender]:
    sender = RecordingSender()
    client.app.dependency_overrides[get_notification_sender] = lambda: sender
    yield sender
    client.app.dependency_overrides.pop(get_notification_sender, None)


def _visit(client: TestClient, job_id: int) -> VisitInfo:
    with app_session(client) as session:
        job = session.get(Job, job_id)
        return _visit_info(job, session.get(Customer, job.customer_id))


def _drafts(client: TestClient, job_id: int) -> list[tuple[str, int, str]]:
    response = client.get(f"/api/jobs/{job_id}/messages")
    assert response.status_code == 200, response.text
    return [
        (m["recipient_type"], m["recipient_id"], m["text"]) for m in response.json()["messages"]
    ]


def _customer_id(client: TestClient, job_id: int) -> int:
    with app_session(client) as session:
        return session.get(Job, job_id).customer_id


def _moved_nurmijarvi(client: TestClient, option_index: int = 0) -> tuple[int, dict[str, Any]]:
    record_laura_absence(client)
    job_id = _nurmijarvi(client)
    option = _options(client, job_id).json()["options"][option_index]
    assert _reschedule(client, job_id, _request(option)).status_code == 200
    return job_id, option


def _cancelled_nurmijarvi(client: TestClient) -> int:
    record_laura_absence(client)
    job_id = _nurmijarvi(client)
    assert _cancel(client, job_id).status_code == 200
    return job_id


def test_ac21_reschedule_to_regular_customer_draft_only(client: TestClient) -> None:
    job_id, option = _moved_nurmijarvi(client)
    assert option["is_regular_cleaner"] is True

    drafts = _drafts(client, job_id)

    text = rescheduled_customer_message(_visit(client, job_id), scenario.LAURA_NAME, True)
    assert drafts == [("CUSTOMER", _customer_id(client, job_id), text)]
    assert "ke 9.12.2026 klo 13.00" in text and "to 10.12.2026 klo 14.00" in text


def test_ac21_reschedule_to_substitute_two_drafts(client: TestClient) -> None:
    job_id, option = _moved_nurmijarvi(client, option_index=2)
    assert option["is_regular_cleaner"] is False
    visit = _visit(client, job_id)

    drafts = _drafts(client, job_id)

    assert drafts == [
        (
            "CUSTOMER",
            _customer_id(client, job_id),
            rescheduled_customer_message(visit, option["cleaner_name"], False),
        ),
        ("CLEANER", option["cleaner_id"], cleaner_message(visit, office_area=OFFICE_AREA)),
    ]
    assert f"sijaisena {option['cleaner_name']}" in drafts[0][2]


def test_ac22_cancel_customer_draft_only(client: TestClient) -> None:
    job_id = _cancelled_nurmijarvi(client)

    drafts = _drafts(client, job_id)

    text = cancelled_customer_message(_visit(client, job_id))
    assert drafts == [("CUSTOMER", _customer_id(client, job_id), text)]
    assert "ke 9.12.2026 klo 13.00" in text


def _notifications(client: TestClient) -> list[tuple[int, str, int, str]]:
    with app_session(client) as session:
        return [
            (n.job_id, n.recipient_type, n.recipient_id, n.message)
            for n in session.scalars(select(Notification).order_by(Notification.id))
        ]


@pytest.mark.parametrize("action", ["reschedule", "cancel"])
def test_ac23_send_rescheduled_and_cancelled_messages(client: TestClient, action: str) -> None:
    if action == "reschedule":
        job_id, _ = _moved_nurmijarvi(client, option_index=2)
    else:
        job_id = _cancelled_nurmijarvi(client)
    drafts = _drafts(client, job_id)

    response = client.post(f"/api/jobs/{job_id}/messages")

    assert response.status_code == 201, response.text
    assert _notifications(client) == [(job_id, *draft) for draft in drafts]
    again = client.post(f"/api/jobs/{job_id}/messages")
    _assert_error(again, 409, "MESSAGES_ALREADY_SENT")
    assert len(_notifications(client)) == len(drafts)


def test_ac23_sender_can_be_replaced(client: TestClient, recording: RecordingSender) -> None:
    job_id = _cancelled_nurmijarvi(client)

    response = client.post(f"/api/jobs/{job_id}/messages")

    assert response.status_code == 201, response.text
    assert [(m.job_id, m.recipient_type, m.text) for m in recording.sent] == [
        (job_id, RecipientType(m["recipient_type"]), m["text"]) for m in response.json()["messages"]
    ]
    assert _notifications(client) == []


@pytest.mark.parametrize("method", ["GET", "POST"])
@pytest.mark.parametrize("status", [JobStatus.NEEDS_ACTION, JobStatus.SCHEDULED])
def test_ac24_messages_need_message_status(
    client: TestClient, method: str, status: JobStatus
) -> None:
    if status == JobStatus.NEEDS_ACTION:
        record_laura_absence(client)
    job_id = _nurmijarvi(client)
    before = _snapshot(client)

    response = client.request(method, f"/api/jobs/{job_id}/messages")

    assert response.status_code == 409
    assert response.json() == {
        "code": "JOB_HAS_NO_MESSAGES",
        "detail": "Keikalla ei ole lähetettäviä viestejä.",
    }
    assert _snapshot(client) == before


@pytest.mark.parametrize("action", ["reschedule", "cancel"])
def test_ac25_reschedule_and_cancel_reset_messages_sent(client: TestClient, action: str) -> None:
    record_laura_absence(client)
    job_id = job_by_customer(client, scenario.LAUTTASAARI_CUSTOMER_NAME, TUESDAY)
    sari_id = cleaner_by_name(client, scenario.SARI_NAME)
    assigned = client.post(f"/api/jobs/{job_id}/assign", json={"cleaner_id": sari_id})
    assert assigned.status_code == 200, assigned.text
    assert client.post(f"/api/jobs/{job_id}/messages").status_code == 201
    absence = client.post(
        "/api/absences",
        json={"cleaner_id": sari_id, "start_date": "2026-12-08", "end_date": "2026-12-08"},
    )
    assert absence.status_code == 201, absence.text
    with app_session(client) as session:
        job = session.get(Job, job_id)
        assert job.status == JobStatus.NEEDS_ACTION
        assert job.messages_sent_at is not None

    if action == "reschedule":
        response = _reschedule(client, job_id, _request(_first_option(client, job_id)))
    else:
        response = _cancel(client, job_id)

    assert response.status_code == 200, response.text
    assert response.json()["messages_sent_at"] is None
    assert client.post(f"/api/jobs/{job_id}/messages").status_code == 201


# Scenario P1 from the start (AC-27).


def _queue_customers(client: TestClient) -> list[str]:
    return [j["customer_name"] for j in client.get("/api/queue").json()]


def _laura_jobs(client: TestClient, day: date) -> dict[str, str]:
    """Laura's jobs of the day as {customer name: status}."""
    cleaners = client.get("/api/day", params={"date": day.isoformat()}).json()["cleaners"]
    laura = next(c for c in cleaners if c["name"] == scenario.LAURA_NAME)
    return {j["customer_name"]: j["status"] for j in laura["jobs"]}


def _p1_end_to_end(client: TestClient, action: str) -> int:
    """Records Laura's absence, then reschedules or cancels Nurmijärvi and sends its messages."""
    record_laura_absence(client)
    job_id = _nurmijarvi(client)
    if action == "reschedule":
        response = _reschedule(client, job_id, _request(_first_option(client, job_id)))
    else:
        response = _cancel(client, job_id)
    assert response.status_code == 200, response.text
    sent = client.post(f"/api/jobs/{job_id}/messages")
    assert sent.status_code == 201, sent.text
    return job_id


def _assert_p1_logs(client: TestClient, job_id: int, action: str) -> None:
    notifications = client.get("/api/notifications").json()
    assert [(n["job_id"], n["recipient_type"]) for n in notifications] == [(job_id, "CUSTOMER")]
    events = [e["action"] for e in client.get("/api/events").json()]
    assert events == ["MESSAGES_SENT", action, "ABSENCE_RECORDED"]


def test_ac27_nurmijarvi_reschedule_end_to_end(client: TestClient) -> None:
    job_id = _p1_end_to_end(client, "reschedule")

    assert _queue_customers(client) == [
        scenario.LAUTTASAARI_CUSTOMER_NAME,
        scenario.LEPPAVAARA_CUSTOMER_NAME,
        scenario.KERAVA_CUSTOMER_NAME,
    ]
    thursday = _laura_jobs(client, THURSDAY)
    assert thursday[scenario.NURMIJARVI_CUSTOMER_NAME] == "RESCHEDULED"
    assert scenario.NURMIJARVI_CUSTOMER_NAME not in _laura_jobs(client, WEDNESDAY)
    _assert_p1_logs(client, job_id, "JOB_RESCHEDULED")


def test_ac27_nurmijarvi_cancel_end_to_end(client: TestClient) -> None:
    job_id = _p1_end_to_end(client, "cancel")

    assert _queue_customers(client) == [
        scenario.LAUTTASAARI_CUSTOMER_NAME,
        scenario.LEPPAVAARA_CUSTOMER_NAME,
        scenario.KERAVA_CUSTOMER_NAME,
    ]
    wednesday = _laura_jobs(client, WEDNESDAY)
    assert wednesday[scenario.NURMIJARVI_CUSTOMER_NAME] == "CANCELLED_COMPANY"
    _assert_p1_logs(client, job_id, "JOB_CANCELLED")
