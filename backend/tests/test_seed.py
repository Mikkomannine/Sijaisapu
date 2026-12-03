"""Spec 001: data model and seed data."""

import re
from collections import defaultdict
from datetime import date, datetime, time, timedelta

import pytest
from sqlalchemy import inspect, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import DEMO_DATE
from app.db.session import make_engine, make_session_factory
from app.domain.enums import AccessType, JobStatus
from app.models import Absence, Base, Cleaner, Customer, Job
from app.seed import scenario
from app.seed.loader import recreate_schema, reset_demo_data
from app.seed.reference import AREAS, CLEANERS, MUNICIPALITIES
from tests.helpers import snapshot


@pytest.fixture
def schema_session(db_session: Session) -> Session:
    """A fresh in-memory database with all tables created and no rows."""
    Base.metadata.create_all(db_session.get_bind())
    return db_session


def test_ac4_absence_table_has_no_reason_field(schema_session: Session) -> None:
    columns = {c["name"]: c for c in inspect(schema_session.get_bind()).get_columns("absence")}

    assert set(columns) == {
        "id",
        "cleaner_id",
        "start_date",
        "end_date",
        "recorded_at",
        "recorded_by",
    }
    assert columns["end_date"]["nullable"] is True


def test_sqlite_foreign_keys_enabled(schema_session: Session) -> None:
    """P-019: a reference to a missing cleaner is rejected."""
    schema_session.add(
        Absence(
            cleaner_id=999,
            start_date=date(2026, 12, 8),
            end_date=None,
            recorded_at=datetime(2026, 12, 8, 7, 30),
            recorded_by="Työnjohtaja",
        )
    )

    with pytest.raises(IntegrityError):
        schema_session.commit()


def _fresh_seed_snapshot() -> dict[str, list[tuple]]:
    engine = make_engine("sqlite://")
    try:
        recreate_schema(engine)
        with make_session_factory(engine)() as session:
            reset_demo_data(session)
            return snapshot(session)
    finally:
        engine.dispose()


def test_ac3_seed_is_deterministic() -> None:
    first = _fresh_seed_snapshot()
    second = _fresh_seed_snapshot()

    assert first["cleaner"], "seed data must not be empty"
    assert first == second


def _cleaners(session: Session) -> list[Cleaner]:
    return list(session.scalars(select(Cleaner).order_by(Cleaner.id)))


def test_ac5_cleaners_are_twelve_with_initial_names(seeded_session: Session) -> None:
    cleaners = _cleaners(seeded_session)

    assert [c.id for c in cleaners] == list(range(1, 13))
    for cleaner in cleaners:
        assert re.fullmatch(r"[A-ZÅÄÖ][a-zåäö]+ [A-ZÅÄÖ]\.", cleaner.name), cleaner.name
    assert len({c.name for c in cleaners}) == 12


def test_ac5_cleaner_fields_are_filled(seeded_session: Session) -> None:
    cleaners = _cleaners(seeded_session)

    assert len(cleaners) == 12
    for cleaner in cleaners:
        assert cleaner.home_area
        # Capital region of Finland, roughly.
        assert 60.0 < cleaner.home_lat < 60.7
        assert 24.5 < cleaner.home_lon < 25.4
        assert cleaner.workday_start == time(8, 0)
        assert cleaner.workday_end == time(17, 0)
        assert cleaner.max_work_minutes == 480
        assert cleaner.active is True


def _customers(session: Session) -> list[Customer]:
    return list(session.scalars(select(Customer).order_by(Customer.id)))


def test_ac5_customers_cover_all_municipalities(seeded_session: Session) -> None:
    customers = _customers(seeded_session)

    assert 150 <= len(customers) <= 200
    assert [c.id for c in customers] == list(range(1, len(customers) + 1))
    assert {c.municipality for c in customers} == set(MUNICIPALITIES)


