"""Builds the deterministic seed data (spec 001, decisions P-018 and P-032).

build_seed_data() is pure: it returns the same objects with the same explicit ids every time.
Every random value comes from its own stream, derived from SEED and a stable key (P-032):
the rotation patterns of a cleaner, the data of a customer and the substitute draws of a
customer's history. A scenario lock therefore changes only its own slot. Ids are still given
in order, so a removed customer shifts the ids of later ones; tests look rows up by name.

The schedule is built from a weekly template: every cleaner has two slots on every weekday,
morning (A) and afternoon (B). Each slot gets a four-week rotation pattern, which fixes the
customers of the slot and the weeks they are visited. Start times and durations stay within
the slot, so jobs of one cleaner never overlap.
"""

import random
from dataclasses import dataclass
from datetime import date, time, timedelta

from app.config import DEMO_DATE, PLAN_END_DATE
from app.domain.enums import AccessType, JobStatus
from app.models import Base, Cleaner, Customer, Job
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
PLAN_END = PLAN_END_DATE
# Monday of week 0. History weeks are 0-7, week 8 is the demo week and week 9 the next one.
WEEK_ZERO_MONDAY = date(2026, 10, 12)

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
# Share of history jobs offered to a substitute. Not all find a free one, so the realised
# share is lower; the target is 10-20 % (decision 2026-12-02).
SUBSTITUTE_PROBABILITY = 0.15


@dataclass(frozen=True)
class CustomerPlan:
    """When a customer is visited. Used to create the jobs."""

    customer: Customer
    stream_key: tuple[object, ...]
    cleaner_id: int
    weekday: int
    slot: str
    visits_per_month: int
    phase: int
    start_time: time
    duration_min: int


def _stream(*key: object) -> random.Random:
    """A random stream of its own. A str seed is hashed with SHA-512, so it is stable."""
    return random.Random(":".join(str(part) for part in (SEED, *key)))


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


def _assign_patterns() -> dict[scenario.SlotKey, str]:
    """Draws each slot's pattern from the cleaner's own stream, weighted by PATTERN_COUNTS.

    A locked slot draws too and the lock only replaces the result, so the draws of the other
    slots stay the same.
    """
    names, weights = list(PATTERN_COUNTS), list(PATTERN_COUNTS.values())
    patterns = {}
    for spec in CLEANERS:
        rng = _stream("cleaner", spec.name, "patterns")
        for day in WEEKDAYS:
            for slot in SLOTS:
                key = (spec.name, day, slot)
                drawn = rng.choices(names, weights)[0]
                patterns[key] = scenario.LOCKED_PATTERNS.get(key, drawn)
    return patterns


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


