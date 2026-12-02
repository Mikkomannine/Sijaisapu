from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.events import AuditEventOut
from app.services.audit import list_events

router = APIRouter(tags=["logs"])


@router.get("/events", response_model=list[AuditEventOut])
def read_events(db: Annotated[Session, Depends(get_db)]) -> list[AuditEventOut]:
    """Audit log, newest first, with a Finnish description of each event."""
    return [AuditEventOut.model_validate(event) for event in list_events(db)]
