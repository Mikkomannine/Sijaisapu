"""Spec 003: absence rules and Finnish date texts (AC-2, AC-5, AC-7, unit tests)."""

from datetime import date

import pytest

from app.domain.absences import (
    AFFECTED_STATUSES,
    AbsenceErrorCode,
    is_affected_by_absence,
    periods_overlap,
    validate_absence_dates,
)
from app.domain.calendar import adjacent_workdays
from app.domain.enums import JobStatus
from app.domain.texts import format_date_fi, format_date_range_fi

TODAY = date(2026, 12, 8)  # Tuesday, demo date
MON_7 = date(2026, 12, 7)
TUE_8 = date(2026, 12, 8)
WED_9 = date(2026, 12, 9)
THU_10 = date(2026, 12, 10)
FRI_11 = date(2026, 12, 11)
SAT_12 = date(2026, 12, 12)
SUN_13 = date(2026, 12, 13)


def test_ac2_affected_statuses_are_scheduled_reassigned_and_rescheduled() -> None:
    # Spec 005 M-3 added RESCHEDULED.
    assert AFFECTED_STATUSES == frozenset(
        {JobStatus.SCHEDULED, JobStatus.REASSIGNED, JobStatus.RESCHEDULED}
    )


@pytest.mark.parametrize("status", list(JobStatus))
@pytest.mark.parametrize(
    ("job_date", "in_range"),
    [
        (MON_7, False),  # day before start
        (TUE_8, True),  # start day
        (WED_9, True),  # end day
        (THU_10, False),  # day after end
    ],
)
def test_ac2_is_affected_by_absence(status: JobStatus, job_date: date, in_range: bool) -> None:
    expected = in_range and status in (
        JobStatus.SCHEDULED,
        JobStatus.REASSIGNED,
        JobStatus.RESCHEDULED,
    )

    assert is_affected_by_absence(status, job_date, TUE_8, WED_9) is expected


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (JobStatus.RESCHEDULED, True),
        (JobStatus.SCHEDULED, True),
        (JobStatus.CANCELLED_COMPANY, False),
        (JobStatus.DONE, False),
    ],
)
def test_absence_affects_rescheduled_job(status: JobStatus, expected: bool) -> None:
    """Spec 005 M-3: a rescheduled job goes to the queue like the cleaner's other jobs."""
    assert is_affected_by_absence(status, THU_10, THU_10, THU_10) is expected


@pytest.mark.parametrize(
    ("start", "end", "expected"),
    [
        (TUE_8, WED_9, None),
        (TUE_8, TUE_8, None),  # start == end and start == today
        (WED_9, FRI_11, None),
        (TUE_8, None, AbsenceErrorCode.ABSENCE_END_REQUIRED),
        (WED_9, TUE_8, AbsenceErrorCode.ABSENCE_END_BEFORE_START),
        (MON_7, TUE_8, AbsenceErrorCode.ABSENCE_START_IN_PAST),
        (MON_7, MON_7, AbsenceErrorCode.ABSENCE_START_IN_PAST),
        # Check order: missing end first, then end before start, then start in past.
        (MON_7, None, AbsenceErrorCode.ABSENCE_END_REQUIRED),
        (TUE_8, MON_7, AbsenceErrorCode.ABSENCE_END_BEFORE_START),
        (date(2026, 12, 4), date(2026, 12, 3), AbsenceErrorCode.ABSENCE_END_BEFORE_START),
    ],
)
def test_ac5_validate_absence_dates(
    start: date, end: date | None, expected: AbsenceErrorCode | None
) -> None:
    assert validate_absence_dates(start, end, TODAY) == expected


@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [
        ((TUE_8, WED_9), (TUE_8, WED_9), True),  # identical
        ((TUE_8, FRI_11), (WED_9, THU_10), True),  # nested
        ((WED_9, THU_10), (TUE_8, FRI_11), True),  # nested, other way round
        ((TUE_8, WED_9), (WED_9, THU_10), True),  # one common day
        ((TUE_8, TUE_8), (TUE_8, TUE_8), True),  # same single day
        ((TUE_8, WED_9), (THU_10, FRI_11), False),  # consecutive
        ((THU_10, FRI_11), (TUE_8, WED_9), False),  # consecutive, other way round
        ((TUE_8, WED_9), (SAT_12, SUN_13), False),  # separate
        ((TUE_8, None), (SAT_12, SUN_13), True),  # open end reaches later period
        ((SAT_12, SUN_13), (TUE_8, None), True),  # open end, other way round
        ((THU_10, None), (TUE_8, WED_9), False),  # open end starts after period
        ((TUE_8, None), (WED_9, None), True),  # both open
    ],
)
def test_ac7_periods_overlap(
    a: tuple[date, date | None], b: tuple[date, date | None], expected: bool
) -> None:
    assert periods_overlap(a[0], a[1], b[0], b[1]) is expected


def test_absence_error_codes() -> None:
    assert {code.value for code in AbsenceErrorCode} == {
        "ABSENCE_END_REQUIRED",
        "ABSENCE_END_BEFORE_START",
        "ABSENCE_START_IN_PAST",
        "CLEANER_NOT_FOUND",
        "CLEANER_INACTIVE",
        "ABSENCE_OVERLAP",
    }


@pytest.mark.parametrize(
    ("day", "expected"),
    [
        (MON_7, "ma 7.12.2026"),
        (TUE_8, "ti 8.12.2026"),
        (WED_9, "ke 9.12.2026"),
        (THU_10, "to 10.12.2026"),
        (FRI_11, "pe 11.12.2026"),
        (SAT_12, "la 12.12.2026"),
        (SUN_13, "su 13.12.2026"),
        (date(2027, 1, 1), "pe 1.1.2027"),
    ],
)
def test_format_date_fi(day: date, expected: str) -> None:
    assert format_date_fi(day) == expected


@pytest.mark.parametrize(
    ("start", "end", "expected"),
    [
        (TUE_8, WED_9, "ti 8.12.2026–ke 9.12.2026"),
        (TUE_8, TUE_8, "ti 8.12.2026"),
        (TUE_8, None, "ti 8.12.2026 alkaen"),
    ],
)
def test_format_date_range_fi(start: date, end: date | None, expected: str) -> None:
    assert format_date_range_fi(start, end) == expected


FIRST = TUE_8
LAST = date(2026, 12, 18)  # Friday


@pytest.mark.parametrize(
    ("day", "expected"),
    [
        (TUE_8, (None, WED_9)),  # first day of range
        (WED_9, (TUE_8, THU_10)),
        (FRI_11, (THU_10, date(2026, 12, 14))),  # Friday -> Monday
        (date(2026, 12, 14), (FRI_11, date(2026, 12, 15))),  # Monday -> Friday back
        (SAT_12, (FRI_11, date(2026, 12, 14))),  # weekend
        (SUN_13, (FRI_11, date(2026, 12, 14))),
        (LAST, (date(2026, 12, 17), None)),  # last day of range
        (MON_7, (None, TUE_8)),  # before range
        (date(2026, 12, 1), (None, TUE_8)),  # well before range
        (date(2026, 12, 21), (LAST, None)),  # after range
        (date(2026, 12, 19), (LAST, None)),  # weekend right after range
    ],
)
def test_adjacent_workdays(day: date, expected: tuple[date | None, date | None]) -> None:
    assert adjacent_workdays(day, FIRST, LAST) == expected
