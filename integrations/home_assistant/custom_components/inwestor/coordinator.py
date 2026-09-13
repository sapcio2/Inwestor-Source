from __future__ import annotations

from datetime import timedelta
from typing import Any

import aiohttp

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    CONF_API_TOKEN,
    CONF_BASE_URL,
    CONF_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    ENTITY_ENDPOINT,
)


def _normalize_base_url(value: str) -> str:
    return str(value or "").strip().rstrip("/")


def _entity_map(payload: dict[str, Any]) -> dict[str, dict[str, Any]]:
    rows = payload.get("entities")
    if not isinstance(rows, list):
        raise ValueError("Brak poprawnej listy entities.")

    result: dict[str, dict[str, Any]] = {}
    for item in rows:
        if not isinstance(item, dict):
            continue
        key = str(item.get("entity_key") or "").strip()
        if not key:
            continue
        result[key] = dict(item)
    return result


class InwestorCoordinator(DataUpdateCoordinator[dict[str, dict[str, Any]]]):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.entry = entry
        self.base_url = _normalize_base_url(entry.data[CONF_BASE_URL])
        self.api_token = str(entry.data[CONF_API_TOKEN])
        interval = int(entry.options.get(
            CONF_SCAN_INTERVAL,
            entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
        ))
        super().__init__(
            hass,
            logger=__import__("logging").getLogger(__name__),
            name=DOMAIN,
            update_interval=timedelta(seconds=max(15, interval)),
        )

    @property
    def endpoint(self) -> str:
        return f"{self.base_url}{ENTITY_ENDPOINT}"

    async def _async_update_data(self) -> dict[str, dict[str, Any]]:
        session = async_get_clientsession(self.hass)
        headers = {
            "Authorization": f"Bearer {self.api_token}",
            "Accept": "application/json",
        }

        try:
            async with session.get(
                self.endpoint,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=15),
            ) as response:
                if response.status in {401, 403}:
                    raise UpdateFailed(
                        "Inwestor odrzucił token lub grant Home Assistant."
                    )
                if response.status != 200:
                    raise UpdateFailed(
                        f"Inwestor zwrócił HTTP {response.status}."
                    )
                payload = await response.json()
        except UpdateFailed:
            raise
        except (aiohttp.ClientError, TimeoutError, ValueError) as exc:
            raise UpdateFailed(f"Błąd połączenia z Inwestorem: {exc}") from exc

        if not isinstance(payload, dict):
            raise UpdateFailed("Niepoprawna odpowiedź /entities.")
        if payload.get("status") != "ok":
            raise UpdateFailed("Endpoint /entities nie zwrócił status=ok.")

        try:
            return _entity_map(payload)
        except ValueError as exc:
            raise UpdateFailed(str(exc)) from exc
