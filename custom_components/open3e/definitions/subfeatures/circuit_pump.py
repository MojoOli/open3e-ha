from typing import Any

from homeassistant.util.json import json_loads

PUMP_NOT_FITTED = 5
"""ErrorState of a circuit without a pump of its own, e.g. if the internal pump supplies it."""


def is_circuit_pump_running(data: Any) -> bool | None:
    """Parse the pump of a heating circuit (features 401 - 404), None on bad input or if there is no pump.

    The operation state of the circuit (1415 - 1418) doesn't tell whether the pump runs: it also runs for frost
    protection while the circuit is off, and can stand still in energy saving while the circuit is on.
    """
    try:
        value = json_loads(data) if isinstance(data, (str, bytes)) else data
        if value.get("ErrorState") == PUMP_NOT_FITTED:
            return None
        return int(value["PowerState"]) > 0
    except (AttributeError, TypeError, ValueError, KeyError):
        return None
