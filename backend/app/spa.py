"""Serve the built frontend (single-page app) from the same origin as the API."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse, Response


def mount_frontend(app: FastAPI, dist_dir: Path | None) -> None:
    """Register a catch-all route for the frontend build.

    Must be called after the API routes so that they take precedence. If the build
    folder does not exist, nothing is registered and only the API is served.
    """
    if dist_dir is None or not dist_dir.is_dir():
        return

    root = dist_dir.resolve()
    index_file = root / "index.html"

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_frontend(full_path: str) -> Response:
        # Unknown API paths must stay JSON 404s, not the frontend page.
        if full_path == "api" or full_path.startswith("api/"):
            return JSONResponse(status_code=404, content={"detail": "Not Found"})

        candidate = (root / full_path).resolve()
        if candidate.is_relative_to(root) and candidate.is_file():
            return FileResponse(candidate)

        # Client-side routes (and anything outside the build folder) get the app shell.
        return FileResponse(index_file)
