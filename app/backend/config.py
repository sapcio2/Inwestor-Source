from __future__ import annotations

from dataclasses import asdict, dataclass
import os
from typing import Any


_TRUE_VALUES = {
    "1",
    "true",
    "yes",
    "on",
}


@dataclass(frozen=True, slots=True)
class BackendSettings:
    """Konfiguracja procesu backendu webowego."""

    host: str = "127.0.0.1"
    port: int = 8000
    reload: bool = False
    log_level: str = "info"
    api_title: str = "Inwestor 5.0 API"
    api_version: str = "5.0 RC0.1"

    @classmethod
    def from_environment(
        cls,
    ) -> "BackendSettings":
        defaults = cls()

        host = os.environ.get(
            "INWESTOR_BACKEND_HOST",
            defaults.host,
        ).strip()
        port_text = os.environ.get(
            "INWESTOR_BACKEND_PORT",
            str(defaults.port),
        ).strip()
        reload_text = os.environ.get(
            "INWESTOR_BACKEND_RELOAD",
            "0",
        ).strip().lower()
        log_level = os.environ.get(
            "INWESTOR_BACKEND_LOG_LEVEL",
            defaults.log_level,
        ).strip().lower()

        try:
            port = int(port_text)
        except ValueError as exc:
            raise ValueError(
                "INWESTOR_BACKEND_PORT "
                "musi być liczbą całkowitą."
            ) from exc

        settings = cls(
            host=host,
            port=port,
            reload=(
                reload_text in _TRUE_VALUES
            ),
            log_level=log_level,
        )
        settings.validate()
        return settings

    def validate(self) -> None:
        if not self.host:
            raise ValueError(
                "Host backendu nie może być pusty."
            )

        if not 1 <= self.port <= 65535:
            raise ValueError(
                "Port backendu musi mieścić się "
                "w zakresie 1–65535."
            )

        if self.log_level not in {
            "critical",
            "error",
            "warning",
            "info",
            "debug",
            "trace",
        }:
            raise ValueError(
                "Nieobsługiwany poziom logowania: "
                f"{self.log_level}"
            )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
