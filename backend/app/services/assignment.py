"""Substitute candidates and assignment of a job (spec 004, decision P-021)."""

from sqlalchemy.orm import Session

from app.domain.assignment import JobErrorCode
from app.domain.messages import VisitInfo, door_question_message
from app.models import Cleaner, Customer, Job
from app.services.candidates import evaluate_job_candidates
from app.services.errors import JobError
from app.services.schedule import _job_views
from app.services.views import CandidatesView, CandidateView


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
        # The job gets original_start_time and door_confirmed_at in T6.
        original_start_time=None,
        door_confirmed=False,
    )


def _job_not_found() -> JobError:
    return JobError(JobErrorCode.JOB_NOT_FOUND, "Keikkaa ei löydy.")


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

    key_holder = (
        session.get(Cleaner, customer.key_holder_id) if customer.key_holder_id is not None else None
    )
    return CandidatesView(
        job=_job_views(session, Job.id == job_id)[0],
        key_holder_name=key_holder.name if key_holder is not None else None,
        candidates=candidates,
        excluded=result.excluded,
    )
