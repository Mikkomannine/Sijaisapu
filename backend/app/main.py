from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from sqlalchemy.engine import make_url

from app.api import api_router
from app.config import APP_NAME, Settings, load_settings
from app.db.session import is_in_memory_sqlite, make_engine, make_session_factory
from app.seed.loader import recreate_schema, reset_demo_data
from app.spa import mount_frontend


def _ensure_sqlite_directory(database_url: str) -> None:
    """Create the folder of a file-based SQLite database. Runs at startup, not on import."""
    url = make_url(database_url)
    if url.get_backend_name() == "sqlite" and not is_in_memory_sqlite(database_url):
        Path(url.database).parent.mkdir(parents=True, exist_ok=True)


def create_app(settings: Settings) -> FastAPI:
    engine = make_engine(settings.database_url)

    @asynccontextmanager
    async def lifespan(app_: FastAPI) -> AsyncGenerator[None, None]:
        _ensure_sqlite_directory(settings.database_url)
        # Every start begins from the same seed data (spec 001). If this fails, startup fails.
        recreate_schema(engine)
        with app_.state.session_factory() as session:
            reset_demo_data(session)
        yield
        engine.dispose()

    app = FastAPI(title=APP_NAME, lifespan=lifespan)
    app.state.settings = settings
    app.state.session_factory = make_session_factory(engine)
    app.include_router(api_router)
    mount_frontend(app, settings.frontend_dist)  # after the API: catch-all route
    return app


app = create_app(load_settings())
