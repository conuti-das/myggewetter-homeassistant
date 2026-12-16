"""Weather entity: now, 48 hours (MOSMIX_S) and about 10 days (MOSMIX_L)."""

from __future__ import annotations

from datetime import date, datetime, time
from typing import Any
from zoneinfo import ZoneInfo

from homeassistant.components.weather import (
    ATTR_CONDITION_CLEAR_NIGHT,
    ATTR_CONDITION_CLOUDY,
    ATTR_CONDITION_FOG,
    ATTR_CONDITION_HAIL,
    ATTR_CONDITION_LIGHTNING_RAINY,
    ATTR_CONDITION_PARTLYCLOUDY,
    ATTR_CONDITION_POURING,
    ATTR_CONDITION_RAINY,
    ATTR_CONDITION_SNOWY,
    ATTR_CONDITION_SNOWY_RAINY,
    ATTR_CONDITION_SUNNY,
    Forecast,
    WeatherEntity,
    WeatherEntityFeature,
)
from homeassistant.const import (
    UnitOfLength,
    UnitOfPrecipitationDepth,
    UnitOfPressure,
    UnitOfSpeed,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import LOCAL_TZ
from .coordinator import MyggeConfigEntry, MyggeCoordinator
from .entity import MyggeEntity

PARALLEL_UPDATES = 0

#: MyggeWetter display conditions (backend app/mosmix/conditions.py) -> HA.
CONDITION_MAP: dict[str, str] = {
    "clear": ATTR_CONDITION_SUNNY,
    "partly_cloudy": ATTR_CONDITION_PARTLYCLOUDY,
    "cloudy": ATTR_CONDITION_CLOUDY,
    "fog": ATTR_CONDITION_FOG,
    "drizzle": ATTR_CONDITION_RAINY,
    "showers": ATTR_CONDITION_RAINY,
    "rain": ATTR_CONDITION_RAINY,
    "heavy_rain": ATTR_CONDITION_POURING,
    "snow_showers": ATTR_CONDITION_SNOWY,
    "snow": ATTR_CONDITION_SNOWY,
    "sleet": ATTR_CONDITION_SNOWY_RAINY,
    "freezing_rain": ATTR_CONDITION_SNOWY_RAINY,
    "hail": ATTR_CONDITION_HAIL,
    "thunderstorm": ATTR_CONDITION_LIGHTNING_RAINY,
}


def ha_condition(condition: str | None, is_day: bool = True) -> str | None:
    """Map one MyggeWetter condition; clear at night becomes clear-night."""
    if condition is None:
        return None
    mapped = CONDITION_MAP.get(condition)
    if mapped == ATTR_CONDITION_SUNNY and not is_day:
        return ATTR_CONDITION_CLEAR_NIGHT
    return mapped


def hourly_forecast(data: dict[str, Any]) -> list[Forecast]:
    """hours[] -> HA forecast. `time` is the end of the hour, as in the API."""
    out: list[Forecast] = []
    for h in data.get("hours") or []:
        out.append(
            Forecast(
                datetime=h["time"],
                condition=ha_condition(h.get("condition"), h.get("is_day", True)),
                native_temperature=h.get("temperature_c"),
                native_apparent_temperature=h.get("feels_like_c"),
                native_dew_point=h.get("dew_point_c"),
                native_precipitation=h.get("precip_mm"),
                precipitation_probability=h.get("precip_prob_pct"),
                native_wind_speed=h.get("wind_kmh"),
                native_wind_gust_speed=h.get("gust_kmh"),
                wind_bearing=h.get("wind_dir_deg"),
                native_pressure=h.get("pressure_hpa"),
                humidity=h.get("rel_humidity_pct"),
                cloud_coverage=h.get("cloud_pct"),
                is_daytime=h.get("is_day"),
            )
        )
    return out


def daily_forecast(data: dict[str, Any]) -> list[Forecast]:
    """days[] -> HA forecast, one entry per local (German) day at midnight."""
    tz = ZoneInfo(LOCAL_TZ)
    out: list[Forecast] = []
    for d in data.get("days") or []:
        start = datetime.combine(date.fromisoformat(d["date"]), time(0), tzinfo=tz)
        out.append(
            Forecast(
                datetime=start.isoformat(),
                condition=ha_condition(d.get("condition")),
                native_temperature=d.get("temp_max_c"),
                native_templow=d.get("temp_min_c"),
                native_precipitation=d.get("precip_mm"),
                precipitation_probability=d.get("precip_prob_24h_pct"),
                native_wind_speed=d.get("wind_max_kmh"),
                native_wind_gust_speed=d.get("gust_max_kmh"),
                cloud_coverage=d.get("cloud_mean_pct"),
                humidity=d.get("rel_humidity_mean_pct"),
            )
        )
    return out


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MyggeConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the weather entity."""
    async_add_entities([MyggeWeather(entry.runtime_data)])


class MyggeWeather(MyggeEntity, WeatherEntity):
    """MyggeWetter for one place."""

    _attr_name = None  # the entity is the device: weather.<place>
    _attr_native_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_native_wind_speed_unit = UnitOfSpeed.KILOMETERS_PER_HOUR
    _attr_native_precipitation_unit = UnitOfPrecipitationDepth.MILLIMETERS
    _attr_native_pressure_unit = UnitOfPressure.HPA
    _attr_native_visibility_unit = UnitOfLength.KILOMETERS
    _attr_supported_features = (
        WeatherEntityFeature.FORECAST_HOURLY | WeatherEntityFeature.FORECAST_DAILY
    )

    def __init__(self, coordinator: MyggeCoordinator) -> None:
        super().__init__(coordinator, "weather")

    @property
    def _forecast(self) -> dict[str, Any]:
        return self.coordinator.data.forecast

    @property
    def _now(self) -> dict[str, Any]:
        return self._forecast.get("now") or {}

    @property
    def _hour(self) -> dict[str, Any]:
        """The hour entry that matches `now` (for values `now` does not carry)."""
        hours = self._forecast.get("hours") or []
        when = self._now.get("time")
        for h in hours:
            if h.get("time") == when:
                return h
        return hours[0] if hours else {}

    @property
    def attribution(self) -> str | None:
        return self._forecast.get("attribution")

    @property
    def condition(self) -> str | None:
        return ha_condition(self._now.get("condition"), self._now.get("is_day", True))

    @property
    def native_temperature(self) -> float | None:
        return self._now.get("temperature_c")

    @property
    def native_apparent_temperature(self) -> float | None:
        return self._hour.get("feels_like_c")

    @property
    def native_dew_point(self) -> float | None:
        return self._now.get("dew_point_c")

    @property
    def humidity(self) -> float | None:
        return self._hour.get("rel_humidity_pct")

    @property
    def native_pressure(self) -> float | None:
        return self._hour.get("pressure_hpa")

    @property
    def native_wind_speed(self) -> float | None:
        return self._now.get("wind_kmh")

    @property
    def native_wind_gust_speed(self) -> float | None:
        return self._now.get("gust_kmh")

    @property
    def wind_bearing(self) -> float | None:
        return self._now.get("wind_dir_deg")

    @property
    def cloud_coverage(self) -> float | None:
        return self._now.get("cloud_pct")

    @property
    def native_visibility(self) -> float | None:
        meters = self._hour.get("visibility_m")
        return None if meters is None else round(meters / 1000, 1)

    async def async_forecast_hourly(self) -> list[Forecast] | None:
        return hourly_forecast(self._forecast)

    async def async_forecast_daily(self) -> list[Forecast] | None:
        return daily_forecast(self._forecast)

    @callback
    def _handle_coordinator_update(self) -> None:
        super()._handle_coordinator_update()
        # Cards that subscribed to the forecast get the new one too.
        self.coordinator.config_entry.async_create_task(
            self.hass, self.async_update_listeners(None)
        )
