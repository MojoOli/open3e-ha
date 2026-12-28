from dataclasses import dataclass
from typing import Any, Callable

from homeassistant.components.climate import ClimateEntityDescription, HVACMode

from .devices import Open3eDevices
from .entity_description import Open3eEntityDescription
from .features import Features, Feature
from .subfeatures.circuit_operation import (
    CircuitOperation,
    VITODENS_TARGET_PROGRAMS,
    get_actual_temperature,
    get_vitocal_circuit_operation,
    get_vitodens_circuit_operation,
    is_vitocal_flow_temperature_available,
    is_vitodens_flow_temperature_available,
)
from .subfeatures.program import Program
from .subfeatures.sensor_status import get_actual_without_sensor_error
from ..capability.capability import Capability


@dataclass(frozen=True)
class Open3eClimateEntityDescription(
    Open3eEntityDescription, ClimateEntityDescription
):
    """Default climate entity description for open3e."""
    domain: str = "climate"
    hvac_mode_feature: Feature | None = None
    flow_temperature_feature: Feature | None = None
    room_temperature_feature: Feature | None = None
    programs_temperature_feature: Feature | None = None
    cooling_programs_temperature_feature: Feature | None = None
    compressor_state_feature: Feature | None = None
    hvac_modes: tuple[HVACMode, ...] = (HVACMode.OFF, HVACMode.HEAT, HVACMode.COOL)
    """The HVAC modes offered by the entity."""
    write_hvac_mode_only: bool = False
    """Write only the "Mode" subfield of the operation state instead of the whole state (Vitodens)."""
    target_programs: tuple[Program, ...] | None = None
    """Programs that have a target temperature. None means every program does."""
    offer_presets: bool = True
    """Offer the programs as presets. Only worth it where the program can be set, which is not the case on a Vitodens."""
    program_attribute: bool = False
    """Expose the active program as the state attribute "program" (for circuits that offer no presets)."""
    parse_operation: Callable[[Any], CircuitOperation | None] = get_vitocal_circuit_operation
    parse_room_temperature: Callable[[Any], float | None] = get_actual_temperature
    is_flow_temperature_available: Callable[[float], bool] = is_vitocal_flow_temperature_available
    """Tells whether the flow temperature is a real reading, which marks the circuit as connected."""


VITODENS_HVAC_MODES = (HVACMode.OFF, HVACMode.HEAT)

