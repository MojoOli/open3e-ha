from enum import Enum
from typing import Any


class VitodensQuickMode(Enum):
    """Quick selections of the Vitodens. Open3e publishes them in a 3-byte layout that differs from the Vitocal's.

    Every member holds the name of the mode field when writing and when reading, and the mode's number.
    """

    DomesticHotWater = ("SetModeOneTimesHotWater", "ModeOneTimesHotWater", 2)
    """One-off heating of the domestic hot water (features 1006 and 1007)."""
    ExtendedHeating = ("SetModeParty", "ModeParty", 1)
    """Extended heating of a circuit (features 1008 - 1011 and 1024 - 1027)."""

    def __init__(self, target_field: str, current_field: str, mode: int) -> None:
        self.target_field = target_field
        self.current_field = current_field
        self.mode = mode

    def is_active(self, data: Any) -> bool | None:
        """Whether the boiler currently runs this mode, None on bad input or another layout."""
        try:
            return int(data["State"]) == 1 and int(data[self.current_field]) == self.mode
        except (KeyError, TypeError, ValueError):
            return None

    def map_to_api(self, is_on: bool) -> dict[str, int | str]:
        """The payload that starts or stops this mode."""
        return {self.target_field: self.mode, "State": int(is_on), "Unknown": "00"}
