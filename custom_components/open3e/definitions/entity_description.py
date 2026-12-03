from dataclasses import dataclass

from homeassistant.helpers.entity import EntityDescription

from .devices import Device
from .features import Feature
from ..capability.capability import Capability


@dataclass(frozen=True)
class Open3eEntityDescription(EntityDescription):
    """Generic entity description for Open3e devices."""
    domain: str = "generic"
    poll_data_features: list[Feature] | None = None
    """Defines which features should be polled on a regular basis."""
    required_device: Device | None = None
    """Defines which device this requires. Some features can be used for multiple devices such as TargetQuickMode."""
    required_capabilities: list[Capability] | None = None
    """Defines which capabilities this requires. Some devices have optional features, such as multiple circuits on the Vitocal."""
    excluded_capabilities: list[Capability] | None = None
    """Defines capabilities that hide this entity, e.g. the WiFi sensors when the gateway uses LAN."""
    circuit: int | None = None
    """The heating circuit (1-4) the name refers to. Sets the translation placeholders `circuit`, `circuit_lower`,
    `climate_circuit` and `heating_curve`, which carry the circuit's name from the boiler if it has one (Vitodens)."""
