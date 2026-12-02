"""Spec 002: travel time estimate (AC-1-AC-4)."""

from datetime import time

import pytest

from app.domain.candidates import rank_candidates
from app.domain.enums import AccessType
from app.domain.feasibility import plan_insertion
from app.domain.rules import DEFAULT_CONFIG
from app.domain.travel import DemoTravelEstimator, Point, haversine_km, minutes_for_distance
from app.seed.reference import AREAS
from tests.domain_builders import (
    HOME,
    OFFICE,
    OTHER,
    SITE,
    FixedTravelEstimator,
    cleaner,
    day_job,
    selection_input,
    site,
    target_job,
)


def _area_point(name: str) -> Point:
    area = AREAS[name]
    return Point(area.lat, area.lon)


@pytest.mark.parametrize(
    ("km", "expected"),
    [
        (0, 5),
        (1, 10),
        (10, 30),
        (20, 50),
        # Raw value is exactly 25 min; float error must not round it up to 30.
        (20 * 35 / 78, 25),
    ],
)
def test_ac1_minutes_for_distance(km: float, expected: int) -> None:
    assert minutes_for_distance(km) == expected


def test_ac1_haversine_one_degree_latitude() -> None:
    assert haversine_km(Point(60, 24), Point(61, 24)) == pytest.approx(111.195, abs=0.01)


@pytest.mark.parametrize(
    ("origin", "destination", "expected"),
    [
        ("Pitäjänmäki", "Leppävaara", 15),
        ("Lauttasaari", "Pitäjänmäki", 25),
        ("Munkkiniemi", "Pitäjänmäki", 15),
    ],
)
def test_ac1_demo_estimator_seed_areas(origin: str, destination: str, expected: int) -> None:
    estimator = DemoTravelEstimator()

    assert estimator.minutes(_area_point(origin), _area_point(destination)) == expected


def test_ac2_same_point_is_parking_only() -> None:
    point = _area_point("Kallio")

    assert DemoTravelEstimator().minutes(point, point) == 5


@pytest.mark.parametrize("from_previous_job", [False, True])
def test_ac3_key_office_route_goes_via_office(from_previous_job: bool) -> None:
    job = target_job(start_time=time(12, 0), site=site(access_type=AccessType.KEY_OFFICE))
    # Previous job 8.00-9.00 at OTHER, or no earlier job and the route starts from home.
    day = (day_job(1, location=OTHER, start_time=time(8, 0), duration_min=60),)
    origin = OTHER if from_previous_job else HOME
    estimator = FixedTravelEstimator(
        {(origin, OFFICE): 10, (OFFICE, SITE): 20, (origin, SITE): 15}, default=99
    )

    insertion = plan_insertion(
        job, cleaner(), day if from_previous_job else (), OFFICE, estimator, DEFAULT_CONFIG
    )

    assert insertion.origin == origin
    assert insertion.travel_min == 30
    assert insertion.direct_min == 15


def test_ac4_fixed_estimator_drives_result() -> None:
    selection = selection_input(job=target_job(start_time=time(8, 15)))

    (near,) = rank_candidates(selection, FixedTravelEstimator({(HOME, SITE): 10})).candidates
    (far,) = rank_candidates(selection, FixedTravelEstimator({(HOME, SITE): 30})).candidates

    assert (near.travel_min, near.start_time, near.lateness_min) == (10, time(8, 15), 0)
    assert (far.travel_min, far.start_time, far.lateness_min) == (30, time(8, 30), 15)
    # Travel points 20 -> 10 and punctuality 25 -> 21.25.
    assert (near.total, far.total) == (65, 51.25)
