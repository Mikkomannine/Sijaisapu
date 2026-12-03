"""Spec 005: rescheduling suggestions in the domain (AC-1-AC-9, unit tests)."""

from datetime import date, time, timedelta

import pytest

from app.config import DEMO_DATE, PLAN_END_DATE
from app.domain.enums import AccessType, JobStatus
from app.domain.rescheduling import (
    DateWindow,
    RescheduleConfig,
    RescheduleInput,
    RescheduleOption,
    RescheduleResult,
    reschedule_window,
    suggest_reschedule,
)
from app.domain.selection_models import (
    AbsencePeriod,
    CleanerInfo,
    DayJob,
    PastVisit,
    SiteInfo,
)
from tests.domain_builders import (
    HOME,
    OFFICE,
    OTHER,
    SITE,
    TARGET_JOB_ID,
    FixedTravelEstimator,
    cleaner,
    day_job,
    reschedule_input,
    site,
    target_job,
)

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


# Suggestions of the regular cleaner (AC-1, AC-3, AC-4, AC-6, AC-7). The job is the regular
# cleaner's (id 1) Tuesday 8.12. job at 9.00, 150 min; with no absence the window starts on
# Wednesday. Travel is 10 min between any two points unless a test says otherwise.


def _suggest(
    selection: RescheduleInput, estimator: FixedTravelEstimator | None = None
) -> RescheduleResult:
    return suggest_reschedule(
        selection, estimator if estimator is not None else FixedTravelEstimator()
    )


def _dates(result: RescheduleResult) -> list[date]:
    return [option.date for option in result.options]


def test_ac1_only_weekdays_offered() -> None:
    selection = reschedule_input(job=target_job(date=THU_10))

    result = _suggest(selection)

    assert _dates(result) == [FRI_11, MON_14, TUE_15]


def test_ac3_travel_and_lateness_limits_do_not_apply() -> None:
    selection = reschedule_input(job=target_job(start_time=time(13, 0)))

    result = _suggest(selection, FixedTravelEstimator(default=100))

    first = result.options[0]
    assert (first.date, first.start_time, first.travel_min) == (WED_9, time(13, 0), 100)


# One time to try: the workday is 9.00-11.30 and the job takes 150 min with no travel, so a
# single rule decides the day. The window is Wednesday-Thursday (next visit on Friday).
_TIGHT_CLEANER = cleaner(1, workday_start=time(9, 0), workday_end=time(11, 30))


@pytest.mark.parametrize(
    ("absences", "wednesday_jobs", "regular", "job_site", "expected"),
    [
        pytest.param((), (), _TIGHT_CLEANER, site(), [WED_9, THU_10], id="no rule broken"),
        pytest.param(
            (AbsencePeriod(cleaner_id=1, start_date=WED_9, end_date=WED_9),),
            (),
            _TIGHT_CLEANER,
            site(),
            [THU_10],
            id="absent",
        ),
        pytest.param(
            (),
            (day_job(1, assigned_cleaner_id=1, start_time=time(11, 30)),),
            _TIGHT_CLEANER,
            site(),
            [THU_10],
            id="next job",
        ),
        pytest.param(
            (),
            (day_job(1, assigned_cleaner_id=1, start_time=time(12, 0), duration_min=400),),
            _TIGHT_CLEANER,
            site(),
            [THU_10],
            id="work hours",
        ),
        pytest.param(
            (),
            (),
            cleaner(1, workday_start=time(9, 0), workday_end=time(11, 0)),
            site(),
            [],
            id="workday end",
        ),
        pytest.param(
            (),
            (),
            cleaner(1, workday_start=time(9, 0), workday_end=time(11, 30), no_pets=True),
            site(has_pets=True),
            [],
            id="pets",
        ),
    ],
)
def test_ac3_hard_rules_still_apply(
    absences: tuple[AbsencePeriod, ...],
    wednesday_jobs: tuple[DayJob, ...],
    regular: CleanerInfo,
    job_site: SiteInfo,
    expected: list[date],
) -> None:
    selection = reschedule_input(
        job=target_job(site=job_site),
        cleaners=(regular,),
        jobs_by_date={WED_9: wednesday_jobs},
        absences=absences,
        next_visit_date=FRI_11,
    )

    result = _suggest(selection, FixedTravelEstimator(default=0))

    assert _dates(result) == expected


