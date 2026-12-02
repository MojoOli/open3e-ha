"""Tests for the weekly time schedules of the Vitodens (DIDs 691-788).

Samples follow the payloads Open3e publishes, see https://github.com/MojoOli/open3e-ha/issues/197.
"""

from __future__ import annotations

import json
import unittest
from datetime import datetime
from unittest.mock import AsyncMock, patch

from custom_components.open3e.api import Open3eMqttClient
from custom_components.open3e.definitions.devices import Open3eDevices
from custom_components.open3e.definitions.features import Features
from custom_components.open3e.definitions.schedule_sensors import SCHEDULE_SENSORS
from custom_components.open3e.definitions.subfeatures.time_schedule import (
    MAX_PHASES,
    ScheduleKind,
    ScheduleValidationError,
    active_mode_label,
    build_schedule_payload,
    mode_label,
    mode_options,
    parse_schedule_day,
    state_options,
)

SAMPLE = (
    '{"Count": 2, "Schedules": ['
    '{"Start": "05:30", "Stop": "09:00", "Unknown": "0000", "Mode": 3}, '
    '{"Start": "17:00", "Stop": "21:30", "Unknown": "0000", "Mode": 3}]}'
)


def phase(start: str, stop: str, mode: int = 3) -> dict:
    return {"start": start, "stop": stop, "mode": mode}


class ParseScheduleDayTest(unittest.TestCase):
    def test_parses_the_published_payload(self) -> None:
        day = parse_schedule_day(SAMPLE)
        self.assertEqual(
            day.as_attribute(),
            [phase("05:30", "09:00"), phase("17:00", "21:30")],
        )
        self.assertEqual(day.unknowns, ("0000", "0000"))

    def test_accepts_a_dict_and_bytes(self) -> None:
        self.assertEqual(parse_schedule_day(json.loads(SAMPLE)), parse_schedule_day(SAMPLE))
        self.assertEqual(parse_schedule_day(SAMPLE.encode()), parse_schedule_day(SAMPLE))

    def test_empty_day(self) -> None:
        day = parse_schedule_day('{"Count": 0, "Schedules": []}')
        self.assertEqual(day.phases, ())

    def test_keys_are_case_insensitive_and_unknown_is_optional(self) -> None:
        day = parse_schedule_day('{"count": 1, "schedules": [{"start": "4:20", "stop": "24:00", "mode": 2}]}')
        self.assertEqual(day.as_attribute(), [phase("04:20", "24:00", 2)])
        self.assertEqual(day.unknowns, ("0000",))

    def test_seconds_are_tolerated_and_mode_may_be_an_enum(self) -> None:
        day = parse_schedule_day(
            '{"Count": 1, "Schedules": [{"Start": "06:20:00", "Stop": "08:00:00", "Mode": {"ID": 4, "Text": "Comfort"}}]}'
        )
        self.assertEqual(day.as_attribute(), [phase("06:20", "08:00", 4)])

    def test_keeps_a_non_default_unknown(self) -> None:
        day = parse_schedule_day('{"Count": 1, "Schedules": [{"Start": "06:00", "Stop": "07:00", "Unknown": "0100", "Mode": 3}]}')
        self.assertEqual(day.unknowns, ("0100",))

    def test_bad_input_returns_none(self) -> None:
        for data in (
                None, "", "not json", "[]", "5", 5, "{}", '{"Count": 1}', '{"Count": 1, "Schedules": [1]}',
                '{"Count": 1, "Schedules": [{"Start": "05:30", "Stop": "09:00"}]}',
                '{"Count": 1, "Schedules": [{"Start": "25:30", "Stop": "09:00", "Mode": 3}]}',
                '{"Count": 1, "Schedules": [{"Start": "05:61", "Stop": "09:00", "Mode": 3}]}',
                '{"Count": 1, "Schedules": [{"Start": "05:30", "Stop": "24:10", "Mode": 3}]}',
                '{"Count": 1, "Schedules": [{"Start": "05:30", "Stop": "09:00", "Mode": 300}]}',
                '{"Count": 1, "Schedules": [{"Start": "05:30", "Stop": "09:00", "Mode": true}]}',
                '{"Count": 1, "Schedules": [{"Start": "05:30", "Stop": "09:00", "Mode": null}]}',
        ):
            with self.subTest(data=data):
                self.assertIsNone(parse_schedule_day(data))


