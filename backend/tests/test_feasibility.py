"""Spec 002: candidate's day, insertion and exclusion rules (AC-5-AC-14, E1-E4)."""

from datetime import date, time

import pytest

from app.domain.enums import JobStatus
from app.domain.feasibility import candidate_day, plan_insertion
from app.domain.rules import DEFAULT_CONFIG, is_absent_on
from app.domain.selection_models import AbsencePeriod
from app.domain.travel import Point
from tests.domain_builders import (
    HOME,
    OFFICE,
    OTHER,
    SITE,
    TARGET_JOB_ID,
    FixedTravelEstimator,
    cleaner,
    day_job,
    target_job,
)

NEXT_SITE = Point(60.4, 24.4)

JOB_DAY = date(2026, 12, 8)


@pytest.mark.parametrize(
    ("start", "end", "expected"),
    [
        (date(2026, 12, 9), date(2026, 12, 10), False),  # starts after the day
        (date(2026, 12, 8), date(2026, 12, 9), True),  # first day
        (date(2026, 12, 7), date(2026, 12, 9), True),  # in between
        (date(2026, 12, 7), date(2026, 12, 8), True),  # last day
        (date(2026, 12, 3), date(2026, 12, 7), False),  # ended before the day
        (date(2026, 12, 1), None, True),  # open end
    ],
)
def test_ac5_is_absent_on(start: date, end: date | None, expected: bool) -> None:
    period = AbsencePeriod(cleaner_id=1, start_date=start, end_date=end)

    assert is_absent_on(period, JOB_DAY) is expected


def test_candidate_day_filters_status_and_target() -> None:
    day_jobs = (
        day_job(1, assigned_cleaner_id=2, status=JobStatus.SCHEDULED, start_time=time(13, 0)),
        day_job(2, assigned_cleaner_id=2, status=JobStatus.REASSIGNED, start_time=time(8, 30)),
        day_job(3, assigned_cleaner_id=2, status=JobStatus.DONE),
        day_job(4, assigned_cleaner_id=2, status=JobStatus.NEEDS_ACTION),
        day_job(5, assigned_cleaner_id=2, status=JobStatus.RESCHEDULED),
        day_job(6, assigned_cleaner_id=2, status=JobStatus.CANCELLED_COMPANY),
        day_job(7, assigned_cleaner_id=3, status=JobStatus.SCHEDULED),
        day_job(8, assigned_cleaner_id=None, status=JobStatus.SCHEDULED),
        day_job(TARGET_JOB_ID, assigned_cleaner_id=2, status=JobStatus.SCHEDULED),
    )

    day = candidate_day(day_jobs, 2, TARGET_JOB_ID)

    assert [job.job_id for job in day] == [2, 1]


@pytest.mark.parametrize(
    ("planned_start", "expected_start", "expected_lateness"),
    [
        (time(8, 0), 8 * 60 + 20, 20),  # leaves home at 8.00, 20 min on the way
        (time(9, 0), 9 * 60, 0),  # on time
    ],
)
def test_ac6_first_job_starts_from_home_at_workday_start(
    planned_start: time, expected_start: int, expected_lateness: int
) -> None:
    job = target_job(start_time=planned_start, duration_min=150)
    estimator = FixedTravelEstimator({(HOME, SITE): 20}, default=99)

    insertion = plan_insertion(job, cleaner(), (), OFFICE, estimator, DEFAULT_CONFIG)

    assert insertion.origin == HOME
    assert (insertion.direct_min, insertion.travel_min) == (20, 20)
    assert (insertion.start_min, insertion.lateness_min) == (expected_start, expected_lateness)
    assert insertion.end_min == expected_start + 150
    assert insertion.booked_min == 0
    assert (insertion.next, insertion.next_travel_min) == (None, None)


@pytest.mark.parametrize(
    ("previous_duration", "expected_lateness"),
    [
        (180, 0),  # 9.00 + 180 = 12.00, + 30 travel + 30 break = exactly 13.00
        (181, 1),  # one minute later
    ],
)
def test_ac7_previous_job_end_travel_and_break(
    previous_duration: int, expected_lateness: int
) -> None:
    job = target_job(start_time=time(13, 0), duration_min=120)
    previous = day_job(1, location=OTHER, start_time=time(9, 0), duration_min=previous_duration)
    following = day_job(2, location=NEXT_SITE, start_time=time(16, 30), duration_min=60)
    estimator = FixedTravelEstimator({(OTHER, SITE): 30, (SITE, NEXT_SITE): 15}, default=99)

    insertion = plan_insertion(
        job, cleaner(), (previous, following), OFFICE, estimator, DEFAULT_CONFIG
    )

    assert insertion.origin == OTHER
    assert insertion.travel_min == 30
    assert insertion.lateness_min == expected_lateness
    assert insertion.start_min == 13 * 60 + expected_lateness
    assert insertion.end_min == insertion.start_min + 120
    assert insertion.booked_min == previous_duration + 60
    assert insertion.next == following
    assert insertion.next_travel_min == 15
