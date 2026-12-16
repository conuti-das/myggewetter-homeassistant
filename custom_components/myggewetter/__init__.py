"""MyggeWetter for Home Assistant: DWD weather from the MyggeWetter API."""

from __future__ import annotations

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import MyggeApi
from .const import CONF_BASE_URL, DEFAULT_BASE_URL
from .coordinator import MyggeConfigEntry, MyggeCoordinator

PLATFORMS: list[Platform] = [Platform.WEATHER, Platform.SENSOR, Platform.BINARY_SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: MyggeConfigEntry) -> bool:
    """Set up one place."""
    api = MyggeApi(async_get_clientsession(hass), entry.data.get(CONF_BASE_URL, DEFAULT_BASE_URL))
    coordinator = MyggeCoordinator(hass, entry, api)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: MyggeConfigEntry) -> bool:
    """Unload one place."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def _async_reload(hass: HomeAssistant, entry: MyggeConfigEntry) -> None:
    """Options changed (wake/departure time): reload to fetch with them."""
    await hass.config_entries.async_reload(entry.entry_id)
