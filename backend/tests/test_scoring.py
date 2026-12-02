"""Spec 002: scoring and reasons (AC-15-AC-19, AC-22, AC-23, E5)."""

from datetime import date, time, timedelta

import pytest

from app.domain.candidates import rank_candidates
from app.domain.enums import AccessType, JobStatus
from app.domain.feasibility import Insertion, plan_insertion
from app.domain.rules import (
    DEFAULT_CONFIG,
    count_recent_visits,
    door_confirmation_required,
    key_access,
)
from app.domain.scoring import score_factors
from app.domain.selection_models import (
    CleanerInfo,
    FactorKey,
    PastVisit,
    ScoreFactor,
    TargetJob,
)
from tests.domain_builders import (
    HOME,
    OFFICE,
    SITE,
    FixedTravelEstimator,
    cleaner,
    insertion,
    selection_input,
    site,
    target_job,
)

JOB_DAY = date(2026, 12, 8)
WINDOW_START = JOB_DAY - timedelta(weeks=12)  # Tue 15.9.2026, inside the window


def _factors(
    *,
    job: TargetJob | None = None,
    candidate: CleanerInfo | None = None,
    placed: Insertion | None = None,
    visits: int = 0,
) -> dict[FactorKey, ScoreFactor]:
    job = job if job is not None else target_job()
    candidate = candidate if candidate is not None else cleaner()
    placed = placed if placed is not None else insertion()
    key = key_access(job.site, candidate.id)
    factors = score_factors(job, candidate, placed, visits, key, DEFAULT_CONFIG)
    return {factor.key: factor for factor in factors}


def _points_and_reason(factor: ScoreFactor) -> tuple[float, str]:
    return factor.points, factor.reason


def test_ac15_factors_have_fixed_order_labels_and_maximums() -> None:
    factors = score_factors(
        target_job(), cleaner(), insertion(), 0, key_access(site(), 2), DEFAULT_CONFIG
    )

    assert [(f.key, f.label, f.max_points) for f in factors] == [
        (FactorKey.FAMILIARITY, "Tuttu kohde", 30),
        (FactorKey.TRAVEL, "Siirtymä", 25),
        (FactorKey.PUNCTUALITY, "Täsmällisyys", 25),
        (FactorKey.KEY, "Avain", 10),
        (FactorKey.WORKLOAD, "Kuormitus", 10),
    ]


@pytest.mark.parametrize(
    ("visits", "expected"),
    [
        (0, (0, "Ei aiempia käyntejä kohteessa")),
        (1, (10, "Käynyt kohteessa kerran")),
        (3, (30, "Käynyt kohteessa 3 kertaa")),
        (5, (30, "Käynyt kohteessa 5 kertaa")),
    ],
)
def test_ac15_familiarity_points(visits: int, expected: tuple[float, str]) -> None:
    factor = _factors(visits=visits)[FactorKey.FAMILIARITY]

    assert _points_and_reason(factor) == expected


@pytest.mark.parametrize(
    ("travel", "points"),
    [
        (0, 25),
        (12, 19),
        (50, 0),
        (60, 0),  # E5: never negative
    ],
)
def test_ac16_travel_points(travel: int, points: float) -> None:
    factor = _factors(placed=insertion(direct_min=travel))[FactorKey.TRAVEL]

    assert _points_and_reason(factor) == (points, f"Siirtymä {travel} min")


@pytest.mark.parametrize(
    ("lateness", "expected"),
    [
        (0, (25, "Alkaa ajallaan")),
        (45, (13.75, "Alkaa 45 min myöhässä (klo 13.15)")),
        (120, (0, "Alkaa 120 min myöhässä (klo 14.30)")),  # 25 - 30 is raised to 0
    ],
)
def test_ac17_punctuality_points_and_reason(lateness: int, expected: tuple[float, str]) -> None:
    planned = 12 * 60 + 30
    placed = insertion(start_min=planned + lateness, lateness_min=lateness)

    assert _points_and_reason(_factors(placed=placed)[FactorKey.PUNCTUALITY]) == expected


