"""Water heater platform for open3e."""

from __future__ import annotations

from typing import Any, cast

from homeassistant.components.water_heater import WaterHeaterEntity, WaterHeaterEntityFeature
from homeassistant.const import UnitOfTemperature, PRECISION_TENTHS
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util.json import json_loads

from custom_components.open3e.definitions.subfeatures.dmw_mode import DmwMode
from .const import VIESSMANN_TEMP_DHW_MIN, VIESSMANN_TEMP_DHW_MAX
from .coordinator import Open3eDataUpdateCoordinator
from .definitions.open3e_data import Open3eDataDevice
from .definitions.water_heater import WATER_HEATER, Open3eWaterHeaterEntityDescription
from .entity import Open3eEntity
from .ha_data import Open3eDataConfigEntry
from .util import map_devices_to_entities


async def async_setup_entry(
        hass: HomeAssistant,
        entry: Open3eDataConfigEntry,
        async_add_entities: AddEntitiesCallback,
) -> None:
    device_water_heater_map = map_devices_to_entities(
        entry.runtime_data.coordinator,
        WATER_HEATER
    )

    # Add entities for each device
    for device, water_heaters in device_water_heater_map.items():
        async_add_entities(
            Open3eWaterHeater(
                coordinator=entry.runtime_data.coordinator,
                description=cast(Open3eWaterHeaterEntityDescription, wh),
                device=device
            )
            for wh in water_heaters
        )


class Open3eWaterHeater(Open3eEntity, WaterHeaterEntity):
    """Open3e Water Heater"""
    entity_description: Open3eWaterHeaterEntityDescription

    __currently_on: bool
    __current_efficiency_mode: int
    __current_temperature: float | None
    __target_temperature: float | None
    __target_temperature_high: float | None
    __target_temperature_low: float | None

    def __init__(
            self,
            coordinator: Open3eDataUpdateCoordinator,
            description: Open3eWaterHeaterEntityDescription,
            device: Open3eDataDevice
    ):
        super().__init__(coordinator, description, device)
        self._attr_current_operation = description.operation_modes[0].to_ha_preset_mode()
        self._attr_operation_list = [mode.to_ha_preset_mode() for mode in description.operation_modes]
        self._attr_precision = PRECISION_TENTHS
        self._attr_target_temperature_step = description.target_temperature_step
        self._attr_supported_features = (
                WaterHeaterEntityFeature.TARGET_TEMPERATURE
                | WaterHeaterEntityFeature.OPERATION_MODE
        )
        self._attr_min_temp = VIESSMANN_TEMP_DHW_MIN
        self._attr_max_temp = VIESSMANN_TEMP_DHW_MAX

        self.__currently_on = True
        self.__current_efficiency_mode = 0
        self.__current_temperature = None
        self.__target_temperature = None
        self.__target_temperature_high = None
        self.__target_temperature_low = None

    @property
    def available(self):
        """Return True if entity has a target and current temperature that are real readings
        (not -3276.8 on a Vitocal or 127 on a Vitodens)"""
        is_available = self.entity_description.is_temperature_available
        return (
                self.__target_temperature is not None and
                is_available(self.__target_temperature) and
                self.__current_temperature is not None and
                is_available(self.__current_temperature)
        )

    @property
    def native_temperature_unit(self) -> str:
        """Return the unit the temperatures are reported in."""
        return UnitOfTemperature.CELSIUS

    @property
    def native_current_temperature(self) -> float | None:
        """Return the current hot water temperature."""
        return self.__current_temperature

    @property
    def native_target_temperature(self) -> float | None:
        """Return the hot water target temperature."""
        return self.__target_temperature

    @property
    def native_target_temperature_high(self) -> float | None:
        """Return the maximum hot water temperature."""
        return self.__target_temperature_high

    @property
    def native_target_temperature_low(self) -> float | None:
        """Return the minimum hot water temperature."""
        return self.__target_temperature_low

    # HA 2026.11 renamed the temperature API to native_*, the old names stop working in 2027.11.
    # Providing both keeps older HA versions working and newer ones free of deprecation warnings.
    temperature_unit = native_temperature_unit
    current_temperature = native_current_temperature
    target_temperature = native_target_temperature
    target_temperature_high = native_target_temperature_high
    target_temperature_low = native_target_temperature_low

    async def async_on_data(self, feature_id: int):
        """Handle updated data from MQTT."""
        description = self.entity_description

        if feature_id == description.temperature_feature.id:
            if description.parse_current_temperature is not None:
                self.__current_temperature = description.parse_current_temperature(self.data[feature_id])
            else:
                temperature_state = json_loads(self.data[feature_id])

                self.__current_temperature = float(temperature_state["Actual"])
                self.__target_temperature_high = float(temperature_state["Maximum"])
                self.__target_temperature_low = float(temperature_state["Minimum"])

        elif feature_id == description.temperature_target_feature.id:
            self.__target_temperature = float(self.data[feature_id])

        elif feature_id == description.state_feature.id:
            currently_on = description.is_on(self.data[feature_id])
            if currently_on is not None:
                self.__currently_on = currently_on

        elif description.efficiency_mode_feature is not None and feature_id == description.efficiency_mode_feature.id:
            self.__current_efficiency_mode = int(self.data[feature_id])

        self.async_write_ha_state()

    async def async_set_temperature(self, **kwargs: Any) -> None:
        """Set new target temperature."""
        temperature = kwargs["temperature"]
        await self.coordinator.async_set_hot_water_temperature(
            feature_id=self.entity_description.temperature_target_feature.id,
            temperature=temperature,
            device=self.device
        )
        # Show the written value right away; the read-back shortly after the write confirms or corrects it.
        self.__target_temperature = float(temperature)
        self.async_write_ha_state()

    @property
    def current_operation(self) -> str | None:
        """Return current operation ie. eco, electric, performance, ..."""
        if not self.__currently_on:
            return DmwMode.Off.to_ha_preset_mode()
        elif DmwMode.Gas in self.entity_description.operation_modes:
            return DmwMode.Gas.to_ha_preset_mode()
        elif self.__current_efficiency_mode == 0:
            return DmwMode.Eco.to_ha_preset_mode()
        else:
            return DmwMode.Comfort.to_ha_preset_mode()

    async def async_set_operation_mode(self, operation_mode: str) -> None:
        """Set new target operation mode."""
        efficiency_mode_feature = self.entity_description.efficiency_mode_feature

        mode = DmwMode.from_ha_preset_mode(operation_mode)

        await self.coordinator.async_set_hot_water_mode(
            mode=mode,
            dmw_state_feature_id=self.entity_description.state_feature.id,
            dmw_efficiency_mode_feature_id=efficiency_mode_feature.id if efficiency_mode_feature is not None else None,
            device=self.device
        )

        # Show the requested operation right away; the read-back confirms or corrects it.
        if mode is not None:
            self.__currently_on = mode != DmwMode.Off
            if mode == DmwMode.Eco:
                self.__current_efficiency_mode = 0
            elif mode == DmwMode.Comfort:
                self.__current_efficiency_mode = 2
            self.async_write_ha_state()
