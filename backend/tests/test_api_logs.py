"""Spec 004: audit log GET /api/events, message log GET /api/notifications and the main path
(AC-21-AC-24)."""

from datetime import date, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import AuditEvent, Cleaner, Customer, Job, Notification
from app.seed import scenario
from tests.helpers import (
    LAURA_ABSENCE_END,
    LAURA_ABSENCE_START,
    cleaner_by_name,
    job_by_customer,
    record_laura_absence,
    snapshot,
)

TUESDAY = date(2026, 12, 8)
WEDNESDAY = date(2026, 12, 9)

EVENT_FIELDS = {
    "id",
    "occurred_at",
    "actor",
    "action",
    "description",
    "job_id",
    "customer_name",
    "details",
}
ABSENCE_DETAIL_KEYS = {
    "cleaner_id",
    "cleaner_name",
    "start_date",
    "end_date",
    "affected_count",
    "job_ids",
}


def _session(client: TestClient) -> Session:
    return client.app.state.session_factory()


def _events(client: TestClient) -> list[dict]:
    response = client.get("/api/events")
    assert response.status_code == 200
    return response.json()


def _is_utc_timestamp(value: str) -> bool:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return value.endswith("Z") and parsed.utcoffset() is not None and not parsed.utcoffset()


def test_ac23_log_empty_after_startup(client: TestClient) -> None:
    assert _events(client) == []


def test_ac22_absence_event_without_reason(client: TestClient) -> None:
    recorded = record_laura_absence(client)

    [event] = _events(client)

    assert event["action"] == "ABSENCE_RECORDED"
    assert event["actor"] == "Työnjohtaja"
    assert event["job_id"] is None
    assert event["customer_name"] is None
    assert set(event["details"]) == ABSENCE_DETAIL_KEYS
    with _session(client) as session:
        laura_id = session.scalars(
            select(Cleaner.id).where(Cleaner.name == scenario.LAURA_NAME)
        ).one()
    assert event["details"] == {
        "cleaner_id": laura_id,
        "cleaner_name": scenario.LAURA_NAME,
        "start_date": LAURA_ABSENCE_START.isoformat(),
        "end_date": LAURA_ABSENCE_END.isoformat(),
        "affected_count": 4,
        "job_ids": [job["id"] for job in recorded["affected_jobs"]],
    }
    assert event["description"] == (
        "Poissaolo kirjattu: Laura K. ti 8.12.2026–ke 9.12.2026. 4 keikkaa työjonoon."
    )


def test_ac22_reset_logs_only_reset_event(client: TestClient) -> None:
    record_laura_absence(client)
    job_id = job_by_customer(client, scenario.LAUTTASAARI_CUSTOMER_NAME, TUESDAY)
    sari_id = cleaner_by_name(client, scenario.SARI_NAME)
    assert (
        client.post(f"/api/jobs/{job_id}/assign", json={"cleaner_id": sari_id}).status_code == 200
    )
    assert len(_events(client)) == 2

    response = client.post("/api/demo/reset")

    assert response.status_code == 200
    [event] = _events(client)
    assert event["action"] == "DEMO_RESET"
    assert event["details"] == {}
    assert event["job_id"] is None
    assert event["description"] == "Demo nollattu alkutilaan."
    with _session(client) as session:
        assert session.scalar(select(func.count()).select_from(Notification)) == 0


