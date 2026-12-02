"""Test helpers shared by several test modules."""

from datetime import date
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Base, Cleaner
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