def test_ac5_customer_fields_are_filled(seeded_session: Session) -> None:
    service_areas = {i: spec.service_areas for i, spec in enumerate(CLEANERS, start=1)}
    scenario_names = {c.name for c in scenario.SCENARIO_CUSTOMERS}
    customers = _customers(seeded_session)

    assert customers
    for customer in customers:
        assert re.fullmatch(r"Koti [A-ZÅÄÖ][a-zåäö]+", customer.name), customer.name
        assert customer.street_address
        area = AREAS[customer.area]
        if customer.name not in scenario_names:
            # Scenario customers are placed by hand, e.g. Laura in Lauttasaari (AC-8).
            assert customer.area in service_areas[customer.regular_cleaner_id]
        assert (customer.municipality, customer.postal_code, customer.lat, customer.lon) == (
            area.municipality,
            area.postal_code,
            area.lat,
            area.lon,
        )
        assert customer.access_type in AccessType
        assert customer.visits_per_month in (1, 2, 4)


_VARIETY = {
    **{
        f"access_{t.name}": (lambda cs, _, t=t: any(c.access_type == t for c in cs))
        for t in AccessType
    },
    **{
        f"visits_{v}": (lambda cs, _, v=v: any(c.visits_per_month == v for c in cs))
        for v in (1, 2, 4)
    },
    "pets": lambda cs, _: any(c.pets for c in cs),
    "alarm": lambda cs, _: any(c.has_alarm for c in cs),
    "no_pets_cleaner": lambda _, cls: any(c.no_pets for c in cls),
}


@pytest.mark.parametrize("feature", list(_VARIETY))
def test_ac6_seed_has_variety(seeded_session: Session, feature: str) -> None:
    assert _VARIETY[feature](_customers(seeded_session), _cleaners(seeded_session))


def _by_name[M: (Cleaner, Customer)](session: Session, model: type[M], name: str) -> M:
    return session.scalars(select(model).where(model.name == name)).one()


@pytest.mark.parametrize(
    ("customer_name", "area", "municipality", "access_type"),
    [
        (scenario.LAUTTASAARI_CUSTOMER_NAME, "Lauttasaari", "Helsinki", AccessType.KEY_OFFICE),
        (scenario.LEPPAVAARA_CUSTOMER_NAME, "Leppävaara", "Espoo", AccessType.CUSTOMER_OPENS),
        (scenario.KERAVA_CUSTOMER_NAME, "Kerava", "Kerava", AccessType.KEY_WITH_CLEANER),
        (scenario.NURMIJARVI_CUSTOMER_NAME, "Rajamäki", "Nurmijärvi", AccessType.KEY_OFFICE),
    ],
)
def test_scenario_customers_have_fixed_attributes(
    seeded_session: Session,
    customer_name: str,
    area: str,
    municipality: str,
    access_type: AccessType,
) -> None:
    """AC-8, customer data of the scenario "Laura K. sairastuu"."""
    laura = _by_name(seeded_session, Cleaner, scenario.LAURA_NAME)
    customer = _by_name(seeded_session, Customer, customer_name)

    assert (customer.area, customer.municipality, customer.access_type) == (
        area,
        municipality,
        access_type,
    )
    assert customer.regular_cleaner_id == laura.id
    assert customer.visits_per_month == 4
    assert customer.pets is None
    expected_key_holder = laura.id if access_type == AccessType.KEY_WITH_CLEANER else None
    assert customer.key_holder_id == expected_key_holder


def _jobs(session: Session) -> list[Job]:
    return list(session.scalars(select(Job).order_by(Job.id)))


def _end(job: Job) -> time:
    start = datetime.combine(job.date, job.start_time)
    return (start + timedelta(minutes=job.duration_min)).time()


def test_ac7_jobs_only_on_weekdays(seeded_session: Session) -> None:
    jobs = _jobs(seeded_session)

    assert jobs
    assert all(job.date.weekday() < 5 for job in jobs)


