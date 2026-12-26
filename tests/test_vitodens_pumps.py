"""Tests for the pump sensors of the Vitodens heating circuits."""

from __future__ import annotations

import unittest

from custom_components.open3e.definitions.binary_sensors import BINARY_SENSORS
from custom_components.open3e.definitions.devices import Open3eDevices
from custom_components.open3e.definitions.subfeatures.circuit_pump import is_circuit_pump_running

VITODENS_BINARY_SENSORS = {s.key: s for s in BINARY_SENSORS if s.required_device == Open3eDevices.Vitodens}


class CircuitPumpTest(unittest.TestCase):
    def test_running(self) -> None:
        self.assertIs(is_circuit_pump_running(
            '{"TargetPowerState": 1, "TargetValue": 45.0, "PowerState": 1, "ErrorState": 0, "ActualValue": 100.0}'), True)

    def test_stopped(self) -> None:
        self.assertIs(is_circuit_pump_running(
            '{"TargetPowerState": 0, "TargetValue": 0.0, "PowerState": 0, "ErrorState": 0, "ActualValue": 0.0}'), False)

    def test_bad_input(self) -> None:
        for payload in ("", "not json", "{}", "1", "null", '{"PowerState": null}', '"0100010064"', None):
            self.assertIsNone(is_circuit_pump_running(payload), payload)

    def test_sensors_read_the_pump_of_their_circuit(self) -> None:
        for circuit, number in enumerate(("one", "two", "three", "four"), start=1):
            description = VITODENS_BINARY_SENSORS[f"mixer_{number}_circuit_operation_state"]
            self.assertEqual([f.id for f in description.poll_data_features], [400 + circuit])
            self.assertEqual(description.circuit, circuit)
            self.assertIs(description.data_transform, is_circuit_pump_running)


if __name__ == "__main__":
    unittest.main()
