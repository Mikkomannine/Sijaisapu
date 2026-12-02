from fastapi.testclient import TestClient


def test_ac4_meta_returns_fixed_demo_date(client: TestClient) -> None:
    response = client.get("/api/meta")

    assert response.status_code == 200
    assert response.json() == {"app_name": "Sijaisapu", "demo_date": "2026-12-08"}
