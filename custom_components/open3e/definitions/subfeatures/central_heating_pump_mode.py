from enum import StrEnum
from typing import Any

from homeassistant.util.json import json_loads


class CentralHeatingPumpMode(StrEnum):
    """Operating mode of the internal pump of a Vitodens (feature 1240, parameter 1240.0 in the service manual)."""
    Automatic = "automatic"
    OffWhenReduced = "off_when_reduced"


_MODES = {
    1: CentralHeatingPumpMode.Automatic,
    7: CentralHeatingPumpMode.OffWhenReduced,
}


def get_central_heating_pump_mode(data: Any) -> CentralHeatingPumpMode | None:
    """Parse the pump mode, None for undocumented codes and on bad input."""
    try:
        return _MODES.get(int(json_loads(data) if isinstance(data, (str, bytes)) else data))
    except (TypeError, ValueError):
        return None
