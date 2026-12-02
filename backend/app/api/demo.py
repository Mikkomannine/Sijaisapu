import datetime as dt
import logging
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.demo import DemoResetResponse, ErrorResponse
from app.seed.loader import reset_demo_data

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/demo", tags=["demo"])


@router.post(
    "/reset",
    response_model=DemoResetResponse,
    responses={500: {"model": ErrorResponse, "description": "Reset failed, data unchanged"}},
)
def reset_demo(db: Annotated[Session, Depends(get_db)]) -> DemoResetResponse | JSONResponse:
    """Restores the seed data. All or nothing: on failure the database is left as it was."""
    try:
        counts = reset_demo_data(db, reset_at=dt.datetime.now(dt.UTC).replace(tzinfo=None))
    # Any failure, not only a database error: the loader has already rolled back (M-1).
    except Exception:
        logger.exception("Demo reset failed")
        body = ErrorResponse(detail="Demo reset failed")
        return JSONResponse(status_code=500, content=body.model_dump())
    return DemoResetResponse(cleaners=counts.cleaners, customers=counts.customers, jobs=counts.jobs)
