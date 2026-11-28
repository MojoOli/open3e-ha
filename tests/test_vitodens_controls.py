"""Tests for the parsers and write payloads behind the Vitodens controls (climate, water heater, legionella protection).

Samples follow the payloads Open3e publishes for a Vitodens 222-W, see
https://github.com/MojoOli/open3e-ha/issues/197.
"""

from __future__ import annotations

import json
import unittest
from unittest.mock import AsyncMock, patch

from homeassistant.components.climate import HVACAction, HVACMode
from homeassistant.components.water_heater import STATE_GAS

from custom_components.open3e.api import Open3eMqttClient
from custom_components.open3e.definitions.climate import CLIMATE
from custom_components.open3e.definitions.devices import Open3eDevices
from custom_components.open3e.definitions.subfeatures.circuit_operation import (
    get_vitocal_circuit_operation,
    get_vitodens_circuit_operation,
    get_vitodens_room_temperature,
    is_vitocal_flow_temperature_available,
    is_vitodens_flow_temperature_available,
)
from custom_components.open3e.definitions.subfeatures.dmw_mode import DmwMode
from custom_components.open3e.definitions.subfeatures.hvac_mode import HvacMode
from custom_components.open3e.definitions.subfeatures.legionella_protection import (
    LegionellaProtectionWeekday,
    get_legionella_protection_target_temperature,
    get_legionella_protection_time,
    get_legionella_protection_weekday,
)
from custom_components.open3e.definitions.subfeatures.program import Program
from custom_components.open3e.definitions.subfeatures.water_heater_state import (
    get_vitodens_domestic_hot_water_temperature,
    is_vitocal_domestic_hot_water_on,
    is_vitodens_domestic_hot_water_on,
)
from custom_components.open3e.definitions.water_heater import WATER_HEATER


class VitodensCircuitOperationTest(unittest.TestCase):
    def test_state_is_read_by_id_with_new_texts(self) -> None:
        operation = get_vitodens_circuit_operation(
            '{"Mode": {"ID": 1, "Text": "Heating"}, "State": {"ID": 1, "Text": "Heating Reduced"}}'
        )
        self.assertEqual(operation.program, Program.Reduced)
        self.assertEqual(operation.hvac_mode, HvacMode.Heating)
        self.assertEqual(operation.hvac_action, HVACAction.HEATING)

    def test_state_is_read_by_id_with_old_texts(self) -> None:
        for text in ("Reduced", "ShutDown", "not found in OpStates"):
            with self.subTest(text=text):
                operation = get_vitodens_circuit_operation(
                    '{"Mode": {"ID": 1, "Text": "Heating"}, "State": {"ID": 2, "Text": "%s"}}' % text
                )
                self.assertEqual(operation.program, Program.Normal)

    def test_all_programs(self) -> None:
        expected = {
            0: Program.Off, 1: Program.Reduced, 2: Program.Normal, 3: Program.Comfort, 4: Program.FixedValue,
            5: Program.FrostProtection, 6: Program.EcoReduced, 7: Program.EcoNormal, 8: Program.EcoComfort,
            255: None,
        }
        for state_id, program in expected.items():
            with self.subTest(state_id=state_id):
                payload = {"Mode": {"ID": 1, "Text": ""}, "State": {"ID": state_id, "Text": ""}}
                self.assertEqual(get_vitodens_circuit_operation(json.dumps(payload)).program, program)

    def test_mode_off(self) -> None:
        operation = get_vitodens_circuit_operation(
            '{"Mode": {"ID": 0, "Text": "Off"}, "State": {"ID": 255, "Text": "No request"}}'
        )
        self.assertEqual(operation.hvac_mode, HvacMode.Off)
        self.assertEqual(operation.hvac_action, HVACAction.OFF)
        self.assertIsNone(operation.program)

    def test_heating_without_active_program_is_idle(self) -> None:
        operation = get_vitodens_circuit_operation('{"Mode": {"ID": 1}, "State": {"ID": 5}}')
        self.assertEqual(operation.program, Program.FrostProtection)
        self.assertEqual(operation.hvac_action, HVACAction.IDLE)

    def test_plain_ids(self) -> None:
        operation = get_vitodens_circuit_operation('{"Mode": 1, "State": 3}')
        self.assertEqual(operation.program, Program.Comfort)

    def test_bad_input(self) -> None:
        for data in ("not json", "[]", "{}", '{"Mode": {"ID": 1}}', '{"Mode": {"ID": "x"}, "State": {"ID": 1}}', None):
            with self.subTest(data=data):
                self.assertIsNone(get_vitodens_circuit_operation(data))

    def test_vitocal_mapping_is_unchanged(self) -> None:
        operation = get_vitocal_circuit_operation(
            '{"Mode": {"ID": 5, "Text": "Cooling"}, "State": {"ID": 5, "Text": "x"}}'
        )
        self.assertEqual(operation.program, Program.FixedValue)
        self.assertEqual(operation.hvac_mode, HvacMode.Cooling)
        self.assertEqual(operation.hvac_action, HVACAction.COOLING)
        # a mode that is neither off, heating nor cooling keeps the previous action
        self.assertIsNone(get_vitocal_circuit_operation('{"Mode": {"ID": 255}, "State": {"ID": 2}}').hvac_action)


