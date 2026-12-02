from typing import Any

from pydantic import BaseModel, ConfigDict

from app.domain.events import AuditAction
from app.schemas.common import UtcDatetime


class AuditEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    occurred_at: UtcDatetime
    actor: str
    action: AuditAction
    description: str
    job_id: int | None
    customer_name: str | None
    details: dict[str, Any]