@pytest.mark.parametrize(
    ("access_type", "key_holder_id", "expected"),
    [
        (AccessType.CUSTOMER_OPENS, None, (10, "Asiakas avaa oven")),
        (AccessType.KEYBOX, None, (10, "Avainboksi kohteessa")),
        (AccessType.KEY_WITH_CLEANER, 2, (10, "Avain on ehdokkaalla")),
    ],
)
def test_ac18_key_points_by_access_type(
    access_type: AccessType, key_holder_id: int | None, expected: tuple[float, str]
) -> None:
    job = target_job(site=site(access_type=access_type, key_holder_id=key_holder_id))

    assert _points_and_reason(_factors(job=job)[FactorKey.KEY]) == expected


def test_ac18_key_office_reason_tells_extra_time() -> None:
    # AC-3 example: origin -> office 10 + office -> site 20 = 30, direct route 15.
    job = target_job(site=site(access_type=AccessType.KEY_OFFICE))
    estimator = FixedTravelEstimator({(HOME, OFFICE): 10, (OFFICE, SITE): 20, (HOME, SITE): 15})
    placed = plan_insertion(job, cleaner(), (), OFFICE, estimator, DEFAULT_CONFIG)

    factors = _factors(job=job, placed=placed)

    assert _points_and_reason(factors[FactorKey.KEY]) == (4, "Avain: nouto toimistolta +15 min")
    assert _points_and_reason(factors[FactorKey.TRAVEL]) == (10, "Siirtymä 30 min")


@pytest.mark.parametrize(
    ("booked", "expected"),
    [
        (0, (10, "Ei muita keikkoja päivällä")),
        (150, (6.88, "Päivällä jo 2 h 30 min keikkoja")),
        (480, (0, "Päivällä jo 8 h keikkoja")),
    ],
)
def test_ac19_workload_points(booked: int, expected: tuple[float, str]) -> None:
    factor = _factors(placed=insertion(booked_min=booked))[FactorKey.WORKLOAD]

    assert _points_and_reason(factor) == expected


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

    # The same flag on the candidate through rank_candidates. Travel is 10 min on every
    # route (also via the office), so a later workday start gives the lateness.
    ready = 9 * 60 - 10 + lateness_min
    selection = selection_input(
        job=target_job(start_time=time(9, 0), site=site(access_type=access_type, key_holder_id=2)),
        cleaners=(cleaner(2, workday_start=time(ready // 60, ready % 60)),),
    )
    estimator = FixedTravelEstimator({(HOME, SITE): 10, (HOME, OFFICE): 5, (OFFICE, SITE): 5})

    (candidate,) = rank_candidates(selection, estimator).candidates

    assert candidate.lateness_min == lateness_min
    assert candidate.door_confirmation_required is expected


@pytest.mark.parametrize(
    ("key_holder_id", "available", "expected"),
    [
        (1, False, (0, "Avain ei saatavilla")),  # the absent regular cleaner holds the key
        (3, False, (0, "Avain ei saatavilla")),  # holder is someone else, not absent
        (2, True, (10, "Avain on ehdokkaalla")),
    ],
)
def test_ac23_key_unavailable_when_holder_is_not_candidate(
    key_holder_id: int, available: bool, expected: tuple[float, str]
) -> None:
    selection = selection_input(
        job=target_job(
            site=site(access_type=AccessType.KEY_WITH_CLEANER, key_holder_id=key_holder_id)
        ),
    )

    result = rank_candidates(selection, FixedTravelEstimator())

    assert result.excluded == ()
    (candidate,) = result.candidates
    assert candidate.key_available is available
    key = {f.key: f for f in candidate.factors}[FactorKey.KEY]
    assert _points_and_reason(key) == expected
