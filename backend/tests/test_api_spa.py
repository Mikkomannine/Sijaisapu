"""Serving the frontend build and the SPA fallback (AC-2, AC-3, E3, E4)."""

from collections.abc import Iterator
from dataclasses import replace
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app

INDEX_HTML = '<!doctype html><html><body><div id="root"></div></body></html>'
ASSET_JS = "console.log('sijaisapu');"
SECRET = "this file is outside dist and must never be served"


@pytest.fixture
def spa_client(tmp_path: Path, settings: Settings) -> Iterator[TestClient]:
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text(INDEX_HTML, encoding="utf-8")
    (dist / "assets" / "app.js").write_text(ASSET_JS, encoding="utf-8")
    (tmp_path / "secret.txt").write_text(SECRET, encoding="utf-8")

    app = create_app(replace(settings, frontend_dist=dist))
    with TestClient(app) as test_client:
        yield test_client


def test_ac2_root_serves_frontend_index(spa_client: TestClient) -> None:
    response = spa_client.get("/")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert response.text == INDEX_HTML


def test_ac3_unknown_frontend_route_serves_index(spa_client: TestClient) -> None:
    response = spa_client.get("/jono")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert response.text == INDEX_HTML


def test_ac3_existing_asset_served_as_file(spa_client: TestClient) -> None:
    response = spa_client.get("/assets/app.js")

    assert response.status_code == 200
    assert "javascript" in response.headers["content-type"]
    assert response.text == ASSET_JS


@pytest.mark.parametrize("path", ["/api", "/api/olematon", "/api/jobs/1/olematon"])
def test_ac3_unknown_api_path_returns_json_404(spa_client: TestClient, path: str) -> None:
    response = spa_client.get(path)

    assert response.status_code == 404
    assert response.headers["content-type"].startswith("application/json")
    assert response.json() == {"detail": "Not Found"}


@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH", "DELETE"])
@pytest.mark.parametrize("path", ["/api", "/api/olematon", "/api/jobs/1/olematon"])
def test_ac3_unknown_api_path_returns_json_404_for_all_methods(
    spa_client: TestClient, method: str, path: str
) -> None:
    response = spa_client.request(method, path)

    assert response.status_code == 404
    assert response.headers["content-type"].startswith("application/json")
    assert response.json() == {"detail": "Not Found"}


def test_ac3_known_api_path_with_wrong_method_returns_405(spa_client: TestClient) -> None:
    response = spa_client.post("/api/health")

    assert response.status_code == 405
    assert response.json() == {"detail": "Method Not Allowed"}


@pytest.mark.parametrize("path", ["/..%2Fsecret.txt", "/assets/..%2F..%2Fsecret.txt"])
def test_ac3_path_traversal_does_not_leak_files(spa_client: TestClient, path: str) -> None:
    response = spa_client.get(path)

    assert SECRET not in response.text


def test_e4_api_and_docs_work_without_frontend_build(tmp_path: Path, settings: Settings) -> None:
    app = create_app(replace(settings, frontend_dist=tmp_path / "missing-dist"))

    with TestClient(app) as client:
        assert client.get("/api/health").status_code == 200
        assert client.get("/docs").status_code == 200
        assert client.get("/").status_code == 404
