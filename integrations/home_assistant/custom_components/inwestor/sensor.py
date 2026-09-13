from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import InwestorCoordinator

_CURRENCY_UNITS = {"PLN", "USD", "EUR", "GBP", "CHF"}


def _device_class_for(unit: str | None):
    value = str(unit or "").strip().upper()
    if value in _CURRENCY_UNITS:
        return SensorDeviceClass.MONETARY
    return None


def _native_unit(unit: str | None) -> str | None:
    value = str(unit or "").strip()
    if not value or value == "count":
        return None
    if value == "%":
        return PERCENTAGE
    return value


def _device_info() -> dict[str, Any]:
    return {
        "identifiers": {(DOMAIN, "inwestor_5")},
        "name": "Inwestor 5.0",
        "manufacturer": "Inwestor",
        "model": "Home Assistant Entity Runtime",
    }


class InwestorSensor(CoordinatorEntity[InwestorCoordinator], SensorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator: InwestorCoordinator, entity_key: str) -> None:
        super().__init__(coordinator)
        self.entity_key = entity_key
        self._attr_unique_id = f"inwestor:{entity_key}"
        self._attr_suggested_object_id = entity_key

    @property
    def _item(self) -> dict[str, Any]:
        item = self.coordinator.data.get(self.entity_key)
        return item if isinstance(item, dict) else {}

    @property
    def available(self) -> bool:
        return super().available and bool(self._item)

    @property
    def name(self) -> str:
        return str(self._item.get("name") or self.entity_key)

    @property
    def native_value(self):
        return self._item.get("state")

    @property
    def native_unit_of_measurement(self) -> str | None:
        return _native_unit(self._item.get("unit"))

    @property
    def device_class(self):
        return _device_class_for(self._item.get("unit"))

    @property
    def state_class(self):
        value = self.native_value
        if isinstance(value, bool) or value is None:
            return None
        if isinstance(value, (int, float)):
            return SensorStateClass.MEASUREMENT
        return None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        attrs = self._item.get("attributes")
        return dict(attrs) if isinstance(attrs, dict) else {}

    @property
    def device_info(self):
        return _device_info()


class InwestorDashboardSummarySensor(CoordinatorEntity[InwestorCoordinator], SensorEntity):
    _attr_has_entity_name = False
    _attr_name = "Inwestor dashboard summary"
    _attr_unique_id = "inwestor:dashboard_summary"
    _attr_suggested_object_id = "inwestor_dashboard_summary"

    def __init__(self, coordinator: InwestorCoordinator) -> None:
        super().__init__(coordinator)

    @property
    def native_value(self):
        return "ok" if self.coordinator.last_update_success else "unavailable"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        mapping = {
            "portfolio_value": "inwestor_portfolio_value",
            "net_worth": "inwestor_net_worth",
            "cash_available": "inwestor_cash_available",
            "gain": "inwestor_gain",
            "gain_pct": "inwestor_gain_pct",
            "position_count": "inwestor_position_count",
        }
        result: dict[str, Any] = {}
        for target, key in mapping.items():
            item = self.coordinator.data.get(key)
            if isinstance(item, dict):
                result[target] = item.get("state")
        return result

    @property
    def device_info(self):
        return _device_info()


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator: InwestorCoordinator = hass.data[DOMAIN][entry.entry_id]
    known: set[str] = set()
    async_add_entities([InwestorDashboardSummarySensor(coordinator)])

    @callback
    def _add_new_entities() -> None:
        current = set(coordinator.data)
        new_keys = sorted(current - known)
        if not new_keys:
            return
        known.update(new_keys)
        async_add_entities([InwestorSensor(coordinator, key) for key in new_keys])

    _add_new_entities()
    entry.async_on_unload(coordinator.async_add_listener(_add_new_entities))
