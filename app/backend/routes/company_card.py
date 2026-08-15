from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query

from app.backend.dependencies import BackendAPI, get_backend_api

router = APIRouter(prefix="/api/v1/company-card", tags=["Company Card"])

@router.get(
    "/{market}/{ticker}",
    summary="Historia kursu i analiza techniczna spółki",
    description=(
        "Zwraca historię dziennych notowań wybranej spółki dla zadanego okresu "
        "wraz ze statystykami okresu, EMA20/50/200, RSI, MACD, ATR oraz "
        "poziomami wsparcia i oporu."
    ),
    operation_id="company_card.history",
)
def get_company_card_history(market: str, ticker: str, period: str = Query(default="6m"), api: Annotated[BackendAPI, Depends(get_backend_api)] = None):
    try:
        return api.company_card_history(market=market, ticker=ticker, period=period)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
