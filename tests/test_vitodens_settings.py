"""Tests for the mixing valve and the read-only settings of the Vitodens."""

from __future__ import annotations

import unittest

from custom_components.open3e.definitions.binary_sensors import BINARY_SENSORS
from custom_components.open3e.definitions.devices import Open3eDevices
from custom_components.open3e.definitions.sensors import SENSORS

SENSORS_BY_KEY = {s.key: s for s in SENSORS if s.required_device == Open3eDevices.Vitodens}
BINARY_SENSORS_BY_KEY = {s.key: s for s in BINARY_SENSORS if s.required_device == Open3eDevices.Vitodens}

BURNER = '{"State": 1, "unknown": "04", "BurnerOffMinTime": 20.0, "BurnerOffMaxTime": 30.0, "IntegralValue": 500.0}'
RAISE = '{"TemperatureHigh": -5.0, "TemperatureLow": -14.0, "Unknown": "000001"}'
LIMITS = '{"Minimum": 20.0, "Maximum": 50.0, "Unknown": "000000000000"}'


class SettingsTest(unittest.TestCase):
    def _check(self, key: str, feature_id: int, payload: str, value: float) -> None:
        description = SENSORS_BY_KEY[key]
        with self.subTest(key=key):
            self.assertEqual([f.id for f in description.poll_data_features], [feature_id])
            self.assertEqual(description.data_retriever(payload), value)
            self.assertFalse(description.entity_registry_enabled_default)

    def test_device_settings(self) -> None:
        self._check("central_heating_maximum_output", 596, "100", 100.0)
        self._check("domestic_hot_water_maximum_output", 597, "80", 80.0)
        self._check("burner_minimum_pause", 1606, BURNER, 20.0)
        self._check("burner_integral_threshold", 1606, BURNER, 50.0)
        self._check("reduced_room_temperature_raise_start", 1139, RAISE, -5.0)
        self._check("reduced_room_temperature_raise_end", 1139, RAISE, -14.0)

    def test_bad_input(self) -> None:
        for key in ("central_heating_maximum_output", "burner_minimum_pause", "burner_integral_threshold",
                    "reduced_room_temperature_raise_start", "mixer_two_circuit_three_way_valve_position_percent"):
            for payload in ("", "x", "{}", "null", '"0100"', None):
                if key == "central_heating_maximum_output" and payload == '"0100"':
                    continue  # a number in quotes is still a number
                with self.subTest(key=key, payload=payload):
                    self.assertIsNone(SENSORS_BY_KEY[key].data_retriever(payload))

    def test_circuit_settings(self) -> None:
        for circuit, number in ((2, "two"), (3, "three"), (4, "four")):
            valve = f"mixer_{number}_circuit_three_way_valve_position_percent"
            self._check(valve, 474 + circuit, '{"Setpoint": 42.0, "Actual": 41.0}', 41.0)
            self._check(f"flow_temperature_circuit{circuit}_minimum", 1191 + circuit, LIMITS, 20.0)
            self._check(f"flow_temperature_circuit{circuit}_maximum", 1191 + circuit, LIMITS, 50.0)
            summer = f"mixer_{number}_circuit_summer_saving"
            self._check(f"{summer}_temperature", 1394 + circuit, '{"State": 1, "Temperature": 25.0}', 25.0)
            description = BINARY_SENSORS_BY_KEY[summer]
            self.assertEqual([f.id for f in description.poll_data_features], [1394 + circuit])
            self.assertFalse(description.entity_registry_enabled_default)
            for key in (valve, f"flow_temperature_circuit{circuit}_minimum", f"{summer}_temperature"):
                self.assertEqual(SENSORS_BY_KEY[key].circuit, circuit)
                self.assertEqual([c.name for c in SENSORS_BY_KEY[key].required_capabilities], [f"Circuit{circuit}"])


if __name__ == "__main__":
    unittest.main()
