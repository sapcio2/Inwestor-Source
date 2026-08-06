from __future__ import annotations
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException
from app.backend.authorization import investment_writer
from app.backend.dependencies import BackendAPI, get_backend_api
from app.backend.schemas import FundamentalListResponse, FundamentalRefreshResponse, MarketIntelligenceStatusResponse
router=APIRouter(prefix="/api/v1/market-intelligence", tags=["Market Intelligence"])

@router.get("/status", response_model=MarketIntelligenceStatusResponse, summary="Pobierz stan Market Intelligence", description="Zwraca stan cache danych fundamentalnych i informacje o dostawcy.", operation_id="market_intelligence.status")
def status(api: Annotated[BackendAPI,Depends(get_backend_api)]): return api.market_intelligence_status()

@router.get("/fundamentals", response_model=FundamentalListResponse, summary="Pobierz dane fundamentalne", description="Zwraca zapisane dane fundamentalne wraz z oceną kompletności.", operation_id="market_intelligence.fundamentals.list")
def fundamentals(api: Annotated[BackendAPI,Depends(get_backend_api)]): return api.market_intelligence_fundamentals()

@router.post("/fundamentals/{market}/{ticker}/refresh", response_model=FundamentalRefreshResponse, dependencies=[Depends(investment_writer)], summary="Aktualizuj fundamenty instrumentu", description="Pobiera najnowsze dane fundamentalne wybranego instrumentu i zapisuje je w cache.", operation_id="market_intelligence.fundamentals.refresh_one")
def refresh_one(market:str,ticker:str,api:Annotated[BackendAPI,Depends(get_backend_api)]):
    try: return api.market_intelligence_refresh_one(market=market,ticker=ticker)
    except ValueError as exc: raise HTTPException(status_code=404,detail=str(exc)) from exc

@router.post("/fundamentals/refresh", response_model=FundamentalRefreshResponse, dependencies=[Depends(investment_writer)], summary="Aktualizuj wszystkie fundamenty", description="Pobiera dane fundamentalne wszystkich instrumentów i zapisuje wynik w cache.", operation_id="market_intelligence.fundamentals.refresh_all")
def refresh_all(api:Annotated[BackendAPI,Depends(get_backend_api)]): return api.market_intelligence_refresh_all()
