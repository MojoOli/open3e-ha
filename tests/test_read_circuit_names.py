"""Tests for reading the heating circuit names from the boilers during the setup."""

from __future__ import annotations

import asyncio
import json
import unittest
from types import SimpleNamespace
from typing import Any, Callable
from unittest.mock import AsyncMock, patch

from custom_components.open3e.api import Open3eMqttClient
from custom_components.open3e.capability.capability import Capability
from custom_components.open3e.definitions.devices import Open3eDevices
from custom_components.open3e.definitions.open3e_data import Open3eDataDevice, Open3eDataDeviceFeature

REPLY_DELAY = 0.05
"""Long enough for a wait that ends too early to remove the subscriptions before the reply arrives."""


def _vitodens(device_id: int) -> Open3eDataDevice:
    device = Open3eDataDevice(
        id=device_id,
        name=Open3eDevices.Vitodens.display_name,
        serial_number=str(device_id),
        software_version="1",
        hardware_version="1",
        features=tuple(Open3eDataDeviceFeature(did, f"open3e/{device_id}/{did}") for did in (627, 628)),
    )
    device.capabilities = {Capability.Circuit1, Capability.Circuit2}
    return device


class ReadCircuitNamesTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.callbacks: dict[str, Callable[[Any], None]] = {}
        self.retained: set[str] = set()
        self.client = Open3eMqttClient("open3e", "open3e/cmnd")
        self.enterContext(patch("custom_components.open3e.api.mqtt.async_subscribe", new=self._subscribe))
        self.enterContext(patch("custom_components.open3e.api.asyncio.sleep", new=AsyncMock()))

    async def _subscribe(self, hass: Any, topic: str, msg_callback: Callable[[Any], None]) -> Callable[[], None]:
        self.callbacks[topic] = msg_callback
        if topic in self.retained:
            self._reply(topic)
        return lambda: self.callbacks.pop(topic)

    def _reply(self, topic: str) -> None:
        if topic in self.callbacks:
            self.callbacks[topic](SimpleNamespace(topic=topic, payload=json.dumps(f"Name {topic}")))

    async def _read(self, devices: list[Open3eDataDevice], immediate: set[int]) -> None:
        """Read the names; devices in `immediate` answer right away, the others after a delay."""
        loop = asyncio.get_running_loop()

        async def request(hass: Any, device_features: dict[int, list[int]]) -> None:
            for device_id, dids in device_features.items():
                for topic in (f"open3e/{device_id}/{did}" for did in dids):
                    if device_id in immediate:
                        self._reply(topic)
                    else:
                        loop.call_later(REPLY_DELAY, self._reply, topic)

        with patch.object(self.client, "async_request_data", new=request):
            await self.client._Open3eMqttClient__read_circuit_names(
                hass=SimpleNamespace(loop=loop), system_information=SimpleNamespace(devices=devices))

    def _assert_all_named(self, devices: list[Open3eDataDevice]) -> None:
        for device in devices:
            self.assertEqual(device.circuit_names, {
                1: f"Name open3e/{device.id}/627",
                2: f"Name open3e/{device.id}/628",
            })
        self.assertEqual(self.callbacks, {})

    async def test_early_reply_of_one_boiler_does_not_end_the_wait_for_the_next(self) -> None:
        devices = [_vitodens(1), _vitodens(2)]
        await self._read(devices, immediate={1})
        self._assert_all_named(devices)

    async def test_retained_name_does_not_end_the_wait_for_the_next_circuit(self) -> None:
        devices = [_vitodens(1)]
        self.retained = {"open3e/1/627"}
        await self._read(devices, immediate=set())
        self._assert_all_named(devices)


if __name__ == "__main__":
    unittest.main()
