"""Sensor platform for open3e."""

from __future__ import annotations

from datetime import datetime
from typing import Any, cast

import voluptuous as vol
from homeassistant.components.sensor import SensorEntity, SensorDeviceClass
from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_platform
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_time_change
from homeassistant.util import dt as dt_util

from .const import DOMAIN, VIESSMANN_UNAVAILABLE_VALUE

from .coordinator import Open3eDataUpdateCoordinator
from .definitions.open3e_data import Open3eDataDevice
from .definitions.schedule_sensors import SCHEDULE_SENSORS, Open3eScheduleSensorEntityDescription
from .definitions.sensors import Open3eSensorEntityDescription, DERIVED_SENSORS, Open3eDerivedSensorEntityDescription
from .definitions.sensors import SENSORS
from .entity import Open3eEntity
from .definitions.subfeatures.time_schedule import (
    MAX_PHASES,
    WEEKDAYS,
    ScheduleDay,
    ScheduleValidationError,
    active_mode_label,
    build_schedule_payload,
    mode_options,
    parse_schedule_day,
)
from .ha_data import Open3eDataConfigEntry
from .util import map_devices_to_entities

SERVICE_SET_SCHEDULE = "set_schedule"
SET_SCHEDULE_SCHEMA = {
    vol.Required("day"): vol.In(WEEKDAYS),
    vol.Required("phases"): vol.All(
        cv.ensure_list,
        [
            vol.Schema(
                {
                    vol.Required("start"): cv.string,
                    vol.Required("stop"): cv.string,
                    vol.Required("mode"): vol.Coerce(int),
                }
            )
        ],
    ),
}


async def _async_set_schedule(entity: Open3eEntity, call: ServiceCall) -> None:
    if not isinstance(entity, Open3eScheduleSensor):
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="schedule_unsupported_entity",
            translation_placeholders={"entity_id": entity.entity_id},
        )
    await entity.async_set_schedule(call.data["day"], call.data["phases"])


async def async_setup_entry(
        hass: HomeAssistant,
        entry: Open3eDataConfigEntry,
        async_add_entities: AddEntitiesCallback,
) -> None:
    device_sensor_map = map_devices_to_entities(
        entry.runtime_data.coordinator,
        SENSORS
    )

    for device, sensors in device_sensor_map.items():
        async_add_entities(
            Open3eSensor(
                coordinator=entry.runtime_data.coordinator,
                description=cast(Open3eSensorEntityDescription, sensor),
                device=device
            )
            for sensor in sensors
        )

    device_derived_sensor_map = map_devices_to_entities(
        entry.runtime_data.coordinator,
        DERIVED_SENSORS
    )

    for device, sensors in device_derived_sensor_map.items():
        async_add_entities(
            Open3eDerivedSensor(
                coordinator=entry.runtime_data.coordinator,
                description=cast(Open3eDerivedSensorEntityDescription, sensor),
                device=device
            )
            for sensor in sensors
        )

    device_schedule_map = map_devices_to_entities(
        entry.runtime_data.coordinator,
        SCHEDULE_SENSORS
    )

    for device, schedules in device_schedule_map.items():
        async_add_entities(
            Open3eScheduleSensor(
                coordinator=entry.runtime_data.coordinator,
                description=cast(Open3eScheduleSensorEntityDescription, schedule),
                device=device
            )
            for schedule in schedules
        )

    entity_platform.async_get_current_platform().async_register_entity_service(
        SERVICE_SET_SCHEDULE,
        SET_SCHEDULE_SCHEMA,
        _async_set_schedule,
    )


class Open3eSensor(Open3eEntity, SensorEntity):
    entity_description: Open3eSensorEntityDescription

    def __init__(
            self,
            coordinator: Open3eDataUpdateCoordinator,
            description: Open3eSensorEntityDescription,
            device: Open3eDataDevice
    ):
        super().__init__(coordinator, description, device)

    @property
    def available(self):
        """Return True if entity is available."""
        if self._attr_native_value is None:
            return False

        if isinstance(self._attr_native_value, (int, float)):
            if self.entity_description.device_class == SensorDeviceClass.TEMPERATURE and self._attr_native_value <= VIESSMANN_UNAVAILABLE_VALUE:
                return False

        return True

    async def async_on_data(self, feature_id: int) -> None:
        """Handle updated data from MQTT."""
        self._attr_native_value = self.__filter_data(self.data[feature_id])
        self.async_write_ha_state()

    def __filter_data(self, data: Any):
        return self.entity_description.data_retriever(data)


