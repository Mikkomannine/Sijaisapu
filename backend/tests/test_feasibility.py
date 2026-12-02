"""Spec 002: candidate's day, insertion and exclusion rules (AC-5-AC-14, E1-E4)."""

from datetime import date

import pytest

from app.domain.rules import is_absent_on
from app.domain.selection_models import AbsencePeriod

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
