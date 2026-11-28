from dataclasses import dataclass
from typing import Callable, Any, Awaitable

from homeassistant.components.number import NumberEntityDescription, NumberDeviceClass
from homeassistant.const import UnitOfTemperature, UnitOfPower, PERCENTAGE, UnitOfTime, EntityCategory

from custom_components.open3e.definitions.subfeatures.buffer import Buffer
from custom_components.open3e.definitions.subfeatures.hysteresis import Hysteresis
from custom_components.open3e.definitions.subfeatures.program import Program
from custom_components.open3e.definitions.subfeatures.smart_grid_temperature_offsets import SmartGridTemperatureOffsets
from custom_components.open3e.definitions.subfeatures.temperature_cooling import TemperatureCooling
from .devices import Open3eDevices
from .entity_description import Open3eEntityDescription
from .features import Features
from .open3e_data import Open3eDataDevice
from .subfeatures.dhw_hysteresis import DhwHysteresis, get_hysteresis_setpoint
from .subfeatures.heating_curve import HeatingCurve
from .subfeatures.legionella_protection import get_legionella_protection_target_temperature
from .subfeatures.mixer_circuit_property import MixerCircuitProperty
from .subfeatures.vitoair_quick_mode import get_vitoair_quick_mode
from .. import Open3eDataUpdateCoordinator
from ..capability.capability import Capability
from ..const import VIESSMANN_TEMP_HEATING_MIN, VIESSMANN_TEMP_HEATING_MAX, VIESSMANN_POWER_MAX_WATT_ELECTRICAL_HEATER, \
    VIESSMANN_POWER_MIN_WATT_ELECTRICAL_HEATER, VIESSMANN_POWER_WATT_ELECTRICAL_HEATER_STEP, \
    VIESSMANN_SMART_GRID_TEMP_MIN, VIESSMANN_SMART_GRID_TEMP_MAX, VIESSMANN_HYSTERESIS_MIN, VIESSMANN_HYSTERESIS_MAX, \
    VITOAIR_QUICK_MODE_RUNTIME_MIN, VITOAIR_QUICK_MODE_RUNTIME_MAX, VITOAIR_QUICK_MODE_RUNTIME_STEP, \
    VITOAIR_QUICK_MODE_RUNTIME_DEFAULT, VIESSMANN_LEGIONELLA_PROTECTION_TEMP_MIN, \
    VIESSMANN_LEGIONELLA_PROTECTION_TEMP_MAX


@dataclass(frozen=True)
class Open3eNumberEntityDescription(
    Open3eEntityDescription, NumberEntityDescription
):
    """Default number entity description for open3e."""
    domain: str = "number"
    get_native_value: Callable[[Any], float] = None
    set_native_value: Callable[[float, Open3eDataDevice, Open3eDataUpdateCoordinator], Awaitable[None]] = None
    local_default_value: float | None = None
    """Set for numbers whose value only lives in HA because no DID holds it. The value starts at this default, is
    restored after a restart and handed to set_local_value; get_native_value and set_native_value are not used."""
    set_local_value: Callable[[float, str | None, Open3eDataDevice, Open3eDataUpdateCoordinator], Awaitable[None]] = None
    """Receives the local value and the latest raw payload of the first poll feature (None when restored at startup)."""


