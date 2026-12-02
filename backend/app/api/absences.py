import datetime as dt
from typing import Annotated, Any

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.domain.absences import AbsenceErrorCode
from app.schemas.absences import (
    AbsenceCreatedResponse,
    AbsenceErrorResponse,
    AbsenceImpactResponse,
    AbsenceRequest,
)
from app.services.absences import AbsenceError, plan_absence, record_absence

router = APIRouter(prefix="/absences", tags=["absences"])


def _error_response(error: AbsenceError) -> JSONResponse:
    # A clash with existing data is a conflict; other broken rules are invalid requests (P-024).
    status = 409 if error.code == AbsenceErrorCode.ABSENCE_OVERLAP else 422
    body = AbsenceErrorResponse(code=error.code, detail=error.message)
    return JSONResponse(status_code=status, content=body.model_dump(mode="json"))


_ERROR_RESPONSES: dict[int | str, dict[str, Any]] = {
    422: {
        "model": AbsenceErrorResponse,
        "description": (
            "Invalid dates, unknown or inactive cleaner. A malformed request "
            "(wrong type, unknown field) gets FastAPI's validation error with a list "
            "detail instead."
        ),
    },
    409: {
        "model": AbsenceErrorResponse,
        "description": "The cleaner already has an overlapping absence",
    },
}


@router.post(
    "/preview",
    response_model=AbsenceImpactResponse,
    responses=_ERROR_RESPONSES,
)
def preview_absence(
    request: AbsenceRequest, db: Annotated[Session, Depends(get_db)]
) -> AbsenceImpactResponse | JSONResponse:
    """Jobs the absence would move to NEEDS_ACTION, with the same checks as recording.

    Writes nothing (AC-11, P-023).
    """
    try:
        impact = plan_absence(db, request)
    except AbsenceError as error:
        return _error_response(error)
    return AbsenceImpactResponse.model_validate(impact)


@router.post(
    "",
    status_code=201,
    response_model=AbsenceCreatedResponse,
    responses=_ERROR_RESPONSES,
)
def create_absence(
    request: AbsenceRequest, db: Annotated[Session, Depends(get_db)]
) -> AbsenceCreatedResponse | JSONResponse:
    """Records the absence and moves the cleaner's jobs in the period to NEEDS_ACTION."""
    try:
        recorded = record_absence(db, request, now=dt.datetime.now(dt.UTC).replace(tzinfo=None))
    except AbsenceError as error:
        return _error_response(error)
    return AbsenceCreatedResponse.model_validate(recorded)
