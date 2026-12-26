from typing import Any

from .number_field import get_number_field


def get_burner_integral_threshold(data: Any) -> float | None:
    """Parse the integral threshold of the burner (feature 1606) in K·min, None on bad input.

    Open3e publishes tenths: 500 is the factory setting, which is 50 K·min (parameter 1606.4 in the service manual).
    """
    value = get_number_field(data, "IntegralValue")
    return value / 10 if value is not None else None
