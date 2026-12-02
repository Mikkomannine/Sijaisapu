"""NotificationSender and its demo implementation (spec 004, P-025).

The demo never contacts a real service: DemoOutbox stores the message in the message log.
"""

import datetime as dt
from dataclasses import dataclass
from typing import Protocol

from sqlalchemy.orm import Session

from app.domain.enums import RecipientType
from app.models import Notification

DEMO_CHANNEL = "Demo"


@dataclass(frozen=True)
class OutgoingMessage:
    job_id: int
    recipient_type: RecipientType
    recipient_id: int
    text: str


class NotificationSender(Protocol):
    def send(self, message: OutgoingMessage, *, now: dt.datetime) -> None:
        """Sends one message. A failure raises an exception."""
        ...


class DemoOutbox:
    """Adds the message to the request's session; the calling service commits (P-025)."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def send(self, message: OutgoingMessage, *, now: dt.datetime) -> None:
        self.session.add(
            Notification(
                job_id=message.job_id,
                recipient_type=message.recipient_type,
                recipient_id=message.recipient_id,
                channel=DEMO_CHANNEL,
                message=message.text,
                created_at=now,
            )
        )