class BuildSchedulePayloadTest(unittest.TestCase):
    def test_round_trip(self) -> None:
        day = parse_schedule_day(SAMPLE)
        payload = build_schedule_payload(ScheduleKind.Circuit, day.as_attribute(), day)
        self.assertEqual(payload, json.loads(SAMPLE))
        self.assertEqual(parse_schedule_day(payload), day)

    def test_phases_are_sorted_and_count_matches(self) -> None:
        payload = build_schedule_payload(ScheduleKind.Circuit, [phase("17:00", "21:30"), phase("05:30", "09:00", 4)])
        self.assertEqual(payload["Count"], 2)
        self.assertEqual([p["Start"] for p in payload["Schedules"]], ["05:30", "17:00"])
        self.assertEqual([p["Mode"] for p in payload["Schedules"]], [4, 3])

    def test_every_phase_has_the_four_fields(self) -> None:
        payload = build_schedule_payload(ScheduleKind.Circuit, [phase("5:30", "09:00")])
        self.assertEqual(
            payload["Schedules"], [{"Start": "05:30", "Stop": "09:00", "Unknown": "0000", "Mode": 3}]
        )

    def test_empty_day_is_allowed(self) -> None:
        self.assertEqual(build_schedule_payload(ScheduleKind.Circuit, []), {"Count": 0, "Schedules": []})

    def test_unknown_follows_its_phase_and_new_phases_get_the_default(self) -> None:
        current = parse_schedule_day(
            '{"Count": 2, "Schedules": ['
            '{"Start": "05:30", "Stop": "09:00", "Unknown": "AAAA", "Mode": 3}, '
            '{"Start": "17:00", "Stop": "21:30", "Unknown": "BBBB", "Mode": 3}]}'
        )
        payload = build_schedule_payload(
            ScheduleKind.Circuit,
            [phase("01:00", "02:00"), phase("05:30", "09:00"), phase("17:00", "21:30")],
            current
        )
        self.assertEqual([p["Unknown"] for p in payload["Schedules"]], ["0000", "AAAA", "BBBB"])

    def test_changed_phase_gets_the_default_unknown(self) -> None:
        current = parse_schedule_day(
            '{"Count": 1, "Schedules": [{"Start": "05:30", "Stop": "09:00", "Unknown": "AAAA", "Mode": 3}]}'
        )
        payload = build_schedule_payload(ScheduleKind.Circuit, [phase("05:30", "10:00")], current)
        self.assertEqual(payload["Schedules"][0]["Unknown"], "0000")

    def test_stop_may_be_the_end_of_the_day(self) -> None:
        payload = build_schedule_payload(ScheduleKind.Circuit, [phase("22:00", "24:00")])
        self.assertEqual(payload["Schedules"][0]["Stop"], "24:00")

    def test_adjacent_phases_are_allowed(self) -> None:
        build_schedule_payload(ScheduleKind.Circuit, [phase("05:00", "06:00", 4), phase("06:00", "07:00", 3)])

    def test_eight_phases_are_the_maximum(self) -> None:
        eight = [phase(f"{hour:02d}:00", f"{hour:02d}:30") for hour in range(MAX_PHASES)]
        self.assertEqual(build_schedule_payload(ScheduleKind.Circuit, eight)["Count"], 8)
        with self.assertRaises(ScheduleValidationError) as error:
            build_schedule_payload(ScheduleKind.Circuit, [*eight, phase("20:00", "21:00")])
        self.assertEqual(error.exception.translation_key, "schedule_too_many_phases")
        self.assertEqual(error.exception.placeholders, {"max_phases": "8"})

    def assert_invalid(self, phases, key: str) -> None:
        with self.assertRaises(ScheduleValidationError) as error:
            build_schedule_payload(ScheduleKind.Circuit, phases)
        self.assertEqual(error.exception.translation_key, key)

    def test_invalid_times(self) -> None:
        for value in ("24:00", "25:00", "12:60", "noon", "", "1200", None, 12):
            with self.subTest(start=value):
                self.assert_invalid([phase(value, "23:00")], "schedule_invalid_time")
        for value in ("24:10", "99:00", "x"):
            with self.subTest(stop=value):
                self.assert_invalid([phase("01:00", value)], "schedule_invalid_time")

    def test_start_must_be_before_stop(self) -> None:
        self.assert_invalid([phase("09:00", "09:00")], "schedule_invalid_range")
        self.assert_invalid([phase("09:00", "08:00")], "schedule_invalid_range")

    def test_overlap(self) -> None:
        self.assert_invalid([phase("05:00", "09:00"), phase("08:50", "10:00")], "schedule_overlap")
        self.assert_invalid([phase("08:00", "09:00"), phase("05:00", "08:10")], "schedule_overlap")

    def test_modes_are_limited_to_the_kind(self) -> None:
        self.assert_invalid([phase("05:00", "06:00", 99)], "schedule_invalid_mode")
        self.assert_invalid([phase("05:00", "06:00", 1)], "schedule_invalid_mode")
        for mode in (2, 3, 4):
            with self.subTest(mode=mode):
                build_schedule_payload(ScheduleKind.Circuit, [phase("05:00", "06:00", mode)])
        with self.assertRaises(ScheduleValidationError):
            build_schedule_payload(ScheduleKind.DomesticHotWater, [phase("05:00", "06:00", 4)])

    def test_modes_of_the_current_day_survive_a_round_trip(self) -> None:
        current = parse_schedule_day(
            '{"Count": 1, "Schedules": [{"Start": "05:30", "Stop": "09:00", "Unknown": "0000", "Mode": 7}]}'
        )
        payload = build_schedule_payload(
            ScheduleKind.Circuit, [phase("05:30", "09:00", 7), phase("12:00", "13:00", 7)], current
        )
        self.assertEqual([p["Mode"] for p in payload["Schedules"]], [7, 7])

    def test_invalid_mode(self) -> None:
        for mode in (-1, 256, "3", 3.0, None, True):
            with self.subTest(mode=mode):
                self.assert_invalid([phase("05:00", "06:00", mode)], "schedule_invalid_mode")

    def test_invalid_shape(self) -> None:
        self.assert_invalid("05:00", "schedule_invalid_phase")
        self.assert_invalid([{"start": "05:00", "stop": "06:00"}], "schedule_invalid_phase")
        self.assert_invalid([None], "schedule_invalid_phase")


