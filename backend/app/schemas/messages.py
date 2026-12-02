import datetime as dt

from pydantic import BaseModel, ConfigDict

from app.domain.enums import RecipientType
from app.schemas.common import UtcDatetime
from app.schemas.jobs import JobDetail


class MessageDraftOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    recipient_type: RecipientType
    recipient_id: int
    recipient_name: str
    text: str


class JobMessagesResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    job: JobDetail
    # When the messages were sent; None if not yet (AC-19).
    sent_at: UtcDatetime | None
    # Customer first, then the substitute.
    messages: list[MessageDraftOut]


class MessagesSentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    sent_at: UtcDatetime
    # The sent messages, in the same order as the drafts.
    messages: list[MessageDraftOut]


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: UtcDatetime
    channel: str
    message: str
    job_id: int
    customer_name: str
    job_date: dt.date
    job_start_time: dt.time
    recipient_type: RecipientType
    recipient_id: int
    recipient_name: str | None
