"""Builders for the domain inputs of spec 002. Every field has a default, so a test sets only
what it is about. Locations are plain points; travel times come from FixedTravelEstimator."""

from collections.abc import Mapping
from datetime import date, time

from app.domain.enums import AccessType, JobStatus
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
