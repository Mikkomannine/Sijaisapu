"""Builders for the domain inputs of spec 002. Every field has a default, so a test sets only
what it is about. Locations are plain points; travel times come from FixedTravelEstimator."""

from collections.abc import Mapping
from datetime import date, time

from app.domain.enums import AccessType, JobStatus
from app.domain.feasibility import Insertion
from app.domain.rescheduling import RescheduleInput
from app.domain.selection_models import (
    AbsencePeriod,
    CleanerInfo,
    DayJob,
    PastVisit,
    SelectionInput,
    SiteInfo,
    TargetJob,
)
from app.domain.travel import Point

JOB_DAY = date(2026, 12, 8)
TARGET_JOB_ID = 1000

HOME = Point(60.0, 24.0)
SITE = Point(60.1, 24.1)
OFFICE = Point(60.2, 24.2)
OTHER = Point(60.3, 24.3)


class FixedTravelEstimator:
    """Travel times from a table {(origin, destination): minutes}, a default for other pairs."""

    def __init__(
        self, times: Mapping[tuple[Point, Point], int] | None = None, default: int = 10
    ) -> None:
        self.times = dict(times or {})
        self.default = default

    def minutes(self, origin: Point, destination: Point) -> int:
        return self.times.get((origin, destination), self.default)


def cleaner(
    id: int = 2,
    *,
    name: str | None = None,
    home: Point = HOME,
    workday_start: time = time(8, 0),
    workday_end: time = time(17, 0),
    max_work_minutes: int = 480,
    no_pets: bool = False,
    active: bool = True,
) -> CleanerInfo:
    return CleanerInfo(
        id=id,
        name=name if name is not None else f"Siivooja {id}",
        home=home,
        workday_start=workday_start,
        workday_end=workday_end,
        max_work_minutes=max_work_minutes,
        no_pets=no_pets,
        active=active,
    )


def site(
    *,
    customer_id: int = 500,
    location: Point = SITE,
    access_type: AccessType = AccessType.KEYBOX,
    key_holder_id: int | None = None,
    has_pets: bool = False,
) -> SiteInfo:
    return SiteInfo(
        customer_id=customer_id,
        location=location,
        access_type=access_type,
        key_holder_id=key_holder_id,
        has_pets=has_pets,
    )


# Frozen, so one shared default is safe.
DEFAULT_SITE = site()


def target_job(
    *,
    id: int = TARGET_JOB_ID,
    date: date = JOB_DAY,
    start_time: time = time(9, 0),
    duration_min: int = 150,
    assigned_cleaner_id: int | None = 1,
    site: SiteInfo = DEFAULT_SITE,
) -> TargetJob:
    return TargetJob(
        id=id,
        date=date,
        start_time=start_time,
        duration_min=duration_min,
        assigned_cleaner_id=assigned_cleaner_id,
        site=site,
    )


def day_job(
    job_id: int,
    *,
    assigned_cleaner_id: int | None = 2,
    status: JobStatus = JobStatus.SCHEDULED,
    location: Point = OTHER,
    start_time: time = time(13, 0),
    duration_min: int = 120,
) -> DayJob:
    return DayJob(
        job_id=job_id,
        assigned_cleaner_id=assigned_cleaner_id,
        status=status,
        location=location,
        start_time=start_time,
        duration_min=duration_min,
    )


def selection_input(
    *,
    job: TargetJob | None = None,
    cleaners: tuple[CleanerInfo, ...] | None = None,
    day_jobs: tuple[DayJob, ...] = (),
    past_visits: tuple[PastVisit, ...] = (),
    absences: tuple[AbsencePeriod, ...] = (),
    office: Point = OFFICE,
) -> SelectionInput:
    """Default: the target job alone and one candidate (id 2) with a free day."""
    return SelectionInput(
        job=job if job is not None else target_job(),
        cleaners=cleaners if cleaners is not None else (cleaner(),),
        day_jobs=day_jobs,
        past_visits=past_visits,
        absences=absences,
        office=office,
    )


def reschedule_input(
    *,
    job: TargetJob | None = None,
    preferred_start: time | None = None,
    regular_cleaner_id: int = 1,
    cleaners: tuple[CleanerInfo, ...] | None = None,
    jobs_by_date: Mapping[date, tuple[DayJob, ...]] | None = None,
    past_visits: tuple[PastVisit, ...] = (),
    absences: tuple[AbsencePeriod, ...] = (),
    next_visit_date: date | None = None,
    today: date = JOB_DAY,
    data_end: date = date(2026, 12, 18),
    office: Point = OFFICE,
) -> RescheduleInput:
    """Default: the target job of the regular cleaner (id 1), who is active with free days and
    not absent. The preferred start is the job's start time."""
    job = job if job is not None else target_job()
    return RescheduleInput(
        job=job,
        preferred_start=preferred_start if preferred_start is not None else job.start_time,
        regular_cleaner_id=regular_cleaner_id,
        cleaners=cleaners if cleaners is not None else (cleaner(regular_cleaner_id),),
        jobs_by_date=jobs_by_date if jobs_by_date is not None else {},
        past_visits=past_visits,
        absences=absences,
        next_visit_date=next_visit_date,
        today=today,
        data_end=data_end,
        office=office,
    )


def insertion(
    *,
    origin: Point = HOME,
    direct_min: int = 10,
    travel_min: int | None = None,
    start_min: int = 9 * 60,
    lateness_min: int = 0,
    end_min: int | None = None,
    booked_min: int = 0,
    next: DayJob | None = None,
    next_travel_min: int | None = None,
) -> Insertion:
    """An insertion given directly, for scoring tests. Travel defaults to the direct route."""
    return Insertion(
        origin=origin,
        direct_min=direct_min,
        travel_min=travel_min if travel_min is not None else direct_min,
        start_min=start_min,
        lateness_min=lateness_min,
        end_min=end_min if end_min is not None else start_min + 150,
        booked_min=booked_min,
        next=next,
        next_travel_min=next_travel_min,
    )
