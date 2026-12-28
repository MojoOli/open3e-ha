"""MQTT client for communicating with the Open3e server."""

from __future__ import annotations

import asyncio
import logging
from datetime import time
from typing import Callable, Any

from homeassistant.components import mqtt
from homeassistant.components.mqtt import ReceiveMessage
from homeassistant.core import HomeAssistant
from homeassistant.helpers.json import json_dumps
from homeassistant.util.json import json_loads

from custom_components.open3e.definitions.subfeatures.buffer import Buffer
from custom_components.open3e.definitions.subfeatures.bypass_operation_state import BypassOperationState
from custom_components.open3e.definitions.subfeatures.dmw_mode import DmwMode
from custom_components.open3e.definitions.subfeatures.hysteresis import Hysteresis
from custom_components.open3e.definitions.subfeatures.legionella_protection import (
    LegionellaProtectionWeekday,
    legionella_protection_start_to_api,
    legionella_protection_weekday_to_api,
)
from custom_components.open3e.definitions.subfeatures.program import Program
from custom_components.open3e.definitions.subfeatures.smart_grid_temperature_offsets import SmartGridTemperatureOffsets
from custom_components.open3e.definitions.subfeatures.temperature_cooling import TemperatureCooling
from .capability.capability import DEVICE_CAPABILITIES, Capability, CapabilityFeature
from .command_gate import Open3eCommandGate
from .const import MQTT_SYSTEM_TOPIC, MQTT_SYSTEM_PAYLOAD
from .definitions.devices import Open3eDevices
from .definitions.open3e_data import Open3eDataSystemInformation, Open3eDataDeviceFeature, Open3eDataDevice
from .definitions.subfeatures.buffer_mode import BufferMode
from .definitions.subfeatures.circuit_name import CIRCUIT_NAME_FEATURES, parse_circuit_name
from .definitions.subfeatures.dhw_hysteresis import DhwHysteresis
from .definitions.subfeatures.heating_curve import HeatingCurve
from .definitions.subfeatures.hvac_mode import HvacMode
from .definitions.subfeatures.mixer_circuit_property import MixerCircuitProperty
from .definitions.subfeatures.noise_reduction_mode import noise_reduction_time_program_to_api
from .definitions.subfeatures.ventilation_mode import VentilationMode
from .definitions.subfeatures.vitoair_quick_mode import VitoairQuickMode
from .definitions.subfeatures.vitodens_quick_mode import VitodensQuickMode
from .errors import Open3eServerTimeoutError, Open3eError, Open3eServerUnavailableError

_LOGGER = logging.getLogger(__name__)


