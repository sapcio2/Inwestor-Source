from __future__ import annotations

from typing import Any

import aiohttp
import voluptuous as vol

from homeassistant import config_entries
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import (
    CONF_API_TOKEN,
    CONF_BASE_URL,
    CONF_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    ENTITY_ENDPOINT,
)
from .coordinator import _normalize_base_url


async def _validate(hass, base_url: str, token: str) -> None:
    session = async_get_clientsession(hass)
    endpoint = f"{_normalize_base_url(base_url)}{ENTITY_ENDPOINT}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/json",
    }

    async with session.get(
        endpoint,
        headers=headers,
        timeout=aiohttp.ClientTimeout(total=15),
    ) as response:
        if response.status in {401, 403}:
            raise PermissionError
        if response.status != 200:
            raise ConnectionError
        payload = await response.json()

    if not isinstance(payload, dict) or payload.get("status") != "ok":
        raise ValueError


class InwestorConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        errors: dict[str, str] = {}

        if user_input is not None:
            base_url = _normalize_base_url(user_input[CONF_BASE_URL])
            token = str(user_input[CONF_API_TOKEN]).strip()

            try:
                await _validate(self.hass, base_url, token)
            except PermissionError:
                errors["base"] = "invalid_auth"
            except (aiohttp.ClientError, ConnectionError, TimeoutError):
                errors["base"] = "cannot_connect"
            except (ValueError, TypeError):
                errors["base"] = "invalid_response"
            else:
                await self.async_set_unique_id(base_url.casefold())
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title="Inwestor 5.0",
                    data={
                        CONF_BASE_URL: base_url,
                        CONF_API_TOKEN: token,
                        CONF_SCAN_INTERVAL: int(
                            user_input.get(
                                CONF_SCAN_INTERVAL,
                                DEFAULT_SCAN_INTERVAL,
                            )
                        ),
                    },
                )

        schema = vol.Schema({
            vol.Required(CONF_BASE_URL): str,
            vol.Required(CONF_API_TOKEN): str,
            vol.Optional(
                CONF_SCAN_INTERVAL,
                default=DEFAULT_SCAN_INTERVAL,
            ): vol.All(vol.Coerce(int), vol.Range(min=15, max=3600)),
        })

        return self.async_show_form(
            step_id="user",
            data_schema=schema,
            errors=errors,
        )

    async def async_step_reconfigure(
        self,
        user_input: dict[str, Any] | None = None,
    ):
        """Change backend URL without replacing the config entry."""
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}

        if user_input is not None:
            base_url = _normalize_base_url(user_input[CONF_BASE_URL])
            token = str(entry.data[CONF_API_TOKEN]).strip()

            try:
                await _validate(self.hass, base_url, token)
            except PermissionError:
                errors["base"] = "invalid_auth"
            except (aiohttp.ClientError, ConnectionError, TimeoutError):
                errors["base"] = "cannot_connect"
            except (ValueError, TypeError):
                errors["base"] = "invalid_response"
            else:
                return self.async_update_reload_and_abort(
                    entry,
                    data_updates={CONF_BASE_URL: base_url},
                )

        schema = vol.Schema({
            vol.Required(
                CONF_BASE_URL,
                default=str(entry.data.get(CONF_BASE_URL, "")),
            ): str,
        })

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=schema,
            errors=errors,
        )
