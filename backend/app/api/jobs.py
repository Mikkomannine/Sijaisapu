import datetime as dt
from typing import Annotated, Any

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.domain.assignment import JobErrorCode
from app.schemas.assignment import AssignRequest
from app.schemas.candidates import CandidatesResponse
from app.schemas.common import JobErrorResponse
from app.schemas.jobs import JobDetail
from app.services.assignment import assign_substitute, get_candidates
from app.services.errors import JobError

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
    JobErrorCode.JOB_NOT_REASSIGNED: 409,
    JobErrorCode.MESSAGES_ALREADY_SENT: 409,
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
