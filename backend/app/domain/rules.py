"""Configuration and small rules of the substitute selection (spec 002, plan chapter 5)."""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, timedelta

from app.domain.enums import AccessType, JobStatus
from app.domain.selection_models import AbsencePeriod, PastVisit, SiteInfo


@dataclass(frozen=True)
class SelectionConfig:
    """Limits and weights. Defaults follow plan chapters 5.1 and 5.2 (AC-21)."""

    break_min: int = 30
    max_lateness_min: int = 120  # (oletus)
    max_travel_min: int = 45
    door_confirmation_threshold_min: int = 30
    familiarity_window_weeks: int = 12
    familiarity_points_per_visit: float = 10  # (oletus)
    familiarity_max: float = 30
    travel_max: float = 25
    travel_points_per_min: float = 0.5
    punctuality_max: float = 25
    punctuality_points_per_min: float = 0.25
    key_max: float = 10
    key_office_points: float = 4
    workload_max: float = 10


DEFAULT_CONFIG = SelectionConfig()


def is_absent_on(period: AbsencePeriod, day: date) -> bool:
    return period.start_date <= day and (period.end_date is None or day <= period.end_date)


def count_recent_visits(
    past_visits: Iterable[PastVisit], cleaner_id: int, job_date: date, window_weeks: int
) -> int:
    """Done visits by the cleaner in the window before the job's day (first day included)."""
    window_start = job_date - timedelta(weeks=window_weeks)
    return sum(
        1
        for visit in past_visits
        if visit.status == JobStatus.DONE
        and visit.cleaner_id == cleaner_id
        and window_start <= visit.date < job_date
    )


@dataclass(frozen=True)
class KeyAccess:
    available: bool
    office_pickup: bool


def key_access(site: SiteInfo, candidate_id: int) -> KeyAccess:
    match site.access_type:
        case AccessType.KEY_OFFICE:
            return KeyAccess(available=True, office_pickup=True)
        case AccessType.KEY_WITH_CLEANER:
            return KeyAccess(available=site.key_holder_id == candidate_id, office_pickup=False)
        case AccessType.CUSTOMER_OPENS | AccessType.KEYBOX:
            return KeyAccess(available=True, office_pickup=False)


def door_confirmation_required(
    access_type: AccessType, lateness_min: int, config: SelectionConfig
) -> bool:
    """The customer must confirm they can open the door later (P2, AC-22)."""
    return (
        access_type == AccessType.CUSTOMER_OPENS
        and lateness_min > config.door_confirmation_threshold_min
    )
