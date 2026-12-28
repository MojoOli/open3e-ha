from typing import Any

from homeassistant.util.json import json_loads

from .number_field import get_number_field

_STATES = {"on": True, "off": False}


def is_energy_saving_enabled(data: Any) -> bool | None:
    """Parse whether the energy saving function of a circuit is enabled (features 2426 - 2429), None on bad input."""
    try:
        value = json_loads(data) if isinstance(data, (str, bytes)) else data
        state = value["State"]
        return _STATES.get(state.lower()) if isinstance(state, str) else int(state) > 0
    except (TypeError, ValueError, KeyError):
        return None


def is_room_energy_saving_enabled(data: Any) -> bool | None:
    """Parse whether the pump also follows the room temperature (parameter 2426.2 - 2429.2), None on bad input.

    Open3e doesn't decode this byte and publishes it as the hex string "Unknown".
    """
    try:
        value = json_loads(data) if isinstance(data, (str, bytes)) else data
        return int(value["Unknown"], 16) > 0
    except (TypeError, ValueError, KeyError):
        return None


def get_energy_saving_difference(data: Any) -> float | None:
    """Parse how far the outside temperature may exceed the room setpoint before the pump stops, None on bad input.

    Open3e calls the field "OutsideTemperatureLimit", but it is a difference in kelvin and no outside temperature
    (parameter 2426.1 - 2429.1 in the service manual).
    """
    return get_number_field(data, "OutsideTemperatureLimit")


def get_room_energy_saving_difference(data: Any) -> float | None:
    """Parse how far the room temperature may exceed its setpoint before the pump stops, None on bad input.

    Like the outside temperature, this is a difference in kelvin (parameter 2426.3 - 2429.3 in the service manual).
    """
    return get_number_field(data, "RoomTemperatureLimit")
