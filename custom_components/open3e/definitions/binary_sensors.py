from dataclasses import dataclass
from typing import Callable, Any

from homeassistant.components.binary_sensor import BinarySensorEntityDescription, BinarySensorDeviceClass
from homeassistant.const import EntityCategory
from homeassistant.util.json import json_loads

from .devices import Open3eDevices
from .entity_description import Open3eEntityDescription
from .features import Features
from .subfeatures.circuit_pump import is_circuit_pump_running
from .subfeatures.domestic_hot_water_operation_state import is_domestic_hot_water_operation_state_active
from .subfeatures.energy_saving import is_energy_saving_enabled, is_room_energy_saving_enabled
from .subfeatures.frost_protection_status import is_frost_protection_active
from .subfeatures.hot_water_tap import is_hot_water_tap_active
from ..capability.capability import Capability


def _to_int(value: Any) -> int:
    """Convert a value to int.

    Open3e reports unmapped/unknown fields as hexadecimal strings (e.g. "01")
    while other fields are already ints, so strings are always parsed as base 16.
    """
    return int(value, 16) if isinstance(value, str) else value


class BinarySensorDataTransform:
    """Data transform functions for MQTT binary on/off state."""

    POWERSTATE = lambda data: json_loads(data)["PowerState"] > 0
    POWERSTATE_COMPLEX = lambda data: (
        json_loads(data)["PowerState"]["ID"] > 0
        if isinstance(json_loads(data)["PowerState"], dict)
        else json_loads(data)["PowerState"] > 0
    )
    STATE = lambda data: json_loads(data)["State"] > 0
    MODE = lambda data: json_loads(data)["Mode"] > 0
    HYGIENE_ACTIVE = lambda data: json_loads(data)["HygenieActive"] > 0
    BACKUP_BOX_INSTALLED = lambda data: _to_int(json_loads(data)["Unknown"]) > 0  # TODO: Needs to be renamed when open3e is updated to BackUpBoxInstalled
    RAW = lambda data: data
    """The data state represents a raw value without any encapsulation."""


@dataclass(frozen=True)
class Open3eBinarySensorEntityDescription(
    Open3eEntityDescription, BinarySensorEntityDescription
):
    """Default binary sensor entity description for open3e."""
    domain: str = "binary_sensor"
    data_transform: Callable[[Any], Any] | None = None


