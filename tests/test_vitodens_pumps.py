"""Tests for the pump, valve, burner and energy saving entities of the Vitodens."""

from __future__ import annotations

import unittest

from custom_components.open3e.definitions.binary_sensors import BINARY_SENSORS
from custom_components.open3e.definitions.devices import Open3eDevices
from custom_components.open3e.definitions.sensors import SENSORS
from custom_components.open3e.definitions.subfeatures.central_heating_pump_mode import (
    CentralHeatingPumpMode, get_central_heating_pump_mode,
)
from custom_components.open3e.definitions.subfeatures.circuit_pump import is_circuit_pump_running
from custom_components.open3e.definitions.subfeatures.diverter_valve import (
    DiverterValvePosition, get_diverter_valve_position,
)
from custom_components.open3e.definitions.subfeatures.energy_saving import (
    get_energy_saving_difference, get_room_energy_saving_difference, is_energy_saving_enabled,
    is_room_energy_saving_enabled,
)

VITODENS_SENSORS = {s.key: s for s in SENSORS if s.required_device == Open3eDevices.Vitodens}
VITODENS_BINARY_SENSORS = {s.key: s for s in BINARY_SENSORS if s.required_device == Open3eDevices.Vitodens}


class CircuitPumpTest(unittest.TestCase):
    def test_running(self) -> None:
        payload = '{"TargetPowerState": 1, "TargetValue": 45.0, "PowerState": 1, "ErrorState": 0, "ActualValue": 100.0}'
        self.assertIs(is_circuit_pump_running(payload), True)

    def test_stopped(self) -> None:
        self.assertIs(is_circuit_pump_running(
            '{"TargetPowerState": 0, "TargetValue": 0.0, "PowerState": 0, "ErrorState": 0, "ActualValue": 0.0}'), False)

    def test_no_pump_fitted(self) -> None:
        self.assertIsNone(is_circuit_pump_running(
            '{"TargetPowerState": 0, "TargetValue": 0.0, "PowerState": 0, "ErrorState": 5, "ActualValue": 0.0}'))

    def test_bad_input(self) -> None:
        for payload in ("", "not json", "{}", "1", "null", '{"PowerState": null}', '"0100010064"', None):
            self.assertIsNone(is_circuit_pump_running(payload), payload)

    def test_sensors_read_the_pump_of_their_circuit(self) -> None:
        for circuit, number in enumerate(("one", "two", "three", "four"), start=1):
            description = VITODENS_BINARY_SENSORS[f"mixer_{number}_circuit_operation_state"]
            self.assertEqual([f.id for f in description.poll_data_features], [400 + circuit])
            self.assertEqual(description.circuit, circuit)
            self.assertIs(description.data_transform, is_circuit_pump_running)


class DiverterValveTest(unittest.TestCase):
    def test_known_positions(self) -> None:
        self.assertEqual(get_diverter_valve_position("0"), DiverterValvePosition.Heating)
        self.assertEqual(get_diverter_valve_position("1"), DiverterValvePosition.Middle)
        self.assertEqual(get_diverter_valve_position("2"), DiverterValvePosition.DomesticHotWater)
        self.assertEqual(get_diverter_valve_position("3"), DiverterValvePosition.Moving)

    def test_enum_payload(self) -> None:
        for payload, position in (
                ('{"ID": 0, "Text": "CentralHeating"}', DiverterValvePosition.Heating),
                ('{"ID": 1, "Text": "MidPosition"}', DiverterValvePosition.Middle),
                ('{"ID": 2, "Text": "DomesticHotWater"}', DiverterValvePosition.DomesticHotWater),
                ('{"ID": 3, "Text": "Driving"}', DiverterValvePosition.Moving),
        ):
            self.assertEqual(get_diverter_valve_position(payload), position, payload)

    def test_unknown_code_and_bad_input(self) -> None:
        for payload in ("4", "255", '{"ID": 4, "Text": "x"}', '{"ID": null}', "", "x", "{}", "null", None):
            self.assertIsNone(get_diverter_valve_position(payload), payload)


