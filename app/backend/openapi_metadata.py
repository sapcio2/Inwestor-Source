from __future__ import annotations

from typing import Any

API_VERSION = "5.0 RC0.6"
API_TITLE = "Inwestor 5.0 API"
API_DESCRIPTION = """
Backend webowy Inwestora 5.0.

API udostępnia przez HTTP istniejący silnik biznesowy Inwestora 4.0:
portfel, Watchlistę 2.0, Centrum Dowodzenia oraz Centrum Zleceń.

Oficjalny namespace wersji pierwszej to `/api/v1`.
Endpoint `/health` pozostaje dostępny jako alias zgodności.
""".strip()

OPENAPI_TAGS = [
    {"name": "System", "description": "Stan backendu, bazy danych i pluginów."},
    {
        "name": "Authentication",
        "description": (
            "Logowanie, wylogowanie i bieżąca sesja użytkownika."
        ),
    },
        {"name": "Users", "description": "Administracyjne zarządzanie użytkownikami i rolami."},
{"name": "Portfolio", "description": "Bieżąca wycena portfela i pozycje."},
    {"name": "Watchlist", "description": "Watchlista 2.0, filtry i okazje."},
    {"name": "Dashboard", "description": "Centrum Dowodzenia i jego sekcje."},
    {"name": "AI Decision Center", "description": "Ranking, rekomendacje i wyjaśnienia silnika decyzyjnego."},
    {"name": "Orders", "description": "Odczyt i zarządzanie zleceniami."},
    {"name": "Transactions", "description": "Historia transakcji kupna i sprzedaży."},
    {"name": "Imports", "description": "Podgląd i import raportów brokera XTB."},
    {"name": "Market Data", "description": "Aktualizacja notowań instrumentów i kursów walut."},
    {"name": "Fair Value", "description": "Automatyczne propozycje Fair Value i ręczna weryfikacja."},
    {"name": "Market Intelligence", "description": "Dane fundamentalne, dostawcy, cache i kontrola jakości danych."},
    {"name": "Scanner", "description": "Uruchamianie skanera rynku i ranking sygnałów technicznych."},
]

OPENAPI_SERVERS = [
    {"url": "http://127.0.0.1:8000", "description": "Lokalny backend Inwestora"},
]

SWAGGER_UI_PARAMETERS: dict[str, Any] = {
    "displayRequestDuration": True,
    "filter": True,
    "persistAuthorization": True,
    "tryItOutEnabled": True,
    "docExpansion": "none",
    "operationsSorter": "alpha",
    "tagsSorter": "alpha",
}
