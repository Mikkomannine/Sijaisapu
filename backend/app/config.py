"""Application settings read from environment variables."""

import os
from dataclasses import dataclass
from datetime import date
from pathlib import Path

APP_NAME = "Sijaisapu"

# Fixed demo day keeps scenarios and tests deterministic (decision P-007).
DEMO_DATE = date(2026, 12, 8)

BACKEND_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DATABASE_URL = f"sqlite:///{(BACKEND_DIR / 'data' / 'sijaisapu.db').as_posix()}"


@dataclass(frozen=True)
class Settings:
    database_url: str = DEFAULT_DATABASE_URL


def load_settings() -> Settings:
    return Settings(database_url=os.environ.get("DATABASE_URL", DEFAULT_DATABASE_URL))
