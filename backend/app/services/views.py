"""Frozen read models returned by the services and turned into API schemas (spec 003)."""

import datetime as dt
from dataclasses import dataclass
from typing import Any

from app.domain.enums import AccessType, JobStatus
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
