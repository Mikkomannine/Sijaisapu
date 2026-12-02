"""Builds the deterministic seed data (spec 001, decision P-018).

build_seed_data() is pure: it returns the same objects with the same explicit ids every time.
"""

from datetime import date, time, timedelta

from app.config import DEMO_DATE
from app.models import Base, Cleaner
from app.seed.reference import AREAS, CLEANERS

# Seed of the single random.Random used for all randomness, in a fixed call order.
SEED = 20261208

# Visit history covers 8 weeks before the demo day; planned jobs run to the end of next week.
HISTORY_START = DEMO_DATE - timedelta(weeks=8)  # Tue 13.10.2026
PLAN_END = date(2026, 12, 18)

WORKDAY_START = time(8, 0)
WORKDAY_END = time(17, 0)
MAX_WORK_MINUTES = 480


def _build_cleaners() -> list[Cleaner]:
    cleaners = []
    for cleaner_id, spec in enumerate(CLEANERS, start=1):
        home = AREAS[spec.home_area]
        cleaners.append(
            Cleaner(
                id=cleaner_id,
                name=spec.name,
                home_area=home.name,
                home_lat=home.lat,
                home_lon=home.lon,
                workday_start=WORKDAY_START,
                workday_end=WORKDAY_END,
                max_work_minutes=MAX_WORK_MINUTES,
                no_pets=spec.no_pets,
                active=True,
            )
        )
    return cleaners


def build_seed_data() -> list[Base]:
    """Cleaners in id order. Customers and jobs are added in later tasks of spec 001."""
    return [*_build_cleaners()]