def test_ac7_status_by_date(seeded_session: Session) -> None:
    jobs = _jobs(seeded_session)

    assert [j.id for j in jobs] == list(range(1, len(jobs) + 1))
    assert min(j.date for j in jobs) == date(2026, 10, 13)
    assert max(j.date for j in jobs) == date(2026, 12, 18)
    # Both sides of the demo day boundary: history ends Mon 7.12., the plan starts Tue 8.12.
    assert max(j.date for j in jobs if j.status == JobStatus.DONE) == date(2026, 12, 7)
    assert min(j.date for j in jobs if j.status == JobStatus.SCHEDULED) == DEMO_DATE
    for job in jobs:
        expected = JobStatus.DONE if job.date < DEMO_DATE else JobStatus.SCHEDULED
        assert job.status == expected, (job.id, job.date, job.status)


def test_ac7_no_overlap_and_within_workday(seeded_session: Session) -> None:
    cleaners = {c.id: c for c in _cleaners(seeded_session)}
    by_cleaner_day: dict[tuple[int | None, date], list[Job]] = defaultdict(list)
    for job in _jobs(seeded_session):
        by_cleaner_day[(job.assigned_cleaner_id, job.date)].append(job)

    assert by_cleaner_day
    for (cleaner_id, day), day_jobs in by_cleaner_day.items():
        assert cleaner_id is not None
        cleaner = cleaners[cleaner_id]
        day_jobs.sort(key=lambda j: j.start_time)
        for job in day_jobs:
            assert cleaner.workday_start <= job.start_time, (cleaner.name, day)
            assert _end(job) <= cleaner.workday_end, (cleaner.name, day)
        for earlier, later in zip(day_jobs, day_jobs[1:], strict=False):
            assert _end(earlier) <= later.start_time, (cleaner.name, day)


def test_ac7_scheduled_jobs_belong_to_regular_cleaner(seeded_session: Session) -> None:
    customers = {c.id: c for c in _customers(seeded_session)}
    scheduled = [j for j in _jobs(seeded_session) if j.status == JobStatus.SCHEDULED]

    assert scheduled
    for job in scheduled:
        regular = customers[job.customer_id].regular_cleaner_id
        assert job.assigned_cleaner_id == regular, job.id
        assert job.original_cleaner_id == regular, job.id


def test_ac7_no_pets_cleaner_never_in_pet_home(seeded_session: Session) -> None:
    no_pets = {c.id for c in _cleaners(seeded_session) if c.no_pets}
    pet_homes = {c.id: c for c in _customers(seeded_session) if c.pets}

    assert no_pets and pet_homes
    assert all(c.regular_cleaner_id not in no_pets for c in pet_homes.values())
    for job in _jobs(seeded_session):
        if job.customer_id in pet_homes:
            assert job.assigned_cleaner_id not in no_pets, job.id


def test_ac7_key_holder_is_regular_cleaner(seeded_session: Session) -> None:
    customers = _customers(seeded_session)

    assert any(c.access_type == AccessType.KEY_WITH_CLEANER for c in customers)
    for customer in customers:
        if customer.access_type == AccessType.KEY_WITH_CLEANER:
            assert customer.key_holder_id == customer.regular_cleaner_id, customer.id
        else:
            assert customer.key_holder_id is None, customer.id


def test_ac7_average_jobs_per_workday_in_plan_period(seeded_session: Session) -> None:
    plan_end = date(2026, 12, 18)
    workdays = [
        DEMO_DATE + timedelta(days=n)
        for n in range((plan_end - DEMO_DATE).days + 1)
        if (DEMO_DATE + timedelta(days=n)).weekday() < 5
    ]
    jobs = [j for j in _jobs(seeded_session) if DEMO_DATE <= j.date <= plan_end]

    average = len(jobs) / (len(_cleaners(seeded_session)) * len(workdays))

    assert len(workdays) == 9
    assert 1.5 <= average <= 2.5, average


def _laura(session: Session) -> Cleaner:
    return _by_name(session, Cleaner, scenario.LAURA_NAME)


