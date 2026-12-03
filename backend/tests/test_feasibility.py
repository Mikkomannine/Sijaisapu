"""Spec 002: candidate's day, insertion and exclusion rules (AC-5-AC-14, E1-E4)."""

from datetime import date, time

import pytest

from app.domain.candidates import rank_candidates
from app.domain.enums import AccessType, JobStatus
from app.domain.feasibility import candidate_day, exclusion_reasons, plan_insertion
from app.domain.rules import DEFAULT_CONFIG, SelectionConfig, is_absent_on
from app.domain.selection_models import (
    AbsencePeriod,
    CleanerInfo,
    DayJob,
    ExclusionCode,
    ExclusionReason,
    TargetJob,
)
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
    selection_input,
    site,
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

    # M-1: a rescheduled job (5, 13.00 like job 1) is busy as well.
    assert [job.job_id for job in day] == [2, 1, 5]


def test_rescheduled_job_is_busy() -> None:
    """Spec 005 M-1: a job moved to the cleaner reserves the time."""
    day_jobs = (
        day_job(1, assigned_cleaner_id=2, status=JobStatus.RESCHEDULED, start_time=time(12, 30)),
        day_job(TARGET_JOB_ID, assigned_cleaner_id=2, status=JobStatus.SCHEDULED),
    )

    day = candidate_day(day_jobs, 2, TARGET_JOB_ID)

    assert [(job.job_id, job.status) for job in day] == [(1, JobStatus.RESCHEDULED)]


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


def _reasons(
    job: TargetJob,
    *,
    candidate: CleanerInfo | None = None,
    day_jobs: tuple[DayJob, ...] = (),
    estimator: FixedTravelEstimator | None = None,
    config: SelectionConfig = DEFAULT_CONFIG,
) -> tuple[ExclusionReason, ...]:
    """Day, insertion and exclusion rules chained as rank_candidates will chain them."""
    candidate = candidate if candidate is not None else cleaner()
    day = candidate_day(day_jobs, candidate.id, job.id)
    estimator = estimator if estimator is not None else FixedTravelEstimator()
    insertion = plan_insertion(job, candidate, day, OFFICE, estimator, config)
    return exclusion_reasons(job, candidate, insertion, insertion.next, config)


def _codes(reasons: tuple[ExclusionReason, ...]) -> list[ExclusionCode]:
    return [reason.code for reason in reasons]


@pytest.mark.parametrize(
    ("next_start", "expected"),
    [
        (time(12, 20), []),  # ends 11.30 + 20 travel + 30 break = exactly 12.20
        (time(12, 19), [ExclusionCode.NEXT_JOB]),
    ],
)
def test_ac8_next_job_boundary(next_start: time, expected: list[ExclusionCode]) -> None:
    job = target_job(start_time=time(9, 0), duration_min=150)
    following = day_job(1, location=NEXT_SITE, start_time=next_start, duration_min=60)
    estimator = FixedTravelEstimator({(SITE, NEXT_SITE): 20})

    assert _codes(_reasons(job, day_jobs=(following,), estimator=estimator)) == expected


@pytest.mark.parametrize(
    ("duration", "expected"),
    [
        (150, []),  # 14.30 + 150 min = 17.00
        (151, [ExclusionCode.WORKDAY_END]),
    ],
)
def test_ac9_workday_end_boundary(duration: int, expected: list[ExclusionCode]) -> None:
    job = target_job(start_time=time(14, 30), duration_min=duration)

    assert _codes(_reasons(job)) == expected


@pytest.mark.parametrize(
    ("workday_start", "expected"),
    [
        (time(10, 50), []),  # 10.50 + 10 travel = 11.00, 120 min after 9.00
        (time(10, 51), [ExclusionCode.LATENESS]),
    ],
)
def test_ac10_lateness_limit_boundary(workday_start: time, expected: list[ExclusionCode]) -> None:
    job = target_job(start_time=time(9, 0), duration_min=60)

    assert _codes(_reasons(job, candidate=cleaner(workday_start=workday_start))) == expected


def test_ac10_limit_is_configurable() -> None:
    job = target_job(start_time=time(9, 0), duration_min=60)
    candidate = cleaner(workday_start=time(9, 50))  # 60 min late

    assert _codes(_reasons(job, candidate=candidate)) == []
    assert _codes(
        _reasons(job, candidate=candidate, config=SelectionConfig(max_lateness_min=59))
    ) == [ExclusionCode.LATENESS]


