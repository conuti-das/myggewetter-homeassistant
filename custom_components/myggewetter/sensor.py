"""Sensors: precipitation sentence, radar nowcast, Mygge meldet, Alltagshilfe."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import UnitOfTime, UnitOfVolumetricFlux
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import MyggeConfigEntry, MyggeCoordinator, MyggeData
from .entity import MyggeEntity

PARALLEL_UPDATES = 0

STREU_STATES = ["streuen", "nicht_noetig", "unklar"]
SCHEIBE_STATES = ["eis", "schnee", "reif", "trocken", "frei", "unklar"]
NOTICE_FIELDS = ("kind", "title", "text", "official", "source", "starts_at", "ends_at", "in_min")


def _nowcast(d: MyggeData) -> dict[str, Any]:
    return d.forecast.get("nowcast") or {}


def _outlook(d: MyggeData) -> dict[str, Any]:
    return d.forecast.get("precip_outlook") or {}


def _radar(d: MyggeData) -> dict[str, Any]:
    return (d.forecast.get("now") or {}).get("radar") or {}


def _streu(d: MyggeData) -> dict[str, Any]:
    return (d.alltag or {}).get("streu") or {}


def _scheibe(d: MyggeData) -> dict[str, Any]:
    return (d.alltag or {}).get("scheibe") or {}


def _enum(value: Any, options: list[str]) -> str | None:
    return value if value in options else None


def _notices_attrs(d: MyggeData) -> dict[str, Any]:
    notices = (d.notices or {}).get("notices") or []
    return {
        "notices": [{k: n.get(k) for k in NOTICE_FIELDS} for n in notices],
        "attribution": (d.notices or {}).get("attribution"),
    }


@dataclass(frozen=True, kw_only=True)
class MyggeSensorDescription(SensorEntityDescription):
    """A sensor that reads one value from the coordinator data."""

    value_fn: Callable[[MyggeData], Any]
    attrs_fn: Callable[[MyggeData], dict[str, Any]] | None = None
    available_fn: Callable[[MyggeData], bool] = lambda _d: True


SENSORS: tuple[MyggeSensorDescription, ...] = (
    MyggeSensorDescription(
        key="precip_outlook",
        translation_key="precip_outlook",
        value_fn=lambda d: _outlook(d).get("text"),
        attrs_fn=lambda d: {
            k: _outlook(d).get(k) for k in ("state", "kind", "in_min", "at", "source")
        },
    ),
    MyggeSensorDescription(
        key="rain_starts_in",
        translation_key="rain_starts_in",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.MINUTES,
        value_fn=lambda d: _nowcast(d).get("starts_in_min"),
    ),
    MyggeSensorDescription(
        key="rain_ends_in",
        translation_key="rain_ends_in",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.MINUTES,
        value_fn=lambda d: _nowcast(d).get("ends_in_min"),
    ),
    MyggeSensorDescription(
        key="radar_precip_intensity",
        translation_key="radar_precip_intensity",
        device_class=SensorDeviceClass.PRECIPITATION_INTENSITY,
        native_unit_of_measurement=UnitOfVolumetricFlux.MILLIMETERS_PER_HOUR,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: _radar(d).get("precip_mm_h"),
        attrs_fn=lambda d: {"radar_time": _radar(d).get("time")},
    ),
    MyggeSensorDescription(
        key="mygge_meldet",
        translation_key="mygge_meldet",
        value_fn=lambda d: (d.notices or {}).get("headline"),
        attrs_fn=_notices_attrs,
        available_fn=lambda d: d.notices is not None,
    ),
    MyggeSensorDescription(
        key="notice_count",
        translation_key="notice_count",
        value_fn=lambda d: len((d.notices or {}).get("notices") or []),
        available_fn=lambda d: d.notices is not None,
    ),
    MyggeSensorDescription(
        key="streu",
        translation_key="streu",
        device_class=SensorDeviceClass.ENUM,
        options=STREU_STATES,
        value_fn=lambda d: _enum(_streu(d).get("state"), STREU_STATES),
        attrs_fn=lambda d: {
            k: _streu(d).get(k)
            for k in ("title", "text", "reason", "starts_at", "window_start", "window_end")
        },
        available_fn=lambda d: d.alltag is not None,
    ),
    MyggeSensorDescription(
        key="scheibe",
        translation_key="scheibe",
        device_class=SensorDeviceClass.ENUM,
        options=SCHEIBE_STATES,
        value_fn=lambda d: _enum(_scheibe(d).get("state"), SCHEIBE_STATES),
        attrs_fn=lambda d: {
            k: _scheibe(d).get(k)
            for k in ("title", "text", "extra_min", "depart_at", "temp_5cm_c", "dew_spread_k")
        },
        available_fn=lambda d: d.alltag is not None,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MyggeConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the sensors."""
    coordinator = entry.runtime_data
    async_add_entities(MyggeSensor(coordinator, desc) for desc in SENSORS)


class MyggeSensor(MyggeEntity, SensorEntity):
    """One value from the MyggeWetter API."""

    entity_description: MyggeSensorDescription

    def __init__(self, coordinator: MyggeCoordinator, description: MyggeSensorDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def available(self) -> bool:
        return super().available and self.entity_description.available_fn(self.coordinator.data)

    @property
    def native_value(self) -> Any:
        value = self.entity_description.value_fn(self.coordinator.data)
        if isinstance(value, str):
            return value[:255]  # HA state limit
        return value

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self.entity_description.attrs_fn is None:
            return None
        return self.entity_description.attrs_fn(self.coordinator.data)
