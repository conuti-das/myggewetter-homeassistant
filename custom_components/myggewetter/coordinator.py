"""One coordinator per place: forecast, notices and (if available) Alltagshilfe."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import MyggeApi, MyggeError, MyggeNotSupported, MyggeOutOfArea
from .const import (
    ALLTAG_RETRY,
    CONF_DEPART,
    CONF_WAKE,
    DEFAULT_DEPART,
    DEFAULT_WAKE,
    DOMAIN,
    UPDATE_INTERVAL,
)

_LOGGER = logging.getLogger(__name__)

type MyggeConfigEntry = ConfigEntry[MyggeCoordinator]


@dataclass
class MyggeData:
    """What one refresh brought. notices/alltag are None when not available."""

    forecast: dict[str, Any]
    notices: dict[str, Any] | None
    alltag: dict[str, Any] | None


class MyggeCoordinator(DataUpdateCoordinator[MyggeData]):
    """Polls the MyggeWetter API for one place."""

    config_entry: MyggeConfigEntry

    def __init__(self, hass: HomeAssistant, entry: MyggeConfigEntry, api: MyggeApi) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {entry.title}",
            update_interval=UPDATE_INTERVAL,
        )
        self.api = api
        self.lat: float = entry.data[CONF_LATITUDE]
        self.lon: float = entry.data[CONF_LONGITUDE]
        self._alltag_next_try: datetime | None = None

    async def _async_update_data(self) -> MyggeData:
        try:
            forecast = await self.api.forecast(self.lat, self.lon)
        except MyggeOutOfArea as exc:
            raise UpdateFailed(f"Keine Vorhersage für diesen Ort: {exc}") from exc
        except MyggeError as exc:
            raise UpdateFailed(str(exc)) from exc

        # The hints are a bonus: a failure there must not take the weather down.
        notices: dict[str, Any] | None
        try:
            notices = await self.api.notices(self.lat, self.lon)
        except MyggeError as exc:
            _LOGGER.debug("notices unavailable: %s", exc)
            notices = None

        return MyggeData(forecast=forecast, notices=notices, alltag=await self._alltag())

    async def _alltag(self) -> dict[str, Any] | None:
        now = dt_util.utcnow()
        if self._alltag_next_try is not None and now < self._alltag_next_try:
            return None
        options = self.config_entry.options
        try:
            data = await self.api.alltag(
                self.lat,
                self.lon,
                options.get(CONF_WAKE, DEFAULT_WAKE),
                options.get(CONF_DEPART, DEFAULT_DEPART),
            )
        except MyggeNotSupported:
            _LOGGER.debug("server has no /v1/alltag yet, next try in %s", ALLTAG_RETRY)
            self._alltag_next_try = now + ALLTAG_RETRY
            return None
        except MyggeError as exc:
            _LOGGER.debug("alltag unavailable: %s", exc)
            return None
        self._alltag_next_try = None
        return data
