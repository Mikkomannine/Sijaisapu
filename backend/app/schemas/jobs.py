import datetime as dt

from pydantic import BaseModel, ConfigDict

from app.domain.enums import AccessType, JobStatus
from app.schemas.common import UtcDatetime


class JobSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    date: dt.date
    start_time: dt.time
    end_time: dt.time
    duration_min: int
    status: JobStatus
    # Needed by spec 004 for confirmation (expected_version).
    version: int
    customer_id: int
    customer_name: str
    municipality: str
    area: str
    access_type: AccessType
    assigned_cleaner_id: int | None
    assigned_cleaner_name: str | None


class JobDetail(JobSummary):
    """A job with the fields of a confirmed substitute (spec 004)."""

    original_cleaner_id: int
    # Start time before the move to the substitute's arrival; None if not moved.
    original_start_time: dt.time | None
    door_confirmed_at: UtcDatetime | None
    messages_sent_at: UtcDatetime | None
    # Date before the move to another day (spec 005); None if not moved.
    original_date: dt.date | None


class DayCleaner(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    workday_start: dt.time
    workday_end: dt.time
    absent: bool
    jobs: list[JobSummary]


class DayResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    date: dt.date
    # Adjacent workdays between the demo date and the end of planned jobs, None at the edges.
    previous_date: dt.date | None
    next_date: dt.date | None
    cleaners: list[DayCleaner]
