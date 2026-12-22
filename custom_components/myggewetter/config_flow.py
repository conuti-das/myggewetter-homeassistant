"""Config flow: a place by search (GeoNames via /v1/places) or on the map."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.const import CONF_LATITUDE, CONF_LOCATION, CONF_LONGITUDE, CONF_NAME
from homeassistant.core import callback
from homeassistant.data_entry_flow import section
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    LocationSelector,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    TextSelector,
    TimeSelector,
)
import voluptuous as vol

from .api import MyggeApi, MyggeError, MyggeOutOfArea
from .const import (
    CONF_ADVANCED,
    CONF_BASE_URL,
    CONF_DEPART,
    CONF_PLACE,
    CONF_SEARCH,
    CONF_WAKE,
    DEFAULT_BASE_URL,
    DEFAULT_DEPART,
    DEFAULT_WAKE,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)


def _unique_id(lat: float, lon: float) -> str:
    # ~100 m: the same place twice is a mistake, two streets apart is not.
    return f"{lat:.3f},{lon:.3f}"


def _hhmm(value: str) -> str | None:
    """'06:30:00' -> '06:30'; None if not on a 5-minute step (the API needs that)."""
    time = cv.time(value)  # the TimeSelector has already checked the format
    return None if time.minute % 5 else f"{time:%H:%M}"


class MyggeConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add a MyggeWetter place."""

    VERSION = 1

    def __init__(self) -> None:
        self._base_url = DEFAULT_BASE_URL
        self._name: str | None = None
        self._hits: dict[str, dict[str, Any]] = {}

    def _api(self) -> MyggeApi:
        return MyggeApi(async_get_clientsession(self.hass), self._base_url)

    async def _check_and_create(
        self, title: str, lat: float, lon: float, errors: dict[str, str]
    ) -> ConfigFlowResult | None:
        """Try the forecast at the point; create the entry or fill `errors`."""
        await self.async_set_unique_id(_unique_id(lat, lon))
        self._abort_if_unique_id_configured()
        try:
            await self._api().forecast(lat, lon)
        except MyggeOutOfArea:
            errors["base"] = "out_of_area"
            return None
        except MyggeError:
            errors["base"] = "cannot_connect"
            return None
        except Exception:
            _LOGGER.exception("Unexpected error while checking the place")
            errors["base"] = "unknown"
            return None
        data = {CONF_LATITUDE: lat, CONF_LONGITUDE: lon}
        if self._base_url != DEFAULT_BASE_URL:
            data[CONF_BASE_URL] = self._base_url
        return self.async_create_entry(title=title, data=data)

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            self._base_url = user_input[CONF_ADVANCED].get(CONF_BASE_URL) or DEFAULT_BASE_URL
            self._name = (user_input.get(CONF_NAME) or "").strip() or None
            search = (user_input.get(CONF_SEARCH) or "").strip()
            if search:
                try:
                    hits = await self._api().places(search)
                except MyggeError:
                    errors["base"] = "cannot_connect"
                except Exception:
                    _LOGGER.exception("Unexpected error while searching for a place")
                    errors["base"] = "unknown"
                else:
                    if not hits:
                        errors[CONF_SEARCH] = "no_places"
                    else:
                        self._hits = {str(h["id"]): h for h in hits}
                        return await self.async_step_place()
            else:
                loc = user_input[CONF_LOCATION]
                title = self._name or self.hass.config.location_name
                result = await self._check_and_create(
                    title, loc[CONF_LATITUDE], loc[CONF_LONGITUDE], errors
                )
                if result is not None:
                    return result

        home = {
            CONF_LATITUDE: self.hass.config.latitude,
            CONF_LONGITUDE: self.hass.config.longitude,
        }
        fields: dict[Any, Any] = {
            vol.Optional(CONF_NAME): TextSelector(),
            vol.Optional(CONF_SEARCH): TextSelector(),
            vol.Required(CONF_LOCATION, default=home): LocationSelector(),
            # Only for people with their own server, so closed by default.
            vol.Required(CONF_ADVANCED): section(
                vol.Schema({vol.Optional(CONF_BASE_URL, default=DEFAULT_BASE_URL): TextSelector()}),
                {"collapsed": True},
            ),
        }
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(vol.Schema(fields), user_input),
            errors=errors,
        )

    async def async_step_place(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            hit = self._hits[user_input[CONF_PLACE]]
            result = await self._check_and_create(
                self._name or hit["name"], float(hit["lat"]), float(hit["lon"]), errors
            )
            if result is not None:
                return result

        options = [
            SelectOptionDict(
                value=key,
                label=f"{h['name']} ({h['region']})" if h.get("region") else h["name"],
            )
            for key, h in self._hits.items()
        ]
        return self.async_show_form(
            step_id="place",
            data_schema=vol.Schema(
                {vol.Required(CONF_PLACE): SelectSelector(SelectSelectorConfig(options=options))}
            ),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: Any) -> MyggeOptionsFlow:
        return MyggeOptionsFlow()


class MyggeOptionsFlow(OptionsFlow):
    """Wake and departure time for Streu-Wecker and Scheibe kratzen."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            wake = _hhmm(user_input[CONF_WAKE])
            depart = _hhmm(user_input[CONF_DEPART])
            if wake is None:
                errors[CONF_WAKE] = "time_step"
            if depart is None:
                errors[CONF_DEPART] = "time_step"
            if not errors:
                return self.async_create_entry(data={CONF_WAKE: wake, CONF_DEPART: depart})

        opts = self.config_entry.options
        schema = vol.Schema(
            {
                vol.Required(CONF_WAKE, default=opts.get(CONF_WAKE, DEFAULT_WAKE)): TimeSelector(),
                vol.Required(
                    CONF_DEPART, default=opts.get(CONF_DEPART, DEFAULT_DEPART)
                ): TimeSelector(),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema, errors=errors)
