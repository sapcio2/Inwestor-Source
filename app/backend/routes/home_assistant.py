from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.backend.authorization import CurrentIdentity, get_current_identity
from app.backend.dependencies import BackendAPI, get_backend_api
from app.backend.openapi_metadata import API_VERSION
from app.backend.schemas import (
    HomeAssistantHealthResponse,
    HomeAssistantFreshnessResponse,
    HomeAssistantFreshnessSource,
    HomeAssistantPortfolioResponse,
    HomeAssistantSensorItem,
    HomeAssistantSensorsResponse,
    HomeAssistantStatusResponse,
)
from app.core.services.identity import UserRole


router = APIRouter(
    prefix="/api/v1/home-assistant",
    tags=["Home Assistant"],
)


def home_assistant_reader(
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
) -> CurrentIdentity:
    """Require a READONLY identity authenticated by a long-lived API token."""
    if not bool(identity.session.get("api_token", False)):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Home Assistant API wymaga uwierzytelnienia Bearer API token.",
        )

    if identity.role != UserRole.READONLY.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Home Assistant API wymaga dedykowanego użytkownika READONLY.",
        )

    return identity


@router.get(
    "/status",
    response_model=HomeAssistantStatusResponse,
    summary="Sprawdź gotowość integracji Home Assistant",
    description=(
        "Bezpieczny endpoint diagnostyczny HA5a. Jest dostępny wyłącznie przez "
        "Bearer API token użytkownika READONLY i nie zwraca danych portfela, "
        "watchlisty, transakcji ani innych prywatnych danych inwestycyjnych."
    ),
    response_description="Stan read-only integracji Home Assistant.",
    operation_id="home_assistant.status",
)
def home_assistant_status(
    identity: Annotated[CurrentIdentity, Depends(home_assistant_reader)],
) -> HomeAssistantStatusResponse:
    return HomeAssistantStatusResponse(
        status="ok",
        service="inwestor-home-assistant",
        foundation="HA5a",
        read_only=True,
        private_data_exposed=False,
        authentication="bearer_api_token",
        user_id=int(identity.user["id"]),
        username=str(identity.user["username"]),
        role="READONLY",
        capabilities=["status"],
    )


