from datetime import date
from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: Literal["ok", "error"]
    database: Literal["ok", "error"]


class MetaResponse(BaseModel):
    app_name: str
    demo_date: date
