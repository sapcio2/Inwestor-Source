from __future__ import annotations

DOMAIN = "inwestor"

CONF_BASE_URL = "base_url"
CONF_API_TOKEN = "api_token"
CONF_SCAN_INTERVAL = "scan_interval"

DEFAULT_NAME = "Inwestor 5.0"
DEFAULT_SCAN_INTERVAL = 60

PLATFORMS = ["sensor"]

ENTITY_ENDPOINT = "/api/v1/home-assistant/entities"
