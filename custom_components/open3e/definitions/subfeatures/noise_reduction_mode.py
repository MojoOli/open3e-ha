from enum import StrEnum
from typing import Any

from homeassistant.util.json import json_loads


class NoiseReductionMode(StrEnum):
    NONE = "none"
    LEVEL_1 = "level_1"
    LEVEL_2 = "level_2"


NOISE_REDUCTION_MODE_MAP: dict[int, NoiseReductionMode] = {
    0: NoiseReductionMode.NONE,
    1: NoiseReductionMode.LEVEL_1,
    2: NoiseReductionMode.LEVEL_2,
}


def get_noise_reduction_mode(data: Any) -> NoiseReductionMode | None:
    """Parse integer payload for feature 2634."""
    try:
        value = int(data)
        return NOISE_REDUCTION_MODE_MAP.get(value)
    except (TypeError, ValueError):
        return None


NOISE_REDUCTION_RELEASED = 1
"""`Release` value of feature 2540 that lets the operator use the time program (0 = mode disabled, 2 = installer only)."""


def is_noise_reduction_time_program_enabled(data: Any) -> bool | None:
    """Parse whether the noise reduction time program (feature 2540) is on.

    None on bad input, for the undecoded hex string of Open3e before 0.8.2, and if the mode isn't released for the
    operator: the switch would have no effect then, and the release is an installer setting.
    """
    try:
        value = json_loads(data) if isinstance(data, (str, bytes)) else data
        if int(value["Release"]) != NOISE_REDUCTION_RELEASED:
            return None
        return int(value["Enabled"]) == 1
    except (TypeError, ValueError, KeyError):
        return None
