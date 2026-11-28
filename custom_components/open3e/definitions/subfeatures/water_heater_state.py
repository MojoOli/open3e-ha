from typing import Any

from homeassistant.util.json import json_loads

from .domestic_hot_water_operation_state import (
    DomesticHotWaterOperationState,
    get_domestic_hot_water_operation_state,
)
from .sensor_status import SensorStatus, get_sensor_status
from ...const import VIESSMANN_UNAVAILABLE_VALUE, VITODENS_UNAVAILABLE_VALUE


def is_vitocal_temperature_available(temperature: float) -> bool:
    return temperature > VIESSMANN_UNAVAILABLE_VALUE


def is_vitodens_temperature_available(temperature: float) -> bool:
    return temperature != VITODENS_UNAVAILABLE_VALUE


def is_vitocal_domestic_hot_water_on(data: Any) -> bool | None:
    """Read whether domestic hot water preparation is on from feature 531 of a Vitocal.

    The state is an enum ({"ID": 1, "Text": ".."}) or, in older formats, a plain number.
    """
    try:
        state = json_loads(data)["State"]
        state_id = state.get("ID") if isinstance(state, dict) else state
        return state_id == 1
    except (TypeError, ValueError, KeyError, AttributeError):
        return None


def is_vitodens_domestic_hot_water_on(data: Any) -> bool | None:
    """Read whether domestic hot water preparation is on from feature 531 of a Vitodens.

    Accepts {"Mode": 1, "State": {"ID": 1, "Text": "Hot water"}} as well as the plain integers of older Open3e
    versions. Every state but "Off" counts as on.
    """
    state = get_domestic_hot_water_operation_state(data)
    if state is None:
        return None

    return state != DomesticHotWaterOperationState.OFF


def get_vitodens_domestic_hot_water_temperature(data: Any) -> float | None:
    """Read "Actual" of the domestic hot water sensor (feature 271), None if the sensor reports an error."""
    try:
        payload = json_loads(data) if isinstance(data, (str, bytes)) else data
        if "SensorStatus" in payload and get_sensor_status(payload) != SensorStatus.NO_ERROR:
            return None

        return float(payload["Actual"])
    except (TypeError, ValueError, KeyError):
        return None
