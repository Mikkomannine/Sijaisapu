"""Travel time estimate between two coordinates (spec 002 AC-1-AC-4, plan chapter 5.3).

Distance is the great-circle distance ("as the crow flies"). The logic asks travel times
through the TravelEstimator interface, so tests can replace the estimate with fixed values.
"""

import math
from dataclasses import dataclass
from typing import Protocol

EARTH_RADIUS_KM = 6371.0

ROAD_FACTOR = 1.3
SPEED_KMH = 35
PARKING_MIN = 5
STEP_MIN = 5


@dataclass(frozen=True)
class Point:
    lat: float
    lon: float


def haversine_km(a: Point, b: Point) -> float:
    lat1, lon1, lat2, lon2 = map(math.radians, (a.lat, a.lon, b.lat, b.lon))
    h = (
        math.sin((lat2 - lat1) / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    )
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(h))


def minutes_for_distance(
    km: float,
    *,
    road_factor: float = ROAD_FACTOR,
    speed_kmh: float = SPEED_KMH,
    parking_min: int = PARKING_MIN,
    step_min: int = STEP_MIN,
) -> int:
    """Driving time plus parking, rounded up to the next step."""
    raw = km * road_factor / speed_kmh * 60 + parking_min
    # Without rounding first, an exact 25.0 can come out as 25.000000000000004 and round to 30.
    return math.ceil(round(raw, 6) / step_min) * step_min


class TravelEstimator(Protocol):
    def minutes(self, origin: Point, destination: Point) -> int: ...


class DemoTravelEstimator:
    """Estimate from the distance alone; no external services (demo rules)."""

    def __init__(
        self,
        *,
        road_factor: float = ROAD_FACTOR,
        speed_kmh: float = SPEED_KMH,
        parking_min: int = PARKING_MIN,
        step_min: int = STEP_MIN,
    ) -> None:
        self.road_factor = road_factor
        self.speed_kmh = speed_kmh
        self.parking_min = parking_min
        self.step_min = step_min

    def minutes(self, origin: Point, destination: Point) -> int:
        return minutes_for_distance(
            haversine_km(origin, destination),
            road_factor=self.road_factor,
            speed_kmh=self.speed_kmh,
            parking_min=self.parking_min,
            step_min=self.step_min,
        )
