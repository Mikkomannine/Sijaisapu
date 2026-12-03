"""Absence rules: date validation, overlap and which jobs an absence affects (spec 003)."""

from datetime import date
from enum import StrEnum

from app.domain.enums import JobStatus


class AbsenceErrorCode(StrEnum):
    ABSENCE_END_REQUIRED = "ABSENCE_END_REQUIRED"
    ABSENCE_END_BEFORE_START = "ABSENCE_END_BEFORE_START"
    ABSENCE_START_IN_PAST = "ABSENCE_START_IN_PAST"
    CLEANER_NOT_FOUND = "CLEANER_NOT_FOUND"
    CLEANER_INACTIVE = "CLEANER_INACTIVE"
    ABSENCE_OVERLAP = "ABSENCE_OVERLAP"


# A confirmed substitute who falls ill also sends the job back to the queue (AC-2, assumption),
# and so does the cleaner of a rescheduled job (spec 005, M-3).
AFFECTED_STATUSES = frozenset({JobStatus.SCHEDULED, JobStatus.REASSIGNED, JobStatus.RESCHEDULED})


def is_affected_by_absence(status: JobStatus, job_date: date, start: date, end: date) -> bool:
    """Whether the absent cleaner's job moves to NEEDS_ACTION (both end days included)."""
    return status in AFFECTED_STATUSES and start <= job_date <= end


def validate_absence_dates(start: date, end: date | None, today: date) -> AbsenceErrorCode | None:
    """First broken date rule, or None. A single-day absence starting today is allowed."""
    if end is None:
        return AbsenceErrorCode.ABSENCE_END_REQUIRED
    if end < start:
        return AbsenceErrorCode.ABSENCE_END_BEFORE_START
    if start < today:
        return AbsenceErrorCode.ABSENCE_START_IN_PAST
    return None


def periods_overlap(a_start: date, a_end: date | None, b_start: date, b_end: date | None) -> bool:
    """Whether two whole-day periods share at least one day. An open end (None) never ends."""
    a_starts_in_time = b_end is None or a_start <= b_end
    b_starts_in_time = a_end is None or b_start <= a_end
    return a_starts_in_time and b_starts_in_time
