from dataclasses import dataclass
from typing import Awaitable, Any

from collections.abc import Callable
from homeassistant.components.switch import SwitchEntityDescription, SwitchDeviceClass
from homeassistant.const import EntityCategory

from .devices import Open3eDevices
from .entity_description import Open3eEntityDescription
from .features import Features
from .open3e_data import Open3eDataDevice
from .subfeatures.legionella_protection import is_legionella_protection_active
from .subfeatures.noise_reduction_mode import is_noise_reduction_time_program_enabled
from .subfeatures.vitodens_quick_mode import VitodensQuickMode
from ..capability.capability import Capability
from .. import Open3eDataUpdateCoordinator


@dataclass(frozen=True)
class Open3eSwitchEntityDescription(
    Open3eEntityDescription, SwitchEntityDescription
):
    """Default number entity description for open3e."""
    domain: str = "switch"
    is_on_state: Callable[[Any], bool] = None
    turn_on: Callable[[Open3eDataDevice, Open3eDataUpdateCoordinator], Awaitable[None]] = None
    turn_off: Callable[[Open3eDataDevice, Open3eDataUpdateCoordinator], Awaitable[None]] = None


SWITCHES: tuple[Open3eSwitchEntityDescription, ...] = (

    ###############
    ### VITOCAL ###
    ###############

    Open3eSwitchEntityDescription(
        poll_data_features=[Features.State.TargetQuickMode],
        device_class=SwitchDeviceClass.SWITCH,
        icon="mdi:shower-head",
        key="i_want_hot_water",
        translation_key="i_want_hot_water",
        is_on_state=lambda data: data["Required"] == "on",
        turn_on=lambda device, coordinator: coordinator.async_set_hot_water_quickmode(
            feature_id=Features.State.TargetQuickMode.id,
            is_on=True,
            device=device
        ),
        turn_off=lambda device, coordinator: coordinator.async_set_hot_water_quickmode(
            feature_id=Features.State.TargetQuickMode.id,
            is_on=False,
            device=device
        ),
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSwitchEntityDescription(
        poll_data_features=[Features.State.HotWaterCirculationPump],
        device_class=SwitchDeviceClass.SWITCH,
        key="hot_water_circulation_pump",
        translation_key="hot_water_circulation_pump",
        icon="mdi:water-sync",
        is_on_state=lambda data: data["State"] == 1,
        turn_on=lambda device, coordinator: coordinator.async_set_hot_water_circulation_pump(
            feature_id=Features.State.HotWaterCirculationPump.id,
            is_on=True,
            device=device
        ),
        turn_off=lambda device, coordinator: coordinator.async_set_hot_water_circulation_pump(
            feature_id=Features.State.HotWaterCirculationPump.id,
            is_on=False,
            device=device
        ),
        required_device=Open3eDevices.Vitocal
    ),
    Open3eSwitchEntityDescription(
        poll_data_features=[Features.Misc.NoiseReductionSettings],
        device_class=SwitchDeviceClass.SWITCH,
        icon="mdi:volume-off",
        key="noise_reduction_time_program",
        translation_key="noise_reduction_time_program",
        is_on_state=is_noise_reduction_time_program_enabled,
        turn_on=lambda device, coordinator: coordinator.async_set_noise_reduction_time_program(
            feature_id=Features.Misc.NoiseReductionSettings.id,
            is_on=True,
            device=device
        ),
        turn_off=lambda device, coordinator: coordinator.async_set_noise_reduction_time_program(
            feature_id=Features.Misc.NoiseReductionSettings.id,
            is_on=False,
            device=device
        ),
        required_device=Open3eDevices.Vitocal
    ),

    ################
    ### VITODENS ###
    ################

    Open3eSwitchEntityDescription(
        poll_data_features=[Features.State.LegionellaProtectionActivation],
        device_class=SwitchDeviceClass.SWITCH,
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
        icon="mdi:bacteria-outline",
        key="legionella_protection_switch",
        translation_key="legionella_protection_switch",
        is_on_state=is_legionella_protection_active,
        turn_on=lambda device, coordinator: coordinator.async_set_legionella_protection(
            feature_id=Features.State.LegionellaProtectionActivation.id,
            is_on=True,
            device=device
        ),
        turn_off=lambda device, coordinator: coordinator.async_set_legionella_protection(
            feature_id=Features.State.LegionellaProtectionActivation.id,
            is_on=False,
            device=device
        ),
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSwitchEntityDescription(
        poll_data_features=[Features.State.CurrentQuickMode],
        device_class=SwitchDeviceClass.SWITCH,
        icon="mdi:shower-head",
        key="one_off_domestic_hot_water_heating",
        translation_key="one_off_domestic_hot_water_heating",
        is_on_state=VitodensQuickMode.DomesticHotWater.is_active,
        turn_on=lambda device, coordinator: coordinator.async_set_vitodens_quick_mode(
            refresh_feature_id=Features.State.CurrentQuickMode.id,
            set_feature_id=Features.State.TargetQuickMode.id,
            mode=VitodensQuickMode.DomesticHotWater,
            is_on=True,
            device=device
        ),
        turn_off=lambda device, coordinator: coordinator.async_set_vitodens_quick_mode(
            refresh_feature_id=Features.State.CurrentQuickMode.id,
            set_feature_id=Features.State.TargetQuickMode.id,
            mode=VitodensQuickMode.DomesticHotWater,
            is_on=False,
            device=device
        ),
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSwitchEntityDescription(
        poll_data_features=[Features.State.MixerOneCircuitCurrentQuickMode],
        device_class=SwitchDeviceClass.SWITCH,
        icon="mdi:heart",
        key="mixer_one_circuit_extended_heating",
        translation_key="mixer_one_circuit_extended_heating",
        circuit=1,
        is_on_state=VitodensQuickMode.ExtendedHeating.is_active,
        turn_on=lambda device, coordinator: coordinator.async_set_vitodens_quick_mode(
            refresh_feature_id=Features.State.MixerOneCircuitCurrentQuickMode.id,
            set_feature_id=Features.State.MixerOneCircuitTargetQuickMode.id,
            mode=VitodensQuickMode.ExtendedHeating,
            is_on=True,
            device=device
        ),
        turn_off=lambda device, coordinator: coordinator.async_set_vitodens_quick_mode(
            refresh_feature_id=Features.State.MixerOneCircuitCurrentQuickMode.id,
            set_feature_id=Features.State.MixerOneCircuitTargetQuickMode.id,
            mode=VitodensQuickMode.ExtendedHeating,
            is_on=False,
            device=device
        ),
        required_capabilities=[Capability.Circuit1],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSwitchEntityDescription(
        poll_data_features=[Features.State.MixerTwoCircuitCurrentQuickMode],
        device_class=SwitchDeviceClass.SWITCH,
        icon="mdi:heart",
        key="mixer_two_circuit_extended_heating",
        translation_key="mixer_two_circuit_extended_heating",
        circuit=2,
        is_on_state=VitodensQuickMode.ExtendedHeating.is_active,
        turn_on=lambda device, coordinator: coordinator.async_set_vitodens_quick_mode(
            refresh_feature_id=Features.State.MixerTwoCircuitCurrentQuickMode.id,
            set_feature_id=Features.State.MixerTwoCircuitTargetQuickMode.id,
            mode=VitodensQuickMode.ExtendedHeating,
            is_on=True,
            device=device
        ),
        turn_off=lambda device, coordinator: coordinator.async_set_vitodens_quick_mode(
            refresh_feature_id=Features.State.MixerTwoCircuitCurrentQuickMode.id,
            set_feature_id=Features.State.MixerTwoCircuitTargetQuickMode.id,
            mode=VitodensQuickMode.ExtendedHeating,
            is_on=False,
            device=device
        ),
        required_capabilities=[Capability.Circuit2],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSwitchEntityDescription(
        poll_data_features=[Features.State.MixerThreeCircuitCurrentQuickMode],
        device_class=SwitchDeviceClass.SWITCH,
        icon="mdi:heart",
        key="mixer_three_circuit_extended_heating",
        translation_key="mixer_three_circuit_extended_heating",
        circuit=3,
        is_on_state=VitodensQuickMode.ExtendedHeating.is_active,
        turn_on=lambda device, coordinator: coordinator.async_set_vitodens_quick_mode(
            refresh_feature_id=Features.State.MixerThreeCircuitCurrentQuickMode.id,
            set_feature_id=Features.State.MixerThreeCircuitTargetQuickMode.id,
            mode=VitodensQuickMode.ExtendedHeating,
            is_on=True,
            device=device
        ),
        turn_off=lambda device, coordinator: coordinator.async_set_vitodens_quick_mode(
            refresh_feature_id=Features.State.MixerThreeCircuitCurrentQuickMode.id,
            set_feature_id=Features.State.MixerThreeCircuitTargetQuickMode.id,
            mode=VitodensQuickMode.ExtendedHeating,
            is_on=False,
            device=device
        ),
        required_capabilities=[Capability.Circuit3],
        required_device=Open3eDevices.Vitodens
    ),
    Open3eSwitchEntityDescription(
        poll_data_features=[Features.State.MixerFourCircuitCurrentQuickMode],
        device_class=SwitchDeviceClass.SWITCH,
        icon="mdi:heart",
        key="mixer_four_circuit_extended_heating",
        translation_key="mixer_four_circuit_extended_heating",
        circuit=4,
        is_on_state=VitodensQuickMode.ExtendedHeating.is_active,
        turn_on=lambda device, coordinator: coordinator.async_set_vitodens_quick_mode(
            refresh_feature_id=Features.State.MixerFourCircuitCurrentQuickMode.id,
            set_feature_id=Features.State.MixerFourCircuitTargetQuickMode.id,
            mode=VitodensQuickMode.ExtendedHeating,
            is_on=True,
            device=device
        ),
        turn_off=lambda device, coordinator: coordinator.async_set_vitodens_quick_mode(
            refresh_feature_id=Features.State.MixerFourCircuitCurrentQuickMode.id,
            set_feature_id=Features.State.MixerFourCircuitTargetQuickMode.id,
            mode=VitodensQuickMode.ExtendedHeating,
            is_on=False,
            device=device
        ),
        required_capabilities=[Capability.Circuit4],
        required_device=Open3eDevices.Vitodens
    ),
)
