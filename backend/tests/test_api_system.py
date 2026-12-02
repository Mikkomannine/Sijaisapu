from collections.abc import Iterator

from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app.db.session import get_db


def test_ac1_health_ok_when_database_responds(client: TestClient) -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


class _BrokenSession:
    """Session stand-in whose every query fails like an unreachable database."""

    def execute(self, *args: object, **kwargs: object) -> None:
        raise OperationalError("SELECT 1", {}, Exception("database is unavailable"))

    def close(self) -> None:
        pass


def test_e1_health_503_when_database_fails(client: TestClient) -> None:
    def broken_db() -> Iterator[_BrokenSession]:
        yield _BrokenSession()

    client.app.dependency_overrides[get_db] = broken_db

    response = client.get("/api/health")

    assert response.status_code == 503
    assert response.json() == {"status": "error", "database": "error"}


def test_e1_health_503_documented_in_openapi(client: TestClient) -> None:
    responses = client.get("/openapi.json").json()["paths"]["/api/health"]["get"]["responses"]

    assert responses["503"]["content"]["application/json"]["schema"] == {
        "$ref": "#/components/schemas/HealthResponse"
    }


def test_ac4_meta_returns_fixed_demo_date(client: TestClient) -> None:
    response = client.get("/api/meta")

    assert response.status_code == 200
    assert response.json() == {"app_name": "Sijaisapu", "demo_date": "2026-12-08"}