@pytest.mark.parametrize(
    ("other_duration", "expected"),
    [
        (240, []),  # 240 + 240 = 480; travel and breaks are not work time
        (241, [ExclusionCode.WORK_HOURS]),
    ],
)
def test_ac11_work_hours_limit_boundary(other_duration: int, expected: list[ExclusionCode]) -> None:
    # 8.10-12.10, then 10 min travel and 30 min break before the other job at 12.50.
    job = target_job(start_time=time(8, 10), duration_min=240)
    other = day_job(1, start_time=time(12, 50), duration_min=other_duration)

    assert _codes(_reasons(job, day_jobs=(other,))) == expected


@pytest.mark.parametrize("origin", ["home", "previous"])
@pytest.mark.parametrize(
    ("travel", "expected"),
    [
        (45, []),
        (46, [ExclusionCode.TRAVEL]),
    ],
)
def test_ac12_travel_limit_boundary(
    origin: str, travel: int, expected: list[ExclusionCode]
) -> None:
    if origin == "home":
        job, day_jobs = target_job(), ()
        estimator = FixedTravelEstimator({(HOME, SITE): travel})
    else:
        # Previous job 8.00-9.00 + 30 min break: on time for 12.00 whatever the travel.
        job = target_job(start_time=time(12, 0), duration_min=120)
        day_jobs = (day_job(1, location=OTHER, start_time=time(8, 0), duration_min=60),)
        estimator = FixedTravelEstimator({(OTHER, SITE): travel})

    assert _codes(_reasons(job, day_jobs=day_jobs, estimator=estimator)) == expected


def test_ac12_limit_applies_to_route_via_office() -> None:
    estimator = FixedTravelEstimator({(HOME, SITE): 20, (HOME, OFFICE): 25, (OFFICE, SITE): 25})
    via_office = target_job(site=site(access_type=AccessType.KEY_OFFICE))
    direct = target_job(site=site(access_type=AccessType.KEYBOX))

    assert _reasons(via_office, estimator=estimator) == (
        ExclusionReason(ExclusionCode.TRAVEL, "Siirtymä 50 min (enintään 45 min)"),
    )
    assert _reasons(direct, estimator=estimator) == ()


def test_ac12_limit_is_configurable() -> None:
    estimator = FixedTravelEstimator({(HOME, SITE): 40})

    assert _codes(_reasons(target_job(), estimator=estimator)) == []
    assert _codes(
        _reasons(target_job(), estimator=estimator, config=SelectionConfig(max_travel_min=30))
    ) == [ExclusionCode.TRAVEL]


@pytest.mark.parametrize(
    ("has_pets", "no_pets", "expected"),
    [
        (True, True, (ExclusionReason(ExclusionCode.PETS, "Ei lemmikkikohteisiin"),)),
        (False, True, ()),
        (True, False, ()),
    ],
)
def test_ac13_no_pets_cleaner_and_pet_home(
    has_pets: bool, no_pets: bool, expected: tuple[ExclusionReason, ...]
) -> None:
    job = target_job(site=site(has_pets=has_pets))

    assert _reasons(job, candidate=cleaner(no_pets=no_pets)) == expected


def _all_rules_broken() -> tuple[ExclusionReason, ...]:
    """A day that breaks every rule, with the numbers of the design's example texts.

    The previous job ends 13.35, + 30 min break + 55 min travel: starts 15.00 (+150 min) and
    ends 17.30. Work time 335 + 25 + 150 = 510 min. The jobs overlap; only the rules matter.
    """
    job = target_job(start_time=time(12, 30), duration_min=150, site=site(has_pets=True))
    previous = day_job(1, location=OTHER, start_time=time(8, 0), duration_min=335)
    following = day_job(2, location=NEXT_SITE, start_time=time(12, 30), duration_min=25)
    estimator = FixedTravelEstimator({(OTHER, SITE): 55})
    return _reasons(
        job,
        candidate=cleaner(no_pets=True),
        day_jobs=(previous, following),
        estimator=estimator,
    )


