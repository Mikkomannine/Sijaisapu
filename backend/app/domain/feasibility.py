"""Fitting the target job into a candidate's day (spec 002 AC-3, AC-5-AC-14, plan chapter 5.1).

Times are minutes from midnight. Jobs do not cross midnight.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import time

from app.domain.enums import JobStatus
from app.domain.rules import SelectionConfig, key_access
from app.domain.selection_models import (
    CleanerInfo,
    DayJob,
    ExclusionCode,
    ExclusionReason,
    TargetJob,
)
from app.domain.texts import format_clock, format_duration
from app.domain.travel import Point, TravelEstimator

# Statuses that keep the cleaner busy on the day. A rescheduled job reserves the time too
# (spec 005, M-1).
_BUSY_STATUSES = (JobStatus.SCHEDULED, JobStatus.REASSIGNED, JobStatus.RESCHEDULED)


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


def exclusion_reasons(
    job: TargetJob,
    cleaner: CleanerInfo,
    insertion: Insertion,
    next: DayJob | None,
    config: SelectionConfig,
) -> tuple[ExclusionReason, ...]:
    """Every broken rule in the order of plan chapter 5.1 (AC-8-AC-14).

    All limits are strict: a value exactly at the limit is accepted. Absence is checked
    before the insertion, by the caller (AC-5).
    """
    reasons: list[ExclusionReason] = []

    if next is not None:
        next_start = to_minutes(next.start_time)
        ready_for_next = insertion.end_min + (insertion.next_travel_min or 0) + config.break_min
        if ready_for_next > next_start:
            reasons.append(
                ExclusionReason(
                    ExclusionCode.NEXT_JOB,
                    f"Ei ehdi seuraavalle keikalle klo {format_clock(next_start)}",
                )
            )

    workday_end = to_minutes(cleaner.workday_end)
    if insertion.end_min > workday_end:
        reasons.append(
            ExclusionReason(
                ExclusionCode.WORKDAY_END,
                f"Keikka päättyisi klo {format_clock(insertion.end_min)}, "
                f"työpäivä päättyy klo {format_clock(workday_end)}",
            )
        )

    if insertion.lateness_min > config.max_lateness_min:
        reasons.append(
            ExclusionReason(
                ExclusionCode.LATENESS,
                f"Myöhästyisi {insertion.lateness_min} min "
                f"(enintään {config.max_lateness_min} min)",
            )
        )

    work_min = insertion.booked_min + job.duration_min
    if work_min > cleaner.max_work_minutes:
        reasons.append(
            ExclusionReason(
                ExclusionCode.WORK_HOURS,
                f"Työaika olisi {format_duration(work_min)} "
                f"(enintään {format_duration(cleaner.max_work_minutes)})",
            )
        )

    if insertion.travel_min > config.max_travel_min:
        reasons.append(
            ExclusionReason(
                ExclusionCode.TRAVEL,
                f"Siirtymä {insertion.travel_min} min (enintään {config.max_travel_min} min)",
            )
        )

    if job.site.has_pets and cleaner.no_pets:
        reasons.append(ExclusionReason(ExclusionCode.PETS, "Ei lemmikkikohteisiin"))

    return tuple(reasons)
