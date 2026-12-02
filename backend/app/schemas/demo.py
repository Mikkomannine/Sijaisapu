from pydantic import BaseModel


class DemoResetResponse(BaseModel):
    """Row counts of the restored seed data."""

    cleaners: int
    customers: int
    jobs: int


class ErrorResponse(BaseModel):
    detail: str
