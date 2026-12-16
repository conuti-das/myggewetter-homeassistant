"""Binary sensors: raining now (radar), official DWD warning in force."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import MyggeConfigEntry, MyggeCoordinator, MyggeData
from .entity import MyggeEntity

PARALLEL_UPDATES = 0


def _official(d: MyggeData) -> list[dict[str, Any]]:
    return [n for n in (d.notices or {}).get("notices") or [] if n.get("official")]


@dataclass(frozen=True, kw_only=True)
class MyggeBinaryDescription(BinarySensorEntityDescription):
    """A binary sensor that reads one flag from the coordinator data."""

    is_on_fn: Callable[[MyggeData], bool | None]
    attrs_fn: Callable[[MyggeData], dict[str, Any]] | None = None
    available_fn: Callable[[MyggeData], bool] = lambda _d: True


BINARY_SENSORS: tuple[MyggeBinaryDescription, ...] = (
    MyggeBinaryDescription(
        key="raining",
        translation_key="raining",
        device_class=BinarySensorDeviceClass.MOISTURE,
        is_on_fn=lambda d: (d.forecast.get("nowcast") or {}).get("rain_now"),
    ),
    MyggeBinaryDescription(
        key="dwd_warning",
        translation_key="dwd_warning",
        device_class=BinarySensorDeviceClass.SAFETY,
        is_on_fn=lambda d: bool(_official(d)),
        attrs_fn=lambda d: {
            "warnings": [
                {
                    k: n.get(k)
                    for k in ("title", "text", "severity", "color", "starts_at", "ends_at")
                }
                for n in _official(d)
            ]
        },
        available_fn=lambda d: d.notices is not None,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MyggeConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the binary sensors."""
    coordinator = entry.runtime_data
    async_add_entities(MyggeBinarySensor(coordinator, desc) for desc in BINARY_SENSORS)


class MyggeBinarySensor(MyggeEntity, BinarySensorEntity):
    """One flag from the MyggeWetter API."""

    entity_description: MyggeBinaryDescription

    def __init__(self, coordinator: MyggeCoordinator, description: MyggeBinaryDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def available(self) -> bool:
        return super().available and self.entity_description.available_fn(self.coordinator.data)

    @property
    def is_on(self) -> bool | None:
        return self.entity_description.is_on_fn(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self.entity_description.attrs_fn is None:
            return None
        return self.entity_description.attrs_fn(self.coordinator.data)
