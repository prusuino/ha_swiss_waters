"""Swiss Waters (BAFU) integration."""
from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import CONF_MODE, DOMAIN, MODE_BATHING_FAVORITE, MODE_BATHING_RADIUS, MODE_LAKE
from .coordinator import SwissBathingCoordinator, SwissWatersCoordinator, trends_store
from .lakes import SwissLakeCoordinator
from .normals import async_remove_normals

type SwissWatersConfigEntry = ConfigEntry[
    SwissWatersCoordinator | SwissBathingCoordinator | SwissLakeCoordinator
]
from .issues import async_clear_entry_issues
from .frontend import async_serve_frontend

_LOGGER = logging.getLogger(__name__)

PLATFORMS = ["sensor", "geo_location"]

BATHING_MODES = (MODE_BATHING_RADIUS, MODE_BATHING_FAVORITE)


def is_bathing_entry(entry: ConfigEntry) -> bool:
    """Whether this entry tracks bathing sites instead of monitoring stations."""
    return entry.data.get(CONF_MODE) in BATHING_MODES


def is_lake_entry(entry: ConfigEntry) -> bool:
    """Whether this entry follows a lake of the Eawag lake model."""
    return entry.data.get(CONF_MODE) == MODE_LAKE


async def async_setup_entry(hass: HomeAssistant, entry: SwissWatersConfigEntry) -> bool:
    try:
        await async_serve_frontend(hass)
    except Exception:  # noqa: BLE001 - serving the strategy must never block integration setup
        _LOGGER.exception("Serving the bundled dashboard strategy failed")

    coordinator: SwissBathingCoordinator | SwissWatersCoordinator | SwissLakeCoordinator
    if is_lake_entry(entry):
        coordinator = SwissLakeCoordinator(hass, entry)
    elif is_bathing_entry(entry):
        coordinator = SwissBathingCoordinator(hass, entry)
    else:
        coordinator = SwissWatersCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: SwissWatersConfigEntry) -> bool:
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        async_clear_entry_issues(hass, entry.entry_id)
        if isinstance(entry.runtime_data, SwissWatersCoordinator):
            await entry.runtime_data.async_save_trends()
    return unloaded


async def async_remove_entry(hass: HomeAssistant, entry: SwissWatersConfigEntry) -> None:
    """Delete what the entry remembered (the readings behind the trends)."""
    await trends_store(hass, entry.entry_id).async_remove()
    if not hass.config_entries.async_entries(DOMAIN):
        await async_remove_normals(hass)
