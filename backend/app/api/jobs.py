import datetime as dt
from typing import Annotated, Any

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.domain.assignment import JobErrorCode
from app.notifications.sender import DemoOutbox, NotificationSender
from app.schemas.assignment import AssignRequest, DoorQuestionRequest
from app.schemas.candidates import CandidatesResponse
from app.schemas.common import JobErrorResponse
from app.schemas.jobs import JobDetail
from app.schemas.messages import JobMessagesResponse, MessagesSentResponse
from app.schemas.rescheduling import (
    DateWindowOut,
    RescheduleOptionOut,
    RescheduleOptionsResponse,
    RescheduleRequest,
)
from app.services.assignment import assign_substitute, get_candidates, send_door_question
from app.services.errors import JobError
from app.services.messages import get_job_messages, send_job_messages
from app.services.rescheduling import cancel_job, get_reschedule_options, reschedule_job

router = APIRouter(prefix="/jobs", tags=["jobs"])

# A clash with the current state is a conflict, a request that breaks a rule is invalid (P-024).
_STATUS_BY_CODE: dict[JobErrorCode, int] = {
    JobErrorCode.JOB_NOT_FOUND: 404,
    JobErrorCode.JOB_NOT_ACTIONABLE: 409,
    JobErrorCode.CLEANER_NOT_FOUND: 422,
    JobErrorCode.CLEANER_INACTIVE: 422,
    JobErrorCode.CLEANER_ALREADY_ASSIGNED: 422,
    JobErrorCode.CANDIDATE_NOT_AVAILABLE: 409,
    JobErrorCode.KEY_NOT_AVAILABLE: 422,
    JobErrorCode.DOOR_CONFIRMATION_REQUIRED: 422,
    JobErrorCode.DOOR_CONFIRMATION_NOT_REQUIRED: 422,
    JobErrorCode.JOB_HAS_NO_MESSAGES: 409,
    JobErrorCode.MESSAGES_ALREADY_SENT: 409,
    # The request names an option that is not one now (spec 005 AC-15, P-024).
    JobErrorCode.RESCHEDULE_OPTION_NOT_AVAILABLE: 409,
}


def _error_response(error: JobError) -> JSONResponse:
    body = JobErrorResponse(code=error.code, detail=error.message)
    return JSONResponse(
        status_code=_STATUS_BY_CODE[error.code], content=body.model_dump(mode="json")
    )


_NOT_FOUND: dict[int | str, dict[str, Any]] = {
    404: {"model": JobErrorResponse, "description": "JOB_NOT_FOUND"},
}


@router.get(
    "/{job_id}/candidates",
    response_model=CandidatesResponse,
    responses=_NOT_FOUND,
)
def read_candidates(
    job_id: int, db: Annotated[Session, Depends(get_db)]
) -> CandidatesResponse | JSONResponse:
    """Suitable candidates in order with reasons, and the excluded with their reasons.

    Works for a job in any status and writes nothing (AC-1, AC-2).
    """
    try:
        view = get_candidates(db, job_id)
    except JobError as error:
        return _error_response(error)
    return CandidatesResponse.model_validate(view)


def _utc_now() -> dt.datetime:
    return dt.datetime.now(dt.UTC).replace(tzinfo=None)


_ASSIGN_ERRORS: dict[int | str, dict[str, Any]] = {
    **_NOT_FOUND,
    409: {
        "model": JobErrorResponse,
        "description": "JOB_NOT_ACTIONABLE or CANDIDATE_NOT_AVAILABLE",
    },
    422: {
        "model": JobErrorResponse,
        "description": (
            "CLEANER_NOT_FOUND, CLEANER_INACTIVE, CLEANER_ALREADY_ASSIGNED, KEY_NOT_AVAILABLE "
            "or DOOR_CONFIRMATION_REQUIRED. A malformed request (wrong type, unknown field) "
            "gets FastAPI's validation error with a list detail instead."
        ),
    },
}


@router.post("/{job_id}/assign", response_model=JobDetail, responses=_ASSIGN_ERRORS)
def assign_job(
    job_id: int, request: AssignRequest, db: Annotated[Session, Depends(get_db)]
) -> JobDetail | JSONResponse:
    """Confirms the substitute. The candidates are checked again with the data of now.

    A late start moves the job's start time; a rejection changes nothing (AC-4-AC-12).
    """
    try:
        job = assign_substitute(
            db, job_id, request.cleaner_id, door_confirmed=request.door_confirmed, now=_utc_now()
        )
    except JobError as error:
        return _error_response(error)
    return JobDetail.model_validate(job)


def get_notification_sender(db: Annotated[Session, Depends(get_db)]) -> NotificationSender:
    """The demo sender writes to the message log in the request's session (P-025)."""
    return DemoOutbox(db)


_MESSAGES_ERRORS: dict[int | str, dict[str, Any]] = {
    **_NOT_FOUND,
    409: {
        "model": JobErrorResponse,
        "description": "JOB_HAS_NO_MESSAGES (not REASSIGNED, RESCHEDULED or CANCELLED_COMPANY)",
    },
}


