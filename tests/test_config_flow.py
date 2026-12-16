"""Config and options flow."""

from __future__ import annotations

from homeassistant import config_entries
from homeassistant.const import CONF_LATITUDE, CONF_LOCATION, CONF_LONGITUDE
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.myggewetter.const import (
    CONF_DEPART,
    CONF_PLACE,
    CONF_SEARCH,
    CONF_WAKE,
    DOMAIN,
)

from .conftest import BASE, LAT, LON


async def _start(hass: HomeAssistant):
    return await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )


async def test_map_point_creates_entry(hass: HomeAssistant, mock_api) -> None:
    result = await _start(hass)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {"name": "Zuhause", CONF_LOCATION: {CONF_LATITUDE: 50.94, CONF_LONGITUDE: 6.96}},
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Zuhause"
    assert result["data"] == {CONF_LATITUDE: 50.94, CONF_LONGITUDE: 6.96}
    assert result["result"].unique_id == "50.940,6.960"


async def test_search_then_pick_place(hass: HomeAssistant, mock_api) -> None:
    result = await _start(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_SEARCH: "Köln", CONF_LOCATION: {CONF_LATITUDE: 1.0, CONF_LONGITUDE: 1.0}},
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "place"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_PLACE: "gn2886242"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Köln"
    assert result["data"] == {CONF_LATITUDE: LAT, CONF_LONGITUDE: LON}
    # The search went to the API with the query.
    calls = [str(url) for _m, url, _d, _h in mock_api.mock_calls]
    assert any("/v1/places" in u and "q=K" in u for u in calls)


async def test_search_without_hits(hass: HomeAssistant, aioclient_mock) -> None:
    aioclient_mock.get(f"{BASE}/v1/places", json={"places": [], "attribution": "x"})
    result = await _start(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_SEARCH: "Xyz", CONF_LOCATION: {CONF_LATITUDE: 1.0, CONF_LONGITUDE: 1.0}},
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {CONF_SEARCH: "no_places"}


async def test_out_of_area(hass: HomeAssistant, aioclient_mock) -> None:
    aioclient_mock.get(
        f"{BASE}/v1/forecast",
        status=404,
        json={"detail": "Keine MOSMIX-Station im Umkreis von 60 km", "code": "out_of_area"},
    )
    result = await _start(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_LOCATION: {CONF_LATITUDE: 60.17, CONF_LONGITUDE: 24.94}}
    )
    assert result["errors"] == {"base": "out_of_area"}


async def test_out_of_area_v14_without_code(hass: HomeAssistant, aioclient_mock) -> None:
    """The live v14 server sends the 404 without `code`; still out of area."""
    aioclient_mock.get(
        f"{BASE}/v1/forecast",
        status=404,
        json={"detail": "Keine MOSMIX-Station im Umkreis von 60 km"},
    )
    result = await _start(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_LOCATION: {CONF_LATITUDE: 60.17, CONF_LONGITUDE: 24.94}}
    )
    assert result["errors"] == {"base": "out_of_area"}


async def test_cannot_connect(hass: HomeAssistant, aioclient_mock) -> None:
    aioclient_mock.get(f"{BASE}/v1/forecast", status=503)
    result = await _start(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_LOCATION: {CONF_LATITUDE: 50.9, CONF_LONGITUDE: 6.9}}
    )
    assert result["errors"] == {"base": "cannot_connect"}


async def test_same_place_twice_aborts(hass: HomeAssistant, mock_api, config_entry) -> None:
    config_entry.add_to_hass(hass)
    result = await _start(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_LOCATION: {CONF_LATITUDE: LAT, CONF_LONGITUDE: LON}}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_options_need_five_minute_steps(hass: HomeAssistant, mock_api, config_entry) -> None:
    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    result = await hass.config_entries.options.async_init(config_entry.entry_id)
    assert result["step_id"] == "init"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_WAKE: "06:32:00", CONF_DEPART: "07:30:00"}
    )
    assert result["errors"] == {CONF_WAKE: "time_step"}

    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_WAKE: "05:45:00", CONF_DEPART: "06:40:00"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert config_entry.options == {CONF_WAKE: "05:45", CONF_DEPART: "06:40"}
    await hass.async_block_till_done()
    # The reload fetched /v1/alltag with the new times.
    calls = [str(url) for _m, url, _d, _h in mock_api.mock_calls]
    assert any("/v1/alltag" in u and "wake=05:45" in u.replace("%3A", ":") for u in calls)
