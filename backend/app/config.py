"""Application settings read from environment variables."""

import os
from dataclasses import dataclass
from datetime import date
from pathlib import Path

APP_NAME = "Sijaisapu"

# Fixed demo day keeps scenarios and tests deterministic (decision P-007).
DEMO_DATE = date(2026, 12, 8)
# Last day of planned jobs in the demo data; the day view navigates DEMO_DATE..PLAN_END_DATE.
PLAN_END_DATE = date(2026, 12, 18)

# Recorder of supervisor actions until the demo has users.
DEFAULT_ACTOR = "Työnjohtaja"

# Office location (plan chapter 5.3). Postal area centre of 00370 Pitäjänmäki, approximate.
OFFICE_AREA = "Pitäjänmäki"
OFFICE_LAT = 60.222
OFFICE_LON = 24.860

BACKEND_DIR = Path(__file__).resolve().parent.parent
REPO_DIR = BACKEND_DIR.parent
DEFAULT_DATABASE_URL = f"sqlite:///{(BACKEND_DIR / 'data' / 'sijaisapu.db').as_posix()}"
DEFAULT_FRONTEND_DIST = REPO_DIR / "frontend" / "dist"


@dataclass(frozen=True)
class Settings:
    database_url: str = DEFAULT_DATABASE_URL
    # Folder of the built frontend. None or a missing folder means the frontend is not served.
    frontend_dist: Path | None = DEFAULT_FRONTEND_DIST


def load_settings() -> Settings:
    frontend_dist = os.environ.get("FRONTEND_DIST")
    return Settings(
        database_url=os.environ.get("DATABASE_URL", DEFAULT_DATABASE_URL),
        frontend_dist=Path(frontend_dist) if frontend_dist else DEFAULT_FRONTEND_DIST,
    )
