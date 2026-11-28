"""Climate platform for open3e."""

from __future__ import annotations

import logging
from typing import Any, cast

from homeassistant.components.climate import ClimateEntity, ClimateEntityFeature, HVACMode, HVACAction
from homeassistant.const import UnitOfTemperature, PRECISION_TENTHS, PRECISION_WHOLE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util.json import json_loads

from custom_components.open3e.definitions.subfeatures.program import Program
from .const import VIESSMANN_TEMP_HEATING_MIN, VIESSMANN_TEMP_HEATING_MAX
from .coordinator import Open3eDataUpdateCoordinator
from .definitions.climate import Open3eClimateEntityDescription, CLIMATE
from .definitions.features import Feature
from .definitions.open3e_data import Open3eDataDevice
from .definitions.subfeatures.circuit_operation import get_actual_temperature
from .definitions.subfeatures.hvac_mode import HvacMode
from .entity import Open3eEntity
from .ha_data import Open3eDataConfigEntry
from .util import map_devices_to_entities

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
        hass: HomeAssistant,
        entry: Open3eDataConfigEntry,
        async_add_entities: AddEntitiesCallback,
) -> None:
    device_climate_map = map_devices_to_entities(
        entry.runtime_data.coordinator,
        CLIMATE
    )

    for device, climates in device_climate_map.items():
        async_add_entities(
            Open3eClimate(
                coordinator=entry.runtime_data.coordinator,
                description=cast(Open3eClimateEntityDescription, climate),
                device=device
            )
            for climate in climates
        )


