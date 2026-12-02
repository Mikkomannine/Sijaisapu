"""Serve the built frontend (single-page app) from the same origin as the API."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, Response
from starlette.convertors import PathConvertor, register_url_convertor


class NonApiPathConvertor(PathConvertor):
    """Like the `path` convertor, but never matches `api` or anything under `api/`.

    Keeping API paths out of the catch-all route means unknown API paths get the
    router's JSON 404 for every HTTP method (a GET-only catch-all would turn other
    methods into 405), and known API paths keep their own 405 responses.
    """

    regex = r"(?!api(?:/|$)).*"


register_url_convertor("non_api_path", NonApiPathConvertor())


def mount_frontend(app: FastAPI, dist_dir: Path | None) -> None:
    """Register a catch-all route for the frontend build.

    Must be called after the API routes so that they take precedence. If the build
    folder does not exist, nothing is registered and only the API is served.
    """
    if dist_dir is None or not dist_dir.is_dir():
        return

    root = dist_dir.resolve()
    index_file = root / "index.html"

    @app.get("/{full_path:non_api_path}", include_in_schema=False)
    def serve_frontend(full_path: str) -> Response:
        candidate = (root / full_path).resolve()
        if candidate.is_relative_to(root) and candidate.is_file():
            return FileResponse(candidate)

        # Client-side routes (and anything outside the build folder) get the app shell.
        return FileResponse(index_file)