class VitodensRoomTemperatureTest(unittest.TestCase):
    def test_sensor_fitted(self) -> None:
        data = '{"Actual": 20.0, "Minimum": 0.0, "Maximum": 50.0, "Average": 0.0, "Error": 0}'
        self.assertEqual(get_vitodens_room_temperature(data), 20.0)

    def test_sensor_error(self) -> None:
        data = '{"Actual": 20.0, "Minimum": 0.0, "Maximum": 50.0, "Average": 0.0, "Error": 4}'
        self.assertIsNone(get_vitodens_room_temperature(data))

    def test_sensor_status_enum(self) -> None:
        self.assertEqual(get_vitodens_room_temperature('{"Actual": 21.5, "SensorStatus": {"ID": 0}}'), 21.5)
        self.assertIsNone(get_vitodens_room_temperature('{"Actual": 21.5, "SensorStatus": {"ID": 4, "Text": "x"}}'))

    def test_missing_keys_and_bad_input(self) -> None:
        for data in ('{"Error": 0}', '{"Actual": "x"}', "not json", "5", None):
            with self.subTest(data=data):
                self.assertIsNone(get_vitodens_room_temperature(data))

    def test_flow_temperature_sentinels(self) -> None:
        self.assertFalse(is_vitodens_flow_temperature_available(127))
        self.assertTrue(is_vitodens_flow_temperature_available(35.5))
        self.assertFalse(is_vitocal_flow_temperature_available(-3276.8))
        self.assertTrue(is_vitocal_flow_temperature_available(35.5))


class VitodensWaterHeaterStateTest(unittest.TestCase):
    def test_on_off_new_format(self) -> None:
        self.assertTrue(is_vitodens_domestic_hot_water_on('{"Mode": 1, "State": {"ID": 1, "Text": "Hot water"}}'))
        self.assertFalse(is_vitodens_domestic_hot_water_on('{"Mode": 0, "State": {"ID": 0, "Text": "Off"}}'))

    def test_on_off_plain_integers(self) -> None:
        self.assertTrue(is_vitodens_domestic_hot_water_on("1"))
        self.assertFalse(is_vitodens_domestic_hot_water_on("0"))

    def test_bad_input(self) -> None:
        self.assertIsNone(is_vitodens_domestic_hot_water_on("not json"))
        self.assertIsNone(is_vitodens_domestic_hot_water_on('{"Mode": 1}'))
        self.assertIsNone(is_vitocal_domestic_hot_water_on("not json"))

    def test_vitocal_state_is_unchanged(self) -> None:
        self.assertTrue(is_vitocal_domestic_hot_water_on('{"Mode": 1, "State": {"ID": 1, "Text": "Hot water"}}'))
        self.assertTrue(is_vitocal_domestic_hot_water_on('{"Mode": 1, "State": 1}'))
        self.assertFalse(is_vitocal_domestic_hot_water_on('{"Mode": 1, "State": 0}'))

    def test_current_temperature(self) -> None:
        ok = ('{"Actual": 24.1, "Minimum": 0.0, "Maximum": 90.0, "Average": 0.0, '
              '"SensorStatus": {"ID": 0, "Text": "no_error"}}')
        self.assertEqual(get_vitodens_domestic_hot_water_temperature(ok), 24.1)
        self.assertEqual(get_vitodens_domestic_hot_water_temperature('{"Actual": 24.1}'), 24.1)
        self.assertIsNone(get_vitodens_domestic_hot_water_temperature(
            '{"Actual": 127.0, "SensorStatus": {"ID": 4, "Text": "not_available"}}'))
        self.assertIsNone(get_vitodens_domestic_hot_water_temperature("not json"))


