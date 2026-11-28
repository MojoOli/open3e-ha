from dataclasses import dataclass
from datetime import time
from typing import Callable, Any, Awaitable

from homeassistant.components.time import TimeEntityDescription
from homeassistant.const import EntityCategory

from .devices import Open3eDevices
from .entity_description import Open3eEntityDescription
from .features import Features
from .open3e_data import Open3eDataDevice
from .subfeatures.legionella_protection import get_legionella_protection_start
from .. import Open3eDataUpdateCoordinator


@dataclass(frozen=True)
class Open3eTimeEntityDescription(
    Open3eEntityDescription, TimeEntityDescription
):
    """Default time entity description for open3e."""
    domain: str = "time"
    get_value: Callable[[Any], time | None] = None
    set_value: Callable[[time, Open3eDataDevice, Open3eDataUpdateCoordinator], Awaitable[None]] = None


TIMES: tuple[Open3eTimeEntityDescription, ...] = (

    ################
    ### VITODENS ###
    ################

    Open3eTimeEntityDescription(
        poll_data_features=[Features.Time.LegionellaProtectionStartTime],
        get_value=get_legionella_protection_start,
        set_value=lambda value, device, coordinator: coordinator.async_set_legionella_protection_start(
            feature_id=Features.Time.LegionellaProtectionStartTime.id,
            value=value,
            device=device
        ),
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
        icon="mdi:clock-outline",
        key="legionella_protection_start",
        translation_key="legionella_protection_start",
        required_device=Open3eDevices.Vitodens
    ),
)
