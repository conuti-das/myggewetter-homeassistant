"""Weather entity, sensors and binary sensors from the fixtures."""

from __future__ import annotations

from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.weather import (
    DOMAIN as WEATHER_DOMAIN,
    SERVICE_GET_FORECASTS,
)
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.myggewetter.weather import ha_condition

from .conftest import BASE, load


async def _setup(hass: HomeAssistant, entry) -> None:
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def test_weather_now_and_forecasts(hass: HomeAssistant, mock_api, config_entry) -> None:
    await _setup(hass, config_entry)
    state = hass.states.get("weather.koln")
    assert state is not None
    assert state.state == "clear-night"  # clear + is_day false
    assert state.attributes["temperature"] == 2.5
    assert state.attributes["humidity"] == 81
    assert state.attributes["pressure"] == 1013.2
    assert state.attributes["wind_speed"] == 12.0
    assert state.attributes["visibility"] == 24.0
    assert state.attributes["attribution"].endswith("Quelle: Deutscher Wetterdienst")

    hourly = await hass.services.async_call(
        WEATHER_DOMAIN,
        SERVICE_GET_FORECASTS,
        {"entity_id": "weather.koln", "type": "hourly"},
        blocking=True,
        return_response=True,
    )
    hours = hourly["weather.koln"]["forecast"]
    assert len(hours) == 3
    assert hours[2]["condition"] == "rainy"
    assert hours[2]["precipitation"] == 0.6
    assert hours[2]["precipitation_probability"] == 70

    daily = await hass.services.async_call(
        WEATHER_DOMAIN,
        SERVICE_GET_FORECASTS,
        {"entity_id": "weather.koln", "type": "daily"},
        blocking=True,
        return_response=True,
    )
    days = daily["weather.koln"]["forecast"]
    assert [d["datetime"] for d in days] == [
        "2026-12-16T00:00:00+01:00",
        "2026-12-17T00:00:00+01:00",
    ]
    assert days[0]["temperature"] == 4.1
    assert days[0]["templow"] == 0.2
    assert days[1]["condition"] == "cloudy"


async def test_sensors(hass: HomeAssistant, mock_api, config_entry) -> None:
    await _setup(hass, config_entry)
    assert hass.states.get("sensor.koln_precipitation_outlook").state == "Regen in etwa 25 Min."
    assert hass.states.get("sensor.koln_rain_starts_in").state == "25"
    assert hass.states.get("sensor.koln_rain_ends_in").state == "unknown"
    assert hass.states.get("sensor.koln_radar_precipitation").state == "0.0"

    meldet = hass.states.get("sensor.koln_mygge_meldet")
    assert meldet.state == "Regen in etwa 25 Min."
    assert [n["kind"] for n in meldet.attributes["notices"]] == ["rain_soon", "dwd_warning"]
    assert hass.states.get("sensor.koln_notices").state == "2"

    assert hass.states.get("sensor.koln_gritting_alarm").state == "streuen"
    scheibe = hass.states.get("sensor.koln_windscreen")
    assert scheibe.state == "reif"
    assert scheibe.attributes["extra_min"] == 5

    assert hass.states.get("binary_sensor.koln_raining_radar").state == "off"
    warning = hass.states.get("binary_sensor.koln_dwd_warning")
    assert warning.state == "on"
    assert warning.attributes["warnings"][0]["title"] == "Amtliche WARNUNG vor GLÄTTE"


async def test_v14_server_without_alltag(
    hass: HomeAssistant, aioclient_mock, config_entry, freezer: FrozenDateTimeFactory
) -> None:
    """Live v14 has no /v1/alltag: weather works, Alltag sensors are unavailable,
    and the integration does not ask again on every refresh."""
    aioclient_mock.get(f"{BASE}/v1/forecast", json=load("forecast"))
    aioclient_mock.get(f"{BASE}/v1/notices", json=load("notices"))
    aioclient_mock.get(f"{BASE}/v1/alltag", status=404, json={"detail": "Not Found"})
    await _setup(hass, config_entry)

    assert hass.states.get("weather.koln").state == "clear-night"
    assert hass.states.get("sensor.koln_gritting_alarm").state == STATE_UNAVAILABLE
    assert hass.states.get("sensor.koln_mygge_meldet").state == "Regen in etwa 25 Min."

    def alltag_calls() -> int:
        return sum("/v1/alltag" in str(url) for _m, url, _d, _h in aioclient_mock.mock_calls)

    assert alltag_calls() == 1
    freezer.tick(timedelta(minutes=11))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert alltag_calls() == 1  # not again within 6 h
    assert sum("/v1/forecast" in str(u) for _m, u, _d, _h in aioclient_mock.mock_calls) == 2


async def test_notices_down_keeps_weather(
    hass: HomeAssistant, aioclient_mock, config_entry
) -> None:
    aioclient_mock.get(f"{BASE}/v1/forecast", json=load("forecast"))
    aioclient_mock.get(f"{BASE}/v1/notices", status=500)
    aioclient_mock.get(f"{BASE}/v1/alltag", json=load("alltag"))
    await _setup(hass, config_entry)
    assert hass.states.get("weather.koln").state == "clear-night"
    assert hass.states.get("sensor.koln_mygge_meldet").state == STATE_UNAVAILABLE
    assert hass.states.get("binary_sensor.koln_dwd_warning").state == STATE_UNAVAILABLE


async def test_forecast_down_retries_setup(
    hass: HomeAssistant, aioclient_mock, config_entry
) -> None:
    aioclient_mock.get(f"{BASE}/v1/forecast", status=429, headers={"Retry-After": "30"})
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    assert config_entry.state is ConfigEntryState.SETUP_RETRY


async def test_unload(hass: HomeAssistant, mock_api, config_entry) -> None:
    await _setup(hass, config_entry)
    assert await hass.config_entries.async_unload(config_entry.entry_id)
    assert config_entry.state is ConfigEntryState.NOT_LOADED


def test_condition_mapping() -> None:
    assert ha_condition("clear") == "sunny"
    assert ha_condition("clear", is_day=False) == "clear-night"
    assert ha_condition("heavy_rain") == "pouring"
    assert ha_condition("freezing_rain") == "snowy-rainy"
    assert ha_condition("thunderstorm") == "lightning-rainy"
    assert ha_condition(None) is None
