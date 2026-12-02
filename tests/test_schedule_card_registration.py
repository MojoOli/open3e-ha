"""Tests for adding the schedule card to the dashboards only for config entries that have schedule sensors."""

from __future__ import annotations

import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from homeassistant.config_entries import ConfigEntryState

import custom_components.open3e as integration
from custom_components.open3e import SCHEDULE_CARD_ENTRIES


def entry(entry_id: str, state: ConfigEntryState = ConfigEntryState.LOADED) -> SimpleNamespace:
    return SimpleNamespace(entry_id=entry_id, state=state, runtime_data=SimpleNamespace(coordinator=object()))


class ScheduleCardRegistrationTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.hass = MagicMock()
        self.hass.data = {}
        self.entries: list[SimpleNamespace] = []
        self.hass.config_entries.async_entries.side_effect = lambda domain: self.entries
        self.register = self.enterContext(patch.object(integration, "_async_register_card", AsyncMock()))
        self.unregister = self.enterContext(patch.object(integration, "_async_unregister_card", AsyncMock()))

    async def update(self, current: SimpleNamespace, has_schedules: bool) -> None:
        devices = {"device": ["schedule"]} if has_schedules else {}
        with patch("custom_components.open3e.util.map_devices_to_entities", return_value=devices):
            await integration._async_update_card_registration(self.hass, current)

    async def test_entry_with_schedules_registers_the_card(self) -> None:
        vitodens = entry("vitodens", ConfigEntryState.SETUP_IN_PROGRESS)
        self.entries = [vitodens]
        await self.update(vitodens, has_schedules=True)
        self.register.assert_awaited_once()
        self.unregister.assert_not_awaited()
        self.assertEqual(self.hass.data[SCHEDULE_CARD_ENTRIES], {"vitodens"})

    async def test_entry_without_schedules_removes_the_card(self) -> None:
        vitocal = entry("vitocal", ConfigEntryState.SETUP_IN_PROGRESS)
        self.entries = [vitocal, entry("vitoair")]
        await self.update(vitocal, has_schedules=False)
        self.register.assert_not_awaited()
        self.unregister.assert_awaited_once()

    async def test_card_stays_while_another_entry_has_schedules(self) -> None:
        vitocal = entry("vitocal", ConfigEntryState.SETUP_IN_PROGRESS)
        self.entries = [entry("vitodens"), vitocal]
        self.hass.data[SCHEDULE_CARD_ENTRIES] = {"vitodens"}
        await self.update(vitocal, has_schedules=False)
        self.unregister.assert_not_awaited()

    async def test_card_stays_while_other_entries_are_still_loading(self) -> None:
        vitocal = entry("vitocal", ConfigEntryState.SETUP_IN_PROGRESS)
        self.entries = [vitocal, entry("vitodens", ConfigEntryState.NOT_LOADED)]
        await self.update(vitocal, has_schedules=False)
        self.unregister.assert_not_awaited()

    async def test_reloaded_entry_without_schedules_any_more_removes_the_card(self) -> None:
        vitodens = entry("vitodens", ConfigEntryState.SETUP_IN_PROGRESS)
        self.entries = [vitodens]
        self.hass.data[SCHEDULE_CARD_ENTRIES] = {"vitodens"}
        await self.update(vitodens, has_schedules=False)
        self.unregister.assert_awaited_once()
        self.assertEqual(self.hass.data[SCHEDULE_CARD_ENTRIES], set())

    async def test_removing_the_last_entry_with_schedules_removes_the_card(self) -> None:
        self.hass.data[SCHEDULE_CARD_ENTRIES] = {"vitodens"}
        await integration.async_remove_entry(self.hass, entry("vitodens"))
        self.unregister.assert_awaited_once()

    async def test_removing_an_entry_keeps_the_card_for_the_remaining_ones(self) -> None:
        self.hass.data[SCHEDULE_CARD_ENTRIES] = {"vitodens", "second_vitodens"}
        await integration.async_remove_entry(self.hass, entry("vitodens"))
        self.unregister.assert_not_awaited()
        self.assertEqual(self.hass.data[SCHEDULE_CARD_ENTRIES], {"second_vitodens"})


class ScheduleCardFailureTest(unittest.IsolatedAsyncioTestCase):
    async def test_lovelace_errors_are_only_logged(self) -> None:
        hass = MagicMock()
        hass.data = {}
        with (
            patch.object(integration, "async_get_integration", AsyncMock(return_value=SimpleNamespace(version="1"))),
            patch.object(integration, "_async_add_card_resource", AsyncMock(side_effect=KeyError("lovelace"))),
            self.assertLogs(integration._LOGGER, level="WARNING"),
        ):
            await integration._async_register_card(hass)
        with self.assertLogs(integration._LOGGER, level="WARNING"):
            await integration._async_unregister_card(hass)


if __name__ == "__main__":
    unittest.main()
