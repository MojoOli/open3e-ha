"""Parser and encoder for the weekly time schedules (DIDs 691-788, ``O3EList(57, ...)``).

Every weekday is a DID of its own and carries up to eight phases:
``{"Count": 2, "Schedules": [{"Start": "05:30", "Stop": "09:00", "Unknown": "0000", "Mode": 3}, ...]}``.
Outside of all phases the schedule's default level applies (reduced for heating circuits, off for the domestic hot
water and its circulation). This module has no Home Assistant dependency besides the JSON helper.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Any, Mapping

from homeassistant.util.json import json_loads

MAX_PHASES = 8
"""Maximum number of phases per day (1 count byte + 8 * 7 bytes = 57 bytes)."""

DEFAULT_UNKNOWN = "0000"

WEEKDAYS: tuple[str, ...] = (
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
)
"""Weekday names in the order of the DIDs (Monday first), matching ``datetime.weekday()``."""

STATE_OTHER = "other"
"""State of the schedule sensor while a phase with a mode that has no label is active."""

_TIME_PATTERN = re.compile(r"^(\d{1,2}):(\d{2})(?::\d{2})?$")


class ScheduleKind(StrEnum):
    Circuit = "circuit"
    DomesticHotWater = "domestic_hot_water"


MODE_LABELS: dict[ScheduleKind, dict[int, str]] = {
    # Upstream enum RoomSetpoints
    ScheduleKind.Circuit: {2: "reduced", 3: "normal", 4: "comfort"},
    ScheduleKind.DomesticHotWater: {3: "on"},
}

DEFAULT_LABELS: dict[ScheduleKind, str] = {
    ScheduleKind.Circuit: "reduced",
    ScheduleKind.DomesticHotWater: "off",
}
"""The level that applies outside of all phases."""


class ScheduleValidationError(ValueError):
    """A schedule that must not be written, with a translation key and placeholders for the message."""

    def __init__(self, translation_key: str, **placeholders: Any) -> None:
        super().__init__(translation_key, placeholders)
        self.translation_key = translation_key
        self.placeholders = {key: str(value) for key, value in placeholders.items()}


@dataclass(frozen=True)
class SchedulePhase:
    start: str
    """Start as ``HH:MM``."""
    stop: str
    """Stop as ``HH:MM``, ``24:00`` for the end of the day."""
    mode: int


@dataclass(frozen=True)
class ScheduleDay:
    phases: tuple[SchedulePhase, ...]
    unknowns: tuple[str, ...]
    """The raw ``Unknown`` field per phase, aligned with ``phases``."""

    def as_attribute(self) -> list[dict[str, Any]]:
        return [{"start": p.start, "stop": p.stop, "mode": p.mode} for p in self.phases]


def minutes_of(value: str, allow_end_of_day: bool = False) -> int | None:
    """Minutes since midnight of ``HH:MM`` (``HH:MM:SS`` is tolerated), None if invalid."""
    if not isinstance(value, str):
        return None
    match = _TIME_PATTERN.match(value.strip())
    if match is None:
        return None
    hour, minute = int(match.group(1)), int(match.group(2))
    if minute > 59:
        return None
    if hour == 24 and minute == 0 and allow_end_of_day:
        return 24 * 60
    if hour > 23:
        return None
    return hour * 60 + minute


def format_minutes(minutes: int) -> str:
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def _lower_keys(value: Mapping[str, Any]) -> dict[str, Any]:
    return {str(key).lower(): item for key, item in value.items()}


def _parse_mode(value: Any) -> int | None:
    if isinstance(value, Mapping):
        value = _lower_keys(value).get("id")
    if isinstance(value, bool):
        return None
    if isinstance(value, str) and value.strip().isdigit():
        value = int(value)
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    if isinstance(value, int) and 0 <= value <= 255:
        return value
    return None


def parse_schedule_day(data: Any) -> ScheduleDay | None:
    """Parse the payload of one weekday DID (JSON string or dict), None on bad input."""
    try:
        value = json_loads(data) if isinstance(data, (str, bytes, bytearray)) else data
        if not isinstance(value, Mapping):
            return None

        entries = None
        for key, item in _lower_keys(value).items():
            if key != "count" and isinstance(item, list):
                entries = item
                break
        if entries is None:
            return None

        phases: list[SchedulePhase] = []
        unknowns: list[str] = []
        for entry in entries:
            if not isinstance(entry, Mapping):
                return None
            fields = _lower_keys(entry)
            start = minutes_of(fields.get("start"))
            stop = minutes_of(fields.get("stop"), allow_end_of_day=True)
            mode = _parse_mode(fields.get("mode"))
            if start is None or stop is None or mode is None:
                return None
            phases.append(SchedulePhase(format_minutes(start), format_minutes(stop), mode))
            unknown = fields.get("unknown")
            unknowns.append(unknown if isinstance(unknown, str) else DEFAULT_UNKNOWN)
        return ScheduleDay(tuple(phases), tuple(unknowns))
    except (TypeError, ValueError, AttributeError):
        return None


def build_schedule_payload(
        kind: ScheduleKind,
        phases: Any,
        current: ScheduleDay | None = None
) -> dict[str, Any]:
    """Validate ``phases`` (a list of ``{start, stop, mode}``) and build the payload to write for one weekday.

    Allowed modes are the labelled ones of ``kind`` and those ``current`` already contains, so a mode without a
    label survives a round trip but no arbitrary byte reaches the device. The phases are sorted by start. A phase
    keeps the ``Unknown`` field of the phase in ``current`` with the same start and stop, other phases get ``0000``.
    Raises ScheduleValidationError.
    """
    if not isinstance(phases, (list, tuple)):
        raise ScheduleValidationError("schedule_invalid_phase")
    if len(phases) > MAX_PHASES:
        raise ScheduleValidationError("schedule_too_many_phases", max_phases=MAX_PHASES)

    allowed_modes = set(MODE_LABELS[kind])
    if current is not None:
        allowed_modes.update(phase.mode for phase in current.phases)

    checked: list[tuple[int, int, int]] = []
    for phase in phases:
        if not isinstance(phase, Mapping) or not {"start", "stop", "mode"} <= phase.keys():
            raise ScheduleValidationError("schedule_invalid_phase")
        start = minutes_of(phase["start"])
        if start is None:
            raise ScheduleValidationError("schedule_invalid_time", value=phase["start"])
        stop = minutes_of(phase["stop"], allow_end_of_day=True)
        if stop is None:
            raise ScheduleValidationError("schedule_invalid_time", value=phase["stop"])
        if start >= stop:
            raise ScheduleValidationError("schedule_invalid_range", start=format_minutes(start),
                                          stop=format_minutes(stop))
        mode = phase["mode"]
        if isinstance(mode, bool) or not isinstance(mode, int) or mode not in allowed_modes:
            raise ScheduleValidationError(
                "schedule_invalid_mode", value=mode, modes=", ".join(str(m) for m in sorted(allowed_modes))
            )
        checked.append((start, stop, mode))

    checked.sort(key=lambda item: item[0])
    for (_, previous_stop, _), (start, _, _) in zip(checked, checked[1:]):
        if start < previous_stop:
            raise ScheduleValidationError("schedule_overlap", start=format_minutes(start),
                                          stop=format_minutes(previous_stop))

    known_unknowns: dict[tuple[str, str], str] = {}
    if current is not None:
        for phase, unknown in zip(current.phases, current.unknowns):
            known_unknowns.setdefault((phase.start, phase.stop), unknown)
    return {
        "Count": len(checked),
        "Schedules": [
            {
                "Start": format_minutes(start),
                "Stop": format_minutes(stop),
                "Unknown": known_unknowns.get((format_minutes(start), format_minutes(stop)), DEFAULT_UNKNOWN),
                "Mode": mode,
            }
            for start, stop, mode in checked
        ],
    }


def mode_label(kind: ScheduleKind, mode: int) -> str:
    """The label of a mode, the number as text for modes without a label."""
    return MODE_LABELS[kind].get(mode, str(mode))


def mode_options(kind: ScheduleKind) -> list[dict[str, Any]]:
    """The modes a card can offer for a schedule kind."""
    return [{"value": value, "label": label} for value, label in MODE_LABELS[kind].items()]


def state_options(kind: ScheduleKind) -> list[str]:
    """All states of the schedule sensor of a kind."""
    return list(dict.fromkeys([DEFAULT_LABELS[kind], *MODE_LABELS[kind].values(), STATE_OTHER]))


def active_mode_label(kind: ScheduleKind, day: ScheduleDay | None, now: datetime) -> str | None:
    """The state at ``now`` (local time) given the phases of that day: a mode label, ``other`` for a mode without a
    label, the default level outside of all phases, None if the day is not known."""
    if day is None:
        return None
    minutes = now.hour * 60 + now.minute
    for phase in day.phases:
        start, stop = minutes_of(phase.start), minutes_of(phase.stop, allow_end_of_day=True)
        if start is not None and stop is not None and start <= minutes < stop:
            return MODE_LABELS[kind].get(phase.mode, STATE_OTHER)
    return DEFAULT_LABELS[kind]
