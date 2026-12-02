"""AC-5: the OpenAPI export is deterministic, so generated types can be compared."""

import json
from pathlib import Path

from scripts.export_openapi import main, render_openapi


def test_ac5_openapi_export_is_deterministic(tmp_path: Path) -> None:
    first, second = tmp_path / "first.json", tmp_path / "second.json"

    # Each call builds its own app instance.
    main(first)
    main(second)

    content = first.read_bytes()
    assert content == second.read_bytes()
    assert content.decode("utf-8") == render_openapi()
    assert b"\r" not in content
    assert content.endswith(b"}\n")

    paths = json.loads(content)["paths"]
    assert "/api/health" in paths
    assert "/api/meta" in paths
