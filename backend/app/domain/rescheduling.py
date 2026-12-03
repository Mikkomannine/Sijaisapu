"""Rescheduling a job that has no substitute (spec 005).

The domain knows nothing about the database; the service layer builds the inputs.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date, time, timedelta

from app.domain.rules import is_absent_on
from app.domain.selection_models import (
    AbsencePeriod,
    CleanerInfo,
    DayJob,
    PastVisit,
    TargetJob,
)
from app.domain.travel import Point

_ONE_DAY = timedelta(days=1)


@dataclass(frozen=True)
class RescheduleConfig:
    max_options: int = 3
    step_min: int = 30  # :00 and :30
    horizon_days: int = 10  # window ends at the latest on today + horizon_days (8.12. -> 18.12.)


@dataclass(frozen=True)
class RescheduleInput:
    job: TargetJob  # current date and time, site, duration
    preferred_start: time  # job.original_start_time or job.start_time
    regular_cleaner_id: int  # customer.regular_cleaner_id
    cleaners: tuple[CleanerInfo, ...]
    jobs_by_date: Mapping[date, tuple[DayJob, ...]]  # every job of the days after the job
    past_visits: tuple[PastVisit, ...]  # the customer's jobs
    absences: tuple[AbsencePeriod, ...]
    next_visit_date: date | None  # the customer's next job, the service filters it
    today: date  # config.DEMO_DATE, like the absence rules of spec 003
    data_end: date  # config.PLAN_END_DATE: last day with planned jobs
    office: Point


@dataclass(frozen=True)
class DateWindow:
    first: date
    last: date


@dataclass(frozen=True)
class RescheduleOption:
    date: date
    start_time: time
    cleaner_id: int
    cleaner_name: str
    is_regular: bool
    travel_min: int
    reason: str


@dataclass(frozen=True)
class RescheduleResult:
    job_id: int
    window: DateWindow | None
    options: tuple[RescheduleOption, ...]


def _is_workday(day: date) -> bool:
    return day.weekday() < 5  # Mon-Fri


def _next_workday(day: date) -> date:
    following = day + _ONE_DAY
    while not _is_workday(following):
        following += _ONE_DAY
    return following


def _previous_or_same_workday(day: date) -> date:
    while not _is_workday(day):
        day -= _ONE_DAY
    return day


def reschedule_window(
    job_date: date,
    regular_cleaner_id: int,
    absences: Iterable[AbsencePeriod],
    next_visit_date: date | None,
    today: date,
    data_end: date,
    config: RescheduleConfig,
) -> DateWindow | None:
    """The days a job can be moved to, or None when there are none (AC-1, AC-2, AC-9).

    The window starts on the regular cleaner's return day, or the workday after the job when
    they are not absent. It ends at the earliest of the planning horizon, the end of the
    planned data and the day before the customer's next visit, moved back to a workday.
    """
    absence = next(
        (a for a in absences if a.cleaner_id == regular_cleaner_id and is_absent_on(a, job_date)),
        None,  # absences do not overlap (spec 003), so there is at most one
    )
    if absence is None:
        first = _next_workday(job_date)
    elif absence.end_date is None:
        return None
    else:
        first = _next_workday(absence.end_date)

    ends = [today + timedelta(days=config.horizon_days), data_end]
    if next_visit_date is not None:
        ends.append(next_visit_date - _ONE_DAY)
    last = _previous_or_same_workday(min(ends))
    if first > last:
        return None
    return DateWindow(first=first, last=last)
