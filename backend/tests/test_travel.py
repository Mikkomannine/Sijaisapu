"""Spec 002: travel time estimate (AC-1-AC-4)."""

import pytest

from app.domain.travel import DemoTravelEstimator, Point, haversine_km, minutes_for_distance
from app.seed.reference import AREAS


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
