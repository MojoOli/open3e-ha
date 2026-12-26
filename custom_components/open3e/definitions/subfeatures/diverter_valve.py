from enum import StrEnum
from typing import Any

from homeassistant.util.json import json_loads


class DiverterValvePosition(StrEnum):
    """Where the diverter valve of a Vitodens sends the water (feature 386)."""
    Heating = "heating"
    Middle = "middle"
    """Used to fill and drain the system."""
    DomesticHotWater = "domestic_hot_water"


_POSITIONS = {
    0: DiverterValvePosition.Heating,
    1: DiverterValvePosition.Middle,
    2: DiverterValvePosition.DomesticHotWater,
}


def get_diverter_valve_position(data: Any) -> DiverterValvePosition | None:
    """Parse the requested valve position, None for unknown codes and on bad input."""
    try:
        return _POSITIONS.get(int(json_loads(data) if isinstance(data, (str, bytes)) else data))
    except (TypeError, ValueError):
        return None