def _build_customer_plans() -> list[CustomerPlan]:
    patterns = _assign_patterns()
    cleaner_ids = {spec.name: i for i, spec in enumerate(CLEANERS, start=1)}
    scenario_by_slot = {
        c.slot: c for c in (*scenario.SCENARIO_CUSTOMERS, *scenario.SUPPORTING_CUSTOMERS)
    }
    plans: list[CustomerPlan] = []

    for slot_index, key in enumerate(_slot_keys()):
        cleaner_name, weekday, slot = key
        cleaner_id = cleaner_ids[cleaner_name]
        # Rotating shifts spread the empty weeks over the four-week cycle. The shift comes from
        # the slot's position, so it does not depend on the patterns of other slots.
        shift = slot_index % 4

        for index, (visits, base_phase) in enumerate(PATTERNS[patterns[key]]):
            customer_id = len(plans) + 1
            phase = (base_phase + shift) % (4 // visits)
            stream_key = ("customer", cleaner_name, weekday, slot, index)
            fixed = scenario_by_slot.get(key)
            if fixed is not None:
                customer = _scenario_customer(customer_id, cleaner_id, fixed)
                start_time, duration = fixed.start_time, fixed.duration_min
            else:
                rng = _stream(*stream_key)
                customer = _random_customer(
                    rng, customer_id, cleaner_id, CLEANERS[cleaner_id - 1], visits
                )
                start_time = rng.choice(SLOT_START_TIMES[slot])
                duration = rng.choice(SLOT_DURATIONS[slot])
            plans.append(
                CustomerPlan(
                    customer=customer,
                    stream_key=stream_key,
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


def _week_index(day: date) -> int:
    monday = day - timedelta(days=day.weekday())
    return (monday - WEEK_ZERO_MONDAY).days // 7


def _is_visit_week(plan: CustomerPlan, week: int) -> bool:
    if plan.visits_per_month == 4:
        return True
    return week % (4 // plan.visits_per_month) == plan.phase


def _workdays() -> list[date]:
    days = (HISTORY_START + timedelta(days=n) for n in range((PLAN_END - HISTORY_START).days + 1))
    return [day for day in days if day.weekday() < 5]


type _BusyKey = tuple[int, date, str]  # (cleaner id, date, slot)


def _planned_jobs(plans: list[CustomerPlan]) -> list[tuple[Job, CustomerPlan]]:
    """Jobs done by the regular cleaner, ordered by (day, regular cleaner, slot, customer)."""
    jobs = []
    for day in _workdays():
        week = _week_index(day)
        for plan in plans:
            if plan.weekday != day.weekday() or not _is_visit_week(plan, week):
                continue
            job = Job(
                customer_id=plan.customer.id,
                date=day,
                start_time=plan.start_time,
                duration_min=plan.duration_min,
                assigned_cleaner_id=plan.cleaner_id,
                original_cleaner_id=plan.cleaner_id,
                status=JobStatus.DONE if day < DEMO_DATE else JobStatus.SCHEDULED,
                door_confirmed_at=None,
                version=1,
            )
            jobs.append((job, plan))
    return jobs


def _reserve_sari_visits(jobs: list[tuple[Job, CustomerPlan]], busy: set[_BusyKey]) -> None:
    sari_id = _cleaner_id(scenario.SARI_NAME)
    for job, plan in jobs:
        if (
            plan.customer.name == scenario.LAUTTASAARI_CUSTOMER_NAME
            and job.status == JobStatus.DONE
            and _week_index(job.date) in scenario.SARI_LAUTTASAARI_WEEKS
        ):
            job.assigned_cleaner_id = sari_id
            busy.add((sari_id, job.date, plan.slot))


def _assign_substitutes(jobs: list[tuple[Job, CustomerPlan]], busy: set[_BusyKey]) -> None:
    """Gives some history jobs to another cleaner whose same slot is free that day.

    Each customer draws from a substitute stream of its own, so a change in the customer's
    data does not shift the draws.
    """
    streams: dict[tuple[object, ...], random.Random] = {}
    for job, plan in jobs:
        if job.status != JobStatus.DONE or plan.customer.name == scenario.LAUTTASAARI_CUSTOMER_NAME:
            continue
        rng = streams.get(plan.stream_key)
        if rng is None:
            rng = streams[plan.stream_key] = _stream(*plan.stream_key, "substitutes")
        if rng.random() >= SUBSTITUTE_PROBABILITY:
            continue
        candidates = [
            cleaner_id
            for cleaner_id, spec in enumerate(CLEANERS, start=1)
            if cleaner_id != plan.cleaner_id
            and (cleaner_id, job.date, plan.slot) not in busy
            and not (plan.customer.pets and spec.no_pets)
        ]
        if candidates:
            substitute = rng.choice(candidates)
            job.assigned_cleaner_id = substitute
            busy.add((substitute, job.date, plan.slot))


def _cleaner_id(name: str) -> int:
    return next(i for i, spec in enumerate(CLEANERS, start=1) if spec.name == name)


def _build_jobs(plans: list[CustomerPlan]) -> list[Job]:
    planned = _planned_jobs(plans)
    # A slot is busy if the cleaner already has a job in it that day.
    busy = {(plan.cleaner_id, job.date, plan.slot) for job, plan in planned}
    # Sari's visits are reserved before the random substitutes, so the draw cannot take them.
    _reserve_sari_visits(planned, busy)
    _assign_substitutes(planned, busy)

    jobs = [job for job, _ in planned]
    jobs.sort(key=lambda j: (j.date, j.assigned_cleaner_id, j.start_time, j.customer_id))
    for job_id, job in enumerate(jobs, start=1):
        job.id = job_id
    return jobs


def build_seed_data() -> list[Base]:
    """Cleaners, customers and jobs, each in id order."""
    cleaners = _build_cleaners()
    plans = _build_customer_plans()
    jobs = _build_jobs(plans)
    return [*cleaners, *(plan.customer for plan in plans), *jobs]