@router.get("/{job_id}/messages", response_model=JobMessagesResponse, responses=_MESSAGES_ERRORS)
def read_job_messages(
    job_id: int, db: Annotated[Session, Depends(get_db)]
) -> JobMessagesResponse | JSONResponse:
    """Message drafts of a confirmed job: customer first, then the substitute. Read only."""
    try:
        view = get_job_messages(db, job_id)
    except JobError as error:
        return _error_response(error)
    return JobMessagesResponse.model_validate(view)


@router.post(
    "/{job_id}/messages",
    status_code=201,
    response_model=MessagesSentResponse,
    responses={
        **_NOT_FOUND,
        409: {
            "model": JobErrorResponse,
            "description": "JOB_HAS_NO_MESSAGES or MESSAGES_ALREADY_SENT",
        },
    },
)
def send_messages(
    job_id: int,
    db: Annotated[Session, Depends(get_db)],
    sender: Annotated[NotificationSender, Depends(get_notification_sender)],
) -> MessagesSentResponse | JSONResponse:
    """Sends the drafts through the NotificationSender; the demo stores them in the message log.

    All or nothing: a failing sender leaves no message, timestamp or event (E6).
    """
    try:
        sent = send_job_messages(db, job_id, sender, now=_utc_now())
    except JobError as error:
        return _error_response(error)
    return MessagesSentResponse.model_validate(sent)


@router.post(
    "/{job_id}/door-question",
    status_code=201,
    response_model=MessagesSentResponse,
    responses={
        **_NOT_FOUND,
        409: {
            "model": JobErrorResponse,
            "description": "JOB_NOT_ACTIONABLE or CANDIDATE_NOT_AVAILABLE",
        },
        422: {
            "model": JobErrorResponse,
            "description": (
                "CLEANER_NOT_FOUND, CLEANER_INACTIVE, CLEANER_ALREADY_ASSIGNED or "
                "DOOR_CONFIRMATION_NOT_REQUIRED. A malformed request (wrong type, unknown "
                "field) gets FastAPI's validation error with a list detail instead."
            ),
        },
    },
)
def send_door_question_to_customer(
    job_id: int,
    request: DoorQuestionRequest,
    db: Annotated[Session, Depends(get_db)],
    sender: Annotated[NotificationSender, Depends(get_notification_sender)],
) -> MessagesSentResponse | JSONResponse:
    """Asks the customer whether they can open the door at the candidate's arrival (P2).

    The job does not change. The confirmation can also be given without the question (AC-20).
    """
    try:
        sent = send_door_question(db, job_id, request.cleaner_id, sender, now=_utc_now())
    except JobError as error:
        return _error_response(error)
    return MessagesSentResponse.model_validate(sent)


@router.get(
    "/{job_id}/reschedule-options",
    response_model=RescheduleOptionsResponse,
    responses=_NOT_FOUND,
)
def read_reschedule_options(
    job_id: int, db: Annotated[Session, Depends(get_db)]
) -> RescheduleOptionsResponse | JSONResponse:
    """Up to three times to move the job to, the regular cleaner's days first (spec 005).

    Works for a job in any status and writes nothing (AC-10, AC-11).
    """
    try:
        view = get_reschedule_options(db, job_id)
    except JobError as error:
        return _error_response(error)
    window = view.window
    return RescheduleOptionsResponse(
        job=JobDetail.model_validate(view.job),
        window=(
            DateWindowOut(first_date=window.first, last_date=window.last)
            if window is not None
            else None
        ),
        options=[RescheduleOptionOut.model_validate(option) for option in view.options],
    )


_RESCHEDULE_ERRORS: dict[int | str, dict[str, Any]] = {
    **_NOT_FOUND,
    409: {
        "model": JobErrorResponse,
        "description": (
            "JOB_NOT_ACTIONABLE or RESCHEDULE_OPTION_NOT_AVAILABLE (also for an unknown or "
            "inactive cleaner). A malformed request (wrong type, unknown field) gets FastAPI's "
            "validation error with status 422 and a list detail instead."
        ),
    },
}


@router.post("/{job_id}/reschedule", response_model=JobDetail, responses=_RESCHEDULE_ERRORS)
def reschedule(
    job_id: int, request: RescheduleRequest, db: Annotated[Session, Depends(get_db)]
) -> JobDetail | JSONResponse:
    """Moves the job to one of its options. The options are checked again with the data of now.

    A rejection changes nothing (spec 005 AC-14-AC-17, AC-20).
    """
    try:
        job = reschedule_job(
            db, job_id, request.date, request.start_time, request.cleaner_id, now=_utc_now()
        )
    except JobError as error:
        return _error_response(error)
    return JobDetail.model_validate(job)


_CANCEL_ERRORS: dict[int | str, dict[str, Any]] = {
    **_NOT_FOUND,
    409: {"model": JobErrorResponse, "description": "JOB_NOT_ACTIONABLE"},
}


@router.post("/{job_id}/cancel", response_model=JobDetail, responses=_CANCEL_ERRORS)
def cancel(job_id: int, db: Annotated[Session, Depends(get_db)]) -> JobDetail | JSONResponse:
    """Cancels the job for the company's reason, without a charge.

    The date, time and cleaners stay; a rejection changes nothing (spec 005 AC-18-AC-20).
    """
    try:
        job = cancel_job(db, job_id, now=_utc_now())
    except JobError as error:
        return _error_response(error)
    return JobDetail.model_validate(job)
