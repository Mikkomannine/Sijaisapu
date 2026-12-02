"""Schema types shared by several API modules (spec 004)."""

import datetime as dt
from typing import Annotated

from pydantic import AfterValidator, BaseModel

from app.domain.assignment import JobErrorCode


def _as_utc(value: dt.datetime) -> dt.datetime:
    """The database stores naive UTC times; mark them as UTC (P-028)."""
    return value.replace(tzinfo=dt.UTC) if value.tzinfo is None else value.astimezone(dt.UTC)


# A point in time in UTC, serialized as "2026-12-02T05:42:10Z".
UtcDatetime = Annotated[dt.datetime, AfterValidator(_as_utc)]


class JobErrorResponse(BaseModel):
    """Business error of a job action (P-024)."""

    code: JobErrorCode
    detail: str
