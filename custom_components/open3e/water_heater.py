"""Water heater platform for open3e."""

from __future__ import annotations

from typing import Any, cast

from homeassistant.components.water_heater import WaterHeaterEntity, WaterHeaterEntityFeature
from homeassistant.const import UnitOfTemperature, PRECISION_TENTHS
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util.json import json_loads

from custom_components.open3e.definitions.subfeatures.dmw_mode import DmwMode
from .const import VIESSMANN_TEMP_DHW_MIN, \
    VIESSMANN_TEMP_DHW_MAX, VIESSMANN_UNAVAILABLE_VALUE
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
        self._attr_current_operation = DmwMode.Eco.to_ha_preset_mode()
        self._attr_operation_list = [
            DmwMode.Eco.to_ha_preset_mode(),
            DmwMode.Comfort.to_ha_preset_mode(),
            DmwMode.Off.to_ha_preset_mode()
        ]
        self._attr_precision = PRECISION_TENTHS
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
        """Return True if entity has a target and current temperature and they are higher than -3276.8"""
        return (
                self.__target_temperature is not None and
                self.__target_temperature > VIESSMANN_UNAVAILABLE_VALUE and
                self.__current_temperature is not None and
                self.__current_temperature > VIESSMANN_UNAVAILABLE_VALUE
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
        match feature_id:
            case self.entity_description.temperature_feature.id:
                temperature_state = json_loads(self.data[feature_id])

                self.__current_temperature = float(temperature_state["Actual"])
                self.__target_temperature_high = float(temperature_state["Maximum"])
                self.__target_temperature_low = float(temperature_state["Minimum"])

            case self.entity_description.temperature_target_feature.id:
                self.__target_temperature = float(self.data[feature_id])

            case self.entity_description.state_feature.id:
                state_data = json_loads(self.data[feature_id])["State"]
                if isinstance(state_data, dict):
                    self.__currently_on = state_data.get("ID") == 1
                else:
                    self.__currently_on = state_data == 1

            case self.entity_description.efficiency_mode_feature.id:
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

    @property
    def current_operation(self) -> str | None:
        """Return current operation ie. eco, electric, performance, ..."""
        if not self.__currently_on:
            return DmwMode.Off.to_ha_preset_mode()
        elif self.__current_efficiency_mode == 0:
            return DmwMode.Eco.to_ha_preset_mode()
        else:
            return DmwMode.Comfort.to_ha_preset_mode()

    async def async_set_operation_mode(self, operation_mode: str) -> None:
        """Set new target operation mode."""
        await self.coordinator.async_set_hot_water_mode(
            mode=DmwMode.from_ha_preset_mode(operation_mode),
            dmw_state_feature_id=self.entity_description.state_feature.id,
            dmw_efficiency_mode_feature_id=self.entity_description.efficiency_mode_feature.id,
            device=self.device
        )
