from dataclasses import dataclass, field

from homeassistant.components.sensor import SensorDeviceClass, SensorEntityDescription

from .devices import Open3eDevices
from .entity_description import Open3eEntityDescription
from .features import Feature, Features
from .subfeatures.time_schedule import ScheduleKind, state_options
from ..capability.capability import Capability


@dataclass(frozen=True)
class Open3eScheduleSensorEntityDescription(
    Open3eEntityDescription, SensorEntityDescription
):
    """Weekly time schedule made of one feature per weekday."""
    domain: str = "sensor"
    day_features: list[Feature] = field(default_factory=list)
    """The seven weekday features, Monday first. They are also the polled features."""
    schedule_kind: ScheduleKind = ScheduleKind.Circuit


def _weekdays(prefix: str) -> list[Feature]:
    group = Features.Schedule
    return [
        getattr(group, f"{prefix}{day}")
        for day in ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
    ]


def _schedule(
        key: str,
        prefix: str,
        kind: ScheduleKind,
        capability: Capability | None = None,
        enabled_by_default: bool = True,
        circuit: int | None = None
) -> Open3eScheduleSensorEntityDescription:
    day_features = _weekdays(prefix)
    return Open3eScheduleSensorEntityDescription(
        poll_data_features=day_features,
        day_features=day_features,
        schedule_kind=kind,
        key=key,
        translation_key=key,
        device_class=SensorDeviceClass.ENUM,
        options=state_options(kind),
        entity_registry_enabled_default=enabled_by_default,
        required_device=Open3eDevices.Vitodens,
        required_capabilities=[capability] if capability is not None else None,
        circuit=circuit,
    )


SCHEDULE_SENSORS: tuple[Open3eScheduleSensorEntityDescription, ...] = (
    _schedule("domestic_hot_water_schedule", "DomesticHotWater", ScheduleKind.DomesticHotWater),
    _schedule(
        "domestic_hot_water_circulation_schedule",
        "DomesticHotWaterCirculation",
        ScheduleKind.DomesticHotWater,
        enabled_by_default=False
    ),
    _schedule("circuit_1_schedule", "Circuit1", ScheduleKind.Circuit, Capability.Circuit1, circuit=1),
    _schedule("circuit_2_schedule", "Circuit2", ScheduleKind.Circuit, Capability.Circuit2, circuit=2),
    _schedule("circuit_3_schedule", "Circuit3", ScheduleKind.Circuit, Capability.Circuit3, circuit=3),
    _schedule("circuit_4_schedule", "Circuit4", ScheduleKind.Circuit, Capability.Circuit4, circuit=4),
)