CLIMATE: tuple[Open3eClimateEntityDescription, ...] = (
    Open3eClimateEntityDescription(
        poll_data_features=[
            Features.Temperature.FlowCircuit1,
            Features.Temperature.Room1,
            Features.State.HvacCircuit1,
            Features.Temperature.ProgramsCircuit1,
            Features.Temperature.CoolingProgramsCircuit1,
            Features.State.HeatPumpCompressor
        ],
        hvac_mode_feature=Features.State.HvacCircuit1,
        flow_temperature_feature=Features.Temperature.FlowCircuit1,
        room_temperature_feature=Features.Temperature.Room1,
        programs_temperature_feature=Features.Temperature.ProgramsCircuit1,
        cooling_programs_temperature_feature=Features.Temperature.CoolingProgramsCircuit1,
        compressor_state_feature=Features.State.HeatPumpCompressor,
        key="climate_circuit_1",
        translation_key="climate_circuit_1",
        circuit=1,
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eClimateEntityDescription(
        poll_data_features=[
            Features.Temperature.FlowCircuit2,
            Features.Temperature.Room2,
            Features.State.HvacCircuit2,
            Features.Temperature.ProgramsCircuit2,
            Features.Temperature.CoolingProgramsCircuit2
        ],
        hvac_mode_feature=Features.State.HvacCircuit2,
        flow_temperature_feature=Features.Temperature.FlowCircuit2,
        room_temperature_feature=Features.Temperature.Room2,
        programs_temperature_feature=Features.Temperature.ProgramsCircuit2,
        cooling_programs_temperature_feature=Features.Temperature.CoolingProgramsCircuit2,
        compressor_state_feature=Features.State.HeatPumpCompressor,
        key="climate_circuit_2",
        translation_key="climate_circuit_2",
        circuit=2,
        entity_registry_enabled_default=False,
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eClimateEntityDescription(
        poll_data_features=[
            Features.Temperature.FlowCircuit3,
            Features.Temperature.Room3,
            Features.State.HvacCircuit3,
            Features.Temperature.ProgramsCircuit3,
            Features.Temperature.CoolingProgramsCircuit3
        ],
        hvac_mode_feature=Features.State.HvacCircuit3,
        flow_temperature_feature=Features.Temperature.FlowCircuit3,
        room_temperature_feature=Features.Temperature.Room3,
        programs_temperature_feature=Features.Temperature.ProgramsCircuit3,
        cooling_programs_temperature_feature=Features.Temperature.CoolingProgramsCircuit3,
        compressor_state_feature=Features.State.HeatPumpCompressor,
        key="climate_circuit_3",
        translation_key="climate_circuit_3",
        circuit=3,
        entity_registry_enabled_default=False,
        required_capabilities=[Capability.Circuit3],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eClimateEntityDescription(
        poll_data_features=[
            Features.Temperature.FlowCircuit4,
            Features.Temperature.Room4,
            Features.State.HvacCircuit4,
            Features.Temperature.ProgramsCircuit4,
            Features.Temperature.CoolingProgramsCircuit4
        ],
        hvac_mode_feature=Features.State.HvacCircuit4,
        flow_temperature_feature=Features.Temperature.FlowCircuit4,
        room_temperature_feature=Features.Temperature.Room4,
        programs_temperature_feature=Features.Temperature.ProgramsCircuit4,
        cooling_programs_temperature_feature=Features.Temperature.CoolingProgramsCircuit4,
        compressor_state_feature=Features.State.HeatPumpCompressor,
        key="climate_circuit_4",
        translation_key="climate_circuit_4",
        circuit=4,
        entity_registry_enabled_default=False,
        required_capabilities=[Capability.Circuit4],
        required_device=Open3eDevices.Vitocal
    ),

    ###  Vitodens  ###
    Open3eClimateEntityDescription(
        poll_data_features=[
            Features.Temperature.MixerOneCircuitFlowTemperatureSensor,
            Features.Temperature.MixerOneCircuitRoomTemperatureSensor,
            Features.State.MixerOneCircuitOperationState,
            Features.Temperature.MixerOneCircuitRoomTemperatureSetpoint
        ],
        hvac_mode_feature=Features.State.MixerOneCircuitOperationState,
        flow_temperature_feature=Features.Temperature.MixerOneCircuitFlowTemperatureSensor,
        room_temperature_feature=Features.Temperature.MixerOneCircuitRoomTemperatureSensor,
        programs_temperature_feature=Features.Temperature.MixerOneCircuitRoomTemperatureSetpoint,
        hvac_modes=VITODENS_HVAC_MODES,
        write_hvac_mode_only=True,
        offer_presets=False,
        program_attribute=True,
        target_programs=VITODENS_TARGET_PROGRAMS,
        parse_operation=get_vitodens_circuit_operation,
        parse_room_temperature=get_actual_without_sensor_error,
        is_flow_temperature_available=is_vitodens_flow_temperature_available,
        key="climate_circuit_1",
        translation_key="climate_circuit_1",
        circuit=1,
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eClimateEntityDescription(
        poll_data_features=[
            Features.Temperature.MixerTwoCircuitFlowTemperatureSensor,
            Features.Temperature.MixerTwoCircuitRoomTemperatureSensor,
            Features.State.MixerTwoCircuitOperationState,
            Features.Temperature.MixerTwoCircuitRoomTemperatureSetpoint
        ],
        hvac_mode_feature=Features.State.MixerTwoCircuitOperationState,
        flow_temperature_feature=Features.Temperature.MixerTwoCircuitFlowTemperatureSensor,
        room_temperature_feature=Features.Temperature.MixerTwoCircuitRoomTemperatureSensor,
        programs_temperature_feature=Features.Temperature.MixerTwoCircuitRoomTemperatureSetpoint,
        hvac_modes=VITODENS_HVAC_MODES,
        write_hvac_mode_only=True,
        offer_presets=False,
        program_attribute=True,
        target_programs=VITODENS_TARGET_PROGRAMS,
        parse_operation=get_vitodens_circuit_operation,
        parse_room_temperature=get_actual_without_sensor_error,
        is_flow_temperature_available=is_vitodens_flow_temperature_available,
        key="climate_circuit_2",
        translation_key="climate_circuit_2",
        circuit=2,
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eClimateEntityDescription(
        poll_data_features=[
            Features.Temperature.MixerThreeCircuitFlowTemperatureSensor,
            Features.Temperature.MixerThreeCircuitRoomTemperatureSensor,
            Features.State.MixerThreeCircuitOperationState,
            Features.Temperature.MixerThreeCircuitRoomTemperatureSetpoint
        ],
        hvac_mode_feature=Features.State.MixerThreeCircuitOperationState,
        flow_temperature_feature=Features.Temperature.MixerThreeCircuitFlowTemperatureSensor,
        room_temperature_feature=Features.Temperature.MixerThreeCircuitRoomTemperatureSensor,
        programs_temperature_feature=Features.Temperature.MixerThreeCircuitRoomTemperatureSetpoint,
        hvac_modes=VITODENS_HVAC_MODES,
        write_hvac_mode_only=True,
        offer_presets=False,
        program_attribute=True,
        target_programs=VITODENS_TARGET_PROGRAMS,
        parse_operation=get_vitodens_circuit_operation,
        parse_room_temperature=get_actual_without_sensor_error,
        is_flow_temperature_available=is_vitodens_flow_temperature_available,
        key="climate_circuit_3",
        translation_key="climate_circuit_3",
        circuit=3,
        required_capabilities=[Capability.Circuit3],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eClimateEntityDescription(
        poll_data_features=[
            Features.Temperature.MixerFourCircuitFlowTemperatureSensor,
            Features.Temperature.MixerFourCircuitRoomTemperatureSensor,
            Features.State.MixerFourCircuitOperationState,
            Features.Temperature.MixerFourCircuitRoomTemperatureSetpoint
        ],
        hvac_mode_feature=Features.State.MixerFourCircuitOperationState,
        flow_temperature_feature=Features.Temperature.MixerFourCircuitFlowTemperatureSensor,
        room_temperature_feature=Features.Temperature.MixerFourCircuitRoomTemperatureSensor,
        programs_temperature_feature=Features.Temperature.MixerFourCircuitRoomTemperatureSetpoint,
        hvac_modes=VITODENS_HVAC_MODES,
        write_hvac_mode_only=True,
        offer_presets=False,
        program_attribute=True,
        target_programs=VITODENS_TARGET_PROGRAMS,
        parse_operation=get_vitodens_circuit_operation,
        parse_room_temperature=get_actual_without_sensor_error,
        is_flow_temperature_available=is_vitodens_flow_temperature_available,
        key="climate_circuit_4",
        translation_key="climate_circuit_4",
        circuit=4,
        required_capabilities=[Capability.Circuit4],
        required_device=Open3eDevices.Vitodens
    ),
)