class LegionellaProtectionTest(unittest.TestCase):
    def test_target_temperature(self) -> None:
        self.assertEqual(get_legionella_protection_target_temperature('{"Setpoint": 65.0}'), 65.0)
        self.assertEqual(get_legionella_protection_target_temperature('{"Setpoint": 65.0, "Unknown": "00"}'), 65.0)
        self.assertEqual(get_legionella_protection_target_temperature("65"), 65.0)

    def test_target_temperature_bad_input(self) -> None:
        for data in ('{"Unknown": "00"}', "not json", '{"Setpoint": "x"}', None):
            with self.subTest(data=data):
                self.assertIsNone(get_legionella_protection_target_temperature(data))

    def test_time(self) -> None:
        self.assertEqual(get_legionella_protection_time('"15:00:00"'), "15:00:00")
        self.assertIsNone(get_legionella_protection_time('"nonsense"'))
        self.assertIsNone(get_legionella_protection_time("12"))
        self.assertIsNone(get_legionella_protection_time("not json"))

    def test_weekday(self) -> None:
        self.assertEqual(get_legionella_protection_weekday("0"), LegionellaProtectionWeekday.Monday)
        self.assertEqual(get_legionella_protection_weekday("6"), LegionellaProtectionWeekday.Sunday)
        self.assertIsNone(get_legionella_protection_weekday("7"))
        self.assertIsNone(get_legionella_protection_weekday('"x"'))
        self.assertIsNone(get_legionella_protection_weekday(None))


class VitodensDescriptionsTest(unittest.TestCase):
    def test_climate_circuits(self) -> None:
        vitodens = [c for c in CLIMATE if c.required_device == Open3eDevices.Vitodens]
        self.assertEqual([c.key for c in vitodens], [f"climate_circuit_{n}" for n in range(1, 5)])
        for description in vitodens:
            self.assertTrue(description.entity_registry_enabled_default)
            self.assertEqual(description.hvac_modes, (HVACMode.OFF, HVACMode.HEAT))
            self.assertTrue(description.write_hvac_mode_only)
            self.assertIsNone(description.cooling_programs_temperature_feature)
            self.assertIsNone(description.compressor_state_feature)

    def test_vitocal_climate_is_unchanged(self) -> None:
        vitocal = [c for c in CLIMATE if c.required_device == Open3eDevices.Vitocal]
        self.assertEqual(len(vitocal), 4)
        for description in vitocal:
            self.assertEqual(description.hvac_modes, (HVACMode.OFF, HVACMode.HEAT, HVACMode.COOL))
            self.assertFalse(description.write_hvac_mode_only)
            self.assertIsNone(description.target_programs)
            self.assertIs(description.parse_operation, get_vitocal_circuit_operation)

    def test_water_heater(self) -> None:
        vitodens = [w for w in WATER_HEATER if w.required_device == Open3eDevices.Vitodens]
        self.assertEqual(len(vitodens), 1)
        self.assertIsNone(vitodens[0].efficiency_mode_feature)
        self.assertEqual(
            [mode.to_ha_preset_mode() for mode in vitodens[0].operation_modes], [STATE_GAS, "off"]
        )
        self.assertEqual(DmwMode.from_ha_preset_mode(STATE_GAS), DmwMode.Gas)


