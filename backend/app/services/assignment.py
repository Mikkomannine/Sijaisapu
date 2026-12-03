"""Substitute candidates and assignment of a job (spec 004, decision P-021)."""

import datetime as dt

from sqlalchemy.orm import Session

from app.domain.assignment import JobErrorCode, assignment_violation
from app.domain.enums import JobStatus, RecipientType
from app.domain.events import AuditAction
from app.domain.messages import VisitInfo, door_question_message
from app.domain.rules import DEFAULT_CONFIG, SelectionConfig
from app.domain.travel import TravelEstimator
from app.models import Cleaner, Customer, Job
from app.notifications.sender import NotificationSender, OutgoingMessage
from app.services.audit import add_event
from app.services.candidates import evaluate_job_candidates
from app.services.errors import JobError
from app.services.schedule import _job_views
from app.services.views import (
    CandidatesView,
    CandidateView,
    JobView,
    MessageDraft,
    SentMessages,
)


def _visit_info(job: Job, customer: Customer) -> VisitInfo:
    return VisitInfo(
        customer_name=customer.name,
        street_address=customer.street_address,
        postal_code=customer.postal_code,
        municipality=customer.municipality,
        area=customer.area,
        access_type=customer.access_type,
        pets=customer.pets,
        has_alarm=customer.has_alarm,
        instructions=customer.instructions,
        date=job.date,
        start_time=job.start_time,
        duration_min=job.duration_min,
        original_start_time=job.original_start_time,
        door_confirmed=job.door_confirmed_at is not None,
        original_date=job.original_date,
    )


def _job_not_found() -> JobError:
    return JobError(JobErrorCode.JOB_NOT_FOUND, "Keikkaa ei löydy.")


def _key_holder_name(session: Session, customer: Customer) -> str | None:
    if customer.key_holder_id is None:
        return None
    holder = session.get(Cleaner, customer.key_holder_id)
    return holder.name if holder is not None else None


def get_candidates(session: Session, job_id: int) -> CandidatesView:
    """Candidates of a job in any status (AC-1, AC-2). Never writes."""
    job = session.get(Job, job_id)
    if job is None:
        raise _job_not_found()
    customer = session.get(Customer, job.customer_id)
    assert customer is not None  # foreign key

    result = evaluate_job_candidates(session, job_id)
    visit = _visit_info(job, customer)
    candidates = tuple(
        CandidateView(
            cleaner_id=candidate.cleaner_id,
            name=candidate.name,
            total=candidate.total,
            factors=candidate.factors,
            start_time=candidate.start_time,
            lateness_min=candidate.lateness_min,
            travel_min=candidate.travel_min,
            door_confirmation_required=candidate.door_confirmation_required,
            key_available=candidate.key_available,
            door_question=(
                door_question_message(visit, candidate.name, candidate.start_time)
                if candidate.door_confirmation_required
                else None
            ),
        )
        for candidate in result.candidates
    )
    return CandidatesView(
        job=_job_views(session, Job.id == job_id)[0],
        key_holder_name=_key_holder_name(session, customer),
        candidates=candidates,
        excluded=result.excluded,
    )


def _check_target(session: Session, job_id: int, cleaner_id: int) -> tuple[Job, Customer, Cleaner]:
    """Checks shared by assignment and the door question, in a fixed order (AC-7, AC-8)."""
    job = session.get(Job, job_id)
    if job is None:
        raise _job_not_found()
    if job.status != JobStatus.NEEDS_ACTION:
        raise JobError(JobErrorCode.JOB_NOT_ACTIONABLE, "Keikka ei ole työjonossa. Päivitä näkymä.")
    cleaner = session.get(Cleaner, cleaner_id)
    if cleaner is None:
        raise JobError(JobErrorCode.CLEANER_NOT_FOUND, "Siivoojaa ei löydy.")
    if not cleaner.active:
        raise JobError(JobErrorCode.CLEANER_INACTIVE, f"Siivooja {cleaner.name} ei ole aktiivinen.")
    if cleaner.id == job.assigned_cleaner_id:
        raise JobError(
            JobErrorCode.CLEANER_ALREADY_ASSIGNED, f"{cleaner.name} on jo keikan tekijä."
        )
    customer = session.get(Customer, job.customer_id)
    assert customer is not None  # foreign key
    return job, customer, cleaner


