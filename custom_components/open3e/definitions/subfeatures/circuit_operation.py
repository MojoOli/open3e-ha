from dataclasses import dataclass
from typing import Any

from homeassistant.components.climate import HVACAction
from homeassistant.util.json import json_loads

from .hvac_mode import HvacMode
from .program import Program
from ...const import VIESSMANN_UNAVAILABLE_VALUE, VITODENS_UNAVAILABLE_VALUE


@dataclass(frozen=True)
class CircuitOperation:
    """Operation state of a heating circuit (features 1415 - 1418)."""
    program: Program | None
    """The active program (State)."""
    hvac_mode: HvacMode
    """The requested operating mode (Mode)."""
    hvac_action: HVACAction | None
    """The action derived from the payload alone; None keeps the previous action."""


# Programs of a Vitodens in which the circuit actually heats towards a setpoint
_VITODENS_HEATING_PROGRAMS = (
    Program.Reduced,
    Program.Normal,
    Program.Comfort,
    Program.FixedValue,
    Program.EcoReduced,
    Program.EcoNormal,
    Program.EcoComfort,
)

# Programs of a Vitodens that have a setpoint in feature 424 - 430
VITODENS_TARGET_PROGRAMS = (Program.Reduced, Program.Normal, Program.Comfort)


def _load_payload(data: Any) -> dict | None:
    """Return the payload as dict, or None if it is not a JSON object."""
    try:
        payload = json_loads(data) if isinstance(data, (str, bytes)) else data
    except ValueError:
        return None

    return payload if isinstance(payload, dict) else None


def _enum_id(value: Any) -> int | None:
    """Read the ID of an Open3e enum, as {"ID": n, "Text": ".."} or, in older formats, as plain number."""
    try:
        return int(value.get("ID")) if isinstance(value, dict) else int(value)
    except (TypeError, ValueError):
        return None


def get_vitocal_circuit_operation(data: Any) -> CircuitOperation | None:
    """Parse the operation state of a Vitocal circuit."""
    payload = _load_payload(data)
    if payload is None:
        return None

    state_id = _enum_id(payload.get("State"))
    mode_id = _enum_id(payload.get("Mode"))
    if state_id is None or mode_id is None:
        return None

    hvac_mode = HvacMode.from_api(mode_id)
    match hvac_mode:
        case HvacMode.Off:
            hvac_action = HVACAction.OFF
        case HvacMode.Heating:
            hvac_action = HVACAction.HEATING
        case HvacMode.Cooling:
            hvac_action = HVACAction.COOLING
        case _:
            hvac_action = None

    return CircuitOperation(Program.from_operation_mode(state_id), hvac_mode, hvac_action)


def get_vitodens_circuit_operation(data: Any) -> CircuitOperation | None:
    """Parse the operation state of a Vitodens circuit.

    Only the IDs are evaluated, because the texts differ between Open3e versions
    ("Reduced" and "Heating Reduced" for State 1, "ShutDown" or "not found in OpStates" for unknown IDs).
    A Vitodens has no cooling, so every Mode but Off (0) counts as heating.
    """
    payload = _load_payload(data)
    if payload is None:
        return None

    state_id = _enum_id(payload.get("State"))
    mode_id = _enum_id(payload.get("Mode"))
    if state_id is None or mode_id is None:
        return None

    program = Program.from_vitodens_operation_state(state_id)
    if mode_id == 0:
        return CircuitOperation(program, HvacMode.Off, HVACAction.OFF)

    hvac_action = HVACAction.HEATING if program in _VITODENS_HEATING_PROGRAMS else HVACAction.IDLE
    return CircuitOperation(program, HvacMode.Heating, hvac_action)


def get_actual_temperature(data: Any) -> float | None:
    """Read "Actual" of a temperature sensor payload, None if it is missing or not a number."""
    payload = _load_payload(data)
    if payload is None:
        return None

    try:
        return float(payload["Actual"])
    except (KeyError, TypeError, ValueError):
        return None


def get_vitodens_room_temperature(data: Any) -> float | None:
    """Read "Actual" of a Vitodens room temperature sensor, None if no sensor is fitted.

    Open3e reports this in "Error" (a byte, 0 = ok) or, in other versions, in "SensorStatus" (enum, ID 0 = no_error).
    """
    payload = _load_payload(data)
    if payload is None:
        return None

    if "Error" in payload:
        try:
            if int(payload["Error"]) != 0:
                return None
        except (TypeError, ValueError):
            return None

    if "SensorStatus" in payload and _enum_id(payload["SensorStatus"]) != 0:
        return None

    return get_actual_temperature(payload)


def is_vitocal_flow_temperature_available(temperature: float) -> bool:
    return temperature > VIESSMANN_UNAVAILABLE_VALUE


def is_vitodens_flow_temperature_available(temperature: float) -> bool:
    return temperature != VITODENS_UNAVAILABLE_VALUE

