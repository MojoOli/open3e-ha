"""Tests for the heating circuit names on a Vitodens and the entity names built from them."""

from __future__ import annotations

import json
import unittest
from pathlib import Path
from string import Formatter

from custom_components.open3e.definitions import (
    binary_sensors, climate, fan, numbers, schedule_sensors, select, sensors, switches, time, water_heater,
)
from custom_components.open3e.definitions.entity_description import Open3eEntityDescription
from custom_components.open3e.definitions.subfeatures.circuit_name import (
    CIRCUIT_NAME_FEATURES, CIRCUIT_PLACEHOLDERS, circuit_placeholders, parse_circuit_name,
)

TRANSLATIONS = Path(__file__).parent.parent / "custom_components" / "open3e" / "translations"
NAMES_BEFORE = json.loads((Path(__file__).parent / "circuit_names_before.json").read_text(encoding="utf-8"))
"""The names of every circuit-bound translation key as they were before they got placeholders, per language."""


def _all_descriptions() -> list[Open3eEntityDescription]:
    result: list[Open3eEntityDescription] = []
    for module in (binary_sensors, climate, fan, numbers, schedule_sensors, select, sensors, switches, time,
                   water_heater):
        for value in vars(module).values():
            if isinstance(value, tuple) and value and isinstance(value[0], Open3eEntityDescription):
                result.extend(value)
    return result


DESCRIPTIONS = _all_descriptions()
CIRCUIT_DESCRIPTIONS = [d for d in DESCRIPTIONS if d.circuit is not None]
TRANSLATION_FILES = {
    language: json.loads((TRANSLATIONS / f"{language}.json").read_text(encoding="utf-8")) for language in ("en", "de")
}
COMMON_TEXTS = {language: translations["common"] for language, translations in TRANSLATION_FILES.items()}
"""The circuit name texts per language, as the coordinator loads them from the `common` section."""
TRANSLATION_NAMES = {
    language: {
        f"{domain}.{key}": entry["name"]
        for domain, entries in TRANSLATION_FILES[language]["entity"].items()
        for key, entry in entries.items()
        if "name" in entry
    }
    for language in ("en", "de")
}


def _render(language: str, description: Open3eEntityDescription, name: str | None) -> str:
    template = TRANSLATION_NAMES[language][f"{description.domain}.{description.translation_key}"]
    return template.format(**circuit_placeholders(description.circuit, name, COMMON_TEXTS[language]))


def _placeholders_of(template: str) -> set[str]:
    return {field for _, field, _, _ in Formatter().parse(template) if field}


class ParseCircuitNameTest(unittest.TestCase):
    def test_plain_names(self) -> None:
        self.assertEqual(parse_circuit_name('"Heizkreis 1 Weiche"'), "Heizkreis 1 Weiche")
        self.assertEqual(parse_circuit_name('"  Fußboden  "'), "Fußboden")
        self.assertEqual(parse_circuit_name('"Heizkörper {OG}"'), "Heizkörper {OG}")
        self.assertEqual(parse_circuit_name('"Küche"'), "Küche")

    def test_hex_payload_of_older_open3e_is_not_decoded(self) -> None:
        self.assertIsNone(parse_circuit_name('"4865697a6b7265697320312057656963686500"'))
        self.assertIsNone(parse_circuit_name('"4865697A6B72656973"'))
        self.assertIsNone(parse_circuit_name('"00000000"'))
        self.assertIsNone(parse_circuit_name('"454700"'))  # "EG"
        self.assertIsNone(parse_circuit_name('"4500"'))  # "E"

    def test_short_or_odd_hex_looking_text_is_a_name(self) -> None:
        self.assertEqual(parse_circuit_name('"Bad"'), "Bad")
        self.assertEqual(parse_circuit_name('"EG"'), "EG")
        self.assertEqual(parse_circuit_name('"abc"'), "abc")
        self.assertEqual(parse_circuit_name('"123456789"'), "123456789")

    def test_unusable_payloads(self) -> None:
        for payload in ("", '""', '"   "', "null", "unavailable", "Heizkreis 1", "{", "[]", "{}", "12", "1.5",
                        '"Heiz\\u0000kreis"', '"Heizkreis\\n1"', '"Heizkreis 1\\u0000"', None, 5, b"", object()):
            self.assertIsNone(parse_circuit_name(payload), repr(payload))

    def test_bytes_payload(self) -> None:
        self.assertEqual(parse_circuit_name(b'"Weiche"'), "Weiche")


class CircuitNameFeatureTest(unittest.TestCase):
    def test_features(self) -> None:
        self.assertEqual({n: f.id for n, f in CIRCUIT_NAME_FEATURES.items()}, {1: 627, 2: 628, 3: 629, 4: 630})