def test_ac8_laura_has_exactly_four_scenario_jobs(seeded_session: Session) -> None:
    laura = _laura(seeded_session)
    customers = {c.id: c for c in _customers(seeded_session)}
    tuesday, wednesday = DEMO_DATE, DEMO_DATE + timedelta(days=1)
    jobs = [
        j
        for j in _jobs(seeded_session)
        if j.assigned_cleaner_id == laura.id and j.date in (tuesday, wednesday)
    ]

    actual = [
        (
            j.date,
            j.start_time,
            customers[j.customer_id].area,
            customers[j.customer_id].municipality,
            customers[j.customer_id].access_type,
        )
        for j in sorted(jobs, key=lambda j: (j.date, j.start_time))
    ]
    assert actual == [
        (tuesday, time(9, 0), "Lauttasaari", "Helsinki", AccessType.KEY_OFFICE),
        (tuesday, time(12, 30), "Leppävaara", "Espoo", AccessType.CUSTOMER_OPENS),
        (wednesday, time(9, 0), "Kerava", "Kerava", AccessType.KEY_WITH_CLEANER),
        (wednesday, time(13, 0), "Rajamäki", "Nurmijärvi", AccessType.KEY_OFFICE),
    ]
    for job in jobs:
        customer = customers[job.customer_id]
        assert customer.regular_cleaner_id == laura.id
        assert job.status == JobStatus.SCHEDULED
        if customer.access_type == AccessType.KEY_WITH_CLEANER:
            assert customer.key_holder_id == laura.id


def test_ac9_laura_has_jobs_after_wednesday_and_next_week(seeded_session: Session) -> None:
    laura = _laura(seeded_session)
    dates = {j.date for j in _jobs(seeded_session) if j.assigned_cleaner_id == laura.id}

    assert any(date(2026, 12, 10) <= d <= date(2026, 12, 11) for d in dates)
    assert any(date(2026, 12, 14) <= d <= date(2026, 12, 18) for d in dates)


def test_scenario_laura_free_on_thursday_and_friday_afternoons(seeded_session: Session) -> None:
    """Spec 005 AC-12: the Nurmijärvi job can be moved to Laura's return days."""
    laura = _laura(seeded_session)
    jobs = _jobs(seeded_session)
    laura_jobs = [
        j
        for j in jobs
        if j.original_cleaner_id == laura.id
        or (j.assigned_cleaner_id == laura.id and j.date >= DEMO_DATE)
    ]

    afternoons = [
        j for j in laura_jobs if j.date.weekday() in (3, 4) and j.start_time >= time(12, 0)
    ]
    assert afternoons == []
    # Spec 001 AC-9 still holds: the Thursday morning slot is weekly.
    dates = {j.date for j in laura_jobs if j.assigned_cleaner_id == laura.id}
    assert any(date(2026, 12, 10) <= d <= date(2026, 12, 11) for d in dates)
    assert any(date(2026, 12, 14) <= d <= date(2026, 12, 18) for d in dates)


def test_ac9_sari_visited_lauttasaari_exactly_three_times(seeded_session: Session) -> None:
    laura = _laura(seeded_session)
    sari = _by_name(seeded_session, Cleaner, scenario.SARI_NAME)
    lauttasaari = _by_name(seeded_session, Customer, scenario.LAUTTASAARI_CUSTOMER_NAME)
    history = [
        j
        for j in _jobs(seeded_session)
        if j.customer_id == lauttasaari.id and j.status == JobStatus.DONE
    ]

    sari_dates = [j.date for j in history if j.assigned_cleaner_id == sari.id]
    assert sari_dates == [date(2026, 10, 27), date(2026, 11, 10), date(2026, 11, 24)]
    assert all(j.assigned_cleaner_id in (laura.id, sari.id) for j in history)


def test_history_substitute_share_between_10_and_20_percent(seeded_session: Session) -> None:
    customers = {c.id: c for c in _customers(seeded_session)}
    jobs = _jobs(seeded_session)
    history = [j for j in jobs if j.status == JobStatus.DONE]

    for job in jobs:
        assert job.original_cleaner_id == customers[job.customer_id].regular_cleaner_id
    substituted = [j for j in history if j.assigned_cleaner_id != j.original_cleaner_id]
    share = len(substituted) / len(history)
    assert 0.10 <= share <= 0.20, share


# M-5: every random value comes from its own stream, so a lock changes only its own slot.

