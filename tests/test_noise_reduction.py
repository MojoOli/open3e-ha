"""Tests for the noise reduction time program switch of the Vitocal (feature 2540)."""

from __future__ import annotations

import json
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from custom_components.open3e.api import Open3eMqttClient
from custom_components.open3e.definitions.devices import Open3eDevices
from custom_components.open3e.definitions.subfeatures.noise_reduction_mode import (
    is_noise_reduction_time_program_enabled,
)
from custom_components.open3e.definitions.switches import SWITCHES

SWITCH = next(s for s in SWITCHES if s.key == "noise_reduction_time_program")


def _payload(release: int, enabled: int, level: int = 0) -> dict[str, int | str]:
    return {"Release": release, "Enabled": enabled, "Unknown_2_4": "000000", "Level": level}


class NoiseReductionStateTest(unittest.TestCase):
    def test_state_is_the_time_program_and_not_the_level(self) -> None:
        self.assertIs(is_noise_reduction_time_program_enabled(_payload(1, 1, 1)), True)
        self.assertIs(is_noise_reduction_time_program_enabled(_payload(1, 1, 0)), True)
        self.assertIs(is_noise_reduction_time_program_enabled(_payload(1, 0)), False)
        self.assertIs(is_noise_reduction_time_program_enabled(json.dumps(_payload(1, 1))), True)

    def test_unavailable_if_not_released_for_the_operator(self) -> None:
        for release in (0, 2):
            for enabled in (0, 1):
                with self.subTest(release=release, enabled=enabled):
                    self.assertIsNone(is_noise_reduction_time_program_enabled(_payload(release, enabled)))

    def test_hex_of_older_open3e_and_bad_input(self) -> None:
        for data in ("010100000001", '"010100000001"', "", "x", None, 1, [], {}, {"Release": 1}, {"Enabled": 1},
                     {"Release": "x", "Enabled": 1}):
            with self.subTest(data=data):
                self.assertIsNone(is_noise_reduction_time_program_enabled(data))


class NoiseReductionSwitchTest(unittest.IsolatedAsyncioTestCase):
    def test_description(self) -> None:
        self.assertEqual([f.id for f in SWITCH.poll_data_features], [2540])
        self.assertEqual(SWITCH.required_device, Open3eDevices.Vitocal)

    async def test_switch_calls_the_coordinator(self) -> None:
        for is_on in (True, False):
            with self.subTest(is_on=is_on):
                device = MagicMock()
                coordinator = MagicMock(async_set_noise_reduction_time_program=AsyncMock())
                await (SWITCH.turn_on if is_on else SWITCH.turn_off)(device, coordinator)
                coordinator.async_set_noise_reduction_time_program.assert_awaited_once_with(
                    feature_id=2540, is_on=is_on, device=device)

    async def test_all_fields_are_written(self) -> None:
        # The device ignores a write of `Enabled` alone. On is 010100000001, off is 010000000000 in raw bytes.
        for is_on, value in (
                (True, {"Release": 1, "Enabled": 1, "Unknown_2_4": "000000", "Level": 1}),
                (False, {"Release": 1, "Enabled": 0, "Unknown_2_4": "000000", "Level": 0}),
        ):
            with self.subTest(is_on=is_on):
                client = Open3eMqttClient(mqtt_topic="open3e", mqtt_cmd="open3e/cmnd")
                with patch("custom_components.open3e.api.mqtt.async_publish", new=AsyncMock()) as publish:
                    await client.async_set_noise_reduction_time_program(None, 2540, is_on, 0x680)
                payload = json.loads(publish.await_args.kwargs["payload"])
                self.assertEqual((payload["mode"], payload["addr"]), ("write", 0x680))
                self.assertEqual(payload["data"][0][0], 2540)
                self.assertEqual(json.loads(payload["data"][0][1]), value)


if __name__ == "__main__":
    unittest.main()
