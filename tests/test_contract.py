"""The test fixtures must match the API contract in api/openapi.json.

If the backend changes a response, this test fails before the integration
silently reads a field that is gone. In the monorepo it reads the live contract
(api/openapi.json); standalone (own HACS repo) it falls back to the snapshot in
tests/fixtures/openapi.json, which is refreshed by copying the backend's file.
"""

from __future__ import annotations

import json
from pathlib import Path

import jsonschema
import pytest

from .conftest import load

_MONOREPO = Path(__file__).resolve().parents[2] / "api" / "openapi.json"
OPENAPI = _MONOREPO if _MONOREPO.is_file() else Path(__file__).parent / "fixtures" / "openapi.json"


@pytest.mark.parametrize(
    ("fixture", "schema"),
    [
        ("forecast", "ForecastResponse"),
        ("notices", "NoticesResponse"),
        ("alltag", "AlltagResponse"),
        ("places", "PlacesResponse"),
    ],
)
def test_fixture_matches_openapi(fixture: str, schema: str) -> None:
    spec = json.loads(OPENAPI.read_text(encoding="utf-8"))
    root = {**spec, "$ref": f"#/components/schemas/{schema}"}
    jsonschema.validate(load(fixture), root, cls=jsonschema.Draft202012Validator)