def test_ac3_office_pickup_route_used() -> None:
    selection = reschedule_input(job=target_job(site=site(access_type=AccessType.KEY_OFFICE)))
    estimator = FixedTravelEstimator({(HOME, OFFICE): 20, (OFFICE, SITE): 25, (HOME, SITE): 5})

    result = _suggest(selection, estimator)

    first = result.options[0]
    assert (first.start_time, first.travel_min) == (time(9, 0), 45)


def test_ac3_late_arrival_not_offered() -> None:
    # From home at 8.00 with 10 min travel: 8.00 would be 10 min late, 8.30 is on time.
    selection = reschedule_input(job=target_job(start_time=time(8, 0)))

    result = _suggest(selection)

    first = result.options[0]
    assert (first.start_time, first.reason) == (time(8, 30), "Vakiosiivooja, alkaa klo 8.30")


def test_ac4_original_time_preferred() -> None:
    # The job was moved to 9.00 for a substitute; the customer's original time was 13.00.
    selection = reschedule_input(preferred_start=time(13, 0))

    result = _suggest(selection)

    assert [option.start_time for option in result.options] == [time(13, 0)] * 3


# The regular cleaner works 8.00-13.00 on Wednesday, so the earliest time is 13.00 + 30 min
# break + 10 min travel = 13.40, rounded up to 14.00. The window is Wednesday only.
_BUSY_MORNING = {
    WED_9: (day_job(1, assigned_cleaner_id=1, start_time=time(8, 0), duration_min=300),)
}


def test_ac4_earliest_half_hour_when_original_does_not_fit() -> None:
    selection = reschedule_input(jobs_by_date=_BUSY_MORNING, next_visit_date=THU_10)

    result = _suggest(selection)

    assert [(o.date, o.start_time) for o in result.options] == [(WED_9, time(14, 0))]


def test_ac4_one_option_per_day() -> None:
    result = _suggest(reschedule_input())

    assert _dates(result) == [WED_9, THU_10, FRI_11]


# The regular cleaner does not go to homes with pets, so another cleaner fills the day.
_PET_SITE = site(has_pets=True)
_NO_PETS_REGULAR = cleaner(1, no_pets=True)


@pytest.mark.parametrize(
    ("jobs_by_date", "fill", "expected_start", "expected_cleaner", "expected_reason"),
    [
        ({}, False, time(9, 0), 1, "Vakiosiivooja, sama kellonaika"),
        (_BUSY_MORNING, False, time(14, 0), 1, "Vakiosiivooja, alkaa klo 14.00"),
        ({}, True, time(9, 0), 2, "Siirtymä 25 min, sama kellonaika"),
    ],
)
def test_ac6_option_fields_and_reason(
    jobs_by_date: dict[date, tuple[DayJob, ...]],
    fill: bool,
    expected_start: time,
    expected_cleaner: int,
    expected_reason: str,
) -> None:
    selection = reschedule_input(
        job=target_job(site=_PET_SITE) if fill else None,
        cleaners=(_NO_PETS_REGULAR, cleaner(2)) if fill else None,
        jobs_by_date=jobs_by_date,
        next_visit_date=THU_10,
    )
    travel = 25 if fill else 10

    result = _suggest(selection, FixedTravelEstimator(default=travel))

    assert result == RescheduleResult(
        job_id=TARGET_JOB_ID,
        window=DateWindow(first=WED_9, last=WED_9),
        options=(
            RescheduleOption(
                date=WED_9,
                start_time=expected_start,
                cleaner_id=expected_cleaner,
                cleaner_name=f"Siivooja {expected_cleaner}",
                is_regular=not fill,
                travel_min=travel,
                reason=expected_reason,
            ),
        ),
    )


@pytest.mark.parametrize(
    ("key_holder_id", "expected"),
    [
        (1, [THU_10, FRI_11, MON_14]),  # the regular cleaner holds the key
        (3, []),  # someone else holds it: the regular cleaner cannot get in either
    ],
)
def test_ac7_key_with_regular_cleaner_only_regular_offered(
    key_holder_id: int, expected: list[date]
) -> None:
    key_site = site(access_type=AccessType.KEY_WITH_CLEANER, key_holder_id=key_holder_id)
    # The regular cleaner is busy all Wednesday, and cleaner 2 is free every day.
    busy = {WED_9: (day_job(1, assigned_cleaner_id=1, start_time=time(8, 0), duration_min=480),)}
    selection = reschedule_input(
        job=target_job(site=key_site),
        cleaners=(cleaner(1), cleaner(2)),
        jobs_by_date=busy,
    )

    result = _suggest(selection)

    assert _dates(result) == expected
    assert all(option.cleaner_id == 1 and option.is_regular for option in result.options)


