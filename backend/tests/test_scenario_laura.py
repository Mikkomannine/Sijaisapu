"""Spec 002: scenario "Laura K. sairastuu" against the seed data (AC-24-AC-27).

Laura is absent on Tue 8.12. and Wed 9.12.2026, and no substitute is confirmed unless a test
says otherwise. Jobs are looked up by customer name and day, never by id.
"""

from collections.abc import Iterator
from datetime import date, datetime, time

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import make_engine, make_session_factory
from app.domain.enums import JobStatus
from app.domain.selection_models import CandidateResult, FactorKey
from app.models import Absence, Cleaner, Customer, Job
from app.seed import scenario
from app.seed.loader import recreate_schema, reset_demo_data
from app.services.candidates import evaluate_job_candidates
from tests.helpers import snapshot

TUESDAY = date(2026, 12, 8)
WEDNESDAY = date(2026, 12, 9)


@pytest.fixture
def session() -> Iterator[Session]:
    """A fresh seeded in-memory database per test, with Laura absent on 8.-9.12."""
    engine = make_engine("sqlite://")
    recreate_schema(engine)
    db = make_session_factory(engine)()
    try:
        reset_demo_data(db)
        db.add(
            Absence(
                cleaner_id=_cleaner(db, scenario.LAURA_NAME).id,
                start_date=TUESDAY,
                end_date=WEDNESDAY,
                recorded_at=datetime(2026, 12, 8, 7, 30),
                recorded_by="Työnjohtaja",
            )
        )
        db.commit()
        yield db
    finally:
        db.close()
        engine.dispose()


def _cleaner(session: Session, name: str) -> Cleaner:
    return session.scalars(select(Cleaner).where(Cleaner.name == name)).one()


def _job(session: Session, customer_name: str, day: date) -> Job:
    return session.scalars(
        select(Job).join(Customer).where(Customer.name == customer_name, Job.date == day)
    ).one()


def _evaluate(session: Session, customer_name: str, day: date) -> CandidateResult:
    return evaluate_job_candidates(session, _job(session, customer_name, day).id)


def test_ac24_lauttasaari_best_is_sari(session: Session) -> None:
    before = snapshot(session)

    result = _evaluate(session, scenario.LAUTTASAARI_CUSTOMER_NAME, TUESDAY)

    best = result.candidates[0]
    assert best.name == scenario.SARI_NAME
    familiarity = {f.key: f for f in best.factors}[FactorKey.FAMILIARITY]
    assert familiarity.reason == "Käynyt kohteessa 3 kertaa"
    assert (best.start_time, best.lateness_min) == (time(9, 0), 0)
    # The service only reads.
    assert snapshot(session) == before


def _assert_leppavaara_best_starts_13_15(result: CandidateResult) -> None:
    best = result.candidates[0]
    assert (best.start_time, best.lateness_min) == (time(13, 15), 45)
    assert best.door_confirmation_required is True


def test_ac25_leppavaara_best_starts_13_15_with_door_confirmation(session: Session) -> None:
    result = _evaluate(session, scenario.LEPPAVAARA_CUSTOMER_NAME, TUESDAY)

    _assert_leppavaara_best_starts_13_15(result)


def test_ac25_same_after_sari_assigned_to_lauttasaari(session: Session) -> None:
    lauttasaari = _job(session, scenario.LAUTTASAARI_CUSTOMER_NAME, TUESDAY)
    lauttasaari.assigned_cleaner_id = _cleaner(session, scenario.SARI_NAME).id
    lauttasaari.status = JobStatus.REASSIGNED
    session.commit()

    result = _evaluate(session, scenario.LEPPAVAARA_CUSTOMER_NAME, TUESDAY)

    _assert_leppavaara_best_starts_13_15(result)


def test_ac26_kerava_candidates_have_no_key(session: Session) -> None:
    result = _evaluate(session, scenario.KERAVA_CUSTOMER_NAME, WEDNESDAY)

    assert result.candidates, "at least one suitable candidate (M-2)"
    assert all(candidate.key_available is False for candidate in result.candidates)


def test_ac27_nurmijarvi_has_no_candidates(session: Session) -> None:
    result = _evaluate(session, scenario.NURMIJARVI_CUSTOMER_NAME, WEDNESDAY)

    assert result.candidates == ()
    assert len(result.excluded) == 11  # everyone but Laura, the job's own cleaner
    assert all(exclusion.reasons for exclusion in result.excluded)


def test_missing_job_raises_lookup_error(session: Session) -> None:
    with pytest.raises(LookupError):
        evaluate_job_candidates(session, 999_999)
