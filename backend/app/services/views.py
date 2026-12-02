"""Frozen read models returned by the services and turned into API schemas (spec 003)."""

import datetime as dt
from dataclasses import dataclass

from app.domain.enums import AccessType, JobStatus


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
