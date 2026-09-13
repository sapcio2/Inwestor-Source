from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import InwestorCoordinator


class InwestorBackendOnlineBinarySensor(CoordinatorEntity[InwestorCoordinator], BinarySensorEntity):
    _attr_has_entity_name = False
    _attr_name = "Inwestor backend online"
    _attr_unique_id = "inwestor:backend_online"
    _attr_suggested_object_id = "inwestor_backend_online"

    def __init__(self, coordinator: InwestorCoordinator) -> None:
        super().__init__(coordinator)

    @property
    def is_on(self) -> bool:
        return bool(self.coordinator.last_update_success)

    @property
    def device_info(self):
        return {
            "identifiers": {(DOMAIN, "inwestor_5")},
            "name": "Inwestor 5.0",
            "manufacturer": "Inwestor",
            "model": "Home Assistant Entity Runtime",
        }


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator: InwestorCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([InwestorBackendOnlineBinarySensor(coordinator)])
