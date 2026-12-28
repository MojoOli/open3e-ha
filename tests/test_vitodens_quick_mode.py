"""Tests for the quick selections of the Vitodens: one-off hot water heating and extended heating."""

from __future__ import annotations

import json
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from custom_components.open3e.api import Open3eMqttClient
from custom_components.open3e.definitions.devices import Open3eDevices
from custom_components.open3e.definitions.subfeatures.vitodens_quick_mode import VitodensQuickMode
from custom_components.open3e.definitions.switches import SWITCHES

SWITCHES_BY_KEY = {s.key: s for s in SWITCHES if s.required_device == Open3eDevices.Vitodens}
HOT_WATER = "one_off_domestic_hot_water_heating"
# key: feature read, feature written, mode, circuit
QUICK_SELECTIONS = {
    HOT_WATER: (1007, 1006, VitodensQuickMode.DomesticHotWater, None),
    "mixer_one_circuit_extended_heating": (1024, 1008, VitodensQuickMode.ExtendedHeating, 1),
    "mixer_two_circuit_extended_heating": (1025, 1009, VitodensQuickMode.ExtendedHeating, 2),
    "mixer_three_circuit_extended_heating": (1026, 1010, VitodensQuickMode.ExtendedHeating, 3),
    "mixer_four_circuit_extended_heating": (1027, 1011, VitodensQuickMode.ExtendedHeating, 4),
}


class QuickModeStateTest(unittest.TestCase):
    def test_hot_water(self) -> None:
        is_active = SWITCHES_BY_KEY[HOT_WATER].is_on_state
        self.assertIs(is_active({"ModeOneTimesHotWater": 2, "State": 1, "Unknown": "00"}), True)
        self.assertIs(is_active({"ModeOneTimesHotWater": 0, "State": 0, "Unknown": "00"}), False)

    def test_extended_heating(self) -> None:
        is_active = SWITCHES_BY_KEY["mixer_one_circuit_extended_heating"].is_on_state
        self.assertIs(is_active({"ModeParty": 1, "State": 1, "Unknown": "00"}), True)
        self.assertIs(is_active({"ModeParty": 1, "State": 0, "Unknown": "00"}), False)
        self.assertIs(is_active({"ModeParty": 0, "State": 0, "Unknown": "00"}), False)

    def test_bad_input_and_other_layouts(self) -> None:
        for mode in VitodensQuickMode:
            for data in (None, "", "00000000", 1, [], {}, {"State": 1}, {"State": "x", mode.current_field: 1},
                         {"OpMode": 2, "Required": "on", "Unknown": "0000"}):
                with self.subTest(mode=mode, data=data):
                    self.assertIsNone(mode.is_active(data))


class QuickSelectionSwitchTest(unittest.IsolatedAsyncioTestCase):
    def test_descriptions(self) -> None:
        for key, (read, _, _, circuit) in QUICK_SELECTIONS.items():
            with self.subTest(key=key):
                description = SWITCHES_BY_KEY[key]
                self.assertEqual([f.id for f in description.poll_data_features], [read])
                self.assertTrue(description.entity_registry_enabled_default)
                self.assertEqual(description.circuit, circuit)
                self.assertEqual([c.name for c in description.required_capabilities or []],
                                 [f"Circuit{circuit}"] if circuit else [])

    async def test_switches_write_their_own_feature(self) -> None:
        for key, (read, write, mode, _) in QUICK_SELECTIONS.items():
            for is_on in (True, False):
                with self.subTest(key=key, is_on=is_on):
                    description, device = SWITCHES_BY_KEY[key], MagicMock()
                    coordinator = MagicMock(async_set_vitodens_quick_mode=AsyncMock())
                    await (description.turn_on if is_on else description.turn_off)(device, coordinator)
                    coordinator.async_set_vitodens_quick_mode.assert_awaited_once_with(
                        refresh_feature_id=read, set_feature_id=write, mode=mode, is_on=is_on, device=device)

    async def test_payloads(self) -> None:
        for mode, feature_id, is_on, data in (
                (VitodensQuickMode.DomesticHotWater, 1006, True, {"SetModeOneTimesHotWater": 2, "State": 1}),
                (VitodensQuickMode.DomesticHotWater, 1006, False, {"SetModeOneTimesHotWater": 2, "State": 0}),
                (VitodensQuickMode.ExtendedHeating, 1008, True, {"SetModeParty": 1, "State": 1}),
                (VitodensQuickMode.ExtendedHeating, 1008, False, {"SetModeParty": 1, "State": 0}),
        ):
            with self.subTest(mode=mode, is_on=is_on):
                client = Open3eMqttClient(mqtt_topic="open3e", mqtt_cmd="open3e/cmnd")
                with patch("custom_components.open3e.api.mqtt.async_publish", new=AsyncMock()) as publish:
                    await client.async_set_vitodens_quick_mode(None, feature_id, mode, is_on, 0x680)
                payload = json.loads(publish.await_args.kwargs["payload"])
                self.assertEqual((payload["mode"], payload["addr"]), ("write", 0x680))
                self.assertEqual(payload["data"][0][0], feature_id)
                self.assertEqual(json.loads(payload["data"][0][1]), {**data, "Unknown": "00"})


if __name__ == "__main__":
    unittest.main()
