import datetime as dt
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.config import DEMO_DATE
from app.db.session import get_db
from app.schemas.jobs import DayResponse, JobSummary
from app.services.schedule import get_day, get_queue

router = APIRouter(tags=["schedule"])


@router.get("/day", response_model=DayResponse)
def read_day(
    db: Annotated[Session, Depends(get_db)],
    date: Annotated[
        dt.date | None, Query(description="Day as YYYY-MM-DD, default demo date")
    ] = None,
) -> DayResponse:
    """Active cleaners by name with their jobs of the day and absence flag."""
    return DayResponse.model_validate(get_day(db, date or DEMO_DATE))


@router.get("/queue", response_model=list[JobSummary])
def read_queue(db: Annotated[Session, Depends(get_db)]) -> list[JobSummary]:
    """Jobs that need action, earliest first. The assignee is the absent cleaner."""
    return [JobSummary.model_validate(job) for job in get_queue(db)]
