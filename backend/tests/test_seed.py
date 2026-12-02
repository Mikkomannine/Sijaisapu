"""Spec 001: data model and seed data."""

import re
from datetime import date, datetime, time

import pytest
from sqlalchemy import inspect, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.session import make_engine, make_session_factory
from app.domain.enums import AccessType
from app.models import Absence, Base, Cleaner, Customer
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
