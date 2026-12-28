from typing import Any

from homeassistant.util.json import json_loads


def get_number_field(data: Any, field: str) -> float | None:
    """Read a numeric field of a JSON object payload, None if it is missing or not a number."""
    try:
        value = json_loads(data) if isinstance(data, (str, bytes)) else data
        return float(value[field])
    except (TypeError, ValueError, KeyError):
        return None


def get_number(data: Any) -> float | None:
    """Read a payload that is a bare number, None if it isn't one."""
    try:
        return float(json_loads(data) if isinstance(data, (str, bytes)) else data)
    except (TypeError, ValueError):
        return None
