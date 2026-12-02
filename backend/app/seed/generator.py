"""Builds the deterministic seed data (spec 001, decision P-018).

build_seed_data() is pure: it returns the same objects with the same explicit ids every time.
All randomness comes from one random.Random(SEED) in a fixed call order, so changing the
order of the calls changes the data.

The schedule is built from a weekly template: every cleaner has two slots on every weekday,
morning (A) and afternoon (B). Each slot gets a four-week rotation pattern, which fixes the
customers of the slot and the weeks they are visited. Start times and durations stay within
the slot, so jobs of one cleaner never overlap.
"""

import random
from dataclasses import dataclass
from datetime import date, time, timedelta

from app.config import DEMO_DATE
from app.domain.enums import AccessType
from app.models import Base, Cleaner, Customer
from app.seed import scenario
from app.seed.reference import (
    AREAS,
    CLEANERS,
    INSTRUCTIONS,
    PETS,
    STREET_NAMES,
    SURNAMES,
    CleanerSpec,
)

SEED = 20261208

# Visit history covers 8 weeks before the demo day; planned jobs run to the end of next week.
HISTORY_START = DEMO_DATE - timedelta(weeks=8)  # Tue 13.10.2026
PLAN_END = date(2026, 12, 18)

WORKDAY_START = time(8, 0)
WORKDAY_END = time(17, 0)
MAX_WORK_MINUTES = 480

WEEKDAYS = range(5)  # Monday-Friday as date.weekday()
SLOTS = (scenario.SLOT_A, scenario.SLOT_B)

# Allowed start times and durations per slot. The latest end is 11.30 for A and 16.00 for B.
SLOT_START_TIMES = {
    scenario.SLOT_A: (time(8, 30), time(9, 0)),
    scenario.SLOT_B: (time(12, 30), time(13, 0)),
}
SLOT_DURATIONS = {scenario.SLOT_A: (120, 150), scenario.SLOT_B: (120, 150, 180)}

# Rotation patterns: (visits per month, phase) for each customer of the slot. A customer visiting
# twice a month comes on weeks k % 2 == phase, once a month on weeks k % 4 == phase.
PATTERNS: dict[str, tuple[tuple[int, int], ...]] = {
    "W": ((4, 0),),
    "BB": ((2, 0), (2, 1)),
    "BMM": ((2, 0), (1, 1), (1, 3)),
    "BM_": ((2, 0), (1, 1)),
    "MM__": ((1, 0), (1, 1)),
    "____": (),
}
PATTERN_COUNTS = {"W": 50, "BB": 20, "BMM": 10, "BM_": 20, "MM__": 5, "____": 15}

ACCESS_TYPE_WEIGHTS = {  # (oletus)
    AccessType.CUSTOMER_OPENS: 30,
    AccessType.KEY_OFFICE: 35,
    AccessType.KEY_WITH_CLEANER: 15,
    AccessType.KEYBOX: 20,
}
PET_PROBABILITY = 0.25  # (oletus), only for cleaners without no_pets
ALARM_PROBABILITY = 0.15  # (oletus)
STAIRCASE_PROBABILITY = 0.3
INSTRUCTIONS_PROBABILITY = 0.5


@dataclass(frozen=True)
class CustomerPlan:
    """When a customer is visited. Used to create the jobs."""

    customer: Customer
    cleaner_id: int
    weekday: int
    slot: str
    visits_per_month: int
    phase: int
    start_time: time
    duration_min: int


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


def _slot_keys() -> list[scenario.SlotKey]:
    """All 120 slots in the order (cleaner, weekday, slot)."""
    return [(spec.name, day, slot) for spec in CLEANERS for day in WEEKDAYS for slot in SLOTS]


def _assign_patterns(rng: random.Random) -> dict[scenario.SlotKey, str]:
    pool = [name for name, count in PATTERN_COUNTS.items() for _ in range(count)]
    for locked in scenario.LOCKED_PATTERNS.values():
        pool.remove(locked)
    rng.shuffle(pool)
    free_slots = [key for key in _slot_keys() if key not in scenario.LOCKED_PATTERNS]
    assert len(pool) == len(free_slots)
    return {**scenario.LOCKED_PATTERNS, **dict(zip(free_slots, pool, strict=True))}