BINARY_SENSORS: tuple[Open3eBinarySensorEntityDescription, ...] = (

    ################
    ### VITODENS ###
    ################

    Open3eBinarySensorEntityDescription(
        poll_data_features=[Features.State.Flame],
        device_class=BinarySensorDeviceClass.POWER,
        icon="mdi:fire",
        key="flame",
        translation_key="flame",
        data_transform=BinarySensorDataTransform.STATE,
        required_device=Open3eDevices.Vitodens
    ),
    Open3eBinarySensorEntityDescription(
        poll_data_features=[Features.State.CentralHeatingPump],
        device_class=BinarySensorDeviceClass.POWER,
        icon="mdi:water-sync",
        key="central_heating_pump",
        translation_key="central_heating_pump",
        entity_category=EntityCategory.DIAGNOSTIC,
        data_transform=BinarySensorDataTransform.STATE,
        required_device=Open3eDevices.Vitodens
    ),
    Open3eBinarySensorEntityDescription(
        poll_data_features=[Features.State.DomesticHotWaterCirculationPump],
        device_class=BinarySensorDeviceClass.POWER,
        icon="mdi:water-sync",
        key="domestic_hot_water_circulation_pump",
        translation_key="domestic_hot_water_circulation_pump",
        data_transform=BinarySensorDataTransform.STATE,
        required_device=Open3eDevices.Vitodens
    ),
    Open3eBinarySensorEntityDescription(
        poll_data_features=[Features.State.DomesticHotWaterOperationState],
        device_class=BinarySensorDeviceClass.POWER,
        icon="mdi:water-sync",
        key="domestic_hot_water_operation_state",
        translation_key="domestic_hot_water_operation_state",
        entity_registry_enabled_default=False,
        data_transform=is_domestic_hot_water_operation_state_active,
        required_device=Open3eDevices.Vitodens
    ),
    Open3eBinarySensorEntityDescription(
        # Only a boiler without a storage tank has the sensor for this. Needs Open3e >= 0.11.0.
        poll_data_features=[Features.Volume.DomesticHotWaterFlowSensor],
        device_class=BinarySensorDeviceClass.RUNNING,
        icon="mdi:water-pump",
        key="domestic_hot_water_tap_active",
        translation_key="domestic_hot_water_tap_active",
        entity_registry_enabled_default=False,
        data_transform=is_hot_water_tap_active,
        required_device=Open3eDevices.Vitodens
    ),
    Open3eBinarySensorEntityDescription(
        poll_data_features=[Features.State.LegionellaProtectionActivation],
        icon="mdi:bacteria-outline",
        key="legionella_protection_activation",
        translation_key="legionella_protection_activation",
        entity_registry_enabled_default=False,
        data_transform=BinarySensorDataTransform.MODE,
        required_device=Open3eDevices.Vitodens
    ),
    Open3eBinarySensorEntityDescription(
        poll_data_features=[Features.State.MalfunctionHeatingUnitBlocked],
        device_class=BinarySensorDeviceClass.POWER,
        icon="mdi:water-sync",
        key="malfunction_heating_unit_blocked",
        translation_key="malfunction_heating_unit_blocked",
        entity_registry_enabled_default=False,
        data_transform=lambda data: int(data) > 0,
        required_device=Open3eDevices.Vitodens
    ),
    Open3eBinarySensorEntityDescription(
        poll_data_features=[Features.State.Circuit1Pump],
        device_class=BinarySensorDeviceClass.POWER,
        icon="mdi:water-sync",
        key="mixer_one_circuit_operation_state",
        translation_key="mixer_one_circuit_operation_state",
        circuit=1,
        entity_registry_enabled_default=False,
        data_transform=is_circuit_pump_running,
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eBinarySensorEntityDescription(
        poll_data_features=[Features.Temperature.MixerOneCircuitSummerSavingTemperatureThreshold],
        icon="mdi:weather-sunny",
        key="mixer_one_circuit_summer_saving",
        translation_key="mixer_one_circuit_summer_saving",
        circuit=1,
        entity_registry_enabled_default=False,
        data_transform=lambda data: int(json_loads(data)["State"]) > 0,
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eBinarySensorEntityDescription(
        poll_data_features=[Features.Temperature.MixerTwoCircuitSummerSavingTemperatureThreshold],
        icon="mdi:weather-sunny",
        key="mixer_two_circuit_summer_saving",
        translation_key="mixer_two_circuit_summer_saving",
        circuit=2,
        entity_registry_enabled_default=False,
        data_transform=lambda data: int(json_loads(data)["State"]) > 0,
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eBinarySensorEntityDescription(
        poll_data_features=[Features.Temperature.MixerThreeCircuitSummerSavingTemperatureThreshold],
        icon="mdi:weather-sunny",
        key="mixer_three_circuit_summer_saving",
        translation_key="mixer_three_circuit_summer_saving",
        circuit=3,
        entity_registry_enabled_default=False,
        data_transform=lambda data: int(json_loads(data)["State"]) > 0,
        required_capabilities=[Capability.Circuit3],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eBinarySensorEntityDescription(
        poll_data_features=[Features.Temperature.MixerFourCircuitSummerSavingTemperatureThreshold],
        icon="mdi:weather-sunny",
        key="mixer_four_circuit_summer_saving",
        translation_key="mixer_four_circuit_summer_saving",
        circuit=4,
        entity_registry_enabled_default=False,
        data_transform=lambda data: int(json_loads(data)["State"]) > 0,
        required_capabilities=[Capability.Circuit4],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eBinarySensorEntityDescription(
        poll_data_features=[Features.State.Circuit2Pump],
        device_class=BinarySensorDeviceClass.POWER,
        icon="mdi:water-sync",
        key="mixer_two_circuit_operation_state",
        translation_key="mixer_two_circuit_operation_state",
        circuit=2,
        entity_registry_enabled_default=False,
        data_transform=is_circuit_pump_running,
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eBinarySensorEntityDescription(
        poll_data_features=[Features.State.Circuit3Pump],
        device_class=BinarySensorDeviceClass.POWER,
        icon="mdi:water-sync",
        key="mixer_three_circuit_operation_state",
        translation_key="mixer_three_circuit_operation_state",
        circuit=3,
        entity_registry_enabled_default=False,
        data_transform=is_circuit_pump_running,
        required_capabilities=[Capability.Circuit3],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eBinarySensorEntityDescription(
        poll_data_features=[Features.State.Circuit4Pump],
        device_class=BinarySensorDeviceClass.POWER,
        icon="mdi:water-sync",
        key="mixer_four_circuit_operation_state",
        translation_key="mixer_four_circuit_operation_state",
        circuit=4,
        entity_registry_enabled_default=False,
        data_transform=is_circuit_pump_running,
        required_capabilities=[Capability.Circuit4],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eBinarySensorEntityDescription(
        poll_data_features=[Features.State.MixerOneCircuitRoomEcoFunctionSettings],
        icon="mdi:leaf",
        key="mixer_one_circuit_energy_saving",
        translation_key="mixer_one_circuit_energy_saving",
        circuit=1,
        entity_registry_enabled_default=False,
        data_transform=is_energy_saving_enabled,
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eBinarySensorEntityDescription(
        poll_data_features=[Features.State.MixerTwoCircuitRoomEcoFunctionSettings],
        icon="mdi:leaf",
        key="mixer_two_circuit_energy_saving",
        translation_key="mixer_two_circuit_energy_saving",
        circuit=2,
        entity_registry_enabled_default=False,
        data_transform=is_energy_saving_enabled,
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eBinarySensorEntityDescription(
        poll_data_features=[Features.State.MixerThreeCircuitRoomEcoFunctionSettings],
        icon="mdi:leaf",
        key="mixer_three_circuit_energy_saving",
        translation_key="mixer_three_circuit_energy_saving",
        circuit=3,
        entity_registry_enabled_default=False,
        data_transform=is_energy_saving_enabled,
        required_capabilities=[Capability.Circuit3],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eBinarySensorEntityDescription(
        poll_data_features=[Features.State.MixerFourCircuitRoomEcoFunctionSettings],
        icon="mdi:leaf",
        key="mixer_four_circuit_energy_saving",
        translation_key="mixer_four_circuit_energy_saving",
        circuit=4,
        entity_registry_enabled_default=False,
        data_transform=is_energy_saving_enabled,
        required_capabilities=[Capability.Circuit4],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eBinarySensorEntityDescription(
        poll_data_features=[Features.State.MixerOneCircuitRoomEcoFunctionSettings],
        icon="mdi:leaf",
        key="mixer_one_circuit_room_energy_saving",
        translation_key="mixer_one_circuit_room_energy_saving",
        circuit=1,
        entity_registry_enabled_default=False,
        data_transform=is_room_energy_saving_enabled,
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eBinarySensorEntityDescription(
        poll_data_features=[Features.State.MixerTwoCircuitRoomEcoFunctionSettings],
        icon="mdi:leaf",
        key="mixer_two_circuit_room_energy_saving",
        translation_key="mixer_two_circuit_room_energy_saving",
        circuit=2,
        entity_registry_enabled_default=False,
        data_transform=is_room_energy_saving_enabled,
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eBinarySensorEntityDescription(
        poll_data_features=[Features.State.MixerThreeCircuitRoomEcoFunctionSettings],
        icon="mdi:leaf",
        key="mixer_three_circuit_room_energy_saving",
        translation_key="mixer_three_circuit_room_energy_saving",
        circuit=3,
        entity_registry_enabled_default=False,
        data_transform=is_room_energy_saving_enabled,
        required_capabilities=[Capability.Circuit3],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eBinarySensorEntityDescription(
        poll_data_features=[Features.State.MixerFourCircuitRoomEcoFunctionSettings],
        icon="mdi:leaf",
        key="mixer_four_circuit_room_energy_saving",
        translation_key="mixer_four_circuit_room_energy_saving",
        circuit=4,
        entity_registry_enabled_default=False,
        data_transform=is_room_energy_saving_enabled,
        required_capabilities=[Capability.Circuit4],
        required_device=Open3eDevices.Vitodens
    ),

    ###############
    ### VITOCAL ###
    ###############

    Open3eBinarySensorEntityDescription(
        device_class=BinarySensorDeviceClass.POWER,
        poll_data_features=[Features.State.AdditionalHeater],
        key="additional_heater_active",
        translation_key="additional_heater_active",
        icon="mdi:power",
        data_transform=BinarySensorDataTransform.POWERSTATE_COMPLEX,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eBinarySensorEntityDescription(
        device_class=BinarySensorDeviceClass.POWER,
        poll_data_features=[Features.State.HeatPumpCompressor],
        key="heat_pump_compressor_active",
        translation_key="heat_pump_compressor_active",
        icon="mdi:power",
        data_transform=BinarySensorDataTransform.POWERSTATE_COMPLEX,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eBinarySensorEntityDescription(
        device_class=BinarySensorDeviceClass.POWER,
        poll_data_features=[Features.State.CircuitFrostProtection],
        key="circuit_frost_protection",
        translation_key="circuit_frost_protection",
        icon="mdi:snowflake-melt",
        data_transform=BinarySensorDataTransform.STATE,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eBinarySensorEntityDescription(
        device_class=BinarySensorDeviceClass.POWER,
        poll_data_features=[Features.State.CentralHeatingPump],
        key="circuit_pump",
        translation_key="circuit_pump",
        icon="mdi:water-sync",
        data_transform=BinarySensorDataTransform.STATE,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eBinarySensorEntityDescription(
        device_class=BinarySensorDeviceClass.POWER,
        poll_data_features=[Features.State.Circuit1Pump],
        key="circuit_1_pump",
        translation_key="circuit_1_pump",
        icon="mdi:water-sync",
        data_transform=BinarySensorDataTransform.POWERSTATE,
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eBinarySensorEntityDescription(
        device_class=BinarySensorDeviceClass.POWER,
        poll_data_features=[Features.State.Circuit2Pump],
        key="circuit_2_pump",
        translation_key="circuit_2_pump",
        icon="mdi:water-sync",
        data_transform=BinarySensorDataTransform.POWERSTATE,
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eBinarySensorEntityDescription(
        device_class=BinarySensorDeviceClass.POWER,
        poll_data_features=[Features.State.Circuit3Pump],
        key="circuit_3_pump",
        translation_key="circuit_3_pump",
        icon="mdi:water-sync",
        data_transform=BinarySensorDataTransform.POWERSTATE,
        required_capabilities=[Capability.Circuit3],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eBinarySensorEntityDescription(
        device_class=BinarySensorDeviceClass.POWER,
        poll_data_features=[Features.State.Circuit4Pump],
        key="circuit_4_pump",
        translation_key="circuit_4_pump",
        icon="mdi:water-sync",
        data_transform=BinarySensorDataTransform.POWERSTATE,
        required_capabilities=[Capability.Circuit4],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eBinarySensorEntityDescription(
        poll_data_features=[Features.State.DomesticHotWaterCirculationPumpMode],
        key="hot_water_circulation_pump_hygiene",
        translation_key="hot_water_circulation_pump_hygiene",
        entity_registry_enabled_default=False,
        icon="mdi:water-sync",
        data_transform=BinarySensorDataTransform.HYGIENE_ACTIVE,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eBinarySensorEntityDescription(
        poll_data_features=[Features.State.LegionellaProtectionActivation],
        key="legionella_protection_activation",
        translation_key="legionella_protection_activation",
        entity_registry_enabled_default=False,
        icon="mdi:bacteria-outline",
        data_transform=BinarySensorDataTransform.MODE,
        required_device=Open3eDevices.Vitocal
    ),

    # DID 1731: ExternalLockActive
    Open3eBinarySensorEntityDescription(
        device_class=BinarySensorDeviceClass.LOCK,
        poll_data_features=[Features.Misc.ExternalLockActive],
        key="external_lock_active",
        translation_key="external_lock_active",
        icon="mdi:lock",
        data_transform=lambda data: int(data) > 0,
        required_device=Open3eDevices.Vitocal
    ),

    # DID 2442: HeatPumpFrostProtection
    Open3eBinarySensorEntityDescription(
        device_class=BinarySensorDeviceClass.COLD,
        poll_data_features=[Features.Misc.HeatPumpFrostProtection],
        key="heat_pump_frost_protection",
        translation_key="heat_pump_frost_protection",
        icon="mdi:snowflake-melt",
        data_transform=lambda data: int(data) > 0,
        required_device=Open3eDevices.Vitocal
    ),

    ##################
    ### VITOCHARGE ###
    ##################

    Open3eBinarySensorEntityDescription(
        # device_class=None,
        poll_data_features=[Features.State.BackUpBox],
        key="backup_box_installed",
        translation_key="backup_box_installed",
        icon="mdi:power-plug-battery",
        data_transform=BinarySensorDataTransform.BACKUP_BOX_INSTALLED,
        required_device=Open3eDevices.Vitocharge
    ),

    ###############
    ### VitoAir ###
    ###############

    Open3eBinarySensorEntityDescription(
        device_class=BinarySensorDeviceClass.POWER,
        poll_data_features=[Features.State.FrostProtection],
        key="frost_protection",
        translation_key="frost_protection",
        icon="mdi:snowflake-melt",
        data_transform=is_frost_protection_active,
        required_device=Open3eDevices.Vitoair
    ),
    Open3eBinarySensorEntityDescription(
        device_class=BinarySensorDeviceClass.OPENING,
        poll_data_features=[Features.State.OutsideAirBypass],
        icon="mdi:air-filter",
        key="ventilation_outside_air_bypass",
        translation_key="ventilation_outside_air_bypass",
        data_transform=lambda data: int(data) > 0,
        required_device=Open3eDevices.Vitoair
    ),
    Open3eBinarySensorEntityDescription(
        device_class=BinarySensorDeviceClass.OPENING,
        poll_data_features=[Features.State.InsideAirBypass],
        icon="mdi:air-filter",
        key="ventilation_inside_air_bypass",
        translation_key="ventilation_inside_air_bypass",
        data_transform=lambda data: int(data) > 0,
        required_device=Open3eDevices.Vitoair
    ),
)
