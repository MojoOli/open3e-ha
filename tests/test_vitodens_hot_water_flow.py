"""Tests for the hot water flow and tap entities of a Vitodens without a storage tank."""

from __future__ import annotations

import json
import unittest

from custom_components.open3e.definitions.binary_sensors import BINARY_SENSORS
from custom_components.open3e.definitions.devices import Open3eDevices
from custom_components.open3e.definitions.sensors import SENSORS

FLOW = next(s for s in SENSORS if s.key == "domestic_hot_water_flow")
TAP = next(s for s in BINARY_SENSORS if s.key == "domestic_hot_water_tap_active")


def _payload(actual: float, tap: int, status: int = 0, text: str = "no_error") -> str:
    return json.dumps({"Actual": actual, "Minimum": 0.0, "Maximum": 0.0, "Average": 0.0,
                       "SensorStatus": {"ID": status, "Text": text}, "TapActive": tap})


class HotWaterFlowTest(unittest.TestCase):
    def test_descriptions(self) -> None:
        for description in (FLOW, TAP):
            self.assertEqual([f.id for f in description.poll_data_features], [272])
            self.assertEqual(description.required_device, Open3eDevices.Vitodens)
            self.assertFalse(description.entity_registry_enabled_default)

    def test_tap_open(self) -> None:
        self.assertEqual(FLOW.data_retriever(_payload(7.4, 1)), 7.4)
        self.assertIs(TAP.data_transform(_payload(7.4, 1)), True)

    def test_tap_closed(self) -> None:
        self.assertEqual(FLOW.data_retriever(_payload(0.2, 0)), 0.2)
        self.assertIs(TAP.data_transform(_payload(0.2, 0)), False)

    def test_boiler_with_storage_tank_has_no_sensor(self) -> None:
        payload = _payload(0.0, 0, status=4, text="not_available")
        self.assertIsNone(FLOW.data_retriever(payload))
        self.assertIsNone(TAP.data_transform(payload))

    def test_hex_of_older_open3e_and_bad_input(self) -> None:
        for payload in ('"4a000000000000000001"', '"00000000000000000400"', "", "x", "{}", "null", "1", None):
            with self.subTest(payload=payload):
                self.assertIsNone(FLOW.data_retriever(payload))
                self.assertIsNone(TAP.data_transform(payload))


if __name__ == "__main__":
    unittest.main()
