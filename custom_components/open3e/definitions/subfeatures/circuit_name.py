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

from ...const import DOMAIN
from ..features import Feature, Features

CIRCUIT_NAME_FEATURES: dict[int, Feature] = {
    1: Features.Misc.CentralHeatingOneCircuitName,
    2: Features.Misc.CentralHeatingTwoCircuitName,
    3: Features.Misc.CentralHeatingThreeCircuitName,
    4: Features.Misc.CentralHeatingFourCircuitName,
}
"""The feature that holds the name of each heating circuit."""

_HEX_PAYLOAD = re.compile(r"(?:[0-9a-fA-F]{2}){4,}|(?:[0-9a-fA-F]{2})+00")


def parse_circuit_name(payload: Any) -> str | None:
    """Return the circuit name from a DID 627-630 payload, or None when it is not a plausible plain-text name.

    Not plausible are: no JSON string, empty or blank text, control characters (e.g. NUL padding) and a string of
    nothing but hex digit pairs (at least four bytes, or fewer with a NUL at the end), which is what older Open3e
    versions publish.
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


CIRCUIT_PLACEHOLDERS: tuple[str, ...] = (
    "circuit",
    "circuit_lower",
    "heating_circuit",
    "flow_circuit",
    "climate_circuit",
    "heating_curve",
)
"""Placeholders of the entity names. A description with `circuit` set gets all of them.

Their texts are in the `common` section of the translation files: `<placeholder>` is used without a boiler-side name
(`{number}` is the circuit number) and reads like the entity names did before the names were read, `<placeholder>_named`
is used with a name (`{name}`).
"""

COMMON_TRANSLATIONS_PREFIX = f"component.{DOMAIN}.common."
"""Prefix of the keys Home Assistant's translation helper returns for the `common` section."""


def circuit_placeholders(circuit: int, name: str | None, texts: Mapping[str, str]) -> dict[str, str]:
    """Build the translation placeholders of an entity that belongs to the given heating circuit.

    `name` is the parsed circuit name, if any; `texts` the `common` translations in Home Assistant's language, keyed
    without the prefix. A missing text falls back to the bare circuit number or name.
    """
    return {
        placeholder: (
            texts.get(f"{placeholder}_named", "{name}") if name else texts.get(placeholder, "{number}")
        ).format(number=circuit, name=name)
        for placeholder in CIRCUIT_PLACEHOLDERS
    }
