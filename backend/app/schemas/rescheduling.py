import datetime as dt

from pydantic import BaseModel, ConfigDict

from app.schemas.jobs import JobDetail


class DateWindowOut(BaseModel):
    first_date: dt.date
    last_date: dt.date


class RescheduleOptionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    date: dt.date
    start_time: dt.time
    end_time: dt.time
    cleaner_id: int
    cleaner_name: str
    is_regular_cleaner: bool
    travel_min: int
    reason: str


class RescheduleOptionsResponse(BaseModel):
    job: JobDetail
    # None when the window is empty, e.g. the absence lasts past the planning period.
    window: DateWindowOut | None
    # 0-3 options: the regular cleaner's days first, then the others (AC-5).
    options: list[RescheduleOptionOut]


class RescheduleRequest(BaseModel):
    """One of the options of GET /jobs/{id}/reschedule-options: day, time and cleaner."""

    model_config = ConfigDict(extra="forbid")

    date: dt.date
    start_time: dt.time
    cleaner_id: int
