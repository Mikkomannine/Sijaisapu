"""Rescheduling a job that has no substitute (spec 005).

The domain knows nothing about the database; the service layer builds the inputs.
"""

from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass, replace
from datetime import date, time, timedelta

from app.domain.feasibility import candidate_day, exclusion_reasons, plan_insertion, to_minutes
from app.domain.rules import (
    DEFAULT_CONFIG,
    SelectionConfig,
    count_recent_visits,
    is_absent_on,
    key_access,
)
from app.domain.scoring import score_factors
from app.domain.selection_models import (
    AbsencePeriod,
    CleanerInfo,
    DayJob,
    ExclusionCode,
    PastVisit,
    TargetJob,
)
from app.domain.texts import format_time_fi
from app.domain.travel import Point, TravelEstimator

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


# The limits of spec 002 that do not apply to a move agreed in advance (AC-3, P-031).
_IGNORED_REASONS = frozenset({ExclusionCode.TRAVEL, ExclusionCode.LATENESS})


def _clock(minutes: int) -> time:
    return time(minutes // 60, minutes % 60)


def _start_times(
    preferred: time, cleaner: CleanerInfo, duration_min: int, step_min: int
) -> Iterator[time]:
    """The preferred start first, then :00 and :30 from the start of the workday (AC-4)."""
    yield preferred
    start = to_minutes(cleaner.workday_start)
    t = -(-start // step_min) * step_min  # rounded up to the step
    while t + duration_min <= to_minutes(cleaner.workday_end):
        if _clock(t) != preferred:
            yield _clock(t)
        t += step_min


def _reason(is_regular: bool, travel_min: int, start: time, preferred: time) -> str:
    who = "Vakiosiivooja" if is_regular else f"Siirtymä {travel_min} min"
    when = "sama kellonaika" if start == preferred else f"alkaa klo {format_time_fi(start)}"
    return f"{who}, {when}"


def _fit(
    cleaner: CleanerInfo,
    day: date,
    selection: RescheduleInput,
    estimator: TravelEstimator,
    config: SelectionConfig,
    reschedule: RescheduleConfig,
) -> tuple[RescheduleOption, float] | None:
    """The cleaner's earliest suitable start on the day and its score, or None (AC-3, AC-4)."""
    job = selection.job
    if not cleaner.active:
        return None
    if any(a.cleaner_id == cleaner.id and is_absent_on(a, day) for a in selection.absences):
        return None
    key = key_access(job.site, cleaner.id)
    if not key.available:
        return None  # AC-7: in the data the key holder is always the regular cleaner

    day_jobs = candidate_day(selection.jobs_by_date.get(day, ()), cleaner.id, job.id)
    for start in _start_times(
        selection.preferred_start, cleaner, job.duration_min, reschedule.step_min
    ):
        target = replace(job, date=day, start_time=start, assigned_cleaner_id=None)
        ins = plan_insertion(target, cleaner, day_jobs, selection.office, estimator, config)
        if ins.lateness_min != 0:
            continue
        reasons = exclusion_reasons(target, cleaner, ins, ins.next, config)
        if any(reason.code not in _IGNORED_REASONS for reason in reasons):
            continue
        visits = count_recent_visits(
            selection.past_visits, cleaner.id, day, config.familiarity_window_weeks
        )
        points = sum(f.points for f in score_factors(target, cleaner, ins, visits, key, config))
        is_regular = cleaner.id == selection.regular_cleaner_id
        option = RescheduleOption(
            date=day,
            start_time=start,
            cleaner_id=cleaner.id,
            cleaner_name=cleaner.name,
            is_regular=is_regular,
            travel_min=ins.travel_min,
            reason=_reason(is_regular, ins.travel_min, start, selection.preferred_start),
        )
        return option, points
    return None


def _workdays(window: DateWindow) -> list[date]:
    days = (window.first + timedelta(days=n) for n in range((window.last - window.first).days + 1))
    return [day for day in days if _is_workday(day)]


def suggest_reschedule(
    selection: RescheduleInput,
    estimator: TravelEstimator,
    config: SelectionConfig = DEFAULT_CONFIG,
    reschedule: RescheduleConfig = RescheduleConfig(),  # noqa: B008 - frozen, safe to share
) -> RescheduleResult:
    """Up to max_options times to move the job to, each on a different day (AC-1-AC-9).

    Pure: the same input gives the same result.
    """
    job = selection.job
    window = reschedule_window(
        job.date,
        selection.regular_cleaner_id,
        selection.absences,
        selection.next_visit_date,
        selection.today,
        selection.data_end,
        reschedule,
    )
    if window is None:
        return RescheduleResult(job_id=job.id, window=None, options=())

    days = _workdays(window)
    cleaners = sorted(selection.cleaners, key=lambda c: c.id)
    regular = next((c for c in cleaners if c.id == selection.regular_cleaner_id), None)

    # The regular cleaner's days first (AC-5). _fit skips an inactive cleaner (AC-8).
    options: list[RescheduleOption] = []
    if regular is not None:
        for day in days:
            if len(options) == reschedule.max_options:
                break
            fit = _fit(regular, day, selection, estimator, config, reschedule)
            if fit is not None:
                options.append(fit[0])

    # Fill the other days with the best other cleaner of each day (AC-5).
    regular_days = {option.date for option in options}
    others = [c for c in cleaners if c.id != selection.regular_cleaner_id]
    for day in days:
        if len(options) == reschedule.max_options:
            break
        if day in regular_days:
            continue
        fits = [
            fit
            for cleaner in others
            if (fit := _fit(cleaner, day, selection, estimator, config, reschedule)) is not None
        ]
        if fits:
            best, _ = min(fits, key=lambda f: (-f[1], f[0].travel_min, f[0].cleaner_id))
            options.append(best)

    return RescheduleResult(job_id=job.id, window=window, options=tuple(options))