class Open3eDerivedSensor(Open3eEntity, SensorEntity):
    entity_description: Open3eDerivedSensorEntityDescription

    def __init__(
            self,
            coordinator: Open3eDataUpdateCoordinator,
            description: Open3eDerivedSensorEntityDescription,
            device: Open3eDataDevice
    ):
        super().__init__(coordinator, description, device)
        # store a temporary buffer for incoming feature data
        self.__pending_data: dict[int, Any] = {}

    @property
    def available(self) -> bool:
        """Return True if entity is available."""
        return self._attr_native_value is not None

    async def async_on_data(self, feature_id: int) -> None:
        """Handle updated data from MQTT."""
        # store the raw data in the buffer
        self.__pending_data[feature_id] = self.data[feature_id]

        # check if we have all required features
        required_features = self.entity_description.poll_data_features or []

        if all(feature.id in self.__pending_data for feature in required_features):
            # apply all data_retrievers to transform the data
            transformed_values = [
                retriever(self.__pending_data[feature.id])
                for retriever, feature in zip(
                    self.entity_description.data_retrievers or [],
                    required_features
                )
            ]

            # compute the derived value
            if self.entity_description.compute_value:
                self._attr_native_value = self.entity_description.compute_value(*transformed_values)
            else:
                self._attr_native_value = transformed_values[0] if transformed_values else None

            # write the state to HA and reset state
            self.async_write_ha_state()
            self.__pending_data = {}


class Open3eScheduleSensor(Open3eEntity, SensorEntity):
    """Weekly time schedule: the state is the level active right now, the phases of each day are attributes."""

    entity_description: Open3eScheduleSensorEntityDescription
    # Only the active level goes to the recorder; the phases of all seven days would be stored on every change.
    _unrecorded_attributes = frozenset({"kind", "max_phases", "modes", *WEEKDAYS})

    def __init__(
            self,
            coordinator: Open3eDataUpdateCoordinator,
            description: Open3eScheduleSensorEntityDescription,
            device: Open3eDataDevice
    ):
        super().__init__(coordinator, description, device)
        self.__days: list[ScheduleDay | None] = [None] * len(WEEKDAYS)

    @property
    def available(self) -> bool:
        """Return True once at least one weekday has been received."""
        return any(day is not None for day in self.__days)

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        # The active level changes with the time of day, not only with new data.
        self.async_on_remove(async_track_time_change(self.hass, self.__on_minute, second=0))

    @callback
    def __on_minute(self, _: datetime) -> None:
        self.__update_state()
        self.async_write_ha_state()

    async def async_on_data(self, feature_id: int) -> None:
        """Handle updated data from MQTT."""
        for index, feature in enumerate(self.entity_description.day_features):
            if feature.id == feature_id:
                self.__days[index] = parse_schedule_day(self.data[feature_id])
        self.__update_state()
        self.async_write_ha_state()

    def __update_state(self) -> None:
        now = dt_util.now()
        self._attr_native_value = active_mode_label(
            self.entity_description.schedule_kind,
            self.__days[now.weekday()],
            now
        )
        self._attr_extra_state_attributes = {
            "kind": str(self.entity_description.schedule_kind),
            "max_phases": MAX_PHASES,
            "modes": mode_options(self.entity_description.schedule_kind),
            **{
                weekday: day.as_attribute() if day is not None else None
                for weekday, day in zip(WEEKDAYS, self.__days)
            },
        }

    async def async_set_schedule(self, day: str, phases: list[dict[str, Any]]) -> None:
        """Replace the phases of one weekday."""
        index = WEEKDAYS.index(day)
        current = self.__days[index]
        if current is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="schedule_day_unknown",
                translation_placeholders={"day": day},
            )
        try:
            payload = build_schedule_payload(self.entity_description.schedule_kind, phases, current)
        except ScheduleValidationError as error:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key=error.translation_key,
                translation_placeholders=error.placeholders,
            ) from error

        await self.coordinator.async_set_schedule(
            self.entity_description.day_features[index].id,
            payload,
            self.device
        )
