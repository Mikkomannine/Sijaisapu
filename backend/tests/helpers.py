"""Test helpers shared by several test modules."""

from datetime import date, datetime
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Base, Cleaner, Customer, Job
from app.notifications.sender import OutgoingMessage
from app.seed import scenario

# Laura's absence in the main scenario (spec 002 AC-24, spec 004 AC-24).
LAURA_ABSENCE_START = date(2026, 12, 8)
LAURA_ABSENCE_END = date(2026, 12, 9)


def snapshot(session: Session) -> dict[str, list[tuple]]:
    """All rows of every table, ordered by id. Equal snapshots mean equal data."""
    return {
        table.name: [tuple(row) for row in session.execute(select(table).order_by(table.c.id))]
        for table in Base.metadata.sorted_tables
    }


def record_laura_absence(client: TestClient) -> dict[str, Any]:
    """Records Laura K.'s absence 8.-9.12. through the API and returns the response body."""
    with client.app.state.session_factory() as session:
        laura_id = session.scalars(
            select(Cleaner.id).where(Cleaner.name == scenario.LAURA_NAME)
        ).one()
    response = client.post(
        "/api/absences",
        json={
            "cleaner_id": laura_id,
            "start_date": LAURA_ABSENCE_START.isoformat(),
            "end_date": LAURA_ABSENCE_END.isoformat(),
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def app_session(client: TestClient) -> Session:
    """A new session on the test app's database. Use as a context manager."""
    return client.app.state.session_factory()


def job_by_customer(client: TestClient, customer_name: str, day: date) -> int:
    """Id of the customer's job on the day. Scenario customers also have past jobs."""
    with app_session(client) as session:
        return session.scalars(
            select(Job.id).join(Customer).where(Customer.name == customer_name, Job.date == day)
        ).one()


def cleaner_by_name(client: TestClient, name: str) -> int:
    with app_session(client) as session:
        return session.scalars(select(Cleaner.id).where(Cleaner.name == name)).one()


class RecordingSender:
    """A NotificationSender that keeps the messages in a list; can be set to fail (AC-18, E6)."""

    def __init__(self, *, fail: bool = False) -> None:
        self.sent: list[OutgoingMessage] = []
        self.fail = fail

    def send(self, message: OutgoingMessage, *, now: datetime) -> None:
        if self.fail:
            raise RuntimeError("sending failed")
        self.sent.append(message)
