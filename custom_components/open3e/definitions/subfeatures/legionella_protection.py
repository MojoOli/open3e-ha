from datetime import time
from enum import StrEnum
from typing import Any

from homeassistant.util.dt import parse_time
from homeassistant.util.json import json_loads


class LegionellaProtectionWeekday(StrEnum):
    Monday = "monday"
    Tuesday = "tuesday"
    Wednesday = "wednesday"
    Thursday = "thursday"
    Friday = "friday"
    Saturday = "saturday"
    Sunday = "sunday" 


    @staticmethod
    def get_lp_weekday(wday: int):
        match wday:
            case 0:
                return LegionellaProtectionWeekday.Monday
            case 1:
                return LegionellaProtectionWeekday.Tuesday
            case 2:
                return LegionellaProtectionWeekday.Wednesday
            case 3:
                return LegionellaProtectionWeekday.Thursday
            case 4:
                return LegionellaProtectionWeekday.Friday
            case 5:
                return LegionellaProtectionWeekday.Saturday
            case 6:
                return LegionellaProtectionWeekday.Sunday
        return None


def get_legionella_protection_weekday(data: Any) -> LegionellaProtectionWeekday | None:
    """Parse the weekday (0 = Monday) of feature 876 or 878, None on bad input."""
    try:
        return LegionellaProtectionWeekday.get_lp_weekday(int(json_loads(data) if isinstance(data, (str, bytes)) else data))
    except (TypeError, ValueError):
        return None


def get_legionella_protection_time(data: Any) -> str | None:
    """Parse a time of day like "15:00:00" of feature 875 or 877, None on bad input."""
    try:
        value = json_loads(data) if isinstance(data, (str, bytes)) else data
        parsed = parse_time(value)
        return parsed.isoformat() if parsed is not None else None
    except (TypeError, ValueError):
        return None


def get_legionella_protection_target_temperature(data: Any) -> float | None:
    """Parse the target temperature of feature 874: {"Setpoint": 65.0} with or without further fields, or a plain number."""
    try:
        value = json_loads(data) if isinstance(data, (str, bytes)) else data
        if isinstance(value, dict):
            value = value["Setpoint"]
        return float(value)
    except (TypeError, ValueError, KeyError):
        return None


def is_legionella_protection_active(data: Any) -> bool | None:
    """Parse feature 873 ({"Mode": 1, "State": 0}, Mode 1 = activated), None on bad input."""
    try:
        value = json_loads(data) if isinstance(data, (str, bytes)) else data
        return int(value["Mode"]) == 1
    except (TypeError, ValueError, KeyError):
        return None


def get_legionella_protection_start(data: Any) -> time | None:
    """Parse the start time "HH:MM" (or "HH:MM:SS") of feature 875, None on bad input."""
    try:
        value = json_loads(data) if isinstance(data, (str, bytes)) else data
        return parse_time(value)
    except (TypeError, ValueError):
        return None


def legionella_protection_start_to_api(value: time) -> str:
    """Map a time of day to the "HH:MM" string feature 875 is written as; seconds are dropped."""
    return value.strftime("%H:%M")


def legionella_protection_weekday_to_api(weekday: LegionellaProtectionWeekday | str) -> int:
    """Map a weekday to the int (0 = Monday) feature 876 is written as."""
    return list(LegionellaProtectionWeekday).index(LegionellaProtectionWeekday(weekday))
