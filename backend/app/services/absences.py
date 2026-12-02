"""Absence preview and recording (spec 003, decision P-021).

Preview and recording share plan_absence, so they return the same jobs and errors (AC-11).
"""

import datetime as dt

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import DEFAULT_ACTOR, DEMO_DATE
from app.domain.absences import (
    AFFECTED_STATUSES,
    AbsenceErrorCode,
    periods_overlap,
    validate_absence_dates,
)
from app.domain.enums import JobStatus
from app.domain.events import AuditAction
from app.domain.texts import format_date_fi, format_date_range_fi
from app.models import Absence, Cleaner, Job
from app.schemas.absences import AbsenceRequest
from app.services.audit import add_event
from app.services.schedule import _job_views
from app.services.views import AbsenceImpact, RecordedAbsence


class AbsenceError(Exception):
    """A broken absence rule. `message` is Finnish and shown to the user as is."""

    def __init__(self, code: AbsenceErrorCode, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def _date_error_message(code: AbsenceErrorCode, today: dt.date) -> str:
    match code:
        case AbsenceErrorCode.ABSENCE_END_REQUIRED:
            return "Loppupäivä puuttuu."
        case AbsenceErrorCode.ABSENCE_END_BEFORE_START:
            return "Loppupäivä on ennen alkupäivää."
        case AbsenceErrorCode.ABSENCE_START_IN_PAST:
            return f"Alkupäivä ei voi olla ennen demopäivää {format_date_fi(today)}."
        case _:
            raise ValueError(f"Not a date error: {code}")


def plan_absence(
    session: Session, request: AbsenceRequest, *, today: dt.date = DEMO_DATE
) -> AbsenceImpact:
    """Checks the request and lists the affected jobs. Never writes. Raises AbsenceError."""
    date_error = validate_absence_dates(request.start_date, request.end_date, today)
    if date_error is not None:
        raise AbsenceError(date_error, _date_error_message(date_error, today))
    assert request.end_date is not None  # checked above

    cleaner = session.get(Cleaner, request.cleaner_id)
    if cleaner is None:
        raise AbsenceError(AbsenceErrorCode.CLEANER_NOT_FOUND, "Siivoojaa ei löydy.")
    if not cleaner.active:
        raise AbsenceError(
            AbsenceErrorCode.CLEANER_INACTIVE, f"Siivooja {cleaner.name} ei ole aktiivinen."
        )

    existing = session.scalars(
        select(Absence).where(Absence.cleaner_id == cleaner.id).order_by(Absence.id)
    )
    for absence in existing:
        if periods_overlap(
            absence.start_date, absence.end_date, request.start_date, request.end_date
        ):
            period = format_date_range_fi(absence.start_date, absence.end_date)
            raise AbsenceError(
                AbsenceErrorCode.ABSENCE_OVERLAP,
                f"Siivoojalla {cleaner.name} on jo poissaolo {period}.",
            )

    affected = _job_views(
        session,
        Job.assigned_cleaner_id == cleaner.id,
        Job.date >= request.start_date,
        Job.date <= request.end_date,
        Job.status.in_(AFFECTED_STATUSES),
    )
    return AbsenceImpact(
        cleaner_id=cleaner.id,
        cleaner_name=cleaner.name,
        start_date=request.start_date,
        end_date=request.end_date,
        affected_jobs=tuple(affected),
    )


def record_absence(
    session: Session,
    request: AbsenceRequest,
    *,
    today: dt.date = DEMO_DATE,
    now: dt.datetime,
) -> RecordedAbsence:
    """Saves the absence and moves its jobs to NEEDS_ACTION in one transaction (AC-2, AC-4)."""
    impact = plan_absence(session, request, today=today)
    job_ids = [job.id for job in impact.affected_jobs]

    absence = Absence(
        cleaner_id=impact.cleaner_id,
        start_date=impact.start_date,
        end_date=impact.end_date,
        recorded_at=now,
        recorded_by=DEFAULT_ACTOR,
    )
    try:
        session.add(absence)
        for job in session.scalars(select(Job).where(Job.id.in_(job_ids))):
            # Assignee and original cleaner stay as they are (AC-4).
            job.status = JobStatus.NEEDS_ACTION
            job.version += 1
        # Only dates and counts, never a reason (P-009, spec 004 AC-22).
        add_event(
            session,
            AuditAction.ABSENCE_RECORDED,
            now=now,
            details={
                "cleaner_id": impact.cleaner_id,
                "cleaner_name": impact.cleaner_name,
                "start_date": impact.start_date.isoformat(),
                "end_date": impact.end_date.isoformat(),
                "affected_count": impact.affected_count,
                "job_ids": job_ids,
            },
        )
        session.commit()
    except Exception:
        session.rollback()
        raise

    return RecordedAbsence(
        cleaner_id=impact.cleaner_id,
        cleaner_name=impact.cleaner_name,
        start_date=impact.start_date,
        end_date=impact.end_date,
        affected_jobs=tuple(_job_views(session, Job.id.in_(job_ids))),
        absence=absence,
    )
