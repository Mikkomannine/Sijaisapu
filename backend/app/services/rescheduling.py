"""Rescheduling a job that has no substitute, from the database (spec 005, P-021).

Reads the inputs of the pure domain logic and calls suggest_reschedule.
"""

import datetime as dt
from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import DEMO_DATE, OFFICE_LAT, OFFICE_LON, PLAN_END_DATE
from app.domain.assignment import JobErrorCode
from app.domain.enums import JobStatus
from app.domain.events import AuditAction
from app.domain.rescheduling import RescheduleInput, RescheduleResult, suggest_reschedule
from app.domain.rules import DEFAULT_CONFIG, SelectionConfig
from app.domain.selection_models import (
    AbsencePeriod,
    CleanerInfo,
    DayJob,
    PastVisit,
    SiteInfo,
    TargetJob,
)
from app.domain.travel import DemoTravelEstimator, Point, TravelEstimator
from app.models import Absence, Cleaner, Customer, Job
from app.services.assignment import _job_not_found
from app.services.audit import add_event
from app.services.errors import JobError
from app.services.schedule import _end_time, _job_views
from app.services.views import JobView, RescheduleOptionsView, RescheduleOptionView

# A cancelled or done job is not the customer's next visit (AC-1).
_NOT_NEXT_VISIT = (JobStatus.CANCELLED_COMPANY, JobStatus.DONE)


def evaluate_reschedule_options(
    session: Session,
    job_id: int,
    *,
    estimator: TravelEstimator | None = None,
    config: SelectionConfig = DEFAULT_CONFIG,
) -> RescheduleResult:
    """Raises LookupError if the job does not exist. Never writes."""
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

    # Every job of the days after the job, grouped by day.
    jobs_by_date: dict[dt.date, list[DayJob]] = defaultdict(list)
    for day_job, lat, lon in session.execute(
        select(Job, Customer.lat, Customer.lon)
        .join(Customer, Job.customer_id == Customer.id)
        .where(Job.date > job.date, Job.date <= PLAN_END_DATE)
        .order_by(Job.date, Job.id)
    ):
        jobs_by_date[day_job.date].append(
            DayJob(
                job_id=day_job.id,
                assigned_cleaner_id=day_job.assigned_cleaner_id,
                status=day_job.status,
                location=Point(lat, lon),
                start_time=day_job.start_time,
                duration_min=day_job.duration_min,
            )
        )

    # The domain counts only done visits before the day it tries.
    past_visits = tuple(
        PastVisit(cleaner_id=cleaner_id, date=visit_date, status=status)
        for cleaner_id, visit_date, status in session.execute(
            select(Job.assigned_cleaner_id, Job.date, Job.status)
            .where(Job.customer_id == customer.id, Job.id != job.id)
            .order_by(Job.date, Job.id)
        )
    )

    absences = tuple(
        AbsencePeriod(cleaner_id=a.cleaner_id, start_date=a.start_date, end_date=a.end_date)
        for a in session.scalars(select(Absence).order_by(Absence.id))
    )

    next_visit_date = session.scalars(
        select(Job.date)
        .where(
            Job.customer_id == customer.id,
            Job.date > job.date,
            Job.id != job.id,
            Job.status.not_in(_NOT_NEXT_VISIT),
        )
        .order_by(Job.date)
        .limit(1)
    ).first()

    selection = RescheduleInput(
        job=target,
        preferred_start=job.original_start_time or job.start_time,
        regular_cleaner_id=customer.regular_cleaner_id,
        cleaners=cleaners,
        jobs_by_date={day: tuple(jobs) for day, jobs in jobs_by_date.items()},
        past_visits=past_visits,
        absences=absences,
        next_visit_date=next_visit_date,
        today=DEMO_DATE,
        data_end=PLAN_END_DATE,
        office=Point(OFFICE_LAT, OFFICE_LON),
    )
    return suggest_reschedule(
        selection, estimator if estimator is not None else DemoTravelEstimator(), config
    )


def get_reschedule_options(session: Session, job_id: int) -> RescheduleOptionsView:
    """Options of a job in any status (AC-10, AC-11). Never writes."""
    try:
        result = evaluate_reschedule_options(session, job_id)
    except LookupError:
        raise _job_not_found() from None
    job = _job_views(session, Job.id == job_id)[0]
    options = tuple(
        RescheduleOptionView(
            date=option.date,
            start_time=option.start_time,
            end_time=_end_time(option.date, option.start_time, job.duration_min),
            cleaner_id=option.cleaner_id,
            cleaner_name=option.cleaner_name,
            is_regular_cleaner=option.is_regular,
            travel_min=option.travel_min,
            reason=option.reason,
        )
        for option in result.options
    )
    return RescheduleOptionsView(job=job, window=result.window, options=options)


