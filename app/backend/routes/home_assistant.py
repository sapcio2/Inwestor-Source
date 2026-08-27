from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.backend.authorization import CurrentIdentity, get_current_identity
from app.backend.schemas import HomeAssistantStatusResponse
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
