from enum import StrEnum
from typing import Any

from homeassistant.util.json import json_loads


class DiverterValvePosition(StrEnum):
    """Where the diverter valve of a Vitodens sends the water (feature 386)."""
    Heating = "heating"
    Middle = "middle"
    """Used to fill and drain the system."""
    DomesticHotWater = "domestic_hot_water"
    Moving = "moving"
    """Open3e calls it "Driving"."""


_POSITIONS = {
    0: DiverterValvePosition.Heating,
    1: DiverterValvePosition.Middle,
    2: DiverterValvePosition.DomesticHotWater,
    3: DiverterValvePosition.Moving,
}


def get_diverter_valve_position(data: Any) -> DiverterValvePosition | None:
    """Parse the requested valve position, None for unknown codes and on bad input.

    Open3e publishes an enum (`{"ID": 2, "Text": "DomesticHotWater"}`) since 0.11.0 and the bare number before.
    """
    try:
        value = json_loads(data) if isinstance(data, (str, bytes)) else data
        return _POSITIONS.get(int(value["ID"] if isinstance(value, dict) else value))
    except (KeyError, TypeError, ValueError):
        return None
