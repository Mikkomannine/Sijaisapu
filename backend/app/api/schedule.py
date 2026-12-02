import datetime as dt
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.config import DEMO_DATE
from app.db.session import get_db
from app.schemas.jobs import DayResponse
from app.services.schedule import get_day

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