class ModeLabelTest(unittest.TestCase):
    def test_labels(self) -> None:
        self.assertEqual([mode_label(ScheduleKind.Circuit, m) for m in (2, 3, 4)], ["reduced", "normal", "comfort"])
        self.assertEqual(mode_label(ScheduleKind.DomesticHotWater, 3), "on")
        self.assertEqual(mode_label(ScheduleKind.Circuit, 9), "9")
        self.assertEqual(mode_label(ScheduleKind.DomesticHotWater, 2), "2")

    def test_options(self) -> None:
        self.assertEqual(
            mode_options(ScheduleKind.Circuit),
            [{"value": 2, "label": "reduced"}, {"value": 3, "label": "normal"}, {"value": 4, "label": "comfort"}],
        )
        self.assertEqual(mode_options(ScheduleKind.DomesticHotWater), [{"value": 3, "label": "on"}])
        self.assertEqual(state_options(ScheduleKind.Circuit), ["reduced", "normal", "comfort", "other"])
        self.assertEqual(state_options(ScheduleKind.DomesticHotWater), ["off", "on", "other"])


class ActiveModeTest(unittest.TestCase):
    def setUp(self) -> None:
        self.day = parse_schedule_day(SAMPLE)

    def active(self, kind: ScheduleKind, hour: int, minute: int, day=None) -> str | None:
        return active_mode_label(kind, day or self.day, datetime(2026, 11, 28, hour, minute))

    def test_inside_and_outside_of_phases(self) -> None:
        self.assertEqual(self.active(ScheduleKind.DomesticHotWater, 7, 0), "on")
        self.assertEqual(self.active(ScheduleKind.DomesticHotWater, 12, 0), "off")
        self.assertEqual(self.active(ScheduleKind.Circuit, 12, 0), "reduced")

    def test_start_is_inclusive_and_stop_exclusive(self) -> None:
        self.assertEqual(self.active(ScheduleKind.DomesticHotWater, 5, 29), "off")
        self.assertEqual(self.active(ScheduleKind.DomesticHotWater, 5, 30), "on")
        self.assertEqual(self.active(ScheduleKind.DomesticHotWater, 8, 59), "on")
        self.assertEqual(self.active(ScheduleKind.DomesticHotWater, 9, 0), "off")

    def test_phase_until_the_end_of_the_day(self) -> None:
        day = parse_schedule_day('{"Count": 1, "Schedules": [{"Start": "22:00", "Stop": "24:00", "Mode": 4}]}')
        self.assertEqual(self.active(ScheduleKind.Circuit, 23, 59, day), "comfort")

    def test_mode_without_a_label_is_other(self) -> None:
        day = parse_schedule_day('{"Count": 1, "Schedules": [{"Start": "01:00", "Stop": "02:00", "Mode": 9}]}')
        self.assertEqual(self.active(ScheduleKind.Circuit, 1, 30, day), "other")
        self.assertIn("other", state_options(ScheduleKind.Circuit))

    def test_unknown_day_has_no_state(self) -> None:
        self.assertIsNone(active_mode_label(ScheduleKind.Circuit, None, datetime(2026, 11, 28, 12, 0)))