class CentralHeatingPumpModeTest(unittest.TestCase):
    def test_documented_modes(self) -> None:
        self.assertEqual(get_central_heating_pump_mode("1"), CentralHeatingPumpMode.Automatic)
        self.assertEqual(get_central_heating_pump_mode("7"), CentralHeatingPumpMode.OffWhenReduced)

    def test_unknown_code_and_bad_input(self) -> None:
        for payload in ("0", "2", "", "x", "{}", "null", None):
            self.assertIsNone(get_central_heating_pump_mode(payload), payload)


class EnergySavingTest(unittest.TestCase):
    PAYLOAD = '{"State": "on", "OutsideTemperatureLimit": 5.0, "Unknown": "00", "RoomTemperatureLimit": 1.0}'

    def test_enabled(self) -> None:
        self.assertIs(is_energy_saving_enabled(self.PAYLOAD), True)
        self.assertIs(is_energy_saving_enabled('{"State": "off"}'), False)
        self.assertIs(is_energy_saving_enabled('{"State": 1}'), True)
        self.assertIs(is_energy_saving_enabled('{"State": false}'), False)

    def test_difference(self) -> None:
        self.assertEqual(get_energy_saving_difference(self.PAYLOAD), 5.0)
        self.assertEqual(get_room_energy_saving_difference(self.PAYLOAD), 1.0)

    def test_room_temperature_enabled(self) -> None:
        self.assertIs(is_room_energy_saving_enabled(self.PAYLOAD), False)
        self.assertIs(is_room_energy_saving_enabled('{"State": "on", "Unknown": "01"}'), True)

    def test_bad_input(self) -> None:
        for payload in ("", "x", "{}", "5", '"013200000a00"', '{"State": "?"}', None):
            self.assertIsNone(is_energy_saving_enabled(payload), payload)
            self.assertIsNone(get_energy_saving_difference(payload), payload)
            self.assertIsNone(is_room_energy_saving_enabled(payload), payload)
            self.assertIsNone(get_room_energy_saving_difference(payload), payload)


class NumberSensorsTest(unittest.TestCase):
    def test_values(self) -> None:
        pump = '{"State": 1, "TargetValue": 60.0, "Actual": 58.0, "Unknown": "00"}'
        expected = {
            "central_heating_pump_speed": (381, pump, 58.0),
            "central_heating_pump_target_speed": (381, pump, 60.0),
            "outside_temperature_damped": (2457, '{"DampedActual": -7.9, "DampedMin": -8.5}', -7.9),
            "ionization_current": (364, '{"State": 1, "IonizationCurrent": 12.34}', 12.34),
            "mixer_one_circuit_pump_cycles_per_day": (1667, '{"Count": 24, "Duration": 50}', 24.0),
            "mixer_one_circuit_frost_protection_temperature": (2855, '{"State": 1, "Temperature": 1.0}', 1.0),
        }
        for key, (feature_id, payload, value) in expected.items():
            with self.subTest(key=key):
                description = VITODENS_SENSORS[key]
                self.assertEqual([f.id for f in description.poll_data_features], [feature_id])
                self.assertEqual(description.data_retriever(payload), value)
                self.assertIsNone(description.data_retriever("{}"))
                self.assertFalse(description.entity_registry_enabled_default)

    def test_circuit_sensors_read_their_circuit(self) -> None:
        for index, number in enumerate(("one", "two", "three", "four")):
            for descriptions, key, first_id in (
                (VITODENS_SENSORS, "energy_saving_difference", 2426),
                (VITODENS_BINARY_SENSORS, "energy_saving", 2426),
                (VITODENS_SENSORS, "room_energy_saving_difference", 2426),
                (VITODENS_BINARY_SENSORS, "room_energy_saving", 2426),
                (VITODENS_SENSORS, "frost_protection_temperature", 2855),
            ):
                description = descriptions[f"mixer_{number}_circuit_{key}"]
                with self.subTest(key=description.key):
                    self.assertEqual([f.id for f in description.poll_data_features], [first_id + index])
                    self.assertEqual(description.circuit, index + 1)
                    self.assertFalse(description.entity_registry_enabled_default)


if __name__ == "__main__":
    unittest.main()
