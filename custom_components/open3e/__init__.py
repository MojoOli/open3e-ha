"""
Custom integration to integrate open3e with Home Assistant.

For more details about this integration, please refer to
https://github.com/MojoOli/open3e-ha
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import TYPE_CHECKING

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.components.lovelace.const import LOVELACE_DATA
from homeassistant.components.lovelace.resources import ResourceStorageCollection
from homeassistant.const import EVENT_HOMEASSISTANT_STOP, Platform
from homeassistant.core import callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.device_registry import DeviceEntry
from homeassistant.loader import async_get_integration
from homeassistant.util import slugify

if TYPE_CHECKING:
    from homeassistant.core import Event, HomeAssistant
    from homeassistant.helpers.typing import ConfigType

from .api import Open3eMqttClient
from .const import MQTT_CMD_KEY, MQTT_TOPIC_KEY, DOMAIN
from .ha_data import Open3eData, Open3eDataConfigEntry, Open3eDataUpdateCoordinator
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
    Platform.CLIMATE,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.SWITCH,
    Platform.TIME,
    Platform.WATER_HEATER,
    Platform.FAN
]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

FRONTEND_PATH = f"/{DOMAIN}_static"
FRONTEND_DIR = Path(__file__).parent / "frontend"
FRONTEND_URL = f"{FRONTEND_PATH}/open3e-schedule-card.js"


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Serve the schedule card and load it in every dashboard.

    Runs once per Home Assistant start, not on a reload of the config entry, so the card is registered only once.
    """
    integration = await async_get_integration(hass, DOMAIN)
    await hass.http.async_register_static_paths(
        [StaticPathConfig(FRONTEND_PATH, str(FRONTEND_DIR), cache_headers=False)]
    )
    # The version in the URL makes browsers fetch a new card after an update.
    await _async_register_card(hass, f"{FRONTEND_URL}?v={integration.version}")

    return True


async def _async_register_card(hass: HomeAssistant, url: str) -> None:
    """Add the card as a dashboard resource, or as an extra frontend module where resources come from YAML.

    A resource is loaded once the frontend has started and also reaches Cast devices, which ignore extra modules.
    An existing resource of an older version is updated instead of adding a second one.
    """
    resources = hass.data[LOVELACE_DATA].resources
    if not isinstance(resources, ResourceStorageCollection):
        add_extra_js_url(hass, url)
        return

    # Loads the stored resources if the frontend hasn't asked for them yet
    await resources.async_get_info()
    for item in resources.async_items():
        if item["url"].split("?")[0] != FRONTEND_URL:
            continue
        if item["url"] != url:
            await resources.async_update_item(item["id"], {"res_type": "module", "url": url})
        return

    await resources.async_create_item({"res_type": "module", "url": url})


async def _async_unregister_card(hass: HomeAssistant) -> None:
    """Remove the card's dashboard resource again."""
    resources = hass.data[LOVELACE_DATA].resources
    if not isinstance(resources, ResourceStorageCollection):
        return

    await resources.async_get_info()
    for item in resources.async_items():
        if item["url"].split("?")[0] == FRONTEND_URL:
            await resources.async_delete_item(item["id"])


async def async_setup_entry(
        hass: HomeAssistant,
        entry: Open3eDataConfigEntry,
) -> bool:
    """Set up this integration using UI."""
    client = Open3eMqttClient(
        mqtt_topic=entry.data[MQTT_TOPIC_KEY],
        mqtt_cmd=entry.data[MQTT_CMD_KEY]
    )

    coordinator = Open3eDataUpdateCoordinator(
        hass=hass,
        client=client,
        config_entry=entry
    )

    entry.runtime_data = Open3eData(
        client=client,
        coordinator=coordinator
    )

    await coordinator.async_config_entry_first_refresh()

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    @callback
    def _handle_ha_stop(_: Event) -> None:
        """Quiesce outgoing traffic before Home Assistant tears down MQTT."""
        coordinator.prepare_shutdown()

    entry.async_on_unload(
        hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, _handle_ha_stop)
    )
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))

    return True


