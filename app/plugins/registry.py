from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable


@dataclass(frozen=True)
class PluginInfo:
    plugin_id: str
    name: str
    category: str
    version: str
    enabled: bool
    description: str


class PluginRegistry:
    """Registry for data providers, analyses and exporters."""

    def __init__(self) -> None:
        self._plugins: dict[str, PluginInfo] = {}
        self._factories: dict[str, Callable[[], Any]] = {}

    def register(
        self,
        info: PluginInfo,
        factory: Callable[[], Any] | None = None,
    ) -> None:
        self._plugins[info.plugin_id] = info
        if factory is not None:
            self._factories[info.plugin_id] = factory

    def get(self, plugin_id: str) -> PluginInfo | None:
        return self._plugins.get(plugin_id)

    def list_plugins(self) -> list[PluginInfo]:
        return sorted(
            self._plugins.values(),
            key=lambda item: (item.category, item.name),
        )

    def create(self, plugin_id: str) -> Any:
        if plugin_id not in self._factories:
            raise KeyError(f"Wtyczka nie ma fabryki: {plugin_id}")
        return self._factories[plugin_id]()


plugin_registry = PluginRegistry()


def register_builtin_plugins() -> None:
    builtins = [
        PluginInfo(
            "provider.yfinance",
            "Yahoo Finance / yfinance",
            "Dane rynkowe",
            "1.0",
            True,
            "Notowania, historia i część danych fundamentalnych.",
        ),
        PluginInfo(
            "provider.xtb_csv",
            "Import raportów XTB",
            "Import",
            "1.0",
            True,
            "Import transakcji i operacji gotówkowych z CSV.",
        ),
        PluginInfo(
            "analysis.technical",
            "Analiza techniczna",
            "Analiza",
            "1.0",
            True,
            "EMA, RSI, MACD, ATR, wsparcia i opory.",
        ),
        PluginInfo(
            "analysis.fundamental",
            "Analiza fundamentalna",
            "Analiza",
            "1.0",
            True,
            "Wskaźniki finansowe i scoring fundamentalny.",
        ),
        PluginInfo(
            "analysis.risk",
            "Analiza ryzyka",
            "Analiza",
            "1.0",
            True,
            "Koncentracja, wagi pozycji i ostrzeżenia.",
        ),
        PluginInfo(
            "export.html",
            "Eksport HTML",
            "Eksport",
            "1.0",
            True,
            "Raport dzienny do przeglądarki.",
        ),
        PluginInfo(
            "export.csv",
            "Eksport CSV",
            "Eksport",
            "1.0",
            True,
            "Dane portfela do LibreOffice.",
        ),
        PluginInfo(
            "profile.inv",
            "Profil .inv",
            "Profil",
            "1.0",
            True,
            "Eksport i import kompletnego profilu użytkownika.",
        ),
    ]
    for plugin in builtins:
        plugin_registry.register(plugin)