def test_ac22_failed_reset_logs_nothing(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Spec 001 E1: a failed reset rolls back, and no reset event is written."""
    record_laura_absence(client)
    with _session(client) as session:
        before = snapshot(session)

    def _fail() -> list:
        raise RuntimeError("seed data failed")

    monkeypatch.setattr("app.seed.loader.build_seed_data", _fail)

    response = client.post("/api/demo/reset")

    assert response.status_code == 500
    with _session(client) as session:
        assert snapshot(session) == before
    assert [e["action"] for e in _events(client)] == ["ABSENCE_RECORDED"]


def test_ac23_events_newest_first(client: TestClient) -> None:
    assert client.post("/api/demo/reset").status_code == 200
    record_laura_absence(client)

    events = _events(client)

    assert [e["action"] for e in events] == ["ABSENCE_RECORDED", "DEMO_RESET"]
    for event in events:
        assert set(event) == EVENT_FIELDS
        assert event["actor"] == "Työnjohtaja"
        assert isinstance(event["description"], str) and event["description"]
        assert _is_utc_timestamp(event["occurred_at"]), event["occurred_at"]
    assert events[0]["occurred_at"] >= events[1]["occurred_at"]
    assert events[0]["id"] > events[1]["id"]


def test_ac23_same_time_ordered_by_id_with_customer(client: TestClient) -> None:
    """Equal times are ordered by id; an event of a job carries the customer name."""
    at = datetime(2026, 12, 8, 7, 30)
    with _session(client) as session:
        job_id, customer_name = session.execute(
            select(Job.id, Customer.name).join(Customer).order_by(Job.id).limit(1)
        ).one()
        session.add_all(
            [
                AuditEvent(occurred_at=at, actor="Työnjohtaja", action="DEMO_RESET", details={}),
                AuditEvent(
                    occurred_at=at,
                    actor="Työnjohtaja",
                    action="DEMO_RESET",
                    job_id=job_id,
                    details={},
                ),
            ]
        )
        session.commit()

    first, second = _events(client)

    assert first["id"] > second["id"]
    assert (first["job_id"], first["customer_name"]) == (job_id, customer_name)
    assert (second["job_id"], second["customer_name"]) == (None, None)
    assert first["occurred_at"] == "2026-12-08T07:30:00Z"


ASSIGN_DETAIL_KEYS = {
    "cleaner_id",
    "cleaner_name",
    "previous_cleaner_id",
    "previous_cleaner_name",
    "original_cleaner_id",
    "customer_name",
    "area",
    "date",
    "planned_start_time",
    "start_time",
    "lateness_min",
    "door_confirmed",
    "door_confirmed_at",
}


def test_ac22_assign_event_details(client: TestClient) -> None:
    record_laura_absence(client)
    job_id = job_by_customer(client, scenario.LEPPAVAARA_CUSTOMER_NAME, TUESDAY)
    marko_id = cleaner_by_name(client, scenario.MARKO_NAME)
    laura_id = cleaner_by_name(client, scenario.LAURA_NAME)

    response = client.post(
        f"/api/jobs/{job_id}/assign", json={"cleaner_id": marko_id, "door_confirmed": True}
    )

    assert response.status_code == 200, response.text
    event = _events(client)[0]
    assert event["action"] == "JOB_ASSIGNED"
    assert (event["job_id"], event["customer_name"]) == (
        job_id,
        scenario.LEPPAVAARA_CUSTOMER_NAME,
    )
    details = event["details"]
    assert set(details) == ASSIGN_DETAIL_KEYS
    confirmed_at = details.pop("door_confirmed_at")
    assert details == {
        "cleaner_id": marko_id,
        "cleaner_name": scenario.MARKO_NAME,
        "previous_cleaner_id": laura_id,
        "previous_cleaner_name": scenario.LAURA_NAME,
        "original_cleaner_id": laura_id,
        "customer_name": scenario.LEPPAVAARA_CUSTOMER_NAME,
        "area": "Leppävaara",
        "date": "2026-12-08",
        "planned_start_time": "12:30:00",
        "start_time": "13:15:00",
        "lateness_min": 45,
        "door_confirmed": True,
    }
    # The same moment as on the job, stored as naive UTC like the other times.
    assert datetime.fromisoformat(confirmed_at) == datetime.fromisoformat(
        response.json()["door_confirmed_at"].removesuffix("Z")
    )
    assert event["description"] == (
        "Marko N. vahvistettu sijaiseksi: Koti Lehtimäki (Leppävaara) ti 8.12.2026 klo 13.15. "
        "Alkamisaika siirtyi (suunniteltu klo 12.30). Oven avaus varmistettu asiakkaalta."
    )


def test_ac22_messages_event(client: TestClient) -> None:
    record_laura_absence(client)
    job_id = job_by_customer(client, scenario.LAUTTASAARI_CUSTOMER_NAME, TUESDAY)
    sari_id = cleaner_by_name(client, scenario.SARI_NAME)
    assign = client.post(f"/api/jobs/{job_id}/assign", json={"cleaner_id": sari_id})
    assert assign.status_code == 200, assign.text

    response = client.post(f"/api/jobs/{job_id}/messages")

    assert response.status_code == 201, response.text
    events = _events(client)
    assert [e["action"] for e in events] == ["MESSAGES_SENT", "JOB_ASSIGNED", "ABSENCE_RECORDED"]
    event = events[0]
    assert (event["job_id"], event["customer_name"]) == (
        job_id,
        scenario.LAUTTASAARI_CUSTOMER_NAME,
    )
    customer_id = assign.json()["customer_id"]
    assert event["details"] == {
        "customer_name": scenario.LAUTTASAARI_CUSTOMER_NAME,
        "recipients": [
            {"type": "CUSTOMER", "id": customer_id, "name": scenario.LAUTTASAARI_CUSTOMER_NAME},
            {"type": "CLEANER", "id": sari_id, "name": scenario.SARI_NAME},
        ],
    }
    assert event["description"] == (
        "Viestit lähetetty: Koti Saarela (asiakas) ja Sari T. (sijainen)."
    )


NOTIFICATION_FIELDS = {
    "id",
    "created_at",
    "channel",
    "message",
    "job_id",
    "customer_name",
    "job_date",
    "job_start_time",
    "recipient_type",
    "recipient_id",
    "recipient_name",
}


def _notifications(client: TestClient) -> list[dict]:
    response = client.get("/api/notifications")
    assert response.status_code == 200
    return response.json()


def test_ac21_empty_notifications(client: TestClient) -> None:
    assert _notifications(client) == []


def test_ac21_notifications_newest_first_with_fields(client: TestClient) -> None:
    record_laura_absence(client)
    sent: list[tuple[int, dict]] = []
    for customer_name, cleaner_name, extra in [
        (scenario.LAUTTASAARI_CUSTOMER_NAME, scenario.SARI_NAME, {}),
        (scenario.LEPPAVAARA_CUSTOMER_NAME, scenario.MARKO_NAME, {"door_confirmed": True}),
    ]:
        job_id = job_by_customer(client, customer_name, TUESDAY)
        cleaner_id = cleaner_by_name(client, cleaner_name)
        assign = client.post(f"/api/jobs/{job_id}/assign", json={"cleaner_id": cleaner_id, **extra})
        assert assign.status_code == 200, assign.text
        response = client.post(f"/api/jobs/{job_id}/messages")
        assert response.status_code == 201, response.text
        sent.append((job_id, response.json()))

    rows = _notifications(client)

    assert len(rows) == 4
    for row in rows:
        assert set(row) == NOTIFICATION_FIELDS
        assert row["channel"] == "Demo"
        assert _is_utc_timestamp(row["created_at"]), row["created_at"]
    assert [r["id"] for r in rows] == sorted((r["id"] for r in rows), reverse=True)
    assert [r["created_at"] for r in rows] == sorted((r["created_at"] for r in rows), reverse=True)
    # Newest first: Leppävaara's substitute and customer, then Lauttasaari's.
    expected = [
        (job_id, message)
        for job_id, body in reversed(sent)
        for message in reversed(body["messages"])
    ]
    assert [
        (r["job_id"], r["recipient_type"], r["recipient_id"], r["recipient_name"], r["message"])
        for r in rows
    ] == [
        (job_id, m["recipient_type"], m["recipient_id"], m["recipient_name"], m["text"])
        for job_id, m in expected
    ]
    assert [r["recipient_name"] for r in rows] == [
        scenario.MARKO_NAME,
        scenario.LEPPAVAARA_CUSTOMER_NAME,
        scenario.SARI_NAME,
        scenario.LAUTTASAARI_CUSTOMER_NAME,
    ]
    leppavaara = rows[0]
    assert (leppavaara["customer_name"], leppavaara["job_date"], leppavaara["job_start_time"]) == (
        scenario.LEPPAVAARA_CUSTOMER_NAME,
        "2026-12-08",
        "13:15:00",
    )


# T10: rejected actions, descriptions and the main path (AC-22, AC-23, AC-24)


def _assign(client: TestClient, customer_name: str, cleaner_name: str, **extra: object):
    job_id = job_by_customer(client, customer_name, TUESDAY)
    return job_id, client.post(
        f"/api/jobs/{job_id}/assign",
        json={"cleaner_id": cleaner_by_name(client, cleaner_name), **extra},
    )


def _logs(client: TestClient) -> tuple[list[dict], list[dict]]:
    return _events(client), _notifications(client)


def test_ac22_rejected_action_logs_nothing(client: TestClient) -> None:
    record_laura_absence(client)
    lauttasaari, assigned = _assign(client, scenario.LAUTTASAARI_CUSTOMER_NAME, scenario.SARI_NAME)
    assert assigned.status_code == 200, assigned.text
    assert client.post(f"/api/jobs/{lauttasaari}/messages").status_code == 201
    leppavaara = job_by_customer(client, scenario.LEPPAVAARA_CUSTOMER_NAME, TUESDAY)
    kerava = job_by_customer(client, scenario.KERAVA_CUSTOMER_NAME, WEDNESDAY)
    kerava_candidate = client.get(f"/api/jobs/{kerava}/candidates").json()["candidates"][0]
    before = _logs(client)
    assert len(before[0]) == 3 and len(before[1]) == 2

    rejected = [
        # Assignment without the door confirmation (AC-9).
        client.post(
            f"/api/jobs/{leppavaara}/assign",
            json={"cleaner_id": cleaner_by_name(client, scenario.MARKO_NAME)},
        ),
        # Sending for a job without a substitute (AC-17) and a second send (AC-19).
        client.post(f"/api/jobs/{leppavaara}/messages"),
        client.post(f"/api/jobs/{lauttasaari}/messages"),
        # A door question that is not needed (AC-20).
        client.post(
            f"/api/jobs/{kerava}/door-question",
            json={"cleaner_id": kerava_candidate["cleaner_id"]},
        ),
    ]

    assert [(r.status_code, r.json()["code"]) for r in rejected] == [
        (422, "DOOR_CONFIRMATION_REQUIRED"),
        (409, "JOB_HAS_NO_MESSAGES"),
        (409, "MESSAGES_ALREADY_SENT"),
        (422, "DOOR_CONFIRMATION_NOT_REQUIRED"),
    ]
    assert _logs(client) == before


def test_ac23_events_newest_first_with_description(client: TestClient) -> None:
    record_laura_absence(client)

    _, response = _assign(client, scenario.LAUTTASAARI_CUSTOMER_NAME, scenario.SARI_NAME)

    assert response.status_code == 200, response.text
    assigned, absence = _events(client)
    assert (assigned["action"], absence["action"]) == ("JOB_ASSIGNED", "ABSENCE_RECORDED")
    assert assigned["description"] == (
        "Sari T. vahvistettu sijaiseksi: Koti Saarela (Lauttasaari) ti 8.12.2026 klo 9.00."
    )
    assert assigned["customer_name"] == scenario.LAUTTASAARI_CUSTOMER_NAME
    assert assigned["occurred_at"] >= absence["occurred_at"]


def test_ac24_laura_main_path_end_to_end(client: TestClient) -> None:
    record_laura_absence(client)

    lauttasaari, sari = _assign(client, scenario.LAUTTASAARI_CUSTOMER_NAME, scenario.SARI_NAME)
    assert sari.status_code == 200, sari.text
    assert client.post(f"/api/jobs/{lauttasaari}/messages").status_code == 201

    leppavaara = job_by_customer(client, scenario.LEPPAVAARA_CUSTOMER_NAME, TUESDAY)
    best = client.get(f"/api/jobs/{leppavaara}/candidates").json()["candidates"][0]
    assert best["name"] == scenario.MARKO_NAME
    marko = client.post(
        f"/api/jobs/{leppavaara}/assign",
        json={"cleaner_id": best["cleaner_id"], "door_confirmed": True},
    )
    assert marko.status_code == 200, marko.text
    assert client.post(f"/api/jobs/{leppavaara}/messages").status_code == 201

    queue = client.get("/api/queue").json()
    assert [j["customer_name"] for j in queue] == [
        scenario.KERAVA_CUSTOMER_NAME,
        scenario.NURMIJARVI_CUSTOMER_NAME,
    ]
    assert len(_notifications(client)) == 4
    assert [e["action"] for e in _events(client)] == [
        "MESSAGES_SENT",
        "JOB_ASSIGNED",
        "MESSAGES_SENT",
        "JOB_ASSIGNED",
        "ABSENCE_RECORDED",
    ]
    day = {c["name"]: c for c in client.get("/api/day").json()["cleaners"]}
    [job] = [j for j in day[scenario.MARKO_NAME]["jobs"] if j["id"] == leppavaara]
    assert (job["start_time"], job["status"]) == ("13:15:00", "REASSIGNED")
    assert lauttasaari in [j["id"] for j in day[scenario.SARI_NAME]["jobs"]]
