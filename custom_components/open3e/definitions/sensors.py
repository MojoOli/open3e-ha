from dataclasses import dataclass
from datetime import datetime
from typing import Callable, Any, List

from homeassistant.components.sensor import SensorEntityDescription, SensorDeviceClass, SensorStateClass
from homeassistant.const import UnitOfTemperature, UnitOfEnergy, PERCENTAGE, UnitOfPower, \
    EntityCategory, UnitOfPressure, UnitOfVolume, UnitOfVolumeFlowRate, UnitOfTime, \
    UnitOfElectricCurrent, UnitOfElectricPotential
from homeassistant.util.dt import parse_time
from homeassistant.util.json import json_loads

from .devices import Open3eDevices
from .entity_description import Open3eEntityDescription
from .features import Features
from .subfeatures.central_heating_pump_mode import CentralHeatingPumpMode, get_central_heating_pump_mode
from .subfeatures.circuit_operation import get_vitodens_circuit_program
from .subfeatures.connection_status import ConnectionStatus, get_connection_status
from .subfeatures.diverter_valve import DiverterValvePosition, get_diverter_valve_position
from .subfeatures.domestic_hot_water_operation_state import (
    DomesticHotWaterOperationState,
    get_domestic_hot_water_operation_state,
)
from .subfeatures.domestic_hot_water_status import (
    DomesticHotWaterStatus,
    get_domestic_hot_water_status,
)
from .subfeatures.energy_management_mode import ENERGY_MANAGEMENT_MODES_MAP, EnergyManagementMode
from .subfeatures.energy_saving import get_energy_saving_difference, get_room_energy_saving_difference
from .subfeatures.first_byte_value import get_first_byte_value
from .subfeatures.four_three_way_valve_position import (
    FourThreeWayValvePosition,
    get_four_three_way_valve_position,
)
from .subfeatures.gateway_ethernet_ip import get_gateway_ethernet_ip
from .subfeatures.legionella_protection import (
    LegionellaProtectionWeekday,
    get_legionella_protection_target_temperature,
    get_legionella_protection_time,
    get_legionella_protection_weekday,
)
from .subfeatures.noise_reduction_mode import (
    NoiseReductionMode,
    get_noise_reduction_mode,
)
from .subfeatures.number_field import get_number, get_number_field
from .subfeatures.program import Program
from .subfeatures.refrigeration_circuit_mode import (
    RefrigerationCircuitOperationMode,
    get_refrigeration_circuit_mode,
)
from .subfeatures.sensor_status import SensorStatus, get_sensor_status, get_actual_without_sensor_error
from .subfeatures.smart_grid_feature_selection import (
    SmartGridFeatureSelection,
    get_smart_grid_feature_selection,
)
from .subfeatures.smart_grid_ready_status import SMART_GRID_READY_STATUS_MAP, SmartGridReadyStatus
from .subfeatures.ventilation_bypass_operation_level import (
    VentilationBypassOperationLevel,
    get_ventilation_bypass_operation_level,
)
from .subfeatures.ventilation_bypass_position import get_ventilation_bypass_position
from .subfeatures.ventilation_volume_flow import get_exhaust_air_volume_flow
from ..capability.capability import Capability


class SensorDataRetriever:
    """Retriever functions for MQTT sensor data."""

    ACTUAL = lambda data: float(json_loads(data)["Actual"])
    MINIMUM = lambda data: float(json_loads(data)["Minimum"])
    MAXIMUM = lambda data: float(json_loads(data)["Maximum"])
    AVERAGE = lambda data: float(json_loads(data)["Average"])
    ACTIVE_POWER = lambda data: float(json_loads(data)["ActivePower"])
    TODAY = lambda data: float(json_loads(data)["Today"])
    CURRENT_MONTH = lambda data: float(json_loads(data)["CurrentMonth"])
    CURRENT_YEAR = lambda data: float(json_loads(data)["CurrentYear"])
    PAST_YEAR = lambda data: float(json_loads(data)["PastYear"])
    BATTERY_CHARGE_TODAY = lambda data: float(json_loads(data)["BatteryChargeToday"])
    BATTERY_CHARGE_WEEK = lambda data: float(json_loads(data)["BatteryChargeWeek"])
    BATTERY_CHARGE_MONTH = lambda data: float(json_loads(data)["BatteryChargeMonth"])
    BATTERY_CHARGE_YEAR = lambda data: float(json_loads(data)["BatteryChargeYear"])
    BATTERY_CHARGE_TOTAL = lambda data: float(json_loads(data)["BatteryChargeTotal"])
    BATTERY_DISCHARGE_TODAY = lambda data: float(json_loads(data)["BatteryDischargeToday"])
    BATTERY_DISCHARGE_WEEK = lambda data: float(json_loads(data)["BatteryDischargeWeek"])
    BATTERY_DISCHARGE_MONTH = lambda data: float(json_loads(data)["BatteryDischargeMonth"])
    BATTERY_DISCHARGE_YEAR = lambda data: float(json_loads(data)["BatteryDischargeYear"])
    BATTERY_DISCHARGE_TOTAL = lambda data: float(json_loads(data)["BatteryDischargeTotal"])
    PV_ENERGY_PRODUCTION_TODAY = lambda data: float(json_loads(data)["PhotovoltaicProductionToday"])
    PV_ENERGY_PRODUCTION_WEEK = lambda data: float(json_loads(data)["PhotovoltaicProductionWeek"])
    PV_ENERGY_PRODUCTION_MONTH = lambda data: float(json_loads(data)["PhotovoltaicProductionMonth"])
    PV_ENERGY_PRODUCTION_YEAR = lambda data: float(json_loads(data)["PhotovoltaicProductionYear"])
    PV_ENERGY_PRODUCTION_TOTAL = lambda data: float(json_loads(data)["PhotovoltaicProductionTotal"])
    GRID_FEED_IN_ENERGY = lambda data: float(json_loads(data)["GridFeedInEnergy"])
    GRID_SUPPLIED_ENERGY = lambda data: float(json_loads(data)["GridSuppliedEnergy"])
    TEMPERATURE = lambda data: float(json_loads(data)["Temperature"])
    TIME = lambda data: parse_time(str(data[1:][:-1]))
    STANDARD = lambda data: float(json_loads(data)["Standard"])
    PV_POWER_CUMULATED = lambda data: float(json_loads(data)["ActivePower cumulated"])
    PV_POWER_STRING_1 = lambda data: float(json_loads(data)["ActivePower String A"])
    PV_POWER_STRING_2 = lambda data: float(json_loads(data)["ActivePower String B"])
    PV_POWER_STRING_3 = lambda data: float(json_loads(data)["ActivePower String C"])
    PV_VOLTAGE_STRING_1 = lambda data: float(json_loads(data)["String1"])
    PV_VOLTAGE_STRING_2 = lambda data: float(json_loads(data)["String2"])
    PV_VOLTAGE_STRING_3 = lambda data: float(json_loads(data)["String3"])
    STATE_OF_ENERGY = lambda data: float(json_loads(data)["StateOfEnergy"])
    CURRENT = lambda data: float(json_loads(data)["Current"])
    VOLTAGE = lambda data: float(json_loads(data)["Voltage"])
    STARTS = lambda data: int(json_loads(data)["starts"])
    HOURS = lambda data: int(json_loads(data)["hours"])
    TARGET_FLOW = lambda data: float(json_loads(data)["TargetFlow"])
    TEXT = lambda data: str(json_loads(data)["Text"])
    RAWSTR = lambda data: str(data[1:][:-1])
    HEX_INT = lambda data: int(str(data), 16) if data is not None else None
    RAW = lambda data: float(data)
    """The data state represents a raw value without any encapsulation."""

    @staticmethod
    def complex_field(field: str) -> Callable[[Any], float | None]:
        """Read a numeric field of a complex payload; None for raw hex payloads from older Open3e releases."""

        def retrieve(data: Any) -> float | None:
            payload = json_loads(data)
            return float(payload[field]) if isinstance(payload, dict) else None

        return retrieve

    @staticmethod
    def cleaned_ip(ip_str: str) -> str:
        """Clean-up the IP address string by removing leading zeros from each octet. 
           This is necessary because the Viessmann CAN Bus returns IPs with leading zeros."""
        try:
            return ".".join(str(int(octet)) for octet in ip_str.split('.'))
        except ValueError:  # If ip_str did not match format
            return '-'

    @staticmethod
    def parse_date_vitodensstr(dt_str: str) -> str:
        """Convert a date string to a date object and output as string."""
        try:
            return datetime.strptime(dt_str, "%d.%m.%Y").date().strftime("%d.%m.%Y")
        except ValueError:  # If dt_str did not match our format
            return '-'


class SensorDataDeriver:

    @staticmethod
    def calculate_cop(thermals: tuple[float, ...], electrics: tuple[float, ...]) -> float:
        total_thermal = sum(thermals)
        total_electric = sum(electrics)

        if total_thermal <= 0 or total_electric <= 0:
            return 0.0

        return round(min(total_thermal / total_electric, 10.0), 1)


@dataclass(frozen=True)
class Open3eSensorEntityDescription(
    Open3eEntityDescription, SensorEntityDescription
):
    """Default sensor entity description for open3e."""
    domain: str = "sensor"
    data_retriever: Callable[[Any], Any] | None = None


@dataclass(frozen=True)
class Open3eDerivedSensorEntityDescription(
    Open3eEntityDescription, SensorEntityDescription
):
    """
    Derived sensor entity description for open3e.

    Attributes:
        data_retrievers: A list of callables that each take the data object
                         and return a feature value. Allows multiple
                         component sensors to feed into the derived computation.
        compute_value: A callable that receives all values returned by
                       data_retrievers (via *args) and computes the final
                       derived sensor value.
    """
    domain: str = "sensor"
    data_retrievers: List[Callable[[Any], Any]] | None = None
    """
        List of functions to retrieve feature values. Each function takes
        the data object and returns a value to be used in the derived computation.
        This list needs to be aligned with poll_data_features.
        """
    compute_value: Callable[..., Any] | None = None
    """
        Function to compute the derived sensor value. Receives *args corresponding
        to the outputs of data_retrievers. Can handle any number of parameters.
        The params need to aligned with poll_data_features.
        """


# Programs a Vitodens reports as active program of a heating circuit
VITODENS_PROGRAMS = tuple(
    program for state_id in range(9) if (program := Program.from_vitodens_operation_state(state_id)) is not None
)

