"""Inputs and results of the substitute selection (spec 002).

All are frozen dataclasses and collections are tuples, so equal results compare equal (AC-21).
The domain knows nothing about the database; the service layer builds these.
"""

from dataclasses import dataclass
from datetime import date, time
from enum import StrEnum

from app.domain.enums import AccessType, JobStatus
from app.domain.travel import Point

# Inputs


@dataclass(frozen=True)
class CleanerInfo:
    id: int
    name: str
    home: Point
    workday_start: time
    workday_end: time
    max_work_minutes: int
    no_pets: bool
    active: bool


@dataclass(frozen=True)
class SiteInfo:
    customer_id: int
    location: Point
    access_type: AccessType
    key_holder_id: int | None
    has_pets: bool


@dataclass(frozen=True)
class TargetJob:
    id: int
    date: date
    start_time: time
    duration_min: int
    assigned_cleaner_id: int | None
    site: SiteInfo


@dataclass(frozen=True)
class DayJob:
    """Any job on the same day as the target job."""

    job_id: int
    assigned_cleaner_id: int | None
    status: JobStatus
    location: Point
    start_time: time
    duration_min: int


@dataclass(frozen=True)
class PastVisit:
    """An earlier job at the target job's site."""

    cleaner_id: int | None
    date: date
    status: JobStatus


@dataclass(frozen=True)
class AbsencePeriod:
    cleaner_id: int
    start_date: date
    end_date: date | None


@dataclass(frozen=True)
class SelectionInput:
    job: TargetJob
    cleaners: tuple[CleanerInfo, ...]
    day_jobs: tuple[DayJob, ...]
    past_visits: tuple[PastVisit, ...]
    absences: tuple[AbsencePeriod, ...]
    office: Point


# Results


class FactorKey(StrEnum):
    FAMILIARITY = "FAMILIARITY"
    TRAVEL = "TRAVEL"
    PUNCTUALITY = "PUNCTUALITY"
    KEY = "KEY"
    WORKLOAD = "WORKLOAD"


@dataclass(frozen=True)
class ScoreFactor:
    key: FactorKey
    label: str
    points: float
    max_points: float
    reason: str


@dataclass(frozen=True)
class Candidate:
    cleaner_id: int
    name: str
    total: float
    factors: tuple[ScoreFactor, ...]
    start_time: time
    lateness_min: int
    travel_min: int
    door_confirmation_required: bool
    key_available: bool


class ExclusionCode(StrEnum):
    ABSENT = "ABSENT"
    NEXT_JOB = "NEXT_JOB"
    WORKDAY_END = "WORKDAY_END"
    LATENESS = "LATENESS"
    WORK_HOURS = "WORK_HOURS"
    TRAVEL = "TRAVEL"
    PETS = "PETS"


@dataclass(frozen=True)
class ExclusionReason:
    code: ExclusionCode
    text: str


@dataclass(frozen=True)
class Exclusion:
    cleaner_id: int
    name: str
    reasons: tuple[ExclusionReason, ...]


@dataclass(frozen=True)
class CandidateResult:
    job_id: int
    candidates: tuple[Candidate, ...]
    excluded: tuple[Exclusion, ...]