class CircuitDescriptionTranslationTest(unittest.TestCase):
    def test_every_old_name_belongs_to_a_circuit_key(self) -> None:
        keys = {f"{d.domain}.{d.translation_key}" for d in CIRCUIT_DESCRIPTIONS}
        self.assertLessEqual(set(NAMES_BEFORE["en"]), keys)
        self.assertEqual(set(NAMES_BEFORE["en"]), set(NAMES_BEFORE["de"]))
        # 21 descriptions share their key with a description of the other device (Vitodens and Vitocal)
        self.assertEqual(len(CIRCUIT_DESCRIPTIONS), len(keys) + 21)

    def test_fallback_names_are_unchanged(self) -> None:
        for description in CIRCUIT_DESCRIPTIONS:
            key = f"{description.domain}.{description.translation_key}"
            if key not in NAMES_BEFORE["en"]:
                continue  # added after the names got placeholders
            for language in ("en", "de"):
                with self.subTest(key=key, language=language):
                    self.assertEqual(_render(language, description, None), NAMES_BEFORE[language][key])

    def test_circuit_name_replaces_the_circuit_part(self) -> None:
        by_key = {d.key: d for d in CIRCUIT_DESCRIPTIONS}
        expected = {
            ("mixer_one_circuit_flow_temperature_sensor", "en"): "Flow temperature Heizkreis 1 Weiche",
            ("mixer_one_circuit_flow_temperature_sensor", "de"): "Vorlauftemperatur Heizkreis 1 Weiche",
            ("mixer_one_circuit_room_temperature_reduced", "en"): "Heizkreis 1 Weiche room temperature reduced",
            ("mixer_one_circuit_room_temperature_reduced", "de"): "Heizkreis 1 Weiche Raumtemperatur Reduziert",
            ("climate_circuit_1", "en"): "Heizkreis 1 Weiche",
            ("climate_circuit_1", "de"): "Heizkreis 1 Weiche",
            ("circuit_1_heating_curve_slope", "en"): "Heizkreis 1 Weiche heating curve slope",
            ("circuit_1_heating_curve_slope", "de"): "Heizkurve Heizkreis 1 Weiche Steigung",
            ("circuit_1_schedule", "en"): "Heizkreis 1 Weiche schedule",
            ("circuit_1_schedule", "de"): "Heizkreis 1 Weiche Zeitprogramm",
            ("flow_circuit_1_supply_temp_setpoint", "en"): "Heizkreis 1 Weiche supply temperature setpoint",
            ("mixer_one_circuit_operation_state", "en"): "Pump Heizkreis 1 Weiche",
            ("mixer_one_circuit_operation_state", "de"): "Umwälzpumpe Heizkreis 1 Weiche",
        }
        for (key, language), text in expected.items():
            with self.subTest(key=key, language=language):
                self.assertEqual(_render(language, by_key[key], "Heizkreis 1 Weiche"), text)

    def test_names_use_the_description_circuit(self) -> None:
        for description in CIRCUIT_DESCRIPTIONS:
            number = str(description.circuit)
            key = f"{description.domain}.{description.translation_key}"
            with self.subTest(key=key):
                self.assertIn(number, _render("en", description, None))
                self.assertIn(number, _render("de", description, None))

    def test_circuit_name_sensors_stay_plain(self) -> None:
        for description in DESCRIPTIONS:
            if description.key.startswith("central_heating_") and description.key.endswith("_circuit_name"):
                self.assertIsNone(description.circuit, description.key)


class PlaceholderConsistencyTest(unittest.TestCase):
    def test_placeholders_only_with_circuit_and_all_provided(self) -> None:
        for description in DESCRIPTIONS:
            if not description.translation_key:
                continue
            key = f"{description.domain}.{description.translation_key}"
            for language in ("en", "de"):
                template = TRANSLATION_NAMES[language].get(key)
                if template is None:
                    continue
                used = _placeholders_of(template)
                with self.subTest(key=key, language=language, device=description.required_device):
                    if description.circuit is None:
                        self.assertEqual(used, set())
                    else:
                        self.assertTrue(used)
                        self.assertLessEqual(used, set(CIRCUIT_PLACEHOLDERS))

    def test_every_language_uses_the_same_placeholders_as_english(self) -> None:
        # Home Assistant drops a translated name whose placeholders differ from the English one and shows English.
        for key, template in TRANSLATION_NAMES["en"].items():
            for language in ("de",):
                with self.subTest(key=key, language=language):
                    self.assertEqual(_placeholders_of(TRANSLATION_NAMES[language][key]), _placeholders_of(template))

    def test_every_language_has_a_text_with_and_without_name_for_every_placeholder(self) -> None:
        expected = {key for placeholder in CIRCUIT_PLACEHOLDERS for key in (placeholder, f"{placeholder}_named")}
        for language, texts in COMMON_TEXTS.items():
            with self.subTest(language=language):
                self.assertEqual(set(texts), expected)
                for placeholder in CIRCUIT_PLACEHOLDERS:
                    self.assertEqual(_placeholders_of(texts[placeholder]), {"number"})
                    self.assertEqual(_placeholders_of(texts[f"{placeholder}_named"]), {"name"})

    def test_texts_without_and_with_name(self) -> None:
        self.assertEqual(circuit_placeholders(2, None, COMMON_TEXTS["de"])["circuit"], "Heizkreis 2")
        self.assertEqual(circuit_placeholders(2, None, COMMON_TEXTS["en"])["heating_circuit"], "Heating circuit 2")
        self.assertEqual(circuit_placeholders(2, "HK", COMMON_TEXTS["en"])["heating_curve"], "HK heating curve")
        self.assertEqual(circuit_placeholders(2, "HK", COMMON_TEXTS["de"])["heating_curve"], "Heizkurve HK")

    def test_missing_texts_fall_back_to_number_or_name(self) -> None:
        self.assertEqual(circuit_placeholders(3, None, {})["heating_circuit"], "3")
        self.assertEqual(circuit_placeholders(3, "FB", {})["heating_curve"], "FB")

    def test_name_is_used_as_is(self) -> None:
        placeholders = circuit_placeholders(1, "Heizkreis {1} Weiche", COMMON_TEXTS["en"])
        self.assertEqual(placeholders["circuit"], "Heizkreis {1} Weiche")
        self.assertEqual(placeholders["circuit_lower"], "Heizkreis {1} Weiche")

if __name__ == "__main__":
    unittest.main()