SENSORS: tuple[Open3eSensorEntityDescription, ...] = (

    ###############
    ### GENERAL ###
    ###############

    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.ServiceManagerIsRequired],
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:account-wrench",
        key="service_manager_required",
        translation_key="service_manager_required",
        data_retriever=lambda data: bool(int(data))
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.MalfunctionIdentification],
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:file-document-alert",
        key="malfunction_id",
        translation_key="malfunction_id",
        data_retriever=lambda data: int(data)
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.ErrorDtcList],
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:file-document-alert",
        key="error_dtc_list",
        translation_key="error_dtc_list",
        data_retriever=lambda data: ", ".join(
            {e["Error"]["Text"] for e in json_loads(data).get("ListEntries", [])}) or "-"
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.BackendConnectionStatus],
        device_class=SensorDeviceClass.ENUM,
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:lan-connect",
        key="connection_status",
        translation_key="connection_status",
        data_retriever=lambda data: get_connection_status(int(data)),
        options=[mode for mode in ConnectionStatus]
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.GatewayMac],
        entity_category=EntityCategory.DIAGNOSTIC,
        key="gateway_mac",
        translation_key="gateway_mac",
        excluded_capabilities=[Capability.Ethernet],
        icon="mdi:ethernet",
        data_retriever=SensorDataRetriever.RAWSTR
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.GatewayRemoteLocalNetworkStatus],
        device_class=SensorDeviceClass.ENUM,
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:access-point-network",
        key="gateway_remote_local_network_status",
        translation_key="gateway_remote_local_network_status",
        excluded_capabilities=[Capability.Ethernet],
        data_retriever=lambda data: get_connection_status(int(data)),
        options=[mode for mode in ConnectionStatus]
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.GatewayRemoteIp],
        entity_category=EntityCategory.DIAGNOSTIC,
        key="gateway_remote_ip",
        translation_key="gateway_remote_ip",
        excluded_capabilities=[Capability.Ethernet],
        icon="mdi:ip-network",
        data_retriever=lambda data: SensorDataRetriever.cleaned_ip(json_loads(data)["WLAN_IP-Address"])
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.GatewayRemoteSignalStrength],
        entity_category=EntityCategory.DIAGNOSTIC,
        device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        native_unit_of_measurement="dB",
        key="gateway_remote_signal_strength",
        translation_key="gateway_remote_signal_strength",
        excluded_capabilities=[Capability.Ethernet],
        icon="mdi:wifi",
        data_retriever=SensorDataRetriever.RAW
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.MacAddressLan],
        entity_category=EntityCategory.DIAGNOSTIC,
        key="gateway_ethernet_mac",
        translation_key="gateway_ethernet_mac",
        required_capabilities=[Capability.Ethernet],
        icon="mdi:ethernet",
        data_retriever=SensorDataRetriever.RAWSTR
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.GatewayEthernetNetworkStatus],
        device_class=SensorDeviceClass.ENUM,
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:lan-connect",
        key="gateway_ethernet_network_status",
        translation_key="gateway_ethernet_network_status",
        required_capabilities=[Capability.Ethernet],
        data_retriever=lambda data: get_connection_status(int(data)),
        options=[mode for mode in ConnectionStatus]
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.GatewayEthernetIp],
        entity_category=EntityCategory.DIAGNOSTIC,
        key="gateway_ethernet_ip",
        translation_key="gateway_ethernet_ip",
        required_capabilities=[Capability.Ethernet],
        icon="mdi:ip-network",
        data_retriever=get_gateway_ethernet_ip
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.TimeSettingSource],
        entity_category=EntityCategory.DIAGNOSTIC,
        key="time_setting_source",
        translation_key="time_setting_source",
        entity_registry_enabled_default=False,
        data_retriever=SensorDataRetriever.TEXT,
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.BuildingType],
        entity_category=EntityCategory.DIAGNOSTIC,
        key="building_type",
        translation_key="building_type",
        entity_registry_enabled_default=False,
        data_retriever=SensorDataRetriever.TEXT
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.ElectronicTraceabilityNumber],
        entity_category=EntityCategory.DIAGNOSTIC,
        key="electronic_traceability_number",
        translation_key="electronic_traceability_number",
        entity_registry_enabled_default=False,
        data_retriever=SensorDataRetriever.RAWSTR
    ),

    ################
    ### VITODENS ###
    ################

    ######### ENERGY-SENSORS #########
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.EnergyConsumptionCentralHeating],
        device_class=SensorDeviceClass.ENERGY,
        key="energy_consumption_central_heating",
        translation_key="energy_consumption_central_heating",
        entity_registry_enabled_default=False,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        data_retriever=SensorDataRetriever.TODAY,
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.EnergyConsumptionDomesticHotWater],
        device_class=SensorDeviceClass.ENERGY,
        key="energy_consumption_domestic_hot_water",
        translation_key="energy_consumption_domestic_hot_water",
        entity_registry_enabled_default=False,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        data_retriever=SensorDataRetriever.TODAY,
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.GeneratedCentralHeatingOutput],
        device_class=SensorDeviceClass.ENERGY,
        key="generated_central_heating_output",
        translation_key="generated_central_heating_output",
        entity_registry_enabled_default=False,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        data_retriever=SensorDataRetriever.TODAY,
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.GeneratedDomesticHotWaterOutput],
        device_class=SensorDeviceClass.ENERGY,
        key="generated_domestic_hot_water_output",
        translation_key="generated_domestic_hot_water_output",
        entity_registry_enabled_default=False,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        data_retriever=SensorDataRetriever.TODAY,
        required_device=Open3eDevices.Vitodens
    ),

    ######### PRESSURE-SENSORS #########
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Pressure.WaterPressureSensor],
        device_class=SensorDeviceClass.PRESSURE,
        key="water_pressure_sensor",
        translation_key="water_pressure_sensor",
        native_unit_of_measurement=UnitOfPressure.BAR,
        state_class=SensorStateClass.MEASUREMENT,
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitodens
    ),

    ######### TEMPERATURE-SENSORS #########
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.FlowTemperatureSensor],
        device_class=SensorDeviceClass.TEMPERATURE,
        key="flow_temperature_sensor",
        translation_key="flow_temperature_sensor",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.DomesticHotWaterSensor],
        device_class=SensorDeviceClass.TEMPERATURE,
        key="domestic_hot_water_sensor",
        translation_key="domestic_hot_water_sensor",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.OutsideTemperatureSensor],
        device_class=SensorDeviceClass.TEMPERATURE,
        key="outside_temperature_sensor",
        translation_key="outside_temperature_sensor",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.CalculatedOutsideTemperature],
        device_class=SensorDeviceClass.TEMPERATURE,
        key="outside_temperature_damped",
        translation_key="outside_temperature_damped",
        entity_registry_enabled_default=False,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        data_retriever=lambda data: get_number_field(data, "DampedActual"),
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.MixerOneCircuitFlowTemperatureSensor],
        device_class=SensorDeviceClass.TEMPERATURE,
        key="mixer_one_circuit_flow_temperature_sensor",
        translation_key="mixer_one_circuit_flow_temperature_sensor",
        circuit=1,
        entity_registry_enabled_default=False,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        data_retriever=SensorDataRetriever.ACTUAL,
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.MixerTwoCircuitFlowTemperatureSensor],
        device_class=SensorDeviceClass.TEMPERATURE,
        key="mixer_two_circuit_flow_temperature_sensor",
        translation_key="mixer_two_circuit_flow_temperature_sensor",
        circuit=2,
        entity_registry_enabled_default=False,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        data_retriever=SensorDataRetriever.ACTUAL,
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.MixerThreeCircuitFlowTemperatureSensor],
        device_class=SensorDeviceClass.TEMPERATURE,
        key="mixer_three_circuit_flow_temperature_sensor",
        translation_key="mixer_three_circuit_flow_temperature_sensor",
        circuit=3,
        entity_registry_enabled_default=False,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        data_retriever=SensorDataRetriever.ACTUAL,
        required_capabilities=[Capability.Circuit3],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.MixerFourCircuitFlowTemperatureSensor],
        device_class=SensorDeviceClass.TEMPERATURE,
        key="mixer_four_circuit_flow_temperature_sensor",
        translation_key="mixer_four_circuit_flow_temperature_sensor",
        circuit=4,
        entity_registry_enabled_default=False,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        data_retriever=SensorDataRetriever.ACTUAL,
        required_capabilities=[Capability.Circuit4],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.FlueGasTemperatureSensor],
        device_class=SensorDeviceClass.TEMPERATURE,
        key="flue_gas_temperature_sensor",
        translation_key="flue_gas_temperature_sensor",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.MixerOneCircuitRoomTemperatureSensor],
        device_class=SensorDeviceClass.TEMPERATURE,
        key="mixer_one_circuit_room_temperature_sensor",
        translation_key="mixer_one_circuit_room_temperature_sensor",
        circuit=1,
        entity_registry_enabled_default=False,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        data_retriever=get_actual_without_sensor_error,
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.MixerTwoCircuitRoomTemperatureSensor],
        device_class=SensorDeviceClass.TEMPERATURE,
        key="mixer_two_circuit_room_temperature_sensor",
        translation_key="mixer_two_circuit_room_temperature_sensor",
        circuit=2,
        entity_registry_enabled_default=False,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        data_retriever=get_actual_without_sensor_error,
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.MixerThreeCircuitRoomTemperatureSensor],
        device_class=SensorDeviceClass.TEMPERATURE,
        key="mixer_three_circuit_room_temperature_sensor",
        translation_key="mixer_three_circuit_room_temperature_sensor",
        circuit=3,
        entity_registry_enabled_default=False,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        data_retriever=get_actual_without_sensor_error,
        required_capabilities=[Capability.Circuit3],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.MixerFourCircuitRoomTemperatureSensor],
        device_class=SensorDeviceClass.TEMPERATURE,
        key="mixer_four_circuit_room_temperature_sensor",
        translation_key="mixer_four_circuit_room_temperature_sensor",
        circuit=4,
        entity_registry_enabled_default=False,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        data_retriever=get_actual_without_sensor_error,
        required_capabilities=[Capability.Circuit4],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.DomesticHotWaterOutletSensor],
        device_class=SensorDeviceClass.TEMPERATURE,
        key="domestic_hot_water_outlet_sensor",
        translation_key="domestic_hot_water_outlet_sensor",
        entity_registry_enabled_default=False,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.FlowTemperatureTargetSetpoint],
        device_class=SensorDeviceClass.TEMPERATURE,
        key="flow_temperature_target_setpoint",
        translation_key="flow_temperature_target_setpoint",
        entity_registry_enabled_default=False,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        data_retriever=SensorDataRetriever.RAW,
        required_device=Open3eDevices.Vitodens
    ),

    # DID 987: MixerOneCircuitFlowTemperatureTargetSetpoint
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.MixerOneCircuitFlowTemperatureTargetSetpoint],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="flow_circuit_1_supply_temp_setpoint",
        translation_key="flow_circuit_1_supply_temp_setpoint",
        circuit=1,
        entity_registry_enabled_default=False,
        data_retriever=SensorDataRetriever.RAW,
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitodens
    ),

    # DID 1643: MixerOneCircuitCurrentTemperatureSetpoint
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.MixerOneCircuitCurrentTemperatureSetpoint],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="mixer_one_circuit_current_temperature_setpoint",
        translation_key="mixer_one_circuit_current_temperature_setpoint",
        circuit=1,
        entity_registry_enabled_default=False,
        data_retriever=SensorDataRetriever.RAW,
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitodens
    ),

    # DID 1192: MixerOneCircuitFlowTemperatureMinimumMaximumLimit
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.MixerOneCircuitFlowTemperatureMinimumMaximumLimit],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="flow_temperature_circuit1_minimum",
        translation_key="flow_temperature_circuit1_minimum",
        circuit=1,
        entity_registry_enabled_default=False,
        icon="mdi:thermometer-chevron-down",
        data_retriever=SensorDataRetriever.MINIMUM,
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.MixerOneCircuitFlowTemperatureMinimumMaximumLimit],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="flow_temperature_circuit1_maximum",
        translation_key="flow_temperature_circuit1_maximum",
        circuit=1,
        entity_registry_enabled_default=False,
        icon="mdi:thermometer-chevron-up",
        data_retriever=SensorDataRetriever.MAXIMUM,
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.MixerTwoCircuitFlowTemperatureMinimumMaximumLimit],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="flow_temperature_circuit2_minimum",
        translation_key="flow_temperature_circuit2_minimum",
        circuit=2,
        entity_registry_enabled_default=False,
        icon="mdi:thermometer-chevron-down",
        data_retriever=SensorDataRetriever.MINIMUM,
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.MixerTwoCircuitFlowTemperatureMinimumMaximumLimit],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="flow_temperature_circuit2_maximum",
        translation_key="flow_temperature_circuit2_maximum",
        circuit=2,
        entity_registry_enabled_default=False,
        icon="mdi:thermometer-chevron-up",
        data_retriever=SensorDataRetriever.MAXIMUM,
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.MixerThreeCircuitFlowTemperatureMinimumMaximumLimit],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="flow_temperature_circuit3_minimum",
        translation_key="flow_temperature_circuit3_minimum",
        circuit=3,
        entity_registry_enabled_default=False,
        icon="mdi:thermometer-chevron-down",
        data_retriever=SensorDataRetriever.MINIMUM,
        required_capabilities=[Capability.Circuit3],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.MixerThreeCircuitFlowTemperatureMinimumMaximumLimit],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="flow_temperature_circuit3_maximum",
        translation_key="flow_temperature_circuit3_maximum",
        circuit=3,
        entity_registry_enabled_default=False,
        icon="mdi:thermometer-chevron-up",
        data_retriever=SensorDataRetriever.MAXIMUM,
        required_capabilities=[Capability.Circuit3],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.MixerFourCircuitFlowTemperatureMinimumMaximumLimit],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="flow_temperature_circuit4_minimum",
        translation_key="flow_temperature_circuit4_minimum",
        circuit=4,
        entity_registry_enabled_default=False,
        icon="mdi:thermometer-chevron-down",
        data_retriever=SensorDataRetriever.MINIMUM,
        required_capabilities=[Capability.Circuit4],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.MixerFourCircuitFlowTemperatureMinimumMaximumLimit],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="flow_temperature_circuit4_maximum",
        translation_key="flow_temperature_circuit4_maximum",
        circuit=4,
        entity_registry_enabled_default=False,
        icon="mdi:thermometer-chevron-up",
        data_retriever=SensorDataRetriever.MAXIMUM,
        required_capabilities=[Capability.Circuit4],
        required_device=Open3eDevices.Vitodens
    ),

    # DID 1102: MixerOneCircuitPumpMinimumMaximumLimit
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Speed.MixerOneCircuitPumpMinimumMaximumLimit],
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        key="mixer_one_circuit_pump_minimum_speed",
        translation_key="mixer_one_circuit_pump_minimum_speed",
        circuit=1,
        entity_registry_enabled_default=False,
        icon="mdi:pump",
        data_retriever=lambda data: float(json_loads(data)["MinSpeed"]),
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Speed.MixerOneCircuitPumpMinimumMaximumLimit],
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        key="mixer_one_circuit_pump_maximum_speed",
        translation_key="mixer_one_circuit_pump_maximum_speed",
        circuit=1,
        entity_registry_enabled_default=False,
        icon="mdi:pump",
        data_retriever=lambda data: float(json_loads(data)["MaxSpeed"]),
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitodens
    ),

    # DID 1395: MixerOneCircuitSummerSavingTemperatureThreshold
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.MixerOneCircuitSummerSavingTemperatureThreshold],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="mixer_one_circuit_summer_saving_temperature",
        translation_key="mixer_one_circuit_summer_saving_temperature",
        circuit=1,
        entity_registry_enabled_default=False,
        icon="mdi:weather-sunny",
        data_retriever=lambda data: float(json_loads(data)["Temperature"]),
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.MixerTwoCircuitSummerSavingTemperatureThreshold],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="mixer_two_circuit_summer_saving_temperature",
        translation_key="mixer_two_circuit_summer_saving_temperature",
        circuit=2,
        entity_registry_enabled_default=False,
        icon="mdi:weather-sunny",
        data_retriever=lambda data: float(json_loads(data)["Temperature"]),
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.MixerThreeCircuitSummerSavingTemperatureThreshold],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="mixer_three_circuit_summer_saving_temperature",
        translation_key="mixer_three_circuit_summer_saving_temperature",
        circuit=3,
        entity_registry_enabled_default=False,
        icon="mdi:weather-sunny",
        data_retriever=lambda data: float(json_loads(data)["Temperature"]),
        required_capabilities=[Capability.Circuit3],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.MixerFourCircuitSummerSavingTemperatureThreshold],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="mixer_four_circuit_summer_saving_temperature",
        translation_key="mixer_four_circuit_summer_saving_temperature",
        circuit=4,
        entity_registry_enabled_default=False,
        icon="mdi:weather-sunny",
        data_retriever=lambda data: float(json_loads(data)["Temperature"]),
        required_capabilities=[Capability.Circuit4],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Volume.AllengraSensor],
        device_class=SensorDeviceClass.TEMPERATURE,
        key="allengra_sensor_temperatur",
        translation_key="allengra_sensor_temperatur",
        entity_registry_enabled_default=False,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        data_retriever=SensorDataRetriever.TEMPERATURE,
        required_device=Open3eDevices.Vitodens
    ),

    # DID 2426 - 2429: MixerOne/Two/Three/FourCircuitRoomEcoFunctionSettings
    Open3eSensorEntityDescription(
        poll_data_features=[Features.State.MixerOneCircuitRoomEcoFunctionSettings],
        native_unit_of_measurement=UnitOfTemperature.KELVIN,
        state_class=SensorStateClass.MEASUREMENT,
        key="mixer_one_circuit_energy_saving_difference",
        translation_key="mixer_one_circuit_energy_saving_difference",
        circuit=1,
        entity_registry_enabled_default=False,
        icon="mdi:leaf",
        data_retriever=get_energy_saving_difference,
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.State.MixerTwoCircuitRoomEcoFunctionSettings],
        native_unit_of_measurement=UnitOfTemperature.KELVIN,
        state_class=SensorStateClass.MEASUREMENT,
        key="mixer_two_circuit_energy_saving_difference",
        translation_key="mixer_two_circuit_energy_saving_difference",
        circuit=2,
        entity_registry_enabled_default=False,
        icon="mdi:leaf",
        data_retriever=get_energy_saving_difference,
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.State.MixerThreeCircuitRoomEcoFunctionSettings],
        native_unit_of_measurement=UnitOfTemperature.KELVIN,
        state_class=SensorStateClass.MEASUREMENT,
        key="mixer_three_circuit_energy_saving_difference",
        translation_key="mixer_three_circuit_energy_saving_difference",
        circuit=3,
        entity_registry_enabled_default=False,
        icon="mdi:leaf",
        data_retriever=get_energy_saving_difference,
        required_capabilities=[Capability.Circuit3],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.State.MixerFourCircuitRoomEcoFunctionSettings],
        native_unit_of_measurement=UnitOfTemperature.KELVIN,
        state_class=SensorStateClass.MEASUREMENT,
        key="mixer_four_circuit_energy_saving_difference",
        translation_key="mixer_four_circuit_energy_saving_difference",
        circuit=4,
        entity_registry_enabled_default=False,
        icon="mdi:leaf",
        data_retriever=get_energy_saving_difference,
        required_capabilities=[Capability.Circuit4],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.State.MixerOneCircuitRoomEcoFunctionSettings],
        native_unit_of_measurement=UnitOfTemperature.KELVIN,
        state_class=SensorStateClass.MEASUREMENT,
        key="mixer_one_circuit_room_energy_saving_difference",
        translation_key="mixer_one_circuit_room_energy_saving_difference",
        circuit=1,
        entity_registry_enabled_default=False,
        icon="mdi:leaf",
        data_retriever=get_room_energy_saving_difference,
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.State.MixerTwoCircuitRoomEcoFunctionSettings],
        native_unit_of_measurement=UnitOfTemperature.KELVIN,
        state_class=SensorStateClass.MEASUREMENT,
        key="mixer_two_circuit_room_energy_saving_difference",
        translation_key="mixer_two_circuit_room_energy_saving_difference",
        circuit=2,
        entity_registry_enabled_default=False,
        icon="mdi:leaf",
        data_retriever=get_room_energy_saving_difference,
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.State.MixerThreeCircuitRoomEcoFunctionSettings],
        native_unit_of_measurement=UnitOfTemperature.KELVIN,
        state_class=SensorStateClass.MEASUREMENT,
        key="mixer_three_circuit_room_energy_saving_difference",
        translation_key="mixer_three_circuit_room_energy_saving_difference",
        circuit=3,
        entity_registry_enabled_default=False,
        icon="mdi:leaf",
        data_retriever=get_room_energy_saving_difference,
        required_capabilities=[Capability.Circuit3],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.State.MixerFourCircuitRoomEcoFunctionSettings],
        native_unit_of_measurement=UnitOfTemperature.KELVIN,
        state_class=SensorStateClass.MEASUREMENT,
        key="mixer_four_circuit_room_energy_saving_difference",
        translation_key="mixer_four_circuit_room_energy_saving_difference",
        circuit=4,
        entity_registry_enabled_default=False,
        icon="mdi:leaf",
        data_retriever=get_room_energy_saving_difference,
        required_capabilities=[Capability.Circuit4],
        required_device=Open3eDevices.Vitodens
    ),

    # DID 2855 - 2858: MixerOne/Two/Three/FourCircuitFrostProtectionConfiguration
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.MixerOneCircuitFrostProtectionConfiguration],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="mixer_one_circuit_frost_protection_temperature",
        translation_key="mixer_one_circuit_frost_protection_temperature",
        circuit=1,
        entity_registry_enabled_default=False,
        icon="mdi:snowflake-melt",
        data_retriever=lambda data: get_number_field(data, "Temperature"),
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.MixerTwoCircuitFrostProtectionConfiguration],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="mixer_two_circuit_frost_protection_temperature",
        translation_key="mixer_two_circuit_frost_protection_temperature",
        circuit=2,
        entity_registry_enabled_default=False,
        icon="mdi:snowflake-melt",
        data_retriever=lambda data: get_number_field(data, "Temperature"),
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.MixerThreeCircuitFrostProtectionConfiguration],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="mixer_three_circuit_frost_protection_temperature",
        translation_key="mixer_three_circuit_frost_protection_temperature",
        circuit=3,
        entity_registry_enabled_default=False,
        icon="mdi:snowflake-melt",
        data_retriever=lambda data: get_number_field(data, "Temperature"),
        required_capabilities=[Capability.Circuit3],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.MixerFourCircuitFrostProtectionConfiguration],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="mixer_four_circuit_frost_protection_temperature",
        translation_key="mixer_four_circuit_frost_protection_temperature",
        circuit=4,
        entity_registry_enabled_default=False,
        icon="mdi:snowflake-melt",
        data_retriever=lambda data: get_number_field(data, "Temperature"),
        required_capabilities=[Capability.Circuit4],
        required_device=Open3eDevices.Vitodens
    ),

    # DID 1667: MixerOneCircuitPumpOscillationTime (1668 - 1670 are not decoded by Open3e)
    Open3eSensorEntityDescription(
        poll_data_features=[Features.State.MixerOneCircuitPumpOscillationTime],
        state_class=SensorStateClass.MEASUREMENT,
        key="mixer_one_circuit_pump_cycles_per_day",
        translation_key="mixer_one_circuit_pump_cycles_per_day",
        circuit=1,
        entity_registry_enabled_default=False,
        icon="mdi:pump",
        data_retriever=lambda data: get_number_field(data, "Count"),
        suggested_display_precision=0,
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitodens
    ),

    # DID 476 - 478: MixerTwo/Three/FourCircuitThreeWayValvePositionPercent
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Position.MixerTwoCircuitThreeWayValvePositionPercent],
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        key="mixer_two_circuit_three_way_valve_position_percent",
        translation_key="mixer_two_circuit_three_way_valve_position_percent",
        circuit=2,
        entity_registry_enabled_default=False,
        icon="mdi:valve",
        data_retriever=lambda data: get_number_field(data, "Actual"),
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Position.MixerThreeCircuitThreeWayValvePositionPercent],
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        key="mixer_three_circuit_three_way_valve_position_percent",
        translation_key="mixer_three_circuit_three_way_valve_position_percent",
        circuit=3,
        entity_registry_enabled_default=False,
        icon="mdi:valve",
        data_retriever=lambda data: get_number_field(data, "Actual"),
        required_capabilities=[Capability.Circuit3],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Position.MixerFourCircuitThreeWayValvePositionPercent],
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        key="mixer_four_circuit_three_way_valve_position_percent",
        translation_key="mixer_four_circuit_three_way_valve_position_percent",
        circuit=4,
        entity_registry_enabled_default=False,
        icon="mdi:valve",
        data_retriever=lambda data: get_number_field(data, "Actual"),
        required_capabilities=[Capability.Circuit4],
        required_device=Open3eDevices.Vitodens
    ),

    # DID 1139: CentralHeatingCurveAdaptionParameter
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.CentralHeatingCurveAdaptionParameter],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="reduced_room_temperature_raise_start",
        translation_key="reduced_room_temperature_raise_start",
        entity_registry_enabled_default=False,
        icon="mdi:thermometer-chevron-up",
        data_retriever=lambda data: get_number_field(data, "TemperatureHigh"),
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.CentralHeatingCurveAdaptionParameter],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="reduced_room_temperature_raise_end",
        translation_key="reduced_room_temperature_raise_end",
        entity_registry_enabled_default=False,
        icon="mdi:thermometer-chevron-up",
        data_retriever=lambda data: get_number_field(data, "TemperatureLow"),
        required_device=Open3eDevices.Vitodens
    ),

    ######### BURNER SETTINGS #########
    Open3eSensorEntityDescription(
        poll_data_features=[Features.State.CentralHeatingPartLoadPercent],
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        key="central_heating_maximum_output",
        translation_key="central_heating_maximum_output",
        entity_registry_enabled_default=False,
        icon="mdi:fire",
        data_retriever=get_number,
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.State.DomesticHotWaterPartLoadPercent],
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        key="domestic_hot_water_maximum_output",
        translation_key="domestic_hot_water_maximum_output",
        entity_registry_enabled_default=False,
        icon="mdi:fire",
        data_retriever=get_number,
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.State.IntervalStrategyProperties],
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.MINUTES,
        state_class=SensorStateClass.MEASUREMENT,
        key="burner_minimum_pause",
        translation_key="burner_minimum_pause",
        entity_registry_enabled_default=False,
        icon="mdi:timer-pause",
        data_retriever=lambda data: get_number_field(data, "BurnerOffMinTime"),
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        # Needs Open3e >= 0.11.0. Older versions publish tenths (500 for 50 K·min), which the payload doesn't reveal.
        poll_data_features=[Features.State.IntervalStrategyProperties],
        native_unit_of_measurement="K·min",
        state_class=SensorStateClass.MEASUREMENT,
        key="burner_integral_threshold",
        translation_key="burner_integral_threshold",
        entity_registry_enabled_default=False,
        icon="mdi:fire",
        data_retriever=lambda data: get_number_field(data, "IntegralValue"),
        required_device=Open3eDevices.Vitodens
    ),

    ######### BURNER, PUMP AND VALVE #########
    Open3eSensorEntityDescription(
        poll_data_features=[Features.State.Flame],
        device_class=SensorDeviceClass.CURRENT,
        native_unit_of_measurement=UnitOfElectricCurrent.MICROAMPERE,
        state_class=SensorStateClass.MEASUREMENT,
        key="ionization_current",
        translation_key="ionization_current",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        icon="mdi:fire",
        data_retriever=lambda data: get_number_field(data, "IonizationCurrent"),
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.State.CentralHeatingPump],
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        key="central_heating_pump_speed",
        translation_key="central_heating_pump_speed",
        entity_registry_enabled_default=False,
        icon="mdi:pump",
        data_retriever=lambda data: get_number_field(data, "Actual"),
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.State.CentralHeatingPump],
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        key="central_heating_pump_target_speed",
        translation_key="central_heating_pump_target_speed",
        entity_registry_enabled_default=False,
        icon="mdi:pump",
        data_retriever=lambda data: get_number_field(data, "TargetValue"),
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.State.DiverterValveTargetPosition],
        device_class=SensorDeviceClass.ENUM,
        key="diverter_valve_target_position",
        translation_key="diverter_valve_target_position",
        icon="mdi:valve",
        data_retriever=get_diverter_valve_position,
        options=[position for position in DiverterValvePosition],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.State.CentralHeatingPumpMode],
        device_class=SensorDeviceClass.ENUM,
        key="central_heating_pump_mode",
        translation_key="central_heating_pump_mode",
        entity_registry_enabled_default=False,
        icon="mdi:pump",
        data_retriever=get_central_heating_pump_mode,
        options=[mode for mode in CentralHeatingPumpMode],
        required_device=Open3eDevices.Vitodens
    ),

    ######### FLOW-RATE-SENSORS #########
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Volume.AllengraSensor],
        device_class=SensorDeviceClass.VOLUME_FLOW_RATE,
        key="allengra_sensor_volume",
        translation_key="allengra_sensor_volume",
        entity_registry_enabled_default=False,
        native_unit_of_measurement=UnitOfVolumeFlowRate.LITERS_PER_HOUR,
        state_class=SensorStateClass.MEASUREMENT,
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitodens
    ),

    Open3eSensorEntityDescription(
        # Only a boiler without a storage tank has this sensor. Needs Open3e >= 0.11.0.
        poll_data_features=[Features.Volume.DomesticHotWaterFlowSensor],
        device_class=SensorDeviceClass.VOLUME_FLOW_RATE,
        key="domestic_hot_water_flow",
        translation_key="domestic_hot_water_flow",
        entity_registry_enabled_default=False,
        native_unit_of_measurement=UnitOfVolumeFlowRate.LITERS_PER_MINUTE,
        state_class=SensorStateClass.MEASUREMENT,
        data_retriever=get_actual_without_sensor_error,
        required_device=Open3eDevices.Vitodens
    ),

    ######### TIME/DATE-SENSORS #########
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Time.Date],
        entity_category=EntityCategory.DIAGNOSTIC,
        key="vitodens_device_date",
        translation_key="vitodens_device_date",
        icon="mdi:calendar",
        entity_registry_enabled_default=False,
        data_retriever=lambda data: SensorDataRetriever.parse_date_vitodensstr(data[1:][:-1]),
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Time.Time],
        entity_category=EntityCategory.DIAGNOSTIC,
        key="vitodens_device_time",
        translation_key="vitodens_device_time",
        icon="mdi:clock",
        entity_registry_enabled_default=False,
        data_retriever=SensorDataRetriever.TIME,
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Time.HeatEngineStatistical],
        device_class=SensorDeviceClass.DURATION,
        key="heat_engine_statistical_operating_hours",
        translation_key="heat_engine_statistical_operating_hours",
        entity_category=EntityCategory.DIAGNOSTIC,
        native_unit_of_measurement=UnitOfTime.HOURS,
        state_class=SensorStateClass.TOTAL_INCREASING,
        data_retriever=lambda data: int(json_loads(data)["OperatingHours"]),
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Time.HeatEngineStatistical],
        device_class=SensorDeviceClass.DURATION,
        key="heat_engine_statistical_burner_hours",
        translation_key="heat_engine_statistical_burner_hours",
        entity_category=EntityCategory.DIAGNOSTIC,
        native_unit_of_measurement=UnitOfTime.HOURS,
        state_class=SensorStateClass.TOTAL_INCREASING,
        data_retriever=lambda data: int(json_loads(data)["BurnerHours"]),
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Time.HeatEngineStatistical],
        icon="mdi:counter",
        key="heat_engine_statistical_burner_starts",
        translation_key="heat_engine_statistical_burner_starts",
        entity_category=EntityCategory.DIAGNOSTIC,
        state_class=SensorStateClass.TOTAL_INCREASING,
        data_retriever=lambda data: int(json_loads(data)["BurnerStarts"]),
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Power.ModulationCurrentValue],
        icon="mdi:fire",
        key="burner_modulation",
        translation_key="burner_modulation",
        entity_category=EntityCategory.DIAGNOSTIC,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        data_retriever=SensorDataRetriever.RAW,
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Time.LegionellaProtectionStartTime],
        key="legionella_protection_start_time",
        translation_key="legionella_protection_start_time",
        entity_registry_enabled_default=False,
        icon="mdi:water-plus",
        data_retriever=SensorDataRetriever.TIME,
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Time.LegionellaProtectionWeekday],
        device_class=SensorDeviceClass.ENUM,
        key="legionella_protection_weekday",
        translation_key="legionella_protection_weekday",
        entity_registry_enabled_default=False,
        icon="mdi:water-plus",
        data_retriever=lambda data: LegionellaProtectionWeekday.get_lp_weekday(int(data)),
        options=[wday for wday in LegionellaProtectionWeekday],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Time.LegionellaProtectionLastSuccessfulStartTime],
        key="legionella_protection_last_successful_start_time",
        translation_key="legionella_protection_last_successful_start_time",
        entity_registry_enabled_default=False,
        icon="mdi:water-check",
        data_retriever=get_legionella_protection_time,
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Time.LegionellaProtectionLastSuccessfulWeekday],
        device_class=SensorDeviceClass.ENUM,
        key="legionella_protection_last_successful_weekday",
        translation_key="legionella_protection_last_successful_weekday",
        entity_registry_enabled_default=False,
        icon="mdi:water-check",
        data_retriever=get_legionella_protection_weekday,
        options=[wday for wday in LegionellaProtectionWeekday],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.LegionellaProtectionTargetTemperatureSetpoint],
        device_class=SensorDeviceClass.TEMPERATURE,
        key="legionella_protection_temperature_setpoint",
        translation_key="legionella_protection_temperature_setpoint",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        icon="mdi:water-plus",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        data_retriever=get_legionella_protection_target_temperature,
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Time.ServiceDateNext],
        entity_category=EntityCategory.DIAGNOSTIC,
        key="service_date_next",
        translation_key="service_date_next",
        entity_registry_enabled_default=False,
        icon="mdi:calendar",
        data_retriever=lambda data: SensorDataRetriever.parse_date_vitodensstr(json_loads(data)["Date"]),
        required_device=Open3eDevices.Vitodens
    ),

    ######### GAS-SENSORS #########
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Volume.GasConsumptionCentralHeating],
        device_class=SensorDeviceClass.GAS,
        native_unit_of_measurement=UnitOfVolume.CUBIC_METERS,
        icon="mdi:meter-gas",
        state_class=SensorStateClass.TOTAL_INCREASING,
        suggested_display_precision=1,
        entity_registry_enabled_default=False,
        key="gas_consumption_central_heating_today",
        translation_key="gas_consumption_central_heating_today",
        data_retriever=SensorDataRetriever.TODAY,
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Volume.GasConsumptionDomesticHotWater],
        device_class=SensorDeviceClass.GAS,
        native_unit_of_measurement=UnitOfVolume.CUBIC_METERS,
        icon="mdi:meter-gas",
        state_class=SensorStateClass.TOTAL_INCREASING,
        suggested_display_precision=1,
        entity_registry_enabled_default=False,
        key="gas_consumption_domestic_hot_water_today",
        translation_key="gas_consumption_domestic_hot_water_today",
        data_retriever=SensorDataRetriever.TODAY,
        required_device=Open3eDevices.Vitodens
    ),

    ######### STATE-SENSORS #########
    Open3eSensorEntityDescription(
        poll_data_features=[Features.State.DomesticHotWaterOperationState],
        device_class=SensorDeviceClass.ENUM,
        icon="mdi:water-sync",
        key="domestic_hot_water_operation_state_text",
        translation_key="domestic_hot_water_operation_state_text",
        entity_registry_enabled_default=False,
        data_retriever=get_domestic_hot_water_operation_state,
        options=[mode for mode in DomesticHotWaterOperationState],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.State.MixerOneCircuitOperationState],
        device_class=SensorDeviceClass.ENUM,
        icon="mdi:calendar-clock",
        key="circuit_1_program",
        translation_key="circuit_1_program",
        circuit=1,
        entity_registry_enabled_default=False,
        data_retriever=get_vitodens_circuit_program,
        options=[program.value for program in VITODENS_PROGRAMS],
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.State.MixerTwoCircuitOperationState],
        device_class=SensorDeviceClass.ENUM,
        icon="mdi:calendar-clock",
        key="circuit_2_program",
        translation_key="circuit_2_program",
        circuit=2,
        entity_registry_enabled_default=False,
        data_retriever=get_vitodens_circuit_program,
        options=[program.value for program in VITODENS_PROGRAMS],
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.State.MixerThreeCircuitOperationState],
        device_class=SensorDeviceClass.ENUM,
        icon="mdi:calendar-clock",
        key="circuit_3_program",
        translation_key="circuit_3_program",
        circuit=3,
        entity_registry_enabled_default=False,
        data_retriever=get_vitodens_circuit_program,
        options=[program.value for program in VITODENS_PROGRAMS],
        required_capabilities=[Capability.Circuit3],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.State.MixerFourCircuitOperationState],
        device_class=SensorDeviceClass.ENUM,
        icon="mdi:calendar-clock",
        key="circuit_4_program",
        translation_key="circuit_4_program",
        circuit=4,
        entity_registry_enabled_default=False,
        data_retriever=get_vitodens_circuit_program,
        options=[program.value for program in VITODENS_PROGRAMS],
        required_capabilities=[Capability.Circuit4],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.ScaldProtection],
        key="scald_protection",
        translation_key="scald_protection",
        icon="mdi:shield-star",
        entity_registry_enabled_default=False,
        data_retriever=SensorDataRetriever.RAWSTR,
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.GasType],
        entity_category=EntityCategory.DIAGNOSTIC,
        key="gas_type",
        translation_key="gas_type",
        data_retriever=SensorDataRetriever.TEXT,
        required_device=Open3eDevices.Vitodens
    ),

    ######### MISC-SENSORS #########
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.CentralHeatingOneCircuitName],
        entity_category=EntityCategory.DIAGNOSTIC,
        key="central_heating_one_circuit_name",
        translation_key="central_heating_one_circuit_name",
        entity_registry_enabled_default=False,
        data_retriever=SensorDataRetriever.RAWSTR,
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.CentralHeatingTwoCircuitName],
        entity_category=EntityCategory.DIAGNOSTIC,
        key="central_heating_two_circuit_name",
        translation_key="central_heating_two_circuit_name",
        entity_registry_enabled_default=False,
        data_retriever=SensorDataRetriever.RAWSTR,
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.CentralHeatingThreeCircuitName],
        entity_category=EntityCategory.DIAGNOSTIC,
        key="central_heating_three_circuit_name",
        translation_key="central_heating_three_circuit_name",
        entity_registry_enabled_default=False,
        data_retriever=SensorDataRetriever.RAWSTR,
        required_capabilities=[Capability.Circuit3],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.CentralHeatingFourCircuitName],
        entity_category=EntityCategory.DIAGNOSTIC,
        key="central_heating_four_circuit_name",
        translation_key="central_heating_four_circuit_name",
        entity_registry_enabled_default=False,
        data_retriever=SensorDataRetriever.RAWSTR,
        required_capabilities=[Capability.Circuit4],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.CentralHeatingRegulationMode],
        entity_category=EntityCategory.DIAGNOSTIC,
        key="central_heating_regulation_mode",
        translation_key="central_heating_regulation_mode",
        entity_registry_enabled_default=False,
        data_retriever=SensorDataRetriever.TEXT,
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.ChimneySweeperTestMode],
        key="chimney_sweeper_test_mode",
        translation_key="chimney_sweeper_test_mode",
        data_retriever=SensorDataRetriever.RAWSTR,
        entity_registry_enabled_default=False,
        required_device=Open3eDevices.Vitodens
    ),

    ###############
    ### VITOCAL ###
    ###############

    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.Flow],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="flow_temperature",
        translation_key="flow_temperature",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.Return],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="return_temperature",
        translation_key="return_temperature",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.DomesticHotWater],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="domestic_hot_water_temperature",
        translation_key="domestic_hot_water_temperature",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.DomesticHotWaterTarget],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="domestic_hot_water_temperature_setpoint",
        translation_key="domestic_hot_water_temperature_setpoint",
        data_retriever=SensorDataRetriever.RAW,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Pressure.Water],
        device_class=SensorDeviceClass.PRESSURE,
        native_unit_of_measurement=UnitOfPressure.BAR,
        state_class=SensorStateClass.MEASUREMENT,
        key="water_pressure",
        translation_key="water_pressure",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Power.System],
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        suggested_unit_of_measurement=UnitOfPower.KILO_WATT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        key="power_consumption_system",
        translation_key="power_consumption_system",
        data_retriever=SensorDataRetriever.RAW,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Power.ElectricalHeater],
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        suggested_unit_of_measurement=UnitOfPower.KILO_WATT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        key="power_consumption_electric_heater",
        translation_key="power_consumption_electric_heater",
        data_retriever=SensorDataRetriever.RAW,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Power.RefrigerantCircuit],
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        suggested_unit_of_measurement=UnitOfPower.KILO_WATT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        key="power_consumption_refrigerant_circuit",
        translation_key="power_consumption_refrigerant_circuit",
        data_retriever=SensorDataRetriever.RAW,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Power.ThermalCapacitySystem],
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        suggested_unit_of_measurement=UnitOfPower.KILO_WATT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        key="thermal_power",
        translation_key="thermal_power",
        data_retriever=SensorDataRetriever.RAW,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.CentralHeating],
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        key="energy_consumption_central_heating_today",
        translation_key="energy_consumption_central_heating_today",
        data_retriever=SensorDataRetriever.TODAY,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.CentralHeating],
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        key="energy_consumption_central_heating_current_month",
        translation_key="energy_consumption_central_heating_current_month",
        data_retriever=SensorDataRetriever.CURRENT_MONTH,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.CentralHeating],
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        key="energy_consumption_central_heating_current_year",
        translation_key="energy_consumption_central_heating_current_year",
        data_retriever=SensorDataRetriever.CURRENT_YEAR,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.CentralHeating],
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        key="energy_consumption_central_heating_past_year",
        translation_key="energy_consumption_central_heating_past_year",
        data_retriever=SensorDataRetriever.PAST_YEAR,
        entity_registry_enabled_default=False,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.DomesticHotWater],
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        key="energy_consumption_domestic_hot_water_today",
        translation_key="energy_consumption_domestic_hot_water_today",
        data_retriever=SensorDataRetriever.TODAY,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.DomesticHotWater],
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        key="energy_consumption_domestic_hot_water_current_month",
        translation_key="energy_consumption_domestic_hot_water_current_month",
        data_retriever=SensorDataRetriever.CURRENT_MONTH,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.DomesticHotWater],
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        key="energy_consumption_domestic_hot_water_current_year",
        translation_key="energy_consumption_domestic_hot_water_current_year",
        data_retriever=SensorDataRetriever.CURRENT_YEAR,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.DomesticHotWater],
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        key="energy_consumption_domestic_hot_water_past_year",
        translation_key="energy_consumption_domestic_hot_water_past_year",
        data_retriever=SensorDataRetriever.PAST_YEAR,
        entity_registry_enabled_default=False,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.Cooling],
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        key="energy_consumption_cooling_today",
        translation_key="energy_consumption_cooling_today",
        data_retriever=SensorDataRetriever.TODAY,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.Cooling],
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        key="energy_consumption_cooling_current_month",
        translation_key="energy_consumption_cooling_current_month",
        data_retriever=SensorDataRetriever.CURRENT_MONTH,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.Cooling],
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        key="energy_consumption_cooling_current_year",
        translation_key="energy_consumption_cooling_current_year",
        data_retriever=SensorDataRetriever.CURRENT_YEAR,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.Cooling],
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        key="energy_consumption_cooling_past_year",
        translation_key="energy_consumption_cooling_past_year",
        data_retriever=SensorDataRetriever.PAST_YEAR,
        entity_registry_enabled_default=False,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.Outside],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="outside_temperature",
        translation_key="outside_temperature",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.PrimaryHeatExchanger],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="primary_heat_exchanger_temperature",
        translation_key="primary_heat_exchanger_temperature",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.SecondaryHeatExchanger],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="secondary_heat_exchanger_temperature",
        translation_key="secondary_heat_exchanger_temperature",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.State.CentralHeatingPump],
        device_class=SensorDeviceClass.POWER_FACTOR,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        key="central_heating_pump_speed_percentage",
        translation_key="central_heating_pump_speed_percentage",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.FlowCircuit1],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="flow_circuit1_temperature",
        translation_key="flow_circuit1_temperature",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.FlowCircuit2],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="flow_circuit2_temperature",
        translation_key="flow_circuit2_temperature",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.FlowCircuit3],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="flow_circuit3_temperature",
        translation_key="flow_circuit3_temperature",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_capabilities=[Capability.Circuit3],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.FlowCircuit4],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="flow_circuit4_temperature",
        translation_key="flow_circuit4_temperature",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_capabilities=[Capability.Circuit4],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.CompressorInlet],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="compressor_inlet_temperature",
        translation_key="compressor_inlet_temperature",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Pressure.CompressorInlet],
        device_class=SensorDeviceClass.PRESSURE,
        native_unit_of_measurement=UnitOfPressure.BAR,
        state_class=SensorStateClass.MEASUREMENT,
        key="compressor_inlet_pressure",
        translation_key="compressor_inlet_pressure",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.CompressorOutlet],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="compressor_outlet_temperature",
        translation_key="compressor_outlet_temperature",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Pressure.CompressorOutlet],
        device_class=SensorDeviceClass.PRESSURE,
        native_unit_of_measurement=UnitOfPressure.BAR,
        state_class=SensorStateClass.MEASUREMENT,
        key="compressor_outlet_pressure",
        translation_key="compressor_outlet_pressure",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.Room1],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="room1_temperature",
        translation_key="room1_temperature",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_capabilities=[Capability.Room1Temperature],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.Room2],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="room2_temperature",
        translation_key="room2_temperature",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_capabilities=[Capability.Room2Temperature],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.Room3],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="room3_temperature",
        translation_key="room3_temperature",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_capabilities=[Capability.Room3Temperature],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.Room4],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="room4_temperature",
        translation_key="room4_temperature",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_capabilities=[Capability.Room4Temperature],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Position.ExpansionValve1],
        device_class=SensorDeviceClass.POWER_FACTOR,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        key="expansion_valve1_position",
        translation_key="expansion_valve1_position",
        data_retriever=SensorDataRetriever.RAW,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Position.ExpansionValve2],
        device_class=SensorDeviceClass.POWER_FACTOR,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        key="expansion_valve2_position",
        translation_key="expansion_valve2_position",
        data_retriever=SensorDataRetriever.RAW,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.State.Allengra],
        device_class=SensorDeviceClass.VOLUME_FLOW_RATE,
        native_unit_of_measurement=UnitOfVolumeFlowRate.LITERS_PER_HOUR,
        state_class=SensorStateClass.MEASUREMENT,
        key="allengra_flow_rate",
        translation_key="allengra_flow_rate",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.State.Allengra],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="allengra_temperature",
        translation_key="allengra_temperature",
        data_retriever=SensorDataRetriever.TEMPERATURE,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.PrimaryInlet],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="primary_inlet_temperature",
        translation_key="primary_inlet_temperature",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.SecondaryOutlet],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="secondary_outlet_temperature",
        translation_key="secondary_outlet_temperature",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.EngineRoom],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        key="engine_room_temperature",
        translation_key="engine_room_temperature",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.CompressorOil],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="compressor_oil_temperature",
        translation_key="compressor_oil_temperature",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Power.Fan1],
        device_class=SensorDeviceClass.POWER_FACTOR,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        key="fan1_power",
        translation_key="fan1_power",
        icon="mdi:fan",
        data_retriever=SensorDataRetriever.RAW,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Power.Fan2],
        device_class=SensorDeviceClass.POWER_FACTOR,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        key="fan2_power",
        translation_key="fan2_power",
        icon="mdi:fan",
        data_retriever=SensorDataRetriever.RAW,
        required_capabilities=[Capability.Fan2],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.EconomizerLiquid],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="economizer_liquid_temperature",
        translation_key="economizer_liquid_temperature",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.EvaporationVapor],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="evaporation_vapor_temperature",
        translation_key="evaporation_vapor_temperature",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Speed.CompressorPercent],
        device_class=SensorDeviceClass.POWER_FACTOR,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        key="compressor_speed_percentage",
        translation_key="compressor_speed_percentage",
        data_retriever=SensorDataRetriever.RAW,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.HeatingOutput],
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        key="thermal_output_today",
        translation_key="thermal_output_today",
        data_retriever=SensorDataRetriever.TODAY,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.CoolingOutput],
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        key="cooling_output_today",
        translation_key="cooling_output_today",
        data_retriever=SensorDataRetriever.TODAY,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.WarmWaterOutput],
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        key="warm_water_output_today",
        translation_key="warm_water_output_today",
        data_retriever=SensorDataRetriever.TODAY,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.FlowCircuit1Target],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="flow_circuit_1_supply_temp_setpoint",
        translation_key="flow_circuit_1_supply_temp_setpoint",
        circuit=1,
        data_retriever=SensorDataRetriever.RAW,
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.FlowCircuit2Target],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="flow_circuit_2_supply_temp_setpoint",
        translation_key="flow_circuit_2_supply_temp_setpoint",
        data_retriever=SensorDataRetriever.RAW,
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.FlowCircuit3Target],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="flow_circuit_3_supply_temp_setpoint",
        translation_key="flow_circuit_3_supply_temp_setpoint",
        data_retriever=SensorDataRetriever.RAW,
        required_capabilities=[Capability.Circuit3],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.FlowCircuit4Target],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="flow_circuit_4_supply_temp_setpoint",
        translation_key="flow_circuit_4_supply_temp_setpoint",
        data_retriever=SensorDataRetriever.RAW,
        required_capabilities=[Capability.Circuit4],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Speed.CompressorRps],
        native_unit_of_measurement="rps",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:fan",
        key="compressor_speed_rpm",
        translation_key="compressor_speed_rpm",
        data_retriever=SensorDataRetriever.RAW,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.HeatingBuffer],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="heating_buffer_temperature",
        translation_key="heating_buffer_temperature",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.CoolingBuffer],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="cooling_buffer_temperature",
        translation_key="cooling_buffer_temperature",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.HeatingCoolingBuffer],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="heating_cooling_buffer_temperature",
        translation_key="heating_cooling_buffer_temperature",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.DhwBufferBottom],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="dhw_buffer_bottom_temperature",
        translation_key="dhw_buffer_bottom_temperature",
        icon="mdi:water-thermometer",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.DhwBufferMid],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="dhw_buffer_mid_temperature",
        translation_key="dhw_buffer_mid_temperature",
        icon="mdi:water-thermometer",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.DhwBufferTop],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="dhw_buffer_top_temperature",
        translation_key="dhw_buffer_top_temperature",
        icon="mdi:water-thermometer",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.State.EnergyManagement],
        device_class=SensorDeviceClass.ENUM,
        icon="mdi:home-battery-outline",
        key="energy_management_mode",
        translation_key="energy_management_mode",
        data_retriever=lambda data: ENERGY_MANAGEMENT_MODES_MAP.get(int(data)),
        options=[mode for mode in EnergyManagementMode],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Position.FourThreeWayValve],
        device_class=SensorDeviceClass.ENUM,
        key="four_three_way_valve_position",
        translation_key="four_three_way_valve_position",
        icon="mdi:valve",
        data_retriever=get_four_three_way_valve_position,
        options=[mode for mode in FourThreeWayValvePosition],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.DesiredThermalCapacity],
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        suggested_unit_of_measurement=UnitOfPower.KILO_WATT,
        state_class=SensorStateClass.MEASUREMENT,
        key="desired_thermal_capacity",
        translation_key="desired_thermal_capacity",
        icon="mdi:heat-wave",
        data_retriever=SensorDataRetriever.RAW,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.DesiredThermalEnergyDefrost],
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        suggested_unit_of_measurement=UnitOfPower.KILO_WATT,
        state_class=SensorStateClass.MEASUREMENT,
        key="desired_thermal_energy_defrost",
        translation_key="desired_thermal_energy_defrost",
        icon="mdi:snowflake-melt",
        data_retriever=SensorDataRetriever.RAW,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.AdditionalHeaterStatistics],
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.HOURS,
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        key="additional_heater_operating_hours",
        translation_key="additional_heater_operating_hours",
        data_retriever=SensorDataRetriever.HOURS,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.AdditionalHeaterStatistics],
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:counter",
        key="additional_heater_starts",
        translation_key="additional_heater_starts",
        data_retriever=SensorDataRetriever.STARTS,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.CompressorStatistics],
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.HOURS,
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        key="compressor_operating_hours",
        translation_key="compressor_operating_hours",
        data_retriever=SensorDataRetriever.HOURS,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.CompressorStatistics],
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:counter",
        key="compressor_starts",
        translation_key="compressor_starts",
        data_retriever=SensorDataRetriever.STARTS,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.Cop],
        native_unit_of_measurement="COP",
        icon="mdi:leaf",
        key="cop_total_current_year",
        translation_key="cop_total_current_year",
        data_retriever=SensorDataRetriever.CURRENT_YEAR,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.CopHeating],
        native_unit_of_measurement="COP",
        icon="mdi:leaf",
        key="cop_heating_current_year",
        translation_key="cop_heating_current_year",
        data_retriever=SensorDataRetriever.CURRENT_YEAR,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.CopCooling],
        native_unit_of_measurement="COP",
        icon="mdi:leaf",
        key="cop_cooling_current_year",
        translation_key="cop_cooling_current_year",
        data_retriever=SensorDataRetriever.CURRENT_YEAR,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.CopDhw],
        native_unit_of_measurement="COP",
        icon="mdi:leaf",
        key="cop_dhw_current_year",
        translation_key="cop_dhw_current_year",
        data_retriever=SensorDataRetriever.CURRENT_YEAR,
        required_device=Open3eDevices.Vitocal
    ),

    # DID 475-478: MixerCircuitThreeWayValvePositionPercent
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Position.MixerOneCircuitThreeWayValvePositionPercent],
        device_class=SensorDeviceClass.POWER_FACTOR,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        key="mixer_one_circuit_three_way_valve_position_percent",
        translation_key="mixer_one_circuit_three_way_valve_position_percent",
        icon="mdi:valve",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Position.MixerTwoCircuitThreeWayValvePositionPercent],
        device_class=SensorDeviceClass.POWER_FACTOR,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        key="mixer_two_circuit_three_way_valve_position_percent",
        translation_key="mixer_two_circuit_three_way_valve_position_percent",
        circuit=2,
        icon="mdi:valve",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Position.MixerThreeCircuitThreeWayValvePositionPercent],
        device_class=SensorDeviceClass.POWER_FACTOR,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        key="mixer_three_circuit_three_way_valve_position_percent",
        translation_key="mixer_three_circuit_three_way_valve_position_percent",
        circuit=3,
        icon="mdi:valve",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_capabilities=[Capability.Circuit3],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Position.MixerFourCircuitThreeWayValvePositionPercent],
        device_class=SensorDeviceClass.POWER_FACTOR,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        key="mixer_four_circuit_three_way_valve_position_percent",
        translation_key="mixer_four_circuit_three_way_valve_position_percent",
        circuit=4,
        icon="mdi:valve",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_capabilities=[Capability.Circuit4],
        required_device=Open3eDevices.Vitocal
    ),

    # DID 543: SmartGridReadyConsolidator
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.SmartGridReadyConsolidator],
        device_class=SensorDeviceClass.ENUM,
        icon="mdi:home-battery-outline",
        key="smart_grid_ready_consolidator",
        translation_key="smart_grid_ready_consolidator",
        data_retriever=lambda data: SMART_GRID_READY_STATUS_MAP.get(
            int(json_loads(data)["OperatingStatus"])
        ),
        options=[mode for mode in SmartGridReadyStatus],
        required_device=Open3eDevices.Vitocal
    ),

    # DID 1101: DomesticHotWaterPumpMinimumMaximumLimit
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Speed.DomesticHotWaterPumpMinimumMaximumLimit],
        device_class=SensorDeviceClass.POWER_FACTOR,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        key="domestic_hot_water_pump_min_speed",
        translation_key="domestic_hot_water_pump_min_speed",
        icon="mdi:pump",
        data_retriever=lambda data: float(json_loads(data)["MinSpeed"]),
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Speed.DomesticHotWaterPumpMinimumMaximumLimit],
        device_class=SensorDeviceClass.POWER_FACTOR,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        key="domestic_hot_water_pump_max_speed",
        translation_key="domestic_hot_water_pump_max_speed",
        icon="mdi:pump",
        data_retriever=lambda data: float(json_loads(data)["MaxSpeed"]),
        required_device=Open3eDevices.Vitocal
    ),

    # DID 1192/1193: FlowTemperatureMinimumMaximumLimit
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.MixerOneCircuitFlowTemperatureMinimumMaximumLimit],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="flow_temperature_circuit1_minimum",
        translation_key="flow_temperature_circuit1_minimum",
        circuit=1,
        icon="mdi:thermometer-chevron-down",
        data_retriever=SensorDataRetriever.MINIMUM,
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.MixerOneCircuitFlowTemperatureMinimumMaximumLimit],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="flow_temperature_circuit1_maximum",
        translation_key="flow_temperature_circuit1_maximum",
        circuit=1,
        icon="mdi:thermometer-chevron-up",
        data_retriever=SensorDataRetriever.MAXIMUM,
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.MixerTwoCircuitFlowTemperatureMinimumMaximumLimit],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="flow_temperature_circuit2_minimum",
        translation_key="flow_temperature_circuit2_minimum",
        circuit=2,
        icon="mdi:thermometer-chevron-down",
        data_retriever=SensorDataRetriever.MINIMUM,
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.MixerTwoCircuitFlowTemperatureMinimumMaximumLimit],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="flow_temperature_circuit2_maximum",
        translation_key="flow_temperature_circuit2_maximum",
        circuit=2,
        icon="mdi:thermometer-chevron-up",
        data_retriever=SensorDataRetriever.MAXIMUM,
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitocal
    ),

    # DID 1643/1644: CurrentTemperatureSetpoint
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.MixerOneCircuitCurrentTemperatureSetpoint],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="mixer_one_circuit_current_temperature_setpoint",
        translation_key="mixer_one_circuit_current_temperature_setpoint",
        circuit=1,
        data_retriever=SensorDataRetriever.RAW,
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.MixerTwoCircuitCurrentTemperatureSetpoint],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="mixer_two_circuit_current_temperature_setpoint",
        translation_key="mixer_two_circuit_current_temperature_setpoint",
        data_retriever=SensorDataRetriever.RAW,
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitocal
    ),

    # DID 2320: DomesticHotWaterStatus
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.DomesticHotWaterStatus],
        device_class=SensorDeviceClass.ENUM,
        options=[status.value for status in DomesticHotWaterStatus],
        icon="mdi:water-boiler",
        key="domestic_hot_water_status",
        translation_key="domestic_hot_water_status",
        data_retriever=get_domestic_hot_water_status,
        required_device=Open3eDevices.Vitocal
    ),

    # DID 2544/2545: EnableElectricalHeaterSmartGrid
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.EnableElectricalHeaterSmartGridMin],
        icon="mdi:water-boiler-auto",
        key="heater_smartgrid_min",
        translation_key="heater_smartgrid_min",
        data_retriever=SensorDataRetriever.RAW,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.EnableElectricalHeaterSmartGridMax],
        icon="mdi:water-boiler-auto",
        key="heater_smartgrid_max",
        translation_key="heater_smartgrid_max",
        data_retriever=SensorDataRetriever.RAW,
        required_device=Open3eDevices.Vitocal
    ),

    # DID 2560: SmartGridFeatureSelection
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.SmartGridFeatureSelection],
        device_class=SensorDeviceClass.ENUM,
        options=[status.value for status in SmartGridFeatureSelection],
        icon="mdi:home-battery-outline",
        key="smart_grid_feature_selection",
        translation_key="smart_grid_feature_selection",
        data_retriever=get_smart_grid_feature_selection,
        required_device=Open3eDevices.Vitocal
    ),

    # DID 2630: CompressorMinMaxSpeedHeating
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.CompressorMinMaxSpeedHeating],
        device_class=SensorDeviceClass.POWER_FACTOR,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        key="compressor_min_speed_heating",
        translation_key="compressor_min_speed_heating",
        icon="mdi:fan-minus",
        data_retriever=lambda data: float(json_loads(data)["Min"]),
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.CompressorMinMaxSpeedHeating],
        device_class=SensorDeviceClass.POWER_FACTOR,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        key="compressor_max_speed_heating",
        translation_key="compressor_max_speed_heating",
        icon="mdi:fan-plus",
        data_retriever=lambda data: float(json_loads(data)["Max"]),
        required_device=Open3eDevices.Vitocal
    ),

    # DID 2634: NoiseReductionMode
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.NoiseReductionMode],
        device_class=SensorDeviceClass.ENUM,
        options=[status.value for status in NoiseReductionMode],
        icon="mdi:volume-off",
        key="noise_reduction_mode",
        translation_key="noise_reduction_mode",
        data_retriever=get_noise_reduction_mode,
        required_device=Open3eDevices.Vitocal
    ),

    # DID 2791-2795: PumpStatus Central / Circuit1-4
    Open3eSensorEntityDescription(
        poll_data_features=[Features.State.CentralHeatingPumpStatus],
        device_class=SensorDeviceClass.POWER_FACTOR,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        key="central_pump_status",
        translation_key="central_pump_status",
        icon="mdi:pump",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.State.MixerOneCircuitPumpStatus],
        device_class=SensorDeviceClass.POWER_FACTOR,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        key="circuit1_pump_status",
        translation_key="circuit1_pump_status",
        icon="mdi:pump",
        data_retriever=lambda data: None if (val := float(json_loads(data)["Actual"])) == 255 else val,
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.State.MixerTwoCircuitPumpStatus],
        device_class=SensorDeviceClass.POWER_FACTOR,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        key="circuit2_pump_status",
        translation_key="circuit2_pump_status",
        icon="mdi:pump",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.State.MixerThreeCircuitPumpStatus],
        device_class=SensorDeviceClass.POWER_FACTOR,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        key="circuit3_pump_status",
        translation_key="circuit3_pump_status",
        icon="mdi:pump",
        data_retriever=lambda data: None if (val := float(json_loads(data)["Actual"])) == 255 else val,
        required_capabilities=[Capability.Circuit3],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.State.MixerFourCircuitPumpStatus],
        device_class=SensorDeviceClass.POWER_FACTOR,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        key="circuit4_pump_status",
        translation_key="circuit4_pump_status",
        icon="mdi:pump",
        data_retriever=lambda data: None if (val := float(json_loads(data)["Actual"])) == 255 else val,
        required_capabilities=[Capability.Circuit4],
        required_device=Open3eDevices.Vitocal
    ),

    # DID 2806: RefrigerationCircuitOperationMode
    Open3eSensorEntityDescription(
        poll_data_features=[Features.State.RefrigerationCircuitOperationMode],
        device_class=SensorDeviceClass.ENUM,
        icon="mdi:heat-pump",
        key="refrigeration_circuit_mode",
        translation_key="refrigeration_circuit_mode",
        data_retriever=get_refrigeration_circuit_mode,
        options=[mode for mode in RefrigerationCircuitOperationMode],
        required_device=Open3eDevices.Vitocal
    ),

    # DID 2855/2856: MixerOne/TwoCircuitFrostProtectionConfiguration
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.MixerOneCircuitFrostProtectionConfiguration],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:snowflake-melt",
        key="circuit1_frost_protection_config",
        translation_key="circuit1_frost_protection_config",
        data_retriever=lambda data: float(json_loads(data)["Temperature"]),
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.MixerTwoCircuitFrostProtectionConfiguration],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:snowflake-melt",
        key="circuit2_frost_protection_config",
        translation_key="circuit2_frost_protection_config",
        data_retriever=lambda data: float(json_loads(data)["Temperature"]),
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.CentralHeatingOneCircuitName],
        entity_category=EntityCategory.DIAGNOSTIC,
        key="central_heating_one_circuit_name",
        translation_key="central_heating_one_circuit_name",
        entity_registry_enabled_default=False,
        data_retriever=SensorDataRetriever.RAWSTR,
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.CentralHeatingTwoCircuitName],
        entity_category=EntityCategory.DIAGNOSTIC,
        key="central_heating_two_circuit_name",
        translation_key="central_heating_two_circuit_name",
        entity_registry_enabled_default=False,
        data_retriever=SensorDataRetriever.RAWSTR,
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.CentralHeatingThreeCircuitName],
        entity_category=EntityCategory.DIAGNOSTIC,
        key="central_heating_three_circuit_name",
        translation_key="central_heating_three_circuit_name",
        entity_registry_enabled_default=False,
        data_retriever=SensorDataRetriever.RAWSTR,
        required_capabilities=[Capability.Circuit3],
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.CentralHeatingFourCircuitName],
        entity_category=EntityCategory.DIAGNOSTIC,
        key="central_heating_four_circuit_name",
        translation_key="central_heating_four_circuit_name",
        entity_registry_enabled_default=False,
        data_retriever=SensorDataRetriever.RAWSTR,
        required_capabilities=[Capability.Circuit4],
        required_device=Open3eDevices.Vitocal
    ),

    # DID 3170: DomesticHotWaterTankAnodeSensor
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.DomesticHotWaterTankAnode],
        device_class=SensorDeviceClass.CURRENT,
        icon="mdi:flash",
        key="dhw_tank_anode_current",
        translation_key="dhw_tank_anode_current",
        native_unit_of_measurement=UnitOfElectricCurrent.MILLIAMPERE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_registry_enabled_default=False,
        data_retriever=SensorDataRetriever.complex_field("Actual"),
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.DomesticHotWaterTankAnode],
        device_class=SensorDeviceClass.CURRENT,
        icon="mdi:flash",
        key="dhw_tank_anode_current_average",
        translation_key="dhw_tank_anode_current_average",
        native_unit_of_measurement=UnitOfElectricCurrent.MILLIAMPERE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_registry_enabled_default=False,
        data_retriever=SensorDataRetriever.complex_field("Average"),
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.DomesticHotWaterTankAnode],
        device_class=SensorDeviceClass.CURRENT,
        icon="mdi:flash",
        key="dhw_tank_anode_current_minimum",
        translation_key="dhw_tank_anode_current_minimum",
        native_unit_of_measurement=UnitOfElectricCurrent.MILLIAMPERE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        data_retriever=SensorDataRetriever.complex_field("Min"),
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.DomesticHotWaterTankAnode],
        device_class=SensorDeviceClass.CURRENT,
        icon="mdi:flash",
        key="dhw_tank_anode_current_maximum",
        translation_key="dhw_tank_anode_current_maximum",
        native_unit_of_measurement=UnitOfElectricCurrent.MILLIAMPERE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        data_retriever=SensorDataRetriever.complex_field("Max"),
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Misc.DomesticHotWaterTankAnode],
        device_class=SensorDeviceClass.ENUM,
        options=[status.value for status in SensorStatus],
        icon="mdi:shield-check-outline",
        key="dhw_tank_anode_sensor_status",
        translation_key="dhw_tank_anode_sensor_status",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        data_retriever=get_sensor_status,
        required_device=Open3eDevices.Vitocal
    ),

    # DID 1721: WaterPressureConfiguration
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Pressure.WaterConfiguration],
        device_class=SensorDeviceClass.PRESSURE,
        key="water_pressure_default",
        translation_key="water_pressure_default",
        native_unit_of_measurement=UnitOfPressure.BAR,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        data_retriever=SensorDataRetriever.complex_field("Default Pressure"),
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Pressure.WaterConfiguration],
        device_class=SensorDeviceClass.PRESSURE,
        key="water_pressure_normal_delta",
        translation_key="water_pressure_normal_delta",
        native_unit_of_measurement=UnitOfPressure.BAR,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        data_retriever=SensorDataRetriever.complex_field("Normal Pressure Delta"),
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Pressure.WaterConfiguration],
        device_class=SensorDeviceClass.PRESSURE,
        key="water_pressure_maximum",
        translation_key="water_pressure_maximum",
        native_unit_of_measurement=UnitOfPressure.BAR,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        data_retriever=SensorDataRetriever.complex_field("Maximum Pressure"),
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Pressure.WaterConfiguration],
        device_class=SensorDeviceClass.PRESSURE,
        key="water_pressure_error_threshold",
        translation_key="water_pressure_error_threshold",
        native_unit_of_measurement=UnitOfPressure.BAR,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        data_retriever=SensorDataRetriever.complex_field("Error Threshold"),
        required_device=Open3eDevices.Vitocal
    ),

    ##################
    ### VitoCharge ###
    ##################

    Open3eSensorEntityDescription(
        poll_data_features=[Features.State.Battery],
        device_class=SensorDeviceClass.BATTERY,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        key="battery_state_percentage",
        translation_key="battery_state_percentage",
        icon="mdi:home-battery",
        data_retriever=SensorDataRetriever.RAW,
        required_device=Open3eDevices.Vitocharge
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.Battery],
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.WATT_HOUR,
        suggested_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        key="battery_charge_today",
        translation_key="battery_charge_today",
        icon="mdi:battery-arrow-up",
        data_retriever=SensorDataRetriever.BATTERY_CHARGE_TODAY,
        required_device=Open3eDevices.Vitocharge
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.Battery],
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.WATT_HOUR,
        suggested_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        key="battery_charge_week",
        translation_key="battery_charge_week",
        icon="mdi:battery-arrow-up",
        data_retriever=SensorDataRetriever.BATTERY_CHARGE_WEEK,
        required_device=Open3eDevices.Vitocharge
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.Battery],
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.WATT_HOUR,
        suggested_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        key="battery_charge_month",
        translation_key="battery_charge_month",
        icon="mdi:battery-arrow-up",
        data_retriever=SensorDataRetriever.BATTERY_CHARGE_MONTH,
        required_device=Open3eDevices.Vitocharge
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.Battery],
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.WATT_HOUR,
        suggested_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        key="battery_charge_year",
        translation_key="battery_charge_year",
        icon="mdi:battery-arrow-up",
        data_retriever=SensorDataRetriever.BATTERY_CHARGE_YEAR,
        required_device=Open3eDevices.Vitocharge
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.Battery],
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.WATT_HOUR,
        suggested_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        key="battery_charge_total",
        translation_key="battery_charge_total",
        icon="mdi:battery-arrow-up",
        data_retriever=SensorDataRetriever.BATTERY_CHARGE_TOTAL,
        required_device=Open3eDevices.Vitocharge
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.Battery],
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.WATT_HOUR,
        suggested_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        key="battery_discharge_today",
        translation_key="battery_discharge_today",
        icon="mdi:battery-arrow-down",
        data_retriever=SensorDataRetriever.BATTERY_DISCHARGE_TODAY,
        required_device=Open3eDevices.Vitocharge
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.Battery],
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.WATT_HOUR,
        suggested_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        key="battery_discharge_week",
        translation_key="battery_discharge_week",
        icon="mdi:battery-arrow-down",
        data_retriever=SensorDataRetriever.BATTERY_DISCHARGE_WEEK,
        required_device=Open3eDevices.Vitocharge
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.Battery],
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.WATT_HOUR,
        suggested_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        key="battery_discharge_month",
        translation_key="battery_discharge_month",
        icon="mdi:battery-arrow-down",
        data_retriever=SensorDataRetriever.BATTERY_DISCHARGE_MONTH,
        required_device=Open3eDevices.Vitocharge
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.Battery],
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.WATT_HOUR,
        suggested_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        key="battery_discharge_year",
        translation_key="battery_discharge_year",
        icon="mdi:battery-arrow-down",
        data_retriever=SensorDataRetriever.BATTERY_DISCHARGE_YEAR,
        required_device=Open3eDevices.Vitocharge
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.Battery],
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.WATT_HOUR,
        suggested_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        key="battery_discharge_total",
        translation_key="battery_discharge_total",
        icon="mdi:battery-arrow-down",
        data_retriever=SensorDataRetriever.BATTERY_DISCHARGE_TOTAL,
        required_device=Open3eDevices.Vitocharge
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Power.Grid],
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        key="grid_power_current",
        translation_key="grid_power_current",
        data_retriever=SensorDataRetriever.ACTIVE_POWER,
        required_device=Open3eDevices.Vitocharge
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Power.Battery],
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        key="battery_power_current",
        translation_key="battery_power_current",
        icon="mdi:battery-clock",
        data_retriever=SensorDataRetriever.RAW,
        required_device=Open3eDevices.Vitocharge
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Power.PV],
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        key="pv_power_current",
        translation_key="pv_power_current",
        icon="mdi:solar-power",
        data_retriever=SensorDataRetriever.PV_POWER_CUMULATED,
        required_device=Open3eDevices.Vitocharge
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Power.PV],
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        key="pv_power_string_1_current",
        translation_key="pv_power_string_1_current",
        icon="mdi:solar-power",
        data_retriever=SensorDataRetriever.PV_POWER_STRING_1,
        required_device=Open3eDevices.Vitocharge
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Power.PV],
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        key="pv_power_string_2_current",
        translation_key="pv_power_string_2_current",
        icon="mdi:solar-power",
        data_retriever=SensorDataRetriever.PV_POWER_STRING_2,
        required_device=Open3eDevices.Vitocharge
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Power.PV],
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        key="pv_power_string_3_current",
        translation_key="pv_power_string_3_current",
        icon="mdi:solar-power",
        data_retriever=SensorDataRetriever.PV_POWER_STRING_3,
        required_device=Open3eDevices.Vitocharge
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.PV],
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.WATT_HOUR,
        suggested_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        key="pv_energy_production_today",
        translation_key="pv_energy_production_today",
        icon="mdi:solar-power-variant",
        data_retriever=SensorDataRetriever.PV_ENERGY_PRODUCTION_TODAY,
        required_device=Open3eDevices.Vitocharge
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.PV],
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.WATT_HOUR,
        suggested_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        key="pv_energy_production_week",
        translation_key="pv_energy_production_week",
        icon="mdi:solar-power-variant",
        data_retriever=SensorDataRetriever.PV_ENERGY_PRODUCTION_WEEK,
        required_device=Open3eDevices.Vitocharge
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.PV],
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.WATT_HOUR,
        suggested_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        key="pv_energy_production_month",
        translation_key="pv_energy_production_month",
        icon="mdi:solar-power-variant",
        data_retriever=SensorDataRetriever.PV_ENERGY_PRODUCTION_MONTH,
        required_device=Open3eDevices.Vitocharge
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.PV],
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.WATT_HOUR,
        suggested_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        key="pv_energy_production_year",
        translation_key="pv_energy_production_year",
        icon="mdi:solar-power-variant",
        data_retriever=SensorDataRetriever.PV_ENERGY_PRODUCTION_YEAR,
        required_device=Open3eDevices.Vitocharge
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.PV],
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.WATT_HOUR,
        suggested_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        key="pv_energy_production_total",
        translation_key="pv_energy_production_total",
        icon="mdi:solar-power-variant",
        data_retriever=SensorDataRetriever.PV_ENERGY_PRODUCTION_TOTAL,
        required_device=Open3eDevices.Vitocharge
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.Grid],
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        key="grid_feed_in_energy",
        translation_key="grid_feed_in_energy",
        data_retriever=SensorDataRetriever.GRID_FEED_IN_ENERGY,
        required_device=Open3eDevices.Vitocharge
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.Grid],
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        key="grid_supplied_energy",
        translation_key="grid_supplied_energy",
        data_retriever=SensorDataRetriever.GRID_SUPPLIED_ENERGY,
        required_device=Open3eDevices.Vitocharge
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.InverterAmbient],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        key="inverter_ambient_temperature",
        translation_key="inverter_ambient_temperature",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitocharge
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.Battery],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        key="battery_temperature",
        translation_key="battery_temperature",
        icon="mdi:thermometer-lines",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitocharge
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.PVStringVoltage],
        device_class=SensorDeviceClass.VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:solar-panel",
        key="pv_voltage_string_1",
        translation_key="pv_voltage_string_1",
        data_retriever=SensorDataRetriever.PV_VOLTAGE_STRING_3,  # Its swapped on purpose because of pv_power
        required_device=Open3eDevices.Vitocharge
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.PVStringVoltage],
        device_class=SensorDeviceClass.VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:solar-panel",
        key="pv_voltage_string_2",
        translation_key="pv_voltage_string_2",
        data_retriever=SensorDataRetriever.PV_VOLTAGE_STRING_2,
        required_device=Open3eDevices.Vitocharge
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.PVStringVoltage],
        device_class=SensorDeviceClass.VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:solar-panel",
        key="pv_voltage_string_3",
        translation_key="pv_voltage_string_3",
        data_retriever=SensorDataRetriever.PV_VOLTAGE_STRING_1,  # Its swapped on purpose because of pv_power
        required_device=Open3eDevices.Vitocharge
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.State.BatteryStateOfEnergy],
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.WATT_HOUR,
        suggested_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:battery",
        key="battery_state_of_energy",
        translation_key="battery_state_of_energy",
        data_retriever=SensorDataRetriever.STATE_OF_ENERGY,
        required_device=Open3eDevices.Vitocharge
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Power.BatteryCurrent],
        device_class=SensorDeviceClass.CURRENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:battery-charging",
        key="battery_current",
        translation_key="battery_current",
        data_retriever=SensorDataRetriever.CURRENT,
        required_device=Open3eDevices.Vitocharge
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Power.BatteryVoltage],
        device_class=SensorDeviceClass.VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:battery-charging",
        key="battery_voltage",
        translation_key="battery_voltage",
        data_retriever=SensorDataRetriever.RAW,
        required_device=Open3eDevices.Vitocharge
    ),
    ###############
    ### VitoAir ###
    ###############

    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.OutdoorAir],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="outdoor_air_temperature",
        translation_key="outdoor_air_temperature",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitoair
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.SupplyAir],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="supply_air_temperature",
        translation_key="supply_air_temperature",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitoair
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.ExtractAir],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="extract_air_temperature",
        translation_key="extract_air_temperature",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitoair
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.ExhaustAir],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="exhaust_air_temperature",
        translation_key="exhaust_air_temperature",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitoair
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Humidity.Outdoor],
        device_class=SensorDeviceClass.HUMIDITY,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        key="outdoor_air_humidity",
        translation_key="outdoor_air_humidity",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitoair
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Humidity.SupplyAir],
        device_class=SensorDeviceClass.HUMIDITY,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        key="supply_air_humidity",
        translation_key="supply_air_humidity",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitoair
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Humidity.ExtractAir],
        device_class=SensorDeviceClass.HUMIDITY,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        key="extract_air_humidity",
        translation_key="extract_air_humidity",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitoair
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Humidity.ExhaustAir],
        device_class=SensorDeviceClass.HUMIDITY,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        key="exhaust_air_humidity",
        translation_key="exhaust_air_humidity",
        data_retriever=SensorDataRetriever.ACTUAL,
        required_device=Open3eDevices.Vitoair
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Speed.SupplyAirFan],
        native_unit_of_measurement="rpm",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:fan",
        key="supply_air_fan_speed",
        translation_key="supply_air_fan_speed",
        data_retriever=lambda data: float(json_loads(data)["Actual"]) * 10,
        required_device=Open3eDevices.Vitoair
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Speed.ExhaustAirFan],
        native_unit_of_measurement="rpm",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:fan",
        key="exhaust_air_fan_speed",
        translation_key="exhaust_air_fan_speed",
        data_retriever=lambda data: float(json_loads(data)["Actual"]) * 10,
        required_device=Open3eDevices.Vitoair
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Volume.Ventilation],
        device_class=SensorDeviceClass.VOLUME_FLOW_RATE,
        native_unit_of_measurement=UnitOfVolumeFlowRate.CUBIC_METERS_PER_HOUR,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:fan",
        key="ventilation_supply_air_volume",
        translation_key="ventilation_supply_air_volume",
        data_retriever=SensorDataRetriever.TARGET_FLOW,
        required_device=Open3eDevices.Vitoair
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Volume.Ventilation],
        device_class=SensorDeviceClass.VOLUME_FLOW_RATE,
        native_unit_of_measurement=UnitOfVolumeFlowRate.CUBIC_METERS_PER_HOUR,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:fan",
        key="ventilation_exhaust_air_volume",
        translation_key="ventilation_exhaust_air_volume",
        data_retriever=get_exhaust_air_volume_flow,
        required_device=Open3eDevices.Vitoair
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.State.VentilationLevel],
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:fan",
        key="ventilation_level",
        translation_key="ventilation_level",
        data_retriever=lambda data: float(
            (payload := json_loads(data)).get("Actual", payload.get("Acutual", 0))
        ),
        # Acutual intended, typo on Open3e for VentilationLevel (533)
        required_device=Open3eDevices.Vitoair
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.State.BypassAvailableModes],
        entity_category=EntityCategory.DIAGNOSTIC,
        key="ventilation_bypass_available_modes",
        translation_key="ventilation_bypass_available_modes",
        icon="mdi:cog-outline",
        data_retriever=SensorDataRetriever.RAW,
        required_device=Open3eDevices.Vitoair
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.State.VentilationBypassPosition],
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        key="ventilation_bypass_position",
        translation_key="ventilation_bypass_position",
        icon="mdi:valve",
        data_retriever=get_ventilation_bypass_position,
        required_device=Open3eDevices.Vitoair
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.State.VentilationBypassFlapAvailableCount],
        entity_category=EntityCategory.DIAGNOSTIC,
        state_class=SensorStateClass.MEASUREMENT,
        key="ventilation_bypass_flap_available_count",
        translation_key="ventilation_bypass_flap_available_count",
        icon="mdi:counter",
        data_retriever=lambda value: int(value),
        required_device=Open3eDevices.Vitoair
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.State.BypassOperationLevel],
        device_class=SensorDeviceClass.ENUM,
        icon="mdi:cog-transfer",
        key="ventilation_bypass_operation_level",
        translation_key="ventilation_bypass_operation_level",
        data_retriever=get_ventilation_bypass_operation_level,
        options=[level for level in VentilationBypassOperationLevel],
        required_device=Open3eDevices.Vitoair,
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.State.VentilationBypassDynamicVentilationLevel],
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:fan",
        suggested_display_precision=0,
        key="ventilation_bypass_dynamic_level",
        translation_key="ventilation_bypass_dynamic_level",
        data_retriever=get_first_byte_value,
        required_device=Open3eDevices.Vitoair
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.EnergyOwnConsumption],
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        key="energy_own_consumption_today",
        translation_key="energy_own_consumption_today",
        data_retriever=SensorDataRetriever.TODAY,
        required_device=Open3eDevices.Vitoair
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.EnergyOwnConsumption],
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        key="energy_own_consumption_current_month",
        translation_key="energy_own_consumption_current_month",
        data_retriever=SensorDataRetriever.CURRENT_MONTH,
        required_device=Open3eDevices.Vitoair
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.EnergyOwnConsumption],
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        key="energy_own_consumption_current_year",
        translation_key="energy_own_consumption_current_year",
        data_retriever=SensorDataRetriever.CURRENT_YEAR,
        required_device=Open3eDevices.Vitoair
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.EnergyOwnConsumption],
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        key="energy_own_consumption_past_year",
        translation_key="energy_own_consumption_past_year",
        data_retriever=SensorDataRetriever.PAST_YEAR,
        entity_registry_enabled_default=False,
        required_device=Open3eDevices.Vitoair
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.EnergyRecoveredCrossHeatExchanger],
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        icon="mdi:heat-wave",
        key="energy_recovered_today",
        translation_key="energy_recovered_today",
        data_retriever=SensorDataRetriever.complex_field("Today"),
        required_device=Open3eDevices.Vitoair
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.EnergyRecoveredCrossHeatExchanger],
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        icon="mdi:heat-wave",
        key="energy_recovered_current_month",
        translation_key="energy_recovered_current_month",
        data_retriever=SensorDataRetriever.complex_field("CurrentMonth"),
        required_device=Open3eDevices.Vitoair
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.EnergyRecoveredCrossHeatExchanger],
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        icon="mdi:heat-wave",
        key="energy_recovered_current_year",
        translation_key="energy_recovered_current_year",
        data_retriever=SensorDataRetriever.complex_field("CurrentYear"),
        required_device=Open3eDevices.Vitoair
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Energy.EnergyRecoveredCrossHeatExchanger],
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        icon="mdi:heat-wave",
        key="energy_recovered_past_year",
        translation_key="energy_recovered_past_year",
        data_retriever=SensorDataRetriever.complex_field("PastYear"),
        entity_registry_enabled_default=False,
        required_device=Open3eDevices.Vitoair
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.MinimumVentilationSupplyAir],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="minimum_supply_air_temperature_dynamic",
        translation_key="minimum_supply_air_temperature_dynamic",
        data_retriever=lambda data: float(json_loads(data)["Sensor1"]),
        required_device=Open3eDevices.Vitoair
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Temperature.MinimumVentilationSupplyAir],
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        key="minimum_supply_air_temperature_noise_reduced",
        translation_key="minimum_supply_air_temperature_noise_reduced",
        data_retriever=lambda data: float(json_loads(data)["Sensor2"]),
        required_device=Open3eDevices.Vitoair
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Time.FilterRuntime],
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.HOURS,
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:air-filter",
        key="filter_runtime",
        translation_key="filter_runtime",
        data_retriever=lambda data: int(json_loads(data)["Actual"]),
        required_device=Open3eDevices.Vitoair
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.Time.FilterRuntime],
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.HOURS,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:air-filter",
        key="filter_runtime_remaining",
        translation_key="filter_runtime_remaining",
        data_retriever=lambda data: int(json_loads(data)["Remaining"]),
        required_device=Open3eDevices.Vitoair
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.State.FilterPercentageBlocked],
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        icon="mdi:air-filter",
        key="filter_condition",
        translation_key="filter_condition",
        data_retriever=get_first_byte_value,
        required_device=Open3eDevices.Vitoair
    ),
    Open3eSensorEntityDescription(
        poll_data_features=[Features.State.CurrentVentilationHeatRecovery],
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        icon="mdi:heat-wave",
        key="current_ventilation_heat_recovery",
        translation_key="current_ventilation_heat_recovery",
        data_retriever=SensorDataRetriever.RAW,
        required_device=Open3eDevices.Vitoair
    ),
)

