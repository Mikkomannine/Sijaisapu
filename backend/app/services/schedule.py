"""Day view and work queue from the database (spec 003, decision P-021). Never writes."""

import datetime as dt
from collections import defaultdict
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.config import DEMO_DATE, PLAN_END_DATE
from app.domain.calendar import adjacent_workdays
from app.domain.enums import JobStatus
from app.models import Absence, Cleaner, Customer, Job
from app.services.views import DayCleanerView, DayView, JobView


def _end_time(day: dt.date, start: dt.time, duration_min: int) -> dt.time:
    # Jobs never cross midnight (spec 002).
    return (dt.datetime.combine(day, start) + dt.timedelta(minutes=duration_min)).time()


def _job_views(session: Session, *conditions: Any) -> list[JobView]:
    """Jobs matching the conditions with customer and assignee, by date, start time and id."""
    rows = session.execute(
        select(Job, Customer, Cleaner.name)
        .join(Customer, Job.customer_id == Customer.id)
        .outerjoin(Cleaner, Job.assigned_cleaner_id == Cleaner.id)
        .where(*conditions)
        .order_by(Job.date, Job.start_time, Job.id)
    )
    return [
        JobView(
            id=job.id,
            date=job.date,
            start_time=job.start_time,
            end_time=_end_time(job.date, job.start_time, job.duration_min),
            duration_min=job.duration_min,
            status=job.status,
            version=job.version,
            customer_id=customer.id,
            customer_name=customer.name,
            municipality=customer.municipality,
            area=customer.area,
            access_type=customer.access_type,
            assigned_cleaner_id=job.assigned_cleaner_id,
            assigned_cleaner_name=cleaner_name,
            original_cleaner_id=job.original_cleaner_id,
            original_start_time=job.original_start_time,
            door_confirmed_at=job.door_confirmed_at,
            messages_sent_at=job.messages_sent_at,
            original_date=job.original_date,
        )
        for job, customer, cleaner_name in rows
    ]


def get_day(session: Session, day: dt.date) -> DayView:
    """All active cleaners by name with their jobs of the day, in every status (AC-12, AC-13)."""
    cleaners = list(
        session.scalars(select(Cleaner).where(Cleaner.active).order_by(Cleaner.name, Cleaner.id))
    )
    cleaner_ids = [c.id for c in cleaners]

    jobs_by_cleaner: dict[int, list[JobView]] = defaultdict(list)
    for job in _job_views(session, Job.date == day, Job.assigned_cleaner_id.in_(cleaner_ids)):
        assert job.assigned_cleaner_id is not None  # filtered above
        jobs_by_cleaner[job.assigned_cleaner_id].append(job)

    # Same condition as in the candidate service of spec 002.
    absent_ids = set(
        session.scalars(
            select(Absence.cleaner_id).where(
                Absence.start_date <= day,
                or_(Absence.end_date.is_(None), Absence.end_date >= day),
            )
        )
    )

    previous_date, next_date = adjacent_workdays(day, DEMO_DATE, PLAN_END_DATE)
    return DayView(
        date=day,
        previous_date=previous_date,
        next_date=next_date,
        cleaners=tuple(
            DayCleanerView(
                id=c.id,
                name=c.name,
                workday_start=c.workday_start,
                workday_end=c.workday_end,
                absent=c.id in absent_ids,
                jobs=tuple(jobs_by_cleaner[c.id]),
            )
            for c in cleaners
        ),
    )


def get_queue(session: Session) -> list[JobView]:
    """Jobs in NEEDS_ACTION from every day, earliest first; ties by id (AC-16)."""
    return _job_views(session, Job.status == JobStatus.NEEDS_ACTION)
