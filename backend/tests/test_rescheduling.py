"""Spec 005: rescheduling suggestions in the domain (AC-1-AC-9, unit tests)."""

from datetime import date, timedelta

import pytest

from app.config import DEMO_DATE, PLAN_END_DATE
from app.domain.rescheduling import DateWindow, RescheduleConfig, reschedule_window
from app.domain.selection_models import AbsencePeriod

REGULAR_ID = 1
TODAY = date(2026, 12, 8)  # Tuesday, demo date
WED_9 = date(2026, 12, 9)
THU_10 = date(2026, 12, 10)
FRI_11 = date(2026, 12, 11)
MON_14 = date(2026, 12, 14)
TUE_15 = date(2026, 12, 15)
WED_16 = date(2026, 12, 16)
FRI_18 = date(2026, 12, 18)
DATA_END = FRI_18

LAURA_ABSENCE = AbsencePeriod(cleaner_id=REGULAR_ID, start_date=TODAY, end_date=WED_9)


def _window(
    *,
    job_date: date = WED_9,
    absences: tuple[AbsencePeriod, ...] = (LAURA_ABSENCE,),
    next_visit_date: date | None = None,
    today: date = TODAY,
    data_end: date = DATA_END,
    config: RescheduleConfig | None = None,
) -> DateWindow | None:
    return reschedule_window(
        job_date,
        REGULAR_ID,
        absences,
        next_visit_date,
        today,
        data_end,
        config if config is not None else RescheduleConfig(),
    )


def test_ac1_window_starts_on_weekday_after_absence() -> None:
    absence = AbsencePeriod(cleaner_id=REGULAR_ID, start_date=TODAY, end_date=FRI_11)

    window = _window(absences=(absence,))

    assert window == DateWindow(first=MON_14, last=FRI_18)


@pytest.mark.parametrize(
    ("next_visit_date", "data_end", "expected_last"),
    [
        (WED_16, DATA_END, TUE_15),  # the day before the next visit
        (None, DATA_END, FRI_18),  # today + horizon_days
        (date(2026, 12, 23), DATA_END, FRI_18),  # next visit after the horizon
        (None, WED_16, WED_16),  # data ends before the horizon
        (MON_14, DATA_END, FRI_11),  # Sunday 13.12. moves back to Friday
    ],
)
def test_ac1_window_end(next_visit_date: date | None, data_end: date, expected_last: date) -> None:
    window = _window(next_visit_date=next_visit_date, data_end=data_end)

    assert window == DateWindow(first=THU_10, last=expected_last)


def test_ac1_horizon_relative_to_today_and_configurable() -> None:
    week = timedelta(weeks=1)
    later_absence = AbsencePeriod(
        cleaner_id=REGULAR_ID, start_date=TODAY + week, end_date=WED_9 + week
    )

    moved = _window(
        job_date=WED_9 + week,
        absences=(later_absence,),
        today=TODAY + week,
        data_end=date(2026, 12, 31),
    )
    shorter = _window(config=RescheduleConfig(horizon_days=5))

    assert moved == DateWindow(first=THU_10 + week, last=FRI_18 + week)
    assert shorter == DateWindow(first=THU_10, last=FRI_11)  # 13.12. is a Sunday


def test_ac1_default_horizon_matches_plan_end() -> None:
    assert DEMO_DATE + timedelta(days=RescheduleConfig().horizon_days) == PLAN_END_DATE


@pytest.mark.parametrize(
    ("job_date", "expected_first"),
    [
        (WED_9, THU_10),
        (FRI_11, MON_14),
    ],
)
def test_ac2_window_after_job_date_when_regular_not_absent(
    job_date: date, expected_first: date
) -> None:
    other_absence = AbsencePeriod(cleaner_id=REGULAR_ID + 1, start_date=TODAY, end_date=FRI_11)

    window = _window(job_date=job_date, absences=(other_absence,))

    assert window == DateWindow(first=expected_first, last=FRI_18)


@pytest.mark.parametrize(
    ("absence", "next_visit_date"),
    [
        # Open absence: the regular cleaner's return is not known.
        (AbsencePeriod(cleaner_id=REGULAR_ID, start_date=TODAY, end_date=None), None),
        # The absence lasts beyond the planning period.
        (AbsencePeriod(cleaner_id=REGULAR_ID, start_date=TODAY, end_date=FRI_18), None),
        # The next visit is the day after the return day: start > end.
        (LAURA_ABSENCE, THU_10),
    ],
)
def test_ac9_open_absence_gives_no_window(
    absence: AbsencePeriod, next_visit_date: date | None
) -> None:
    assert _window(absences=(absence,), next_visit_date=next_visit_date) is None
