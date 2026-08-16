from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query

from app.backend.authorization import CurrentIdentity, authenticated_user, get_current_identity
from app.backend.dependencies import BackendAPI, get_backend_api
from app.backend.schemas import TransactionListResponse


router = APIRouter(
    prefix="/api/v1/transactions",
    dependencies=[Depends(authenticated_user)],
    tags=["Transactions"],
)


@router.get(
    "/dividends",
    summary="Pobierz otrzymane dywidendy",
    description=(
        "Zwraca wypłaty Dividend wraz z odpowiadającym podatkiem "
        "Withholding tax dla bieżącego użytkownika."
    ),
    response_description="Lista otrzymanych dywidend.",
    operation_id="transactions.dividends",
)
def list_dividends(
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
    limit: int = Query(default=500, ge=1, le=1000),
) -> dict:
    return api.transaction_dividends(
        user_id=int(identity.user["id"]),
        limit=limit,
    )


@router.get(
    "",
    response_model=TransactionListResponse,
    summary="Pobierz historię transakcji",
    description=(
        "Zwraca transakcje kupna i sprzedaży z filtrami rachunku, "
        "tickera, strony oraz zakresu dat."
    ),
    response_description="Lista transakcji i podsumowanie.",
    operation_id="transactions.list",
)
def list_transactions(
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
    account_number: str | None = None,
    ticker: str | None = None,
    side: Literal["BUY", "SELL"] | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    limit: int = Query(default=200, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> TransactionListResponse:
    return TransactionListResponse.model_validate(
        api.transaction_list(
            user_id=int(identity.user["id"]),
            account_number=account_number,
            ticker=ticker,
            side=side,
            date_from=date_from,
            date_to=date_to,
            limit=limit,
            offset=offset,
        )
    )
