"""Tests for the native temperature API of the climate and water heater entities.

HA 2026.11 renamed the temperature API to native_*, the old names stop working in 2027.11.
See https://github.com/MojoOli/open3e-ha/issues/217.
"""

from __future__ import annotations

import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from homeassistant.const import UnitOfTemperature

from custom_components.open3e.climate import Open3eClimate
from custom_components.open3e.definitions.climate import CLIMATE
from custom_components.open3e.definitions.devices import Open3eDevices
from custom_components.open3e.definitions.water_heater import WATER_HEATER
from custom_components.open3e.water_heater import Open3eWaterHeater

NAMES = ("temperature_unit", "current_temperature", "target_temperature")


def _create(entity_class, description):
    coordinator = SimpleNamespace(
        get_mqtt_topics_for_features=lambda features, device: [],
        hass=SimpleNamespace(config=SimpleNamespace(language="en")),
    )
    device = SimpleNamespace(name="Vitocal", serial_number="123", circuit_names={})
    entity = entity_class(coordinator=coordinator, description=description, device=device)
    entity.async_write_ha_state = lambda: None
    return entity


def _feed(entity, feature_id: int, payload: str) -> None:
    entity.data[feature_id] = payload
    asyncio.run(entity.async_on_data(feature_id))


class ClimateTest(unittest.TestCase):
    def setUp(self) -> None:
        self.description = CLIMATE[0]
        self.climate = _create(Open3eClimate, self.description)

    def test_provides_native_and_old_names(self) -> None:
        # Providing both keeps older HA working and stops the deprecation warnings on newer HA
        for name in NAMES:
            self.assertIn(name, vars(Open3eClimate))
            self.assertIn(f"native_{name}", vars(Open3eClimate))

    def test_temperatures(self) -> None:
        self.assertEqual(self.climate.native_temperature_unit, UnitOfTemperature.CELSIUS)
        self.assertIsNone(self.climate.native_current_temperature)
        self.assertIsNone(self.climate.native_target_temperature)

        _feed(self.climate, self.description.room_temperature_feature.id, '{"Actual": 21.5}')
        _feed(self.climate, self.description.hvac_mode_feature.id, '{"Mode": {"ID": 1}, "State": {"ID": 3}}')
        _feed(
            self.climate,
            self.description.programs_temperature_feature.id,
            '{"Reduced": 18.0, "Standard": 20.0, "Comfort": 22.0}',
        )

        self.assertEqual(self.climate.native_current_temperature, 21.5)
        self.assertEqual(self.climate.current_temperature, 21.5)
        self.assertEqual(self.climate.native_target_temperature, 22.0)
        self.assertEqual(self.climate.target_temperature, 22.0)

    def test_set_temperature_writes_only_the_active_program(self) -> None:
        _feed(self.climate, self.description.hvac_mode_feature.id, '{"Mode": {"ID": 1}, "State": {"ID": 2}}')
        _feed(
            self.climate,
            self.description.programs_temperature_feature.id,
            '{"Reduced": 18.0, "Standard": 20.0, "Comfort": 22.0}',
        )
        calls = []

        async def set_program_temperature(**kwargs):
            calls.append(kwargs)

        self.climate.coordinator.async_set_program_temperature = set_program_temperature
        asyncio.run(self.climate.async_set_temperature(temperature=21.0))

        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]["program"].map_to_api_heating(), "Standard")
        self.assertEqual(self.climate.native_target_temperature, 21.0)


class WaterHeaterTest(unittest.TestCase):
    def setUp(self) -> None:
        self.description = WATER_HEATER[0]
        self.water_heater = _create(Open3eWaterHeater, self.description)

    def test_provides_native_and_old_names(self) -> None:
        for name in NAMES + ("target_temperature_high", "target_temperature_low"):
            self.assertIn(name, vars(Open3eWaterHeater))
            self.assertIn(f"native_{name}", vars(Open3eWaterHeater))

    def test_temperatures(self) -> None:
        self.assertFalse(self.water_heater.available)

        _feed(
            self.water_heater,
            self.description.temperature_feature.id,
            '{"Actual": 48.2, "Minimum": 10.0, "Maximum": 60.0}',
        )
        _feed(self.water_heater, self.description.temperature_target_feature.id, "50.0")

        self.assertTrue(self.water_heater.available)
        self.assertEqual(self.water_heater.native_temperature_unit, UnitOfTemperature.CELSIUS)
        self.assertEqual(self.water_heater.native_current_temperature, 48.2)
        self.assertEqual(self.water_heater.current_temperature, 48.2)
        self.assertEqual(self.water_heater.native_target_temperature, 50.0)
        self.assertEqual(self.water_heater.target_temperature, 50.0)
        self.assertEqual(self.water_heater.native_target_temperature_high, 60.0)
        self.assertEqual(self.water_heater.native_target_temperature_low, 10.0)

    def test_unavailable_sentinel(self) -> None:
        _feed(
            self.water_heater,
            self.description.temperature_feature.id,
            '{"Actual": -3276.8, "Minimum": 10.0, "Maximum": 60.0}',
        )
        _feed(self.water_heater, self.description.temperature_target_feature.id, "50.0")

        self.assertFalse(self.water_heater.available)


class VitodensWaterHeaterTest(unittest.TestCase):
    def setUp(self) -> None:
        self.description = next(
            description for description in WATER_HEATER if description.required_device == Open3eDevices.Vitodens
        )
        self.water_heater = _create(Open3eWaterHeater, self.description)

    def test_temperatures(self) -> None:
        _feed(self.water_heater, self.description.temperature_feature.id, '{"Actual": 47.5, "Unknown": "00"}')
        _feed(self.water_heater, self.description.temperature_target_feature.id, "48.0")

        self.assertTrue(self.water_heater.available)
        self.assertEqual(self.water_heater.native_current_temperature, 47.5)
        self.assertEqual(self.water_heater.native_target_temperature, 48.0)

    def test_unavailable_sentinel(self) -> None:
        _feed(self.water_heater, self.description.temperature_feature.id, '{"Actual": 127.0}')
        _feed(self.water_heater, self.description.temperature_target_feature.id, "48.0")

        self.assertFalse(self.water_heater.available)

    def test_written_target_shows_right_away(self) -> None:
        _feed(self.water_heater, self.description.temperature_target_feature.id, "48.0")
        self.water_heater.coordinator.async_set_hot_water_temperature = AsyncMock()

        asyncio.run(self.water_heater.async_set_temperature(temperature=50))

        self.assertEqual(self.water_heater.native_target_temperature, 50.0)
        self.assertEqual(self.water_heater.target_temperature, 50.0)


if __name__ == "__main__":
    unittest.main()
