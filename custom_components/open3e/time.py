"""Time platform for open3e."""

from __future__ import annotations

from datetime import time
from typing import cast

from homeassistant.components.time import TimeEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import Open3eDataUpdateCoordinator
from .definitions.open3e_data import Open3eDataDevice
from .definitions.time import Open3eTimeEntityDescription, TIMES
from .entity import Open3eEntity
from .ha_data import Open3eDataConfigEntry
from .util import map_devices_to_entities


async def async_setup_entry(
        hass: HomeAssistant,
        entry: Open3eDataConfigEntry,
        async_add_entities: AddEntitiesCallback,
) -> None:
    device_time_map = map_devices_to_entities(
        entry.runtime_data.coordinator,
        TIMES
    )

    for device, times in device_time_map.items():
        async_add_entities(
            Open3eTime(
                coordinator=entry.runtime_data.coordinator,
                description=cast(Open3eTimeEntityDescription, description),
                device=device
            )
            for description in times
        )


class Open3eTime(Open3eEntity, TimeEntity):
    entity_description: Open3eTimeEntityDescription

    def __init__(
            self,
            coordinator: Open3eDataUpdateCoordinator,
            description: Open3eTimeEntityDescription,
            device: Open3eDataDevice
    ):
        super().__init__(coordinator, description, device)
        self._attr_native_value = None

    @property
    def available(self):
        """Return True if entity is available."""
        return self._attr_native_value is not None

    async def async_set_value(self, value: time) -> None:
        """Set new value."""
        if self.entity_description.set_value is None:
            return

        await self.entity_description.set_value(value, self.device, self.coordinator)
        # Show the written value right away; the read-back shortly after the write confirms or corrects it.
        self._attr_native_value = value.replace(second=0, microsecond=0)
        self.async_write_ha_state()

    async def async_on_data(self, feature_id: int) -> None:
        """Handle updated data from MQTT."""
        if self.entity_description.get_value is None:
            return

        self._attr_native_value = self.entity_description.get_value(self.data[feature_id])
        self.async_write_ha_state()
