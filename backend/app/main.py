from fastapi import FastAPI

from app.api import api_router
from app.config import APP_NAME, Settings, load_settings


def create_app(settings: Settings) -> FastAPI:
    app = FastAPI(title=APP_NAME)
    app.state.settings = settings
    app.include_router(api_router)
    return app


app = create_app(load_settings())