class Open3eClimate(Open3eEntity, ClimateEntity):
    __current_room_temperature: float | None
    __current_flow_temperature: float | None

    __current_program: Program | None
    __heating_programs: Any | None
    __cooling_programs: Any | None

    entity_description: Open3eClimateEntityDescription

    def __init__(
            self,
            coordinator: Open3eDataUpdateCoordinator,
            description: Open3eClimateEntityDescription,
            device: Open3eDataDevice
    ):
        super().__init__(coordinator, description, device)

        if description.offer_presets:
            self._attr_preset_modes = list(Program)
            self._attr_preset_mode = Program.Normal
        self._attr_hvac_mode = HVACMode.AUTO
        self._attr_hvac_action = HVACAction.IDLE

        self._attr_precision = PRECISION_TENTHS
        self._attr_supported_features = (
                ClimateEntityFeature.TARGET_TEMPERATURE
                | ClimateEntityFeature.TURN_OFF
                | ClimateEntityFeature.TURN_ON
        )
        if description.offer_presets:
            self._attr_supported_features |= ClimateEntityFeature.PRESET_MODE
        self._attr_min_temp = VIESSMANN_TEMP_HEATING_MIN
        self._attr_max_temp = VIESSMANN_TEMP_HEATING_MAX
        self._attr_target_temperature_step = PRECISION_WHOLE
        self._attr_hvac_modes = list(description.hvac_modes)

        self.__current_room_temperature = None
        self.__current_flow_temperature = None

        self.__current_program = None
        self.__heating_programs = None
        self.__cooling_programs = None

    @property
    def available(self):
        """Return True if the current flow temperature
        is not the value which is used when the circuit is not connected
        (-3276.8 on a Vitocal, 127 on a Vitodens)
        """
        return (
                self.__current_flow_temperature is not None
                and self.entity_description.is_flow_temperature_available(self.__current_flow_temperature)
        )

    @property
    def native_temperature_unit(self) -> str:
        """Return the unit the temperatures are reported in."""
        return UnitOfTemperature.CELSIUS

    @property
    def native_current_temperature(self) -> float | None:
        """Return the current temperature."""
        if self.__current_room_temperature is not None and self.__current_room_temperature > -100:
            return self.__current_room_temperature

        return None

    @property
    def preset_mode(self) -> str | None:
        """Return the current preset mode, e.g., home, away, temp.

        Requires ClimateEntityFeature.PRESET_MODE.
        """
        if not self.entity_description.offer_presets:
            return None

        return self.__current_program

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return the active program, if the circuit shows it as attribute instead of as preset."""
        if not self.entity_description.program_attribute:
            return None

        return {"program": self.__current_program}

    @property
    def __is_cooling(self) -> bool:
        """Return True if the circuit is currently in cooling mode."""
        return self._attr_hvac_mode == HVACMode.COOL

    @property
    def __has_target_temperature(self) -> bool:
        """Return True if the active program has a setpoint that can be shown and changed."""
        target_programs = self.entity_description.target_programs
        return target_programs is None or self.__current_program in target_programs

    @property
    def native_target_temperature(self) -> float | None:
        """Return the target temperature of the active program."""
        if self.__current_program is None:
            return None

        if not self.__has_target_temperature:
            return None

        if self.__is_cooling:
            if self.__cooling_programs is None:
                return None

            return self.__cooling_programs[self.__current_program.map_to_api_cooling()]

        if self.__heating_programs is None:
            return None

        return self.__heating_programs[self.__current_program.map_to_api_heating()]

    # HA 2026.11 renamed the temperature API to native_*, the old names stop working in 2027.11.
    # Providing both keeps older HA versions working and newer ones free of deprecation warnings.
    temperature_unit = native_temperature_unit
    current_temperature = native_current_temperature
    target_temperature = native_target_temperature

    def set_preset_mode(self, preset_mode: str) -> None:
        """Setting the preset mode is not possible."""

    async def async_set_temperature(self, **kwargs: Any) -> None:
        """Set new target temperature."""
        temperature = kwargs["temperature"]

        if self.__current_program is None or not self.__has_target_temperature:
            _LOGGER.warning("Cannot set the temperature of %s while program %s is active", self.entity_id,
                            self.__current_program)
            return

        if self.__is_cooling:
            self.__cooling_programs[self.__current_program.map_to_api_cooling()] = temperature

            await self.coordinator.async_set_program_temperature_cooling(
                set_programs_feature_id=self.entity_description.cooling_programs_temperature_feature.id,
                program=self.__current_program,
                temperature=temperature,
                device=self.device
            )
        else:
            self.__heating_programs[self.__current_program.map_to_api_heating()] = temperature

            await self.coordinator.async_set_program_temperature(
                set_programs_feature_id=self.entity_description.programs_temperature_feature.id,
                program=self.__current_program,
                temperature=temperature,
                device=self.device
            )

        # Show the written value right away; the read-back shortly after the write confirms or corrects it.
        self.async_write_ha_state()

    async def async_set_hvac_mode(self, hvac_mode: HVACMode):
        """Set new target hvac mode."""
        mode = HvacMode.from_ha_hvac_mode(hvac_mode)

        if self.entity_description.write_hvac_mode_only:
            await self.coordinator.async_set_hvac_operating_mode(
                mode=mode,
                hvac_mode_feature_id=self.entity_description.hvac_mode_feature.id,
                device=self.device
            )
        else:
            await self.coordinator.async_set_hvac_mode(
                mode=mode,
                hvac_mode_feature_id=self.entity_description.hvac_mode_feature.id,
                device=self.device
            )

        # Show the requested mode right away; the read-back of the operation state confirms or corrects it.
        self._attr_hvac_mode = hvac_mode
        if hvac_mode == HVACMode.OFF:
            self._attr_hvac_action = HVACAction.OFF
        self.async_write_ha_state()

    async def async_on_data(self, feature_id: int):
        """Handle updated data from MQTT."""
        description = self.entity_description

        if self.__is_feature(description.hvac_mode_feature, feature_id):
            operation = description.parse_operation(self.data[feature_id])

            if operation is not None:
                self.__current_program = operation.program
                self._attr_hvac_mode = HvacMode.to_ha_hvac_mode(operation.hvac_mode)

                if operation.hvac_action is not None:
                    self._attr_hvac_action = operation.hvac_action

        elif self.__is_feature(description.compressor_state_feature, feature_id):
            power_state = json_loads(self.data[feature_id])["PowerState"]

            if self._attr_hvac_mode == HvacMode.Off:
                self._attr_hvac_action = HVACAction.OFF
            else:
                if power_state == 0:
                    self._attr_hvac_action = HVACAction.IDLE
                elif self._attr_hvac_mode == HvacMode.Heating:
                    self._attr_hvac_action = HVACAction.HEATING
                elif self._attr_hvac_mode == HvacMode.Cooling:
                    self._attr_hvac_action = HVACAction.COOLING

        elif self.__is_feature(description.flow_temperature_feature, feature_id):
            self.__current_flow_temperature = get_actual_temperature(self.data[feature_id])

        elif self.__is_feature(description.room_temperature_feature, feature_id):
            self.__current_room_temperature = description.parse_room_temperature(self.data[feature_id])

        elif self.__is_feature(description.programs_temperature_feature, feature_id):
            self.__heating_programs = json_loads(self.data[feature_id])

        elif self.__is_feature(description.cooling_programs_temperature_feature, feature_id):
            self.__cooling_programs = json_loads(self.data[feature_id])

        self.async_write_ha_state()

    @staticmethod
    def __is_feature(feature: Feature | None, feature_id: int) -> bool:
        return feature is not None and feature.id == feature_id