def _check_actionable(session: Session, job_id: int) -> Job:
    """The job exists and is in the queue (AC-16, AC-19)."""
    job = session.get(Job, job_id)
    if job is None:
        raise _job_not_found()
    if job.status != JobStatus.NEEDS_ACTION:
        raise JobError(JobErrorCode.JOB_NOT_ACTIONABLE, "Keikka ei ole työjonossa. Päivitä näkymä.")
    return job


def reschedule_job(
    session: Session,
    job_id: int,
    day: dt.date,
    start_time: dt.time,
    cleaner_id: int,
    *,
    now: dt.datetime,
    estimator: TravelEstimator | None = None,
    config: SelectionConfig = DEFAULT_CONFIG,
) -> JobView:
    """Moves the job to one of the options, checked again with the data of now.

    A rejection raises JobError before any change (AC-14-AC-17, AC-20).
    """
    job = _check_actionable(session, job_id)
    result = evaluate_reschedule_options(session, job_id, estimator=estimator, config=config)
    option = next(
        (
            o
            for o in result.options
            if (o.date, o.start_time, o.cleaner_id) == (day, start_time, cleaner_id)
        ),
        None,
    )
    if option is None:
        raise JobError(
            JobErrorCode.RESCHEDULE_OPTION_NOT_AVAILABLE,
            "Valittu siirtoaika ei ole enää saatavilla. "
            "Valitse uusi aika päivitetyistä ehdotuksista.",
        )
    customer = session.get(Customer, job.customer_id)
    assert customer is not None  # foreign key

    previous_id = job.assigned_cleaner_id
    previous = session.get(Cleaner, previous_id) if previous_id is not None else None
    previous_date, previous_start = job.date, job.start_time
    try:
        if job.original_date is None:
            job.original_date = previous_date
        if option.start_time != previous_start and job.original_start_time is None:
            job.original_start_time = previous_start
        job.date = option.date
        job.start_time = option.start_time
        job.assigned_cleaner_id = option.cleaner_id
        job.status = JobStatus.RESCHEDULED
        job.version += 1
        job.door_confirmed_at = None  # a confirmation was for the old time
        job.messages_sent_at = None  # the new situation needs new messages (AC-25)
        add_event(
            session,
            AuditAction.JOB_RESCHEDULED,
            now=now,
            job_id=job.id,
            details={
                "customer_name": customer.name,
                "area": customer.area,
                "previous_date": previous_date.isoformat(),
                "previous_start_time": previous_start.isoformat(),
                "date": option.date.isoformat(),
                "start_time": option.start_time.isoformat(),
                "cleaner_id": option.cleaner_id,
                "cleaner_name": option.cleaner_name,
                "is_regular_cleaner": option.is_regular,
                "previous_cleaner_id": previous_id,
                "previous_cleaner_name": previous.name if previous is not None else None,
                "original_cleaner_id": job.original_cleaner_id,
            },
        )
        session.commit()
    except Exception:
        session.rollback()
        raise
    return _job_views(session, Job.id == job_id)[0]


def cancel_job(session: Session, job_id: int, *, now: dt.datetime) -> JobView:
    """Cancels the job for the company's reason, without a charge.

    The date, time and cleaners stay; a rejection raises JobError before any change
    (AC-18-AC-20).
    """
    job = _check_actionable(session, job_id)
    customer = session.get(Customer, job.customer_id)
    assert customer is not None  # foreign key
    cleaner = (
        session.get(Cleaner, job.assigned_cleaner_id)
        if job.assigned_cleaner_id is not None
        else None
    )
    try:
        job.status = JobStatus.CANCELLED_COMPANY
        job.version += 1
        job.messages_sent_at = None  # the cancellation needs its own message (AC-25)
        add_event(
            session,
            AuditAction.JOB_CANCELLED,
            now=now,
            job_id=job.id,
            details={
                "customer_name": customer.name,
                "area": customer.area,
                "date": job.date.isoformat(),
                "start_time": job.start_time.isoformat(),
                "cleaner_id": job.assigned_cleaner_id,
                "cleaner_name": cleaner.name if cleaner is not None else None,
                "charged": False,
            },
        )
        session.commit()
    except Exception:
        session.rollback()
        raise
    return _job_views(session, Job.id == job_id)[0]