class ScheduleDefinitionsTest(unittest.TestCase):
    def test_all_schedules(self) -> None:
        self.assertEqual(len(SCHEDULE_SENSORS), 6)
        self.assertEqual(
            [s.key for s in SCHEDULE_SENSORS],
            [
                "domestic_hot_water_schedule", "domestic_hot_water_circulation_schedule",
                "circuit_1_schedule", "circuit_2_schedule", "circuit_3_schedule", "circuit_4_schedule",
            ],
        )
        for schedule in SCHEDULE_SENSORS:
            with self.subTest(key=schedule.key):
                self.assertEqual(schedule.key, schedule.translation_key)
                self.assertIs(schedule.required_device, Open3eDevices.Vitodens)
                self.assertEqual(len(schedule.day_features), 7)
                ids = [f.id for f in schedule.day_features]
                self.assertEqual(ids, list(range(ids[0], ids[0] + 7)))
                self.assertEqual(schedule.poll_data_features, schedule.day_features)
                self.assertTrue(all(f.refresh_interval == 3600 for f in schedule.day_features))

    def test_dids_and_defaults(self) -> None:
        by_key = {s.key: s for s in SCHEDULE_SENSORS}
        self.assertEqual(by_key["domestic_hot_water_schedule"].day_features[0].id, 691)
        self.assertEqual(by_key["domestic_hot_water_circulation_schedule"].day_features[6].id, 732)
        self.assertEqual([by_key[f"circuit_{n}_schedule"].day_features[0].id for n in (1, 2, 3, 4)],
                         [761, 768, 775, 782])
        self.assertFalse(by_key["domestic_hot_water_circulation_schedule"].entity_registry_enabled_default)
        self.assertTrue(by_key["domestic_hot_water_schedule"].entity_registry_enabled_default)
        self.assertIsNone(by_key["domestic_hot_water_schedule"].required_capabilities)
        self.assertEqual(len(by_key["circuit_3_schedule"].required_capabilities), 1)
        self.assertEqual(Features.Schedule.Circuit4Sunday.id, 788)


class ScheduleWritePayloadTest(unittest.IsolatedAsyncioTestCase):
    async def test_the_whole_did_is_written_as_json(self) -> None:
        client = Open3eMqttClient(mqtt_topic="open3e", mqtt_cmd="open3e/cmnd")
        payload = build_schedule_payload(ScheduleKind.Circuit, [phase("05:30", "09:00")], parse_schedule_day(SAMPLE))
        with patch("custom_components.open3e.api.mqtt.async_publish", new=AsyncMock()) as publish:
            await client.async_set_schedule(None, 691, payload, 0x680)

        publish.assert_awaited_once()
        self.assertEqual(publish.await_args.kwargs["topic"], "open3e/cmnd")
        message = json.loads(publish.await_args.kwargs["payload"])
        self.assertEqual(message["mode"], "write")
        self.assertEqual(message["addr"], 0x680)
        self.assertEqual(len(message["data"]), 1)
        self.assertEqual(message["data"][0][0], 691)
        self.assertEqual(
            json.loads(message["data"][0][1]),
            {"Count": 1, "Schedules": [{"Start": "05:30", "Stop": "09:00", "Unknown": "0000", "Mode": 3}]},
        )


if __name__ == "__main__":
    unittest.main()