class WritePayloadTest(unittest.IsolatedAsyncioTestCase):
    """The payload that reaches the command topic; the Vitocal writes must stay as they were."""

    async def _payload(self, call) -> dict:
        client = Open3eMqttClient(mqtt_topic="open3e", mqtt_cmd="open3e/cmnd")
        with patch("custom_components.open3e.api.mqtt.async_publish", new=AsyncMock()) as publish:
            await call(client)

        publish.assert_awaited_once()
        self.assertEqual(publish.await_args.kwargs["topic"], "open3e/cmnd")
        return json.loads(publish.await_args.kwargs["payload"])

    async def test_vitodens_hvac_mode_writes_only_the_mode(self) -> None:
        heating = await self._payload(lambda c: c.async_set_hvac_operating_mode(None, HvacMode.Heating, 1415, 0x680))
        self.assertEqual(heating["mode"], "write")
        self.assertEqual(heating["addr"], 0x680)
        self.assertEqual(len(heating["data"]), 1)
        self.assertEqual(heating["data"][0][0], "1415.Mode")
        self.assertEqual(json.loads(heating["data"][0][1]), {"ID": 1, "Text": "Heating"})

        off = await self._payload(lambda c: c.async_set_hvac_operating_mode(None, HvacMode.Off, 1416, 0x680))
        self.assertEqual(off["data"][0][0], "1416.Mode")
        self.assertEqual(json.loads(off["data"][0][1]), {"ID": 0, "Text": "Off"})

    async def test_vitocal_hvac_mode_write_is_unchanged(self) -> None:
        payload = await self._payload(lambda c: c.async_set_hvac_mode(None, HvacMode.Heating, 1415, 0x680))
        self.assertEqual(payload["data"][0][0], 1415)
        self.assertEqual(
            json.loads(payload["data"][0][1]),
            {"Mode": {"ID": 1, "Text": "Heating"}, "State": {"ID": 12, "Text": "No request"}}
        )

    async def test_vitodens_water_heater_writes_raw_state_without_efficiency(self) -> None:
        client = Open3eMqttClient(mqtt_topic="open3e", mqtt_cmd="open3e/cmnd")
        with patch("custom_components.open3e.api.mqtt.async_publish", new=AsyncMock()) as publish:
            await client.async_set_dmw_mode(None, DmwMode.Gas, 531, None, 0x680)
            await client.async_set_dmw_mode(None, DmwMode.Off, 531, None, 0x680)
            await client.async_set_dmw_mode(None, DmwMode.Eco, 531, None, 0x680)

        payloads = [json.loads(call.kwargs["payload"]) for call in publish.await_args_list]
        self.assertEqual([p["mode"] for p in payloads], ["write-raw"] * 3)
        self.assertEqual([p["data"] for p in payloads], [[[531, "0101"]], [[531, "0000"]], [[531, "0101"]]])

    async def test_vitocal_water_heater_write_is_unchanged(self) -> None:
        client = Open3eMqttClient(mqtt_topic="open3e", mqtt_cmd="open3e/cmnd")
        with patch("custom_components.open3e.api.mqtt.async_publish", new=AsyncMock()) as publish:
            await client.async_set_dmw_mode(None, DmwMode.Comfort, 531, 3029, 0x680)

        payloads = [json.loads(call.kwargs["payload"]) for call in publish.await_args_list]
        self.assertEqual(payloads[0]["data"], [[531, "0101"]])
        self.assertEqual(payloads[1]["mode"], "write")
        self.assertEqual(payloads[1]["data"], [[3029, "2"]])

    async def test_legionella_protection_temperature_writes_the_setpoint_subfield(self) -> None:
        payload = await self._payload(lambda c: c.async_set_legionella_protection_temperature(None, 874, 65.0, 0x680))
        self.assertEqual(payload["data"][0][0], "874.Setpoint")
        self.assertEqual(json.loads(payload["data"][0][1]), 65.0)


if __name__ == "__main__":
    unittest.main()
