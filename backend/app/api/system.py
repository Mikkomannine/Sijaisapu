from fastapi import APIRouter

from app.config import APP_NAME, DEMO_DATE
from app.schemas.system import MetaResponse

router = APIRouter(tags=["system"])


@router.get("/meta", response_model=MetaResponse)
def get_meta() -> MetaResponse:
    return MetaResponse(app_name=APP_NAME, demo_date=DEMO_DATE)