## Sensors which are derived by calculation
DERIVED_SENSORS: tuple[Open3eDerivedSensorEntityDescription, ...] = (

    ################
    ### VITODENS ###
    ################

    ######### ENERGY-SENSORS #########
    Open3eDerivedSensorEntityDescription(
        poll_data_features=[
            Features.Energy.EnergyConsumptionCentralHeating,
            Features.Energy.EnergyConsumptionDomesticHotWater
        ],
        device_class=SensorDeviceClass.ENERGY,
        key="energy_consumption_central_total_today",
        translation_key="energy_consumption_central_total_today",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        data_retrievers=[SensorDataRetriever.TODAY] * 2,
        compute_value=lambda heating, hotwater: heating + hotwater,
        required_device=Open3eDevices.Vitodens
    ),
    Open3eDerivedSensorEntityDescription(
        poll_data_features=[
            Features.Energy.GeneratedCentralHeatingOutput,
            Features.Energy.GeneratedDomesticHotWaterOutput
        ],
        device_class=SensorDeviceClass.ENERGY,
        key="generated_heating_water_output_total_today",
        translation_key="generated_heating_water_output_total_today",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        data_retrievers=[SensorDataRetriever.TODAY] * 2,
        compute_value=lambda heating, hotwater: heating + hotwater,
        required_device=Open3eDevices.Vitodens
    ),

    ######### VOLUME-SENSORS #########
    Open3eDerivedSensorEntityDescription(
        poll_data_features=[Features.Volume.GasConsumptionCentralHeating,
                            Features.Volume.GasConsumptionDomesticHotWater],
        device_class=SensorDeviceClass.VOLUME,
        native_unit_of_measurement=UnitOfVolume.CUBIC_METERS,
        icon="mdi:meter-gas",
        state_class=SensorStateClass.TOTAL_INCREASING,
        key="gas_consumption_total_today",
        translation_key="gas_consumption_total_today",
        data_retrievers=[SensorDataRetriever.TODAY] * 2,
        compute_value=lambda heating, dhw: heating + dhw,
        required_device=Open3eDevices.Vitodens
    ),

    ###############
    ### VITOCAL ###
    ###############

    Open3eDerivedSensorEntityDescription(
        poll_data_features=[Features.Energy.CentralHeating, Features.Energy.Cooling, Features.Energy.DomesticHotWater],
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        key="energy_consumption_total_today",
        translation_key="energy_consumption_total_today",
        data_retrievers=[SensorDataRetriever.TODAY] * 3,
        compute_value=lambda heating, cooling, dhw: heating + cooling + dhw,
        required_device=Open3eDevices.Vitocal
    ),
    Open3eDerivedSensorEntityDescription(
        poll_data_features=[Features.Power.ThermalCapacitySystem, Features.Power.System],
        native_unit_of_measurement="COP",
        state_class=SensorStateClass.MEASUREMENT,
        key="cop_currently",
        translation_key="cop_currently",
        icon="mdi:leaf",
        data_retrievers=[SensorDataRetriever.RAW] * 2,
        compute_value=lambda thermal, electric: SensorDataDeriver.calculate_cop(
            thermals=(thermal,),
            electrics=(electric,)
        ),
        required_device=Open3eDevices.Vitocal
    ),
    Open3eDerivedSensorEntityDescription(
        poll_data_features=[Features.Energy.HeatingOutput, Features.Energy.CentralHeating],
        native_unit_of_measurement="COP",
        state_class=SensorStateClass.MEASUREMENT,
        key="cop_heating_today",
        translation_key="cop_heating_today",
        icon="mdi:leaf",
        data_retrievers=[SensorDataRetriever.TODAY] * 2,
        compute_value=lambda thermal, electric: SensorDataDeriver.calculate_cop(
            thermals=(thermal,),
            electrics=(electric,)
        ),
        required_device=Open3eDevices.Vitocal
    ),
    Open3eDerivedSensorEntityDescription(
        poll_data_features=[Features.Energy.CoolingOutput, Features.Energy.Cooling],
        native_unit_of_measurement="COP",
        state_class=SensorStateClass.MEASUREMENT,
        key="cop_cooling_today",
        translation_key="cop_cooling_today",
        icon="mdi:leaf",
        data_retrievers=[SensorDataRetriever.TODAY] * 2,
        compute_value=lambda thermal, electric: SensorDataDeriver.calculate_cop(
            thermals=(thermal,),
            electrics=(electric,)
        ),
        required_device=Open3eDevices.Vitocal
    ),
    Open3eDerivedSensorEntityDescription(
        poll_data_features=[Features.Energy.WarmWaterOutput, Features.Energy.DomesticHotWater],
        native_unit_of_measurement="COP",
        state_class=SensorStateClass.MEASUREMENT,
        key="cop_dhw_today",
        translation_key="cop_dhw_today",
        icon="mdi:leaf",
        data_retrievers=[SensorDataRetriever.TODAY] * 2,
        compute_value=lambda thermal, electric: SensorDataDeriver.calculate_cop(
            thermals=(thermal,),
            electrics=(electric,)
        ),
        required_device=Open3eDevices.Vitocal
    ),
    Open3eDerivedSensorEntityDescription(
        poll_data_features=[
            Features.Energy.HeatingOutput,
            Features.Energy.CoolingOutput,
            Features.Energy.WarmWaterOutput,
            Features.Energy.CentralHeating,
            Features.Energy.Cooling,
            Features.Energy.DomesticHotWater
        ],
        native_unit_of_measurement="COP",
        state_class=SensorStateClass.MEASUREMENT,
        key="cop_total_today",
        translation_key="cop_total_today",
        icon="mdi:leaf",
        data_retrievers=[SensorDataRetriever.TODAY] * 6,
        compute_value=lambda heating_t, cooling_t, dhw_t, heating_e, cooling_e, dhw_e: SensorDataDeriver.calculate_cop(
            thermals=(heating_t, cooling_t, dhw_t),
            electrics=(heating_e, cooling_e, dhw_e)
        ),
        required_device=Open3eDevices.Vitocal
    )
)
