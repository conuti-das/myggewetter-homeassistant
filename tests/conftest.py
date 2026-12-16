"""Fixtures: API answers as the live server sends them (see test_contract.py)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.myggewetter.const import DOMAIN

FIXTURES = Path(__file__).parent / "fixtures"
BASE = "https://wetter.mygge.de"
LAT, LON = 50.9333, 6.95


def load(name: str) -> Any:
    return json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Let Home Assistant load custom_components/ in every test."""
    return


@pytest.fixture
def config_entry() -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        title="Köln",
        unique_id=f"{LAT:.3f},{LON:.3f}",
        data={CONF_LATITUDE: LAT, CONF_LONGITUDE: LON},
    )


@pytest.fixture
def mock_api(aioclient_mock):
    """The v15 server: forecast, notices and alltag answer."""
    aioclient_mock.get(f"{BASE}/v1/forecast", json=load("forecast"))
    aioclient_mock.get(f"{BASE}/v1/notices", json=load("notices"))
    aioclient_mock.get(f"{BASE}/v1/alltag", json=load("alltag"))
    aioclient_mock.get(f"{BASE}/v1/places", json=load("places"))
    return aioclient_mock
