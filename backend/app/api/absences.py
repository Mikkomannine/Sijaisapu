import datetime as dt
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.absences import AbsenceCreatedResponse, AbsenceErrorResponse, AbsenceRequest
from app.services.absences import AbsenceError, record_absence

router = APIRouter(prefix="/absences", tags=["absences"])


def _error_response(error: AbsenceError) -> JSONResponse:
    body = AbsenceErrorResponse(code=error.code, detail=error.message)
    return JSONResponse(status_code=422, content=body.model_dump(mode="json"))


@router.post(
    "",
    status_code=201,
    response_model=AbsenceCreatedResponse,
    responses={
        422: {
            "model": AbsenceErrorResponse,
            "description": (
                "Invalid dates, unknown or inactive cleaner. A malformed request "
                "(wrong type, unknown field) gets FastAPI's validation error with a list "
                "detail instead."
            ),
        },
    },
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