_LOCK_SLOT: scenario.SlotKey = ("Petra L.", 0, scenario.SLOT_A)  # Monday morning, not locked


def _customer_key(customer: Customer) -> tuple:
    """The customer's data without the id, which shifts when an earlier customer is removed."""
    return (
        customer.name,
        customer.street_address,
        customer.area,
        customer.access_type,
        customer.pets,
        customer.has_alarm,
        customer.instructions,
        customer.regular_cleaner_id,
        customer.key_holder_id,
        customer.visits_per_month,
    )


def _slot_of(job: Job, cleaner_names: dict[int, str]) -> scenario.SlotKey:
    slot = scenario.SLOT_A if job.start_time < time(12, 0) else scenario.SLOT_B
    return (cleaner_names[job.original_cleaner_id], job.date.weekday(), slot)


def _seed_rows() -> tuple[dict[tuple, scenario.SlotKey], list[tuple]]:
    """Customers with their slot, and jobs as (slot, row without ids)."""
    from app.seed.generator import build_seed_data

    rows = build_seed_data()
    cleaner_names = {r.id: r.name for r in rows if isinstance(r, Cleaner)}
    customers = {r.id: r for r in rows if isinstance(r, Customer)}
    jobs = [r for r in rows if isinstance(r, Job)]
    slots = {job.customer_id: _slot_of(job, cleaner_names) for job in jobs}
    customer_slots = {_customer_key(c): slots[c.id] for c in customers.values()}
    job_rows = [
        (
            slots[job.customer_id],
            _customer_key(customers[job.customer_id]),
            job.date,
            job.start_time,
            job.duration_min,
            job.assigned_cleaner_id,
            job.original_cleaner_id,
            job.status,
        )
        for job in jobs
    ]
    return customer_slots, job_rows


def test_lock_changes_only_its_slot(monkeypatch: pytest.MonkeyPatch) -> None:
    base_customers, base_jobs = _seed_rows()
    has_customers = _LOCK_SLOT in base_customers.values()
    locks = {**scenario.LOCKED_PATTERNS, _LOCK_SLOT: "____" if has_customers else "W"}
    monkeypatch.setattr(scenario, "LOCKED_PATTERNS", locks)
    locked_customers, locked_jobs = _seed_rows()

    def outside(customers: dict[tuple, scenario.SlotKey]) -> set[tuple]:
        return {key for key, slot in customers.items() if slot != _LOCK_SLOT}

    assert outside(base_customers) == outside(locked_customers)
    assert base_customers.keys() != locked_customers.keys()  # the lock had an effect

    def future(jobs: list[tuple]) -> set[tuple]:
        return {j for j in jobs if j[0] != _LOCK_SLOT and j[7] == JobStatus.SCHEDULED}

    assert future(base_jobs) == future(locked_jobs)

    def history(jobs: list[tuple]) -> set[tuple]:
        return {j for j in jobs if j[0] != _LOCK_SLOT and j[7] == JobStatus.DONE}

    # Only substitute draws on the same weekday and slot change: the free slot adds a candidate.
    changed = history(base_jobs) ^ history(locked_jobs)
    _, weekday, slot = _LOCK_SLOT
    visits: dict[tuple, list[tuple]] = defaultdict(list)
    for job in changed:
        assert (job[2].weekday(), job[0][2]) == (weekday, slot), job
        visits[(job[1], job[2])].append(job)
    for versions in visits.values():
        assert len(versions) == 2, versions  # the same visit, done by another cleaner
        assert any(assigned != original for *_, assigned, original, _ in versions), versions


def test_streams_are_stable() -> None:
    """A fixed value, so that a change of a stream key or of the draw order is noticed."""
    customers, jobs = _seed_rows()
    first = next(key for key, slot in customers.items() if slot == _LOCK_SLOT)
    start, duration = next((j[3], j[4]) for j in jobs if j[1] == first)

    assert (first[0], first[1], first[2], start, duration) == (
        "Koti Karjalainen",
        "Mäntypolku 34 A",
        "Matinkylä",
        time(9, 0),
        150,
    )
