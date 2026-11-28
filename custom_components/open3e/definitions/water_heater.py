from dataclasses import dataclass
from typing import Any, Callable

from homeassistant.const import MAJOR_VERSION

from .devices import Open3eDevices
from .entity_description import Open3eEntityDescription
from .features import Features, Feature
from .subfeatures.dmw_mode import DmwMode
from .subfeatures.water_heater_state import (
    get_vitodens_domestic_hot_water_temperature,
    is_vitocal_domestic_hot_water_on,
    is_vitocal_temperature_available,
    is_vitodens_domestic_hot_water_on,
    is_vitodens_temperature_available,
)

if MAJOR_VERSION >= 2025:
    from homeassistant.components.water_heater import WaterHeaterEntityDescription
else:
    from homeassistant.components.water_heater import WaterHeaterEntityEntityDescription as WaterHeaterEntityDescription


@dataclass(frozen=True)
class Open3eWaterHeaterEntityDescription(
    Open3eEntityDescription, WaterHeaterEntityDescription
):
    """Default water heater entity description for open3e."""
    domain: str = "water_heater"
    temperature_feature: Feature | None = None
    temperature_target_feature: Feature | None = None
    state_feature: Feature | None = None
    efficiency_mode_feature: Feature | None = None
    """Not available on every device, then the efficiency is neither read nor written."""
    operation_modes: tuple[DmwMode, ...] = (DmwMode.Eco, DmwMode.Comfort, DmwMode.Off)
    target_temperature_step: float | None = None
    """Step of the target temperature; None lets Home Assistant derive it from the precision."""
    """The operations offered by the entity, the first one is the initial one."""
    is_temperature_available: Callable[[float], bool] = is_vitocal_temperature_available
    """Tells whether a temperature is a real reading and not the value of a missing sensor."""
    is_on: Callable[[Any], bool | None] = is_vitocal_domestic_hot_water_on
    """Reads from the payload of the state feature whether the hot water preparation is on."""
    parse_current_temperature: Callable[[Any], float | None] | None = None
    """Reads the current temperature from the payload of the temperature feature.
    If None, "Actual" is read, with "Minimum" and "Maximum" as target temperature range."""


WATER_HEATER: tuple[Open3eWaterHeaterEntityDescription, ...] = (
    Open3eWaterHeaterEntityDescription(
        poll_data_features=[
            Features.Temperature.DomesticHotWater,
            Features.Temperature.DomesticHotWaterTarget,
            Features.State.DomesticHotWater,
            Features.State.DomesticHotWaterEfficiency
        ],
        temperature_feature=Features.Temperature.DomesticHotWater,
        temperature_target_feature=Features.Temperature.DomesticHotWaterTarget,
        state_feature=Features.State.DomesticHotWater,
        efficiency_mode_feature=Features.State.DomesticHotWaterEfficiency,
        key="water_heater",
        translation_key="water_heater",
        required_device=Open3eDevices.Vitocal
    ),
    Open3eWaterHeaterEntityDescription(
        poll_data_features=[
            Features.Temperature.DomesticHotWaterSensor,
            Features.Temperature.DomesticHotWaterTemperatureSetpoint,
            Features.State.DomesticHotWaterOperationState
        ],
        temperature_feature=Features.Temperature.DomesticHotWaterSensor,
        temperature_target_feature=Features.Temperature.DomesticHotWaterTemperatureSetpoint,
        state_feature=Features.State.DomesticHotWaterOperationState,
        operation_modes=(DmwMode.Gas, DmwMode.Off),
        # The Vitodens rounds the setpoint to whole degrees
        target_temperature_step=1,
        is_temperature_available=is_vitodens_temperature_available,
        is_on=is_vitodens_domestic_hot_water_on,
        parse_current_temperature=get_vitodens_domestic_hot_water_temperature,
        key="water_heater",
        translation_key="water_heater",
        required_device=Open3eDevices.Vitodens
    ),
)
