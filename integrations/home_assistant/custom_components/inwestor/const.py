from __future__ import annotations

DOMAIN = "inwestor"

CONF_BASE_URL = "base_url"
CONF_API_TOKEN = "api_token"
CONF_SCAN_INTERVAL = "scan_interval"

DEFAULT_NAME = "Inwestor 5.0"
DEFAULT_SCAN_INTERVAL = 60

PLATFORMS = ["sensor", "binary_sensor"]

ENTITY_ENDPOINT = "/api/v1/home-assistant/entities"
BUY_SIGNALS_ENDPOINT = "/api/v1/home-assistant/buy-signals"
BUY_SIGNAL_EVENTS_ENDPOINT = "/api/v1/home-assistant/buy-signal-events"
REPORT_EVENTS_ENDPOINT = "/api/v1/home-assistant/report-events"
REPORT_NOTIFICATIONS_ENDPOINT = "/api/v1/home-assistant/report-notifications"
RECENT_REPORTS_ENDPOINT = "/api/v1/home-assistant/recent-reports"
UPCOMING_REPORTS_ENDPOINT = "/api/v1/home-assistant/upcoming-reports"
DIVIDEND_CALENDAR_ENDPOINT = "/api/v1/home-assistant/dividend-calendar"
DIVIDEND_EVENTS_ENDPOINT = "/api/v1/home-assistant/dividend-events"
SYSTEM_ALERTS_ENDPOINT = "/api/v1/home-assistant/system-alerts"

HISTORY_ENDPOINT = "/api/v1/home-assistant/history/{ticker}"
HISTORY_PERIOD = "max"
HISTORY_REFRESH_SECONDS = 1800