@router.get(
    "/portfolio",
    response_model=HomeAssistantPortfolioResponse,
    summary="Pobierz agregowane metryki portfela dla Home Assistant",
    description=(
        "HA5b zwraca wyłącznie agregowane metryki portfela użytkownika źródłowego "
        "jawnie przypisanego do konta Home Assistant. Nie zwraca pozycji, tickerów, "
        "rachunków, transakcji ani innych rekordów szczegółowych."
    ),
    response_description="Agregowane, read-only metryki portfela.",
    operation_id="home_assistant.portfolio",
)
def home_assistant_portfolio(
    identity: Annotated[CurrentIdentity, Depends(home_assistant_reader)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> HomeAssistantPortfolioResponse:
    reader_user_id = int(identity.user["id"])
    source_user_id = api.home_assistant_source_user_id(reader_user_id)
    if source_user_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Brak aktywnego grantu danych dla Home Assistant.",
        )

    portfolio = api.portfolio_summary(user_id=int(source_user_id))
    summary = dict(portfolio.get("summary") or {})
    return HomeAssistantPortfolioResponse(
        status="ok",
        service="inwestor-home-assistant",
        foundation="HA5b",
        read_only=True,
        reader_user_id=reader_user_id,
        source_user_id=int(source_user_id),
        summary=summary,
    )


def _ha_sensor_items(summary: dict) -> list[HomeAssistantSensorItem]:
    """Map internal aggregates to the stable HA5c sensor contract."""
    definitions = (
        ("portfolio_value", "Wartość portfela", "value_pln", "PLN", 2),
        ("net_worth", "Wartość netto", "net_worth_pln", "PLN", 2),
        ("cash_available", "Dostępna gotówka", "available_cash_pln", "PLN", 2),
        ("gain", "Wynik portfela", "gain_pln", "PLN", 2),
        ("gain_pct", "Wynik portfela procentowo", "gain_pct", "%", 2),
        ("position_count", "Liczba pozycji", "position_count", "count", 0),
    )
    items: list[HomeAssistantSensorItem] = []
    for key, name, source_key, unit, precision in definitions:
        raw = summary.get(source_key, 0)
        value: float | int = int(raw or 0) if precision == 0 else round(float(raw or 0.0), precision)
        items.append(HomeAssistantSensorItem(
            key=key, name=name, value=value, unit=unit, precision=precision
        ))
    return items


@router.get(
    "/sensors",
    response_model=HomeAssistantSensorsResponse,
    summary="Pobierz stabilny zestaw sensorów portfela dla Home Assistant",
    description=(
        "HA5c mapuje bezpieczne agregaty HA5b na mały, stabilny kontrakt sensorów. "
        "Endpoint jest wyłącznie read-only, wymaga Bearer API tokenu użytkownika "
        "READONLY oraz aktywnego grantu danych. Nie zwraca tickerów, pozycji, "
        "rachunków ani transakcji."
    ),
    response_description="Stabilne sensory portfela przeznaczone dla Home Assistant.",
    operation_id="home_assistant.sensors",
)
def home_assistant_sensors(
    identity: Annotated[CurrentIdentity, Depends(home_assistant_reader)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> HomeAssistantSensorsResponse:
    reader_user_id = int(identity.user["id"])
    source_user_id = api.home_assistant_source_user_id(reader_user_id)
    if source_user_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Brak aktywnego grantu danych dla Home Assistant.",
        )
    portfolio = api.portfolio_summary(user_id=int(source_user_id))
    summary = dict(portfolio.get("summary") or {})
    return HomeAssistantSensorsResponse(
        status="ok",
        service="inwestor-home-assistant",
        foundation="HA5c",
        read_only=True,
        reader_user_id=reader_user_id,
        source_user_id=int(source_user_id),
        sensors=_ha_sensor_items(summary),
    )


@router.get(
    "/health",
    response_model=HomeAssistantHealthResponse,
    summary="Sprawdź techniczny stan Inwestora dla Home Assistant",
    description=(
        "HA6b udostępnia wyłącznie bezpieczny stan techniczny backendu Inwestora. "
        "Endpoint wymaga Bearer API tokenu dedykowanego użytkownika READONLY. "
        "Nie zwraca pozycji, tickerów, rachunków, transakcji ani innych prywatnych "
        "danych inwestycyjnych."
    ),
    response_description="Techniczny stan backendu Inwestora dla Home Assistant.",
    operation_id="home_assistant.health",
)
def home_assistant_health(
    identity: Annotated[CurrentIdentity, Depends(home_assistant_reader)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> HomeAssistantHealthResponse:
    del identity
    report = dict(api.health() or {})
    return HomeAssistantHealthResponse(
        status="ok",
        service="inwestor-home-assistant",
        foundation="HA6b",
        read_only=True,
        backend="online",
        database=str(report.get("database", "UNKNOWN")),
        version=API_VERSION,
        schema_version=int(report.get("schema_version", 0)),
        plugins=int(report.get("plugins", 0)),
    )

@router.get(
    "/freshness",
    response_model=HomeAssistantFreshnessResponse,
    summary="Pobierz czasy ostatnich aktualizacji dla Home Assistant",
    description=(
        "HA6c zwraca wyłącznie metadane ostatniego udanego FULL update i "
        "harmonogramowego odświeżenia notowań. Nie zwraca tickerów, pozycji, "
        "rachunków ani transakcji i nie narzuca progów STALE."
    ),
    response_description="Metadane ostatnich udanych aktualizacji.",
    operation_id="home_assistant.freshness",
)
def home_assistant_freshness(
    identity: Annotated[CurrentIdentity, Depends(home_assistant_reader)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> HomeAssistantFreshnessResponse:
    del identity
    report = dict(api.home_assistant_freshness() or {})
    full = dict(report.get("full_update") or {})
    quotes = dict(report.get("quotes") or {})
    return HomeAssistantFreshnessResponse(
        status="ok", service="inwestor-home-assistant", foundation="HA6c", read_only=True,
        full_update=HomeAssistantFreshnessSource(
            status=str(full.get("status") or "UNKNOWN"),
            finished_at=str(full.get("finished_at") or ""),
            scope=str(full.get("scope") or "FULL"),
            updated=int(full.get("updated") or 0), targets=int(full.get("targets") or 0),
        ),
        quotes=HomeAssistantFreshnessSource(
            status=str(quotes.get("status") or "UNKNOWN"),
            finished_at=str(quotes.get("finished_at") or ""),
            scope=str(quotes.get("scope") or ""),
            updated=int(quotes.get("updated") or 0), targets=int(quotes.get("targets") or 0),
        ),
    )