class Open3eMqttClient:
    """Open3e Mqtt Client."""

    __mqtt_cmd: str
    __mqtt_topic: str
    """Only used to return availability"""
    __command_gate: Open3eCommandGate

    def __init__(
            self,
            mqtt_topic: str,
            mqtt_cmd: str
    ) -> None:
        self.__mqtt_topic = mqtt_topic
        self.__mqtt_cmd = mqtt_cmd
        self.__command_gate = Open3eCommandGate()

    def pause_commands(self) -> None:
        """Stop sending any further commands to the Open3e server.

        Used while Home Assistant is shutting down or the config entry is
        unloaded so an in-flight request cannot wedge the server's UDS stack.
        """
        self.__command_gate.pause()

    async def __async_publish_command(self, hass: HomeAssistant, payload: str) -> bool:
        """Publish a payload to the Open3e command topic through the gate.

        Returns ``True`` if the command was sent, ``False`` if it was dropped
        because the gate is paused.
        """
        return await self.__command_gate.async_send(
            lambda: mqtt.async_publish(hass=hass, topic=self.__mqtt_cmd, payload=payload)
        )

    async def async_check_availability(self, hass: HomeAssistant) -> bool:
        """
        Check if the device is available via its MQTT LWT topic.
        Returns True if online, raises an exception if unavailable or timed out.
        """
        event = asyncio.Event()
        available: bool | None = None
        subscription = None

        def on_availability(msg: ReceiveMessage):
            nonlocal available
            available = msg.payload == "online"
            hass.loop.call_soon_threadsafe(event.set)

        try:
            topic = f"{self.__mqtt_topic}/LWT"
            subscription = await mqtt.async_subscribe(
                hass=hass,
                topic=topic,
                msg_callback=on_availability
            )

            # Wait for an "online" availability message or timeout.
            # A retained LWT payload of "offline" (or any non-"online" value) must
            # not fail the check immediately — Open3e might still publish "online"
            # within the timeout window (e.g. shortly after (re)connecting).
            async with asyncio.timeout(10):
                while not available:
                    event.clear()
                    await event.wait()

            return True

        except asyncio.TimeoutError:
            if available is False:
                raise Open3eServerUnavailableError()
            raise Open3eServerTimeoutError()
        except Exception as exc:
            raise Open3eError(exc)
        finally:
            if subscription is not None:
                subscription()

    async def async_subscribe_to_availability(self, hass: HomeAssistant, callback: Callable[[bool], None]):
        try:
            def on_availability(msg: ReceiveMessage):
                callback(msg.payload == "online")

            return await mqtt.async_subscribe(
                hass=hass,
                topic=f"{self.__mqtt_topic}/LWT",
                msg_callback=on_availability
            )

        except Exception as exception:
            raise Open3eError(exception)

    async def async_get_system_information(self, hass: HomeAssistant) -> Open3eDataSystemInformation:
        """
        Request system information via MQTT and return it.
        """
        event = asyncio.Event()
        system_information: Open3eDataSystemInformation | None = None

        def message_callback(message: ReceiveMessage):
            nonlocal system_information
            system_information = Open3eDataSystemInformation.from_dict(json_loads(message.payload))
            hass.loop.call_soon_threadsafe(event.set)  # Signal that data has been received

        subscription = None
        try:
            _LOGGER.debug("Requesting system information")
            topic = f"{self.__mqtt_topic}/{MQTT_SYSTEM_TOPIC}"
            subscription = await mqtt.async_subscribe(
                hass=hass,
                topic=topic,
                msg_callback=message_callback
            )

            # Ensure subscription is active
            await asyncio.sleep(1)

            await self.__async_publish_command(
                hass=hass,
                payload=MQTT_SYSTEM_PAYLOAD
            )

            await asyncio.wait_for(event.wait(), timeout=10)
            _LOGGER.info("System information successfully received")

            _LOGGER.debug("Setting device capabilities for received system information")
            await self.__set_devices_capabilities(hass=hass, system_information=system_information)

            await self.__read_circuit_names(hass=hass, system_information=system_information)

            return system_information

        except asyncio.TimeoutError:
            raise Open3eServerTimeoutError()
        except Exception as exc:
            raise Open3eError(exc)
        finally:
            if subscription:
                subscription()

    async def async_request_data(self, hass: HomeAssistant, device_features: dict[int, list[int]]):
        try:
            for device in device_features.keys():
                if not device_features[device]:
                    continue
                data = ",".join(map(str, device_features[device]))
                await self.__async_publish_command(
                    hass=hass,
                    payload=f'{{"mode": "read-json", "addr": "{device}", "data":[{data}]}}'
                )

        except Exception as exception:
            raise Open3eError(exception)

    async def async_set_program_temperature(
            self,
            hass: HomeAssistant,
            set_programs_feature_id: int,
            program: Program,
            temperature: float,
            device_id: int
    ):
        try:
            _LOGGER.debug(f"Setting programs of feature ID {set_programs_feature_id}")
            await self.__async_publish_command(
                hass=hass,
                payload=self.__write_json_payload(
                    feature_id=set_programs_feature_id,
                    sub_feature=program.map_to_api_heating(),
                    data=temperature,
                    device_id=device_id
                )
            )
        except Exception as exception:
            raise Open3eError(exception)

    async def async_set_program_temperature_cooling(
            self,
            hass: HomeAssistant,
            set_programs_feature_id: int,
            program: Program,
            temperature: float,
            device_id: int
    ):
        try:
            _LOGGER.debug(f"Setting programs of feature ID {set_programs_feature_id}")
            await self.__async_publish_command(
                hass=hass,
                payload=self.__write_json_payload(
                    feature_id=set_programs_feature_id,
                    sub_feature=program.map_to_api_cooling(),
                    data=temperature,
                    device_id=device_id
                )
            )
        except Exception as exception:
            raise Open3eError(exception)

    async def async_set_hot_water_temperature(
            self,
            hass: HomeAssistant,
            feature_id: int,
            temperature: float,
            device_id: int
    ):
        try:
            _LOGGER.debug(f"Setting hot water temperature of feature ID {feature_id}")
            await self.__async_publish_command(
                hass=hass,
                payload=self.__write_json_payload(
                    feature_id=feature_id,
                    data=temperature,
                    device_id=device_id
                )
            )
        except Exception as exception:
            raise Open3eError(exception)

    async def async_set_hvac_mode(
            self,
            hass: HomeAssistant,
            mode: HvacMode,
            hvac_mode_feature_id: int,
            device_id: int
    ):
        try:
            _LOGGER.debug(f"Setting HVAC mode {mode} of feature ID {hvac_mode_feature_id}")
            await self.__async_publish_command(
                hass=hass,
                payload=self.__write_json_payload(
                    feature_id=hvac_mode_feature_id,
                    data=mode.to_api(),
                    device_id=device_id
                )
            )
        except Exception as exception:
            raise Open3eError(exception)

    async def async_set_hvac_operating_mode(
            self,
            hass: HomeAssistant,
            mode: HvacMode,
            hvac_mode_feature_id: int,
            device_id: int
    ):
        """Write only the "Mode" subfield of a circuit operation state, leaving the active program untouched."""
        try:
            _LOGGER.debug(f"Setting HVAC operating mode {mode} of feature ID {hvac_mode_feature_id}")
            await self.__async_publish_command(
                hass=hass,
                payload=self.__write_json_payload(
                    feature_id=hvac_mode_feature_id,
                    sub_feature="Mode",
                    data=mode.to_mode_api(),
                    device_id=device_id
                )
            )
        except Exception as exception:
            raise Open3eError(exception)

    async def async_set_dmw_mode(self, hass: HomeAssistant, mode: DmwMode, dmw_state_feature_id: int,
                                 dmw_efficiency_mode_feature_id: int | None, device_id: int):
        try:
            _LOGGER.debug(f"Setting DMW mode to {mode}")

            # The operation state (Mode + State, one byte each) is written as raw bytes:
            # since Open3e 0.6.1 "State" is an enum that rejects plain integers, while
            # older versions only accept integers. Raw bytes work with both.
            state_payload = None
            efficiency_payload = None

            match mode:
                case DmwMode.Eco:
                    state_payload = "0101"
                    efficiency_payload = 0
                case DmwMode.Comfort:
                    state_payload = "0101"
                    efficiency_payload = 2
                case DmwMode.Gas:
                    # A device without a selectable efficiency, such as a Vitodens, only switches on
                    state_payload = "0101"
                case DmwMode.Off:
                    state_payload = "0000"

            if state_payload is not None:
                await self.__async_publish_command(
                    hass=hass,
                    payload=self.__write_raw_payload(
                        feature_id=dmw_state_feature_id,
                        data=state_payload,
                        device_id=device_id
                    )
                )

            if efficiency_payload is not None and dmw_efficiency_mode_feature_id is not None:
                await self.__async_publish_command(
                    hass=hass,
                    payload=self.__write_json_payload(
                        feature_id=dmw_efficiency_mode_feature_id,
                        data=efficiency_payload,
                        device_id=device_id
                    )
                )
        except Exception as exception:
            raise Open3eError(exception)

    async def async_set_max_power_electrical_heater(
            self,
            hass: HomeAssistant,
            feature_id: int,
            max_power: float,
            device_id: int
    ):
        try:
            _LOGGER.debug(f"Setting max power of electrical heater of feature ID {feature_id}")
            await self.__async_publish_command(
                hass=hass,
                payload=self.__write_json_payload(
                    feature_id=feature_id,
                    data=max_power,
                    device_id=device_id
                )
            )
        except Exception as exception:
            raise Open3eError(exception)

    async def async_set_smart_grid_temperature_offset(
            self,
            hass: HomeAssistant,
            feature_id: int,
            offset: SmartGridTemperatureOffsets,
            value: float,
            device_id: int
    ):
        try:
            _LOGGER.debug(f"Setting {offset} of feature ID {feature_id}")
            await self.__async_publish_command(
                hass=hass,
                payload=self.__write_json_payload(
                    feature_id=feature_id,
                    data=value,
                    sub_feature=offset,
                    device_id=device_id
                )
            )
        except Exception as exception:
            raise Open3eError(exception)

    async def async_set_temperature_cooling(
            self,
            hass: HomeAssistant,
            feature_id: int,
            value: float,
            device_id: int
    ):
        try:
            _LOGGER.debug(f"Setting {TemperatureCooling.EffectiveSetTemperature} of feature ID {feature_id}")
            await self.__async_publish_command(
                hass=hass,
                payload=self.__write_json_payload(
                    feature_id=feature_id,
                    data=value,
                    sub_feature=TemperatureCooling.EffectiveSetTemperature,
                    device_id=device_id
                )
            )
        except Exception as exception:
            raise Open3eError(exception)

    async def async_set_hysteresis(
            self,
            hass: HomeAssistant,
            feature_id: int,
            hysteresis: Hysteresis,
            value: float,
            device_id: int
    ):
        try:
            _LOGGER.debug(f"Setting {hysteresis} of feature ID {feature_id}")
            await self.__async_publish_command(
                hass=hass,
                payload=self.__write_json_payload(
                    feature_id=feature_id,
                    data=value,
                    sub_feature=hysteresis,
                    device_id=device_id
                )
            )
        except Exception as exception:
            raise Open3eError(exception)

    async def async_set_buffer_temperature(
            self,
            hass: HomeAssistant,
            feature_id: int,
            buffer: Buffer,
            value: float,
            device_id: int
    ):
        try:
            _LOGGER.debug(f"Setting {buffer} temperature of feature ID {feature_id}")
            await self.__async_publish_command(
                hass=hass,
                payload=self.__write_json_payload(
                    feature_id=feature_id,
                    data=value,
                    sub_feature=buffer,
                    device_id=device_id
                )
            )
        except Exception as exception:
            raise Open3eError(exception)

    async def async_set_frost_protection_temperature(
            self,
            hass: HomeAssistant,
            feature_id: int,
            value: float,
            device_id: int
    ):
        try:
            _LOGGER.debug(f"Setting {value} temperature of feature ID {feature_id}")
            await self.__async_publish_command(
                hass=hass,
                payload=self.__write_json_payload(
                    feature_id=feature_id,
                    data=value,
                    sub_feature="Temperature",
                    device_id=device_id
                )
            )
        except Exception as exception:
            raise Open3eError(exception)

    async def async_set_heating_curve(
            self,
            hass: HomeAssistant,
            feature_id: int,
            heating_curve: HeatingCurve,
            value: float,
            device_id: int
    ):
        try:
            _LOGGER.debug(f"Setting {heating_curve} temperature of feature ID {feature_id}")
            await self.__async_publish_command(
                hass=hass,
                payload=self.__write_json_payload(
                    feature_id=feature_id,
                    data=value,
                    sub_feature=heating_curve,
                    device_id=device_id
                )
            )
        except Exception as exception:
            raise Open3eError(exception)

    async def async_set_dhw_hysteresis(
            self,
            hass: HomeAssistant,
            feature_id: int,
            hysteresis: DhwHysteresis,
            value: float,
            device_id: int
    ):
        try:
            _LOGGER.debug(f"Setting {hysteresis} of feature ID {feature_id}")
            await self.__async_publish_command(
                hass=hass,
                payload=self.__write_json_payload(
                    feature_id=feature_id,
                    data=value,
                    sub_feature=hysteresis,
                    device_id=device_id
                )
            )
        except Exception as exception:
            raise Open3eError(exception)

    async def async_set_flow_temperature_offset(
            self,
            hass: HomeAssistant,
            feature_id: int,
            value: float,
            device_id: int
    ):
        try:
            _LOGGER.debug(f"Setting {MixerCircuitProperty.FlowTemperatureOffset} of feature ID {feature_id}")
            await self.__async_publish_command(
                hass=hass,
                payload=self.__write_json_payload(
                    feature_id=feature_id,
                    data=value,
                    sub_feature=MixerCircuitProperty.FlowTemperatureOffset,
                    device_id=device_id
                )
            )
        except Exception as exception:
            raise Open3eError(exception)

    async def async_set_buffer_mode(
            self,
            hass: HomeAssistant,
            feature_id: int,
            mode: BufferMode,
            device_id: int
    ):
        try:
            _LOGGER.debug(f"Setting buffer mode to {mode} of feature ID {feature_id}")
            await self.__async_publish_command(
                hass=hass,
                payload=self.__write_json_payload(
                    feature_id=feature_id,
                    data=mode.map_to_api(),
                    device_id=device_id
                )
            )
        except Exception as exception:
            raise Open3eError(exception)

    async def async_set_hot_water_quickmode(
            self,
            hass: HomeAssistant,
            feature_id: int,
            is_on: bool,
            device_id: int
    ):
        try:
            _LOGGER.debug(f"Setting hot water quickmode to {is_on} of feature ID {feature_id}")
            await self.__async_publish_command(
                hass=hass,
                payload=self.__write_json_payload(
                    feature_id=feature_id,
                    data={"OpMode": 2, "Required": "on" if is_on else "off", "Unknown": "0000"},
                    device_id=device_id
                )
            )
        except Exception as exception:
            raise Open3eError(exception)

    async def async_set_vitodens_quick_mode(
            self,
            hass: HomeAssistant,
            feature_id: int,
            mode: VitodensQuickMode,
            is_on: bool,
            device_id: int
    ):
        try:
            _LOGGER.debug(f"Setting quickmode {mode.name} to {is_on} of feature ID {feature_id}")
            await self.__async_publish_command(
                hass=hass,
                payload=self.__write_json_payload(
                    feature_id=feature_id,
                    data=mode.map_to_api(is_on),
                    device_id=device_id
                )
            )
        except Exception as exception:
            raise Open3eError(exception)

    async def async_set_vitoair_quick_mode(
            self,
            hass: HomeAssistant,
            feature_id: int,
            mode: VitoairQuickMode,
            runtime: int,
            device_id: int
    ):
        try:
            _LOGGER.debug(f"Setting quickmode to {mode} for {runtime} min of feature ID {feature_id}")
            await self.__async_publish_command(
                hass=hass,
                payload=self.__write_json_payload(
                    feature_id=feature_id,
                    # 6-byte Vitoair layout of DID 1006, Runtime in minutes
                    data={
                        "OpMode": mode.map_to_api(),
                        "Required": "off" if mode == VitoairQuickMode.Nothing else "on",
                        "Runtime": 0 if mode == VitoairQuickMode.Nothing else runtime,
                        "Unknown": "0000"
                    },
                    device_id=device_id
                )
            )
        except Exception as exception:
            raise Open3eError(exception)

    async def async_set_hot_water_circulation_pump(
            self,
            hass: HomeAssistant,
            feature_id: int,
            is_on: bool,
            device_id: int
    ):
        try:
            _LOGGER.debug(f"Setting hot water pump to {is_on} of feature ID {feature_id}")
            await self.__async_publish_command(
                hass=hass,
                payload=self.__write_json_payload(
                    feature_id=feature_id,
                    sub_feature="State",
                    data=1 if is_on else 0,
                    device_id=device_id
                )
            )
        except Exception as exception:
            raise Open3eError(exception)

    async def async_set_noise_reduction_time_program(
            self,
            hass: HomeAssistant,
            feature_id: int,
            is_on: bool,
            device_id: int
    ):
        try:
            _LOGGER.debug(f"Setting noise reduction time program to {is_on} of feature ID {feature_id}")
            await self.__async_publish_command(
                hass=hass,
                payload=self.__write_json_payload(
                    feature_id=feature_id,
                    data=noise_reduction_time_program_to_api(is_on),
                    device_id=device_id
                )
            )
        except Exception as exception:
            raise Open3eError(exception)

    # Upstream open3e marks DIDs 873, 875 and 876 as read-only (acc="ro"), but that is documentation only and
    # not enforced; the ViCare app changes them, so the three writes below do the same.
    async def async_set_legionella_protection(
            self,
            hass: HomeAssistant,
            feature_id: int,
            is_on: bool,
            device_id: int
    ):
        try:
            _LOGGER.debug(f"Setting legionella protection to {is_on} of feature ID {feature_id}")
            await self.__async_publish_command(
                hass=hass,
                payload=self.__write_json_payload(
                    feature_id=feature_id,
                    sub_feature="Mode",
                    data=1 if is_on else 0,
                    device_id=device_id
                )
            )
        except Exception as exception:
            raise Open3eError(exception)

    async def async_set_legionella_protection_start(
            self,
            hass: HomeAssistant,
            feature_id: int,
            value: time,
            device_id: int
    ):
        try:
            _LOGGER.debug(f"Setting legionella protection start to {value} of feature ID {feature_id}")
            await self.__async_publish_command(
                hass=hass,
                payload=self.__write_json_payload(
                    feature_id=feature_id,
                    data=legionella_protection_start_to_api(value),
                    device_id=device_id
                )
            )
        except Exception as exception:
            raise Open3eError(exception)

    async def async_set_legionella_protection_weekday(
            self,
            hass: HomeAssistant,
            feature_id: int,
            weekday: LegionellaProtectionWeekday,
            device_id: int
    ):
        try:
            _LOGGER.debug(f"Setting legionella protection weekday to {weekday} of feature ID {feature_id}")
            await self.__async_publish_command(
                hass=hass,
                payload=self.__write_json_payload(
                    feature_id=feature_id,
                    data=legionella_protection_weekday_to_api(weekday),
                    device_id=device_id
                )
            )
        except Exception as exception:
            raise Open3eError(exception)

    async def async_set_ventilation_level(
            self,
            hass: HomeAssistant,
            feature_id: int,
            level: float,
            device_id: int
    ):
        try:
            _LOGGER.debug(f"Setting level to {level} of feature ID {feature_id}")
            await self.__async_publish_command(
                hass=hass,
                payload=self.__write_json_payload(
                    feature_id=feature_id,
                    data=level,
                    sub_feature="Acutual",
                    device_id=device_id
                )
            )
        except Exception as exception:
            raise Open3eError(exception)

    async def async_set_ventilation_mode(
            self,
            hass: HomeAssistant,
            feature_id: int,
            mode: VentilationMode,
            device_id: int
    ):
        try:
            _LOGGER.debug(f"Setting mode to {mode} of feature ID {feature_id}")
            await self.__async_publish_command(
                hass=hass,
                payload=self.__write_json_payload(
                    feature_id=feature_id,
                    data=mode.map_to_api(),
                    sub_feature="Mode",
                    device_id=device_id
                )
            )
        except Exception as exception:
            raise Open3eError(exception)

    async def async_set_bypass_operation_state(
            self,
            hass: HomeAssistant,
            feature_id: int,
            state: BypassOperationState,
            device_id: int
    ):
        try:
            _LOGGER.debug(f"Setting bypass operation state to {state} of feature ID {feature_id}")
            await self.__async_publish_command(
                hass=hass,
                payload=self.__write_json_payload(
                    feature_id=feature_id,
                    data=state.map_to_api(),
                    sub_feature="BypassStatus",
                    device_id=device_id
                )
            )
        except Exception as exception:
            raise Open3eError(exception)


    async def async_set_circuit_pump_speed(
            self,
            hass: HomeAssistant,
            feature_id: int,
            speed: float,
            device_id: int
    ):
        try:
            _LOGGER.debug(f"Setting pump speed to {speed} of feature ID {feature_id}")
            await self.__async_publish_command(
                hass=hass,
                payload=self.__write_json_payload(
                    feature_id=feature_id,
                    data=speed,
                    sub_feature="Setpoint",
                    device_id=device_id
                )
            )
        except Exception as exception:
            raise Open3eError(exception)
        
    async def async_set_schedule(
            self,
            hass: HomeAssistant,
            feature_id: int,
            payload: dict[str, Any],
            device_id: int
    ):
        """Write the phases of one weekday, the whole DID is replaced."""
        try:
            _LOGGER.debug(f"Setting schedule of feature ID {feature_id}")
            await self.__async_publish_command(
                hass=hass,
                payload=self.__write_json_payload(
                    feature_id=feature_id,
                    data=payload,
                    device_id=device_id
                )
            )
        except Exception as exception:
            raise Open3eError(exception)

    async def async_set_backup_box_discharge_limit_percentage(
            self,
            hass: HomeAssistant,
            feature_id: int,
            backup_box_discharge_limit_percentage: float,
            device_id: int
    ):
        try:
            _LOGGER.debug(f"Setting backup box discharge limit percentage to {backup_box_discharge_limit_percentage} of feature ID {feature_id}")
            await self.__async_publish_command(
                hass=hass,
                payload=self.__write_json_payload(
                    feature_id=feature_id,
                    sub_feature="DischargeLimit",
                    data=backup_box_discharge_limit_percentage,
                    device_id=device_id
                )
            )
        except Exception as exception:
            raise Open3eError(exception)
    
    async def async_set_maximum_recharge_power(
            self,
            hass: HomeAssistant,
            feature_id: int,
            maximum_recharge_power: float,
            device_id: int
    ):
        try:
            _LOGGER.debug(f"Setting maximum recharge power to {maximum_recharge_power} of feature ID {feature_id}")
            await self.__async_publish_command(
                hass=hass,
                payload=self.__write_json_payload(
                    feature_id=feature_id,
                    data=maximum_recharge_power,
                    device_id=device_id
                )
            )
        except Exception as exception:
            raise Open3eError(exception)
        

    @staticmethod
    def __write_json_payload(feature_id: int, data: any, device_id: int, sub_feature: str | None = None):
        if sub_feature is None:
            return json_dumps({"mode": "write", "addr": device_id, "data": [[feature_id, json_dumps(data)]]})

        return json_dumps(
            {"mode": "write", "addr": device_id, "data": [[f"{feature_id}.{sub_feature}", json_dumps(data)]]})

    @staticmethod
    def __write_raw_payload(feature_id: int, data: str, device_id: int):
        return json_dumps({"mode": "write-raw", "addr": device_id, "data": [[feature_id, data]]})

    async def __set_devices_capabilities(
            self,
            hass: HomeAssistant,
            system_information: Open3eDataSystemInformation
    ):
        """
        Subscribe to all device feature topics, request data, and populate device capabilities
        when valid data is received. Invalid or unavailable values are skipped but still counted
        toward completion.
        """
        event = asyncio.Event()
        pending_features: dict[str, tuple[Open3eDataDeviceFeature, CapabilityFeature, Open3eDataDevice]] = {}
        subscriptions: list[Any] = []

        def message_callback(message: ReceiveMessage):
            topic = message.topic
            payload = message.payload

            entry = pending_features.get(topic)
            if not entry:
                _LOGGER.warning("Received message for unknown topic '%s'", topic)
                return

            feature, cap_feature, device = entry
            del pending_features[topic]

            # Evaluate using the CapabilityFeature
            if cap_feature.evaluate(json_loads(payload)):
                device.capabilities.add(cap_feature.capability)
                _LOGGER.info(
                    "Added capability '%s' to '%s'",
                    cap_feature.capability, device.name
                )
            else:
                _LOGGER.info(
                    "'%s' not capable of %s; payload '%s'",
                    device.name, cap_feature.capability, payload
                )

            if not pending_features:
                hass.loop.call_soon_threadsafe(event.set)

        try:
            for device in system_information.devices:
                # Find the capability device enum
                capability_device = next(
                    (dev for dev in Open3eDevices if dev.display_name in device.name),
                    None
                )
                if not capability_device:
                    _LOGGER.debug("No capability device found for system device '%s'", device.name)
                    continue

                device_features: list[Open3eDataDeviceFeature] = []

                for cap_feature in DEVICE_CAPABILITIES.get(capability_device, []):
                    feature_enum = cap_feature.feature
                    feature = next((f for f in device.features if f.id == feature_enum.id), None)
                    if feature is None:
                        _LOGGER.warning(
                            "Feature '%s' for capability '%s' not found in device '%s'",
                            feature_enum.id, cap_feature.capability, device.name
                        )
                        continue

                    device_features.append(feature)
                    pending_features[feature.topic] = (feature, cap_feature, device)

                    subscription = await mqtt.async_subscribe(
                        hass=hass,
                        topic=feature.topic,
                        msg_callback=message_callback
                    )
                    subscriptions.append(subscription)

                if device_features:
                    # Give subscriptions time to be ready
                    await asyncio.sleep(1)
                    _LOGGER.debug(
                        "Checking capabilities for device '%s'",
                        device.name
                    )
                    await self.async_request_data(
                        hass=hass,
                        device_features={device.id: [f.id for f in device_features]}
                    )

            if pending_features:
                _LOGGER.debug("Waiting for all capabilities to be processed...")
                await asyncio.wait_for(event.wait(), timeout=10)
                _LOGGER.info("All device capabilities processed successfully")

        except asyncio.TimeoutError:
            raise Open3eServerTimeoutError()
        except Exception as exc:
            raise Open3eError(exc)
        finally:
            # Clean up subscriptions
            for unsubscribe in subscriptions:
                unsubscribe()

    async def __read_circuit_names(
            self,
            hass: HomeAssistant,
            system_information: Open3eDataSystemInformation
    ):
        """
        Read the heating circuit names (DIDs 627-630) of every Vitodens once and store them on the device.

        The names only decorate entity names, so this never fails the setup: a missing feature, a timeout or
        an unusable payload just leaves the circuit without a name.
        """
        event = asyncio.Event()
        pending: dict[str, tuple[Open3eDataDevice, int]] = {}
        subscriptions: list[Any] = []

        def message_callback(message: ReceiveMessage):
            entry = pending.pop(message.topic, None)
            if entry is None:
                return

            device, circuit = entry
            name = parse_circuit_name(message.payload)
            if name is None:
                _LOGGER.info(
                    "Circuit %s of '%s' has no usable name; payload '%s'", circuit, device.name, message.payload
                )
            else:
                device.circuit_names[circuit] = name
                _LOGGER.debug("Circuit %s of '%s' is named '%s'", circuit, device.name, name)

            if not pending:
                hass.loop.call_soon_threadsafe(event.set)

        try:
            # Register every topic before the first subscription: a retained message or the reply of the first
            # device would otherwise leave nothing pending and end the wait before the others are requested.
            requests: list[tuple[Open3eDataDevice, list[Open3eDataDeviceFeature]]] = []
            for device in system_information.devices:
                if device.name != Open3eDevices.Vitodens.display_name:
                    continue

                features: list[Open3eDataDeviceFeature] = []
                for circuit, feature_enum in CIRCUIT_NAME_FEATURES.items():
                    if Capability[f"Circuit{circuit}"] not in device.capabilities:
                        continue

                    feature = next((f for f in device.features if f.id == feature_enum.id), None)
                    if feature is None:
                        continue

                    pending[feature.topic] = (device, circuit)
                    features.append(feature)

                if features:
                    requests.append((device, features))

            for device, features in requests:
                for feature in features:
                    subscriptions.append(
                        await mqtt.async_subscribe(hass=hass, topic=feature.topic, msg_callback=message_callback)
                    )

                # Give subscriptions time to be ready
                await asyncio.sleep(1)
                await self.async_request_data(hass=hass, device_features={device.id: [f.id for f in features]})

            if pending:
                await asyncio.wait_for(event.wait(), timeout=10)
        except asyncio.TimeoutError:
            _LOGGER.info("Timed out reading the circuit names; entities keep their default names")
        except Exception as exc:  # The names are optional, so nothing here may fail the setup
            _LOGGER.warning("Could not read the circuit names: %s", exc)
        finally:
            for unsubscribe in subscriptions:
                unsubscribe()
