"""Spec 004: message drafts and sending GET/POST /api/jobs/{id}/messages (AC-16-AC-19, E6)."""

from collections.abc import Iterator
from datetime import date, datetime
from typing import Annotated

import pytest
from fastapi import Depends
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.jobs import get_notification_sender
from app.config import OFFICE_AREA
from app.db.session import get_db
from app.domain.enums import RecipientType
from app.domain.messages import cleaner_message, customer_message
from app.models import Customer, Job, Notification
from app.notifications.sender import DEMO_CHANNEL, DemoOutbox, OutgoingMessage
from app.seed import scenario
from app.services.assignment import _visit_info
from tests.helpers import (
    RecordingSender,
    app_session,
    cleaner_by_name,
    job_by_customer,
    record_laura_absence,
    snapshot,
)

TUESDAY = date(2026, 12, 8)


def _assign(client: TestClient, customer_name: str, cleaner_name: str, **extra: object) -> int:
    job_id = job_by_customer(client, customer_name, TUESDAY)
    response = client.post(
        f"/api/jobs/{job_id}/assign",
        json={"cleaner_id": cleaner_by_name(client, cleaner_name), **extra},
    )
    assert response.status_code == 200, response.text
    return job_id


def _assign_sari(client: TestClient) -> int:
    record_laura_absence(client)
    return _assign(client, scenario.LAUTTASAARI_CUSTOMER_NAME, scenario.SARI_NAME)


def _notification_count(client: TestClient) -> int:
    with app_session(client) as session:
        return session.scalar(select(func.count()).select_from(Notification))


def _snapshot(client: TestClient) -> dict[str, list[tuple]]:
    with app_session(client) as session:
        return snapshot(session)


@pytest.fixture
def recording(client: TestClient) -> Iterator[RecordingSender]:
    sender = RecordingSender()
    client.app.dependency_overrides[get_notification_sender] = lambda: sender
    yield sender
    client.app.dependency_overrides.pop(get_notification_sender, None)


def test_ac16_drafts_after_assign(client: TestClient) -> None:
    job_id = _assign_sari(client)
    before = _snapshot(client)

    response = client.get(f"/api/jobs/{job_id}/messages")

    assert response.status_code == 200, response.text
    body = response.json()
    assert set(body) == {"job", "sent_at", "messages"}
    assert body["sent_at"] is None
    assert body["job"]["id"] == job_id
    assert body["job"]["status"] == "REASSIGNED"
    customer, cleaner = body["messages"]
    with app_session(client) as session:
        job = session.get(Job, job_id)
        visit = _visit_info(job, session.get(Customer, job.customer_id))
    assert (customer["recipient_type"], customer["recipient_name"]) == (
        "CUSTOMER",
        scenario.LAUTTASAARI_CUSTOMER_NAME,
    )
    assert customer["recipient_id"] == body["job"]["customer_id"]
    assert customer["text"] == customer_message(visit, scenario.SARI_NAME)
    assert "Sari T." in customer["text"] and "ti 8.12.2026" in customer["text"]
    assert "klo 9.00" in customer["text"]
    assert (cleaner["recipient_type"], cleaner["recipient_name"]) == ("CLEANER", scenario.SARI_NAME)
    assert cleaner["recipient_id"] == cleaner_by_name(client, scenario.SARI_NAME)
    assert cleaner["text"] == cleaner_message(visit, office_area=OFFICE_AREA)
    assert "Kanervakuja 7 B" in cleaner["text"] and "klo 9.00" in cleaner["text"]
    assert _snapshot(client) == before  # drafts are only read


def test_ac16_drafts_with_moved_start_time(client: TestClient) -> None:
    record_laura_absence(client)
    job_id = _assign(
        client, scenario.LEPPAVAARA_CUSTOMER_NAME, scenario.MARKO_NAME, door_confirmed=True
    )

    customer, cleaner = client.get(f"/api/jobs/{job_id}/messages").json()["messages"]

    assert "klo 12.30 → klo 13.15" in customer["text"]
    assert "Asiakas on vahvistanut avaavansa oven klo 13.15." in cleaner["text"]


