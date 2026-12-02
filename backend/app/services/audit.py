"""Audit log: events are added in the action's own transaction (spec 004, P-026)."""

import datetime as dt
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import DEFAULT_ACTOR
from app.domain.events import AuditAction, describe_event
from app.models import AuditEvent, Customer, Job
from app.services.views import EventView


def add_event(
    session: Session,
    action: AuditAction,
    *,
    now: dt.datetime,
    job_id: int | None = None,
    details: dict[str, Any] | None = None,
) -> None:
    """Adds the event to the session. The calling service commits or rolls back."""
    session.add(
        AuditEvent(
            occurred_at=now,
            actor=DEFAULT_ACTOR,
            action=action,
            job_id=job_id,
            details=details or {},
        )
    )


def list_events(session: Session) -> list[EventView]:
    """All events, newest first; the id decides between equal times (AC-23)."""
    rows = session.execute(
        select(AuditEvent, Customer.name)
        .outerjoin(Job, AuditEvent.job_id == Job.id)
        .outerjoin(Customer, Job.customer_id == Customer.id)
        .order_by(AuditEvent.occurred_at.desc(), AuditEvent.id.desc())
    )
    return [
        EventView(
            id=event.id,
            occurred_at=event.occurred_at,
            actor=event.actor,
            action=event.action,
            description=describe_event(event.action, event.details),
            job_id=event.job_id,
            customer_name=customer_name,
            details=event.details,
        )
        for event, customer_name in rows
    ]