async def async_unload_entry(
        hass: HomeAssistant,
        entry: Open3eDataConfigEntry,
) -> bool:
    """Handle removal of an entry."""
    # Stop all traffic to the Open3e server before the platforms - and, right
    # after, the MQTT client - are torn down. The coordinator's own
    # async_shutdown() is registered with the config entry by
    # DataUpdateCoordinator and runs automatically once this returns.
    entry.runtime_data.coordinator.prepare_shutdown()

    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(
        hass: HomeAssistant,
        entry: Open3eDataConfigEntry,
) -> None:
    """Remove the schedule card's dashboard resource together with the last config entry."""
    if not any(other.entry_id != entry.entry_id for other in hass.config_entries.async_entries(DOMAIN)):
        await _async_unregister_card(hass)


async def async_reload_entry(
        hass: HomeAssistant,
        entry: Open3eDataConfigEntry
) -> None:
    """Reload config entry."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_migrate_entry(
        hass: HomeAssistant,
        entry: Open3eDataConfigEntry
):
    """Migrate Open3e devices to use serial_number identifiers safely."""
    current_version = entry.version or 1
    new_version = 3  # Increment for future migrations

    if current_version >= new_version:
        return True

    _LOGGER.info("Migrating Open3e config entry from version %s to %s", current_version, new_version)

    dev_reg = dr.async_get(hass)

    for device in dr.async_entries_for_config_entry(dev_reg, entry.entry_id):
        identifiers = set(device.identifiers)
        new_identifiers = set()
        changed = False

        for domain, identifier in identifiers:
            if domain != DOMAIN:
                # Keep other integrations' identifiers untouched
                new_identifiers.add((domain, identifier))
                continue

            # Old identifier: non-numeric names (device.name)
            if identifier and not identifier.isdigit():
                new_id = device.serial_number

                # Use the new serial_number identifier going forward
                new_identifiers.add((DOMAIN, new_id))

                _LOGGER.debug(
                    "Migrating device %s identifiers: replacing '%s' with '%s'",
                    device.id,
                    identifier,
                    new_id,
                )
                changed = True
            else:
                # Already using numeric/serial, keep as is
                new_identifiers.add((DOMAIN, identifier))

        if changed:
            device = dev_reg.async_update_device(
                device_id=device.id,
                new_identifiers=new_identifiers,
            )

        async_migrate_entities(hass, entry, device)

    # Mark migration complete
    hass.config_entries.async_update_entry(entry, version=new_version)
    _LOGGER.info("Open3e config entry migration complete")

    return True


def async_migrate_entities(
        hass: HomeAssistant,
        entry: Open3eDataConfigEntry,
        device: DeviceEntry
):
    """Migrate entity unique IDs from old pattern to new pattern."""
    ent_reg = er.async_get(hass)

    device_entities = [
        e for e in ent_reg.entities.values()
        if e.device_id == device.id
           and e.platform == DOMAIN
           and e.config_entry_id == entry.entry_id
    ]

    for entity in device_entities:
        unique_id = entity.unique_id

        if ("heating_circuit_flow_setpoint_cooling" in entity.entity_id
                or "heating_circuit_cooling_hysteresis_on" in entity.entity_id
                or "heating_circuit_cooling_hysteresis_off" in entity.entity_id
        ):
            ent_reg.async_remove(entity_id=entity.entity_id)

            _LOGGER.debug("Removed entity %s as it got a new ID", entity.entity_id)
            continue

        if device.serial_number in unique_id:
            continue

        # Parse description key from old unique_id
        if unique_id.startswith(f"{DOMAIN}_"):
            description_key = unique_id[len(f"{DOMAIN}_"):]
        else:
            description_key = unique_id  # fallback

        # Build new unique_id
        slug = slugify(f"{device.name}_{device.serial_number}_{description_key}".replace("-", "_"))

        new_unique_id = f"{DOMAIN}_{slug}"
        new_entity_id = f"{entity.domain}.{slug}"

        # Update entity registry
        ent_reg.async_update_entity(
            entity_id=entity.entity_id,
            new_unique_id=new_unique_id,
            new_entity_id=new_entity_id,
        )

        _LOGGER.debug(
            "Migrated entity %s from '%s' to '%s'",
            entity.entity_id,
            unique_id,
            new_unique_id
        )
