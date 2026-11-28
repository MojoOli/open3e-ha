"""Heating circuit names of a Vitodens (DIDs 627-630) and the translation placeholders built from them.

A Vitodens stores a free-text name per heating circuit (e.g. "Heizkreis 1 Weiche"). An Open3e version that decodes these
variable-length data points (open3e discussion #415) publishes it as a JSON string. Older Open3e versions publish the
undecoded bytes as a hex string (e.g. "4865697a6b7265697320312057656963686500"). Hex payloads are deliberately not
decoded: they are treated like any other unusable payload and the entity names keep their default.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from homeassistant.util.json import json_loads

from ..features import Feature, Features

CIRCUIT_NAME_FEATURES: dict[int, Feature] = {
    1: Features.Misc.CentralHeatingOneCircuitName,
    2: Features.Misc.CentralHeatingTwoCircuitName,
    3: Features.Misc.CentralHeatingThreeCircuitName,
    4: Features.Misc.CentralHeatingFourCircuitName,
}
"""The feature that holds the name of each heating circuit."""

_HEX_PAYLOAD = re.compile(r"(?:[0-9a-fA-F]{2}){4,}")


def parse_circuit_name(payload: Any) -> str | None:
    """Return the circuit name from a DID 627-630 payload, or None when it is not a plausible plain-text name.

    Not plausible are: no JSON string, empty or blank text, control characters (e.g. NUL padding) and a string of
    nothing but hex digit pairs (at least four bytes), which is what older Open3e versions publish.
    """
    try:
        name = json_loads(payload)
    except (TypeError, ValueError):
        return None

    if not isinstance(name, str):
        return None

    name = name.strip()
    if not name or not name.isprintable() or _HEX_PAYLOAD.fullmatch(name):
        return None

    return name


# Placeholders of the entity names. A description with `circuit` set gets all of them. Each entry holds the text used
# without a boiler-side name (`{n}` is the circuit number) and the one used with a name (`{name}`). The default texts
# are what the translated names read like without this mechanism, so they depend on the Home Assistant language, which
# is also the language Home Assistant translates the entity names in. Languages without an entry use English.
_PlaceholderTexts = Mapping[str, tuple[str, str]]

_PLACEHOLDER_TEXTS: Mapping[str, _PlaceholderTexts] = {
    "en": {
        "circuit": ("Circuit {n}", "{name}"),
        "circuit_lower": ("circuit {n}", "{name}"),
        "heating_circuit": ("Heating circuit {n}", "{name}"),
        "flow_circuit": ("Flow circuit {n}", "{name}"),
        "climate_circuit": ("Climate circuit {n}", "{name}"),
        "heating_curve": ("Heating curve {n}", "{name} heating curve"),
    },
    "de": {
        "circuit": ("Heizkreis {n}", "{name}"),
        "circuit_lower": ("Heizkreis {n}", "{name}"),
        "heating_circuit": ("Heizkreis {n}", "{name}"),
        "flow_circuit": ("Heizkreis {n}", "{name}"),
        "climate_circuit": ("Heiz-Kühlkreis {n}", "{name}"),
        "heating_curve": ("Heizkurve {n}", "Heizkurve {name}"),
    },
}
DEFAULT_LANGUAGE = "en"


def circuit_placeholders(circuit: int, name: str | None, language: str | None) -> dict[str, str]:
    """Build the translation placeholders of an entity that belongs to the given heating circuit.

    `language` is the Home Assistant language (e.g. "de" or "de-AT"); `name` the parsed circuit name, if any.
    """
    base_language = (language or DEFAULT_LANGUAGE).split("-")[0].lower()
    texts = _PLACEHOLDER_TEXTS.get(base_language, _PLACEHOLDER_TEXTS[DEFAULT_LANGUAGE])

    return {
        placeholder: (named if name else default).format(n=circuit, name=name)
        for placeholder, (default, named) in texts.items()
    }