@pytest.mark.parametrize("method", ["GET", "POST"])
def test_ac17_messages_need_reassigned_job(client: TestClient, method: str) -> None:
    record_laura_absence(client)
    job_id = job_by_customer(client, scenario.LAUTTASAARI_CUSTOMER_NAME, TUESDAY)
    before = _snapshot(client)

    response = client.request(method, f"/api/jobs/{job_id}/messages")

    assert response.status_code == 409
    assert response.json() == {
        "code": "JOB_NOT_REASSIGNED",
        "detail": "Keikalle ei ole vahvistettu sijaista.",
    }
    assert _snapshot(client) == before


@pytest.mark.parametrize("method", ["GET", "POST"])
def test_ac17_unknown_job_is_404(client: TestClient, method: str) -> None:
    response = client.request(method, "/api/jobs/999999/messages")

    assert response.status_code == 404
    assert response.json() == {"code": "JOB_NOT_FOUND", "detail": "Keikkaa ei löydy."}


def test_ac18_send_stores_messages_via_demo_outbox(client: TestClient) -> None:
    job_id = _assign_sari(client)
    drafts = client.get(f"/api/jobs/{job_id}/messages").json()["messages"]

    response = client.post(f"/api/jobs/{job_id}/messages")

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["messages"] == drafts
    assert body["sent_at"].endswith("Z")
    with app_session(client) as session:
        rows = session.scalars(select(Notification).order_by(Notification.id)).all()
        sent_at = session.get(Job, job_id).messages_sent_at
    assert [(r.job_id, r.recipient_type, r.recipient_id, r.channel, r.message) for r in rows] == [
        (job_id, RecipientType(d["recipient_type"]), d["recipient_id"], DEMO_CHANNEL, d["text"])
        for d in drafts
    ]
    assert DEMO_CHANNEL == "Demo"
    assert sent_at is not None
    assert all(r.created_at == sent_at for r in rows)
    assert client.get(f"/api/jobs/{job_id}/messages").json()["sent_at"] == body["sent_at"]


def test_ac18_sender_can_be_replaced(client: TestClient, recording: RecordingSender) -> None:
    job_id = _assign_sari(client)

    response = client.post(f"/api/jobs/{job_id}/messages")

    assert response.status_code == 201, response.text
    assert [(m.job_id, m.recipient_type, m.text) for m in recording.sent] == [
        (job_id, RecipientType(m["recipient_type"]), m["text"]) for m in response.json()["messages"]
    ]
    assert _notification_count(client) == 0


class _FailsOnSecond:
    """Stores the first message in the demo outbox, then fails: no partial send may remain."""

    def __init__(self, session: Session) -> None:
        self.outbox = DemoOutbox(session)
        self.calls = 0

    def send(self, message: OutgoingMessage, *, now: datetime) -> None:
        self.calls += 1
        if self.calls == 2:
            raise RuntimeError("sending failed")
        self.outbox.send(message, now=now)


def _fails_on_second(db: Annotated[Session, Depends(get_db)]) -> _FailsOnSecond:
    # The same request session as the route's, like get_notification_sender.
    return _FailsOnSecond(db)


@pytest.mark.parametrize("partial", [False, True], ids=["first_fails", "second_fails"])
def test_send_failure_rolls_back(
    client: TestClient, recording: RecordingSender, partial: bool
) -> None:
    """E6: a failing sender leaves no message, timestamp or event."""
    job_id = _assign_sari(client)
    if partial:
        client.app.dependency_overrides[get_notification_sender] = _fails_on_second
    else:
        recording.fail = True
    before = _snapshot(client)

    response = TestClient(client.app, raise_server_exceptions=False).post(
        f"/api/jobs/{job_id}/messages"
    )

    assert response.status_code == 500
    assert _snapshot(client) == before
    assert client.get(f"/api/jobs/{job_id}/messages").json()["sent_at"] is None


def test_ac19_second_send_rejected(client: TestClient) -> None:
    job_id = _assign_sari(client)
    assert client.post(f"/api/jobs/{job_id}/messages").status_code == 201
    before = _snapshot(client)

    response = client.post(f"/api/jobs/{job_id}/messages")

    assert response.status_code == 409
    assert response.json() == {
        "code": "MESSAGES_ALREADY_SENT",
        "detail": "Keikan viestit on jo lähetetty.",
    }
    assert _notification_count(client) == 2
    assert _snapshot(client) == before
