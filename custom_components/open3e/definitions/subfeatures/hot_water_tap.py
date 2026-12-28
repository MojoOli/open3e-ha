from typing import Any

from homeassistant.util.json import json_loads

from .sensor_status import get_actual_without_sensor_error


def is_hot_water_tap_active(data: Any) -> bool | None:
    """Parse whether hot water is being drawn (feature 272), None on bad input or without a flow sensor.

    Only a boiler without a storage tank has the sensor. Open3e decodes this feature since 0.11.0; older versions
    publish a hex string, which is treated as bad input.
    """
    if get_actual_without_sensor_error(data) is None:
        return None
    try:
        value = json_loads(data) if isinstance(data, (str, bytes)) else data
        return int(value["TapActive"]) > 0
    except (KeyError, TypeError, ValueError):
        return None