def test_ac14_all_broken_rules_listed_in_order() -> None:
    assert _codes(_all_rules_broken()) == [
        ExclusionCode.NEXT_JOB,
        ExclusionCode.WORKDAY_END,
        ExclusionCode.LATENESS,
        ExclusionCode.WORK_HOURS,
        ExclusionCode.TRAVEL,
        ExclusionCode.PETS,
    ]


def test_ac14_reason_texts() -> None:
    assert [reason.text for reason in _all_rules_broken()] == [
        "Ei ehdi seuraavalle keikalle klo 12.30",
        "Keikka päättyisi klo 17.30, työpäivä päättyy klo 17.00",
        "Myöhästyisi 150 min (enintään 120 min)",
        "Työaika olisi 8 h 30 min (enintään 8 h)",
        "Siirtymä 55 min (enintään 45 min)",
        "Ei lemmikkikohteisiin",
    ]


@pytest.mark.parametrize(
    ("previous_duration", "expected"),
    [
        # 8.00 + 190 = 11.10, + 30 break + 20 travel = 12.00: on time, and 14.00 + 20 travel
        # + 30 break reaches the next job at exactly 14.50.
        (190, []),
        # One minute later from the previous job makes the next job one minute too tight.
        (191, [ExclusionCode.NEXT_JOB]),
    ],
)
def test_e2_job_between_two_jobs_checks_both(
    previous_duration: int, expected: list[ExclusionCode]
) -> None:
    job = target_job(start_time=time(12, 0), duration_min=120)
    previous = day_job(1, location=OTHER, start_time=time(8, 0), duration_min=previous_duration)
    following = day_job(2, location=NEXT_SITE, start_time=time(14, 50), duration_min=60)
    estimator = FixedTravelEstimator({(OTHER, SITE): 20, (SITE, NEXT_SITE): 20})

    assert _codes(_reasons(job, day_jobs=(previous, following), estimator=estimator)) == expected


def test_ac5_absent_candidate_has_only_absent_reason() -> None:
    # Cleaner 2 would also break the travel and pet rules; cleaner 3 is absent another week.
    selection = selection_input(
        job=target_job(site=site(has_pets=True)),
        cleaners=(cleaner(2, no_pets=True), cleaner(3)),
        absences=(
            AbsencePeriod(cleaner_id=2, start_date=date(2026, 12, 8), end_date=date(2026, 12, 9)),
            AbsencePeriod(cleaner_id=3, start_date=date(2026, 12, 1), end_date=date(2026, 12, 4)),
        ),
    )
    estimator = FixedTravelEstimator(default=60)

    result = rank_candidates(selection, estimator)

    assert [(e.cleaner_id, e.reasons) for e in result.excluded] == [
        (2, (ExclusionReason(ExclusionCode.ABSENT, "Poissa"),)),
        (3, (ExclusionReason(ExclusionCode.TRAVEL, "Siirtymä 60 min (enintään 45 min)"),)),
    ]
    assert result.candidates == ()


def test_e1_no_other_jobs_uses_home_and_full_workload() -> None:
    # The other day job belongs to someone else, so candidate 2 starts from home.
    selection = selection_input(
        day_jobs=(day_job(1, assigned_cleaner_id=3, location=OTHER, start_time=time(8, 0)),),
    )
    estimator = FixedTravelEstimator({(HOME, SITE): 15, (OTHER, SITE): 40})

    (candidate,) = rank_candidates(selection, estimator).candidates

    assert (candidate.cleaner_id, candidate.travel_min) == (2, 15)
    assert (candidate.start_time, candidate.lateness_min) == (time(9, 0), 0)
    workload = candidate.factors[-1]
    assert (workload.points, workload.reason) == (10, "Ei muita keikkoja päivällä")


def test_e3_assigned_cleaner_not_listed() -> None:
    selection = selection_input(
        job=target_job(assigned_cleaner_id=1), cleaners=(cleaner(1), cleaner(2))
    )

    result = rank_candidates(selection, FixedTravelEstimator())

    assert [c.cleaner_id for c in result.candidates] == [2]
    assert result.excluded == ()


def test_e4_inactive_cleaner_not_listed() -> None:
    selection = selection_input(cleaners=(cleaner(2), cleaner(3, active=False)))

    result = rank_candidates(selection, FixedTravelEstimator())

    assert [c.cleaner_id for c in result.candidates] == [2]
    assert result.excluded == ()