def _scenario_customer(
    customer_id: int, cleaner_id: int, spec: scenario.ScenarioCustomer
) -> Customer:
    area = AREAS[spec.area]
    return Customer(
        id=customer_id,
        name=spec.name,
        street_address=spec.street_address,
        postal_code=area.postal_code,
        area=area.name,
        municipality=area.municipality,
        lat=area.lat,
        lon=area.lon,
        access_type=spec.access_type,
        key_holder_id=cleaner_id if spec.access_type == AccessType.KEY_WITH_CLEANER else None,
        pets=None,
        has_alarm=False,
        instructions=spec.instructions,
        regular_cleaner_id=cleaner_id,
        visits_per_month=4,
    )


def _random_customer(
    rng: random.Random, customer_id: int, cleaner_id: int, cleaner: CleanerSpec, visits: int
) -> Customer:
    area = AREAS[rng.choice(cleaner.service_areas)]
    surname = rng.choice(SURNAMES)
    street_address = f"{rng.choice(STREET_NAMES)} {rng.randint(1, 60)}"
    if rng.random() < STAIRCASE_PROBABILITY:
        street_address += f" {rng.choice('ABC')}"
    access_type = rng.choices(list(ACCESS_TYPE_WEIGHTS), list(ACCESS_TYPE_WEIGHTS.values()))[0]
    pets = None
    if not cleaner.no_pets and rng.random() < PET_PROBABILITY:
        pets = rng.choice(PETS)
    has_alarm = rng.random() < ALARM_PROBABILITY
    instructions = rng.choice(INSTRUCTIONS) if rng.random() < INSTRUCTIONS_PROBABILITY else ""
    return Customer(
        id=customer_id,
        name=f"Koti {surname}",
        street_address=street_address,
        postal_code=area.postal_code,
        area=area.name,
        municipality=area.municipality,
        lat=area.lat,
        lon=area.lon,
        access_type=access_type,
        key_holder_id=cleaner_id if access_type == AccessType.KEY_WITH_CLEANER else None,
        pets=pets,
        has_alarm=has_alarm,
        instructions=instructions,
        regular_cleaner_id=cleaner_id,
        visits_per_month=visits,
    )


def _build_customer_plans(rng: random.Random) -> list[CustomerPlan]:
    patterns = _assign_patterns(rng)
    cleaner_ids = {spec.name: i for i, spec in enumerate(CLEANERS, start=1)}
    scenario_by_slot = {c.slot: c for c in scenario.SCENARIO_CUSTOMERS}
    occurrences = dict.fromkeys(PATTERNS, 0)
    plans: list[CustomerPlan] = []

    for key in _slot_keys():
        cleaner_name, weekday, slot = key
        cleaner_id = cleaner_ids[cleaner_name]
        pattern = patterns[key]
        # Rotating shifts spread the empty weeks evenly over the four-week cycle.
        shift = occurrences[pattern] % 4
        occurrences[pattern] += 1

        for visits, base_phase in PATTERNS[pattern]:
            customer_id = len(plans) + 1
            phase = (base_phase + shift) % (4 // visits)
            fixed = scenario_by_slot.get(key)
            if fixed is not None:
                customer = _scenario_customer(customer_id, cleaner_id, fixed)
                start_time, duration = fixed.start_time, fixed.duration_min
            else:
                customer = _random_customer(
                    rng, customer_id, cleaner_id, CLEANERS[cleaner_id - 1], visits
                )
                start_time = rng.choice(SLOT_START_TIMES[slot])
                duration = rng.choice(SLOT_DURATIONS[slot])
            plans.append(
                CustomerPlan(
                    customer=customer,
                    cleaner_id=cleaner_id,
                    weekday=weekday,
                    slot=slot,
                    visits_per_month=visits,
                    phase=phase,
                    start_time=start_time,
                    duration_min=duration,
                )
            )
    return plans


def build_seed_data() -> list[Base]:
    """Cleaners and customers in id order. Jobs are added in later tasks of spec 001."""
    rng = random.Random(SEED)
    cleaners = _build_cleaners()
    plans = _build_customer_plans(rng)
    return [*cleaners, *(plan.customer for plan in plans)]