def assign_substitute(
    session: Session,
    job_id: int,
    cleaner_id: int,
    *,
    door_confirmed: bool,
    now: dt.datetime,
    estimator: TravelEstimator | None = None,
    config: SelectionConfig = DEFAULT_CONFIG,
) -> JobView:
    """Confirms the substitute after checking the candidates again with the data of now.

    A rejection raises JobError before any change (AC-6-AC-12).
    """
    job, customer, cleaner = _check_target(session, job_id, cleaner_id)
    result = evaluate_job_candidates(session, job_id, estimator=estimator, config=config)
    candidate, violation = assignment_violation(
        result,
        cleaner.id,
        cleaner.name,
        door_confirmed=door_confirmed,
        key_holder_name=_key_holder_name(session, customer),
        door_threshold_min=config.door_confirmation_threshold_min,
    )
    if violation is not None:
        raise JobError(violation.code, violation.message)
    assert candidate is not None  # no violation means a candidate

    previous_id = job.assigned_cleaner_id
    previous = session.get(Cleaner, previous_id) if previous_id is not None else None
    planned = job.start_time
    # A confirmation that is not needed is not stored (AC-10).
    door_confirmed_at = now if candidate.door_confirmation_required and door_confirmed else None
    try:
        job.assigned_cleaner_id = cleaner.id
        job.status = JobStatus.REASSIGNED
        job.version += 1
        if candidate.start_time != planned:
            if job.original_start_time is None:
                job.original_start_time = planned
            job.start_time = candidate.start_time
        job.door_confirmed_at = door_confirmed_at
        job.messages_sent_at = None  # a new assignment needs new messages
        add_event(
            session,
            AuditAction.JOB_ASSIGNED,
            now=now,
            job_id=job.id,
            details={
                "cleaner_id": cleaner.id,
                "cleaner_name": cleaner.name,
                "previous_cleaner_id": previous_id,
                "previous_cleaner_name": previous.name if previous is not None else None,
                "original_cleaner_id": job.original_cleaner_id,
                "customer_name": customer.name,
                "area": customer.area,
                "date": job.date.isoformat(),
                "planned_start_time": planned.isoformat(),
                "start_time": candidate.start_time.isoformat(),
                "lateness_min": candidate.lateness_min,
                "door_confirmed": door_confirmed_at is not None,
                "door_confirmed_at": (
                    door_confirmed_at.isoformat() if door_confirmed_at is not None else None
                ),
            },
        )
        session.commit()
    except Exception:
        session.rollback()
        raise
    return _job_views(session, Job.id == job_id)[0]


def send_door_question(
    session: Session,
    job_id: int,
    cleaner_id: int,
    sender: NotificationSender,
    *,
    now: dt.datetime,
    estimator: TravelEstimator | None = None,
    config: SelectionConfig = DEFAULT_CONFIG,
) -> SentMessages:
    """Sends the P2 question to the customer. The job and its version stay as they are (AC-20).

    The question can be sent again and for other candidates; the confirmation does not need it.
    """
    job, customer, cleaner = _check_target(session, job_id, cleaner_id)
    result = evaluate_job_candidates(session, job_id, estimator=estimator, config=config)
    # Only availability matters here: the door question is the step before the confirmation.
    candidate, violation = assignment_violation(
        result,
        cleaner.id,
        cleaner.name,
        door_confirmed=True,
        key_holder_name=None,
        door_threshold_min=config.door_confirmation_threshold_min,
    )
    if violation is not None and violation.code == JobErrorCode.CANDIDATE_NOT_AVAILABLE:
        raise JobError(violation.code, violation.message)
    assert candidate is not None  # available means a candidate
    if not candidate.door_confirmation_required:
        raise JobError(
            JobErrorCode.DOOR_CONFIRMATION_NOT_REQUIRED,
            "Oven avauksen varmistusta ei tarvita tälle ehdokkaalle.",
        )

    draft = MessageDraft(
        recipient_type=RecipientType.CUSTOMER,
        recipient_id=customer.id,
        recipient_name=customer.name,
        # The same text as in the candidates (AC-1, AC-20).
        text=door_question_message(_visit_info(job, customer), cleaner.name, candidate.start_time),
    )
    try:
        sender.send(
            OutgoingMessage(
                job_id=job.id,
                recipient_type=draft.recipient_type,
                recipient_id=draft.recipient_id,
                text=draft.text,
            ),
            now=now,
        )
        add_event(
            session,
            AuditAction.DOOR_QUESTION_SENT,
            now=now,
            job_id=job.id,
            details={
                "cleaner_id": cleaner.id,
                "cleaner_name": cleaner.name,
                "customer_name": customer.name,
                "recipients": [
                    {
                        "type": draft.recipient_type,
                        "id": draft.recipient_id,
                        "name": draft.recipient_name,
                    }
                ],
            },
        )
        session.commit()
    except Exception:
        session.rollback()
        raise
    return SentMessages(sent_at=now, messages=(draft,))
