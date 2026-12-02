import datetime as dt

from pydantic import BaseModel, ConfigDict, Field

from app.domain.absences import AbsenceErrorCode
from app.schemas.jobs import JobSummary


class AbsenceRequest(BaseModel):
    """Only dates are recorded, never a reason (P-009): unknown fields are rejected."""

    model_config = ConfigDict(extra="forbid")

    cleaner_id: int
    start_date: dt.date
    end_date: dt.date | None = Field(
        None,
        description=(
            "Required: a missing end date is rejected with ABSENCE_END_REQUIRED. "
            "Optional in the schema only so that the error is a coded one; "
            "open-ended absences come in spec 009."
        ),
    )


class AbsenceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    cleaner_id: int
    start_date: dt.date
    end_date: dt.date | None
    recorded_at: dt.datetime
    recorded_by: str


class AbsenceImpactResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    cleaner_id: int
    cleaner_name: str
    start_date: dt.date
    end_date: dt.date
    affected_count: int
    affected_jobs: list[JobSummary]


class AbsenceCreatedResponse(AbsenceImpactResponse):
    """Jobs are already in NEEDS_ACTION with their version incremented."""

    absence: AbsenceOut


class AbsenceErrorResponse(BaseModel):
    """Business rule error (P-024). `detail` is Finnish and shown to the user as is."""

    code: AbsenceErrorCode
    detail: str
