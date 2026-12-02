"""Substitute candidates for a job from the database (spec 002, decision P-021).

Reads the inputs of the pure domain logic and calls rank_candidates. Never writes.
"""

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.config import OFFICE_LAT, OFFICE_LON
from app.domain.candidates import rank_candidates
from app.domain.rules import DEFAULT_CONFIG, SelectionConfig
from app.domain.selection_models import (
    AbsencePeriod,
    CandidateResult,
    CleanerInfo,
    DayJob,
    PastVisit,
    SelectionInput,
    SiteInfo,
    TargetJob,
)
from app.domain.travel import DemoTravelEstimator, Point, TravelEstimator
from app.models import Absence, Cleaner, Customer, Job


def evaluate_job_candidates(
    session: Session,
    job_id: int,
    *,
    estimator: TravelEstimator | None = None,
    config: SelectionConfig = DEFAULT_CONFIG,
) -> CandidateResult:
    """Raises LookupError if the job does not exist."""
    job = session.get(Job, job_id)
    if job is None:
        raise LookupError(f"Job {job_id} not found")
    customer = session.get(Customer, job.customer_id)
    assert customer is not None  # foreign key

    target = TargetJob(
        id=job.id,
        date=job.date,
        start_time=job.start_time,
        duration_min=job.duration_min,
        assigned_cleaner_id=job.assigned_cleaner_id,
        site=SiteInfo(
            customer_id=customer.id,
            location=Point(customer.lat, customer.lon),
            access_type=customer.access_type,
            key_holder_id=customer.key_holder_id,
            has_pets=customer.pets is not None,
        ),
    )

    # The domain leaves out inactive cleaners itself.
    cleaners = tuple(
        CleanerInfo(
            id=c.id,
            name=c.name,
            home=Point(c.home_lat, c.home_lon),
            workday_start=c.workday_start,
            workday_end=c.workday_end,
            max_work_minutes=c.max_work_minutes,
            no_pets=c.no_pets,
            active=c.active,
        )
        for c in session.scalars(select(Cleaner).order_by(Cleaner.id))
    )

    day_rows = session.execute(
        select(Job, Customer.lat, Customer.lon)
        .join(Customer, Job.customer_id == Customer.id)
        .where(Job.date == job.date)
        .order_by(Job.id)
    )
    day_jobs = tuple(
        DayJob(
            job_id=day_job.id,
            assigned_cleaner_id=day_job.assigned_cleaner_id,
            status=day_job.status,
            location=Point(lat, lon),
            start_time=day_job.start_time,
            duration_min=day_job.duration_min,
        )
        for day_job, lat, lon in day_rows
    )

    # The domain limits the visits to the window and to done jobs.
    past_visits = tuple(
        PastVisit(cleaner_id=cleaner_id, date=visit_date, status=status)
        for cleaner_id, visit_date, status in session.execute(
            select(Job.assigned_cleaner_id, Job.date, Job.status)
            .where(Job.customer_id == job.customer_id, Job.date < job.date)
            .order_by(Job.date, Job.id)
        )
    )

    absences = tuple(
        AbsencePeriod(cleaner_id=a.cleaner_id, start_date=a.start_date, end_date=a.end_date)
        for a in session.scalars(
            select(Absence)
            .where(
                Absence.start_date <= job.date,
                or_(Absence.end_date.is_(None), Absence.end_date >= job.date),
            )
            .order_by(Absence.id)
        )
    )

    selection = SelectionInput(
        job=target,
        cleaners=cleaners,
        day_jobs=day_jobs,
        past_visits=past_visits,
        absences=absences,
        office=Point(OFFICE_LAT, OFFICE_LON),
    )
    return rank_candidates(
        selection, estimator if estimator is not None else DemoTravelEstimator(), config
    )
