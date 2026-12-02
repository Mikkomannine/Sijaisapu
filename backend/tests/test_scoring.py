"""Spec 002: scoring and reasons (AC-15-AC-19, AC-22, AC-23, E5)."""

from datetime import date, timedelta

import pytest

from app.domain.enums import AccessType, JobStatus
from app.domain.rules import DEFAULT_CONFIG, count_recent_visits, door_confirmation_required
from app.domain.selection_models import PastVisit

JOB_DAY = date(2026, 12, 8)
WINDOW_START = JOB_DAY - timedelta(weeks=12)  # Tue 15.9.2026, inside the window


def test_ac15_count_recent_visits_window_and_status() -> None:
    visits = (
        PastVisit(cleaner_id=2, date=WINDOW_START, status=JobStatus.DONE),  # counted
        PastVisit(cleaner_id=2, date=WINDOW_START - timedelta(days=1), status=JobStatus.DONE),
        PastVisit(cleaner_id=2, date=JOB_DAY - timedelta(days=7), status=JobStatus.DONE),  # counted
        PastVisit(cleaner_id=2, date=JOB_DAY - timedelta(days=1), status=JobStatus.DONE),  # counted
        PastVisit(cleaner_id=2, date=JOB_DAY, status=JobStatus.DONE),  # the job's own day
        PastVisit(cleaner_id=2, date=JOB_DAY + timedelta(days=7), status=JobStatus.SCHEDULED),
        PastVisit(cleaner_id=2, date=JOB_DAY - timedelta(days=14), status=JobStatus.SCHEDULED),
        PastVisit(
            cleaner_id=2, date=JOB_DAY - timedelta(days=21), status=JobStatus.CANCELLED_COMPANY
        ),
        PastVisit(cleaner_id=3, date=JOB_DAY - timedelta(days=7), status=JobStatus.DONE),
        PastVisit(cleaner_id=None, date=JOB_DAY - timedelta(days=28), status=JobStatus.DONE),
    )

    assert count_recent_visits(visits, 2, JOB_DAY, 12) == 3
    assert count_recent_visits(visits, 3, JOB_DAY, 12) == 1
    assert count_recent_visits(visits, 4, JOB_DAY, 12) == 0
    # A shorter window drops the visit on its first day.
    assert count_recent_visits(visits, 2, JOB_DAY, 11) == 2


@pytest.mark.parametrize("access_type", list(AccessType))
@pytest.mark.parametrize("lateness_min", [29, 30, 31])
def test_ac22_door_confirmation_threshold(access_type: AccessType, lateness_min: int) -> None:
    expected = access_type == AccessType.CUSTOMER_OPENS and lateness_min == 31

    assert door_confirmation_required(access_type, lateness_min, DEFAULT_CONFIG) is expected
