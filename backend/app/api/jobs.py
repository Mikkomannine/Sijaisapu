from typing import Annotated, Any

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.domain.assignment import JobErrorCode
from app.schemas.candidates import CandidatesResponse
from app.schemas.common import JobErrorResponse
from app.services.assignment import get_candidates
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