# Filling with other cleaners (AC-5, AC-8, AC-9).


def _busy_all_day(*days: date) -> dict[date, tuple[DayJob, ...]]:
    """The regular cleaner (id 1) works 8.00-16.00 on the days, so nothing else fits."""
    job = day_job(1, assigned_cleaner_id=1, start_time=time(8, 0), duration_min=480)
    return {day: (job,) for day in days}


def _options(result: RescheduleResult) -> list[tuple[date, int]]:
    return [(option.date, option.cleaner_id) for option in result.options]


def test_ac5_regular_first_then_filled_by_score() -> None:
    # Cleaner 3 has visited the home twice (+20 points) but travels 10 min longer (-5 points).
    past_visits = tuple(
        PastVisit(cleaner_id=3, date=day, status=JobStatus.DONE)
        for day in (date(2026, 11, 17), date(2026, 11, 24))
    )
    selection = reschedule_input(
        cleaners=(cleaner(1), cleaner(2), cleaner(3, home=OTHER)),
        jobs_by_date=_busy_all_day(WED_9, THU_10),
        past_visits=past_visits,
        next_visit_date=MON_14,  # window Wednesday-Friday
    )
    estimator = FixedTravelEstimator({(OTHER, SITE): 20}, default=10)

    result = _suggest(selection, estimator)

    assert _options(result) == [(FRI_11, 1), (WED_9, 3), (THU_10, 3)]
    assert [o.is_regular for o in result.options] == [True, False, False]


@pytest.mark.parametrize(
    ("travel_2", "travel_3", "expected_cleaner"),
    [
        (70, 60, 3),  # equal points (no travel points past 50 min): shorter travel wins
        (60, 60, 2),  # equal points and travel: smaller id wins
    ],
)
def test_ac5_fill_tie_break(travel_2: int, travel_3: int, expected_cleaner: int) -> None:
    selection = reschedule_input(
        job=target_job(site=_PET_SITE, start_time=time(13, 0)),
        cleaners=(_NO_PETS_REGULAR, cleaner(3, home=OTHER), cleaner(2)),
        next_visit_date=THU_10,
    )
    estimator = FixedTravelEstimator({(HOME, SITE): travel_2, (OTHER, SITE): travel_3})

    result = _suggest(selection, estimator)

    assert _options(result) == [(WED_9, expected_cleaner)]


def test_ac5_at_most_three_on_distinct_days() -> None:
    selection = reschedule_input(
        cleaners=(cleaner(1), cleaner(2)),
        # The regular cleaner is free only on Wednesday; cleaner 2 every day.
        jobs_by_date=_busy_all_day(
            THU_10, FRI_11, MON_14, TUE_15, WED_16, date(2026, 12, 17), FRI_18
        ),
    )

    result = _suggest(selection)

    assert _options(result) == [(WED_9, 1), (THU_10, 2), (FRI_11, 2)]


def test_ac8_inactive_regular_cleaner_skipped() -> None:
    selection = reschedule_input(cleaners=(cleaner(1, active=False), cleaner(2)))

    result = _suggest(selection)

    assert _options(result) == [(WED_9, 2), (THU_10, 2), (FRI_11, 2)]
    assert not any(option.is_regular for option in result.options)


def test_ac9_empty_when_nothing_fits() -> None:
    selection = reschedule_input(
        job=target_job(site=_PET_SITE),
        cleaners=(_NO_PETS_REGULAR, cleaner(2, no_pets=True)),
    )

    result = _suggest(selection)

    assert result.window == DateWindow(first=WED_9, last=FRI_18)
    assert result.options == ()


def test_ac9_same_input_same_result() -> None:
    cleaners = (cleaner(1), cleaner(2), cleaner(3, home=OTHER), cleaner(4, home=OFFICE))
    selection = reschedule_input(cleaners=cleaners, jobs_by_date=_busy_all_day(WED_9, FRI_11))
    reordered = reschedule_input(
        cleaners=tuple(reversed(cleaners)), jobs_by_date=_busy_all_day(WED_9, FRI_11)
    )

    first = _suggest(selection)

    assert len(first.options) == 3
    assert _suggest(selection) == first
    assert _suggest(reordered) == first
