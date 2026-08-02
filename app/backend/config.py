from __future__ import annotations

from dataclasses import asdict, dataclass
import os
from typing import Any

from app.backend.openapi_metadata import API_TITLE, API_VERSION

_TRUE_VALUES = {"1", "true", "yes", "on"}

@dataclass(frozen=True, slots=True)
class BackendSettings:
    host: str = "127.0.0.1"
    port: int = 8000
    reload: bool = False
    log_level: str = "info"
    api_title: str = API_TITLE
    api_version: str = API_VERSION
    auth_required: bool = True
    auth_cookie_name: str = "inwestor_session"
    auth_cookie_secure: bool = False
    auth_session_hours: int = 12
    auth_remember_session_hours: int = 720
    websocket_max_connections: int = 100

    @classmethod
    def from_environment(cls) -> "BackendSettings":
        defaults = cls()
        host = os.environ.get("INWESTOR_BACKEND_HOST", defaults.host).strip()
        port_text = os.environ.get("INWESTOR_BACKEND_PORT", str(defaults.port)).strip()
        reload_text = os.environ.get("INWESTOR_BACKEND_RELOAD", "0").strip().lower()
        log_level = os.environ.get("INWESTOR_BACKEND_LOG_LEVEL", defaults.log_level).strip().lower()
        try:
            port = int(port_text)
        except ValueError as exc:
            raise ValueError("INWESTOR_BACKEND_PORT musi być liczbą całkowitą.") from exc
        auth_required = os.environ.get(
            "INWESTOR_AUTH_REQUIRED",
            "1" if defaults.auth_required else "0",
        ).strip().lower() in _TRUE_VALUES
        cookie_name = os.environ.get("INWESTOR_AUTH_COOKIE_NAME", defaults.auth_cookie_name).strip()
        cookie_secure = os.environ.get("INWESTOR_AUTH_COOKIE_SECURE", "0").strip().lower() in _TRUE_VALUES
        session_hours = int(os.environ.get("INWESTOR_AUTH_SESSION_HOURS", str(defaults.auth_session_hours)))
        remember_hours = int(os.environ.get("INWESTOR_AUTH_REMEMBER_SESSION_HOURS", str(defaults.auth_remember_session_hours)))
        websocket_max_connections = int(
            os.environ.get(
                "INWESTOR_WEBSOCKET_MAX_CONNECTIONS",
                str(defaults.websocket_max_connections),
            )
        )
        settings = cls(
            host=host,
            port=port,
            reload=reload_text in _TRUE_VALUES,
            log_level=log_level,
            auth_required=auth_required,
            auth_cookie_name=cookie_name,
            auth_cookie_secure=cookie_secure,
            auth_session_hours=session_hours,
            auth_remember_session_hours=remember_hours,
            websocket_max_connections=websocket_max_connections,
        )
        settings.validate()
        return settings

    def validate(self) -> None:
        if not self.host:
            raise ValueError("Host backendu nie może być pusty.")
        if not 1 <= self.port <= 65535:
            raise ValueError("Port backendu musi mieścić się w zakresie 1–65535.")
        if not self.auth_cookie_name:
            raise ValueError("Nazwa cookie sesji nie może być pusta.")
        if not 1 <= self.auth_session_hours <= 720:
            raise ValueError("Nieprawidłowy czas sesji.")
        if not self.auth_session_hours <= self.auth_remember_session_hours <= 720:
            raise ValueError("Nieprawidłowy czas sesji zapamiętanej.")
        if not 1 <= self.websocket_max_connections <= 10000:
            raise ValueError("Nieprawidłowy limit połączeń WebSocket.")
        if self.log_level not in {"critical", "error", "warning", "info", "debug", "trace"}:
            raise ValueError(f"Nieobsługiwany poziom logowania: {self.log_level}")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