NUMBERS: tuple[Open3eNumberEntityDescription, ...] = (

    ###############
    ### VITOCAL ###
    ###############

    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.ProgramsCircuit1],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_min_value=VIESSMANN_TEMP_HEATING_MIN,
        native_max_value=VIESSMANN_TEMP_HEATING_MAX,
        native_step=1,
        get_native_value=lambda data: data[Program.Reduced.map_to_api_heating()],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_program_temperature(
            set_programs_feature_id=Features.Temperature.ProgramsCircuit1.id,
            program=Program.Reduced,
            temperature=value,
            device=device
        ),
        key="circuit_1_reduced_temperature",
        translation_key="circuit_1_reduced_temperature",
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.ProgramsCircuit1],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_min_value=VIESSMANN_TEMP_HEATING_MIN,
        native_max_value=VIESSMANN_TEMP_HEATING_MAX,
        native_step=1,
        get_native_value=lambda data: data[Program.Normal.map_to_api_heating()],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_program_temperature(
            set_programs_feature_id=Features.Temperature.ProgramsCircuit1.id,
            program=Program.Normal,
            temperature=value,
            device=device
        ),
        key="circuit_1_standard_temperature",
        translation_key="circuit_1_standard_temperature",
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.ProgramsCircuit1],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_min_value=VIESSMANN_TEMP_HEATING_MIN,
        native_max_value=VIESSMANN_TEMP_HEATING_MAX,
        native_step=1,
        get_native_value=lambda data: data[Program.Comfort.map_to_api_heating()],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_program_temperature(
            set_programs_feature_id=Features.Temperature.ProgramsCircuit1.id,
            program=Program.Comfort,
            temperature=value,
            device=device
        ),
        key="circuit_1_comfort_temperature",
        translation_key="circuit_1_comfort_temperature",
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.ProgramsCircuit2],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_min_value=VIESSMANN_TEMP_HEATING_MIN,
        native_max_value=VIESSMANN_TEMP_HEATING_MAX,
        native_step=1,
        get_native_value=lambda data: data[Program.Reduced.map_to_api_heating()],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_program_temperature(
            set_programs_feature_id=Features.Temperature.ProgramsCircuit2.id,
            program=Program.Reduced,
            temperature=value,
            device=device
        ),
        key="circuit_2_reduced_temperature",
        translation_key="circuit_2_reduced_temperature",
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.ProgramsCircuit2],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_min_value=VIESSMANN_TEMP_HEATING_MIN,
        native_max_value=VIESSMANN_TEMP_HEATING_MAX,
        native_step=1,
        get_native_value=lambda data: data[Program.Normal.map_to_api_heating()],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_program_temperature(
            set_programs_feature_id=Features.Temperature.ProgramsCircuit2.id,
            program=Program.Normal,
            temperature=value,
            device=device
        ),
        key="circuit_2_standard_temperature",
        translation_key="circuit_2_standard_temperature",
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.ProgramsCircuit2],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_min_value=VIESSMANN_TEMP_HEATING_MIN,
        native_max_value=VIESSMANN_TEMP_HEATING_MAX,
        native_step=1,
        get_native_value=lambda data: data[Program.Comfort.map_to_api_heating()],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_program_temperature(
            set_programs_feature_id=Features.Temperature.ProgramsCircuit2.id,
            program=Program.Comfort,
            temperature=value,
            device=device
        ),
        key="circuit_2_comfort_temperature",
        translation_key="circuit_2_comfort_temperature",
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.ProgramsCircuit3],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_min_value=VIESSMANN_TEMP_HEATING_MIN,
        native_max_value=VIESSMANN_TEMP_HEATING_MAX,
        native_step=1,
        get_native_value=lambda data: data[Program.Reduced.map_to_api_heating()],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_program_temperature(
            set_programs_feature_id=Features.Temperature.ProgramsCircuit3.id,
            program=Program.Reduced,
            temperature=value,
            device=device
        ),
        key="circuit_3_reduced_temperature",
        translation_key="circuit_3_reduced_temperature",
        required_capabilities=[Capability.Circuit3],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.ProgramsCircuit3],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_min_value=VIESSMANN_TEMP_HEATING_MIN,
        native_max_value=VIESSMANN_TEMP_HEATING_MAX,
        native_step=1,
        get_native_value=lambda data: data[Program.Normal.map_to_api_heating()],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_program_temperature(
            set_programs_feature_id=Features.Temperature.ProgramsCircuit3.id,
            program=Program.Normal,
            temperature=value,
            device=device
        ),
        key="circuit_3_standard_temperature",
        translation_key="circuit_3_standard_temperature",
        required_capabilities=[Capability.Circuit3],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.ProgramsCircuit3],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_min_value=VIESSMANN_TEMP_HEATING_MIN,
        native_max_value=VIESSMANN_TEMP_HEATING_MAX,
        native_step=1,
        get_native_value=lambda data: data[Program.Comfort.map_to_api_heating()],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_program_temperature(
            set_programs_feature_id=Features.Temperature.ProgramsCircuit3.id,
            program=Program.Comfort,
            temperature=value,
            device=device
        ),
        key="circuit_3_comfort_temperature",
        translation_key="circuit_3_comfort_temperature",
        required_capabilities=[Capability.Circuit3],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.ProgramsCircuit4],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_min_value=VIESSMANN_TEMP_HEATING_MIN,
        native_max_value=VIESSMANN_TEMP_HEATING_MAX,
        native_step=1,
        get_native_value=lambda data: data[Program.Reduced.map_to_api_heating()],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_program_temperature(
            set_programs_feature_id=Features.Temperature.ProgramsCircuit4.id,
            program=Program.Reduced,
            temperature=value,
            device=device
        ),
        key="circuit_4_reduced_temperature",
        translation_key="circuit_4_reduced_temperature",
        required_capabilities=[Capability.Circuit4],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.ProgramsCircuit4],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_min_value=VIESSMANN_TEMP_HEATING_MIN,
        native_max_value=VIESSMANN_TEMP_HEATING_MAX,
        native_step=1,
        get_native_value=lambda data: data[Program.Normal.map_to_api_heating()],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_program_temperature(
            set_programs_feature_id=Features.Temperature.ProgramsCircuit4.id,
            program=Program.Normal,
            temperature=value,
            device=device
        ),
        key="circuit_4_standard_temperature",
        translation_key="circuit_4_standard_temperature",
        required_capabilities=[Capability.Circuit4],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.ProgramsCircuit4],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_min_value=VIESSMANN_TEMP_HEATING_MIN,
        native_max_value=VIESSMANN_TEMP_HEATING_MAX,
        native_step=1,
        get_native_value=lambda data: data[Program.Comfort.map_to_api_heating()],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_program_temperature(
            set_programs_feature_id=Features.Temperature.ProgramsCircuit4.id,
            program=Program.Comfort,
            temperature=value,
            device=device
        ),
        key="circuit_4_comfort_temperature",
        translation_key="circuit_4_comfort_temperature",
        required_capabilities=[Capability.Circuit4],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.CoolingProgramsCircuit1],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_min_value=VIESSMANN_TEMP_HEATING_MIN,
        native_max_value=VIESSMANN_TEMP_HEATING_MAX,
        native_step=1,
        get_native_value=lambda data: data[Program.Reduced.map_to_api_cooling()],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_program_temperature_cooling(
            set_programs_feature_id=Features.Temperature.CoolingProgramsCircuit1.id,
            program=Program.Reduced,
            temperature=value,
            device=device
        ),
        key="circuit_1_reduced_cooling",
        translation_key="circuit_1_reduced_cooling",
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.CoolingProgramsCircuit1],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_min_value=VIESSMANN_TEMP_HEATING_MIN,
        native_max_value=VIESSMANN_TEMP_HEATING_MAX,
        native_step=1,
        get_native_value=lambda data: data[Program.Normal.map_to_api_cooling()],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_program_temperature_cooling(
            set_programs_feature_id=Features.Temperature.CoolingProgramsCircuit1.id,
            program=Program.Normal,
            temperature=value,
            device=device
        ),
        key="circuit_1_standard_cooling",
        translation_key="circuit_1_standard_cooling",
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.CoolingProgramsCircuit1],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_min_value=VIESSMANN_TEMP_HEATING_MIN,
        native_max_value=VIESSMANN_TEMP_HEATING_MAX,
        native_step=1,
        get_native_value=lambda data: data[Program.Comfort.map_to_api_cooling()],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_program_temperature_cooling(
            set_programs_feature_id=Features.Temperature.CoolingProgramsCircuit1.id,
            program=Program.Comfort,
            temperature=value,
            device=device
        ),
        key="circuit_1_comfort_cooling",
        translation_key="circuit_1_comfort_cooling",
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.CoolingProgramsCircuit2],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_min_value=VIESSMANN_TEMP_HEATING_MIN,
        native_max_value=VIESSMANN_TEMP_HEATING_MAX,
        native_step=1,
        get_native_value=lambda data: data[Program.Reduced.map_to_api_cooling()],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_program_temperature_cooling(
            set_programs_feature_id=Features.Temperature.CoolingProgramsCircuit2.id,
            program=Program.Reduced,
            temperature=value,
            device=device
        ),
        key="circuit_2_reduced_cooling",
        translation_key="circuit_2_reduced_cooling",
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.CoolingProgramsCircuit2],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_min_value=VIESSMANN_TEMP_HEATING_MIN,
        native_max_value=VIESSMANN_TEMP_HEATING_MAX,
        native_step=1,
        get_native_value=lambda data: data[Program.Normal.map_to_api_cooling()],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_program_temperature_cooling(
            set_programs_feature_id=Features.Temperature.CoolingProgramsCircuit2.id,
            program=Program.Normal,
            temperature=value,
            device=device
        ),
        key="circuit_2_standard_cooling",
        translation_key="circuit_2_standard_cooling",
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.CoolingProgramsCircuit2],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_min_value=VIESSMANN_TEMP_HEATING_MIN,
        native_max_value=VIESSMANN_TEMP_HEATING_MAX,
        native_step=1,
        get_native_value=lambda data: data[Program.Comfort.map_to_api_cooling()],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_program_temperature_cooling(
            set_programs_feature_id=Features.Temperature.CoolingProgramsCircuit2.id,
            program=Program.Comfort,
            temperature=value,
            device=device
        ),
        key="circuit_2_comfort_cooling",
        translation_key="circuit_2_comfort_cooling",
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.CoolingProgramsCircuit3],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_min_value=VIESSMANN_TEMP_HEATING_MIN,
        native_max_value=VIESSMANN_TEMP_HEATING_MAX,
        native_step=1,
        get_native_value=lambda data: data[Program.Reduced.map_to_api_cooling()],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_program_temperature_cooling(
            set_programs_feature_id=Features.Temperature.CoolingProgramsCircuit3.id,
            program=Program.Reduced,
            temperature=value,
            device=device
        ),
        key="circuit_3_reduced_cooling",
        translation_key="circuit_3_reduced_cooling",
        required_capabilities=[Capability.Circuit3],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.CoolingProgramsCircuit3],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_min_value=VIESSMANN_TEMP_HEATING_MIN,
        native_max_value=VIESSMANN_TEMP_HEATING_MAX,
        native_step=1,
        get_native_value=lambda data: data[Program.Normal.map_to_api_cooling()],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_program_temperature_cooling(
            set_programs_feature_id=Features.Temperature.CoolingProgramsCircuit3.id,
            program=Program.Normal,
            temperature=value,
            device=device
        ),
        key="circuit_3_standard_cooling",
        translation_key="circuit_3_standard_cooling",
        required_capabilities=[Capability.Circuit3],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.CoolingProgramsCircuit3],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_min_value=VIESSMANN_TEMP_HEATING_MIN,
        native_max_value=VIESSMANN_TEMP_HEATING_MAX,
        native_step=1,
        get_native_value=lambda data: data[Program.Comfort.map_to_api_cooling()],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_program_temperature_cooling(
            set_programs_feature_id=Features.Temperature.CoolingProgramsCircuit3.id,
            program=Program.Comfort,
            temperature=value,
            device=device
        ),
        key="circuit_3_comfort_cooling",
        translation_key="circuit_3_comfort_cooling",
        required_capabilities=[Capability.Circuit3],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.CoolingProgramsCircuit4],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_min_value=VIESSMANN_TEMP_HEATING_MIN,
        native_max_value=VIESSMANN_TEMP_HEATING_MAX,
        native_step=1,
        get_native_value=lambda data: data[Program.Reduced.map_to_api_cooling()],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_program_temperature_cooling(
            set_programs_feature_id=Features.Temperature.CoolingProgramsCircuit4.id,
            program=Program.Reduced,
            temperature=value,
            device=device
        ),
        key="circuit_4_reduced_cooling",
        translation_key="circuit_4_reduced_cooling",
        required_capabilities=[Capability.Circuit4],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.CoolingProgramsCircuit4],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_min_value=VIESSMANN_TEMP_HEATING_MIN,
        native_max_value=VIESSMANN_TEMP_HEATING_MAX,
        native_step=1,
        get_native_value=lambda data: data[Program.Normal.map_to_api_cooling()],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_program_temperature_cooling(
            set_programs_feature_id=Features.Temperature.CoolingProgramsCircuit4.id,
            program=Program.Normal,
            temperature=value,
            device=device
        ),
        key="circuit_4_standard_cooling",
        translation_key="circuit_4_standard_cooling",
        required_capabilities=[Capability.Circuit4],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.CoolingProgramsCircuit4],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_min_value=VIESSMANN_TEMP_HEATING_MIN,
        native_max_value=VIESSMANN_TEMP_HEATING_MAX,
        native_step=1,
        get_native_value=lambda data: data[Program.Comfort.map_to_api_cooling()],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_program_temperature_cooling(
            set_programs_feature_id=Features.Temperature.CoolingProgramsCircuit4.id,
            program=Program.Comfort,
            temperature=value,
            device=device
        ),
        key="circuit_4_comfort_cooling",
        translation_key="circuit_4_comfort_cooling",
        required_capabilities=[Capability.Circuit4],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Power.MaxElectricalHeater],
        native_unit_of_measurement=UnitOfPower.WATT,
        device_class=NumberDeviceClass.POWER,
        native_min_value=VIESSMANN_POWER_MIN_WATT_ELECTRICAL_HEATER,
        native_max_value=VIESSMANN_POWER_MAX_WATT_ELECTRICAL_HEATER,
        native_step=VIESSMANN_POWER_WATT_ELECTRICAL_HEATER_STEP,
        get_native_value=lambda data: data,
        set_native_value=lambda value, device, coordinator: coordinator.async_set_max_power_electrical_heater(
            feature_id=Features.Power.MaxElectricalHeater.id,
            max_power=value,
            device=device
        ),
        key="heater_max_power",
        translation_key="heater_max_power",
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.SmartGridTemperatureOffsets],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        icon="mdi:thermometer-chevron-up",
        native_min_value=VIESSMANN_SMART_GRID_TEMP_MIN,
        native_max_value=VIESSMANN_SMART_GRID_TEMP_MAX,
        get_native_value=lambda data: data[SmartGridTemperatureOffsets.IncreaseRoomTemperatureHeating],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_smart_grid_temperature_offset(
            feature_id=Features.Temperature.SmartGridTemperatureOffsets.id,
            offset=SmartGridTemperatureOffsets.IncreaseRoomTemperatureHeating,
            value=value,
            device=device
        ),
        key="smartgrid_increase_heating_room_temperature",
        translation_key="smartgrid_increase_heating_room_temperature",
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.SmartGridTemperatureOffsets],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        icon="mdi:thermometer-chevron-down",
        native_min_value=VIESSMANN_SMART_GRID_TEMP_MIN,
        native_max_value=VIESSMANN_SMART_GRID_TEMP_MAX,
        get_native_value=lambda data: data[SmartGridTemperatureOffsets.DecreaseRoomTemperatureCooling],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_smart_grid_temperature_offset(
            feature_id=Features.Temperature.SmartGridTemperatureOffsets.id,
            offset=SmartGridTemperatureOffsets.DecreaseRoomTemperatureCooling,
            value=value,
            device=device
        ),
        key="smartgrid_decrease_cooling_room_temperature",
        translation_key="smartgrid_decrease_cooling_room_temperature",
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.SmartGridTemperatureOffsets],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        icon="mdi:thermometer-chevron-up",
        native_min_value=VIESSMANN_SMART_GRID_TEMP_MIN,
        native_max_value=VIESSMANN_SMART_GRID_TEMP_MAX,
        get_native_value=lambda data: data[SmartGridTemperatureOffsets.IncreaseBufferTemperatureHeating],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_smart_grid_temperature_offset(
            feature_id=Features.Temperature.SmartGridTemperatureOffsets.id,
            offset=SmartGridTemperatureOffsets.IncreaseBufferTemperatureHeating,
            value=value,
            device=device
        ),
        key="smartgrid_increase_heating_buffer_temperature",
        translation_key="smartgrid_increase_heating_buffer_temperature",
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.SmartGridTemperatureOffsets],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        icon="mdi:thermometer-chevron-down",
        native_min_value=VIESSMANN_SMART_GRID_TEMP_MIN,
        native_max_value=VIESSMANN_SMART_GRID_TEMP_MAX,
        get_native_value=lambda data: data[SmartGridTemperatureOffsets.DecreaseBufferTemperatureCooling],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_smart_grid_temperature_offset(
            feature_id=Features.Temperature.SmartGridTemperatureOffsets.id,
            offset=SmartGridTemperatureOffsets.DecreaseBufferTemperatureCooling,
            value=value,
            device=device
        ),
        key="smartgrid_decrease_cooling_buffer_temperature",
        translation_key="smartgrid_decrease_cooling_buffer_temperature",
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.SmartGridTemperatureOffsets],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        icon="mdi:thermometer-chevron-up",
        native_min_value=VIESSMANN_SMART_GRID_TEMP_MIN,
        native_max_value=VIESSMANN_SMART_GRID_TEMP_MAX,
        get_native_value=lambda data: data[SmartGridTemperatureOffsets.IncreaseDHWTemperature],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_smart_grid_temperature_offset(
            feature_id=Features.Temperature.SmartGridTemperatureOffsets.id,
            offset=SmartGridTemperatureOffsets.IncreaseDHWTemperature,
            value=value,
            device=device
        ),
        key="smartgrid_increase_dhw_temperature",
        translation_key="smartgrid_increase_dhw_temperature",
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.FlowCircuit1Cooling],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        icon="mdi:snowflake-thermometer",
        native_min_value=10,
        native_max_value=25,
        get_native_value=lambda data: data[TemperatureCooling.EffectiveSetTemperature],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_temperature_cooling(
            feature_id=Features.Temperature.FlowCircuit1Cooling.id,
            value=value,
            device=device
        ),
        key="heating_circuit_1_flow_setpoint_cooling",
        translation_key="heating_circuit_1_flow_setpoint_cooling",
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.FlowCircuit2Cooling],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        icon="mdi:snowflake-thermometer",
        native_min_value=10,
        native_max_value=25,
        get_native_value=lambda data: data[TemperatureCooling.EffectiveSetTemperature],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_temperature_cooling(
            feature_id=Features.Temperature.FlowCircuit2Cooling.id,
            value=value,
            device=device
        ),
        key="heating_circuit_2_flow_setpoint_cooling",
        translation_key="heating_circuit_2_flow_setpoint_cooling",
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.FlowCircuit3Cooling],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        icon="mdi:snowflake-thermometer",
        native_min_value=10,
        native_max_value=25,
        get_native_value=lambda data: data[TemperatureCooling.EffectiveSetTemperature],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_temperature_cooling(
            feature_id=Features.Temperature.FlowCircuit3Cooling.id,
            value=value,
            device=device
        ),
        key="heating_circuit_3_flow_setpoint_cooling",
        translation_key="heating_circuit_3_flow_setpoint_cooling",
        required_capabilities=[Capability.Circuit3],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.FlowCircuit4Cooling],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        icon="mdi:snowflake-thermometer",
        native_min_value=10,
        native_max_value=25,
        get_native_value=lambda data: data[TemperatureCooling.EffectiveSetTemperature],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_temperature_cooling(
            feature_id=Features.Temperature.FlowCircuit4Cooling.id,
            value=value,
            device=device
        ),
        key="heating_circuit_4_flow_setpoint_cooling",
        translation_key="heating_circuit_4_flow_setpoint_cooling",
        required_capabilities=[Capability.Circuit4],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.FlowCircuit1CoolingHysteresis],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        icon="mdi:thermometer-chevron-up",
        native_min_value=VIESSMANN_HYSTERESIS_MIN,
        native_max_value=VIESSMANN_HYSTERESIS_MAX,
        get_native_value=lambda data: data[Hysteresis.On],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_hysteresis(
            feature_id=Features.Temperature.FlowCircuit1CoolingHysteresis.id,
            hysteresis=Hysteresis.On,
            value=value,
            device=device
        ),
        key="heating_circuit_1_cooling_hysteresis_on",
        translation_key="heating_circuit_1_cooling_hysteresis_on",
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.FlowCircuit2CoolingHysteresis],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        icon="mdi:thermometer-chevron-up",
        native_min_value=VIESSMANN_HYSTERESIS_MIN,
        native_max_value=VIESSMANN_HYSTERESIS_MAX,
        get_native_value=lambda data: data[Hysteresis.On],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_hysteresis(
            feature_id=Features.Temperature.FlowCircuit2CoolingHysteresis.id,
            hysteresis=Hysteresis.On,
            value=value,
            device=device
        ),
        key="heating_circuit_2_cooling_hysteresis_on",
        translation_key="heating_circuit_2_cooling_hysteresis_on",
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.FlowCircuit3CoolingHysteresis],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        icon="mdi:thermometer-chevron-up",
        native_min_value=VIESSMANN_HYSTERESIS_MIN,
        native_max_value=VIESSMANN_HYSTERESIS_MAX,
        get_native_value=lambda data: data[Hysteresis.On],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_hysteresis(
            feature_id=Features.Temperature.FlowCircuit3CoolingHysteresis.id,
            hysteresis=Hysteresis.On,
            value=value,
            device=device
        ),
        key="heating_circuit_3_cooling_hysteresis_on",
        translation_key="heating_circuit_3_cooling_hysteresis_on",
        required_capabilities=[Capability.Circuit3],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.FlowCircuit4CoolingHysteresis],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        icon="mdi:thermometer-chevron-up",
        native_min_value=VIESSMANN_HYSTERESIS_MIN,
        native_max_value=VIESSMANN_HYSTERESIS_MAX,
        get_native_value=lambda data: data[Hysteresis.On],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_hysteresis(
            feature_id=Features.Temperature.FlowCircuit4CoolingHysteresis.id,
            hysteresis=Hysteresis.On,
            value=value,
            device=device
        ),
        key="heating_circuit_4_cooling_hysteresis_on",
        translation_key="heating_circuit_4_cooling_hysteresis_on",
        required_capabilities=[Capability.Circuit4],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.FlowCircuit1CoolingHysteresis],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        icon="mdi:thermometer-lines",
        native_min_value=VIESSMANN_HYSTERESIS_MIN,
        native_max_value=VIESSMANN_HYSTERESIS_MAX,
        get_native_value=lambda data: data[Hysteresis.Off],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_hysteresis(
            feature_id=Features.Temperature.FlowCircuit1CoolingHysteresis.id,
            hysteresis=Hysteresis.Off,
            value=value,
            device=device
        ),
        key="heating_circuit_1_cooling_hysteresis_off",
        translation_key="heating_circuit_1_cooling_hysteresis_off",
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.FlowCircuit2CoolingHysteresis],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        icon="mdi:thermometer-lines",
        native_min_value=VIESSMANN_HYSTERESIS_MIN,
        native_max_value=VIESSMANN_HYSTERESIS_MAX,
        get_native_value=lambda data: data[Hysteresis.Off],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_hysteresis(
            feature_id=Features.Temperature.FlowCircuit2CoolingHysteresis.id,
            hysteresis=Hysteresis.Off,
            value=value,
            device=device
        ),
        key="heating_circuit_2_cooling_hysteresis_off",
        translation_key="heating_circuit_2_cooling_hysteresis_off",
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.FlowCircuit3CoolingHysteresis],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        icon="mdi:thermometer-lines",
        native_min_value=VIESSMANN_HYSTERESIS_MIN,
        native_max_value=VIESSMANN_HYSTERESIS_MAX,
        get_native_value=lambda data: data[Hysteresis.Off],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_hysteresis(
            feature_id=Features.Temperature.FlowCircuit3CoolingHysteresis.id,
            hysteresis=Hysteresis.Off,
            value=value,
            device=device
        ),
        key="heating_circuit_3_cooling_hysteresis_off",
        translation_key="heating_circuit_3_cooling_hysteresis_off",
        required_capabilities=[Capability.Circuit3],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.FlowCircuit4CoolingHysteresis],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        icon="mdi:thermometer-lines",
        native_min_value=VIESSMANN_HYSTERESIS_MIN,
        native_max_value=VIESSMANN_HYSTERESIS_MAX,
        get_native_value=lambda data: data[Hysteresis.Off],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_hysteresis(
            feature_id=Features.Temperature.FlowCircuit4CoolingHysteresis.id,
            hysteresis=Hysteresis.Off,
            value=value,
            device=device
        ),
        key="heating_circuit_4_cooling_hysteresis_off",
        translation_key="heating_circuit_4_cooling_hysteresis_off",
        required_capabilities=[Capability.Circuit4],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.BufferMinMax],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        icon="mdi:thermometer-low",
        native_min_value=5,
        native_max_value=25,
        get_native_value=lambda data: data[Buffer.Min],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_buffer_temperature(
            feature_id=Features.Temperature.BufferMinMax.id,
            buffer=Buffer.Min,
            value=value,
            device=device
        ),
        key="buffer_min_temperature",
        translation_key="buffer_min_temperature",
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.BufferMinMax],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        icon="mdi:thermometer-high",
        native_min_value=25,
        native_max_value=75,
        get_native_value=lambda data: data[Buffer.Max],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_buffer_temperature(
            feature_id=Features.Temperature.BufferMinMax.id,
            buffer=Buffer.Max,
            value=value,
            device=device
        ),
        key="buffer_max_temperature",
        translation_key="buffer_max_temperature",
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.State.CircuitFrostProtection],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        icon="mdi:snowflake-melt",
        native_min_value=-9,
        native_max_value=3,
        get_native_value=lambda data: data["Temperature"],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_frost_protection_temperature(
            feature_id=Features.State.CircuitFrostProtection.id,
            value=value,
            device=device
        ),
        key="frost_protection_temperature",
        translation_key="frost_protection_temperature",
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.State.FlowCircuit1HeatingCurve],
        icon="mdi:slope-uphill",
        native_min_value=0.2,
        native_max_value=3.5,
        native_step=0.1,
        get_native_value=lambda data: data[HeatingCurve.Gradient],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_heating_curve(
            feature_id=Features.State.FlowCircuit1HeatingCurve.id,
            heating_curve=HeatingCurve.Gradient,
            value=value,
            device=device
        ),
        key="circuit_1_heating_curve_slope",
        translation_key="circuit_1_heating_curve_slope",
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.State.FlowCircuit2HeatingCurve],
        icon="mdi:slope-uphill",
        native_min_value=0.2,
        native_max_value=3.5,
        native_step=0.1,
        get_native_value=lambda data: data[HeatingCurve.Gradient],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_heating_curve(
            feature_id=Features.State.FlowCircuit2HeatingCurve.id,
            heating_curve=HeatingCurve.Gradient,
            value=value,
            device=device
        ),
        key="circuit_2_heating_curve_slope",
        translation_key="circuit_2_heating_curve_slope",
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.State.FlowCircuit3HeatingCurve],
        icon="mdi:slope-uphill",
        native_min_value=0.2,
        native_max_value=3.5,
        native_step=0.1,
        get_native_value=lambda data: data[HeatingCurve.Gradient],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_heating_curve(
            feature_id=Features.State.FlowCircuit3HeatingCurve.id,
            heating_curve=HeatingCurve.Gradient,
            value=value,
            device=device
        ),
        key="circuit_3_heating_curve_slope",
        translation_key="circuit_3_heating_curve_slope",
        required_capabilities=[Capability.Circuit3],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.State.FlowCircuit4HeatingCurve],
        icon="mdi:slope-uphill",
        native_min_value=0.2,
        native_max_value=3.5,
        native_step=0.1,
        get_native_value=lambda data: data[HeatingCurve.Gradient],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_heating_curve(
            feature_id=Features.State.FlowCircuit4HeatingCurve.id,
            heating_curve=HeatingCurve.Gradient,
            value=value,
            device=device
        ),
        key="circuit_4_heating_curve_slope",
        translation_key="circuit_4_heating_curve_slope",
        required_capabilities=[Capability.Circuit4],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.State.FlowCircuit1HeatingCurve],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        icon="mdi:plus-minus-variant",
        native_min_value=-13,
        native_max_value=40,
        native_step=1,
        get_native_value=lambda data: data[HeatingCurve.Level],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_heating_curve(
            feature_id=Features.State.FlowCircuit1HeatingCurve.id,
            heating_curve=HeatingCurve.Level,
            value=value,
            device=device
        ),
        key="circuit_1_heating_curve_level",
        translation_key="circuit_1_heating_curve_level",
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.State.FlowCircuit2HeatingCurve],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        icon="mdi:plus-minus-variant",
        native_min_value=-13,
        native_max_value=40,
        native_step=1,
        get_native_value=lambda data: data[HeatingCurve.Level],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_heating_curve(
            feature_id=Features.State.FlowCircuit2HeatingCurve.id,
            heating_curve=HeatingCurve.Level,
            value=value,
            device=device
        ),
        key="circuit_2_heating_curve_level",
        translation_key="circuit_2_heating_curve_level",
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.State.MixerTwoCircuitProperty],
        native_unit_of_measurement=UnitOfTemperature.KELVIN,
        device_class=NumberDeviceClass.TEMPERATURE_DELTA,
        entity_registry_enabled_default=False,
        icon="mdi:thermometer-plus",
        native_min_value=0,
        native_max_value=20,
        native_step=1,
        get_native_value=lambda data: data[MixerCircuitProperty.FlowTemperatureOffset],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_flow_temperature_offset(
            feature_id=Features.State.MixerTwoCircuitProperty.id,
            value=value,
            device=device
        ),
        key="circuit_2_flow_temperature_offset",
        translation_key="circuit_2_flow_temperature_offset",
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.State.FlowCircuit3HeatingCurve],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        icon="mdi:plus-minus-variant",
        native_min_value=-13,
        native_max_value=40,
        native_step=1,
        get_native_value=lambda data: data[HeatingCurve.Level],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_heating_curve(
            feature_id=Features.State.FlowCircuit3HeatingCurve.id,
            heating_curve=HeatingCurve.Level,
            value=value,
            device=device
        ),
        key="circuit_3_heating_curve_level",
        translation_key="circuit_3_heating_curve_level",
        required_capabilities=[Capability.Circuit3],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.State.FlowCircuit4HeatingCurve],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        icon="mdi:plus-minus-variant",
        native_min_value=-13,
        native_max_value=40,
        native_step=1,
        get_native_value=lambda data: data[HeatingCurve.Level],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_heating_curve(
            feature_id=Features.State.FlowCircuit4HeatingCurve.id,
            heating_curve=HeatingCurve.Level,
            value=value,
            device=device
        ),
        key="circuit_4_heating_curve_level",
        translation_key="circuit_4_heating_curve_level",
        required_capabilities=[Capability.Circuit4],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.DomesticHotWaterHysteresis],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        icon="mdi:thermometer-chevron-up",
        native_min_value=0,
        native_max_value=10,
        native_step=1,
        get_native_value=lambda data: data[DhwHysteresis.On],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_dhw_hysteresis(
            feature_id=Features.Temperature.DomesticHotWaterHysteresis.id,
            hysteresis=DhwHysteresis.On,
            value=value,
            device=device
        ),
        key="dhw_hysteresis_on",
        translation_key="dhw_hysteresis_on",
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.DomesticHotWaterHysteresis],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        icon="mdi:thermometer-chevron-down",
        native_min_value=0,
        native_max_value=10,
        native_step=1,
        get_native_value=lambda data: data[DhwHysteresis.Off],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_dhw_hysteresis(
            feature_id=Features.Temperature.DomesticHotWaterHysteresis.id,
            hysteresis=DhwHysteresis.Off,
            value=value,
            device=device
        ),
        key="dhw_hysteresis_off",
        translation_key="dhw_hysteresis_off",
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.BufferHysteresis],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        icon="mdi:thermometer-chevron-up",
        native_min_value=0,
        native_max_value=10,
        native_step=1,
        get_native_value=lambda data: get_hysteresis_setpoint(data, DhwHysteresis.On),
        set_native_value=lambda value, device, coordinator: coordinator.async_set_dhw_hysteresis(
            feature_id=Features.Temperature.BufferHysteresis.id,
            hysteresis=DhwHysteresis.On,
            value=value,
            device=device
        ),
        key="buffer_hysteresis_on",
        translation_key="buffer_hysteresis_on",
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.BufferHysteresis],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        icon="mdi:thermometer-chevron-down",
        native_min_value=0,
        native_max_value=10,
        native_step=1,
        get_native_value=lambda data: get_hysteresis_setpoint(data, DhwHysteresis.Off),
        set_native_value=lambda value, device, coordinator: coordinator.async_set_dhw_hysteresis(
            feature_id=Features.Temperature.BufferHysteresis.id,
            hysteresis=DhwHysteresis.Off,
            value=value,
            device=device
        ),
        key="buffer_hysteresis_off",
        translation_key="buffer_hysteresis_off",
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Speed.Circuit1Pump],
        native_unit_of_measurement=PERCENTAGE,
        device_class=NumberDeviceClass.SPEED,
        icon="mdi:pump",
        native_min_value=20,
        native_max_value=100,
        native_step=1,
        get_native_value=lambda data: data["Setpoint"],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_circuit_pump_speed(
            feature_id=Features.Speed.Circuit1Pump.id,
            speed=value,
            device=device
        ),
        key="circuit_1_pump_speed",
        translation_key="circuit_1_pump_speed",
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Speed.Circuit2Pump],
        native_unit_of_measurement=PERCENTAGE,
        device_class=NumberDeviceClass.SPEED,
        icon="mdi:pump",
        native_min_value=20,
        native_max_value=100,
        native_step=1,
        get_native_value=lambda data: data["Setpoint"],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_circuit_pump_speed(
            feature_id=Features.Speed.Circuit2Pump.id,
            speed=value,
            device=device
        ),
        key="circuit_2_pump_speed",
        translation_key="circuit_2_pump_speed",
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Speed.Circuit3Pump],
        native_unit_of_measurement=PERCENTAGE,
        device_class=NumberDeviceClass.SPEED,
        icon="mdi:pump",
        native_min_value=20,
        native_max_value=100,
        native_step=1,
        get_native_value=lambda data: data["Setpoint"],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_circuit_pump_speed(
            feature_id=Features.Speed.Circuit3Pump.id,
            speed=value,
            device=device
        ),
        key="circuit_3_pump_speed",
        translation_key="circuit_3_pump_speed",
        required_capabilities=[Capability.Circuit3],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Speed.Circuit4Pump],
        native_unit_of_measurement=PERCENTAGE,
        device_class=NumberDeviceClass.SPEED,
        icon="mdi:pump",
        native_min_value=20,
        native_max_value=100,
        native_step=1,
        get_native_value=lambda data: data["Setpoint"],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_circuit_pump_speed(
            feature_id=Features.Speed.Circuit4Pump.id,
            speed=value,
            device=device
        ),
        key="circuit_4_pump_speed",
        translation_key="circuit_4_pump_speed",
        required_capabilities=[Capability.Circuit4],
        required_device=Open3eDevices.Vitocal
    ),

    ##################
    ### Vitocharge ###
    ##################
    Open3eNumberEntityDescription(
        poll_data_features=[Features.State.BackUpBox],
        native_unit_of_measurement=PERCENTAGE,
        device_class=NumberDeviceClass.BATTERY,
        icon="mdi:battery",
        native_min_value=0,
        native_max_value=100,
        native_step=1,
        get_native_value=lambda data: data["DischargeLimit"],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_backup_box_discharge_limit_percentage(
            feature_id=Features.State.BackUpBox.id,
            backup_box_discharge_limit_percentage=value,
            device=device
        ),
        key="backup_box_discharge_limit_percentage",
        translation_key="backup_box_discharge_limit_percentage",
        required_device=Open3eDevices.Vitocharge
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.State.MaximumRechargePower],
        native_unit_of_measurement=UnitOfPower.WATT,
        device_class=NumberDeviceClass.POWER,
        icon="mdi:lightning-bolt",
        native_min_value=0,
        native_max_value=8000,
        native_step=1,
        get_native_value=lambda data: data,
        set_native_value=lambda value, device, coordinator: coordinator.async_set_maximum_recharge_power(
            feature_id=Features.State.MaximumRechargePower.id,
            maximum_recharge_power=value,
            device=device
        ),
        key="maximum_recharge_power",
        translation_key="maximum_recharge_power",
        required_device=Open3eDevices.Vitocharge
    ),

    ##################
    ###  Vitodens  ###
    ##################
    # DID 424: MixerOneCircuitRoomTemperatureSetpoint
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.MixerOneCircuitRoomTemperatureSetpoint],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_min_value=VIESSMANN_TEMP_HEATING_MIN,
        native_max_value=VIESSMANN_TEMP_HEATING_MAX,
        native_step=1,
        get_native_value=lambda data: data[Program.Reduced.map_to_api_heating()],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_program_temperature(
            set_programs_feature_id=Features.Temperature.MixerOneCircuitRoomTemperatureSetpoint.id,
            program=Program.Reduced,
            temperature=value,
            device=device
        ),
        key="mixer_one_circuit_room_temperature_reduced",
        translation_key="mixer_one_circuit_room_temperature_reduced",
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.MixerOneCircuitRoomTemperatureSetpoint],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_min_value=VIESSMANN_TEMP_HEATING_MIN,
        native_max_value=VIESSMANN_TEMP_HEATING_MAX,
        native_step=1,
        get_native_value=lambda data: data[Program.Normal.map_to_api_heating()],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_program_temperature(
            set_programs_feature_id=Features.Temperature.MixerOneCircuitRoomTemperatureSetpoint.id,
            program=Program.Normal,
            temperature=value,
            device=device
        ),
        key="mixer_one_circuit_room_temperature_standard",
        translation_key="mixer_one_circuit_room_temperature_standard",
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.MixerOneCircuitRoomTemperatureSetpoint],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_min_value=VIESSMANN_TEMP_HEATING_MIN,
        native_max_value=VIESSMANN_TEMP_HEATING_MAX,
        native_step=1,
        get_native_value=lambda data: data[Program.Comfort.map_to_api_heating()],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_program_temperature(
            set_programs_feature_id=Features.Temperature.MixerOneCircuitRoomTemperatureSetpoint.id,
            program=Program.Comfort,
            temperature=value,
            device=device
        ),
        key="mixer_one_circuit_room_temperature_comfort",
        translation_key="mixer_one_circuit_room_temperature_comfort",
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.State.FlowCircuit1HeatingCurve],
        icon="mdi:slope-uphill",
        native_min_value=0.2,
        native_max_value=3.5,
        native_step=0.1,
        get_native_value=lambda data: data[HeatingCurve.Gradient],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_heating_curve(
            feature_id=Features.State.FlowCircuit1HeatingCurve.id,
            heating_curve=HeatingCurve.Gradient,
            value=value,
            device=device
        ),
        key="circuit_1_heating_curve_slope",
        translation_key="circuit_1_heating_curve_slope",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.State.FlowCircuit2HeatingCurve],
        icon="mdi:slope-uphill",
        native_min_value=0.2,
        native_max_value=3.5,
        native_step=0.1,
        get_native_value=lambda data: data[HeatingCurve.Gradient],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_heating_curve(
            feature_id=Features.State.FlowCircuit2HeatingCurve.id,
            heating_curve=HeatingCurve.Gradient,
            value=value,
            device=device
        ),
        key="circuit_2_heating_curve_slope",
        translation_key="circuit_2_heating_curve_slope",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.State.FlowCircuit3HeatingCurve],
        icon="mdi:slope-uphill",
        native_min_value=0.2,
        native_max_value=3.5,
        native_step=0.1,
        get_native_value=lambda data: data[HeatingCurve.Gradient],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_heating_curve(
            feature_id=Features.State.FlowCircuit3HeatingCurve.id,
            heating_curve=HeatingCurve.Gradient,
            value=value,
            device=device
        ),
        key="circuit_3_heating_curve_slope",
        translation_key="circuit_3_heating_curve_slope",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
        required_capabilities=[Capability.Circuit3],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.State.FlowCircuit4HeatingCurve],
        icon="mdi:slope-uphill",
        native_min_value=0.2,
        native_max_value=3.5,
        native_step=0.1,
        get_native_value=lambda data: data[HeatingCurve.Gradient],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_heating_curve(
            feature_id=Features.State.FlowCircuit4HeatingCurve.id,
            heating_curve=HeatingCurve.Gradient,
            value=value,
            device=device
        ),
        key="circuit_4_heating_curve_slope",
        translation_key="circuit_4_heating_curve_slope",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
        required_capabilities=[Capability.Circuit4],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.MixerTwoCircuitRoomTemperatureSetpoint],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_min_value=VIESSMANN_TEMP_HEATING_MIN,
        native_max_value=VIESSMANN_TEMP_HEATING_MAX,
        native_step=1,
        get_native_value=lambda data: data[Program.Reduced.map_to_api_heating()],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_program_temperature(
            set_programs_feature_id=Features.Temperature.MixerTwoCircuitRoomTemperatureSetpoint.id,
            program=Program.Reduced,
            temperature=value,
            device=device
        ),
        key="mixer_two_circuit_room_temperature_reduced",
        translation_key="mixer_two_circuit_room_temperature_reduced",
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.MixerTwoCircuitRoomTemperatureSetpoint],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_min_value=VIESSMANN_TEMP_HEATING_MIN,
        native_max_value=VIESSMANN_TEMP_HEATING_MAX,
        native_step=1,
        get_native_value=lambda data: data[Program.Normal.map_to_api_heating()],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_program_temperature(
            set_programs_feature_id=Features.Temperature.MixerTwoCircuitRoomTemperatureSetpoint.id,
            program=Program.Normal,
            temperature=value,
            device=device
        ),
        key="mixer_two_circuit_room_temperature_standard",
        translation_key="mixer_two_circuit_room_temperature_standard",
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.MixerTwoCircuitRoomTemperatureSetpoint],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_min_value=VIESSMANN_TEMP_HEATING_MIN,
        native_max_value=VIESSMANN_TEMP_HEATING_MAX,
        native_step=1,
        get_native_value=lambda data: data[Program.Comfort.map_to_api_heating()],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_program_temperature(
            set_programs_feature_id=Features.Temperature.MixerTwoCircuitRoomTemperatureSetpoint.id,
            program=Program.Comfort,
            temperature=value,
            device=device
        ),
        key="mixer_two_circuit_room_temperature_comfort",
        translation_key="mixer_two_circuit_room_temperature_comfort",
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.MixerThreeCircuitRoomTemperatureSetpoint],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_min_value=VIESSMANN_TEMP_HEATING_MIN,
        native_max_value=VIESSMANN_TEMP_HEATING_MAX,
        native_step=1,
        get_native_value=lambda data: data[Program.Reduced.map_to_api_heating()],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_program_temperature(
            set_programs_feature_id=Features.Temperature.MixerThreeCircuitRoomTemperatureSetpoint.id,
            program=Program.Reduced,
            temperature=value,
            device=device
        ),
        key="mixer_three_circuit_room_temperature_reduced",
        translation_key="mixer_three_circuit_room_temperature_reduced",
        required_capabilities=[Capability.Circuit3],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.MixerThreeCircuitRoomTemperatureSetpoint],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_min_value=VIESSMANN_TEMP_HEATING_MIN,
        native_max_value=VIESSMANN_TEMP_HEATING_MAX,
        native_step=1,
        get_native_value=lambda data: data[Program.Normal.map_to_api_heating()],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_program_temperature(
            set_programs_feature_id=Features.Temperature.MixerThreeCircuitRoomTemperatureSetpoint.id,
            program=Program.Normal,
            temperature=value,
            device=device
        ),
        key="mixer_three_circuit_room_temperature_standard",
        translation_key="mixer_three_circuit_room_temperature_standard",
        required_capabilities=[Capability.Circuit3],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.MixerThreeCircuitRoomTemperatureSetpoint],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_min_value=VIESSMANN_TEMP_HEATING_MIN,
        native_max_value=VIESSMANN_TEMP_HEATING_MAX,
        native_step=1,
        get_native_value=lambda data: data[Program.Comfort.map_to_api_heating()],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_program_temperature(
            set_programs_feature_id=Features.Temperature.MixerThreeCircuitRoomTemperatureSetpoint.id,
            program=Program.Comfort,
            temperature=value,
            device=device
        ),
        key="mixer_three_circuit_room_temperature_comfort",
        translation_key="mixer_three_circuit_room_temperature_comfort",
        required_capabilities=[Capability.Circuit3],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.MixerFourCircuitRoomTemperatureSetpoint],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_min_value=VIESSMANN_TEMP_HEATING_MIN,
        native_max_value=VIESSMANN_TEMP_HEATING_MAX,
        native_step=1,
        get_native_value=lambda data: data[Program.Reduced.map_to_api_heating()],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_program_temperature(
            set_programs_feature_id=Features.Temperature.MixerFourCircuitRoomTemperatureSetpoint.id,
            program=Program.Reduced,
            temperature=value,
            device=device
        ),
        key="mixer_four_circuit_room_temperature_reduced",
        translation_key="mixer_four_circuit_room_temperature_reduced",
        required_capabilities=[Capability.Circuit4],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.MixerFourCircuitRoomTemperatureSetpoint],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_min_value=VIESSMANN_TEMP_HEATING_MIN,
        native_max_value=VIESSMANN_TEMP_HEATING_MAX,
        native_step=1,
        get_native_value=lambda data: data[Program.Normal.map_to_api_heating()],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_program_temperature(
            set_programs_feature_id=Features.Temperature.MixerFourCircuitRoomTemperatureSetpoint.id,
            program=Program.Normal,
            temperature=value,
            device=device
        ),
        key="mixer_four_circuit_room_temperature_standard",
        translation_key="mixer_four_circuit_room_temperature_standard",
        required_capabilities=[Capability.Circuit4],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.MixerFourCircuitRoomTemperatureSetpoint],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_min_value=VIESSMANN_TEMP_HEATING_MIN,
        native_max_value=VIESSMANN_TEMP_HEATING_MAX,
        native_step=1,
        get_native_value=lambda data: data[Program.Comfort.map_to_api_heating()],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_program_temperature(
            set_programs_feature_id=Features.Temperature.MixerFourCircuitRoomTemperatureSetpoint.id,
            program=Program.Comfort,
            temperature=value,
            device=device
        ),
        key="mixer_four_circuit_room_temperature_comfort",
        translation_key="mixer_four_circuit_room_temperature_comfort",
        required_capabilities=[Capability.Circuit4],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.State.FlowCircuit1HeatingCurve],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        entity_registry_enabled_default=False,
        icon="mdi:plus-minus-variant",
        native_min_value=-13,
        native_max_value=40,
        native_step=1,
        get_native_value=lambda data: data[HeatingCurve.Level],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_heating_curve(
            feature_id=Features.State.FlowCircuit1HeatingCurve.id,
            heating_curve=HeatingCurve.Level,
            value=value,
            device=device
        ),
        key="circuit_1_heating_curve_level",
        translation_key="circuit_1_heating_curve_level",
        entity_category=EntityCategory.CONFIG,
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.State.FlowCircuit2HeatingCurve],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        entity_registry_enabled_default=False,
        icon="mdi:plus-minus-variant",
        native_min_value=-13,
        native_max_value=40,
        native_step=1,
        get_native_value=lambda data: data[HeatingCurve.Level],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_heating_curve(
            feature_id=Features.State.FlowCircuit2HeatingCurve.id,
            heating_curve=HeatingCurve.Level,
            value=value,
            device=device
        ),
        key="circuit_2_heating_curve_level",
        translation_key="circuit_2_heating_curve_level",
        entity_category=EntityCategory.CONFIG,
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.State.FlowCircuit3HeatingCurve],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        entity_registry_enabled_default=False,
        icon="mdi:plus-minus-variant",
        native_min_value=-13,
        native_max_value=40,
        native_step=1,
        get_native_value=lambda data: data[HeatingCurve.Level],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_heating_curve(
            feature_id=Features.State.FlowCircuit3HeatingCurve.id,
            heating_curve=HeatingCurve.Level,
            value=value,
            device=device
        ),
        key="circuit_3_heating_curve_level",
        translation_key="circuit_3_heating_curve_level",
        entity_category=EntityCategory.CONFIG,
        required_capabilities=[Capability.Circuit3],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.State.FlowCircuit4HeatingCurve],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        entity_registry_enabled_default=False,
        icon="mdi:plus-minus-variant",
        native_min_value=-13,
        native_max_value=40,
        native_step=1,
        get_native_value=lambda data: data[HeatingCurve.Level],
        set_native_value=lambda value, device, coordinator: coordinator.async_set_heating_curve(
            feature_id=Features.State.FlowCircuit4HeatingCurve.id,
            heating_curve=HeatingCurve.Level,
            value=value,
            device=device
        ),
        key="circuit_4_heating_curve_level",
        translation_key="circuit_4_heating_curve_level",
        entity_category=EntityCategory.CONFIG,
        required_capabilities=[Capability.Circuit4],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eNumberEntityDescription(
        poll_data_features=[Features.Temperature.LegionellaProtectionTargetTemperatureSetpoint],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=NumberDeviceClass.TEMPERATURE,
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
        icon="mdi:water-plus",
        native_min_value=VIESSMANN_LEGIONELLA_PROTECTION_TEMP_MIN,
        native_max_value=VIESSMANN_LEGIONELLA_PROTECTION_TEMP_MAX,
        native_step=1,
        get_native_value=get_legionella_protection_target_temperature,
        set_native_value=lambda value, device, coordinator: coordinator.async_set_legionella_protection_temperature(
            feature_id=Features.Temperature.LegionellaProtectionTargetTemperatureSetpoint.id,
            temperature=value,
            device=device
        ),
        key="legionella_protection_temperature_setpoint",
        translation_key="legionella_protection_temperature_setpoint",
        required_device=Open3eDevices.Vitodens
    ),

    ###############
    ### VITOAIR ###
    ###############

    Open3eNumberEntityDescription(
        poll_data_features=[Features.State.CurrentQuickMode],
        native_unit_of_measurement=UnitOfTime.MINUTES,
        device_class=NumberDeviceClass.DURATION,
        entity_category=EntityCategory.CONFIG,
        icon="mdi:timer-cog-outline",
        native_min_value=VITOAIR_QUICK_MODE_RUNTIME_MIN,
        native_max_value=VITOAIR_QUICK_MODE_RUNTIME_MAX,
        native_step=VITOAIR_QUICK_MODE_RUNTIME_STEP,
        local_default_value=VITOAIR_QUICK_MODE_RUNTIME_DEFAULT,
        set_local_value=lambda value, data, device, coordinator: coordinator.async_set_vitoair_quick_mode_runtime(
            refresh_feature_id=Features.State.CurrentQuickMode.id,
            set_feature_id=Features.State.TargetQuickMode.id,
            runtime=value,
            active_mode=get_vitoair_quick_mode(data) if data is not None else None,
            device=device
        ),
        key="quick_mode_duration",
        translation_key="quick_mode_duration",
        required_device=Open3eDevices.Vitoair
    ),
)
