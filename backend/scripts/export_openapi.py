"""Write the API's OpenAPI schema to a JSON file without running a server.

Usage (from the backend folder): uv run python scripts/export_openapi.py <output.json>

The output is deterministic (fixed formatting, LF line endings, trailing newline),
so `npm run types:check` can compare it byte for byte with the committed file.
"""

import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:  # allow running as a plain script
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402


def render_openapi() -> str:
    # In-memory database and no frontend: the export never touches the disk.
    app = create_app(Settings(database_url="sqlite://", frontend_dist=None))
    return json.dumps(app.openapi(), indent=2, ensure_ascii=False) + "\n"


def main(output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="\n") as file:
        file.write(render_openapi())


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python scripts/export_openapi.py <output.json>")
    main(Path(sys.argv[1]))
