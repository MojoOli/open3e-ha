"""Tests for the Vitodens sensor parsing: room sensors without a fitted sensor and the time sensors."""

from __future__ import annotations

import unittest
from datetime import time

from homeassistant.components.sensor import SensorDeviceClass

from custom_components.open3e.definitions.devices import Open3eDevices
from custom_components.open3e.definitions.sensors import SENSORS
from custom_components.open3e.definitions.subfeatures.sensor_status import get_actual_without_sensor_error

VITODENS_SENSORS = {s.key: s for s in SENSORS if s.required_device == Open3eDevices.Vitodens}


class ActualWithoutSensorErrorTest(unittest.TestCase):
    def test_room_sensor_ok(self) -> None:
        payload = '{"Actual": 21.5, "Minimum": 0.0, "Maximum": 50.0, "Average": 0.0, "Error": 0}'
        self.assertEqual(get_actual_without_sensor_error(payload), 21.5)

    def test_room_sensor_not_fitted(self) -> None:
        payload = '{"Actual": 20.0, "Minimum": 0.0, "Maximum": 50.0, "Average": 0.0, "Error": 4}'
        self.assertIsNone(get_actual_without_sensor_error(payload))

    def test_sensor_status_enum(self) -> None:
        ok = '{"Actual": 56.9, "SensorStatus": {"ID": 0, "Text": "no_error"}}'
        missing = '{"Actual": 127.0, "SensorStatus": {"ID": 4, "Text": "not_available"}}'
        self.assertEqual(get_actual_without_sensor_error(ok), 56.9)
        self.assertIsNone(get_actual_without_sensor_error(missing))

    def test_bad_input(self) -> None:
        for payload in ("", "not json", "{}", '{"Actual": "x"}', "21.0", None):
            self.assertIsNone(get_actual_without_sensor_error(payload), payload)

    def test_room_sensors_use_it(self) -> None:
        for number in ("one", "two", "three", "four"):
            description = VITODENS_SENSORS[f"mixer_{number}_circuit_room_temperature_sensor"]
            self.assertIs(description.data_retriever, get_actual_without_sensor_error)


class TimeSensorsTest(unittest.TestCase):
    def test_times_are_not_dates(self) -> None:
        """HA rejects a time of day as the value of a DATE sensor."""
        for key in ("vitodens_device_time", "legionella_protection_start_time"):
            description = VITODENS_SENSORS[key]
            self.assertNotEqual(description.device_class, SensorDeviceClass.DATE, key)
            self.assertEqual(description.data_retriever('"00:30"'), time(0, 30))


if __name__ == "__main__":
    unittest.main()
