from datetime import date

from pydantic import BaseModel


class MetaResponse(BaseModel):
    app_name: str
    demo_date: date
