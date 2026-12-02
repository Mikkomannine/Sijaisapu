from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.config import Settings
from app.db.session import make_engine, make_session_factory
from app.main import create_app
from app.seed.loader import recreate_schema, reset_demo_data


@pytest.fixture
def settings() -> Settings:
    """Settings for an isolated test app: in-memory database, no frontend build."""
    return Settings(database_url="sqlite://", frontend_dist=None)


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    app = create_app(settings)
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def db_session() -> Iterator[Session]:
    """A session on a fresh in-memory SQLite database, discarded after the test."""
    engine = make_engine("sqlite://")
    session = make_session_factory(engine)()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture(scope="module")
def seeded_session() -> Iterator[Session]:
    """A session on an in-memory database with the seed data, shared by a module. Read only."""
    engine = make_engine("sqlite://")
    recreate_schema(engine)
    session = make_session_factory(engine)()
    try:
        reset_demo_data(session)
        yield session
    finally:
        session.close()
        engine.dispose()
