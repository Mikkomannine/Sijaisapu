"""Frozen read models returned by the services and turned into API schemas (spec 003)."""

import datetime as dt
from dataclasses import dataclass
from typing import Any

from app.domain.enums import AccessType, JobStatus, RecipientType
from app.domain.rescheduling import DateWindow
from app.domain.selection_models import Exclusion, ScoreFactor
from app.models import Absence


@dataclass(frozen=True)
class JobView:
    id: int
    date: dt.date
    start_time: dt.time
    end_time: dt.time
    duration_min: int
    status: JobStatus
    version: int
    customer_id: int
    customer_name: str
    municipality: str
    area: str
    access_type: AccessType
    assigned_cleaner_id: int | None
    assigned_cleaner_name: str | None
    original_cleaner_id: int
    original_start_time: dt.time | None
    door_confirmed_at: dt.datetime | None
    messages_sent_at: dt.datetime | None
    original_date: dt.date | None


@dataclass(frozen=True)
class DayCleanerView:
    id: int
    name: str
    workday_start: dt.time
    workday_end: dt.time
    absent: bool
    jobs: tuple[JobView, ...]


@dataclass(frozen=True)
class DayView:
    date: dt.date
    previous_date: dt.date | None
    next_date: dt.date | None
    cleaners: tuple[DayCleanerView, ...]


@dataclass(frozen=True)
class AbsenceImpact:
    """Jobs an absence would move to NEEDS_ACTION. Preview and recording share it (AC-11)."""

    cleaner_id: int
    cleaner_name: str
    start_date: dt.date
    end_date: dt.date
    affected_jobs: tuple[JobView, ...]

    @property
    def affected_count(self) -> int:
        return len(self.affected_jobs)


@dataclass(frozen=True)
class RecordedAbsence(AbsenceImpact):
    """Saved absence and its jobs after the change (status NEEDS_ACTION, version + 1)."""

    absence: Absence


@dataclass(frozen=True)
class EventView:
    """One audit event with its Finnish description, built when the log is read (spec 004)."""

    id: int
    occurred_at: dt.datetime
    actor: str
    action: str
    description: str
    job_id: int | None
    customer_name: str | None
    details: dict[str, Any]


@dataclass(frozen=True)
class CandidateView:
    """A candidate of spec 002 with the door question draft when one is needed (AC-20)."""

    cleaner_id: int
    name: str
    total: float
    factors: tuple[ScoreFactor, ...]
    start_time: dt.time
    lateness_min: int
    travel_min: int
    door_confirmation_required: bool
    key_available: bool
    door_question: str | None


@dataclass(frozen=True)
class CandidatesView:
    job: JobView
    key_holder_name: str | None
    candidates: tuple[CandidateView, ...]
    excluded: tuple[Exclusion, ...]


@dataclass(frozen=True)
class MessageDraft:
    recipient_type: RecipientType
    recipient_id: int
    recipient_name: str
    text: str


@dataclass(frozen=True)
class JobMessagesView:
    """Drafts of a confirmed job: customer first, then the substitute (AC-16)."""

    job: JobView
    sent_at: dt.datetime | None
    messages: tuple[MessageDraft, ...]


@dataclass(frozen=True)
class SentMessages:
    sent_at: dt.datetime
    messages: tuple[MessageDraft, ...]


@dataclass(frozen=True)
class NotificationView:
    """One message of the message log with its job and recipient (AC-21)."""

    id: int
    created_at: dt.datetime
    channel: str
    message: str
    job_id: int
    customer_name: str
    job_date: dt.date
    job_start_time: dt.time
    recipient_type: RecipientType
    recipient_id: int
    recipient_name: str | None


@dataclass(frozen=True)
class RescheduleOptionView:
    date: dt.date
    start_time: dt.time
    end_time: dt.time
    cleaner_id: int
    cleaner_name: str
    is_regular_cleaner: bool
    travel_min: int
    reason: str


@dataclass(frozen=True)
class RescheduleOptionsView:
    job: JobView
    window: DateWindow | None
    options: tuple[RescheduleOptionView, ...]
