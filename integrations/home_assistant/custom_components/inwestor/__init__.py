from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .const import DOMAIN, PLATFORMS
from .coordinator import InwestorCoordinator


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    coordinator = InwestorCoordinator(hass, entry)

    # HA9d.2 FIX1: durable cursor survives a full Home Assistant restart.
    event_store = Store(hass, 1, f"{DOMAIN}.buy_signal_event_cursor")
    stored = await event_store.async_load()
    if not isinstance(stored, dict):
        stored = {}
    coordinator._buy_signal_event_store = event_store
    coordinator._buy_signal_event_store_data = dict(stored)
    entry_state = dict((stored.get("entries") or {}).get(str(entry.entry_id)) or {})
    if entry_state.get("initialized"):
        coordinator._buy_signal_event_cursor = max(0, int(entry_state.get("cursor") or 0))
        coordinator._buy_signal_event_initialized = True

    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][entry.entry_id] = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
    return unloaded
