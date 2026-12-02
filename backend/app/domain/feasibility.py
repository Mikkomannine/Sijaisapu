"""Fitting the target job into a candidate's day (spec 002 AC-3, AC-5-AC-14, plan chapter 5.1).

Times are minutes from midnight. Jobs do not cross midnight.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import time

from app.domain.enums import JobStatus
from app.domain.rules import SelectionConfig, key_access
from app.domain.selection_models import CleanerInfo, DayJob, TargetJob
from app.domain.travel import Point, TravelEstimator

# Statuses that keep the cleaner busy on the day.
_BUSY_STATUSES = (JobStatus.SCHEDULED, JobStatus.REASSIGNED)


def to_minutes(value: time) -> int:
    return value.hour * 60 + value.minute


@dataclass(frozen=True)
class Insertion:
    """Where the target job lands in the candidate's day."""

    origin: Point  # previous job's site or home
    direct_min: int  # origin -> site without detours
    travel_min: int  # actual route; via the office when the key is picked up there (AC-3)
    start_min: int
    lateness_min: int
    end_min: int
    booked_min: int  # durations of the candidate's other jobs on the day
    next: DayJob | None
    next_travel_min: int | None  # site -> next job


def candidate_day(
    day_jobs: Iterable[DayJob], cleaner_id: int, target_job_id: int
) -> tuple[DayJob, ...]:
    """The candidate's busy jobs on the day without the target job, by start time."""
    return tuple(
        sorted(
            (
                job
                for job in day_jobs
                if job.assigned_cleaner_id == cleaner_id
                and job.status in _BUSY_STATUSES
                and job.job_id != target_job_id
            ),
            key=lambda job: (to_minutes(job.start_time), job.job_id),
        )
    )


def plan_insertion(
    job: TargetJob,
    cleaner: CleanerInfo,
    day: tuple[DayJob, ...],
    office: Point,
    estimator: TravelEstimator,
    config: SelectionConfig,
) -> Insertion:
    """Places the job at its planned point of the day; it is never moved after another job."""
    planned = to_minutes(job.start_time)
    site = job.site.location
    previous = [other for other in day if to_minutes(other.start_time) < planned]
    following = [other for other in day if to_minutes(other.start_time) >= planned]
    prev = previous[-1] if previous else None
    next_job = following[0] if following else None

    if prev is not None:
        origin = prev.location
        ready = to_minutes(prev.start_time) + prev.duration_min + config.break_min
    else:
        # From home at the start of the workday; no break needed (AC-6).
        origin = cleaner.home
        ready = to_minutes(cleaner.workday_start)

    direct_min = estimator.minutes(origin, site)
    if key_access(job.site, cleaner.id).office_pickup:
        travel_min = estimator.minutes(origin, office) + estimator.minutes(office, site)
    else:
        travel_min = direct_min

    start = max(planned, ready + travel_min)
    return Insertion(
        origin=origin,
        direct_min=direct_min,
        travel_min=travel_min,
        start_min=start,
        lateness_min=start - planned,
        end_min=start + job.duration_min,
        booked_min=sum(other.duration_min for other in day),
        next=next_job,
        next_travel_min=(
            estimator.minutes(site, next_job.location) if next_job is not None else None
        ),
    )
