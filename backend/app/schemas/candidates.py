import datetime as dt

from pydantic import BaseModel, ConfigDict

from app.domain.selection_models import ExclusionCode, FactorKey
from app.schemas.jobs import JobSummary


class ScoreFactorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    key: FactorKey
    label: str
    points: float
    max_points: float
    reason: str


class CandidateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    cleaner_id: int
    name: str
    total: float
    factors: list[ScoreFactorOut]
    start_time: dt.time
    lateness_min: int
    travel_min: int
    door_confirmation_required: bool
    key_available: bool
    # Draft of the question to the customer, only when the door must be confirmed (AC-20).
    door_question: str | None


class ExclusionReasonOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    code: ExclusionCode
    text: str


class ExclusionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    cleaner_id: int
    name: str
    reasons: list[ExclusionReasonOut]


class CandidatesResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    job: JobSummary
    # Holder of the key when the site's key is with a cleaner (P3 warning).
    key_holder_name: str | None
    candidates: list[CandidateOut]
    excluded: list[ExclusionOut]
